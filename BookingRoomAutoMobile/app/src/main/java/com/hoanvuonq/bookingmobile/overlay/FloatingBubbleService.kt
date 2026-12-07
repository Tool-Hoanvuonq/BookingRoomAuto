package com.hoanvuonq.bookingmobile.overlay

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Intent
import android.graphics.Color
import android.graphics.PixelFormat
import android.graphics.drawable.GradientDrawable
import android.os.Build
import android.os.IBinder
import android.os.VibrationEffect
import android.os.Vibrator
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.TextView
import androidx.core.app.NotificationCompat
import com.hoanvuonq.bookingmobile.MainActivity
import com.hoanvuonq.bookingmobile.R
import com.hoanvuonq.bookingmobile.accessibility.BookingUiJob
import com.hoanvuonq.bookingmobile.accessibility.MyVinpearlAccessibilityService
import com.hoanvuonq.bookingmobile.bridge.BridgePollerService
import com.hoanvuonq.bookingmobile.profile.ShizukuCloneHelper
import com.hoanvuonq.bookingmobile.profile.WorkProfileManager
import com.hoanvuonq.bookingmobile.window.MultiWindowLauncher
import com.hoanvuonq.bookingmobile.window.SplitMode
import kotlin.math.abs

class FloatingBubbleService : Service() {

    companion object {
        const val CHANNEL_ID = "floating_bubble_channel"
        @Volatile var isRunning = false
        @Volatile var instance: FloatingBubbleService? = null

        fun updateBubbleState(state: String, detail: String = "", vibrate: Boolean = false) {
            instance?.applyStateOnUi(state, detail, vibrate)
        }
    }

    private lateinit var windowManager: WindowManager
    private var rootView: LinearLayout? = null
    private var bubbleBtn: ImageView? = null
    private var menuPanel: LinearLayout? = null
    private var tvInfo: TextView? = null
    private lateinit var params: WindowManager.LayoutParams
    private var isMenuOpen = false

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        instance = this
        isRunning = true
        startForeground(1002, buildNotification())
        windowManager = getSystemService(WINDOW_SERVICE) as WindowManager
        createOverlayBubble()
    }

    override fun onDestroy() {
        isRunning = false
        instance = null
        rootView?.let {
            try {
                windowManager.removeView(it)
            } catch (_: Exception) {}
        }
        super.onDestroy()
    }

    private fun createOverlayBubble() {
        val density = resources.displayMetrics.density
        val sizePx = (56 * density).toInt()

        val container = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_HORIZONTAL
        }

        // Nút bong bóng tròn thương hiệu YUNO TECH
        val bubble = ImageView(this).apply {
            setImageResource(R.drawable.ic_yuno_logo)
            scaleType = ImageView.ScaleType.FIT_CENTER
            val pad = (9 * density).toInt()
            setPadding(pad, pad, pad, pad)
            background = makeCircle("#0B1120", "#F97316")
            elevation = 8 * density
        }
        val bLp = LinearLayout.LayoutParams(sizePx, sizePx)
        container.addView(bubble, bLp)

        // Menu xổ nhanh tối giản kiểu Pro Monochrome (YUNO TECH)
        val menu = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            visibility = View.GONE
            minimumWidth = (188 * density).toInt()
            setPadding((10 * density).toInt(), (10 * density).toInt(), (10 * density).toInt(), (10 * density).toInt())
            background = GradientDrawable().apply {
                setColor(Color.parseColor("#F5111114"))
                cornerRadius = 14 * density
                setStroke((1 * density).toInt(), Color.parseColor("#27272A"))
            }
        }

        val info = TextView(this).apply {
            text = "● YUNO TECH"
            textSize = 11f
            setTextColor(Color.parseColor("#A1A1AA"))
            setPadding((2 * density).toInt(), 0, 0, (6 * density).toInt())
        }
        menu.addView(info)

        fun makeMenuBtn(label: String, bgHex: String, fgHex: String, strokeHex: String? = null, onClick: () -> Unit): TextView {
            return TextView(this).apply {
                text = label
                textSize = 12f
                setTextColor(Color.parseColor(fgHex))
                gravity = Gravity.CENTER
                setPadding((12 * density).toInt(), (9 * density).toInt(), (12 * density).toInt(), (9 * density).toInt())
                background = GradientDrawable().apply {
                    setColor(Color.parseColor(bgHex))
                    cornerRadius = 8 * density
                    if (strokeHex != null) setStroke((1 * density).toInt(), Color.parseColor(strokeHex))
                }
                layoutParams = LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT,
                    LinearLayout.LayoutParams.WRAP_CONTENT
                ).apply { topMargin = (6 * density).toInt() }
                setOnClickListener { onClick() }
            }
        }

        val prefs = getSharedPreferences("booking_companion", MODE_PRIVATE)

        menu.addView(makeMenuBtn("Chạy / Điền ngay", "#F97316", "#FFFFFF") {
            if (MyVinpearlAccessibilityService.pendingJob == null) {
                MyVinpearlAccessibilityService.pendingJob = BookingUiJob(
                    lastName = "Bui",
                    firstName = "Xuan Toan",
                    email = "toanprosimex@gmail.com",
                    phone = "0969061972",
                    hotelName = "Vinpearl"
                )
            }
            val pkg = prefs.getString("target_package", WorkProfileManager.PKG_MYVINPEARL)
                ?: WorkProfileManager.PKG_MYVINPEARL
            val launch = packageManager.getLaunchIntentForPackage(pkg)
            if (launch != null) {
                launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP)
                startActivity(launch)
            }
            toggleMenu(false)
        })

        menu.addView(makeMenuBtn("Chia lại 4 màn", "#18181B", "#FAFAFA", "#27272A") {
            val pkg = prefs.getString("target_package", WorkProfileManager.PKG_MYVINPEARL)
                ?: WorkProfileManager.PKG_MYVINPEARL
            MultiWindowLauncher.launchAllInSplitWindows(this, pkg, SplitMode.GRID_FREEFORM) { msg ->
                BridgePollerService.onLogCallback?.invoke(msg)
            }
            toggleMenu(false)
        })

        menu.addView(makeMenuBtn("Đóng tất cả App", "#1C1214", "#F87171", "#451A1E") {
            val pkg = prefs.getString("target_package", WorkProfileManager.PKG_MYVINPEARL)
                ?: WorkProfileManager.PKG_MYVINPEARL
            val closedByShizuku = ShizukuCloneHelper.closeAllInstances(pkg) { msg ->
                BridgePollerService.onLogCallback?.invoke(msg)
            }
            val home = Intent(Intent.ACTION_MAIN).apply {
                addCategory(Intent.CATEGORY_HOME)
                flags = Intent.FLAG_ACTIVITY_NEW_TASK
            }
            startActivity(home)
            val back = Intent(this, MainActivity::class.java).apply {
                flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP
            }
            startActivity(back)
            BridgePollerService.onLogCallback?.invoke(
                if (closedByShizuku) "Đã đóng toàn bộ bản $pkg."
                else "Đã thu gọn tất cả cửa sổ."
            )
            toggleMenu(false)
        })

        menu.addView(makeMenuBtn("Ẩn bong bóng", "#18181B", "#A1A1AA", "#27272A") {
            stopSelf()
        })

        val mLp = LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.WRAP_CONTENT,
            LinearLayout.LayoutParams.WRAP_CONTENT
        ).apply { topMargin = (6 * density).toInt() }
        container.addView(menu, mLp)

        val overlayType = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
        } else {
            @Suppress("DEPRECATION")
            WindowManager.LayoutParams.TYPE_PHONE
        }

        params = WindowManager.LayoutParams(
            WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.WRAP_CONTENT,
            overlayType,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE,
            PixelFormat.TRANSLUCENT
        ).apply {
            gravity = Gravity.TOP or Gravity.START
            x = (16 * density).toInt()
            y = (220 * density).toInt()
        }

        // Kéo thả mượt + chạm để mở/đóng menu
        var startX = 0
        var startY = 0
        var touchX = 0f
        var touchY = 0f
        bubble.setOnTouchListener { _, event ->
            when (event.action) {
                MotionEvent.ACTION_DOWN -> {
                    startX = params.x
                    startY = params.y
                    touchX = event.rawX
                    touchY = event.rawY
                    true
                }
                MotionEvent.ACTION_MOVE -> {
                    params.x = startX + (event.rawX - touchX).toInt()
                    params.y = startY + (event.rawY - touchY).toInt()
                    windowManager.updateViewLayout(container, params)
                    true
                }
                MotionEvent.ACTION_UP -> {
                    val dx = abs(event.rawX - touchX)
                    val dy = abs(event.rawY - touchY)
                    if (dx < 12 && dy < 12) {
                        toggleMenu(!isMenuOpen)
                    }
                    true
                }
                else -> false
            }
        }

        rootView = container
        bubbleBtn = bubble
        menuPanel = menu
        tvInfo = info
        windowManager.addView(container, params)
    }

    private fun toggleMenu(open: Boolean) {
        isMenuOpen = open
        menuPanel?.visibility = if (open) View.VISIBLE else View.GONE
    }

    private fun applyStateOnUi(state: String, detail: String, vibrate: Boolean) {
        rootView?.post {
            when (state) {
                "HUNTING", "RUNNING" -> {
                    bubbleBtn?.background = makeCircle("#0B1120", "#38BDF8")
                    tvInfo?.text = detail.ifEmpty { "⚡ Đang chạy..." }
                }
                "FOUND", "DONE" -> {
                    bubbleBtn?.background = makeCircle("#0B1120", "#10B981")
                    tvInfo?.text = detail.ifEmpty { "✓ HOÀN TẤT!" }
                    if (vibrate) triggerVibrate()
                }
                else -> {
                    bubbleBtn?.background = makeCircle("#0B1120", "#F97316")
                    tvInfo?.text = detail.ifEmpty {
                        if (BridgePollerService.isRunning) "● YUNO Bridge: Online" else "● YUNO: Sẵn sàng"
                    }
                }
            }
        }
    }

    private fun triggerVibrate() {
        try {
            @Suppress("DEPRECATION")
            val vib = getSystemService(VIBRATOR_SERVICE) as Vibrator
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                vib.vibrate(VibrationEffect.createWaveform(longArrayOf(0, 180, 90, 260), -1))
            } else {
                @Suppress("DEPRECATION")
                vib.vibrate(300)
            }
        } catch (_: Exception) {}
    }

    private fun makeCircle(fillHex: String, strokeHex: String): GradientDrawable {
        val density = resources.displayMetrics.density
        return GradientDrawable().apply {
            shape = GradientDrawable.OVAL
            setColor(Color.parseColor(fillHex))
            setStroke((2 * density).toInt(), Color.parseColor(strokeHex))
        }
    }

    private fun buildNotification(): Notification {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val ch = NotificationChannel(CHANNEL_ID, "Floating Assistive Bubble", NotificationManager.IMPORTANCE_LOW)
            getSystemService(NotificationManager::class.java).createNotificationChannel(ch)
        }
        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setContentTitle("BookingRoomAuto Bubble")
            .setContentText("Nút nổi đang hoạt động trên màn hình")
            .setSmallIcon(android.R.drawable.ic_menu_view)
            .setOngoing(true)
            .build()
    }
}

