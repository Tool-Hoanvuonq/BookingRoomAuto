package com.hoanvuonq.bookingmobile

import android.app.AlertDialog
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.AdapterView
import android.widget.BaseAdapter
import android.widget.Button
import android.widget.EditText
import android.widget.ImageView
import android.widget.Spinner
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.appcompat.app.AppCompatDelegate
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import com.google.gson.Gson
import com.google.gson.JsonParser
import com.hoanvuonq.bookingmobile.accessibility.MyVinpearlAccessibilityService
import com.hoanvuonq.bookingmobile.bridge.BridgePollerService
import com.hoanvuonq.bookingmobile.overlay.FloatingBubbleService
import com.hoanvuonq.bookingmobile.profile.InstalledAppOption
import com.hoanvuonq.bookingmobile.profile.WorkProfileManager
import com.hoanvuonq.bookingmobile.security.AppSecurityGuard
import com.hoanvuonq.bookingmobile.window.MultiWindowLauncher
import com.hoanvuonq.bookingmobile.window.SplitMode
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.concurrent.TimeUnit

class MainActivity : AppCompatActivity() {

    companion object {
        const val DEFAULT_CLOUD_SERVER = "https://server-my-vinpearl.vercel.app"
        @Volatile var foregroundActivity: MainActivity? = null
    }

    private lateinit var spTargetApp: Spinner
    private lateinit var edLicenseKey: EditText
    private lateinit var tvLicenseStatus: TextView
    private lateinit var edDeviceId: EditText
    private lateinit var tvServerConnStatus: TextView
    private lateinit var tvBadgeShizuku: TextView
    private lateinit var tvBadgeAcc: TextView
    private lateinit var tvBadgeBridge: TextView
    private lateinit var slotChips: List<TextView>
    private lateinit var tvLog: TextView
    private var appOptions: List<InstalledAppOption> = emptyList()
    private var selectedPackage: String = WorkProfileManager.PKG_MYVINPEARL
    private var hiddenServerUrl: String = DEFAULT_CLOUD_SERVER
    private var isLicenseValid: Boolean = false
    private var maxAllowedSlots: Int = 4
    private var tamperBlocked: Boolean = false
    private val prefs by lazy { getSharedPreferences("booking_companion", MODE_PRIVATE) }
    private val httpClient by lazy {
        OkHttpClient.Builder()
            .connectTimeout(6, TimeUnit.SECONDS)
            .readTimeout(12, TimeUnit.SECONDS)
            .build()
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        AppCompatDelegate.setDefaultNightMode(AppCompatDelegate.MODE_NIGHT_YES)
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)

        // Tự động chừa tai thỏ / thanh trạng thái / thanh điều hướng trên mọi máy Android 8 -> 15
        val rootContent = findViewById<View>(R.id.rootContent)
        val basePadH = (16 * resources.displayMetrics.density).toInt()
        val basePadV = (14 * resources.displayMetrics.density).toInt()
        ViewCompat.setOnApplyWindowInsetsListener(rootContent) { v, insets ->
            val sys = insets.getInsets(WindowInsetsCompat.Type.systemBars())
            v.setPadding(basePadH + sys.left, basePadV + sys.top, basePadH + sys.right, basePadV + sys.bottom)
            insets
        }

        spTargetApp = findViewById(R.id.spTargetApp)
        edLicenseKey = findViewById(R.id.edLicenseKey)
        tvLicenseStatus = findViewById(R.id.tvLicenseStatus)
        edDeviceId = findViewById(R.id.edDeviceId)
        tvServerConnStatus = findViewById(R.id.tvServerConnStatus)
        tvBadgeShizuku = findViewById(R.id.tvBadgeShizuku)
        tvBadgeAcc = findViewById(R.id.tvBadgeAcc)
        tvBadgeBridge = findViewById(R.id.tvBadgeBridge)
        slotChips = listOf(
            findViewById(R.id.tvSlot1),
            findViewById(R.id.tvSlot2),
            findViewById(R.id.tvSlot3),
            findViewById(R.id.tvSlot4)
        )
        tvLog = findViewById(R.id.tvLog)

        val currentUid = android.os.Process.myUserHandle().hashCode()
        val baseModel = "${Build.MODEL}".replace(" ", "").take(14).ifEmpty { "AndroidNo1" }
        val defaultDevName = if (currentUid == 0) baseModel else "${baseModel}_u$currentUid"
        edDeviceId.setText(prefs.getString("device_id", defaultDevName))
        val customUrlSet = prefs.getBoolean("server_url_custom", false)
        hiddenServerUrl = if (customUrlSet) {
            prefs.getString("server_url", DEFAULT_CLOUD_SERVER)?.takeIf { it.isNotBlank() } ?: DEFAULT_CLOUD_SERVER
        } else {
            DEFAULT_CLOUD_SERVER
        }
        prefs.edit().putString("server_url", hiddenServerUrl).apply()

        selectedPackage = prefs.getString("target_package", WorkProfileManager.PKG_MYVINPEARL)
            ?: WorkProfileManager.PKG_MYVINPEARL

        val savedKey = prefs.getString("license_key", "")?.trim().orEmpty()
            .ifEmpty { BuildConfig.PREFILL_LICENSE_KEY.trim() }
        edLicenseKey.setText(savedKey)
        isLicenseValid = prefs.getBoolean("license_valid", false) && savedKey.isNotBlank()
        maxAllowedSlots = prefs.getInt("license_max_slots", 4).coerceIn(1, 4)
        updateLicenseBadgeUi()

        // Quét chống crack / chống debug / chống Frida ngay khi mở app
        runStartupSecurityCheck()

        // Tự động xác thực & kết nối luôn nếu đã có key lưu hoặc key điền sẵn theo bản APK
        if (savedKey.isNotBlank()) {
            verifyLicenseKeyWithServer(savedKey, silent = true, autoConnect = true)
        }
        checkAppUpdateFromServer(savedKey, manual = false)

        findViewById<Button>(R.id.btnActivateKey).setOnClickListener {
            val k = edLicenseKey.text.toString().trim().uppercase()
            if (k.isEmpty()) {
                Toast.makeText(this, "Vui lòng nhập License Key!", Toast.LENGTH_SHORT).show()
                return@setOnClickListener
            }
            verifyLicenseKeyWithServer(k, silent = false)
        }

        // Hiển thị đúng version APK; chạm để kiểm tra cập nhật, nhấn giữ để mở cấu hình Server nội bộ
        val tvVer = findViewById<TextView>(R.id.tvVersionBadge)
        tvVer.text = "v${BuildConfig.VERSION_NAME}"
        tvVer.setOnClickListener {
            checkAppUpdateFromServer(edLicenseKey.text.toString().trim().uppercase(), manual = true)
        }
        tvVer.setOnLongClickListener {
            showHiddenServerDialog()
            true
        }

        // Copy Log & Gửi Log về Server để Admin hỗ trợ fix bug
        findViewById<TextView>(R.id.btnCopyLog).setOnClickListener {
            val cm = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
            cm.setPrimaryClip(ClipData.newPlainText("YUNO_LOG", tvLog.text.toString()))
            Toast.makeText(this, "Đã copy toàn bộ log!", Toast.LENGTH_SHORT).show()
        }

        findViewById<TextView>(R.id.btnSendLog).setOnClickListener {
            val devId = edDeviceId.text.toString().trim().ifEmpty { "SamsungNo1" }
            BridgePollerService.sendDebugLogToServer(hiddenServerUrl, devId, tvLog.text.toString()) { ok ->
                runOnUiThread {
                    Toast.makeText(
                        this,
                        if (ok) "Đã gửi log lỗi về Server hỗ trợ!" else "Chưa gửi được — kiểm tra kết nối Server.",
                        Toast.LENGTH_SHORT
                    ).show()
                }
            }
        }

        loadAppPicker()

        // --- Khối 1: Chọn App có Icon & Nhân bản (KHÔNG DÙNG SHIZUKU) ---
        findViewById<Button>(R.id.btnClone4Shizuku).setOnClickListener {
            if (!checkLicenseGate()) return@setOnClickListener
            val installedNow = WorkProfileManager.scanAppSlots(this, selectedPackage).count { it.installed }
            AlertDialog.Builder(this)
                .setTitle("Nhân bản $selectedPackage (Hiện có $installedNow/4 bản)")
                .setMessage(
                    "Không cần cài Shizuku! Chọn 1 trong 2 cách nhân bản sạch 100% (qua Play Integrity):\n\n" +
                    "1. Cắm cáp USB vào Tool PC → tab Thiết bị → bấm 'Nhân bản App (USB)' (5 giây ra đủ 4 bản, rút cáp tắt Tùy chọn nhà phát triển dùng mãi).\n\n" +
                    "2. Tạo nhanh bản #2 ngay trên điện thoại bằng Work Profile (không cần PC)."
                )
                .setPositiveButton("Tạo Work Profile (#2)") { _, _ ->
                    val (_, msg) = WorkProfileManager.requestCreateWorkProfile(this)
                    Toast.makeText(this, msg, Toast.LENGTH_SHORT).show()
                    appendLog(msg)
                }
                .setNegativeButton("Đóng", null)
                .show()
        }

        findViewById<Button>(R.id.btnCreateWorkProfile).setOnClickListener {
            if (!checkLicenseGate()) return@setOnClickListener
            val (_, msg) = WorkProfileManager.requestCreateWorkProfile(this)
            Toast.makeText(this, msg, Toast.LENGTH_SHORT).show()
            appendLog(msg)
        }

        findViewById<TextView>(R.id.btnRefreshProfiles).setOnClickListener {
            loadAppPicker()
            refreshProfiles()
            BridgePollerService.triggerHeartbeatNow()
            Toast.makeText(this, "Đã quét lại danh sách app", Toast.LENGTH_SHORT).show()
        }

        // --- Khối 2: Chia màn & Đóng tất cả App ---
        findViewById<Button>(R.id.btnSplitGrid).setOnClickListener {
            if (!checkLicenseGate()) return@setOnClickListener
            MultiWindowLauncher.launchAllInSplitWindows(this, selectedPackage, SplitMode.GRID_FREEFORM) { logMsg ->
                appendLog(logMsg)
            }
        }

        findViewById<Button>(R.id.btnSplit2).setOnClickListener {
            if (!checkLicenseGate()) return@setOnClickListener
            MultiWindowLauncher.launchAllInSplitWindows(this, selectedPackage, SplitMode.SPLIT_2_VERTICAL) { logMsg ->
                appendLog(logMsg)
            }
        }

        findViewById<Button>(R.id.btnCloseAllApps).setOnClickListener {
            val ok = MyVinpearlAccessibilityService.triggerGoHome()
            val msg = if (ok) "🧹 Đã thu gọn toàn bộ cửa sổ về màn hình chính." else "Hãy bật Trợ năng để thu gọn nhanh tất cả cửa sổ."
            Toast.makeText(this, msg, Toast.LENGTH_SHORT).show()
            appendLog(msg)
        }

        findViewById<Button>(R.id.btnBubble).setOnClickListener {
            if (!Settings.canDrawOverlays(this)) {
                val intent = Intent(
                    Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                    Uri.parse("package:$packageName")
                )
                startActivity(intent)
            } else {
                val bIntent = Intent(this, FloatingBubbleService::class.java)
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    startForegroundService(bIntent)
                } else {
                    startService(bIntent)
                }
                Toast.makeText(this, "Đã bật Bong bóng điều khiển!", Toast.LENGTH_SHORT).show()
                appendLog("◉ Đã bật Bong bóng nổi.")
            }
        }

        // --- Khối 3: Quyền & Kết nối Server PC ---
        findViewById<Button>(R.id.btnAccessibility).setOnClickListener {
            startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))
        }

        findViewById<Button>(R.id.btnStart).setOnClickListener {
            if (!checkLicenseGate()) return@setOnClickListener
            startBridgeConnection()
        }

        findViewById<Button>(R.id.btnStop).setOnClickListener {
            stopService(Intent(this, BridgePollerService::class.java))
            appendLog("■ Đã ngắt kết nối Server.")
            refreshStatus()
        }

        BridgePollerService.onLogCallback = { msg -> appendLog(msg) }
        BridgePollerService.onConnectionChanged = { _ -> runOnUiThread { refreshStatus() } }
    }

    private fun loadAppPicker() {
        appOptions = WorkProfileManager.listSelectableApps(this)
        spTargetApp.adapter = AppPickerAdapter(appOptions)

        val savedIdx = appOptions.indexOfFirst { it.packageName == selectedPackage }
        if (savedIdx >= 0) {
            spTargetApp.setSelection(savedIdx)
            prefs.edit().putString("target_app_name", appOptions[savedIdx].appName).apply()
        } else if (appOptions.isNotEmpty()) {
            selectedPackage = appOptions[0].packageName
            spTargetApp.setSelection(0)
            prefs.edit()
                .putString("target_package", selectedPackage)
                .putString("target_app_name", appOptions[0].appName)
                .apply()
        }

        spTargetApp.onItemSelectedListener = object : AdapterView.OnItemSelectedListener {
            override fun onItemSelected(parent: AdapterView<*>?, view: View?, position: Int, id: Long) {
                val chosen = appOptions.getOrNull(position) ?: return
                selectedPackage = chosen.packageName
                prefs.edit()
                    .putString("target_package", selectedPackage)
                    .putString("target_app_name", chosen.appName)
                    .apply()
                refreshProfiles()
                BridgePollerService.triggerHeartbeatNow()
            }
            override fun onNothingSelected(parent: AdapterView<*>?) {}
        }
    }

    override fun onResume() {
        super.onResume()
        foregroundActivity = this
        refreshStatus()
        refreshProfiles()
    }

    override fun onPause() {
        if (foregroundActivity === this) foregroundActivity = null
        super.onPause()
    }

    private fun checkAppUpdateFromServer(keyStr: String, manual: Boolean) {
        val baseUrl = hiddenServerUrl.trimEnd('/')
        if (!baseUrl.startsWith("http", ignoreCase = true)) return
        Thread {
            try {
                val ver = java.net.URLEncoder.encode(BuildConfig.VERSION_NAME, "UTF-8")
                val k = java.net.URLEncoder.encode(keyStr, "UTF-8")
                val req = Request.Builder()
                    .url("$baseUrl/api/updater/check?platform=ANDROID_APK&version=$ver&key=$k")
                    .get()
                    .build()
                httpClient.newCall(req).execute().use { resp ->
                    val raw = resp.body?.string() ?: return@use
                    if (!resp.isSuccessful) return@use
                    val obj = JsonParser.parseString(raw).asJsonObject
                    val latest = obj.get("latest_version")?.asString?.trim().orEmpty()
                    val hasUpdate = obj.get("has_update")?.asBoolean == true &&
                        isNewerVersion(latest, BuildConfig.VERSION_NAME)
                    val downloadUrl = obj.get("download_url")?.asString?.trim().orEmpty()
                    val changelog = obj.get("changelog")?.asString?.trim()
                        ?.takeIf { it.isNotEmpty() } ?: "Cải thiện độ ổn định và sửa lỗi."
                    val force = obj.get("force_update")?.asBoolean == true

                    runOnUiThread {
                        if (isFinishing || isDestroyed) return@runOnUiThread
                        if (hasUpdate && downloadUrl.isNotBlank()) {
                            appendLog("⬆ Có bản APK mới v$latest (hiện tại v${BuildConfig.VERSION_NAME}).")
                            val dlg = AlertDialog.Builder(this)
                                .setTitle("Có bản cập nhật mới v$latest")
                                .setMessage(
                                    "Phiên bản hiện tại: v${BuildConfig.VERSION_NAME}\n\n" +
                                        "Nội dung cập nhật:\n$changelog\n\n" +
                                        if (force) "Bản này bắt buộc cập nhật để tiếp tục sử dụng."
                                        else "Bấm Cập nhật ngay để tải và cài đè (giữ nguyên key & Trợ năng)."
                                )
                                .setCancelable(!force)
                                .setPositiveButton("Cập nhật ngay") { _, _ ->
                                    downloadAndInstallApk(downloadUrl, latest)
                                }
                            if (!force) {
                                dlg.setNegativeButton("Để sau", null)
                            }
                            dlg.show()
                        } else if (manual) {
                            Toast.makeText(
                                this,
                                "Đang dùng bản mới nhất (v${BuildConfig.VERSION_NAME}).",
                                Toast.LENGTH_SHORT
                            ).show()
                        }
                    }
                }
            } catch (_: Exception) {
                if (manual) {
                    runOnUiThread {
                        Toast.makeText(this, "Không kiểm tra được cập nhật — thử lại sau.", Toast.LENGTH_SHORT).show()
                    }
                }
            }
        }.start()
    }

    private fun downloadAndInstallApk(url: String, version: String) {
        appendLog("⬇ Đang tải bản cập nhật v$version...")
        Toast.makeText(this, "Đang tải bản v$version...", Toast.LENGTH_SHORT).show()
        Thread {
            try {
                val req = Request.Builder().url(url).get().build()
                httpClient.newCall(req).execute().use { resp ->
                    val contentType = resp.header("Content-Type").orEmpty().lowercase()
                    val isApk = url.lowercase().contains(".apk") ||
                        contentType.contains("android.package-archive") ||
                        contentType.contains("octet-stream")
                    if (!resp.isSuccessful || !isApk) {
                        runOnUiThread { openUrlInBrowser(url) }
                        return@use
                    }
                    val updatesDir = java.io.File(cacheDir, "updates").apply { mkdirs() }
                    val apkFile = java.io.File(updatesDir, "yuno_update_$version.apk")
                    resp.body?.byteStream()?.use { input ->
                        java.io.FileOutputStream(apkFile).use { output ->
                            input.copyTo(output)
                        }
                    }
                    if (!apkFile.exists() || apkFile.length() < 100_000L) {
                        runOnUiThread { openUrlInBrowser(url) }
                        return@use
                    }
                    val apkUri = androidx.core.content.FileProvider.getUriForFile(
                        this,
                        "${packageName}.fileprovider",
                        apkFile
                    )
                    val installIntent = Intent(Intent.ACTION_VIEW).apply {
                        setDataAndType(apkUri, "application/vnd.android.package-archive")
                        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_GRANT_READ_URI_PERMISSION)
                    }
                    runOnUiThread {
                        appendLog("✓ Đã tải xong v$version (${apkFile.length() / 1024} KB) — mở trình cài đặt.")
                        runCatching { startActivity(installIntent) }
                            .onFailure { openUrlInBrowser(url) }
                    }
                }
            } catch (_: Exception) {
                runOnUiThread { openUrlInBrowser(url) }
            }
        }.start()
    }

    private fun isNewerVersion(remoteVer: String, currentVer: String): Boolean {
        val a = remoteVer.trim().removePrefix("v").removePrefix("V").split(".").map { it.toIntOrNull() ?: 0 }
        val b = currentVer.trim().removePrefix("v").removePrefix("V").split(".").map { it.toIntOrNull() ?: 0 }
        val len = maxOf(a.size, b.size)
        for (i in 0 until len) {
            val x = a.getOrElse(i) { 0 }
            val y = b.getOrElse(i) { 0 }
            if (x > y) return true
            if (x < y) return false
        }
        return false
    }

    private fun openUrlInBrowser(url: String) {
        runCatching {
            startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        }.onFailure {
            Toast.makeText(this, "Không mở được link tải: $url", Toast.LENGTH_LONG).show()
        }
    }

    private fun showHiddenServerDialog() {
        val input = EditText(this).apply {
            setText(hiddenServerUrl)
            setSingleLine(true)
        }
        AlertDialog.Builder(this)
            .setTitle("Cấu hình Server (Admin)")
            .setView(input)
            .setPositiveButton("Lưu") { _, _ ->
                val v = input.text.toString().trim().trimEnd('/')
                if (v.isNotEmpty()) {
                    hiddenServerUrl = v
                    prefs.edit()
                        .putString("server_url", hiddenServerUrl)
                        .putBoolean("server_url_custom", v != DEFAULT_CLOUD_SERVER)
                        .apply()
                    appendLog("✓ Đã cập nhật cấu hình Server.")
                }
            }
            .setNegativeButton("Hủy", null)
            .show()
    }

    private fun getAndroidHardwareId(): String {
        return runCatching {
            Settings.Secure.getString(contentResolver, Settings.Secure.ANDROID_ID) ?: ""
        }.getOrDefault("").ifEmpty { "${Build.BRAND}-${Build.MODEL}-${Build.ID}" }
    }

    private fun startBridgeConnection() {
        val devId = edDeviceId.text.toString().trim().ifEmpty { Build.MODEL.replace(" ", "") }
        prefs.edit()
            .putString("device_id", devId)
            .putString("server_url", hiddenServerUrl)
            .apply()

        val svcIntent = Intent(this, BridgePollerService::class.java).apply {
            putExtra(BridgePollerService.EXTRA_SERVER_URL, hiddenServerUrl)
            putExtra(BridgePollerService.EXTRA_DEVICE_ID, devId)
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            startForegroundService(svcIntent)
        } else {
            startService(svcIntent)
        }
        appendLog("▶ Đang kết nối & đồng bộ Server cho [$devId]...")
        refreshStatus()
    }

    private fun checkLicenseGate(): Boolean {
        if (tamperBlocked) {
            Toast.makeText(this, "Thiết bị vi phạm bảo mật — đã báo về Server!", Toast.LENGTH_LONG).show()
            return false
        }
        if (!isLicenseValid) {
            AlertDialog.Builder(this)
                .setTitle("Chưa kích hoạt bản quyền")
                .setMessage("Vui lòng nhập License Key chung với PC Tool và bấm 'Kích hoạt' trước khi sử dụng.")
                .setPositiveButton("Đã hiểu", null)
                .show()
            return false
        }
        return true
    }

    private fun updateLicenseBadgeUi(customMsg: String? = null) {
        if (customMsg != null) {
            tvLicenseStatus.text = customMsg
            tvLicenseStatus.setTextColor(Color.parseColor(if (isLicenseValid) "#34D399" else "#FB7185"))
            return
        }
        if (isLicenseValid) {
            val used = prefs.getInt("license_used_devices", 1)
            val maxD = prefs.getInt("license_max_devices", 4)
            tvLicenseStatus.text = "✓ Key hợp lệ · Đã dùng $used/$maxD thiết bị · $maxAllowedSlots app/máy"
            tvLicenseStatus.setTextColor(Color.parseColor("#34D399"))
        } else {
            tvLicenseStatus.text = "● Chưa kích hoạt Key bản quyền"
            tvLicenseStatus.setTextColor(Color.parseColor("#FBBF24"))
        }
    }

    private fun verifyLicenseKeyWithServer(key: String, silent: Boolean, autoConnect: Boolean = false) {
        if (!silent) {
            tvLicenseStatus.text = "● Đang xác thực License Key với Server..."
            tvLicenseStatus.setTextColor(Color.parseColor("#38BDF8"))
        }
        val devId = edDeviceId.text.toString().trim().ifEmpty { Build.MODEL.replace(" ", "") }
        val androidId = getAndroidHardwareId()
        val modelLabel = "${Build.MANUFACTURER.replaceFirstChar { it.uppercase() }} ${Build.MODEL}".trim()
        val authServer = DEFAULT_CLOUD_SERVER

        Thread {
            try {
                val payload = mapOf(
                    "key" to key,
                    "android_id" to androidId,
                    "device_id" to devId,
                    "device_name" to modelLabel,
                    "os_type" to "Android ${Build.VERSION.RELEASE}"
                )
                val body = Gson().toJson(payload).toRequestBody("application/json; charset=utf-8".toMediaType())
                val req = Request.Builder().url("$authServer/api/license/activate-phone").post(body).build()
                httpClient.newCall(req).execute().use { resp ->
                    val raw = resp.body?.string() ?: "{}"
                    val json = runCatching { JsonParser.parseString(raw).asJsonObject }.getOrNull()
                    val ok = resp.isSuccessful && (json?.get("success")?.asBoolean == true)
                    val msg = json?.get("message")?.asString ?: if (ok) "Kích hoạt thành công!" else "Key không hợp lệ!"
                    val maxD = json?.get("max_devices")?.asInt ?: 4
                    val maxS = (json?.get("max_slots")?.asInt ?: 4).coerceIn(1, 4)
                    val usedD = json?.get("used_devices")?.asInt ?: 1

                    runOnUiThread {
                        if (ok) {
                            isLicenseValid = true
                            maxAllowedSlots = maxS
                            prefs.edit()
                                .putString("license_key", key)
                                .putBoolean("license_valid", true)
                                .putInt("license_max_devices", maxD)
                                .putInt("license_max_slots", maxS)
                                .putInt("license_used_devices", usedD)
                                .apply()
                            updateLicenseBadgeUi("✓ $msg")
                            appendLog("✓ [LICENSE] $msg")
                            if (!silent) {
                                Toast.makeText(this, msg, Toast.LENGTH_SHORT).show()
                                startBridgeConnection()
                            } else if (autoConnect && !BridgePollerService.isRunning) {
                                startBridgeConnection()
                            }
                        } else {
                            isLicenseValid = false
                            prefs.edit().putBoolean("license_valid", false).apply()
                            updateLicenseBadgeUi("✖ $msg")
                            appendLog("✖ [LICENSE] $msg")
                            stopService(Intent(this, BridgePollerService::class.java))
                            if (!silent || resp.code == 403) {
                                AlertDialog.Builder(this)
                                    .setTitle("Không thể kích hoạt Key")
                                    .setMessage(msg)
                                    .setPositiveButton("Đóng", null)
                                    .show()
                            }
                        }
                    }
                }
            } catch (e: Exception) {
                runOnUiThread {
                    if (!silent) {
                        updateLicenseBadgeUi("✖ Lỗi kết nối Server xác thực")
                        Toast.makeText(this, "Không kết nối được Server xác thực!", Toast.LENGTH_LONG).show()
                    }
                    appendLog("⚠ [LICENSE] Chưa xác thực được: ${e.message}")
                }
            }
        }.start()
    }

    private fun runStartupSecurityCheck() {
        Thread {
            val sec = AppSecurityGuard.runChecks(this)
            if (!sec.isSafe) {
                tamperBlocked = true
                val devId = edDeviceId.text.toString().trim().ifEmpty { Build.MODEL }
                val licKey = prefs.getString("license_key", "") ?: ""
                val androidId = getAndroidHardwareId()
                runCatching {
                    val payload = mapOf(
                        "device_id" to devId,
                        "license_key" to licKey,
                        "android_id" to androidId,
                        "status" to "app_tamper_alert",
                        "error_type" to sec.threatType,
                        "message" to sec.details
                    )
                    val body = Gson().toJson(payload).toRequestBody("application/json; charset=utf-8".toMediaType())
                    val req = Request.Builder().url("$DEFAULT_CLOUD_SERVER/report_status").post(body).build()
                    httpClient.newCall(req).execute().close()
                }
                runOnUiThread {
                    appendLog("🚨 [ANTI-CRACK] ${sec.threatType}: ${sec.details}")
                    AlertDialog.Builder(this)
                        .setTitle("Cảnh báo Bảo mật")
                        .setMessage("Phát hiện can thiệp trái phép (${sec.threatType}). Hệ thống đã gửi cảnh báo về Server quản trị!")
                        .setCancelable(false)
                        .setPositiveButton("Thoát") { _, _ -> finish() }
                        .show()
                }
            }
        }.start()
    }

    private fun appendLog(msg: String) {
        runOnUiThread {
            val ts = SimpleDateFormat("HH:mm:ss", Locale.getDefault()).format(Date())
            if (tvLog.text.startsWith("[Sẵn sàng]")) tvLog.text = ""
            tvLog.append("[$ts] $msg\n")
        }
    }

    private fun refreshStatus() {
        val instCnt = WorkProfileManager.scanAppSlots(this, selectedPackage).count { it.installed }
        val accOk = MyVinpearlAccessibilityService.isConnected
        val brRun = BridgePollerService.isRunning
        val brConn = BridgePollerService.isConnectedToPc

        tvBadgeShizuku.text = "● Bản cài: $instCnt/4"
        tvBadgeShizuku.setTextColor(Color.parseColor(if (instCnt >= 2) "#34D399" else "#FBBF24"))
        tvBadgeAcc.setTextColor(Color.parseColor(if (accOk) "#34D399" else "#94A3B8"))
        when {
            brRun && brConn -> {
                tvBadgeBridge.text = "● Bridge: OK"
                tvBadgeBridge.setTextColor(Color.parseColor("#34D399"))
                tvServerConnStatus.text = "● Đã kết nối với Server — sẵn sàng nhận lệnh"
                tvServerConnStatus.setTextColor(Color.parseColor("#34D399"))
            }
            brRun -> {
                tvBadgeBridge.text = "● Đang nối"
                tvBadgeBridge.setTextColor(Color.parseColor("#FBBF24"))
                tvServerConnStatus.text = "● Đang kiểm tra kết nối tới Server..."
                tvServerConnStatus.setTextColor(Color.parseColor("#FBBF24"))
            }
            else -> {
                tvBadgeBridge.text = "● Server"
                tvBadgeBridge.setTextColor(Color.parseColor("#94A3B8"))
                tvServerConnStatus.text = "● Chưa kết nối Server — bấm Kết nối & Kiểm tra"
                tvServerConnStatus.setTextColor(Color.parseColor("#94A3B8"))
            }
        }
    }

    private fun refreshProfiles() {
        val slots = WorkProfileManager.scanAppSlots(this, selectedPackage)
        slotChips.forEachIndexed { idx, chip ->
            val sl = slots.getOrNull(idx)
            if (sl != null && sl.installed) {
                chip.text = "App ${idx + 1} ✓"
                chip.setTextColor(Color.parseColor("#34D399"))
            } else if (sl != null) {
                chip.text = "App ${idx + 1} ○"
                chip.setTextColor(Color.parseColor("#FBBF24"))
            } else {
                chip.text = "App ${idx + 1} —"
                chip.setTextColor(Color.parseColor("#475569"))
            }
        }
    }

    private inner class AppPickerAdapter(private val items: List<InstalledAppOption>) : BaseAdapter() {
        override fun getCount(): Int = items.size
        override fun getItem(position: Int): InstalledAppOption = items[position]
        override fun getItemId(position: Int): Long = position.toLong()

        override fun getView(position: Int, convertView: View?, parent: ViewGroup): View {
            return bindView(position, convertView, parent)
        }

        override fun getDropDownView(position: Int, convertView: View?, parent: ViewGroup): View {
            return bindView(position, convertView, parent)
        }

        private fun bindView(position: Int, convertView: View?, parent: ViewGroup): View {
            val view = convertView ?: LayoutInflater.from(this@MainActivity)
                .inflate(R.layout.item_app_picker, parent, false)
            val item = items[position]
            val iv = view.findViewById<ImageView>(R.id.ivAppIcon)
            val tvName = view.findViewById<TextView>(R.id.tvAppName)
            val tvPkg = view.findViewById<TextView>(R.id.tvAppPkg)
            if (item.icon != null) {
                iv.setImageDrawable(item.icon)
            } else {
                iv.setImageResource(android.R.drawable.sym_def_app_icon)
            }
            tvName.text = item.appName
            tvPkg.text = item.packageName
            return view
        }
    }
}
