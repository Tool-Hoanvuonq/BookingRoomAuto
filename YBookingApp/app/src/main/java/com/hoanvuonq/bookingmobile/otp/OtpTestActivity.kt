package com.hoanvuonq.bookingmobile.otp

import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import android.provider.Settings
import android.text.Editable
import android.text.InputFilter
import android.text.InputType
import android.text.TextWatcher
import android.view.Gravity
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.NotificationCompat
import java.util.Locale
import kotlin.random.Random

/**
 * Màn hình Test OTP độc lập:
 *  - Mô phỏng đúng Form OTP 6 số (EditText + nút Xác nhận chỉ bật khi đủ 6 số)
 *  - Bắt thông báo thật từ Gmail / Outlook / Yahoo / SMS qua OtpNotificationListenerService
 *  - Tự động điền mã 6 số + tự bấm Xác nhận sau 60ms giống luồng thật
 *  - Đo chính xác tổng thời gian chờ (giây & ms) + tốc độ xử lý nội bộ từ lúc thông báo nổ -> bấm Xác nhận
 */
class OtpTestActivity : AppCompatActivity() {

    private val uiHandler = Handler(Looper.getMainLooper())
    private var waitStartUptimeMs: Long = 0L
    private var isWaiting: Boolean = false
    private var completed: Boolean = false

    private lateinit var tvPermStatus: TextView
    private lateinit var btnOpenNotifSettings: Button
    private lateinit var tvTimer: TextView
    private lateinit var tvState: TextView
    private lateinit var edOtpInput: EditText
    private lateinit var btnConfirmOtp: Button
    private lateinit var tvResultLog: TextView

    private val timerTicker = object : Runnable {
        override fun run() {
            if (isWaiting && !completed) {
                val elapsedMs = SystemClock.uptimeMillis() - waitStartUptimeMs
                tvTimer.text = String.format(Locale.US, "%.2f giây (%d ms)", elapsedMs / 1000.0, elapsedMs)
                uiHandler.postDelayed(this, 50L)
            }
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(buildUi())
        startWaitingSession("mở màn Test OTP")
    }

    override fun onResume() {
        super.onResume()
        refreshPermissionStatus()
    }

    override fun onDestroy() {
        uiHandler.removeCallbacksAndMessages(null)
        OtpRouter.testOtpListener = null
        super.onDestroy()
    }

    private fun dp(v: Int): Int = (v * resources.displayMetrics.density).toInt()

    private fun cardBg(fillHex: String, strokeHex: String = "#27272A", radiusDp: Int = 12): GradientDrawable =
        GradientDrawable().apply {
            setColor(Color.parseColor(fillHex))
            cornerRadius = dp(radiusDp).toFloat()
            setStroke(dp(1), Color.parseColor(strokeHex))
        }

    private fun buildUi(): ScrollView {
        val scroll = ScrollView(this).apply {
            setBackgroundColor(Color.parseColor("#09090B"))
            isFillViewport = true
        }
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(16), dp(18), dp(16), dp(24))
        }
        scroll.addView(root)

        // Header
        val headerRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, 0, 0, dp(12))
        }
        val btnBack = Button(this).apply {
            text = "← Quay lại"
            textSize = 12f
            isAllCaps = false
            setTextColor(Color.parseColor("#E4E4E7"))
            background = cardBg("#18181B", "#3F3F46", 8)
            setPadding(dp(12), dp(6), dp(12), dp(6))
            setOnClickListener { finish() }
        }
        val tvTitle = TextView(this).apply {
            text = "  🧪 TEST NHẬN OTP TỪ THÔNG BÁO"
            textSize = 14f
            setTypeface(null, Typeface.BOLD)
            setTextColor(Color.parseColor("#38BDF8"))
        }
        headerRow.addView(btnBack)
        headerRow.addView(tvTitle)
        root.addView(headerRow)

        // Card 1: Trạng thái quyền đọc thông báo
        val permCard = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            background = cardBg("#111114", "#27272A")
            setPadding(dp(14), dp(12), dp(14), dp(12))
        }
        tvPermStatus = TextView(this).apply {
            textSize = 12.5f
            setTypeface(null, Typeface.BOLD)
        }
        btnOpenNotifSettings = Button(this).apply {
            text = "⚙ Mở Cài đặt Quyền Đọc Thông Báo"
            textSize = 12.5f
            isAllCaps = false
            setTextColor(Color.parseColor("#09090B"))
            setTypeface(null, Typeface.BOLD)
            background = cardBg("#38BDF8", "#38BDF8", 8)
            setPadding(dp(12), dp(10), dp(12), dp(10))
            setOnClickListener {
                runCatching {
                    startActivity(Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS))
                }.onFailure {
                    Toast.makeText(this@OtpTestActivity, "Không mở được cài đặt thông báo!", Toast.LENGTH_SHORT).show()
                }
            }
        }
        permCard.addView(tvPermStatus)
        permCard.addView(btnOpenNotifSettings, LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT
        ).apply { topMargin = dp(8) })
        root.addView(permCard, LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT
        ).apply { bottomMargin = dp(12) })

        // Card 2: Form giả lập OTP 6 số giống MyVinpearl 6.2.4
        val formCard = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            background = cardBg("#111114", "#3F3F46")
            setPadding(dp(16), dp(16), dp(16), dp(16))
        }
        val tvFormTitle = TextView(this).apply {
            text = "FORM XÁC THỰC OTP GIẢ LẬP (6 SỐ)"
            textSize = 12f
            setTypeface(null, Typeface.BOLD)
            setTextColor(Color.parseColor("#FBBF24"))
        }
        val tvGuide = TextView(this).apply {
            text = "Gửi 1 email/SMS có mã OTP 6 số về điện thoại này (Gmail/Outlook/Yahoo/SMS) — app sẽ tự bắt từ thanh thông báo, điền vào ô dưới và bấm Xác nhận."
            textSize = 12f
            setTextColor(Color.parseColor("#A1A1AA"))
            setPadding(0, dp(4), 0, dp(10))
        }
        tvTimer = TextView(this).apply {
            text = "0.00 giây (0 ms)"
            textSize = 22f
            typeface = Typeface.MONOSPACE
            setTypeface(typeface, Typeface.BOLD)
            gravity = Gravity.CENTER
            setTextColor(Color.parseColor("#34D399"))
            setPadding(0, dp(4), 0, dp(4))
        }
        tvState = TextView(this).apply {
            text = "⏳ Đang lắng nghe thông báo OTP..."
            textSize = 12.5f
            gravity = Gravity.CENTER
            setTextColor(Color.parseColor("#E4E4E7"))
            setPadding(0, 0, 0, dp(12))
        }
        edOtpInput = EditText(this).apply {
            hint = "______"
            textSize = 26f
            typeface = Typeface.MONOSPACE
            gravity = Gravity.CENTER
            letterSpacing = 0.35f
            inputType = InputType.TYPE_CLASS_NUMBER
            filters = arrayOf(InputFilter.LengthFilter(6))
            setTextColor(Color.parseColor("#FAFAFA"))
            setHintTextColor(Color.parseColor("#52525B"))
            background = cardBg("#18181B", "#3F3F46", 10)
            setPadding(dp(12), dp(12), dp(12), dp(12))
        }
        btnConfirmOtp = Button(this).apply {
            text = "Xác nhận OTP"
            textSize = 14f
            isAllCaps = false
            isEnabled = false
            setTextColor(Color.parseColor("#09090B"))
            setTypeface(null, Typeface.BOLD)
            background = cardBg("#3F3F46", "#52525B", 10)
            setPadding(dp(12), dp(12), dp(12), dp(12))
        }
        edOtpInput.addTextChangedListener(object : TextWatcher {
            override fun beforeTextChanged(s: CharSequence?, start: Int, count: Int, after: Int) {}
            override fun onTextChanged(s: CharSequence?, start: Int, before: Int, count: Int) {}
            override fun afterTextChanged(s: Editable?) {
                val ready = (s?.toString()?.filter { it.isDigit() }?.length ?: 0) == 6
                btnConfirmOtp.isEnabled = ready
                btnConfirmOtp.background = if (ready) cardBg("#34D399", "#34D399", 10) else cardBg("#3F3F46", "#52525B", 10)
            }
        })
        btnConfirmOtp.setOnClickListener {
            val code = edOtpInput.text.toString().filter { it.isDigit() }
            if (code.length == 6 && !completed) {
                completed = true
                isWaiting = false
                uiHandler.removeCallbacks(timerTicker)
                val totalMs = SystemClock.uptimeMillis() - waitStartUptimeMs
                tvTimer.text = String.format(Locale.US, "%.2f giây (%d ms)", totalMs / 1000.0, totalMs)
                tvState.text = "✅ ĐÃ XÁC NHẬN THÀNH CÔNG MÃ $code!"
                tvState.setTextColor(Color.parseColor("#34D399"))
                appendTestLog("✓ Bấm Xác nhận thành công! Mã=$code · Tổng thời gian=${String.format(Locale.US, "%.2fs (%dms)", totalMs / 1000.0, totalMs)}")
            }
        }

        // Action row: Reset + Bắn thông báo mẫu
        val actionRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            setPadding(0, dp(12), 0, 0)
        }
        val btnReset = Button(this).apply {
            text = "↻ Đợi lại (Đợt mới)"
            textSize = 12f
            isAllCaps = false
            setTextColor(Color.parseColor("#FAFAFA"))
            background = cardBg("#27272A", "#3F3F46", 8)
            setOnClickListener { startWaitingSession("reset test") }
        }
        val btnSimNotif = Button(this).apply {
            text = "⚡ Bắn thông báo mẫu"
            textSize = 12f
            isAllCaps = false
            setTextColor(Color.parseColor("#09090B"))
            setTypeface(null, Typeface.BOLD)
            background = cardBg("#FBBF24", "#FBBF24", 8)
            setOnClickListener { fireSampleOtpNotification() }
        }
        actionRow.addView(btnReset, LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f).apply { marginEnd = dp(6) })
        actionRow.addView(btnSimNotif, LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f).apply { marginStart = dp(6) })

        formCard.addView(tvFormTitle)
        formCard.addView(tvGuide)
        formCard.addView(tvTimer)
        formCard.addView(tvState)
        formCard.addView(edOtpInput, LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT
        ).apply { bottomMargin = dp(10) })
        formCard.addView(btnConfirmOtp, LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT
        ))
        formCard.addView(actionRow)
        root.addView(formCard, LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT
        ).apply { bottomMargin = dp(12) })

        // Card 3: Log đo tốc độ chi tiết
        val logCard = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            background = cardBg("#111114", "#27272A")
            setPadding(dp(12), dp(10), dp(12), dp(12))
        }
        val tvLogHeader = TextView(this).apply {
            text = "● CHI TIẾT ĐO TỐC ĐỘ OTP"
            textSize = 11f
            typeface = Typeface.MONOSPACE
            setTypeface(typeface, Typeface.BOLD)
            setTextColor(Color.parseColor("#34D399"))
            setPadding(0, 0, 0, dp(6))
        }
        tvResultLog = TextView(this).apply {
            text = ""
            textSize = 11.5f
            typeface = Typeface.MONOSPACE
            setTextColor(Color.parseColor("#D4D4D8"))
        }
        logCard.addView(tvLogHeader)
        logCard.addView(tvResultLog)
        root.addView(logCard)

        return scroll
    }

    private fun refreshPermissionStatus() {
        val enabled = isNotifListenerEnabled()
        val connected = OtpNotificationListenerService.isConnected
        if (enabled && connected) {
            tvPermStatus.text = "● Quyền Đọc Thông Báo: ĐÃ BẬT & SẴN SÀNG"
            tvPermStatus.setTextColor(Color.parseColor("#34D399"))
            btnOpenNotifSettings.text = "✓ Đã bật (chạm nếu muốn kiểm tra lại)"
            btnOpenNotifSettings.background = cardBg("#18181B", "#34D399", 8)
            btnOpenNotifSettings.setTextColor(Color.parseColor("#34D399"))
        } else if (enabled) {
            tvPermStatus.text = "● Đã cấp quyền — đang kết nối dịch vụ thông báo..."
            tvPermStatus.setTextColor(Color.parseColor("#FBBF24"))
        } else {
            tvPermStatus.text = "● CHƯA BẬT Quyền Đọc Thông Báo — bấm nút dưới để bật!"
            tvPermStatus.setTextColor(Color.parseColor("#FB7185"))
            btnOpenNotifSettings.text = "⚙ Bật Quyền Đọc Thông Báo ngay"
            btnOpenNotifSettings.background = cardBg("#38BDF8", "#38BDF8", 8)
            btnOpenNotifSettings.setTextColor(Color.parseColor("#09090B"))
        }
    }

    private fun isNotifListenerEnabled(): Boolean {
        val flat = Settings.Secure.getString(contentResolver, "enabled_notification_listeners") ?: return false
        return flat.contains(packageName)
    }

    private fun startWaitingSession(reason: String) {
        uiHandler.removeCallbacks(timerTicker)
        completed = false
        isWaiting = true
        waitStartUptimeMs = SystemClock.uptimeMillis()
        edOtpInput.setText("")
        btnConfirmOtp.isEnabled = false
        tvState.text = "⏳ Đang đợi thông báo Mail / SMS chứa OTP 6 số..."
        tvState.setTextColor(Color.parseColor("#E4E4E7"))
        val gen = OtpRouter.startNewOtpGeneration("otp_test_$reason")
        tvResultLog.text = ""
        appendTestLog("▶ Bắt đầu đợi OTP (đợt #$gen) — hãy gửi mail/SMS có mã 6 số vào máy này!")

        OtpRouter.testOtpListener = { code, source, postedAtWallMs, preview ->
            val recvUptimeMs = SystemClock.uptimeMillis()
            val recvWallMs = System.currentTimeMillis()
            runOnUiThread {
                if (completed) return@runOnUiThread
                val totalToRecvMs = recvUptimeMs - waitStartUptimeMs
                val notifDelayMs = if (postedAtWallMs > 0L) (recvWallMs - postedAtWallMs).coerceAtLeast(0L) else 0L
                appendTestLog("📩 Bắt được OTP [$code] từ $source (trễ đọc thông báo: ${notifDelayMs}ms · chờ: ${totalToRecvMs}ms)")
                if (preview.isNotBlank()) {
                    appendTestLog("   Nội dung: ${preview.replace("\n", " ").take(90)}")
                }
                edOtpInput.setText(code)
                edOtpInput.setSelection(code.length)
                tvState.text = "🔑 Đã tự điền [$code] — bấm Xác nhận sau 60ms..."
                tvState.setTextColor(Color.parseColor("#38BDF8"))
                // Tự bấm Xác nhận sau 60ms giống hệt luồng handleOtpScreen thật
                uiHandler.postDelayed({
                    if (!completed && btnConfirmOtp.isEnabled) {
                        val internalMs = SystemClock.uptimeMillis() - recvUptimeMs + notifDelayMs
                        appendTestLog("⚡ Tốc độ xử lý nội bộ (thông báo → điền + bấm Xác nhận): ${internalMs}ms")
                        btnConfirmOtp.performClick()
                    }
                }, 60L)
            }
        }
        uiHandler.post(timerTicker)
    }

    private fun fireSampleOtpNotification() {
        if (!isNotifListenerEnabled()) {
            Toast.makeText(this, "Hãy bật Quyền Đọc Thông Báo trước!", Toast.LENGTH_LONG).show()
            return
        }
        if (completed) startWaitingSession("sample_notif")
        val sampleCode = "%06d".format(Random.nextInt(100000, 999999))
        val nm = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        val channelId = "ybooking_otp_test"
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val ch = NotificationChannel(channelId, "YBooking Test OTP", NotificationManager.IMPORTANCE_HIGH)
            nm.createNotificationChannel(ch)
        }
        val notif = NotificationCompat.Builder(this, channelId)
            .setSmallIcon(android.R.drawable.ic_dialog_email)
            .setContentTitle("MyVinpearl — Mã xác thực đặt phòng")
            .setContentText("Mã xác thực của Quý khách là $sampleCode. Hiệu lực trong 5 phút.")
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setAutoCancel(true)
            .build()
        appendTestLog("📤 Đã bắn thông báo mẫu chứa mã $sampleCode — chờ OtpNotificationListenerService bắt...")
        nm.notify(9021, notif)
    }

    private fun appendTestLog(line: String) {
        val prev = tvResultLog.text?.toString().orEmpty()
        tvResultLog.text = if (prev.isEmpty()) line else "$prev\n$line"
    }
}

