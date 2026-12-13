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
import com.hoanvuonq.bookingmobile.otp.OtpCodeExtractor
import com.hoanvuonq.bookingmobile.otp.OtpRouter
import com.hoanvuonq.bookingmobile.api.VinpearlApiClient
import com.hoanvuonq.bookingmobile.overlay.FloatingBubbleService
import com.hoanvuonq.bookingmobile.security.AppSecurityGuard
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
        const val PKG_MYVINPEARL = "net.cloudhms.booking.vinpearl"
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

        fun reportWaitingOtp(hotel: String, accountEmail: String, maskedEmail: String, requestId: String) {
            activeInstance?.let { svc ->
                svc.scope.launch {
                    svc.reportStatus(
                        mapOf(
                            "device_id" to svc.deviceId,
                            "status" to "waiting_otp",
                            "hotel_name" to hotel,
                            "account_email" to accountEmail,
                            "masked_email" to maskedEmail,
                            "otp_request_id" to requestId,
                            "message" to "Chờ mã OTP 6 số (${maskedEmail.ifEmpty { accountEmail }})"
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
    private var scheduledFireJob: Job? = null
    private var lastCommandTs: Double = 0.0
    private var lastCommandAcceptedAt: Long = 0L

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
        scheduledFireJob?.cancel()
        MyVinpearlAccessibilityService.pendingJob = null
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
            val targetPkg = prefs.getString("target_package", PKG_MYVINPEARL) ?: PKG_MYVINPEARL
            val targetName = prefs.getString("target_app_name", null)?.takeIf { it.isNotBlank() }
                ?: runCatching {
                    val info = packageManager.getApplicationInfo(targetPkg, 0)
                    packageManager.getApplicationLabel(info).toString()
                }.getOrDefault("MyVinpearl")

            val installed = runCatching { packageManager.getLaunchIntentForPackage(targetPkg) != null }.getOrDefault(false)
            val appSlotsPayload = listOf(
                mapOf(
                    "slot_index" to 1,
                    "label" to "App 1 · $targetName",
                    "space_name" to "Đơn màn hình (1 luồng)",
                    "package_name" to targetPkg,
                    "android_user_id" to 0,
                    "assigned_account" to "",
                    "status" to if (installed) "Sẵn sàng" else "Chưa cài"
                )
            )
            val installedCount = if (installed) 1 else 0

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
                "device_name" to modelLabel,
                "os_type" to "Android ${Build.VERSION.RELEASE}",
                "cloned_app_name" to targetName,
                "cloned_package" to targetPkg,
                "installed_slots" to installedCount,
                "total_slots" to 1,
                "screen_state" to screenState,
                "battery_pct" to batteryPct,
                "accessibility_ok" to MyVinpearlAccessibilityService.isConnected,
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
                        emitLog("✓ Đã kết nối với Server [$deviceId] ($targetName · 1 luồng đơn màn hình)")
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
            val isWaitingOtp = MyVinpearlAccessibilityService.isWaitingForOtp()
            delay(when {
                isWaitingOtp -> 400L
                isCloud -> 2500L
                else -> 250L
            })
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
                val cmdTs = runCatching { cmd.get("timestamp")?.asDouble ?: 0.0 }.getOrDefault(0.0)
                val nowMs = System.currentTimeMillis()
                // Chống reset vòng lặp khi hàng đợi dồn nhiều lệnh execute_ui_booking trùng hoặc bấm liên tục
                if (cmdTs > 0.0 && cmdTs == lastCommandTs) {
                    emitLog("⏭ Bỏ qua lệnh execute_ui_booking trùng lặp.")
                    return
                }
                if (MyVinpearlAccessibilityService.pendingJob != null && nowMs - lastCommandAcceptedAt < 15_000L) {
                    emitLog("⏭ Tác vụ đang chạy — bỏ qua lệnh đè để không reset về bước 1.")
                    return
                }
                lastCommandTs = cmdTs
                lastCommandAcceptedAt = nowMs
                triggerAccessibilityBooking(cmd, mode = "FIRE")
            }
            "submit_otp" -> {
                val rawCode = cmd.get("otp_code")?.asString?.trim()
                    ?: cmd.get("otp")?.asString?.trim()
                    ?: cmd.get("code")?.asString?.trim()
                    ?: ""
                val rawText = cmd.get("otp_text")?.asString?.trim() ?: ""
                val resolved = rawCode.filter { it.isDigit() }.takeIf { it.length == 6 }
                    ?: OtpCodeExtractor.extract(rawText.ifEmpty { rawCode })
                    ?: ""
                if (resolved.length == 6 && OtpRouter.deliverCode(resolved, source = "YBooking PC (IMAP)")) {
                    emitLog("🔑 [OTP] Đã nhận mã 6 số từ YBooking PC → đang tự điền & bấm Xác nhận!")
                } else {
                    emitLog("⚠ [OTP] Nhận lệnh submit_otp nhưng không có mã hợp lệ hoặc chưa có tác vụ chờ OTP.")
                }
            }
            "stop_hunt" -> {
                activeHuntJob?.cancel()
                scheduledFireJob?.cancel()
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
        val prefPoints = cmd.get("preferred_points")?.asInt ?: cmd.get("points")?.asInt ?: 0
        val allowFallbackPts = cmd.get("allow_fallback_points")?.asBoolean ?: true
        val roomsPerOrder = (cmd.get("rooms_per_order")?.asInt ?: cmd.get("rooms")?.asInt ?: 1).coerceIn(1, 8)
        val targetBookings = (cmd.get("target_bookings")?.asInt ?: 1).coerceAtLeast(1)

        val job = BookingUiJob(
            lastName = cmd.get("booker_last_name")?.asString ?: "Bui",
            firstName = cmd.get("booker_first_name")?.asString ?: "Xuan Toan",
            email = cmd.get("booker_email")?.asString ?: "",
            phone = cmd.get("booker_phone")?.asString ?: "",
            username = cmd.get("username")?.asString?.trim() ?: "",
            password = cmd.get("password")?.asString ?: "",
            contractCode = cmd.get("contract_code")?.asString?.trim() ?: "",
            hotelName = cmd.get("hotel_name")?.asString ?: "",
            checkInDay = ciDay,
            checkOutDay = coDay,
            checkInIso = ciRaw,
            checkOutIso = coRaw,
            adults = cmd.get("adults")?.asInt ?: 1,
            roomsPerOrder = roomsPerOrder,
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

        // Nếu lệnh PREPARE kèm mốc giờ G (fire_at_epoch_ms) -> tự đếm giờ cục bộ chuẩn mili-giây rồi tự FIRE!
        scheduledFireJob?.cancel()
        val fireAtEpochMs = runCatching { cmd.get("fire_at_epoch_ms")?.asLong ?: 0L }.getOrDefault(0L)
        val advanceOffsetMs = runCatching { cmd.get("advance_offset_ms")?.asLong ?: 120L }.getOrDefault(120L)
        if (fireAtEpochMs > 0L && mode.equals("PREPARE", ignoreCase = true)) {
            val waitMs = (fireAtEpochMs - advanceOffsetMs) - System.currentTimeMillis()
            if (waitMs > 0L && waitMs <= 3_600_000L) {
                emitLog("⏱ Đã hẹn giờ G cục bộ: tự FIRE sau ${waitMs}ms (trừ bù ${advanceOffsetMs}ms) — không phụ thuộc độ trễ Cloud.")
                scheduledFireJob = scope.launch {
                    delay(waitMs)
                    if (MyVinpearlAccessibilityService.firePreparedJobNow()) {
                        emitLog("🔥 [AUTO-FIRE ĐÚNG GIỜ G] Kích hoạt bấm Tìm phòng ngay!")
                    }
                }
            }
        }

        val prefs = getSharedPreferences("booking_companion", MODE_PRIVATE)
        val targetPkg = cmd.get("package_name")?.asString?.takeIf { it.isNotBlank() }
            ?: prefs.getString("target_package", PKG_MYVINPEARL)
            ?: PKG_MYVINPEARL

        // YBooking v2.0.0: 1 máy = 1 luồng đơn màn hình — phóng thẳng MyVinpearl qua Trợ năng (miễn BAL Android 15)
        if (MyVinpearlAccessibilityService.launchTargetInCurrentUser(targetPkg)) {
            emitLog("✓ [YBooking] Đã phóng $targetPkg (đơn màn hình · miễn BAL)!")
        } else {
            runCatching {
                val launchIntent = packageManager.getLaunchIntentForPackage(targetPkg)
                if (launchIntent != null) {
                    launchIntent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    startActivity(launchIntent)
                    emitLog("✓ [YBooking] Đã phóng $targetPkg.")
                } else {
                    emitLog("⚠ Chưa cài $targetPkg trên thiết bị này.")
                }
            }.onFailure { e ->
                emitLog("⚠ Không mở được $targetPkg: ${e.message}")
            }
        }
        emitLog("Đã nhận lệnh [$mode] từ YBooking PC (${job.hotelName} · TK: ${job.username.ifEmpty { "đã đăng nhập" }}) → $targetPkg")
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

