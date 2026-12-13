package com.hoanvuonq.bookingmobile.otp

import com.hoanvuonq.bookingmobile.accessibility.MyVinpearlAccessibilityService
import com.hoanvuonq.bookingmobile.bridge.BridgePollerService

/**
 * OtpRouter — chốt chặn cuối cho MỌI nguồn OTP (notification mail, SMS, tool PC, IMAP).
 *
 * Nhiệm vụ:
 *  - Khử trùng (cùng 1 mã về 2-3 lần từ nhiều nguồn thì chỉ bơm 1 lần)
 *  - Lọc mã cũ (mail/SMS đến TRƯỚC lúc màn OTP mở thì không nhận, tránh điền mã của đơn trước)
 *  - Nếu màn OTP chưa kịp hiện: giữ mã lại trong hàng đợi, lúc màn OTP hiện sẽ dùng ngay (không mất mã)
 *  - Báo log về tool để bên PC biết mã đã về từ nguồn nào
 */
object OtpRouter {

    private const val DEDUPE_MS = 12_000L
    private const val QUEUE_TTL_MS = 150_000L
    private const val MAX_CLOCK_SKEW_MS = 2_500L

    @Volatile
    var currentGeneration: Int = 1
        private set

    @Volatile
    private var minAcceptWallMs: Long = 0L

    private val rejectedCodes = LinkedHashSet<String>()

    @Volatile
    var lastCode: String = ""
        private set

    @Volatile
    var lastAt: Long = 0L
        private set

    @Volatile
    var lastSource: String = ""
        private set

    @Volatile
    var deliveredCount: Int = 0
        private set

    @Volatile
    private var queuedCode: String = ""

    @Volatile
    private var queuedAt: Long = 0L

    @Volatile
    private var queuedGen: Int = 0

    /** Listener dùng riêng cho màn hình Test OTP độc lập (OtpTestActivity) — nhận sự kiện thật từ OtpNotificationListenerService. */
    @Volatile
    var testOtpListener: ((code: String, source: String, postedAtWallMs: Long, preview: String) -> Unit)? = null

    fun deliverTestOtp(code: String, source: String, postedAtWallMs: Long = 0L, preview: String = ""): Boolean {
        val listener = testOtpListener ?: return false
        val clean = code.filter { it.isDigit() }
        if (!isCodeAcceptableForCurrentGen(clean, postedAtWallMs, 0)) return false
        lastCode = clean
        lastAt = System.currentTimeMillis()
        lastSource = source
        listener.invoke(clean, source, postedAtWallMs, preview)
        return true
    }

    /**
     * Bắt đầu thế hệ OTP mới (khi bắt đầu job, bấm Back từ OTP, fallback thiếu màn OTP, hoặc bấm Gửi lại mã).
     * Toàn bộ mã thuộc thế hệ trước (kể cả mã về trễ) sẽ bị đưa vào rejectedCodes và từ chối tuyệt đối.
     */
    @Synchronized
    fun startNewOtpGeneration(reason: String, nowWallMs: Long = System.currentTimeMillis()): Int {
        if (lastCode.length == 6) rejectedCodes.add(lastCode)
        if (queuedCode.length == 6) rejectedCodes.add(queuedCode)
        while (rejectedCodes.size > 16) {
            val it = rejectedCodes.iterator()
            if (it.hasNext()) {
                it.next()
                it.remove()
            } else break
        }
        currentGeneration++
        minAcceptWallMs = nowWallMs - MAX_CLOCK_SKEW_MS
        queuedCode = ""
        queuedAt = 0L
        queuedGen = currentGeneration
        lastCode = ""
        lastAt = 0L
        BridgePollerService.onLogCallback?.invoke(
            "🔄 [OTP-GEN #$currentGeneration] Bắt đầu đợt OTP mới ($reason) — loại bỏ mã cũ về trễ."
        )
        return currentGeneration
    }

    /** Kiểm tra xem một mã OTP có hợp lệ cho thế hệ hiện tại hay không (thuần logic, dùng được trong unit test). */
    @Synchronized
    fun isCodeAcceptableForCurrentGen(
        cleanCode: String,
        postedAtWallMs: Long = 0L,
        expectedGeneration: Int = 0
    ): Boolean {
        if (cleanCode.length != 6) return false
        if (expectedGeneration > 0 && expectedGeneration != currentGeneration) return false
        if (cleanCode in rejectedCodes) return false
        if (postedAtWallMs > 0L && minAcceptWallMs > 0L && postedAtWallMs < minAcceptWallMs) return false
        return true
    }

    fun deliverText(
        rawText: String?,
        source: String,
        postedAtWallMs: Long = 0L,
        strict: Boolean = false,
        expectedGeneration: Int = 0
    ): Boolean {
        val code = if (strict) OtpCodeExtractor.extractStrict(rawText) else OtpCodeExtractor.extract(rawText)
        return deliverCode(code ?: return false, source, postedAtWallMs, expectedGeneration)
    }

    fun deliverCode(
        code: String,
        source: String,
        postedAtWallMs: Long = 0L,
        expectedGeneration: Int = 0
    ): Boolean {
        val clean = code.filter { it.isDigit() }
        if (!isCodeAcceptableForCurrentGen(clean, postedAtWallMs, expectedGeneration)) {
            if (clean.length == 6) {
                BridgePollerService.onLogCallback?.invoke(
                    "⏭ [OTP-GEN #$currentGeneration] Bỏ qua mã cũ/sai đợt từ $source (không điền nhầm)."
                )
            }
            return false
        }

        val job = MyVinpearlAccessibilityService.pendingJob ?: return false

        // Có OTP chỉ có nghĩa khi đơn đang chạy (gồm cả lõi PointSniper đang săn/chốt)
        val sniperActive = com.vinpearl.pointsniper.PointSniperAccessibilityService.isAutomationActive
        val plausible = job.waitingOtp || job.otpReported || job.paymentActionClicked || job.clickedNext || sniperActive
        if (!plausible) {
            if (job.roomPicked || job.clickedNext || job.paymentActionClicked) remember(clean)
            return false
        }

        // Mã cũ: bỏ nếu đến trước mốc mở màn OTP hiện tại
        if (postedAtWallMs > 0L && job.otpWaitStartWallTs > 0L &&
            postedAtWallMs < job.otpWaitStartWallTs - MAX_CLOCK_SKEW_MS
        ) {
            return false
        }

        val now = System.currentTimeMillis()
        if (clean == lastCode && now - lastAt < DEDUPE_MS) return false

        lastCode = clean
        lastAt = now
        lastSource = source

        val injected = MyVinpearlAccessibilityService.submitOtpCode(clean)
        if (injected) {
            deliveredCount++
            BridgePollerService.onLogCallback?.invoke(
                "🔐 [OTP-GEN #$currentGeneration] Nhận mã mới từ $source → bơm vào MyVinpearl!"
            )
        }
        return injected
    }

    /** Accessibility service gọi khi màn OTP hiện mà chưa có mã trong job (chỉ lấy mã đúng thế hệ hiện tại). */
    @Synchronized
    fun consumeQueued(): String? {
        if (queuedCode.length != 6) return null
        if (queuedGen != currentGeneration || queuedCode in rejectedCodes || System.currentTimeMillis() - queuedAt > QUEUE_TTL_MS) {
            queuedCode = ""
            queuedAt = 0L
            return null
        }
        val code = queuedCode
        queuedCode = ""
        queuedAt = 0L
        return code
    }

    @Synchronized
    fun remember(code: String) {
        val clean = code.filter { it.isDigit() }
        if (clean.length != 6 || clean in rejectedCodes) return
        queuedCode = clean
        queuedAt = System.currentTimeMillis()
        queuedGen = currentGeneration
    }

    @Synchronized
    fun reset() {
        currentGeneration++
        minAcceptWallMs = System.currentTimeMillis() - MAX_CLOCK_SKEW_MS
        rejectedCodes.clear()
        lastCode = ""
        lastAt = 0L
        lastSource = ""
        queuedCode = ""
        queuedAt = 0L
        queuedGen = currentGeneration
    }

    fun statusLine(): String {
        val n = deliveredCount
        val src = if (lastSource.isEmpty()) "chưa có" else lastSource
        return "OTP nhận $n mã (đợt #$currentGeneration) · nguồn cuối: $src"
    }
}
