package com.hoanvuonq.bookingmobile.profile

import android.content.pm.PackageManager
import rikka.shizuku.Shizuku
import java.io.BufferedReader
import java.io.InputStreamReader

/**
 * Tích hợp Shizuku (không cần root, chạy qua Wireless Debugging) để:
 * 1. Tạo đủ 3 profile gốc gắn User 0 (Clone / Work / Private) -> tổng 4 bản độc lập.
 * 2. Nhân bản tức thì BẤT KỲ app nào đã chọn bằng `pm install-existing --user <uid> <pkg>`.
 * 3. Bật 3 cờ Freeform đa cửa sổ 1 chạm.
 */
object ShizukuCloneHelper {

    const val REQ_SHIZUKU_PERMISSION = 9002

    fun isBinderAlive(): Boolean = runCatching { Shizuku.pingBinder() }.getOrDefault(false)

    fun hasPermission(): Boolean {
        if (!isBinderAlive()) return false
        return runCatching {
            Shizuku.checkSelfPermission() == PackageManager.PERMISSION_GRANTED
        }.getOrDefault(false)
    }

    fun requestPermission() {
        if (isBinderAlive() && !hasPermission()) {
            runCatching { Shizuku.requestPermission(REQ_SHIZUKU_PERMISSION) }
        }
    }

    private fun runShell(cmd: String): String {
        val m = Shizuku::class.java.getDeclaredMethod(
            "newProcess",
            Array<String>::class.java,
            Array<String>::class.java,
            String::class.java
        )
        m.isAccessible = true
        val proc = m.invoke(null, arrayOf("sh", "-c", cmd), null, null) as Process
        val out = StringBuilder()
        BufferedReader(InputStreamReader(proc.inputStream)).use { br ->
            var line: String?
            while (br.readLine().also { line = it } != null) {
                out.append(line).append("\n")
            }
        }
        BufferedReader(InputStreamReader(proc.errorStream)).use { br ->
            var line: String?
            while (br.readLine().also { line = it } != null) {
                out.append(line).append("\n")
            }
        }
        proc.waitFor()
        return out.toString().trim()
    }

    /**
     * Nhân bản 1 chạm `packageName` ra tối đa `maxSlots` profile gốc (mặc định 4: User 0 + 3 profile phụ).
     */
    fun cloneAppToFourProfiles(packageName: String, maxSlots: Int = 4, onLog: (String) -> Unit) {
        val targetTotal = maxSlots.coerceIn(1, 4)
        if (!isBinderAlive()) {
            onLog("⚠ Chưa thấy dịch vụ Shizuku đang chạy. Hãy cài & bật Shizuku (qua Gỡ lỗi không dây) trước.")
            return
        }
        if (!hasPermission()) {
            onLog("ℹ Đang xin quyền Shizuku...")
            requestPermission()
            return
        }

        Thread {
            try {
                onLog("⚡ [Shizuku] Bật chế độ Freeform đa cửa sổ...")
                runShell("settings put global enable_freeform_support 1")
                runShell("settings put global force_resizable_activities 1")
                runShell("settings put global enable_non_resizable_multi_window 1")

                val usersOut = runShell("pm list users")
                val existingIds = Regex("UserInfo\\{(\\d+):").findAll(usersOut)
                    .map { it.groupValues[1].toInt() }
                    .toMutableList()

                // Tạo thêm các profile gốc gắn User 0 nếu chưa đủ targetTotal profile (có fallback cho Android 12/13/14)
                val profileTypes = listOf(
                    "android.os.usertype.profile.CLONE" to "CloneApp2",
                    "android.os.usertype.profile.MANAGED" to "WorkApp3",
                    "android.os.usertype.profile.PRIVATE" to "PrivateApp4"
                )
                for ((ptype, pname) in profileTypes) {
                    if (existingIds.size >= targetTotal) break
                    if (!usersOut.contains(pname)) {
                        var cr = runShell("pm create-user --profileOf 0 --user-type $ptype $pname")
                        var m = Regex("id\\s+(\\d+)").find(cr)
                        if (m == null) {
                            // Fallback trên máy Android 12-14 không hỗ trợ PRIVATE/CLONE user-type
                            cr = runShell("pm create-user --profileOf 0 --managed $pname")
                            m = Regex("id\\s+(\\d+)").find(cr)
                        }
                        if (m == null) {
                            cr = runShell("pm create-user $pname")
                            m = Regex("id\\s+(\\d+)").find(cr)
                        }
                        onLog("[Shizuku] Tạo $pname: $cr")
                        if (m != null) {
                            existingIds.add(m.groupValues[1].toInt())
                        }
                    }
                }

                // Khởi chạy và nhân bản sạch `packageName` vào từng profile phụ
                for (uid in existingIds.filter { it != 0 }.take(targetTotal - 1)) {
                    runShell("am start-user $uid")
                    val inst = runShell("pm install-existing --user $uid $packageName")
                    onLog("✓ [User $uid] Nhân bản $packageName: $inst")
                }

                onLog("✔ Hoàn tất nhân bản $packageName ra ${existingIds.size.coerceAtMost(targetTotal)}/$targetTotal profile độc lập! Đang báo về Server...")
            } catch (e: Exception) {
                onLog("✖ [Shizuku] Lỗi: ${e.message}")
            }
        }.start()
    }

    /**
     * Đóng toàn bộ các bản đang mở của `packageName` trên tất cả User Profile (0, 10, 11, 200...).
     */
    fun closeAllInstances(packageName: String, onLog: (String) -> Unit): Boolean {
        if (!isBinderAlive() || !hasPermission()) {
            return false
        }
        Thread {
            try {
                val usersOut = runShell("pm list users")
                val userIds = Regex("UserInfo\\{(\\d+):").findAll(usersOut)
                    .map { it.groupValues[1].toInt() }
                    .toList()
                for (uid in userIds) {
                    runShell("am force-stop --user $uid $packageName")
                }
                onLog("🧹 Đã đóng toàn bộ ${userIds.size} bản $packageName.")
            } catch (e: Exception) {
                onLog("✖ Lỗi đóng app: ${e.message}")
            }
        }.start()
        return true
    }
}

