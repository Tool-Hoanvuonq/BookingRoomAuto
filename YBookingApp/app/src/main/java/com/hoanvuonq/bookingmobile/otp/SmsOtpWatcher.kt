package com.hoanvuonq.bookingmobile.otp

import android.content.Context
import android.database.ContentObserver
import android.os.Handler
import android.os.Looper
import android.provider.Telephony

/**
 * SmsOtpWatcher — đọc OTP thẳng từ hộp thư SMS (chuẩn nhất cho tin nhắn, không phụ thuộc
 * việc điện thoại có hiện notification hay không).
 *
 * Chỉ chạy khi:
 *  - App đã được cấp quyền READ_SMS (bấm nút "Quyền đọc OTP" trong app)
 *  - Có job đang chạy (OtpRouter sẽ tự lọc tiếp mã cũ / mã trùng)
 */
object SmsOtpWatcher {

    private var observer: ContentObserver? = null
    private var lastId: Long = -1L

    @Volatile
    var isRunning: Boolean = false
        private set

    @Volatile
    var lastSmsTs: Long = 0L
        private set

    @Synchronized
    fun start(context: Context) {
        if (isRunning) return
        val app = context.applicationContext
        val handler = Handler(Looper.getMainLooper())
        val obs = object : ContentObserver(handler) {
            override fun onChange(selfChange: Boolean) {
                runCatching { scan(app) }
            }
        }
        runCatching {
            app.contentResolver.registerContentObserver(
                Telephony.Sms.Inbox.CONTENT_URI,
                true,
                obs
            )
            observer = obs
            isRunning = true
        }
        // Quét 1 lần lúc bật để đồng bộ mốc _id hiện tại (tránh ăn lại tin nhắn cũ)
        runCatching { scan(app, baselineOnly = true) }
    }

    @Synchronized
    fun stop(context: Context) {
        runCatching {
            observer?.let { context.applicationContext.contentResolver.unregisterContentObserver(it) }
        }
        observer = null
        isRunning = false
    }

    private fun scan(context: Context, baselineOnly: Boolean = false) {
        val resolver = context.contentResolver
        val projection = arrayOf("_id", "body", "date", "address")
        val cursor = runCatching {
            resolver.query(
                Telephony.Sms.Inbox.CONTENT_URI,
                projection,
                null,
                null,
                "date DESC"
            )
        }.getOrNull() ?: return

        try {
            if (!cursor.moveToFirst()) return
            val id = runCatching { cursor.getLong(0) }.getOrDefault(-1L)
            val body = runCatching { cursor.getString(1) }.getOrNull() ?: ""
            val date = runCatching { cursor.getLong(2) }.getOrDefault(0L)

            if (baselineOnly) {
                if (id > lastId) lastId = id
                return
            }
            if (id == lastId) return
            lastId = id
            lastSmsTs = date

            if (body.isBlank()) return
            // SMS: bắt buộc phải có ngữ cảnh OTP mới nhận (tránh điền mã của tin quảng cáo)
            OtpRouter.deliverText(body, source = "SMS", postedAtWallMs = date, strict = true)
        } catch (t: Throwable) {
            // bỏ qua, không làm chết app
        } finally {
            runCatching { cursor.close() }
        }
    }
}
