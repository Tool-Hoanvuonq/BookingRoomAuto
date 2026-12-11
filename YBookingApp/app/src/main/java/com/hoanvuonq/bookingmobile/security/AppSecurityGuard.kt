package com.hoanvuonq.bookingmobile.security

import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import android.os.Debug
import java.io.File
import java.net.InetSocketAddress
import java.net.Socket
import java.security.MessageDigest

data class SecurityCheckResult(
    val isSafe: Boolean,
    val threatType: String = "",
    val details: String = ""
)

/**
 * Lá chắn chống crack / chống dịch ngược / chống repack APK cho YUNO Booking Companion:
 * 1. Kiểm tra tên gói chuẩn & chữ ký APK SHA-256 (chống sửa APK / ký lại cert).
 * 2. Bẫy Debugger & TracerPid (/proc/self/status).
 * 3. Bẫy Frida Server (cổng 27042) & thư viện hook (/proc/self/maps: frida, gadget, xposed, lsposed).
 */
object AppSecurityGuard {

    private const val EXPECTED_PKG = "com.hoanvuonq.bookingmobile"
    // Khi build bản Release ký keystore riêng, dán SHA-256 chữ ký release vào đây để khóa cứng chống repack
    private const val EXPECTED_RELEASE_CERT_SHA256 = ""

    fun runChecks(context: Context): SecurityCheckResult {
        if (context.packageName != EXPECTED_PKG) {
            return SecurityCheckResult(false, "APP_REPACKAGED", "Package bị đổi thành ${context.packageName}")
        }

        if (EXPECTED_RELEASE_CERT_SHA256.isNotEmpty()) {
            val certHash = getSigningCertSha256(context)
            if (!certHash.equals(EXPECTED_RELEASE_CERT_SHA256, ignoreCase = true)) {
                return SecurityCheckResult(false, "APP_SIGNATURE_TAMPER", "Chữ ký APK không khớp bản gốc ($certHash)")
            }
        }

        if (Debug.isDebuggerConnected() || Debug.waitingForDebugger()) {
            return SecurityCheckResult(false, "APP_DEBUGGER", "Phát hiện Android Debugger đang đính kèm")
        }

        val tracerPid = readTracerPid()
        if (tracerPid > 0) {
            return SecurityCheckResult(false, "APP_TRACER_PID", "Phát hiện TracerPid=$tracerPid đang gắn vào tiến trình")
        }

        if (isFridaPortOpen()) {
            return SecurityCheckResult(false, "APP_FRIDA_PORT", "Phát hiện Frida Server đang mở cổng 127.0.0.1:27042")
        }

        val injectedLib = scanMapsForHooks()
        if (injectedLib != null) {
            return SecurityCheckResult(false, "APP_HOOK_INJECTED", "Phát hiện thư viện hook trong RAM: $injectedLib")
        }

        return SecurityCheckResult(true)
    }

    fun getSigningCertSha256(context: Context): String {
        return runCatching {
            val pm = context.packageManager
            val sigBytes = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
                val pi = pm.getPackageInfo(context.packageName, PackageManager.GET_SIGNING_CERTIFICATES)
                pi.signingInfo?.apkContentsSigners?.firstOrNull()?.toByteArray()
            } else {
                @Suppress("DEPRECATION")
                val pi = pm.getPackageInfo(context.packageName, PackageManager.GET_SIGNATURES)
                @Suppress("DEPRECATION")
                pi.signatures?.firstOrNull()?.toByteArray()
            } ?: return ""
            val digest = MessageDigest.getInstance("SHA-256").digest(sigBytes)
            digest.joinToString("") { "%02X".format(it) }
        }.getOrDefault("")
    }

    private fun readTracerPid(): Int {
        return runCatching {
            File("/proc/self/status").useLines { lines ->
                val line = lines.firstOrNull { it.startsWith("TracerPid:") } ?: return 0
                line.substringAfter(":").trim().toIntOrNull() ?: 0
            }
        }.getOrDefault(0)
    }

    private fun isFridaPortOpen(): Boolean {
        return runCatching {
            Socket().use { s ->
                s.connect(InetSocketAddress("127.0.0.1", 27042), 120)
                true
            }
        }.getOrDefault(false)
    }

    private fun scanMapsForHooks(): String? {
        val markers = listOf("frida", "gadget", "xposed", "lsposed", "edxposed", "substrate")
        return runCatching {
            File("/proc/self/maps").useLines { lines ->
                for (l in lines) {
                    val low = l.lowercase()
                    val hit = markers.firstOrNull { low.contains(it) }
                    if (hit != null) return hit
                }
                null
            }
        }.getOrNull()
    }
}

