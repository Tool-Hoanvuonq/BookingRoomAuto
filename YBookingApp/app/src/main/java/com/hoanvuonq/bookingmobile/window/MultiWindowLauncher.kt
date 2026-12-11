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

    fun getUsableScreenRect(context: Context): Rect {
        val wm = context.getSystemService(Context.WINDOW_SERVICE) as WindowManager
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            val metrics = wm.currentWindowMetrics
            val bounds = metrics.bounds
            val insets = metrics.windowInsets.getInsetsIgnoringVisibility(
                android.view.WindowInsets.Type.systemBars()
            )
            return Rect(
                bounds.left + insets.left,
                bounds.top + insets.top,
                bounds.right - insets.right,
                bounds.bottom - insets.bottom
            )
        }
        val dm = context.resources.displayMetrics
        val topEst = (dm.heightPixels * 0.04f).toInt()
        val botEst = (dm.heightPixels * 0.05f).toInt()
        return Rect(0, topEst, dm.widthPixels, dm.heightPixels - botEst)
    }

    /**
     * Tính khung tọa độ Rect cho từng slot theo chế độ chia màn hình (chừa sẵn thanh trạng thái & điều hướng).
     */
    fun computeSlotBounds(screen: Rect, slotIndex: Int, mode: SplitMode): Rect {
        val w = screen.width()
        val h = screen.height()
        val left0 = screen.left
        val top0 = screen.top
        val pad = 8

        return when (mode) {
            SplitMode.SPLIT_2_VERTICAL -> {
                val halfH = h / 2
                if (slotIndex % 2 == 0) {
                    Rect(left0 + pad, top0 + pad, left0 + w - pad, top0 + halfH - pad)
                } else {
                    Rect(left0 + pad, top0 + halfH + pad, left0 + w - pad, top0 + h - pad)
                }
            }
            SplitMode.GRID_FREEFORM -> {
                if (w > h) {
                    // Màn hình ngang (Landscape): xếp 4 cột dọc đều nhau 100%
                    val cols = 4
                    val colW = w / cols
                    val cIdx = slotIndex % cols
                    Rect(left0 + cIdx * colW + pad, top0 + pad, left0 + (cIdx + 1) * colW - pad, top0 + h - pad)
                } else {
                    // Màn hình dọc (Portrait): chia 4 ô lưới 2x2 đều nhau 100%, không đè thanh điều hướng đáy
                    val halfW = w / 2
                    val halfH = h / 2
                    when (slotIndex % 4) {
                        0 -> Rect(left0 + pad, top0 + pad, left0 + halfW - pad, top0 + halfH - pad)
                        1 -> Rect(left0 + halfW + pad, top0 + pad, left0 + w - pad, top0 + halfH - pad)
                        2 -> Rect(left0 + pad, top0 + halfH + pad, left0 + halfW - pad, top0 + h - pad)
                        else -> Rect(left0 + halfW + pad, top0 + halfH + pad, left0 + w - pad, top0 + h - pad)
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
            .take(4)
        if (slots.isEmpty()) {
            onLog("⚠ Chưa tìm thấy bản cài nào của $targetPackage.")
            return 0
        }

        val screen = getUsableScreenRect(context)
        val launcherApps = context.getSystemService(Context.LAUNCHER_APPS_SERVICE) as LauncherApps
        val handler = Handler(Looper.getMainLooper())

        // Nếu có đúng 2 bản và Trợ năng đang bật -> luôn ưu tiên Chia đôi 50/50 chuẩn OS (không bao giờ che nhau)
        val useNativeSplit2 = (slots.size == 2 && MyVinpearlAccessibilityService.isConnected) ||
            (mode == SplitMode.SPLIT_2_VERTICAL && slots.size >= 2 && MyVinpearlAccessibilityService.isConnected)
        if (useNativeSplit2) {
            val s1 = slots[0]
            val s2 = slots[1]
            onLog("⚡ Chia đôi 50/50 chuẩn OS (không che nút): ${s1.label} + ${s2.label}...")
            launchNormalSlot(launcherApps, s1, onLog)
            handler.postDelayed({
                val ok = MyVinpearlAccessibilityService.triggerToggleSplitScreen()
                onLog(if (ok) "⊞ Đã kích hoạt Chia đôi màn hình (Trợ năng)..." else "⚠ Máy không hỗ trợ TOGGLE_SPLIT_SCREEN")
            }, 850L)
            handler.postDelayed({
                launchNormalSlot(launcherApps, s2, onLog)
                onLog("✓ Đã ghim ${s2.label} vào nửa dưới màn hình!")
            }, 1600L)
            return 2
        }

        onLog("⚡ Đang mở ${slots.size} bản $targetPackage (${mode.name}) trên vùng hiển thị ${screen.width()}x${screen.height()}...")

        // Stagger 350ms mỗi cửa sổ để Android 14/15 không drop setLaunchBounds khi phóng 4 bản liên tiếp
        slots.forEachIndexed { idx, slot ->
            val bounds = computeSlotBounds(screen, idx, mode)
            handler.postDelayed({
                launchSingleSlot(launcherApps, slot, bounds, onLog)
            }, idx * 350L)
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
            // Dùng Public API setLaunchBounds (API 24+), không dùng reflection @hide setLaunchWindowingMode
            val opts = ActivityOptions.makeBasic().apply {
                setLaunchBounds(bounds)
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
                    runCatching {
                        setPendingIntentBackgroundActivityStartMode(
                            ActivityOptions.MODE_BACKGROUND_ACTIVITY_START_ALLOWED
                        )
                    }
                }
            }
            launcherApps.startMainActivity(comp, slot.userHandle, bounds, opts.toBundle())
            onLog("✓ Đã mở ${slot.label} → [${bounds.left},${bounds.top} → ${bounds.right},${bounds.bottom}]")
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

