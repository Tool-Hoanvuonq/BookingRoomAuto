package com.hoanvuonq.bookingmobile.window

import android.app.ActivityOptions
import android.content.Context
import android.content.Intent
import android.content.pm.LauncherApps
import android.graphics.Rect
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.provider.Settings
import android.view.WindowManager
import com.hoanvuonq.bookingmobile.accessibility.MyVinpearlAccessibilityService
import com.hoanvuonq.bookingmobile.profile.AppProfileSlot
import com.hoanvuonq.bookingmobile.profile.WorkProfileManager

enum class SplitMode {
    SPLIT_2_VERTICAL,   // Chia đôi Trên / Dưới (App chính + Work Profile)
    GRID_FREEFORM       // Chia lưới 2-4 ô Freeform (Pop-up View / Samsung Labs / Emulator Freeform)
}

/**
 * Bộ phóng ứng dụng đa cửa sổ: tự tính tọa độ chia màn hình và mở đồng loạt App chính + các bản Work Profile.
 */
object MultiWindowLauncher {

    fun getScreenRect(context: Context): Rect {
        val wm = context.getSystemService(Context.WINDOW_SERVICE) as WindowManager
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            wm.currentWindowMetrics.bounds
        } else {
            val dm = context.resources.displayMetrics
            Rect(0, 0, dm.widthPixels, dm.heightPixels)
        }
    }

    /**
     * Tính khung tọa độ Rect cho từng slot theo chế độ chia màn hình.
     */
    fun computeSlotBounds(screen: Rect, slotIndex: Int, totalSlots: Int, mode: SplitMode): Rect {
        val w = screen.width()
        val h = screen.height()
        val topInset = (h * 0.04f).toInt()
        val usableH = h - topInset
        val pad = 10

        return when (mode) {
            SplitMode.SPLIT_2_VERTICAL -> {
                val halfH = usableH / 2
                if (slotIndex % 2 == 0) {
                    Rect(pad, topInset + pad, w - pad, topInset + halfH - pad)
                } else {
                    Rect(pad, topInset + halfH + pad, w - pad, h - pad)
                }
            }
            SplitMode.GRID_FREEFORM -> {
                if (w > h) {
                    // Màn hình ngang (Landscape): xếp 4 cột dọc đều nhau 100%
                    val cols = 4
                    val colW = w / cols
                    val cIdx = slotIndex % cols
                    Rect(cIdx * colW + pad, topInset + pad, (cIdx + 1) * colW - pad, h - pad)
                } else {
                    // Màn hình dọc (Portrait): chia 4 ô lưới 2x2 đều nhau 100%
                    val halfW = w / 2
                    val halfH = usableH / 2
                    when (slotIndex % 4) {
                        0 -> Rect(pad, topInset + pad, halfW - pad, topInset + halfH - pad)
                        1 -> Rect(halfW + pad, topInset + pad, w - pad, topInset + halfH - pad)
                        2 -> Rect(pad, topInset + halfH + pad, halfW - pad, h - pad)
                        else -> Rect(halfW + pad, topInset + halfH + pad, w - pad, h - pad)
                    }
                }
            }
        }
    }

    /**
     * Phóng đồng loạt tất cả các bản cài của `targetPackage` (App chính + các Profile nhân bản) vào từng ô.
     */
    fun launchAllInSplitWindows(
        context: Context,
        targetPackage: String,
        mode: SplitMode,
        onLog: (String) -> Unit
    ): Int {
        val slots = WorkProfileManager.scanAppSlots(context, targetPackage)
            .filter { it.installed && it.componentName != null }
        if (slots.isEmpty()) {
            onLog("⚠ Chưa tìm thấy bản cài nào của $targetPackage.")
            return 0
        }

        val screen = getScreenRect(context)
        val launcherApps = context.getSystemService(Context.LAUNCHER_APPS_SERVICE) as LauncherApps
        val handler = Handler(Looper.getMainLooper())

        // Chế độ Chia 2 màn chuẩn OS (hoạt động trên cả Xiaomi/Samsung dù chưa bật Freeform)
        if (mode == SplitMode.SPLIT_2_VERTICAL && slots.size >= 2 && MyVinpearlAccessibilityService.isConnected) {
            val s1 = slots[0]
            val s2 = slots[1]
            onLog("⚡ Tự động Chia đôi màn hình chuẩn OS: ${s1.label} + ${s2.label}...")
            launchNormalSlot(launcherApps, s1, onLog)
            handler.postDelayed({
                val ok = MyVinpearlAccessibilityService.triggerToggleSplitScreen()
                onLog(if (ok) "⊞ Đã kích hoạt Chia đôi màn hình (Trợ năng)..." else "⚠ Máy không hỗ trợ TOGGLE_SPLIT_SCREEN")
            }, 800L)
            handler.postDelayed({
                launchNormalSlot(launcherApps, s2, onLog)
                onLog("✓ Đã ghim ${s2.label} vào nửa dưới màn hình!")
            }, 1500L)
            return 2
        }

        onLog("⚡ Đang mở ${slots.size} bản $targetPackage (${mode.name}) trên ${screen.width()}x${screen.height()}...")

        slots.forEachIndexed { idx, slot ->
            val bounds = computeSlotBounds(screen, idx, slots.size, mode)
            handler.postDelayed({
                launchSingleSlot(launcherApps, slot, bounds, onLog)
            }, idx * 180L)
        }
        return slots.size
    }

    private fun launchNormalSlot(
        launcherApps: LauncherApps,
        slot: AppProfileSlot,
        onLog: (String) -> Unit
    ) {
        val comp = slot.componentName ?: return
        try {
            val opts = ActivityOptions.makeBasic().apply {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
                    runCatching {
                        setPendingIntentBackgroundActivityStartMode(
                            ActivityOptions.MODE_BACKGROUND_ACTIVITY_START_ALLOWED
                        )
                    }
                }
            }
            launcherApps.startMainActivity(comp, slot.userHandle, null, opts.toBundle())
            onLog("✓ Đã mở ${slot.label}")
        } catch (e: Exception) {
            onLog("✖ Lỗi mở ${slot.label}: ${e.message}")
        }
    }

    private fun launchSingleSlot(
        launcherApps: LauncherApps,
        slot: AppProfileSlot,
        bounds: Rect,
        onLog: (String) -> Unit
    ) {
        val comp = slot.componentName ?: return
        try {
            val opts = ActivityOptions.makeBasic().apply {
                setLaunchBounds(bounds)
                runCatching {
                    val m = ActivityOptions::class.java.getMethod("setLaunchWindowingMode", Int::class.javaPrimitiveType)
                    m.invoke(this, 5)
                }
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
                    runCatching {
                        setPendingIntentBackgroundActivityStartMode(
                            ActivityOptions.MODE_BACKGROUND_ACTIVITY_START_ALLOWED
                        )
                    }
                }
            }
            launcherApps.startMainActivity(comp, slot.userHandle, bounds, opts.toBundle())
            onLog("✓ Đã mở ${slot.label} (Freeform) → [${bounds.left},${bounds.top} → ${bounds.right},${bounds.bottom}]")
        } catch (e: Exception) {
            onLog("✖ Lỗi mở ${slot.label}: ${e.message}")
        }
    }

    /**
     * Mở nhanh Cài đặt Nhà phát triển để bật "Force activities to be resizable" & "Enable freeform windows".
     */
    fun openMultiWindowSettings(context: Context) {
        val devIntent = Intent(Settings.ACTION_APPLICATION_DEVELOPMENT_SETTINGS).apply {
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        }
        runCatching {
            context.startActivity(devIntent)
        }.onFailure {
            val fallback = Intent(Settings.ACTION_SETTINGS).apply {
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            context.startActivity(fallback)
        }
    }
}

