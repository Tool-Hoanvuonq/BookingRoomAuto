package com.hoanvuonq.bookingmobile.profile

import android.app.admin.DeviceAdminReceiver
import android.app.admin.DevicePolicyManager
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.widget.Toast

/**
 * Receiver chuẩn Android Managed Profile (cơ chế tương tự Island / Shelter).
 * Không ảo hóa APK — tạo Work Profile cấp hệ điều hành để giữ 100% chữ ký gốc & Play Integrity.
 */
class WorkProfileReceiver : DeviceAdminReceiver() {

    override fun onProfileProvisioningComplete(context: Context, intent: Intent) {
        super.onProfileProvisioningComplete(context, intent)
        val dpm = context.getSystemService(Context.DEVICE_POLICY_SERVICE) as DevicePolicyManager
        val admin = getComponentName(context)

        try {
            dpm.setProfileName(admin, "BookingRoomAuto Space")
            dpm.setProfileEnabled(admin)
            // Mở sẵn quyền bật các app hệ thống cần thiết (Google Play Store) trong Work Profile
            runCatching { dpm.enableSystemApp(admin, "com.android.vending") }
        } catch (_: Exception) {
        }

        Toast.makeText(
            context,
            "Đã tạo xong Không gian Work Profile! Mở CH Play trong hồ sơ mới để cài MyVinpearl.",
            Toast.LENGTH_LONG
        ).show()

        val launch = Intent(context, com.hoanvuonq.bookingmobile.MainActivity::class.java).apply {
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        }
        context.startActivity(launch)
    }

    companion object {
        fun getComponentName(context: Context): ComponentName {
            return ComponentName(context.applicationContext, WorkProfileReceiver::class.java)
        }
    }
}

