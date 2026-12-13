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
    private const val MAX_CLOCK_SKEW_MS = 20_000L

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

    fun deliverText(rawText: String?, source: String, postedAtWallMs: Long = 0L, strict: Boolean = false): Boolean {
        val code = if (strict) OtpCodeExtractor.extractStrict(rawText) else OtpCodeExtractor.extract(rawText)
        return deliverCode(code ?: return false, source, postedAtWallMs)
    }

    fun deliverCode(code: String, source: String, postedAtWallMs: Long = 0L): Boolean {
        val clean = code.filter { it.isDigit() }
        if (clean.length != 6) return false

        val job = MyVinpearlAccessibilityService.pendingJob ?: return false

        // Có OTP chỉ có nghĩa khi đơn đang chạy (gồm cả lõi PointSniper đang săn/chốt)
        val sniperActive = com.vinpearl.pointsniper.PointSniperAccessibilityService.isAutomationActive
        val plausible = job.waitingOtp || job.otpReported || job.paymentActionClicked || job.clickedNext || sniperActive
        if (!plausible) {
            // Mã về sớm (màn OTP chưa hiện) — giữ lại trong hàng đợi 150s để vừa hiện ô OTP là điền ngay
            if (job.roomPicked || job.clickedNext || job.paymentActionClicked) remember(clean)
            return false
        }

        // Mã cũ: bỏ (mail/SMS đến trước khi màn OTP mở quá 20s)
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
                "🔐 [OTP] Nhận mã từ $source → bơm vào MyVinpearl (chờ ô OTP hiện là điền ngay)"
            )
        }
        return injected
    }

    /** Accessibility service gọi khi màn OTP hiện mà chưa có mã trong job (mã về sớm hơn màn hình). */
    fun consumeQueued(): String? {
        if (queuedCode.length != 6) return null
        if (System.currentTimeMillis() - queuedAt > QUEUE_TTL_MS) {
            queuedCode = ""
            queuedAt = 0L
            return null
        }
        val code = queuedCode
        queuedCode = ""
        queuedAt = 0L
        return code
    }

    fun remember(code: String) {
        val clean = code.filter { it.isDigit() }
        if (clean.length != 6) return
        queuedCode = clean
        queuedAt = System.currentTimeMillis()
    }

    fun reset() {
        lastCode = ""
        lastAt = 0L
        lastSource = ""
        queuedCode = ""
        queuedAt = 0L
    }

    fun statusLine(): String {
        val n = deliveredCount
        val src = if (lastSource.isEmpty()) "chưa có" else lastSource
        return "OTP nhận $n mã · nguồn cuối: $src"
    }
}
