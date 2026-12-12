package com.hoanvuonq.bookingmobile.otp

import android.app.Notification
import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification
import com.hoanvuonq.bookingmobile.accessibility.MyVinpearlAccessibilityService
import com.hoanvuonq.bookingmobile.bridge.BridgePollerService

/**
 * Nhánh đọc OTP trực tiếp trên điện thoại từ THÔNG BÁO:
 *  - Mail: Gmail / Yahoo / Outlook / Samsung Email / AOSP Email / BlueMail / Spark / K-9
 *  - SMS: Google Messages / Samsung Messages / AOSP MMS / Viettel-Vinaphone / Zalo (nếu có)
 *  - Fallback: bất kỳ app nào bắn notification có ngữ cảnh OTP rõ ràng khi đơn đang chờ mã
 *
 * Độ trễ < 200ms, KHÔNG cần App Password. Chạy song song với:
 *  - SmsOtpWatcher (đọc thẳng hộp thư SMS)
 *  - IMAP trên PC (tool tự đọc mail rồi đẩy submit_otp xuống)
 * Ai bắt được mã trước thì OtpRouter bơm vào MyVinpearl, khử trùng tự động.
 */
class OtpNotificationListenerService : NotificationListenerService() {

    companion object {
        @Volatile
        var isConnected: Boolean = false
            private set

        @Volatile
        var lastPackage: String = ""
            private set

        /** Gói mail quen thuộc — nhận mã thoải mái (chỉ cần có 6 số). */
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

        /** Gói SMS — đọc được notification là đọc được mã. */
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

        fun extractVinpearlOtp(fullText: String?): String? = OtpCodeExtractor.extract(fullText)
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
        if (pkg == packageName) return

        // Chỉ xử lý khi đang có tác vụ đặt phòng (tránh ăn OTP của lần đăng nhập cũ)
        val job = MyVinpearlAccessibilityService.pendingJob ?: return
        if (!(job.waitingOtp || job.otpReported || job.paymentActionClicked || job.clickedNext)) return

        val extras = sbn.notification?.extras ?: return
        val parts = ArrayList<String>(8)
        extras.getCharSequence(Notification.EXTRA_TITLE)?.toString()?.let { parts.add(it) }
        extras.getCharSequence(Notification.EXTRA_TEXT)?.toString()?.let { parts.add(it) }
        extras.getCharSequence(Notification.EXTRA_BIG_TEXT)?.toString()?.let { parts.add(it) }
        extras.getCharSequence(Notification.EXTRA_SUB_TEXT)?.toString()?.let { parts.add(it) }
        extras.getCharSequence(Notification.EXTRA_SUMMARY_TEXT)?.toString()?.let { parts.add(it) }
        extras.getCharSequenceArray(Notification.EXTRA_TEXT_LINES)?.forEach { line ->
            line?.toString()?.let { parts.add(it) }
        }
        val combined = parts.joinToString("\n").trim()
        if (combined.isEmpty()) return

        val isKnownSource = pkg in MAIL_PACKAGES || pkg in SMS_PACKAGES
        // Nguồn lạ: chỉ nhận khi text có ngữ cảnh OTP rõ ràng (mã xác thực / MyVinpearl / verification code...)
        val code = if (isKnownSource) {
            OtpCodeExtractor.extract(combined)
        } else {
            OtpCodeExtractor.extractStrict(combined)
        } ?: return

        lastPackage = pkg
        val sourceLabel = when {
            pkg in SMS_PACKAGES -> "SMS ($pkg)"
            pkg in MAIL_PACKAGES -> "Mail ($pkg)"
            else -> "Thông báo ($pkg)"
        }
        // sbn.postTime là epoch ms -> Router tự so với mốc màn OTP mở để loại mã cũ
        OtpRouter.deliverCode(code, source = sourceLabel, postedAtWallMs = sbn.postTime)
    }
}
