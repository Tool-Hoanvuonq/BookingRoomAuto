package com.hoanvuonq.bookingmobile.bridge

import android.app.KeyguardManager
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Context
import android.content.Intent
import android.os.BatteryManager
import android.os.Build
import android.os.IBinder
import androidx.core.app.NotificationCompat
import com.google.gson.Gson
import com.google.gson.JsonObject
import com.google.gson.JsonParser
import com.hoanvuonq.bookingmobile.MainActivity
import com.hoanvuonq.bookingmobile.accessibility.BookingUiJob
import com.hoanvuonq.bookingmobile.accessibility.MyVinpearlAccessibilityService
import com.hoanvuonq.bookingmobile.api.VinpearlApiClient
import com.hoanvuonq.bookingmobile.overlay.FloatingBubbleService
import com.hoanvuonq.bookingmobile.profile.ShizukuCloneHelper
import com.hoanvuonq.bookingmobile.profile.WorkProfileManager
import com.hoanvuonq.bookingmobile.security.AppSecurityGuard
import com.hoanvuonq.bookingmobile.window.MultiWindowLauncher
import com.hoanvuonq.bookingmobile.window.SplitMode
import kotlinx.coroutines.*
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.net.URLEncoder
import java.util.concurrent.TimeUnit

class BridgePollerService : Service() {

    companion object {
        const val CHANNEL_ID = "booking_bridge_channel"
        const val EXTRA_SERVER_URL = "server_url"
        const val EXTRA_DEVICE_ID = "device_id"
        @Volatile var isRunning = false
        @Volatile var isConnectedToPc = false
        @Volatile var onLogCallback: ((String) -> Unit)? = null
        @Volatile var onConnectionChanged: ((Boolean) -> Unit)? = null
        @Volatile private var activeInstance: BridgePollerService? = null

        fun triggerHeartbeatNow() {
            activeInstance?.sendHeartbeatAsync()
        }

        fun reportBookingProgress(status: String, hotel: String, completed: Int, target: Int) {
            activeInstance?.let { svc ->
                svc.scope.launch {
                    svc.reportStatus(
                        mapOf(
                            "device_id" to svc.deviceId,
                            "status" to status,
                            "hotel_name" to hotel,
                            "completed" to completed,
                            "target" to target
                        )
                    )
                }
            }
        }

        fun reportBookingError(status: String, hotel: String, errorType: String, message: String) {
            activeInstance?.let { svc ->
                svc.scope.launch {
                    svc.reportStatus(
                        mapOf(
                            "device_id" to svc.deviceId,
                            "status" to status,
                            "hotel_name" to hotel,
                            "error_type" to errorType,
                            "message" to message.take(180)
                        )
                    )
                }
            }
        }

        fun sendDebugLogToServer(serverUrl: String, deviceId: String, logText: String, onDone: (Boolean) -> Unit) {
            CoroutineScope(Dispatchers.IO).launch {
                val ok = runCatching {
                    val client = OkHttpClient.Builder().connectTimeout(4, TimeUnit.SECONDS).readTimeout(6, TimeUnit.SECONDS).build()
                    val payload = mapOf(
                        "device_id" to deviceId,
                        "status" to "client_debug_log",
                        "message" to logText.takeLast(1800)
                    )
                    val body = Gson().toJson(payload).toRequestBody("application/json; charset=utf-8".toMediaType())
                    val req = Request.Builder().url("${serverUrl.trimEnd('/')}/report_status").post(body).build()
                    client.newCall(req).execute().use { it.isSuccessful }
                }.getOrDefault(false)
                onDone(ok)
            }
        }
    }

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private val gson = Gson()
    private val http = OkHttpClient.Builder()
        .connectTimeout(5, TimeUnit.SECONDS)
        .readTimeout(8, TimeUnit.SECONDS)
        .build()
    private val apiClient = VinpearlApiClient()
    private var serverUrl: String = MainActivity.DEFAULT_CLOUD_SERVER
    private var deviceId: String = "SamsungNo1"
    private var activeHuntJob: Job? = null

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val prefs = getSharedPreferences("booking_companion", MODE_PRIVATE)
        serverUrl = intent?.getStringExtra(EXTRA_SERVER_URL)?.trimEnd('/')
            ?: prefs.getString("server_url", serverUrl)?.trimEnd('/') ?: serverUrl
        deviceId = intent?.getStringExtra(EXTRA_DEVICE_ID)?.trim()?.ifEmpty { null }
            ?: prefs.getString("device_id", deviceId)?.trim()?.ifEmpty { null } ?: "SamsungNo1"

        activeInstance = this
        startForeground(1001, buildNotification("[$deviceId] Đang đồng bộ với Server YUNO"))
        isRunning = true
        emitLog("✓ Đã bật dịch vụ kết nối cho [$deviceId]")

        scope.launch {
            sendHeartbeatOnce()
            launch { heartbeatLoop() }
            launch { pollLoop() }
        }
        return START_STICKY
    }

    override fun onDestroy() {
        isRunning = false
        isConnectedToPc = false
        onConnectionChanged?.invoke(false)
        if (activeInstance === this) activeInstance = null
        activeHuntJob?.cancel()
        scope.cancel()
        emitLog("Đã dừng BridgePollerService.")
        super.onDestroy()
    }

    private fun sendHeartbeatAsync() {
        if (!isRunning) return
        scope.launch { sendHeartbeatOnce() }
    }

    private suspend fun heartbeatLoop() {
        var tick = 0
        while (isRunning) {
            val isCloud = serverUrl.startsWith("https://", ignoreCase = true)
            delay(if (isCloud) 10000L else 2500L)
            tick++
            if (tick % (if (isCloud) 3 else 6) == 0) {
                val sec = AppSecurityGuard.runChecks(this)
                if (!sec.isSafe) {
                    emitLog("🚨 [ANTI-CRACK] ${sec.threatType}: ${sec.details}")
                    val prefs = getSharedPreferences("booking_companion", MODE_PRIVATE)
                    val licKey = prefs.getString("license_key", "") ?: ""
                    val androidId = runCatching {
                        android.provider.Settings.Secure.getString(contentResolver, android.provider.Settings.Secure.ANDROID_ID) ?: ""
                    }.getOrDefault("")
                    reportStatus(
                        mapOf(
                            "device_id" to deviceId,
                            "license_key" to licKey,
                            "android_id" to androidId,
                            "status" to "app_tamper_alert",
                            "error_type" to sec.threatType,
                            "message" to sec.details
                        )
                    )
                }
            }
            sendHeartbeatOnce()
        }
    }

    private fun sendHeartbeatOnce() {
        try {
            val prefs = getSharedPreferences("booking_companion", MODE_PRIVATE)
            val targetPkg = prefs.getString("target_package", WorkProfileManager.PKG_MYVINPEARL)
                ?: WorkProfileManager.PKG_MYVINPEARL
            val targetName = prefs.getString("target_app_name", null)?.takeIf { it.isNotBlank() }
                ?: WorkProfileManager.resolveAppName(this, targetPkg)

            val scanned = WorkProfileManager.scanAppSlots(this, targetPkg)
            val slotSpaceNames = listOf(
                "Main Profile (User 0)",
                "Clone Profile",
                "Work Profile",
                "Private Space"
            )
            val appSlotsPayload = (0 until 4).map { idx ->
                val sl = scanned.getOrNull(idx)
                val installed = sl?.installed == true
                mapOf(
                    "slot_index" to (idx + 1),
                    "label" to "App ${idx + 1} · $targetName",
                    "space_name" to (sl?.label ?: slotSpaceNames.getOrElse(idx) { "Profile #${idx + 1}" }),
                    "package_name" to targetPkg,
                    "android_user_id" to (if (idx == 0) 0 else idx * 10),
                    "assigned_account" to "",
                    "status" to if (installed) "Sẵn sàng" else "Chưa cài"
                )
            }
            val installedCount = scanned.take(4).count { it.installed }

            val km = getSystemService(Context.KEYGUARD_SERVICE) as? KeyguardManager
            val screenState = if (km?.isKeyguardLocked == true) "Màn hình khóa" else "Đã mở khóa"
            val bm = getSystemService(Context.BATTERY_SERVICE) as? BatteryManager
            val batteryPct = bm?.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY)
                ?.takeIf { it in 1..100 } ?: 100

            val modelLabel = "${Build.MANUFACTURER.replaceFirstChar { it.uppercase() }} ${Build.MODEL}".trim()
            val licKey = prefs.getString("license_key", "") ?: ""
            val androidId = runCatching {
                android.provider.Settings.Secure.getString(contentResolver, android.provider.Settings.Secure.ANDROID_ID) ?: ""
            }.getOrDefault("")
            val currentUid = android.os.Process.myUserHandle().hashCode()
            val payload = mapOf(
                "device_id" to deviceId,
                "user_id" to currentUid,
                "license_key" to licKey,
                "android_id" to androidId,
                "device_name" to (if (currentUid == 0) modelLabel else "$modelLabel [User $currentUid]"),
                "os_type" to "Android ${Build.VERSION.RELEASE}",
                "cloned_app_name" to targetName,
                "cloned_package" to targetPkg,
                "installed_slots" to installedCount,
                "total_slots" to 4,
                "screen_state" to screenState,
                "battery_pct" to batteryPct,
                "accessibility_ok" to MyVinpearlAccessibilityService.isConnected,
                "shizuku_ok" to ShizukuCloneHelper.isBinderAlive(),
                "app_slots" to appSlotsPayload
            )
            val body = gson.toJson(payload).toRequestBody("application/json; charset=utf-8".toMediaType())
            val req = Request.Builder().url("$serverUrl/heartbeat").post(body).build()
            http.newCall(req).execute().use { resp ->
                val ok = resp.isSuccessful
                if (ok != isConnectedToPc) {
                    isConnectedToPc = ok
                    onConnectionChanged?.invoke(ok)
                    if (ok) {
                        emitLog("✓ Đã kết nối với Server [$deviceId] ($targetName · $installedCount/4 bản)")
                    }
                }
            }
        } catch (_: Exception) {
            if (isConnectedToPc) {
                isConnectedToPc = false
                onConnectionChanged?.invoke(false)
            }
        }
    }

    private suspend fun pollLoop() {
        while (isRunning) {
            try {
                val encodedId = URLEncoder.encode(deviceId, "UTF-8")
                val req = Request.Builder().url("$serverUrl/poll?device_id=$encodedId").get().build()
                http.newCall(req).execute().use { resp ->
                    if (resp.isSuccessful) {
                        val txt = resp.body?.string() ?: ""
                        val obj = JsonParser.parseString(txt).asJsonObject
                        if (obj.get("has_command")?.asBoolean == true) {
                            val cmd = obj.getAsJsonObject("command") ?: obj.getAsJsonObject("action")
                            if (cmd != null) {
                                handleCommand(cmd)
                            }
                        }
                    }
                }
            } catch (_: Exception) {
                emitLog("Đang chờ phản hồi từ Server...")
                delay(2500)
            }
            val isCloud = serverUrl.startsWith("https://", ignoreCase = true)
            delay(if (isCloud) 2500L else 250L)
        }
    }

    private fun handleCommand(cmd: JsonObject) {
        val action = cmd.get("action")?.asString ?: cmd.get("type")?.asString ?: ""
        emitLog("Nhận lệnh từ PC: $action")

        when (action) {
            "dispatch_booking", "start_hunt" -> {
                activeHuntJob?.cancel()
                activeHuntJob = scope.launch {
                    runPhoneHuntAndConfirm(cmd)
                }
            }
            "prepare_ui_booking" -> {
                triggerAccessibilityBooking(cmd, mode = "PREPARE")
            }
            "fire_ui_booking" -> {
                if (MyVinpearlAccessibilityService.firePreparedJobNow()) {
                    emitLog("🔥 [FIRE] Kích hoạt ngay job đã chuẩn bị sẵn trên cả 4 cửa sổ!")
                } else {
                    triggerAccessibilityBooking(cmd, mode = "FIRE")
                }
            }
            "execute_ui_booking" -> {
                triggerAccessibilityBooking(cmd, mode = "FIRE")
            }
            "open_split_4" -> {
                val prefs = getSharedPreferences("booking_companion", MODE_PRIVATE)
                val targetPkg = cmd.get("package_name")?.asString?.takeIf { it.isNotBlank() }
                    ?: prefs.getString("target_package", WorkProfileManager.PKG_MYVINPEARL)
                    ?: WorkProfileManager.PKG_MYVINPEARL
                val launchCtx: Context = MainActivity.foregroundActivity ?: this
                MultiWindowLauncher.launchAllInSplitWindows(launchCtx, targetPkg, SplitMode.GRID_FREEFORM) { logMsg ->
                    emitLog(logMsg)
                }
                emitLog("⊞ Đã mở chia 4 màn theo lệnh từ PC ($targetPkg).")
            }
            "clone_app" -> {
                val prefs = getSharedPreferences("booking_companion", MODE_PRIVATE)
                val targetPkg = cmd.get("package_name")?.asString?.takeIf { it.isNotBlank() }
                    ?: prefs.getString("target_package", WorkProfileManager.PKG_MYVINPEARL)
                    ?: WorkProfileManager.PKG_MYVINPEARL
                val maxSlots = (cmd.get("max_slots")?.asInt ?: prefs.getInt("license_max_slots", 4)).coerceIn(1, 4)
                emitLog("📡 Nhận lệnh nhân bản $maxSlots bản cho [$targetPkg] từ Tool PC...")
                if (!ShizukuCloneHelper.isBinderAlive() || !ShizukuCloneHelper.hasPermission()) {
                    val errMsg = "Chưa bật/cấp quyền Shizuku trên máy để nhân bản từ xa (hoặc cắm USB dùng nút Nhân bản USB trên PC)."
                    emitLog("⚠ $errMsg")
                    reportStatus(mapOf("device_id" to deviceId, "status" to "clone_error", "message" to errMsg))
                } else {
                    ShizukuCloneHelper.cloneAppToFourProfiles(targetPkg, maxSlots) { logMsg ->
                        emitLog(logMsg)
                        if (logMsg.startsWith("✔") || logMsg.startsWith("✖")) {
                            scope.launch {
                                sendHeartbeatOnce()
                                reportStatus(
                                    mapOf(
                                        "device_id" to deviceId,
                                        "status" to if (logMsg.startsWith("✔")) "clone_done" else "clone_error",
                                        "message" to logMsg
                                    )
                                )
                            }
                        }
                    }
                }
            }
            "stop_hunt" -> {
                activeHuntJob?.cancel()
                MyVinpearlAccessibilityService.pendingJob = null
                emitLog("Đã nhận lệnh DỪNG săn phòng từ PC.")
                reportStatus(mapOf("device_id" to deviceId, "status" to "stopped"))
            }
        }
    }

    private suspend fun runPhoneHuntAndConfirm(cmd: JsonObject) {
        val username = cmd.get("username")?.asString ?: ""
        val password = cmd.get("password")?.asString ?: ""
        val token = cmd.get("access_token")?.asString ?: ""
        val vin3s = cmd.get("vin3s_token")?.asString ?: ""
        val propId = cmd.get("property_id")?.asString ?: ""
        val propCode = cmd.get("property_code")?.asString ?: ""
        val hotelName = cmd.get("hotel_name")?.asString ?: ""
        val checkin = cmd.get("checkin_date")?.asString ?: ""
        val checkout = cmd.get("checkout_date")?.asString ?: ""
        var ownerId = cmd.get("villa_owner_id")?.asString ?: ""
        val adults = cmd.get("adults")?.asInt ?: 1
        val rooms = cmd.get("rooms")?.asInt ?: 1
        val points = cmd.get("points")?.asInt ?: 20

        if (token.isNotEmpty() && vin3s.isNotEmpty()) {
            apiClient.setTokens(token, vin3s)
        } else if (username.isNotEmpty() && password.isNotEmpty()) {
            emitLog("Đang đăng nhập $username trên điện thoại...")
            val t = apiClient.login(username, password)
            if (t == null) {
                emitLog("Đăng nhập thất bại!")
                reportStatus(mapOf("status" to "error", "message" to "Login failed"))
                return
            }
            if (ownerId.isEmpty()) ownerId = t.villaOwnerId
        }

        if (ownerId.isEmpty()) {
            val yr = checkin.take(4).toIntOrNull() ?: 2027
            val owners = apiClient.fetchOwners()
            ownerId = owners.firstOrNull { it.validYear == yr }?.ownerId ?: owners.firstOrNull()?.ownerId ?: ""
        }

        emitLog("Bắt đầu săn API trực tiếp trên Phone: $hotelName ($checkin → $checkout)...")
        FloatingBubbleService.updateBubbleState("HUNTING", "Đang săn $hotelName...")
        var attempt = 0
        while (currentCoroutineContext().isActive) {
            attempt++
            val hits = apiClient.searchAvailability(
                propertyId = propId,
                propertyCode = propCode,
                hotelName = hotelName,
                checkinDate = checkin,
                checkoutDate = checkout,
                villaOwnerId = ownerId,
                adults = adults,
                rooms = rooms
            )
            if (hits.isNotEmpty()) {
                val first = hits.first()
                emitLog("PHÁT HIỆN PHÒNG [Lượt $attempt]: ${first.roomTypeName} (${first.availableQuantity}P · ${first.pointsRequired}đ)")
                FloatingBubbleService.updateBubbleState("FOUND", "CÓ PHÒNG: ${first.roomTypeName} (${first.availableQuantity}P)", vibrate = true)
                val verified = apiClient.verifyPoints(checkin, ownerId, username, points, stayNight = 1)
                emitLog("Verify $points điểm: $verified → Kích hoạt app MyVinpearl chốt đơn!")
                reportStatus(mapOf("status" to "room_found", "room" to first.roomTypeName, "verified" to verified))
                triggerAccessibilityBooking(cmd)
                break
            }
            if (attempt % 20 == 0) {
                emitLog("Đang săn $hotelName [Lượt $attempt]...")
            }
            delay(150)
        }
    }

    private fun parseStringList(cmd: JsonObject, key: String): List<String> {
        val el = cmd.get(key) ?: return emptyList()
        return when {
            el.isJsonArray -> el.asJsonArray.mapNotNull { runCatching { it.asString.trim() }.getOrNull() }.filter { it.isNotEmpty() }
            el.isJsonPrimitive -> el.asString.split(",", ";", "\n").map { it.trim() }.filter { it.isNotEmpty() }
            else -> emptyList()
        }
    }

    private fun triggerAccessibilityBooking(cmd: JsonObject, mode: String = "FIRE") {
        val ciRaw = cmd.get("checkin_date")?.asString ?: ""
        val coRaw = cmd.get("checkout_date")?.asString ?: ""
        val ciDay = cmd.get("checkin_day")?.asString?.takeIf { it.isNotBlank() }
            ?: ciRaw.split("-").lastOrNull()?.trimStart('0').orEmpty()
        val coDay = cmd.get("checkout_day")?.asString?.takeIf { it.isNotBlank() }
            ?: coRaw.split("-").lastOrNull()?.trimStart('0').orEmpty()

        val prefRooms = parseStringList(cmd, "preferred_rooms")
        val backupHotels = parseStringList(cmd, "backup_hotels")
        val prefPoints = cmd.get("preferred_points")?.asInt ?: cmd.get("points")?.asInt ?: 20
        val allowFallbackPts = cmd.get("allow_fallback_points")?.asBoolean ?: true
        val targetBookings = (cmd.get("target_bookings")?.asInt ?: cmd.get("rooms")?.asInt ?: 1).coerceAtLeast(1)

        val job = BookingUiJob(
            lastName = cmd.get("booker_last_name")?.asString ?: "Bui",
            firstName = cmd.get("booker_first_name")?.asString ?: "Xuan Toan",
            email = cmd.get("booker_email")?.asString ?: "",
            phone = cmd.get("booker_phone")?.asString ?: "",
            hotelName = cmd.get("hotel_name")?.asString ?: "",
            checkInDay = ciDay,
            checkOutDay = coDay,
            checkInIso = ciRaw,
            checkOutIso = coRaw,
            adults = cmd.get("adults")?.asInt ?: 1,
            nationality = cmd.get("nationality")?.asString?.takeIf { it.isNotBlank() } ?: "Vietnamese",
            stopAtPayment = cmd.get("stop_at_payment")?.asBoolean ?: false,
            preferredRoom = prefRooms.firstOrNull() ?: cmd.get("preferred_room")?.asString ?: cmd.get("room_name")?.asString ?: "",
            preferredRooms = prefRooms,
            backupHotels = backupHotels,
            preferredPoints = prefPoints,
            allowFallbackPoints = allowFallbackPts,
            targetBookings = targetBookings,
            mode = mode
        )
        MyVinpearlAccessibilityService.pendingJob = job

        val prefs = getSharedPreferences("booking_companion", MODE_PRIVATE)
        val targetPkg = cmd.get("package_name")?.asString?.takeIf { it.isNotBlank() }
            ?: prefs.getString("target_package", WorkProfileManager.PKG_MYVINPEARL)
            ?: WorkProfileManager.PKG_MYVINPEARL

        val currentUid = android.os.Process.myUserHandle().hashCode()
        if (currentUid != 0 && MyVinpearlAccessibilityService.launchTargetInCurrentUser(targetPkg)) {
            emitLog("✓ [Agent User $currentUid] Đã phóng $targetPkg trực tiếp trong profile (miễn BAL)!")
        } else {
            // User 0: tự chọn Chia đôi 50/50 (không che nhau) nếu máy có 2 bản, hoặc Lưới 4 ô nếu có 3-4 bản
            val installedCnt = WorkProfileManager.scanAppSlots(this, targetPkg).count { it.installed }
            val chosenMode = if (installedCnt <= 2) SplitMode.SPLIT_2_VERTICAL else SplitMode.GRID_FREEFORM
            val launchCtx: Context = MainActivity.foregroundActivity ?: this
            MultiWindowLauncher.launchAllInSplitWindows(launchCtx, targetPkg, chosenMode) { logMsg ->
                emitLog(logMsg)
            }
        }
        emitLog("Đã nhận lệnh [$mode] từ PC (${job.hotelName} · ${prefPoints}đ · Backup: ${backupHotels.size} KS) → $targetPkg")
    }

    private fun reportStatus(payload: Map<String, Any>) {
        try {
            val body = gson.toJson(payload).toRequestBody("application/json; charset=utf-8".toMediaType())
            val req = Request.Builder().url("$serverUrl/report_status").post(body).build()
            http.newCall(req).execute().close()
        } catch (_: Exception) {}
    }

    private fun emitLog(msg: String) {
        onLogCallback?.invoke(msg)
    }

    private fun buildNotification(text: String): Notification {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val ch = NotificationChannel(CHANNEL_ID, "BookingRoomAuto Bridge", NotificationManager.IMPORTANCE_LOW)
            getSystemService(NotificationManager::class.java).createNotificationChannel(ch)
        }
        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setContentTitle("BookingRoomAuto Companion")
            .setContentText(text)
            .setSmallIcon(android.R.drawable.ic_menu_compass)
            .setOngoing(true)
            .build()
    }
}

