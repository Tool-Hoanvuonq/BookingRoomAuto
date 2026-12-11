package com.hoanvuonq.bookingmobile.api

import com.google.gson.Gson
import com.google.gson.JsonObject
import com.google.gson.JsonParser
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.security.SecureRandom
import java.util.concurrent.TimeUnit

data class LoginTokens(
    val accessToken: String,
    val vin3sToken: String,
    val userId: String,
    val villaOwnerId: String
)

data class OwnerSummary(
    val ownerId: String,
    val validYear: Int,
    val remainingPoints: Int,
    val firstName: String,
    val lastName: String,
    val email: String,
    val phone: String
)

data class RoomSearchHit(
    val propertyId: String,
    val propertyCode: String,
    val hotelName: String,
    val roomTypeName: String,
    val ratePlanCode: String,
    val availableQuantity: Int,
    val pointsRequired: Int
)

class VinpearlApiClient {
    companion object {
        private const val LOGIN_URL = "https://booking-identity-api.vinpearl.com/api/frontend/externallogin/login"
        private const val BASE_HMS = "https://premium-api.product.cloudhms.io/mobile-vinpearl"
        private const val VILLA_OWNER_URL = "$BASE_HMS/villa-owner?isIncludedNextYear=true"
        private const val SEARCH_URL = "$BASE_HMS/booking/get-multiple-room-availability-with-paging-new"
        private const val VERIFY_URL = "$BASE_HMS/villa-owner/verify-availability"
        private val JSON_MEDIA = "application/json; charset=utf-8".toMediaType()
    }

    private val gson = Gson()
    private val http = OkHttpClient.Builder()
        .connectTimeout(12, TimeUnit.SECONDS)
        .readTimeout(15, TimeUnit.SECONDS)
        .build()

    @Volatile var accessToken: String = ""
    @Volatile var vin3sToken: String = ""

    fun setTokens(access: String, vin3s: String) {
        accessToken = access.trim()
        vin3sToken = vin3s.trim()
    }

    private fun baseHeaders(builder: Request.Builder, withAuth: Boolean = true): Request.Builder {
        builder
            .header("User-Agent", "VinHMS/vinpearl_experience_android-6.2.2 (Build 2011261968; Android 15; SM-S928U1)")
            .header("X-App-Platform", "android")
            .header("X-App-Version", "6.2.2")
            .header("X-Distribution-Channel", "402e1fd7-8d21-4383-9e85-6a18a2aa8844")
            .header("Accept-Language", "vi-VN,vi;q=0.9")
            .header("Accept", "application/json")
        if (withAuth && accessToken.isNotEmpty()) {
            builder.header("Authorization", "Bearer $accessToken")
        }
        if (withAuth && vin3sToken.isNotEmpty()) {
            builder.header("Vin3S-Authorization", "https://vin3s.au.auth0.com/api/v2 bearer $vin3sToken")
        }
        return builder
    }

    fun login(username: String, password: String): LoginTokens? {
        val bytes = ByteArray(32)
        SecureRandom().nextBytes(bytes)
        val deviceId = bytes.joinToString("") { "%02x".format(it) }

        val bodyMap = mapOf(
            "channel" to 3,
            "username" to username,
            "password" to password,
            "deviceId" to deviceId,
            "gdpr_optin" to true,
            "organization_code" to "vinpearl",
            "appPlatform" to "android",
            "appVersion" to "6.2.2"
        )
        val req = baseHeaders(
            Request.Builder().url(LOGIN_URL).post(gson.toJson(bodyMap).toRequestBody(JSON_MEDIA)),
            withAuth = false
        ).build()

        http.newCall(req).execute().use { resp ->
            if (!resp.isSuccessful) return null
            val root = JsonParser.parseString(resp.body?.string() ?: return null).asJsonObject
            val data = root.getAsJsonObject("data") ?: return null
            val acc = data.get("accessToken")?.asString ?: ""
            val v3s = data.get("vin3sToken")?.asString ?: ""
            val uid = data.get("userId")?.asString ?: data.get("userID")?.asString ?: ""
            val oid = data.get("villaOwnerId")?.asString ?: ""
            setTokens(acc, v3s)
            return LoginTokens(acc, v3s, uid, oid)
        }
    }

    fun fetchOwners(): List<OwnerSummary> {
        val req = baseHeaders(Request.Builder().url(VILLA_OWNER_URL).get()).build()
        http.newCall(req).execute().use { resp ->
            if (!resp.isSuccessful) return emptyList()
            val root = JsonParser.parseString(resp.body?.string() ?: return emptyList()).asJsonObject
            val arr = root.getAsJsonArray("data") ?: return emptyList()
            val result = mutableListOf<OwnerSummary>()
            for (el in arr) {
                if (!el.isJsonObject) continue
                val o = el.asJsonObject
                val ann = o.get("annualPoint")?.asInt ?: 0
                val used = o.get("usedPoint")?.asInt ?: 0
                val pi = o.getAsJsonObject("villaOwnerPersonInfo")
                result.add(
                    OwnerSummary(
                        ownerId = o.get("villaOwnerId")?.asString ?: o.get("id")?.asString ?: "",
                        validYear = o.get("validYear")?.asInt ?: 0,
                        remainingPoints = maxOf(0, ann - used),
                        firstName = pi?.get("firstName")?.asString?.trim() ?: "",
                        lastName = pi?.get("lastName")?.asString?.trim() ?: "",
                        email = pi?.get("email")?.asString?.trim() ?: "",
                        phone = pi?.get("phone")?.asString?.trim() ?: ""
                    )
                )
            }
            return result
        }
    }

    fun verifyPoints(arrivalDate: String, villaOwnerId: String, email: String, points: Int, stayNight: Int = 1): Boolean {
        val cleanDate = arrivalDate.substringBefore("T").trim() + "T07:00:00Z"
        val payload = mapOf(
            "arrivalDate" to cleanDate,
            "los" to stayNight,
            "point" to -kotlin.math.abs(points),
            "stayNight" to -kotlin.math.abs(stayNight),
            "userEmail" to email,
            "villaOwnerId" to villaOwnerId
        )
        val req = baseHeaders(
            Request.Builder().url(VERIFY_URL).post(gson.toJson(payload).toRequestBody(JSON_MEDIA))
        ).build()
        http.newCall(req).execute().use { resp ->
            if (!resp.isSuccessful) return false
            val root = JsonParser.parseString(resp.body?.string() ?: return false).asJsonObject
            return (root.get("isSuccess")?.asBoolean == true) && (root.get("data")?.asBoolean == true)
        }
    }

    fun searchAvailability(
        propertyId: String,
        propertyCode: String,
        hotelName: String,
        checkinDate: String,
        checkoutDate: String,
        villaOwnerId: String,
        adults: Int = 1,
        children: Int = 0,
        rooms: Int = 1
    ): List<RoomSearchHit> {
        val arrIso = checkinDate.substringBefore("T").trim() + "T07:00:00Z"
        val depIso = checkoutDate.substringBefore("T").trim() + "T07:00:00Z"
        val body = mapOf(
            "arrivalDate" to arrIso,
            "departureDate" to depIso,
            "distributionChannelId" to "402e1fd7-8d21-4383-9e85-6a18a2aa8844",
            "propertyIds" to listOf(propertyId),
            "roomOccupancy" to mapOf("numberOfAdult" to adults, "otherOccupancies" to emptyList<Any>()),
            "numberOfRoom" to rooms,
            "isVillaOwner" to true,
            "villaOwnerId" to villaOwnerId,
            "includePoint" to true,
            "pageIndex" to 1,
            "pageSize" to 20
        )
        val req = baseHeaders(
            Request.Builder().url(SEARCH_URL).post(gson.toJson(body).toRequestBody(JSON_MEDIA))
        ).build()

        http.newCall(req).execute().use { resp ->
            if (!resp.isSuccessful) return emptyList()
            val text = resp.body?.string() ?: return emptyList()
            val root = JsonParser.parseString(text).asJsonObject
            val data = root.get("data") ?: return emptyList()
            val hits = mutableListOf<RoomSearchHit>()
            // Parse gọn danh sách rates/roomTypes có availableQuantity > 0
            extractHitsRecursive(data.asJsonObject, propertyId, propertyCode, hotelName, hits)
            return hits
        }
    }

    private fun extractHitsRecursive(
        obj: JsonObject,
        propertyId: String,
        propertyCode: String,
        hotelName: String,
        out: MutableList<RoomSearchHit>
    ) {
        if (obj.has("roomTypes") && obj.get("roomTypes").isJsonArray) {
            for (rtEl in obj.getAsJsonArray("roomTypes")) {
                if (!rtEl.isJsonObject) continue
                val rt = rtEl.asJsonObject
                val rName = rt.get("name")?.asString ?: rt.get("roomTypeName")?.asString ?: "Room"
                val avail = rt.get("availableQuantity")?.asInt ?: rt.get("numberOfRoomAvailable")?.asInt ?: 0
                val pts = rt.get("point")?.asInt ?: rt.get("pointsRequired")?.asInt ?: 20
                val rateCode = rt.get("ratePlanCode")?.asString ?: "VCBBCD"
                if (avail > 0) {
                    out.add(RoomSearchHit(propertyId, propertyCode, hotelName, rName, rateCode, avail, pts))
                }
            }
        }
        for (entry in obj.entrySet()) {
            val v = entry.value
            if (v.isJsonObject) {
                extractHitsRecursive(v.asJsonObject, propertyId, propertyCode, hotelName, out)
            } else if (v.isJsonArray) {
                for (item in v.asJsonArray) {
                    if (item.isJsonObject) {
                        extractHitsRecursive(item.asJsonObject, propertyId, propertyCode, hotelName, out)
                    }
                }
            }
        }
    }
}

