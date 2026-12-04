package com.hoanvuonq.bookingmobile.bridge

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Intent
import android.os.Build
import android.os.IBinder
import androidx.core.app.NotificationCompat
import com.google.gson.Gson
import com.google.gson.JsonObject
import com.google.gson.JsonParser
import com.hoanvuonq.bookingmobile.accessibility.BookingUiJob
import com.hoanvuonq.bookingmobile.accessibility.MyVinpearlAccessibilityService
import com.hoanvuonq.bookingmobile.api.VinpearlApiClient
import com.hoanvuonq.bookingmobile.overlay.FloatingBubbleService
import kotlinx.coroutines.*
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.util.concurrent.TimeUnit

class BridgePollerService : Service() {

    companion object {
        const val CHANNEL_ID = "booking_bridge_channel"
        const val EXTRA_SERVER_URL = "server_url"
        @Volatile var isRunning = false
        @Volatile var onLogCallback: ((String) -> Unit)? = null
    }

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private val gson = Gson()
    private val http = OkHttpClient.Builder()
        .connectTimeout(5, TimeUnit.SECONDS)
        .readTimeout(8, TimeUnit.SECONDS)
        .build()
    private val apiClient = VinpearlApiClient()
    private var serverUrl: String = "http://192.168.1.10:8765"
    private var activeHuntJob: Job? = null

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        serverUrl = intent?.getStringExtra(EXTRA_SERVER_URL)?.trimEnd('/') ?: serverUrl
        startForeground(1001, buildNotification("Đang kết nối PC: $serverUrl"))
        isRunning = true
        emitLog("BridgePollerService đã bật — kết nối tới $serverUrl")

        scope.launch {
            pollLoop()
        }
        return START_STICKY
    }

    override fun onDestroy() {
        isRunning = false
        activeHuntJob?.cancel()
        scope.cancel()
        emitLog("Đã dừng BridgePollerService.")
        super.onDestroy()
    }

    private suspend fun pollLoop() {
        while (isRunning) {
            try {
                val req = Request.Builder().url("$serverUrl/poll").get().build()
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
            } catch (e: Exception) {
                emitLog("Chờ kết nối PC ($serverUrl): ${e.message}")
                delay(1500)
            }
            delay(250)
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
            "execute_ui_booking" -> {
                triggerAccessibilityBooking(cmd)
            }
            "stop_hunt" -> {
                activeHuntJob?.cancel()
                emitLog("Đã nhận lệnh DỪNG săn phòng từ PC.")
                reportStatus(mapOf("status" to "stopped"))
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

    private fun triggerAccessibilityBooking(cmd: JsonObject) {
        val job = BookingUiJob(
            lastName = cmd.get("booker_last_name")?.asString ?: "Bui",
            firstName = cmd.get("booker_first_name")?.asString ?: "Xuan Toan",
            email = cmd.get("booker_email")?.asString ?: "",
            phone = cmd.get("booker_phone")?.asString ?: "",
            hotelName = cmd.get("hotel_name")?.asString ?: ""
        )
        MyVinpearlAccessibilityService.pendingJob = job

        // Mở thẳng app MyVinpearl thật (Play Integrity 100% nguyên bản)
        val launchIntent = packageManager.getLaunchIntentForPackage("net.cloudhms.booking.vinpearl")
        if (launchIntent != null) {
            launchIntent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP)
            startActivity(launchIntent)
            emitLog("Đã bật MyVinpearl → AccessibilityService đang tự điền & chốt đơn...")
        } else {
            emitLog("LỖI: Chưa cài app MyVinpearl (net.cloudhms.booking.vinpearl) trên máy!")
        }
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

