package com.hoanvuonq.bookingmobile.otp

import android.app.Notification
import android.os.Bundle
import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification
import com.hoanvuonq.bookingmobile.accessibility.MyVinpearlAccessibilityService
import com.hoanvuonq.bookingmobile.bridge.BridgePollerService

/**
 * Nhánh đọc OTP trực tiếp trên điện thoại từ THÔNG BÁO:
 *  - Mail: Gmail / Yahoo / Outlook / Samsung Email / AOSP Email / BlueMail / Spark / K-9
 *  - SMS: Google Messages / Samsung Messages / AOSP MMS / Viettel-Vinaphone
 *  - Fallback: bất kỳ app nào bắn notification đúng brand Vinpearl + topic OTP
 *
 * Độ trễ < 200ms, KHÔNG cần IMAP / App Password.
 * Luồng đặt phòng thật lọc đúng BRAND + TOPIC Vinpearl (giống hệt otp_reader.py) để
 * không bao giờ bốc nhầm OTP ngân hàng / Shopee / Google về cùng lúc.
 */
class OtpNotificationListenerService : NotificationListenerService() {

    companion object {
        @Volatile
        var isConnected: Boolean = false
            private set

        @Volatile
        var lastPackage: String = ""
            private set

        /** Gói mail quen thuộc. */
        private val MAIL_PACKAGES = setOf(
            "com.google.android.gm",
            "com.yahoo.mobile.client.android.mail",
            "com.microsoft.office.outlook",
            "com.samsung.android.email.provider",
            "com.android.email",
            "me.bluemail.mail",
            "com.readdle.spark",
            "com.fsck.k9",
            "com.apple.android.mail"
        )

        /** Gói SMS quen thuộc. */
        private val SMS_PACKAGES = setOf(
            "com.google.android.apps.messaging",
            "com.android.mms",
            "com.samsung.android.messaging",
            "com.android.messaging",
            "com.viettel.sms",
            "com.viettel.mobile",
            "com.vnpt.sms",
            "com.mobifone.sms",
            "com.vietnamobile.sms",
            "com.textra",
            "com.mediatek.mms"
        )

        fun extractVinpearlOtp(fullText: String?): String? = OtpCodeExtractor.extractVinpearl(fullText)
    }

    override fun onListenerConnected() {
        super.onListenerConnected()
        isConnected = true
        BridgePollerService.onLogCallback?.invoke(
            "🔔 [OTP ĐT] Đã bật đọc OTP từ thông báo Mail + SMS trên điện thoại!"
        )
    }

    override fun onListenerDisconnected() {
        isConnected = false
        super.onListenerDisconnected()
    }

    override fun onNotificationPosted(sbn: StatusBarNotification?) {
        if (sbn == null) return
        val pkg = sbn.packageName ?: return
        val notification = sbn.notification ?: return
        val inTestMode = OtpRouter.testOtpListener != null

        // Bỏ qua thông báo gom nhóm (Group Summary) của Gmail/SMS vì Android luôn bắn riêng
        // 1 thông báo con cho mail/tin nhắn mới nhất; đọc Group Summary dễ bốc nhầm mã từ mail cũ.
        if ((notification.flags and Notification.FLAG_GROUP_SUMMARY) != 0) return

        // Ở chế độ thường bỏ qua thông báo của chính app; ở chế độ Test OTP cho phép bắt cả thông báo mẫu của app
        if (pkg == packageName && !inTestMode) return

        // Nếu không ở chế độ Test OTP -> chỉ xử lý khi đang có tác vụ đặt phòng ở pha chờ OTP / thanh toán
        if (!inTestMode) {
            val job = MyVinpearlAccessibilityService.pendingJob ?: return
            val inPaymentOrOtp = job.waitingOtp || job.otpReported || job.paymentActionClicked || job.clickedNext ||
                com.vinpearl.pointsniper.PointSniperAccessibilityService.paymentReachedTime > 0L
            if (!inPaymentOrOtp) return
        }

        val extras = notification.extras ?: return
        val combined = buildNotificationText(extras)
        if (combined.isEmpty()) return

        val isVinpearl = OtpCodeExtractor.isVinpearlText(combined)
        val code = if (inTestMode) {
            // Ở chế độ Test OTP: ưu tiên chuẩn Vinpearl; vẫn cho phép test bằng mail/SMS có ngữ cảnh OTP
            OtpCodeExtractor.extractVinpearl(combined)
                ?: OtpCodeExtractor.extractStrict(combined)
                ?: if (pkg in MAIL_PACKAGES || pkg in SMS_PACKAGES || pkg == packageName) {
                    OtpCodeExtractor.extract(combined)
                } else {
                    null
                }
        } else {
            // Đặt phòng thật: BẮT BUỘC đúng brand Vinpearl + topic OTP (giống hệt IMAP otp_reader.py)
            // để tránh bốc nhầm OTP ngân hàng / Shopee / Google về đúng giây đó.
            OtpCodeExtractor.extractVinpearl(combined)
        } ?: return

        lastPackage = pkg
        val brandTag = if (isVinpearl) "Vinpearl✓" else "OTP thường"
        val sourceLabel = when {
            pkg == packageName -> "Thông báo mẫu ($brandTag)"
            pkg in SMS_PACKAGES -> "SMS $pkg ($brandTag)"
            pkg in MAIL_PACKAGES -> "Mail $pkg ($brandTag)"
            else -> "Thông báo $pkg ($brandTag)"
        }

        if (inTestMode) {
            OtpRouter.deliverTestOtp(
                code = code,
                source = sourceLabel,
                postedAtWallMs = sbn.postTime,
                preview = combined.replace("\n", " | ").take(180)
            )
            return
        }

        // sbn.postTime là epoch ms -> Router tự so với mốc màn OTP mở để loại mã cũ
        OtpRouter.deliverCode(code, source = sourceLabel, postedAtWallMs = sbn.postTime)
    }

    @Suppress("DEPRECATION")
    private fun buildNotificationText(extras: Bundle): String {
        val parts = LinkedHashSet<String>(10)
        fun addText(cs: CharSequence?) {
            val s = cs?.toString()?.trim()
            if (!s.isNullOrEmpty()) parts.add(s)
        }

        addText(extras.getCharSequence(Notification.EXTRA_TITLE))
        addText(extras.getCharSequence(Notification.EXTRA_TITLE_BIG))
        addText(extras.getCharSequence(Notification.EXTRA_TEXT))
        addText(extras.getCharSequence(Notification.EXTRA_BIG_TEXT))
        addText(extras.getCharSequence(Notification.EXTRA_SUB_TEXT))
        addText(extras.getCharSequence(Notification.EXTRA_SUMMARY_TEXT))
        addText(extras.getCharSequence(Notification.EXTRA_INFO_TEXT))
        extras.getCharSequenceArray(Notification.EXTRA_TEXT_LINES)?.forEach { addText(it) }

        // Android MessagingStyle (Google Messages / Samsung Messages / Zalo...)
        try {
            val parcelables = extras.getParcelableArray(Notification.EXTRA_MESSAGES)
            parcelables?.forEach { p ->
                if (p is Bundle) {
                    addText(p.getCharSequence("sender"))
                    addText(p.getCharSequence("text"))
                }
            }
        } catch (_: Throwable) {
        }

        return parts.joinToString("\n").trim()
    }
}
