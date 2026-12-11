package com.hoanvuonq.bookingmobile.profile

import android.app.Activity
import android.app.admin.DevicePolicyManager
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.pm.LauncherApps
import android.content.pm.PackageManager
import android.graphics.drawable.Drawable
import android.net.Uri
import android.os.Build
import android.os.UserHandle
import android.os.UserManager

data class InstalledAppOption(
    val appName: String,
    val packageName: String,
    val icon: Drawable? = null
) {
    override fun toString(): String = "$appName  ($packageName)"
}

data class AppProfileSlot(
    val slotIndex: Int,
    val label: String,
    val userHandle: UserHandle,
    val componentName: ComponentName?,
    val installed: Boolean
)

/**
 * Quản lý không gian nhân bản chuẩn OS (Work/Clone/Private Profile) cho BẤT KỲ app nào người dùng chọn.
 */
object WorkProfileManager {

    const val PKG_MYVINPEARL = "net.cloudhms.booking.vinpearl"
    const val REQ_PROVISION_MANAGED_PROFILE = 9001

    fun isWorkProfileSupported(context: Context): Boolean {
        return context.packageManager.hasSystemFeature(PackageManager.FEATURE_MANAGED_USERS)
    }

    fun getAllProfiles(context: Context): List<UserHandle> {
        val um = context.getSystemService(Context.USER_SERVICE) as UserManager
        return um.userProfiles ?: emptyList()
    }

    fun hasSecondaryProfile(context: Context): Boolean {
        return getAllProfiles(context).size > 1
    }

    /**
     * Liệt kê các ứng dụng có giao diện trên máy để người dùng chọn tự do để nhân bản & chia màn.
     * Ưu tiên đẩy MyVinpearl và app bên thứ 3 lên đầu danh sách.
     */
    fun listSelectableApps(context: Context): List<InstalledAppOption> {
        val pm = context.packageManager
        val mainIntent = Intent(Intent.ACTION_MAIN, null).apply {
            addCategory(Intent.CATEGORY_LAUNCHER)
        }
        val resolved = pm.queryIntentActivities(mainIntent, 0)
        val seen = HashSet<String>()
        val list = mutableListOf<InstalledAppOption>()

        val ignorePrefixes = listOf(
            "com.mumu.",
            "com.netease.mumu",
            "com.nemu.",
            "com.android.documentsui",
            "com.android.camera2"
        )
        for (ri in resolved) {
            val pkg = ri.activityInfo?.packageName ?: continue
            if (pkg == context.packageName || !seen.add(pkg)) continue
            if (ignorePrefixes.any { pkg.startsWith(it) }) continue
            val label = ri.loadLabel(pm)?.toString()?.trim().takeUnless { it.isNullOrEmpty() } ?: pkg
            val icon = runCatching { ri.loadIcon(pm) }.getOrNull()
            list.add(InstalledAppOption(label, pkg, icon))
        }

        // Ưu tiên MyVinpearl -> app người dùng cài (khác com.android / com.google) -> còn lại
        return list.sortedWith(
            compareBy<InstalledAppOption>(
                { if (it.packageName == PKG_MYVINPEARL) 0 else if (!it.packageName.startsWith("com.android.") && !it.packageName.startsWith("com.google.")) 1 else 2 },
                { it.appName.lowercase() }
            )
        )
    }

    /**
     * Quét tất cả các User Profile cấp hệ điều hành để tìm các bản cài của `targetPackage`.
     */
    fun scanAppSlots(context: Context, targetPackage: String = PKG_MYVINPEARL): List<AppProfileSlot> {
        val launcherApps = context.getSystemService(Context.LAUNCHER_APPS_SERVICE) as LauncherApps
        val profiles = getAllProfiles(context)
        val result = mutableListOf<AppProfileSlot>()

        profiles.forEachIndexed { idx, userHandle ->
            val activities = runCatching {
                launcherApps.getActivityList(targetPackage, userHandle)
            }.getOrDefault(emptyList())

            val comp = activities.firstOrNull()?.componentName
            val label = when (idx) {
                0 -> "App 1 · Chính (Mainland)"
                1 -> "App 2 · Clone / Work Profile"
                2 -> "App 3 · Work / Profile phụ #2"
                else -> "App ${idx + 1} · Private / Profile #$idx"
            }
            result.add(
                AppProfileSlot(
                    slotIndex = idx + 1,
                    label = label,
                    userHandle = userHandle,
                    componentName = comp,
                    installed = comp != null
                )
            )
        }
        return result
    }

    fun resolveAppName(context: Context, packageName: String): String {
        if (packageName == PKG_MYVINPEARL) return "MyVinpearl"
        return runCatching {
            val pm = context.packageManager
            val ai = pm.getApplicationInfo(packageName, 0)
            pm.getApplicationLabel(ai)?.toString()?.trim().takeUnless { it.isNullOrEmpty() }
        }.getOrNull() ?: packageName.substringAfterLast('.')
    }

    fun requestCreateWorkProfile(activity: Activity): Pair<Boolean, String> {
        if (!isWorkProfileSupported(activity)) {
            return false to "Thiết bị/giả lập này không bật tính năng Managed Profile (Work Profile)."
        }
        if (hasSecondaryProfile(activity)) {
            return false to "Máy đã có sẵn profile phụ rồi — dùng 'Nhân bản App (USB)' trên Tool PC để nhân bản app đã chọn."
        }

        val intent = Intent(DevicePolicyManager.ACTION_PROVISION_MANAGED_PROFILE).apply {
            putExtra(
                DevicePolicyManager.EXTRA_PROVISIONING_DEVICE_ADMIN_COMPONENT_NAME,
                WorkProfileReceiver.getComponentName(activity)
            )
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                putExtra(DevicePolicyManager.EXTRA_PROVISIONING_SKIP_ENCRYPTION, true)
            }
        }

        return if (intent.resolveActivity(activity.packageManager) != null) {
            activity.startActivityForResult(intent, REQ_PROVISION_MANAGED_PROFILE)
            true to "Đang mở trình tạo Work Profile chuẩn Android..."
        } else {
            false to "ROM hiện tại không có Activity tạo Managed Profile."
        }
    }

    fun openPlayStoreForPackage(context: Context, packageName: String) {
        val marketIntent = Intent(Intent.ACTION_VIEW, Uri.parse("market://details?id=$packageName")).apply {
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        }
        runCatching {
            context.startActivity(marketIntent)
        }.onFailure {
            val webIntent = Intent(
                Intent.ACTION_VIEW,
                Uri.parse("https://play.google.com/store/apps/details?id=$packageName")
            ).apply {
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            context.startActivity(webIntent)
        }
    }
}
