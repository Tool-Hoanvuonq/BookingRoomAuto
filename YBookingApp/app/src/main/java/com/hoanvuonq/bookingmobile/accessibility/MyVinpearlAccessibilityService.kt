    package com.hoanvuonq.bookingmobile.accessibility

    import android.accessibilityservice.AccessibilityService
    import android.accessibilityservice.AccessibilityServiceInfo
    import android.accessibilityservice.GestureDescription
    import android.content.ClipData
    import android.content.ClipboardManager
    import android.content.Context
    import android.graphics.Path
    import android.os.Build
    import android.os.Bundle
    import android.os.Handler
    import android.os.HandlerThread
    import android.os.SystemClock
    import android.view.accessibility.AccessibilityEvent
    import android.view.accessibility.AccessibilityNodeInfo
    import android.view.accessibility.AccessibilityWindowInfo
    import com.hoanvuonq.bookingmobile.bridge.BridgePollerService
    import com.hoanvuonq.bookingmobile.core.FastActionEngine
    import com.hoanvuonq.bookingmobile.otp.OtpRouter
    import com.hoanvuonq.bookingmobile.overlay.FloatingBubbleService
    import com.vinpearl.pointsniper.PointSniperAccessibilityService
    import org.json.JSONArray
    import org.json.JSONObject
    import java.util.Calendar

    /**
    * BẢN VÁ 2026-12-08 — dựa trên MyVinpearlAccessibilityService.kt của bro.
    *
    * Những gì đã sửa so với bản gốc (đánh số theo mục trong REVIEW):
    *  F1  Bắt popup lỗi CHỈ trong cửa sổ dialog -> hết false-positive "500" trong giá phòng.
    *  F2  Lịch: điều hướng theo tv_month_name + iv_next_month/iv_previous_month trước khi bấm ngày.
    *  F3  Bấm btnNext KHÔNG còn cộng completedBookings; phải thấy "Đặt chỗ thành công"/"Mã đặt chỗ".
    *  F4  Guard tiền mặt trước khi chốt (giống APK: gặp giá tiền mặt thì dừng, không đặt).
    *  F5  State theo cửa sổ, cooldown theo cửa sổ (không còn cooldown toàn cục chặn mọi cửa sổ).
    *  F6  BACK chỉ bấm khi đúng cửa sổ đó đang focus (không đá sang cửa sổ khác).
    *  F7  pendingJob = null không xoá state của các cửa sổ khác giữa vòng lặp.
    *  F8  Tìm node có cuộn (findWithScroll) cho form dài / RecyclerView khi chia đôi màn.
    *  F9  Chạy trên HandlerThread, debounce event -> không nghẽn main thread khi 2-4 cửa sổ.
    *  F10 Không xử lý song song nhiều cửa sổ cùng package trừ khi allowMultiWindow = true
    *      (cùng 1 user = cùng 1 tài khoản -> đặt trùng).
    *
    * LƯU Ý: file này chưa build được trong môi trường review (thiếu android.jar + module
    * BridgePollerService/FloatingBubbleService của project). Cần compile trong project thật.
    */

    /** Toàn bộ resource-id đã xác nhận từ APK MyVinpearl 6.2.3. */
    object VpIds {
        const val PKG = "net.cloudhms.booking.vinpearl"
        private fun id(name: String) = "$PKG:id/$name"

        // 1. Chọn khách sạn / khu vực
        val CV_HOTEL = id("cvHotel")
        val V_BAR_ADDRESS = id("vBarAddress")
        val ET_KEYWORD = id("etKeyword")
        val SEARCH_ET = id("search_et")
        val LOCATION_NAME_TV = id("location_name_tv")
        val RV_LIST = id("rvList")
        val V_ITEM = id("vItem")
        val RV_ROOM = id("rvRoom")
        val BTN_MANAGE_BOOKING = id("btn_manage_booking")
        val BTN_RIGHT = id("btnRight")

        // 2. Ngày & điểm
        val V_DATES = id("vDates")
        val CHECK_IN_DATE_TV = id("check_in_date_tv")
        val CHECK_IN_MONTH_TV = id("check_in_month_tv")
        val CHECK_OUT_DATE_TV = id("check_out_date_tv")
        val CHECK_OUT_MONTH_TV = id("check_out_month_tv")
        val ROOMS_LL = id("rooms_ll")
        val ADULTS_LL = id("adults_ll")
        val V_CALENDAR = id("vCalendar")
        val TV_MONTH_NAME = id("tv_month_name")
        val TV_DAY_NUMBER = id("tv_day_number")
        val IV_NEXT_MONTH = id("iv_next_month")
        val IV_PREV_MONTH = id("iv_previous_month")
        val BTN_DONE = id("btnDone")
        val SWITCH_USE_POINT = id("switchUsePoint")

        // 3. Số phòng & Số khách (fragment_occupy.xml + row_guest_room.xml)
        val V_OCCUPANY = id("vOccupany")
        val V_ROOMS = id("vRooms")
        val RV_ROOMS = id("rvRooms")
        val TV_ROOM = id("tvRoom")
        val TV_ROOM_NUMBER = id("tvRoomNumber")
        val IMG_PLUS_ROOM = id("imgPlusRoom")
        val IMG_MINUS_ROOM = id("imgMinusRoom")
        val V_ADULT = id("vAdult")
        val TV_ADULT = id("tvAdult")
        val IMG_PLUS_ADULT = id("imgPlusAdult")
        val IMG_MINUS_ADULT = id("imgMinusAdult")
        val IMG_MINUS_CHILDREN = id("imgMinusChildren")
        val IMG_MINUS_INFANT = id("imgMinusInfant")
        val BTN_SAVE = id("btnSave")

        // 4. Tìm phòng & trạng thái tải / trống phòng (fragment_multiple_rooms.xml + view_state.xml)
        val BTN_SEARCH = id("btnSearch")
        val BTN_SEARCH_ROOM = id("btnSearchRoom")
        val BTN_RESEARCH = id("btnResearch")
        val BTN_BOTTOM_RETRY = id("btnBottomRetry")
        val BTN_STATE_RETRY = id("btnStateRetry")
        val AV_LOADING = id("avLoading")
        val V_LOADING_CIRCLE = id("vLoadingCircle")
        val V_NO_RESULT = id("vNoResult")
        val V_EMPTY = id("vEmpty")

        // 0. Màn Đăng nhập native (fragment_login.xml + view_dialog_new_login.xml)
        val EMAIL_TIET = id("email_tiet")
        val PASSWORD_TIET = id("password_tiet")
        val LOGIN_TERM_POLICY = id("term_policy_tv")
        val BTN_LOGIN = id("btnLogin")
        val LOGIN_DIALOG_OK = id("btnOK")

        // 5. Chọn phòng & gói điểm (fragment_multiple_rooms.xml + item_room_tab_layout.xml)
        val TL_TAB_ROOM = id("tlTabRoom")
        val VIEW_PAGER_CHOOSE_ROOM = id("viewPagerChooseRoom")
        val TV_ROOM_NAME = id("tvRoomName")
        val TV_ROOM_LABEL = id("tvRoomLabel")
        val RB_RATE_NAME = id("rbRateName")
        val TV_SELECTED_ROOM = id("tvSelectedRoom")
        val BTN_SELECT = id("btnSelect")
        val TV_PRICE_BOTTOM = id("tvPriceBottom")

        // 6. Form khách & chốt đơn
        val CB_COPY_BOOKER_BTB = id("cbAgreeCopyBookerProfileBTB")
        val TIET_LAST_NAME = id("tietLastName")
        val TIET_FIRST_NAME = id("tietFirstName")
        val TIET_PHONE = id("tietPhone")
        val TIET_NATIONALITY = id("tietNationality")
        val TV_PAYMENT_TYPE = id("tvPaymentType")
        val CL_PAYMENT_TYPE = id("clPaymentType")
        val TV_POINT = id("tvPoint")
        val CB_TERM_POLICY = id("cbTermPolicy")
    val BTN_NEXT = id("btnNext")
    val IV_CLOSE = id("ivClose")
    val TV_TITLE = id("tvTitle")
    val TV_HEADER_DEFAULT = id("tvHeaderDefault")

    // 7. Màn xác thực OTP BTB (MyVinpearl 6.2.4 - fragment_otp_confirm_btb_booking.xml & fragment_otp_confirm_booking.xml)
    val OTP_VIEW = id("otp_view")
    val BTN_CONFIRM = id("btn_confirm")
    val BTN_CONFIRM_ALT = id("btnConfirm")
    val VERIFY_CODE_MB = id("verify_code_mb")
    val BTN_RESEND = id("btn_resend")
    val BTN_RESEND_ALT = id("btnResend")
    val TV_VALID_TIME = id("tv_valid_time")
    val DESCRIPTION_TV = id("description_tv")
    val TV_ERROR = id("tv_error")
    val TV_HEADING = id("tv_heading")
    val OTP_BTN_PRIMARY = id("btnPrimary")
    val OTP_BTN_SECONDARY = id("btnSecondary")
    val OTP_TV_ERROR_CODE = id("tvErrorCode")
    val OTP_TV_MESSAGE = id("tvMessage")
}

data class BookingUiJob(
    val lastName: String,
    val firstName: String,
    val email: String,
    val phone: String,
    val username: String = "",
    val password: String = "",
    val contractCode: String = "",
    val hotelName: String,
    val checkInDay: String = "",
    val checkOutDay: String = "",
    /** F2: ưu tiên ISO đầy đủ "2027-01-13". Nếu rỗng thì suy ra từ checkInDay + tháng hiện tại. */
    val checkInIso: String = "",
    val checkOutIso: String = "",
    val adults: Int = 1,
    /** Số phòng đặt cùng lúc trong 1 đơn (vd: 2 = Chọn 2 phòng, mỗi phòng `adults` người lớn). */
    val roomsPerOrder: Int = 1,
    val nationality: String = "Vietnamese",
    val stopAtPayment: Boolean = false,
    val preferredRoom: String = "",
    val preferredRooms: List<String> = emptyList(),
    val backupHotels: List<String> = emptyList(),
    val preferredPoints: Int = 0,
    val allowFallbackPoints: Boolean = true,
    val targetBookings: Int = 1,
    val copyBooker: Boolean = true,
    /** F10: mặc định chỉ điều khiển 1 cửa sổ. Xem cảnh báo trong selectTargets(). */
    val allowMultiWindow: Boolean = false,
    @Volatile var mode: String = "FIRE",
    var currentHotelIdx: Int = 0,
    var currentRoomIdx: Int = 0,
    var completedBookings: Int = 0,
    var noRoomRetries: Int = 0,
    var maxRetriesBeforeBackup: Int = 2,
    var transientErrorRetries: Int = 0,
    var maxTransientRetries: Int = 3,
    var hotelTyped: Boolean = false,
    var hotelPicked: Boolean = false,
    var datesOpened: Boolean = false,
    var checkInClicked: Boolean = false,
    var checkOutClicked: Boolean = false,
    var monthNavClicks: Int = 0,
    var dateVerifyFails: Int = 0,
    var datesDone: Boolean = false,
    var occupancyDone: Boolean = false,
    var occupancyAdjustClicks: Int = 0,
    var usePointChecked: Boolean = false,
    var preparedReady: Boolean = false,
    var roomPicked: Boolean = false,
    var filledGuest: Boolean = false,
    var filledRoomGuests: Int = 0,
    var nationalityClicked: Boolean = false,
    var nationalityPicked: Boolean = false,
    var policyChecked: Boolean = false,
    var clickedDone: Boolean = false,
    var clickedNext: Boolean = false,
    var clickedNextTs: Long = 0L,
    var clickedNextRetries: Int = 0,
    var paymentGuardChecked: Boolean = false,
    var paymentActionClicked: Boolean = false,
    var awaitingResult: Boolean = false,
    var awaitStartTs: Long = 0L,
    var needBackToHotelPicker: Boolean = false,
    var needReturnHomeForNext: Boolean = false,
    var loginEmailFilled: Boolean = false,
    var loginPasswordFilled: Boolean = false,
    var loginSubmitted: Boolean = false,
    var contractPicked: Boolean = false,
    var waitingOtp: Boolean = false,
    var otpReported: Boolean = false,
    var otpRequestId: String = "",
    var pendingOtpCode: String = "",
    var otpFilled: Boolean = false,
    var otpPasteAttempted: Boolean = false,
    var otpFillTs: Long = 0L,
    var otpSubmitted: Boolean = false,
    var otpWrongCount: Int = 0,
    var otpResendCount: Int = 0,
    var otpWaitStartTs: Long = 0L,
    var otpWaitStartWallTs: Long = 0L,
    var bookingCode: String = ""
) {
    fun hotelQueue(): List<String> {
        val list = mutableListOf<String>()
        if (hotelName.isNotBlank()) list.add(hotelName.trim())
        for (b in backupHotels) {
            val clean = b.trim()
            if (clean.isNotBlank() && list.none { it.equals(clean, ignoreCase = true) }) {
                list.add(clean)
            }
        }
        return list
    }

    fun currentHotel(): String {
        val q = hotelQueue()
        return q.getOrNull(currentHotelIdx) ?: hotelName
    }

    fun roomQueue(): List<String> {
        if (preferredRooms.isNotEmpty()) return preferredRooms.filter { it.isNotBlank() }
        if (preferredRoom.isNotBlank()) return listOf(preferredRoom)
        return emptyList()
    }

    fun currentTargetRoom(): String {
        val q = roomQueue()
        return q.getOrNull(currentRoomIdx) ?: ""
    }

    fun resetForNextBooking() {
        roomPicked = false
        filledGuest = false
        filledRoomGuests = 0
        policyChecked = false
        clickedDone = false
        clickedNext = false
        clickedNextTs = 0L
        clickedNextRetries = 0
        noRoomRetries = 0
        transientErrorRetries = 0
        datesOpened = false
        checkInClicked = false
        checkOutClicked = false
        monthNavClicks = 0
        dateVerifyFails = 0
        datesDone = false
        occupancyDone = false
        occupancyAdjustClicks = 0
        usePointChecked = false
        nationalityClicked = false
        nationalityPicked = false
        paymentGuardChecked = false
        paymentActionClicked = false
        awaitingResult = false
        awaitStartTs = 0L
        waitingOtp = false
        otpReported = false
        otpRequestId = ""
        pendingOtpCode = ""
        otpFilled = false
        otpPasteAttempted = false
        otpFillTs = 0L
        otpSubmitted = false
        otpWrongCount = 0
        otpResendCount = 0
        otpWaitStartTs = 0L
        otpWaitStartWallTs = 0L
        bookingCode = ""
    }

    fun advanceToNextRoom(): Boolean {
        val rq = roomQueue()
        if (rq.isEmpty() || currentRoomIdx + 1 >= rq.size) return false
        currentRoomIdx++
        resetForNextBooking()
        return true
    }

    fun switchToNextBackupHotel(): Boolean {
        val q = hotelQueue()
        if (currentHotelIdx + 1 >= q.size) return false
        currentHotelIdx++
        currentRoomIdx = 0
        hotelTyped = false
        hotelPicked = false
        needBackToHotelPicker = true
        resetForNextBooking()
        return true
    }
}

class MyVinpearlAccessibilityService : PointSniperAccessibilityService() {

    companion object {
        private const val MIN_ACTION_INTERVAL_MS = 35L
        private const val WATCHDOG_INTERVAL_FAST_MS = 15L
        private const val WATCHDOG_INTERVAL_NORMAL_MS = 45L
        private const val FAST_WINDOW_MS = 25_000L
        private const val GESTURE_SETTLE_MS = 160L
        private const val RESULT_TIMEOUT_MS = 25_000L
        private const val MAX_MONTH_NAV = 24

        @Volatile
        var pendingJob: BookingUiJob? = null
            set(value) {
                field = value
                activeService?.resetWindowStates(value)
                if (value != null) {
                    launchPointSniperForJob(value)
                } else {
                    PointSniperAccessibilityService.resetState()
                }
            }

        private fun launchPointSniperForJob(job: BookingUiJob) {
            val guestFull = "${job.lastName} ${job.firstName}".trim().ifEmpty { "BUI XUAN TOAN" }
            val cfg = JSONObject().apply {
                put("adults", job.adults.coerceIn(1, 5))
                put("roomType", job.currentTargetRoom().ifEmpty { "ANY" })
                put("allowFallback", job.allowFallbackPoints)
                put("guestName", guestFull)
                put("guestPhone", job.phone.ifEmpty { "0969061972" })
                put("contractCode", job.contractCode.trim())
                put("hotelName", job.currentHotel())
                put("stopAtPayment", job.stopAtPayment)
                put("checkIn", job.checkInIso.ifEmpty { "2027-03-03" })
                put("stepByStep", false)
                val guestsArr = JSONArray().apply {
                    put(JSONObject().apply {
                        put("lastName", job.lastName.ifEmpty { "BUI" })
                        put("firstName", job.firstName.ifEmpty { "XUAN TOAN" })
                        put("phone", job.phone.ifEmpty { "0969061972" })
                    })
                }
                put("guests", guestsArr)
            }
            val triggerMs = if (job.mode.equals("PREPARE", ignoreCase = true)) {
                System.currentTimeMillis() + 3_600_000L
            } else {
                0L
            }
            PointSniperAccessibilityService.configureSniper(cfg.toString(), triggerMs, 150L)
        }

        @Volatile
        var isConnected: Boolean = false
            private set

        @Volatile
        var recordMode: Boolean = false

        @Volatile
        private var recordStepSeq: Int = 0

        fun startRecording() {
            recordStepSeq = 0
            recordMode = true
            BridgePollerService.onLogCallback?.invoke(
                "🎥 [GHI LUỒNG: BẮT ĐẦU] Hãy mở MyVinpearl và thao tác đặt thử 1 đơn bình thường — mọi cú bấm/nhập/màn hình sẽ được ghi chi tiết bên dưới!"
            )
        }

        fun stopRecording() {
            recordMode = false
            BridgePollerService.onLogCallback?.invoke(
                "■ [GHI LUỒNG: KẾT THÚC] Đã ghi xong $recordStepSeq bước. Bấm 'Copy Log' để gửi!"
            )
        }

        @Volatile
        private var activeService: MyVinpearlAccessibilityService? = null

        @Volatile
        var lastTargetWindowCount: Int = 0
            private set

        fun firePreparedJobNow(): Boolean {
            val job = pendingJob ?: return false
            job.mode = "FIRE"
            job.preparedReady = false
            PointSniperAccessibilityService.targetTriggerLocalEpochMs = System.currentTimeMillis() - 1000L
            activeService?.fireAllWindowJobsNow()
            return true
        }

        fun isWaitingForOtp(): Boolean {
            if (pendingJob?.waitingOtp == true) return true
            return activeService?.hasAnyWindowWaitingOtp() == true
        }

        fun submitOtpCode(rawCode: String): Boolean {
            val clean = rawCode.filter { it.isDigit() }
            if (clean.length != 6) return false
            val job = pendingJob ?: return false
            job.pendingOtpCode = clean
            job.otpFilled = false
            job.otpFillTs = 0L
            job.otpSubmitted = false
            activeService?.injectOtpIntoActiveStates(clean)
            return true
        }

        fun triggerToggleSplitScreen(): Boolean {
            val svc = activeService ?: return false
            return runCatching { svc.performGlobalAction(GLOBAL_ACTION_TOGGLE_SPLIT_SCREEN) }
                .getOrDefault(false)
        }

        fun triggerGoHome(): Boolean {
            val svc = activeService ?: return false
            return runCatching { svc.performGlobalAction(GLOBAL_ACTION_HOME) }.getOrDefault(false)
        }

        fun activeContextOrNull(): android.content.Context? = activeService

        fun launchTargetInCurrentUser(pkg: String = VpIds.PKG): Boolean {
            val svc = activeService ?: return false
            return runCatching {
                val intent = svc.packageManager.getLaunchIntentForPackage(pkg) ?: return false
                intent.addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK)
                svc.startActivity(intent)
                true
            }.getOrDefault(false)
        }
    }

    private class WindowState(job: BookingUiJob) {
        var job: BookingUiJob = job
        var lastActionTs: Long = 0L
        var lastUiFingerprint: Int = 0
        var lastProgressTs: Long = SystemClock.uptimeMillis()
        var lastSnapTs: Long = 0L
        var cooldownUntil: Long = 0L
        var lastSeenTs: Long = SystemClock.uptimeMillis()
    }

    private val states = HashMap<Int, WindowState>()
    private val lastGestureTs = HashMap<Int, Long>()
    private var workerThread: HandlerThread? = null
    private var worker: Handler? = null
    private var pulseScheduled = false
    private var warnedMultiWindow = false
    private var windowFlagsChecked = false

    override fun onServiceConnected() {
        PointSniperAccessibilityService.externalLogForwarder =
            PointSniperAccessibilityService.LogForwarder { msg ->
                BridgePollerService.onLogCallback?.invoke(msg)
            }
        super.onServiceConnected()
        isConnected = true
        activeService = this

        val thread = HandlerThread("vp-a11y-worker").also { it.start() }
        workerThread = thread
        worker = Handler(thread.looper)

        checkWindowFlags()
        emitLog("✓ Trợ năng MyVinpearl đã kết nối (v2.3.4 · PointSniper 100% + OTP ĐT).")
    }

    /** F8/F9: cần FLAG_RETRIEVE_INTERACTIVE_WINDOWS thì `windows` mới trả về danh sách thật. */
    private fun checkWindowFlags() {
        if (windowFlagsChecked) return
        windowFlagsChecked = true
        runCatching {
            val info: AccessibilityServiceInfo? = serviceInfo
            val flags = info?.flags ?: 0
            if (flags and AccessibilityServiceInfo.FLAG_RETRIEVE_INTERACTIVE_WINDOWS == 0) {
                emitLog("⚠ accessibility_service_config THIẾU flagRetrieveInteractiveWindows -> chỉ thấy 1 cửa sổ.")
            }
        }
    }

    override fun onInterrupt() {}

    override fun onDestroy() {
        isConnected = false
        if (activeService === this) activeService = null
        worker?.removeCallbacksAndMessages(null)
        workerThread?.quitSafely()
        workerThread = null
        worker = null
        super.onDestroy()
    }

    // ---------------------------------------------------------------- vòng quét

    private var lastRecTextKey: String = ""
    private var lastRecTextTs: Long = 0L
    private var lastRecScreenKey: String = ""
    private var lastRecScreenTs: Long = 0L

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        if (event != null && recordMode) {
            runCatching { recordManualEvent(event) }
            return
        }
        super.onAccessibilityEvent(event)
    }

    /**
     * Hook chạy NGAY ĐẦU PointSniperAccessibilityService.processWindow(root):
     *  1) Tự đăng nhập MyVinpearl 6.2.4 nếu máy đang ở màn Login và PC có gửi tài khoản/mật khẩu.
     *  2) Nếu PC để trống mã hợp đồng -> tự chọn dòng hợp đồng có số điểm > 0.
     *  3) Màn OTP 6.2.4 (otp_view) -> tự nhận mã từ OtpRouter (Thông báo Mail + SMS + PC IMAP) -> điền & bấm Xác nhận.
     *  4) Xác minh đặt phòng thành công (Mã đặt chỗ / Quản lý đặt phòng) -> báo PC Tool & dừng sạch.
     * Mọi bước 1..11 còn lại chạy 100% nguyên bản lõi PointSniperAccessibilityService.java!
     */
    private var lastPreHookActionTs: Long = 0L

    override fun handleYBookingPreHook(root: AccessibilityNodeInfo): Boolean {
        val job = pendingJob ?: return false
        val activeHotel = job.currentHotel()
        val now = SystemClock.uptimeMillis()

        // 1. Màn OTP 6.2.4 (ưu tiên cao nhất — không bị cooldown 400ms chặn)
        if (handleOtpScreen(root.windowId, root, job, activeHotel)) return true

        // 2. Xác minh đặt phòng thành công sau OTP / thanh toán
        if (job.otpSubmitted || PointSniperAccessibilityService.paymentReachedTime > 0L) {
            val raw = collectLimitedScreenText(root)
            val low = raw.lowercase()
            if (low.contains("đặt chỗ thành công") || low.contains("đặt phòng thành công") ||
                low.contains("quản lý đặt phòng") || low.contains("mã đặt chỗ")
            ) {
                val code = Regex("\\b[A-Z]{2,5}-\\d{2}-[A-Z0-9]{2,8}\\b").find(raw)?.value ?: ""
                emitLog("🎉 [PointSniper + YBooking] Đặt phòng THÀNH CÔNG! Mã: ${code.ifEmpty { "OK" }}")
                BridgePollerService.reportBookingProgress("booking_done", activeHotel, 1, job.targetBookings)
                FloatingBubbleService.updateBubbleState("DONE", "Đặt thành công!", vibrate = true)
                PointSniperAccessibilityService.resetState()
                pendingJob = null
                return true
            }
        }

        // Chống spam-click ở nhịp 8ms cho Auto-Login & Auto-Contract
        if (now - lastPreHookActionTs < 400L) return false

        // 3. Auto-Login 6.2.4
        if (handleAutoLoginIfNeeded(root, job)) {
            lastPreHookActionTs = now
            return true
        }

        // 4. Chọn tự động hợp đồng điểm > 0 nếu PC để trống contractCode (chỉ bấm 1 lần rồi chờ 400ms cho sheet đóng)
        if (job.contractCode.isBlank()) {
            val payItems = root.findAccessibilityNodeInfosByViewId(VpIds.CL_PAYMENT_TYPE) ?: emptyList()
            if (payItems.isNotEmpty()) {
                fun extractRowPoints(row: AccessibilityNodeInfo): Int {
                    val ptTxt = findFirst(row, VpIds.TV_POINT)?.text?.toString().orEmpty() + " " + collectRowText(row)
                    return Regex("(\\d[\\d.,]*)\\s*(?:điểm|diem|point)", RegexOption.IGNORE_CASE)
                        .find(ptTxt)?.groupValues?.get(1)?.replace(".", "")?.replace(",", "")?.toIntOrNull() ?: -1
                }
                val validPointRows = payItems.filter { row ->
                    val txt = collectRowText(row).lowercase()
                    !(txt.contains("không sử dụng") || txt.contains("khong su dung") || txt.contains("not use") || txt.contains("no point"))
                }
                val best = validPointRows.filter { extractRowPoints(it) > 0 }.maxByOrNull { extractRowPoints(it) }
                    ?: validPointRows.firstOrNull()
                if (best != null && clickNodeOrParent(best)) {
                    lastPreHookActionTs = now
                    emitLog("✓ [Auto-Contract] Đã chọn hợp đồng điểm: ${collectRowText(best).take(45)}")
                    return true
                }
            }
        }
        return false
    }

    /** Ghi lại chính xác 100% từng thao tác tay của khách trên MyVinpearl (ID thật + class + text + bounds + danh sách ID màn hình). */
    private fun recordManualEvent(event: AccessibilityEvent) {
        val pkg = event.packageName?.toString().orEmpty()
        if (pkg != VpIds.PKG) return
        val now = SystemClock.uptimeMillis()

        when (event.eventType) {
            AccessibilityEvent.TYPE_VIEW_CLICKED, AccessibilityEvent.TYPE_VIEW_SELECTED -> {
                val src = event.source
                val kind = if (event.eventType == AccessibilityEvent.TYPE_VIEW_CLICKED) "CLICK" else "SELECT"
                var idName = ""
                var clsName = event.className?.toString()?.substringAfterLast('.').orEmpty()
                var txt = ""
                var checkedStr = ""
                var boundsStr = ""

                if (src != null) {
                    var cur: AccessibilityNodeInfo? = src
                    var depth = 0
                    while (cur != null && depth <= 3) {
                        val vid = cur.viewIdResourceName?.substringAfter("id/", "").orEmpty()
                        if (vid.isNotEmpty() && idName.isEmpty()) idName = "id/$vid"
                        val t = cur.text?.toString()?.trim().orEmpty()
                        val cd = cur.contentDescription?.toString()?.trim().orEmpty()
                        if (txt.isEmpty()) txt = t.ifEmpty { cd }
                        if (idName.isNotEmpty() && txt.isNotEmpty()) break
                        cur = cur.parent
                        depth++
                    }
                    if (txt.isEmpty()) txt = collectRowText(src).take(60)
                    clsName = src.className?.toString()?.substringAfterLast('.').orEmpty()
                    if (src.isCheckable) checkedStr = " checked=${src.isChecked}"
                    val r = android.graphics.Rect()
                    src.getBoundsInScreen(r)
                    boundsStr = " [${r.left},${r.top},${r.right},${r.bottom}]"
                } else {
                    txt = event.text.joinToString(" ").trim().take(60)
                }

                // Không lộ mật khẩu hay mã OTP thật
                val safeTxt = if (src?.isPassword == true) "***" else txt.replace("\n", " ").take(60)
                recordStepSeq++
                emitLog(
                    "REC #${"%02d".format(recordStepSeq)} $kind | ${idName.ifEmpty { "(no-id)" }} ($clsName) " +
                        "text=\"$safeTxt\"$checkedStr$boundsStr"
                )
            }

            AccessibilityEvent.TYPE_VIEW_TEXT_CHANGED -> {
                val src = event.source
                val vid = src?.viewIdResourceName?.substringAfter("id/", "").orEmpty()
                val rawTxt = event.text.joinToString("").trim()
                val key = "$vid|$rawTxt"
                if (key == lastRecTextKey && now - lastRecTextTs < 500L) return
                lastRecTextKey = key
                lastRecTextTs = now
                val safeTxt = when {
                    src?.isPassword == true -> "***"
                    Regex("^\\d{6}$").matches(rawTxt) -> "<6-digits>"
                    else -> rawTxt.replace("\n", " ").take(45)
                }
                val clsName = src?.className?.toString()?.substringAfterLast('.') ?: "EditText"
                recordStepSeq++
                emitLog("REC #${"%02d".format(recordStepSeq)} TEXT  | ${if (vid.isNotEmpty()) "id/$vid" else "(no-id)"} ($clsName) val=\"$safeTxt\"")
            }

            AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED -> {
                val cls = event.className?.toString()?.substringAfterLast('.').orEmpty()
                if (cls.isEmpty() || cls == "FrameLayout" || cls == "LinearLayout") return
                if (cls == lastRecScreenKey && now - lastRecScreenTs < 1200L) return
                lastRecScreenKey = cls
                lastRecScreenTs = now

                val root = rootInActiveWindow
                val visibleIds = LinkedHashSet<String>()
                if (root != null) {
                    var visited = 0
                    fun scanIds(n: AccessibilityNodeInfo?) {
                        if (n == null || visited > 220 || visibleIds.size >= 16) return
                        visited++
                        val vid = n.viewIdResourceName?.substringAfter("id/", "").orEmpty()
                        if (vid.isNotEmpty() && !vid.startsWith("vDivider") && !vid.startsWith("image")) {
                            visibleIds.add(vid)
                        }
                        for (i in 0 until n.childCount) scanIds(n.getChild(i))
                    }
                    scanIds(root)
                }
                recordStepSeq++
                emitLog("REC #${"%02d".format(recordStepSeq)} SCREEN| $cls | ids=[${visibleIds.joinToString(", ")}]")
            }
        }
    }

    @Volatile
    private var watchdogActive: Boolean = false

    @Volatile
    private var fastWindowUntilTs: Long = 0L

    private val watchdogRunnable = object : Runnable {
        override fun run() {
            if (!watchdogActive || pendingJob == null) {
                watchdogActive = false
                return
            }
            if (!recordMode) {
                runCatching { tick() }
            }
            val delay = if (SystemClock.uptimeMillis() < fastWindowUntilTs) {
                WATCHDOG_INTERVAL_FAST_MS
            } else {
                WATCHDOG_INTERVAL_NORMAL_MS
            }
            worker?.postDelayed(this, delay)
        }
    }

    fun startContinuousWatchdog() {
        val h = worker ?: return
        fastWindowUntilTs = SystemClock.uptimeMillis() + FAST_WINDOW_MS
        if (watchdogActive) return
        watchdogActive = true
        h.removeCallbacks(watchdogRunnable)
        h.postDelayed(watchdogRunnable, WATCHDOG_INTERVAL_FAST_MS)
    }

    fun stopContinuousWatchdog() {
        watchdogActive = false
        worker?.removeCallbacks(watchdogRunnable)
    }

    fun triggerManualPulse() {
        worker?.removeCallbacksAndMessages(null)
        pulseScheduled = false
        watchdogActive = false
        worker?.post { runCatching { tick() } }
        if (pendingJob != null) startContinuousWatchdog()
    }

    /** Khi vừa nhận job mới từ PC: quét ngay 1 phát rồi để watchdog 60ms chạy liên tục. */
    fun scheduleInitialPulses() {
        val h = worker ?: return
        startContinuousWatchdog()
        h.post { runCatching { tick() } }
    }

    private fun computeUiFingerprint(root: AccessibilityNodeInfo): Int {
        var h = 17
        h = 31 * h + root.windowId
        val cnt = root.childCount
        h = 31 * h + cnt
        val limit = minOf(cnt, 8)
        for (i in 0 until limit) {
            val c = root.getChild(i) ?: continue
            h = 31 * h + (c.viewIdResourceName?.hashCode() ?: 0)
            h = 31 * h + (c.text?.toString()?.hashCode() ?: 0)
            h = 31 * h + c.childCount
        }
        return h
    }

    private fun tick() {
        val template = pendingJob ?: return
        val now = SystemClock.uptimeMillis()
        val all = collectTargetWindows()
        lastTargetWindowCount = all.size
        if (all.isEmpty()) return

        val targets = selectTargets(all, template)
        for ((winId, root) in targets) {
            val st = stateFor(winId, template)
            st.lastSeenTs = now
            if (now < st.cooldownUntil) continue
            if (now - (lastGestureTs[winId] ?: 0L) < GESTURE_SETTLE_MS) continue

            // Fast-gate giống PointSniper UiActionGate: UI vừa đổi fingerprint -> bấm NGAY, không đợi MIN_ACTION_INTERVAL_MS.
            val fp = computeUiFingerprint(root)
            if (fp == st.lastUiFingerprint && now - st.lastActionTs < MIN_ACTION_INTERVAL_MS) continue

            if (pendingJob == null) break // F7: job vừa kết thúc -> thoát vòng, không xoá state cửa sổ khác

            val acted = runCatching { processBookingScreen(winId, root, st.job) }
                .getOrElse { e ->
                    emitLog("⚠ Lỗi xử lý cửa sổ $winId: ${e.message}")
                    false
                }
            if (acted) {
                val tNow = SystemClock.uptimeMillis()
                st.lastActionTs = tNow
                st.lastUiFingerprint = fp
                st.lastProgressTs = tNow
            } else if (!st.job.preparedReady && !st.job.waitingOtp &&
                now - st.lastProgressTs >= 3500L && now - st.lastSnapTs >= 5000L
            ) {
                st.lastSnapTs = now
                emitStallSnapshot(root, st.job)
            }
        }
        pruneStates(all.map { it.first }.toSet())
    }

    /** Khi đứng màn > 3.5s mà không có thao tác mới -> tự in 1 dòng snapshot đầy đủ cờ trạng thái + ID + nút đang hiện để bắt lỗi tức thì. */
    private fun emitStallSnapshot(root: AccessibilityNodeInfo, job: BookingUiJob) {
        val visIds = LinkedHashSet<String>()
        val visBtns = LinkedHashSet<String>()
        var visited = 0
        fun scan(n: AccessibilityNodeInfo?) {
            if (n == null || visited > 220) return
            visited++
            if (n.isVisibleToUser) {
                val vid = n.viewIdResourceName?.substringAfter("id/", "").orEmpty()
                if (vid.isNotEmpty() && visIds.size < 14 && !vid.startsWith("vDivider") && !vid.startsWith("image")) {
                    visIds.add(vid)
                }
                val txt = n.text?.toString()?.trim().orEmpty()
                if (txt.isNotEmpty() && txt.length <= 28 && (n.isClickable || n.className?.toString()?.contains("Button") == true) && visBtns.size < 8) {
                    visBtns.add("\"$txt\"")
                }
            }
            for (i in 0 until n.childCount) scan(n.getChild(i))
        }
        scan(root)
        emitLog(
            "🔎 [SNAP] pt=${job.usePointChecked} h=${job.hotelPicked} d=${job.datesDone} occ=${job.occupancyDone} " +
                "rm=${job.roomPicked} g=${job.filledGuest} nxt=${job.clickedNext} | ids=[${visIds.joinToString(",")}] | btns=[${visBtns.joinToString(",")}]"
        )
    }

    private fun collectTargetWindows(): List<Pair<Int, AccessibilityNodeInfo>> {
        val result = ArrayList<Pair<Int, AccessibilityNodeInfo>>(4)
        // Fast-path: lấy rootInActiveWindow trước, bỏ hẳn TYPE_SYSTEM (IME/status bar) để cắt 100-300ms binder IPC/nhịp.
        val active = rootInActiveWindow
        if (active != null && active.packageName?.toString() == VpIds.PKG) {
            result.add(active.windowId to active)
        }
        runCatching {
            val appWindows = windows.filter { it.type == AccessibilityWindowInfo.TYPE_APPLICATION }
            if (appWindows.size <= 1 && result.isNotEmpty()) return@runCatching
            for (win in appWindows) {
                if (result.any { it.first == win.id }) continue
                val root = win.root ?: continue
                if (root.packageName?.toString() == VpIds.PKG) result.add(win.id to root)
            }
        }
        return result
    }

    /**
     * F10: nhiều cửa sổ cùng package trong 1 user = CÙNG 1 tài khoản (chung cookie/session).
     * Chạy song song chỉ an toàn khi thật sự muốn đặt nhiều phòng cho cùng account.
     */
    private fun selectTargets(
        all: List<Pair<Int, AccessibilityNodeInfo>>,
        template: BookingUiJob
    ): List<Pair<Int, AccessibilityNodeInfo>> {
        if (all.size <= 1) return all
        if (template.allowMultiWindow) return all

        if (!warnedMultiWindow) {
            warnedMultiWindow = true
            emitLog("⚠ Có ${all.size} cửa sổ MyVinpearl — chỉ điều khiển 1 (tránh đặt trùng cùng 1 account).")
        }
        val focused = all.firstOrNull { isWindowFocused(it.first) }
            ?: all.firstOrNull { isWindowActive(it.first) }
        return listOf(focused ?: all.first())
    }

    private fun isWindowFocused(id: Int): Boolean =
        runCatching { windows.firstOrNull { it.id == id }?.isFocused == true }.getOrDefault(false)

    private fun isWindowActive(id: Int): Boolean =
        runCatching { windows.firstOrNull { it.id == id }?.isActive == true }.getOrDefault(false)

    private fun stateFor(winId: Int, template: BookingUiJob): WindowState {
        synchronized(states) {
            states[winId]?.let { return it }
            val created = WindowState(template.copy())
            states[winId] = created
            return created
        }
    }

    /** F7: xoá state khi job kết thúc, KHÔNG đụng vào vòng lặp đang chạy. */
    private fun resetWindowStates(template: BookingUiJob?) {
        synchronized(states) {
            states.clear()
            warnedMultiWindow = false
        }
        FastActionEngine.reset()
        OtpRouter.reset()
        if (template != null) emitLog("↺ Đã nạp job mới cho ${template.currentHotel()} (${template.mode}).")
    }

    private fun fireAllWindowJobsNow() {
        synchronized(states) {
            for (st in states.values) {
                st.job.mode = "FIRE"
                st.job.preparedReady = false
            }
        }
        triggerManualPulse()
    }

    private fun hasAnyWindowWaitingOtp(): Boolean {
        synchronized(states) {
            return states.values.any { it.job.waitingOtp }
        }
    }

    private fun injectOtpIntoActiveStates(code: String) {
        synchronized(states) {
            for (st in states.values) {
                st.job.pendingOtpCode = code
                st.job.otpFilled = false
                st.job.otpSubmitted = false
            }
        }
        scheduleInitialPulses()
    }

    private fun pruneStates(alive: Set<Int>) {
        val now = SystemClock.uptimeMillis()
        synchronized(states) {
            val it = states.entries.iterator()
            while (it.hasNext()) {
                val e = it.next()
                if (e.key !in alive && now - e.value.lastSeenTs > 60_000L) it.remove()
            }
        }
    }

    // ---------------------------------------------------------------- state machine

    private fun processBookingScreen(
        winId: Int,
        root: AccessibilityNodeInfo,
        job: BookingUiJob
    ): Boolean {
        val isPrepare = job.mode.equals("PREPARE", ignoreCase = true)
        val activeHotel = job.currentHotel()

        // 0A. Đang lùi về màn chọn khách sạn sau khi đổi sang KS Backup (tránh bấm nhầm BTN_SELECT của KS cũ)
        if (!isPrepare && job.needBackToHotelPicker) {
            val atHotelPicker = findFirst(root, VpIds.ET_KEYWORD) != null ||
                findFirst(root, VpIds.SEARCH_ET) != null ||
                findFirst(root, VpIds.V_BAR_ADDRESS) != null ||
                findFirst(root, VpIds.CV_HOTEL) != null
            if (atHotelPicker) {
                job.needBackToHotelPicker = false
            } else {
                backInWindow(winId, root)
                emitLog("↩ Đang lùi về màn chọn KS để đổi sang Backup: $activeHotel")
                return true
            }
        }

        // 0B. Đang quay về Trang chủ / Form tìm để đặt đơn liên tiếp tiếp theo (targetBookings > 1)
        if (!isPrepare && job.needReturnHomeForNext) {
            val atSearchOrHome = findFirst(root, VpIds.BTN_SEARCH_ROOM) != null ||
                findFirst(root, VpIds.BTN_SEARCH) != null ||
                findFirst(root, VpIds.V_BAR_ADDRESS) != null ||
                findFirst(root, VpIds.CV_HOTEL) != null
            if (atSearchOrHome) {
                job.needReturnHomeForNext = false
                // Nếu đã về thẳng Trang chủ (chỉ có CV_HOTEL, không có V_DATES) thì chọn lại KS từ đầu
                if (findFirst(root, VpIds.V_DATES) == null) {
                    job.hotelTyped = false
                    job.hotelPicked = false
                }
            } else {
                val homeBtn = findByTextContains(root, "Về trang chủ")
                    ?: findByTextContains(root, "Trang chủ")
                    ?: findFirst(root, VpIds.IV_CLOSE)
                if (homeBtn != null && clickNodeOrParent(homeBtn)) {
                    emitLog("↩ Quay về Trang chủ chuẩn bị đơn tiếp theo (${job.completedBookings + 1}/${job.targetBookings}).")
                    return true
                }
                backInWindow(winId, root)
                return true
            }
        }

        // 0C. Tự động đăng nhập MyVinpearl nếu máy đang ở màn Login và PC có gửi username/password
        if (handleAutoLoginIfNeeded(root, job)) return true

        // 0D. Màn xác thực OTP MyVinpearl 6.2.4 (bắt ngay kể cả khi chưa bật awaitingResult)
        if (!isPrepare && handleOtpScreen(winId, root, job, activeHotel)) return true

        // A. Đang chờ kết quả sau khi bấm thanh toán (F3)
        if (!isPrepare && job.awaitingResult) {
            return checkBookingResult(winId, root, job, activeHotel)
        }

        // B. Popup lỗi — F1: chỉ đọc text trong cửa sổ dialog
        if (!isPrepare && handleErrorPopupIfPresent(winId, root, job, activeHotel)) return true

        // C. Phân biệt cứng 3 trạng thái trên màn Danh sách phòng:
        //    1) ĐANG TẢI (avLoading / vLoadingCircle) -> đứng yên chờ, KHÔNG reload, KHÔNG back.
        //    2) ĐÃ CÓ PHÒNG (tvRoomName / rbRateName / btnSelect) -> bỏ qua hoàn toàn bước reload, nhảy thẳng vào chọn phòng!
        //    3) THẬT SỰ HẾT PHÒNG (btnStateRetry / btnBottomRetry / btnResearch / vNoResult / vEmpty) -> nghỉ random 900-1500ms rồi reload.
        if (!isPrepare) {
            val hasLoadedRooms = findFirst(root, VpIds.TV_ROOM_NAME) != null ||
                findFirst(root, VpIds.RB_RATE_NAME) != null ||
                findFirst(root, VpIds.BTN_SELECT) != null
            val isRoomLoading = findFirst(root, VpIds.AV_LOADING) != null ||
                findFirst(root, VpIds.V_LOADING_CIRCLE) != null

            if (isRoomLoading && !hasLoadedRooms) {
                return false
            }

            if (!hasLoadedRooms) {
                val retryBtn = findFirst(root, VpIds.BTN_STATE_RETRY)
                    ?: findFirst(root, VpIds.BTN_BOTTOM_RETRY)
                    ?: findFirst(root, VpIds.BTN_RESEARCH)
                val emptyView = findFirst(root, VpIds.V_NO_RESULT)
                    ?: findFirst(root, VpIds.V_EMPTY)

                if (retryBtn != null) {
                    val jitterMs = (900L..1500L).random()
                    synchronized(states) { states[winId]?.cooldownUntil = SystemClock.uptimeMillis() + jitterMs }
                    if (job.noRoomRetries < job.maxRetriesBeforeBackup) {
                        job.noRoomRetries++
                        if (clickNodeOrParent(retryBtn)) {
                            emitLog("↻ [$activeHotel] Chưa có phòng — bấm tải lại (${job.noRoomRetries}/${job.maxRetriesBeforeBackup}, chờ ${jitterMs}ms).")
                            return true
                        }
                    } else if (job.switchToNextBackupHotel()) {
                        val nextH = job.currentHotel()
                        emitLog("🔀 Hết phòng tại $activeHotel → KS Backup: $nextH")
                        FloatingBubbleService.updateBubbleState("RUNNING", "Backup → $nextH")
                        backInWindow(winId, root)
                        return true
                    } else {
                        if (clickNodeOrParent(retryBtn)) {
                            emitLog("↻ Hết KS Backup — tiếp tục tải lại ($activeHotel, chờ ${jitterMs}ms).")
                            return true
                        }
                    }
                } else if (emptyView != null && (findFirst(root, VpIds.VIEW_PAGER_CHOOSE_ROOM) != null || findFirst(root, VpIds.TL_TAB_ROOM) != null)) {
                    // MyVinpearl 6.2.4 không có SwipeRefreshLayout trên Danh sách phòng -> Back về form tìm (đã giữ sẵn KS/ngày/số phòng) để bấm Tìm lại
                    val jitterMs = (900L..1500L).random()
                    synchronized(states) { states[winId]?.cooldownUntil = SystemClock.uptimeMillis() + jitterMs }
                    if (job.noRoomRetries < job.maxRetriesBeforeBackup || !job.switchToNextBackupHotel()) {
                        job.noRoomRetries++
                        backInWindow(winId, root)
                        emitLog("↻ [$activeHotel] Màn trống phòng (vNoResult/vEmpty) → lùi về form Tìm lại (lần ${job.noRoomRetries}, nghỉ ${jitterMs}ms).")
                        return true
                    } else {
                        val nextH = job.currentHotel()
                        emitLog("🔀 Hết phòng tại $activeHotel → KS Backup: $nextH")
                        FloatingBubbleService.updateBubbleState("RUNNING", "Backup → $nextH")
                        backInWindow(winId, root)
                        return true
                    }
                }
            }
        }

        // D. Guard loại thanh toán (F4) — dừng nếu kết quả là tiền mặt
        if (!isPrepare && handlePaymentTypeGuard(root, job, activeHotel)) return true

        // E. Form khách + chốt đơn
        if (!isPrepare) {
            val handled = handleGuestForm(winId, root, job, isPrepare = false)
            if (handled) return true
        }

        // F0. Màn danh sách kết quả KS có nút btnNext = "Xem phòng" (REC #60) hoặc tóm tắt giỏ có btnNext = "Đặt ngay" (REC #62)
        if (!isPrepare) {
            val nextRaw = findFirst(root, VpIds.BTN_NEXT)
            val nextTxt = nextRaw?.text?.toString()?.trim()?.lowercase().orEmpty()
            if (nextRaw != null && nextRaw.isEnabled) {
                if (nextTxt.contains("xem phòng") || nextTxt.contains("xem phong") || nextTxt.contains("view room")) {
                    if (clickNodeOrParent(nextRaw)) {
                        emitLog("➜ Bấm Xem phòng (btnNext).")
                        return true
                    }
                }
                if (nextTxt.contains("đặt ngay") || nextTxt.contains("dat ngay") || nextTxt.contains("book now")) {
                    if (clickNodeOrParent(nextRaw)) {
                        job.roomPicked = true
                        emitLog("➜ Bấm Đặt ngay (btnNext) → sang màn Xác nhận.")
                        return true
                    }
                }
            }
        }

        // F. Màn chọn hạng phòng & gói điểm (hỗ trợ cả 1 phòng lẫn nhiều phòng trong 1 đơn: Phòng 1 → Phòng 2 → Đặt phòng)
        if (!isPrepare && !job.roomPicked) {
            val selectedRoomNode = findFirst(root, VpIds.TV_SELECTED_ROOM)
            val tabRoomNode = findFirst(root, VpIds.TL_TAB_ROOM)
            val onMultiRoomScreen = selectedRoomNode != null || tabRoomNode != null ||
                findFirst(root, VpIds.VIEW_PAGER_CHOOSE_ROOM) != null
            val onRoomScreen = onMultiRoomScreen ||
                findFirst(root, VpIds.BTN_SELECT) != null ||
                findFirst(root, VpIds.TV_ROOM_NAME) != null ||
                findFirst(root, VpIds.RB_RATE_NAME) != null

            if (onMultiRoomScreen && selectedRoomNode != null) {
                val selTxt = selectedRoomNode.text?.toString()?.trim().orEmpty()
                val m = Regex("(\\d+)\\s*/\\s*(\\d+)").find(selTxt)
                val curSel = m?.groupValues?.get(1)?.toIntOrNull() ?: 0
                val totRooms = m?.groupValues?.get(2)?.toIntOrNull() ?: job.roomsPerOrder.coerceAtLeast(1)

                // Đã chọn đủ số phòng (vd 1/1 hoặc 2/2) → bấm nút "Đặt phòng" (btnNext)
                if (totRooms > 0 && curSel >= totRooms) {
                    val bookNowBtn = findFirst(root, VpIds.BTN_NEXT)
                        ?: findByTextContains(root, "Đặt phòng")
                        ?: findByTextContains(root, "Book now")
                    if (bookNowBtn != null && bookNowBtn.isEnabled && clickNodeOrParent(bookNowBtn)) {
                        job.roomPicked = true
                        job.noRoomRetries = 0
                        emitLog("✓ Đã chọn đủ $curSel/$totRooms phòng → Bấm Đặt phòng (btnNext)!")
                        FloatingBubbleService.updateBubbleState("RUNNING", "Đặt $curSel/$totRooms phòng ($activeHotel)")
                        return true
                    }
                } else {
                    // Chưa chọn đủ phòng (vd 0/2 hoặc 1/2): đảm bảo đang đứng ở tab Phòng (curSel + 1)
                    val targetTabIdx = curSel.coerceAtLeast(0)
                    val tabLabels = root.findAccessibilityNodeInfosByViewId(VpIds.TV_ROOM_LABEL) ?: emptyList()
                    if (tabLabels.size > targetTabIdx) {
                        val desiredTab = tabLabels[targetTabIdx]
                        val tabSelected = desiredTab.isSelected || desiredTab.parent?.isSelected == true
                        if (!tabSelected && clickNodeOrParent(desiredTab)) {
                            emitLog("➜ Chuyển sang tab ${desiredTab.text ?: "Phòng ${targetTabIdx + 1}"} ($curSel/$totRooms).")
                            return true
                        }
                    }

                    // Chọn hạng phòng & gói điểm trên tab hiện tại
                    val targetRoom = job.currentTargetRoom()
                    if (targetRoom.isNotEmpty()) {
                        val roomNodes = root.findAccessibilityNodeInfosByViewId(VpIds.TV_ROOM_NAME) ?: emptyList()
                        roomNodes.firstOrNull {
                            (it.text?.toString() ?: "").contains(targetRoom, ignoreCase = true)
                        }?.let { clickNodeOrParent(it) }
                    }

                    val rateNodes = root.findAccessibilityNodeInfosByViewId(VpIds.RB_RATE_NAME) ?: emptyList()
                    if (rateNodes.isNotEmpty()) {
                        val ratePicked = pickPointRateNode(rateNodes, job.preferredPoints, job.allowFallbackPoints)
                        if (!ratePicked && rateNodes.size > 1 && !job.allowFallbackPoints) {
                            if (job.switchToNextBackupHotel()) {
                                emitLog("⚠ Không có gói ${job.preferredPoints} điểm tại $activeHotel → KS Backup: ${job.currentHotel()}")
                                backInWindow(winId, root)
                                return true
                            }
                        }
                        if (ratePicked) {
                            findFirst(root, VpIds.BTN_SELECT)?.let { clickNodeOrParent(it) }
                            emitLog("✓ Chọn gói điểm cho Phòng ${targetTabIdx + 1}/$totRooms (đang $curSel/$totRooms).")
                            return true
                        }
                    }

                    val btnSelect = findWithScroll(winId, root, VpIds.BTN_SELECT)
                    if (btnSelect != null && clickNodeOrParent(btnSelect)) {
                        emitLog("✓ Bấm Chọn phòng cho Phòng ${targetTabIdx + 1}/$totRooms.")
                        return true
                    }
                }
            } else if (onRoomScreen) {
                val targetRoom = job.currentTargetRoom()
                if (targetRoom.isNotEmpty()) {
                    val roomNodes = root.findAccessibilityNodeInfosByViewId(VpIds.TV_ROOM_NAME) ?: emptyList()
                    roomNodes.firstOrNull {
                        (it.text?.toString() ?: "").contains(targetRoom, ignoreCase = true)
                    }?.let { clickNodeOrParent(it) }
                }

                val rateNodes = root.findAccessibilityNodeInfosByViewId(VpIds.RB_RATE_NAME) ?: emptyList()
                if (rateNodes.isNotEmpty()) {
                    val ratePicked = pickPointRateNode(rateNodes, job.preferredPoints, job.allowFallbackPoints)
                    if (!ratePicked && rateNodes.size > 1 && !job.allowFallbackPoints) {
                        if (job.switchToNextBackupHotel()) {
                            emitLog("⚠ Không có gói ${job.preferredPoints} điểm tại $activeHotel → KS Backup: ${job.currentHotel()}")
                            backInWindow(winId, root)
                            return true
                        }
                    }
                }

                val actionBtn = findFirst(root, VpIds.BTN_SELECT)
                    ?: findFirst(root, VpIds.BTN_NEXT)?.takeIf {
                        val t = it.text?.toString()?.lowercase().orEmpty()
                        t.contains("đặt phòng") || t.contains("dat phong") || t.contains("chọn")
                    }
                    ?: findWithScroll(winId, root, VpIds.BTN_SELECT)
                if (actionBtn != null && actionBtn.isEnabled && clickNodeOrParent(actionBtn)) {
                    job.roomPicked = true
                    job.noRoomRetries = 0
                    emitLog("✓ Chọn phòng [$targetRoom] → bấm ${actionBtn.text ?: "Đặt phòng"}.")
                    FloatingBubbleService.updateBubbleState("RUNNING", "Đã chọn phòng ($activeHotel)")
                    return true
                }
            }
        }

        // G. Nhập từ khóa khách sạn (fragment_search_location.xml: search_et -> vLastSearch hoặc rvList)
        //    Nếu đang đứng trên màn search_et (kể cả khi hotelPicked=true do MyVinpearl tự reset KS sau khi chọn hợp đồng điểm) -> tự chọn lại ngay!
        val kwInput = findFirst(root, VpIds.ET_KEYWORD) ?: findFirst(root, VpIds.SEARCH_ET)
        if (kwInput != null && activeHotel.isNotEmpty()) {
            // REC #15: Nếu tên KS đã hiện sẵn ngay trong danh sách gần đây (vLastSearch / rvList) -> bấm thẳng 0ms!
            val directHit = findByTextContains(root, activeHotel)?.takeIf { it != kwInput }
            if (directHit != null && clickNodeOrParent(directHit)) {
                job.hotelTyped = true
                job.hotelPicked = true
                emitLog("✓ Chọn thẳng khách sạn: ${directHit.text ?: activeHotel}")
                return true
            }
            val curTyped = kwInput.text?.toString()?.trim().orEmpty()
            val alreadyTyped = curTyped.isNotEmpty() && curTyped.contains(activeHotel.take(8), ignoreCase = true)
            if (!alreadyTyped) {
                setNodeText(kwInput, activeHotel)
                job.hotelTyped = true
                job.hotelPicked = false
                emitLog("✓ Nhập khách sạn: $activeHotel")
                return true
            }
            val rvList = findFirst(root, VpIds.RV_LIST)
            val rvHit = if (rvList != null) {
                findByTextContains(rvList, activeHotel)
                    ?: findByTextContains(rvList, activeHotel.substringAfterLast(" ").takeIf { it.length >= 3 } ?: activeHotel)
                    ?: (0 until rvList.childCount).firstNotNullOfOrNull { idx -> rvList.getChild(idx) }
            } else null
            val locNode = rvHit ?: findFirst(root, VpIds.LOCATION_NAME_TV) ?: findFirst(root, VpIds.V_ITEM)
            if (locNode != null && clickNodeOrParent(locNode)) {
                job.hotelPicked = true
                emitLog("✓ Đã chọn khách sạn: ${locNode.text ?: activeHotel}")
                return true
            }
            return false
        }

        // H. Lịch (F2 — có điều hướng tháng + cooldown 450ms chống bấm đúp khi trượt tháng)
        if (!job.datesDone && findFirst(root, VpIds.V_CALENDAR) != null) {
            if (handleCalendar(winId, root, job, activeHotel)) return true
        }

        // H2. Chọn số khách (vOccupany → vAdult / imgPlusAdult / imgMinusAdult → btnSave)
        if (!job.occupancyDone && handleOccupancy(root, job)) return true

        // H3. Chọn mã hợp đồng điểm nếu PC có truyền contractCode (vd VRC-28-08A / VEC-08-27)
        if (!job.contractPicked && job.contractCode.isNotBlank()) {
            val cNode = findByTextContains(root, job.contractCode)
            if (cNode != null && clickNodeOrParent(cNode)) {
                job.contractPicked = true
                emitLog("✓ Đã chọn hợp đồng điểm: ${job.contractCode}")
                return true
            }
        }

        // I. Bật Dùng điểm: hỗ trợ cả switchUsePoint lẫn dropdown tvPaymentType ("Không sử dụng điểm" -> chọn gói điểm/hợp đồng trên fragment_booking_hotel.xml)
        if (!job.usePointChecked) {
            // I1. Đang mở danh sách chọn hợp đồng điểm (row_payment_type_item.xml: clPaymentType + tvPaymentType + tvPoint)
            //     ƯU TIÊN dòng có số điểm > 0 (tránh chọn nhầm hợp đồng 0 điểm!)
            val payItems = root.findAccessibilityNodeInfosByViewId(VpIds.CL_PAYMENT_TYPE) ?: emptyList()
            if (payItems.isNotEmpty()) {
                fun extractRowPoints(row: AccessibilityNodeInfo): Int {
                    val ptTxt = findFirst(row, VpIds.TV_POINT)?.text?.toString().orEmpty() + " " + collectRowText(row)
                    return Regex("(\\d[\\d.,]*)\\s*(?:điểm|diem|point)", RegexOption.IGNORE_CASE)
                        .find(ptTxt)?.groupValues?.get(1)?.replace(".", "")?.replace(",", "")?.toIntOrNull() ?: -1
                }
                val validPointRows = payItems.filter { row ->
                    val txt = collectRowText(row).lowercase()
                    val isNoPoint = txt.contains("không sử dụng") || txt.contains("khong su dung") || txt.contains("not use") || txt.contains("no point")
                    !isNoPoint
                }
                val chosenByCode = if (job.contractCode.isNotBlank()) {
                    validPointRows.filter { collectRowText(it).contains(job.contractCode, ignoreCase = true) }
                        .maxByOrNull { extractRowPoints(it) }
                } else null
                val pointRow = chosenByCode?.takeIf { extractRowPoints(it) != 0 }
                    ?: validPointRows.filter { extractRowPoints(it) > 0 }.maxByOrNull { extractRowPoints(it) }
                    ?: chosenByCode
                    ?: validPointRows.firstOrNull()
                if (pointRow != null && clickNodeOrParent(pointRow)) {
                    job.usePointChecked = true
                    job.contractPicked = true
                    // MyVinpearl tự xóa ô KS khi đổi từ "Không sử dụng điểm" sang Hợp đồng điểm -> reset để chọn lại KS chuẩn
                    job.hotelPicked = false
                    job.hotelTyped = false
                    emitLog("✓ Đã chọn thanh toán bằng điểm: ${collectRowText(pointRow).take(45)}")
                    return true
                }
            }

            // I2. Trên form tìm kiếm fragment_booking_hotel.xml: kiểm tra tvPaymentType ("Không sử dụng điểm" -> bấm mở danh sách)
            val payTypeNode = findFirst(root, VpIds.TV_PAYMENT_TYPE)
            if (payTypeNode != null && findFirst(root, VpIds.V_DATES) != null) {
                val ptText = payTypeNode.text?.toString()?.trim().orEmpty()
                val ptLow = ptText.lowercase()
                val isNotUsingPoint = ptLow.isEmpty() ||
                    ptLow.contains("không sử dụng") ||
                    ptLow.contains("khong su dung") ||
                    ptLow.contains("not use") ||
                    ptLow.contains("không dùng")
                if (!isNotUsingPoint) {
                    job.usePointChecked = true
                    emitLog("✓ Đã bật Dùng điểm sẵn ($ptText).")
                } else if (clickNodeOrParent(payTypeNode)) {
                    emitLog("➜ Mở chọn Dùng điểm (tvPaymentType: \"$ptText\").")
                    return true
                }
            }

            // I3. Fallback layout có switchUsePoint
            findFirst(root, VpIds.SWITCH_USE_POINT)?.let { sw ->
                job.usePointChecked = true
                if (!sw.isChecked && clickNodeOrParent(sw)) {
                    emitLog("✓ Đã bật Dùng điểm (switchUsePoint).")
                    return true
                }
            }
        }

        // J. Mở lịch (đọc trực tiếp ngày đang hiển thị trên form tìm phòng giống PointSniper: check_in_date_tv/month_tv)
        if (job.hotelPicked && !job.datesDone && job.checkInIso.ifEmpty { job.checkInDay }.isNotEmpty()) {
            val locNow = findFirst(root, VpIds.LOCATION_NAME_TV)?.text?.toString()?.trim()?.lowercase().orEmpty()
            val locEmpty = locNow.contains("tìm địa điểm") || locNow.contains("tim dia diem") || locNow.contains("search destination")
            if (locEmpty) {
                job.hotelPicked = false
                job.hotelTyped = false
            } else {
                val inIso = resolveIso(job.checkInIso, job.checkInDay)
                val outIso = resolveIso(job.checkOutIso, job.checkOutDay)
                if (dateOnSearchFormMatches(root, inIso, outIso)) {
                    job.datesDone = true
                    emitLog("✓ Ngày trên form đã khớp ($inIso → $outIso).")
                } else {
                    findFirst(root, VpIds.V_DATES)?.let { datesBtn ->
                        if (clickNodeOrParent(datesBtn)) {
                            job.datesOpened = true
                            emitLog("➜ Mở lịch chọn ngày (vDates).")
                            return true
                        }
                    }
                }
            }
        }

        // K. Nút tìm phòng (chỉ bấm khi đã chọn xong KS, ngày, số phòng/khách và Dùng điểm)
        val onSearchForm = findFirst(root, VpIds.V_ROOMS) == null && (
            findFirst(root, VpIds.BTN_SEARCH_ROOM) != null ||
                findFirst(root, VpIds.BTN_SEARCH) != null ||
                findFirst(root, VpIds.V_DATES) != null ||
                findFirst(root, VpIds.SWITCH_USE_POINT) != null ||
                findFirst(root, VpIds.V_OCCUPANY) != null
            )
        val readyToSearch = (job.hotelPicked || activeHotel.isEmpty()) &&
            (job.datesDone || job.checkInIso.ifEmpty { job.checkInDay }.isEmpty()) &&
            job.occupancyDone &&
            (job.usePointChecked || (findFirst(root, VpIds.TV_PAYMENT_TYPE) == null && findFirst(root, VpIds.SWITCH_USE_POINT) == null))
        val searchBtn = if (onSearchForm && readyToSearch) {
            findFirst(root, VpIds.BTN_SEARCH)
                ?: findFirst(root, VpIds.BTN_SEARCH_ROOM)
                ?: findWithScroll(winId, root, VpIds.BTN_SEARCH)
                ?: findWithScroll(winId, root, VpIds.BTN_SEARCH_ROOM)
        } else null
        if (searchBtn != null) {
            if (isPrepare) {
                if (!job.preparedReady) {
                    job.preparedReady = true
                    emitLog("⏸ [PREPARE XONG] $activeHotel (${job.checkInDay}→${job.checkOutDay}) — chờ lệnh FIRE.")
                    FloatingBubbleService.updateBubbleState("READY", "Chờ giờ G ($activeHotel)")
                    BridgePollerService.reportBookingProgress(
                        status = "prepared_ready",
                        hotel = activeHotel,
                        completed = 0,
                        target = job.targetBookings
                    )
                }
                return false
            }
            if (clickNodeOrParent(searchBtn)) {
                emitLog("🔍 [FIRE] Bấm Tìm phòng tại $activeHotel.")
                FloatingBubbleService.updateBubbleState("RUNNING", "Đang tải phòng ($activeHotel)...")
                return true
            }
        }

        // L. Mở khung chọn khách sạn:
        //    - Trên màn Trang chủ (fragment_home.xml): bấm cvHotel ("Khách sạn")
        //    - Trên màn Tìm phòng (fragment_booking_hotel.xml): bấm location_name_tv (nếu text đã khớp activeHotel thì đánh dấu hotelPicked = true luôn)
        if (!job.hotelPicked && activeHotel.isNotEmpty()) {
            val onBookingHotelForm = findFirst(root, VpIds.V_DATES) != null && findFirst(root, VpIds.V_OCCUPANY) != null
            if (onBookingHotelForm) {
                val locTv = findFirst(root, VpIds.LOCATION_NAME_TV)
                if (locTv != null) {
                    val curLoc = locTv.text?.toString()?.trim().orEmpty()
                    if (curLoc.isNotEmpty() && curLoc.contains(activeHotel, ignoreCase = true)) {
                        job.hotelPicked = true
                        job.hotelTyped = true
                        emitLog("✓ Đã có sẵn khách sạn: $curLoc")
                        return true
                    }
                    if (clickNodeOrParent(locTv)) {
                        emitLog("➜ Mở ô tìm khách sạn (location_name_tv).")
                        return true
                    }
                }
            }
            val openHotel = findFirst(root, VpIds.V_BAR_ADDRESS) ?: findFirst(root, VpIds.CV_HOTEL)
            if (openHotel != null && clickNodeOrParent(openHotel)) {
                emitLog("➜ Mở khung chọn khách sạn.")
                return true
            }
        }

        return false
    }

    // ---------------------------------------------------------------- tự động đăng nhập (YBooking v2.0)

    private fun collectEditTexts(root: AccessibilityNodeInfo): List<AccessibilityNodeInfo> {
        val out = ArrayList<AccessibilityNodeInfo>(4)
        var visited = 0
        fun walk(n: AccessibilityNodeInfo?) {
            if (n == null || visited > 180 || out.size >= 6) return
            visited++
            val cls = n.className?.toString().orEmpty()
            if (n.isEditable || cls.endsWith("EditText")) {
                out.add(n)
            }
            for (i in 0 until n.childCount) walk(n.getChild(i))
        }
        walk(root)
        return out
    }

    /** Nếu MyVinpearl đang ở màn Login (fragment_login.xml) và PC đã đẩy username/password -> tự điền, tick term_policy_tv & bấm btnLogin. */
    private fun handleAutoLoginIfNeeded(root: AccessibilityNodeInfo, job: BookingUiJob): Boolean {
        if (job.username.isBlank() || job.password.isBlank()) return false
        if (job.loginSubmitted) return false

        // Không chạy ở màn form khách hay trang chủ đã đăng nhập
        if (findFirst(root, VpIds.V_BAR_ADDRESS) != null ||
            findFirst(root, VpIds.CV_HOTEL) != null ||
            findFirst(root, VpIds.TIET_LAST_NAME) != null
        ) {
            return false
        }

        // Nếu hiện popup view_dialog_new_login ("Đồng ý" = btnOK) -> bấm qua
        findFirst(root, VpIds.LOGIN_DIALOG_OK)?.let { okBtn ->
            if (clickNodeOrParent(okBtn)) {
                emitLog("🔐 [YBooking] Bấm Đồng ý popup đăng nhập (btnOK).")
                return true
            }
        }

        val edits = collectEditTexts(root)
        val userField = findFirst(root, VpIds.EMAIL_TIET) ?: edits.firstOrNull { !it.isPassword }
        val passField = findFirst(root, VpIds.PASSWORD_TIET) ?: edits.firstOrNull { it.isPassword }
        val loginBtn = findFirst(root, VpIds.BTN_LOGIN)
            ?: findByTextContains(root, "Đăng nhập")
            ?: findByTextContains(root, "Sign in")
            ?: findByTextContains(root, "Log in")

        if (userField == null && passField == null) {
            // Màn chào chưa đăng nhập (fragment_welcome_no_login / fragment_profile_no_login) có nút "Đăng nhập"
            if (loginBtn != null && clickNodeOrParent(loginBtn)) {
                emitLog("🔐 [YBooking] Chưa đăng nhập → bấm mở màn Đăng nhập.")
                return true
            }
            return false
        }
        if (passField == null && loginBtn == null) return false

        if (userField != null && !job.loginEmailFilled) {
            setNodeText(userField, job.username)
            job.loginEmailFilled = true
            emitLog("🔐 [YBooking] Đã điền tài khoản đăng nhập: ${job.username}")
            return true
        }
        if (passField != null && !job.loginPasswordFilled) {
            setNodeText(passField, job.password)
            job.loginPasswordFilled = true
            emitLog("🔐 [YBooking] Đã điền mật khẩu đăng nhập.")
            return true
        }
        // Tick checkbox điều khoản bắt buộc ở fragment_login.xml (id/term_policy_tv)
        val termCb = findFirst(root, VpIds.LOGIN_TERM_POLICY)
        if (termCb != null && !termCb.isChecked) {
            if (clickNodeOrParent(termCb)) {
                emitLog("🔐 [YBooking] Đã tick điều khoản đăng nhập (term_policy_tv).")
                return true
            }
        }
        if (loginBtn != null && (job.loginEmailFilled || job.loginPasswordFilled)) {
            if (clickNodeOrParent(loginBtn)) {
                job.loginSubmitted = true
                emitLog("🔐 [YBooking] Bấm Đăng nhập vào MyVinpearl (btnLogin)...")
                return true
            }
        }
        return false
    }

    // ---------------------------------------------------------------- form khách + chốt

    private fun handleGuestForm(
        winId: Int,
        root: AccessibilityNodeInfo,
        job: BookingUiJob,
        isPrepare: Boolean
    ): Boolean {
        // Không bao giờ chạy trên màn Danh sách phòng, màn Tìm phòng, hoặc màn có nút Xem phòng / Đặt phòng / Đặt ngay
        if (findFirst(root, VpIds.VIEW_PAGER_CHOOSE_ROOM) != null ||
            findFirst(root, VpIds.TL_TAB_ROOM) != null ||
            findFirst(root, VpIds.TV_SELECTED_ROOM) != null ||
            findFirst(root, VpIds.V_DATES) != null ||
            findFirst(root, VpIds.V_OCCUPANY) != null
        ) {
            return false
        }

        val visibleNext = findFirst(root, VpIds.BTN_NEXT)
        val visibleNextLow = visibleNext?.text?.toString()?.trim()?.lowercase().orEmpty()
        if (visibleNextLow.contains("xem phòng") || visibleNextLow.contains("xem phong") ||
            visibleNextLow.contains("đặt phòng") || visibleNextLow.contains("dat phong") ||
            visibleNextLow.contains("đặt ngay") || visibleNextLow.contains("dat ngay")
        ) {
            return false
        }

        val cbCopy = findFirst(root, VpIds.CB_COPY_BOOKER_BTB)
        val lnNode = findFirst(root, VpIds.TIET_LAST_NAME)
        val fnNode = findFirst(root, VpIds.TIET_FIRST_NAME)
        val phoneNode = findFirst(root, VpIds.TIET_PHONE)
        val natNode = findFirst(root, VpIds.TIET_NATIONALITY)
        val visiblePolicy = findFirst(root, VpIds.CB_TERM_POLICY)
        val rvRoomNode = findFirst(root, VpIds.RV_ROOM)
        val payBtnNow = findPaymentAction(root)

        // Nếu vừa mở danh sách chọn quốc tịch -> chọn Vietnamese / Việt Nam
        if (job.nationalityClicked && !job.nationalityPicked) {
            val pickNat = findByTextContains(root, job.nationality)
                ?: findByTextContains(root, "Việt Nam")
                ?: findByTextContains(root, "Vietnam")
            if (pickNat != null && clickNodeOrParent(pickNat)) {
                job.nationalityPicked = true
                emitLog("✓ Đã chọn quốc tịch: ${pickNat.text ?: job.nationality}")
                return true
            }
        }

        val onGuestOrCheckoutScreen = cbCopy != null || lnNode != null || fnNode != null || natNode != null ||
            visiblePolicy != null || rvRoomNode != null || visibleNext != null || payBtnNow != null
        if (!onGuestOrCheckoutScreen) return false
        if (isPrepare) return false

        // REC #64: Trên màn Confirm Booking (rvRoom), bấm lần lượt từng id/vItem ("Phòng 1: ...", "Phòng 2: ...") để mở form điền khách!
        if (cbCopy == null && lnNode == null && rvRoomNode != null) {
            val vItems = rvRoomNode.findAccessibilityNodeInfosByViewId(VpIds.V_ITEM) ?: emptyList()
            val totalGuestRooms = if (vItems.isNotEmpty()) minOf(vItems.size, job.roomsPerOrder.coerceAtLeast(1)) else 1
            if (job.filledRoomGuests < totalGuestRooms) {
                val guestRow = vItems.getOrNull(job.filledRoomGuests)
                    ?: findFirst(rvRoomNode, VpIds.V_ITEM)
                    ?: findFirst(root, VpIds.V_ITEM)
                if (guestRow != null && clickNodeOrParent(guestRow)) {
                    job.filledGuest = false
                    job.clickedDone = false
                    job.clickedNext = false
                    job.clickedNextRetries = 0
                    emitLog("➜ Mở điền thông tin khách Phòng ${job.filledRoomGuests + 1}/$totalGuestRooms (${collectRowText(guestRow).take(40)}).")
                    return true
                }
            }
        }

        val cbPolicy = visiblePolicy ?: findWithScroll(winId, root, VpIds.CB_TERM_POLICY)
        val nextBtn = visibleNext
            ?: findWithScroll(winId, root, VpIds.BTN_NEXT)
            ?: findByTextContains(root, "Tiếp tục")
            ?: findByTextContains(root, "Xác nhận đặt phòng")

        if (!job.filledGuest) {
            if (job.copyBooker && cbCopy != null) {
                if (cbCopy.isChecked) {
                    job.filledGuest = true
                    emitLog("✓ Đã tick sẵn copy người đặt (cbAgreeCopyBookerProfileBTB).")
                } else if (clickNodeOrParent(cbCopy)) {
                    job.filledGuest = true
                    emitLog("✓ Tick copy người đặt.")
                    return true
                }
            } else if (lnNode != null && fnNode != null) {
                setNodeText(lnNode, job.lastName)
                setNodeText(fnNode, job.firstName)
                if (phoneNode != null && job.phone.isNotEmpty()) setNodeText(phoneNode, job.phone)
                job.filledGuest = true
                emitLog("✓ Đã điền khách (${job.lastName} ${job.firstName}).")
                return true
            }
        }

        if (natNode != null && !job.nationalityPicked) {
            val curNat = natNode.text?.toString()?.trim().orEmpty()
            if (curNat.isNotEmpty() && !curNat.contains("chọn", ignoreCase = true) && !curNat.contains("select", ignoreCase = true)) {
                job.nationalityPicked = true
            } else if (!job.nationalityClicked && clickNodeOrParent(natNode)) {
                job.nationalityClicked = true
                emitLog("➜ Mở chọn quốc tịch (tietNationality).")
                return true
            }
        }

        if (cbPolicy != null && !cbPolicy.isChecked && !job.policyChecked) {
            if (clickNodeOrParent(cbPolicy)) {
                job.policyChecked = true
                emitLog("✓ Đã tick điều khoản.")
                return true
            }
        }

        if (!job.clickedDone) {
            findFirst(root, VpIds.BTN_DONE)?.let { doneBtn ->
                if (clickNodeOrParent(doneBtn)) {
                    job.clickedDone = true
                    job.filledRoomGuests++
                    // Reset clickedNext để sau khi đóng sheet khách (REC #66) bấm ngay nút "Tiếp tục" (REC #67) mà không bị khựng 10s!
                    job.clickedNext = false
                    job.clickedNextRetries = 0
                    emitLog("✓ Bấm Xong (btnDone) — đã xong khách ${job.filledRoomGuests}/${job.roomsPerOrder.coerceAtLeast(1)} phòng.")
                    return true
                }
            }
        }

        if (nextBtn != null && !job.clickedNext && !job.paymentActionClicked) {
            if (clickNodeOrParent(nextBtn)) {
                job.clickedNext = true
                job.clickedNextTs = SystemClock.uptimeMillis()
                emitLog("➜ Bấm Tiếp tục (chưa tính đơn — chờ màn OTP / xác nhận).")
                return true
            }
        }

        // Tự cứu nếu màn Xác nhận đứng yên > 10s sau khi bấm Tiếp tục (API send-otp bị timeout nhưng chưa mở form OTP)
        if (nextBtn != null && job.clickedNext && !job.paymentActionClicked && !job.waitingOtp && !job.otpSubmitted) {
            val stuckMs = SystemClock.uptimeMillis() - job.clickedNextTs
            val isLoading = findFirst(root, VpIds.AV_LOADING) != null
            if (!isLoading && stuckMs >= 10_000L && nextBtn.isEnabled && job.clickedNextRetries < 2) {
                if (clickNodeOrParent(nextBtn)) {
                    job.clickedNextRetries++
                    job.clickedNextTs = SystemClock.uptimeMillis()
                    emitLog("↻ Màn Xác nhận đứng yên ${stuckMs / 1000}s chưa hiện form OTP → bấm lại Tiếp tục (lần ${job.clickedNextRetries}/2).")
                    return true
                }
            }
        }

        // F3/F4: chỉ chốt khi có nút thanh toán & đã chọn Dùng điểm / qua guard tiền mặt (REC #68: Button text="Thanh toán")
        if (!job.paymentActionClicked && (job.paymentGuardChecked || job.usePointChecked)) {
            val payBtn = findPaymentAction(root)
            if (payBtn != null) {
                if (job.stopAtPayment) {
                    emitLog("⏸ [stopAtPayment] Đã tới màn Thanh toán — dừng an toàn để kiểm tra tay.")
                    FloatingBubbleService.updateBubbleState("READY", "Dừng trước Thanh toán", vibrate = true)
                    BridgePollerService.reportBookingProgress(
                        status = "stopped_at_payment",
                        hotel = job.currentHotel(),
                        completed = job.completedBookings,
                        target = job.targetBookings
                    )
                    pendingJob = null
                    return true
                }
                if (clickNodeOrParent(payBtn)) {
                    job.paymentActionClicked = true
                    job.awaitingResult = true
                    job.awaitStartTs = SystemClock.uptimeMillis()
                    emitLog("💳 Bấm thanh toán — chờ kết quả đặt chỗ...")
                    FloatingBubbleService.updateBubbleState("RUNNING", "Chờ kết quả đặt chỗ")
                    return true
                }
            }
        }

        return false
    }

    private fun findPaymentAction(root: AccessibilityNodeInfo): AccessibilityNodeInfo? {
        val labels = listOf("Xác nhận đặt phòng", "Thanh toán", "Đặt ngay", "Hoàn tất đặt phòng")
        for (label in labels) {
            val byId = root.findAccessibilityNodeInfosByText(label) ?: emptyList()
            val hit = byId.firstOrNull { it.isClickable || (it.parent?.isClickable == true) }
            if (hit != null) return hit
        }
        return null
    }

    /** F4: nếu màn chọn phòng / thanh toán đang là tiền mặt (VND/VNĐ/.000) thay vì điểm -> dừng, không đặt. */
    private fun handlePaymentTypeGuard(
        root: AccessibilityNodeInfo,
        job: BookingUiJob,
        activeHotel: String
    ): Boolean {
        if (job.paymentGuardChecked) return false

        // Kiểm tra thêm tvPriceBottom (giống PointSniper APK) để chặn ngay từ màn chọn phòng nếu hiện giá tiền mặt
        val priceBottom = findFirst(root, VpIds.TV_PRICE_BOTTOM)?.text?.toString()?.lowercase().orEmpty()
        var priceBottomConfirmedPoints = false
        if (priceBottom.isNotBlank()) {
            val pricePoints = priceBottom.contains("điểm") || priceBottom.contains("diem")
            val priceCash = priceBottom.contains("vnd") || priceBottom.contains("vnđ") || priceBottom.contains(".000")
            if (priceCash && !pricePoints) {
                emitLog("🛑 [fail_cash_mode] tvPriceBottom đang hiện giá tiền mặt (\"$priceBottom\") tại $activeHotel → DỪNG.")
                FloatingBubbleService.updateBubbleState("ERROR", "Giá tiền mặt — dừng", vibrate = true)
                BridgePollerService.reportBookingError(
                    status = "fail_cash_mode",
                    hotel = activeHotel,
                    errorType = "CASH_MODE",
                    message = "tvPriceBottom hiện giá tiền mặt (\"$priceBottom\") — dừng để tránh đặt bằng tiền."
                )
                pendingJob = null
                return true
            }
            if (pricePoints && !priceCash) {
                priceBottomConfirmedPoints = true
            }
        }

        // Không chạy guard thanh toán trên màn Tìm phòng (fragment_booking_hotel.xml có tvPaymentType = "Không sử dụng điểm" để chọn hợp đồng)
        if (findFirst(root, VpIds.V_DATES) != null || findFirst(root, VpIds.V_OCCUPANY) != null || findFirst(root, VpIds.CL_PAYMENT_TYPE) != null) {
            return false
        }

        val payType = findFirst(root, VpIds.TV_PAYMENT_TYPE)
        if (payType == null) {
            if (priceBottomConfirmedPoints && findPaymentAction(root) != null) {
                job.paymentGuardChecked = true
            }
            return false
        }

        val text = (payType.text?.toString() ?: "").trim().lowercase()
        if (text.isBlank()) return false

        val isContractCode = Regex("^[a-z]{2,6}-\\d{1,4}(?:-[a-z0-9]{1,8})?$").matches(text)
        val mentionsPoints = isContractCode || text.contains("điểm") || text.contains("diem") ||
            text.contains("villa") || text.contains("point") || text.contains("hợp đồng") || text.contains("hop dong")
        val mentionsCash = text.contains("vnd") || text.contains("vnđ") ||
            text.contains("tiền mặt") || text.contains("tien mat") ||
            text.contains("chuyển khoản") || text.contains("thẻ") ||
            text.contains("cash") || text.contains("credit") || text.contains(".000")

        if (mentionsPoints && !mentionsCash) {
            job.paymentGuardChecked = true
            emitLog("✓ Xác nhận thanh toán bằng điểm / hợp đồng: \"$text\".")
            return false
        }
        if (mentionsPoints && mentionsCash) {
            // Có cả 2 -> coi như đã chọn điểm, cho qua nhưng ghi log
            job.paymentGuardChecked = true
            emitLog("⚠ Loại thanh toán hiển thị cả điểm và tiền mặt: \"$text\" — kiểm tra tay.")
            return false
        }
        if (!mentionsCash) {
            // Text lạ nhưng KHÔNG phải tiền mặt (vd tên gói/mã hợp đồng khác) -> không dừng nhầm
            job.paymentGuardChecked = true
            emitLog("ℹ Loại thanh toán \"$text\" (không phải tiền mặt) → tiếp tục.")
            return false
        }

        // Thực sự đang là tiền mặt -> dừng ngay, không đặt
        emitLog("🛑 [fail_cash_mode] Thanh toán đang là tiền mặt (\"$text\") tại $activeHotel → DỪNG.")
        FloatingBubbleService.updateBubbleState("ERROR", "Thanh toán tiền mặt — dừng", vibrate = true)
        BridgePollerService.reportBookingError(
            status = "fail_cash_mode",
            hotel = activeHotel,
            errorType = "CASH_MODE",
            message = "Kết quả đang là giá tiền mặt (\"$text\") — dừng để tránh đặt bằng tiền."
        )
        pendingJob = null
        return true
    }

    // ---------------------------------------------------------------- xác thực OTP 6.2.4

    /**
     * MyVinpearl 6.2.4: Sau khi bấm btnNext / Thanh toán, app chuyển sang OTPConfirmBTBBookingFragment
     * (id/otp_view + id/btn_confirm). Tự dừng timeout, báo về Server/PC để đọc Gmail/IMAP hoặc nhập tay,
     * rồi tự điền 6 số + bấm Xác nhận.
     */
    private fun handleOtpScreen(
        winId: Int,
        root: AccessibilityNodeInfo,
        job: BookingUiJob,
        activeHotel: String
    ): Boolean {
        val now = SystemClock.uptimeMillis()

        // 1. Kiểm tra dialog lỗi OTP (view_dialog_otp_btb.xml: tvTitle, tvMessage, tvErrorCode, btnPrimary, btnSecondary)
        val errCodeText = findFirst(root, VpIds.OTP_TV_ERROR_CODE)?.text?.toString()?.lowercase().orEmpty()
        val errTitleText = findFirst(root, VpIds.TV_TITLE)?.text?.toString()?.lowercase().orEmpty()
        val errMsgText = findFirst(root, VpIds.OTP_TV_MESSAGE)?.text?.toString()?.lowercase().orEmpty()
        val dialogText = collectDialogText()
        val otpErrHaystack = "$errCodeText $errTitleText $errMsgText $dialogText"
        if (
            otpErrHaystack.contains("otp_locked") ||
            otpErrHaystack.contains("tạm khóa") ||
            otpErrHaystack.contains("tam khoa") ||
            otpErrHaystack.contains("khóa đặt phòng") ||
            otpErrHaystack.contains("khoa dat phong") ||
            otpErrHaystack.contains("temporarily locked") ||
            otpErrHaystack.contains("otp is locked")
        ) {
            emitLog("🛑 [OTP_LOCKED] Tài khoản bị tạm khóa OTP — dừng (không tạo đơn, không trừ điểm).")
            FloatingBubbleService.updateBubbleState("ERROR", "Tài khoản bị khóa OTP", vibrate = true)
            BridgePollerService.reportBookingError("otp_locked", activeHotel, "OTP_LOCKED", "Tài khoản bị tạm khóa OTP.")
            pendingJob = null
            return true
        }
        if (
            otpErrHaystack.contains("daily_limit") ||
            otpErrHaystack.contains("over_max_send_otp") ||
            otpErrHaystack.contains("hết lượt") ||
            otpErrHaystack.contains("het luot") ||
            otpErrHaystack.contains("attempts exhausted") ||
            otpErrHaystack.contains("used all otp") ||
            otpErrHaystack.contains("after 12:30") ||
            otpErrHaystack.contains("sau 12:30") ||
            otpErrHaystack.contains("sau 12h30")
        ) {
            emitLog("🛑 [OTP_QUOTA] Hết lượt gửi OTP trong ngày — dừng.")
            FloatingBubbleService.updateBubbleState("ERROR", "Hết lượt OTP trong ngày", vibrate = true)
            BridgePollerService.reportBookingError("otp_quota_exceeded", activeHotel, "OTP_QUOTA", "Hết lượt OTP trong ngày (đặt lại sau 12:30).")
            pendingJob = null
            return true
        }

        // 2. Phát hiện màn hình Xác thực OTP đa tầng:
        //    Tầng 1: id/otp_view (fragment_otp_confirm_btb_booking.xml)
        //    Tầng 2: nếu ROM không lộ id/otp_view nhưng có nút btn_confirm/verify_code_mb/btn_resend/tv_valid_time hoặc chữ "mã xác thực" -> lấy EditText trên màn đó
        val otpNode = findFirst(root, VpIds.OTP_VIEW) ?: run {
            val looksLikeOtpScreen = findFirst(root, VpIds.BTN_CONFIRM) != null ||
                findFirst(root, VpIds.VERIFY_CODE_MB) != null ||
                findFirst(root, VpIds.TV_VALID_TIME) != null ||
                findFirst(root, VpIds.BTN_RESEND) != null ||
                findFirst(root, VpIds.BTN_RESEND_ALT) != null ||
                findByTextContains(root, "mã xác thực") != null ||
                findByTextContains(root, "verification code") != null
            if (looksLikeOtpScreen) {
                collectEditTexts(root).firstOrNull()
            } else null
        }
        if (otpNode == null) return false

        // Giữ timer awaitStartTs luôn tươi trong lúc đang ở màn OTP (tối đa 180s)
        job.awaitStartTs = now
        if (!job.waitingOtp && !job.otpSubmitted) {
            job.waitingOtp = true
            pendingJob?.waitingOtp = true
            job.otpWaitStartTs = now
        }

        // Kiểm tra tv_error (sai mã hoặc hết hạn mã)
        val tvErrText = findFirst(root, VpIds.TV_ERROR)?.text?.toString()?.trim().orEmpty()
        val tvErrLow = tvErrText.lowercase()
        val isExpiredErr = tvErrLow.contains("hết hạn") || tvErrLow.contains("het han") || tvErrLow.contains("expired") || !otpNode.isEnabled
        if (isExpiredErr) {
            if (job.otpResendCount < 2) {
                val resendBtn = findFirst(root, VpIds.BTN_RESEND)
                if (resendBtn != null && resendBtn.isEnabled && clickNodeOrParent(resendBtn)) {
                    job.otpResendCount++
                    job.otpSubmitted = false
                    job.otpFilled = false
                    job.otpFillTs = 0L
                    job.pendingOtpCode = ""
                    job.otpReported = false
                    job.waitingOtp = true
                    job.otpWaitStartTs = now
                    emitLog("↻ [6.2.4 OTP] Mã hết hạn → bấm Gửi lại (lần ${job.otpResendCount}/2) & yêu cầu mã mới.")
                    return true
                }
            } else {
                emitLog("🛑 [OTP_EXPIRED] Đã bấm Gửi lại tối đa 2 lần vẫn hết hạn — dừng để bảo vệ lượt OTP.")
                BridgePollerService.reportBookingError("otp_expired", activeHotel, "OTP_EXPIRED", "OTP hết hạn sau 2 lần gửi lại.")
                pendingJob = null
                return true
            }
        } else if (tvErrText.isNotEmpty() && job.otpSubmitted) {
            job.otpWrongCount++
            if (job.otpWrongCount >= 3) {
                emitLog("🛑 [OTP_WRONG_LIMIT] Sai OTP ${job.otpWrongCount} lần (\"$tvErrText\") → DỪNG NGAY để tránh khóa tài khoản!")
                FloatingBubbleService.updateBubbleState("ERROR", "Sai OTP 3 lần — dừng", vibrate = true)
                BridgePollerService.reportBookingError("otp_wrong_limit", activeHotel, "INVALID_OTP", "Sai OTP 3 lần: $tvErrText")
                pendingJob = null
                return true
            }
            emitLog("⚠ OTP sai lần ${job.otpWrongCount}/3: \"$tvErrText\" → yêu cầu mã OTP mới từ PC/Extension.")
            job.otpSubmitted = false
            job.otpFilled = false
            job.otpFillTs = 0L
            job.pendingOtpCode = ""
            job.otpReported = false
            job.waitingOtp = true
            job.otpWaitStartTs = now
        }

        // Báo cho Server/PC/Extension bắt đầu đọc Gmail/IMAP (chỉ báo 1 lần mỗi phiên OTP)
        if (job.otpWaitStartWallTs == 0L) {
            job.otpWaitStartWallTs = System.currentTimeMillis()
        }
        if (job.pendingOtpCode.isEmpty()) {
            OtpRouter.consumeQueued()?.let { queued ->
                job.pendingOtpCode = queued
                emitLog("🔑 [OTP] Lấy ngay mã đã về sớm từ hàng đợi OtpRouter!")
            }
        }
        if (!job.otpReported) {
            val descText = findFirst(root, VpIds.DESCRIPTION_TV)?.text?.toString().orEmpty()
            val maskedEmail = Regex("[A-Za-z0-9*._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}")
                .find(descText)?.value ?: ""
            job.otpRequestId = "otp_${System.currentTimeMillis()}"
            job.otpReported = true
            emitLog("📩 [6.2.4 OTP] Đang chờ mã 6 số gửi tới ${maskedEmail.ifEmpty { job.username.ifEmpty { job.email } }} — đã báo Server/Extension!")
            FloatingBubbleService.updateBubbleState("RUNNING", "Chờ mã OTP 6 số...", vibrate = true)
            BridgePollerService.reportWaitingOtp(
                hotel = activeHotel,
                accountEmail = job.username.ifEmpty { job.email },
                maskedEmail = maskedEmail,
                requestId = job.otpRequestId
            )
        }

        // Đã nhận mã OTP đúng 6 số -> click focus + ACTION_SET_TEXT (fallback Clipboard + ACTION_PASTE nếu ROM chặn SET_TEXT) + đợi ~400ms + bấm btn_confirm
        if (job.pendingOtpCode.length == 6) {
            val currentOtpText = FastActionEngine.readDigits(otpNode)
            if (!job.otpFilled || (currentOtpText.length != 6 && !job.otpPasteAttempted && now - job.otpFillTs >= 350L)) {
                FastActionEngine.forceAccept("otp_fill")
                clickNodeOrParent(otpNode)
                if (!job.otpFilled) {
                    setNodeText(otpNode, job.pendingOtpCode)
                    job.otpFilled = true
                    job.otpFillTs = now
                    emitLog("🔑 Đã điền mã OTP 6 số vào otp_view — chờ 400ms kích hoạt nút Xác nhận...")
                } else {
                    // Fallback Clipboard + ACTION_PASTE cho ROM lạ không ăn ACTION_SET_TEXT trên PinView
                    runCatching {
                        val cm = getSystemService(Context.CLIPBOARD_SERVICE) as? ClipboardManager
                        cm?.setPrimaryClip(ClipData.newPlainText("otp", job.pendingOtpCode))
                        otpNode.performAction(AccessibilityNodeInfo.ACTION_FOCUS)
                        otpNode.performAction(AccessibilityNodeInfo.ACTION_PASTE)
                    }
                    job.otpPasteAttempted = true
                    job.otpFillTs = now
                    emitLog("📋 Fallback dán Clipboard (ACTION_PASTE) mã OTP 6 số vào ô nhập...")
                }
                // Tự kích nhịp ở 450ms + 900ms để bấm btn_confirm ngay khi TextWatcher vừa enable nút
                worker?.postDelayed({ runCatching { tick() } }, 450L)
                scheduleInitialPulses()
                return true
            }
            if (!job.otpSubmitted) {
                if (now - job.otpFillTs < 380L) return true
                val confirmBtn = findFirst(root, VpIds.BTN_CONFIRM)
                    ?: findFirst(root, VpIds.BTN_CONFIRM_ALT)
                    ?: findFirst(root, VpIds.VERIFY_CODE_MB)
                    ?: findByTextContains(root, "Xác nhận")
                    ?: findByTextContains(root, "Confirm")
                if (confirmBtn != null && confirmBtn.isEnabled && clickNodeOrParent(confirmBtn)) {
                    job.otpSubmitted = true
                    job.waitingOtp = false
                    pendingJob?.waitingOtp = false
                    job.awaitingResult = true
                    job.awaitStartTs = now
                    emitLog("✓ Đã bấm Xác nhận OTP (btn_confirm) — chờ FinishBooking / mã đặt chỗ...")
                    FloatingBubbleService.updateBubbleState("RUNNING", "Đã gửi OTP — chờ mã đặt chỗ")
                    BridgePollerService.reportBookingProgress("otp_submitted", activeHotel, job.completedBookings, job.targetBookings)
                    return true
                }
            }
            return true
        }

        // Hết 3 phút (180s) mà vẫn chưa có mã OTP
        if (job.otpWaitStartTs > 0L && now - job.otpWaitStartTs > 180_000L) {
            emitLog("⚠ Hết 180s chờ mã OTP — dừng tác vụ.")
            FloatingBubbleService.updateBubbleState("ERROR", "Hết hạn chờ OTP (180s)", vibrate = true)
            BridgePollerService.reportBookingError("otp_timeout", activeHotel, "OTP_TIMEOUT", "Quá 180s chưa nhận được mã OTP.")
            pendingJob = null
            return true
        }

        // Đang chờ OTP về (hoặc người dùng gõ tay trực tiếp trên điện thoại)
        return true
    }

    // ---------------------------------------------------------------- kết quả đặt

    /** F3: chỉ cộng completedBookings khi thấy dấu hiệu đặt chỗ thành công thật. */
    private fun checkBookingResult(
        winId: Int,
        root: AccessibilityNodeInfo,
        job: BookingUiJob,
        activeHotel: String
    ): Boolean {
        val now = SystemClock.uptimeMillis()

        // MyVinpearl 6.2.4: màn Xác thực OTP có thể xuất hiện ngay sau khi bấm btnNext / Thanh toán
        if (handleOtpScreen(winId, root, job, activeHotel)) return true

        if (handleErrorPopupIfPresent(winId, root, job, activeHotel)) return true

        // REC #25: Popup xác nhận thanh toán (AlertDialog: tvTitle, tvMessage, btnLeft, btnRight)
        findFirst(root, VpIds.BTN_RIGHT)?.let { confirmDlgBtn ->
            val t = confirmDlgBtn.text?.toString()?.lowercase().orEmpty()
            if (t.contains("đồng ý") || t.contains("dong y") || t.contains("xác nhận") || t.contains("xac nhan") || t.contains("tiếp tục") || t.contains("ok") || t.contains("confirm")) {
                if (clickNodeOrParent(confirmDlgBtn)) {
                    job.awaitStartTs = now
                    emitLog("✓ Bấm xác nhận popup thanh toán (btnRight: \"${confirmDlgBtn.text}\").")
                    return true
                }
            }
        }

        val raw = collectLimitedScreenText(root)
        val text = raw.lowercase()

        val successMarkers = listOf(
            "đặt chỗ thành công",
            "đặt phòng thành công",
            "dat cho thanh cong",
            "quản lý đặt phòng",
            "quan ly dat phong",
            "booking success",
            "mã đặt chỗ",
            "ma dat cho",
            "xác nhận đặt phòng thành công"
        )
        val hit = successMarkers.firstOrNull { text.contains(it) }
        val codeRegex = Regex("\\b[A-Z]{2,5}-\\d{2}-[A-Z0-9]{2,8}\\b")
        val code = codeRegex.find(raw)?.value

        if (hit != null || code != null) {
            job.bookingCode = code ?: job.bookingCode
            job.completedBookings++
            job.awaitingResult = false
            emitLog("🎉 Đặt chỗ thành công ${job.completedBookings}/${job.targetBookings} — mã: ${job.bookingCode.ifEmpty { "?" }}")
            BridgePollerService.reportBookingProgress(
                status = if (job.completedBookings >= job.targetBookings) "booking_done" else "booking_step_done",
                hotel = activeHotel,
                completed = job.completedBookings,
                target = job.targetBookings
            )
            if (job.completedBookings >= job.targetBookings) {
                FloatingBubbleService.updateBubbleState(
                    "DONE",
                    "Hoàn tất ${job.completedBookings}/${job.targetBookings} đơn!",
                    vibrate = true
                )
                pendingJob = null
            } else {
                if (job.currentRoomIdx + 1 < job.roomQueue().size) job.currentRoomIdx++
                job.resetForNextBooking()
                job.needReturnHomeForNext = true
                emitLog("🔁 Hoàn tất đơn ${job.completedBookings}/${job.targetBookings} — tự quay về đặt đơn kế tiếp.")
                val homeBtn = findByTextContains(root, "Về trang chủ")
                    ?: findByTextContains(root, "Trang chủ")
                    ?: findFirst(root, VpIds.IV_CLOSE)
                if (homeBtn != null) clickNodeOrParent(homeBtn) else backInWindow(winId, root)
            }
            return true
        }

        if (now - job.awaitStartTs > RESULT_TIMEOUT_MS) {
            emitLog("⚠ Hết ${RESULT_TIMEOUT_MS / 1000}s không thấy xác nhận đặt chỗ — coi như KHÔNG rõ kết quả, không cộng đơn.")
            FloatingBubbleService.updateBubbleState("ERROR", "Không rõ kết quả — kiểm tra tay", vibrate = true)
            BridgePollerService.reportBookingError(
                status = "unknown_result",
                hotel = activeHotel,
                errorType = "TIMEOUT",
                message = "Sau khi bấm thanh toán không thấy màn hình thành công/mã đặt chỗ."
            )
            pendingJob = null
            return true
        }

        return false
    }

    // ---------------------------------------------------------------- popup lỗi

    /** F1: chỉ lấy text của cửa sổ dialog/popup, KHÔNG quét cả màn danh sách phòng (giá "1.500.000" không còn khớp "500"). */
    private fun collectDialogText(): String {
        val sb = StringBuilder()
        runCatching {
            for (win in windows) {
                val r = win.root ?: continue
                if (r.packageName?.toString() != VpIds.PKG) continue
                val cls = r.className?.toString().orEmpty()
                val isDialog = cls.contains("Dialog", true) ||
                    cls.contains("Popup", true) ||
                    cls.contains("Modal", true) ||
                    cls.contains("BottomSheet", true)
                if (!isDialog) continue
                sb.append(collectLimitedScreenText(r)).append(' ')
                if (sb.length > 1200) break
            }
        }
        return sb.toString().lowercase()
    }

    private fun handleErrorPopupIfPresent(
        winId: Int,
        root: AccessibilityNodeInfo,
        job: BookingUiJob,
        activeHotel: String
    ): Boolean {
        val dialogText = collectDialogText()
        val screenText = collectLimitedScreenText(root).lowercase()

        val fatalPhrases = listOf(
            "1012",
            "android version not support",
            "không đáp ứng yêu cầu bảo mật",
            "khong dap ung yeu cau bao mat",
            "thiết bị của bạn không bảo mật",
            "không đủ điểm",
            "khong du diem",
            "insufficient point",
            "phiên đăng nhập hết hạn",
            "hết phiên đăng nhập",
            "session expired"
        )
        // "1012" chỉ tính khi đi kèm ngữ cảnh lỗi (tránh khớp số trong giá/điểm)
        val haystack = if (dialogText.isNotBlank()) dialogText else screenText
        val matchedFatal = fatalPhrases.firstOrNull { key ->
            if (!haystack.contains(key)) return@firstOrNull false
            if (key == "1012") {
                haystack.contains("bảo mật") || haystack.contains("bao mat") ||
                    haystack.contains("lỗi") || haystack.contains("error") ||
                    haystack.contains("không") || haystack.contains("khong")
            } else true
        }

        if (matchedFatal != null) {
            val isAttestation = matchedFatal.contains("1012") ||
                matchedFatal.contains("version not support") ||
                matchedFatal.contains("bảo mật") ||
                matchedFatal.contains("bao mat")
            val errType = if (isAttestation) "fail_attestation" else "FATAL"
            dismissPopupIfAny(root)
            emitLog("🛑 [$errType] '$matchedFatal' tại $activeHotel → dừng, không retry mù.")
            FloatingBubbleService.updateBubbleState("ERROR", "$errType: $matchedFatal", vibrate = true)
            BridgePollerService.reportBookingError(
                status = if (isAttestation) "fail_attestation" else "error_fatal",
                hotel = activeHotel,
                errorType = errType,
                message = "Phát hiện $errType: $matchedFatal"
            )
            pendingJob = null
            return true
        }

        // Chỉ đọc dialog -> không false-positive khi màn phòng hiện giá.
        // Nếu app vẽ popup inline trong FrameLayout (có nút Đóng/Đồng ý/ivClose) thì vẫn bắt cụm từ lỗi rõ ràng (không bắt số "500").
        val hasInlineModalBtn = findFirst(root, VpIds.IV_CLOSE) != null ||
            findByTextContains(root, "Đồng ý") != null ||
            findByTextContains(root, "Thử lại") != null
        val errHaystack = if (dialogText.isNotBlank()) dialogText else if (hasInlineModalBtn) screenText else ""
        if (errHaystack.isBlank()) return false

        val soldOutKeywords = listOf(
            "hết phòng", "het phong", "không còn phòng", "khong con phong",
            "phòng không khả dụng", "sold out", "no rooms available", "no room available",
            "hết thời gian giữ chỗ", "het thoi gian giu cho"
        )
        val matchedSoldOut = soldOutKeywords.firstOrNull { errHaystack.contains(it) }
        if (matchedSoldOut != null && (job.roomPicked || job.clickedNext || job.paymentActionClicked)) {
            dismissPopupIfAny(root)
            BridgePollerService.reportBookingError(
                status = "room_sold_out",
                hotel = activeHotel,
                errorType = "SOLD_OUT",
                message = "Phòng đã hết / hết giữ chỗ ($matchedSoldOut) — tự đổi phòng/KS Backup"
            )
            if (job.advanceToNextRoom()) {
                emitLog("🔀 Phòng vừa hết → đổi sang: ${job.currentTargetRoom()}")
                backInWindow(winId, root)
            } else if (job.switchToNextBackupHotel()) {
                emitLog("🔀 Hết phòng → KS Backup: ${job.currentHotel()}")
                backInWindow(winId, root)
            } else {
                job.resetForNextBooking()
                stateFor(winId, job).cooldownUntil = SystemClock.uptimeMillis() + 1800L
                emitLog("↻ Hết phòng & hết backup — chờ 1.8s quét lại.")
            }
            return true
        }

        val transientRegex = Regex("\\b(?:http\\s*)?(403|429|500|502|503|504)\\b")
        val transientPhrases = listOf(
            "forbidden", "too many requests", "có lỗi xảy ra", "co loi xay ra",
            "hệ thống đang bận", "he thong dang ban", "lỗi hệ thống", "lỗi kết nối",
            "kết nối mạng", "timed out", "timeout", "something went wrong"
        )
        // Mã số HTTP (500/429/403...) CHỈ khớp trong dialogText thật để không bao giờ dính giá phòng "1.500.000"
        val codeHit = if (dialogText.isNotBlank()) transientRegex.find(dialogText)?.value else null
        val phraseHit = transientPhrases.firstOrNull { errHaystack.contains(it) }
        val matchedTransient = codeHit ?: phraseHit

        if (matchedTransient != null) {
            dismissPopupIfAny(root)
            job.transientErrorRetries++
            val waitMs = 1500L + job.transientErrorRetries * 600L
            stateFor(winId, job).cooldownUntil = SystemClock.uptimeMillis() + waitMs
            BridgePollerService.reportBookingError(
                status = "error_transient",
                hotel = activeHotel,
                errorType = "TRANSIENT",
                message = "Lỗi '$matchedTransient' (lần ${job.transientErrorRetries}/${job.maxTransientRetries})"
            )
            if (job.transientErrorRetries <= job.maxTransientRetries) {
                job.clickedNext = false
                job.clickedDone = false
                job.paymentActionClicked = false
                job.awaitingResult = false
                emitLog("⚠ '$matchedTransient' (${job.transientErrorRetries}/${job.maxTransientRetries}) → nghỉ ${waitMs}ms rồi làm lại.")
                FloatingBubbleService.updateBubbleState(
                    "RUNNING",
                    "Lỗi $matchedTransient — thử lại (${job.transientErrorRetries}/${job.maxTransientRetries})"
                )
            } else {
                job.transientErrorRetries = 0
                if (job.advanceToNextRoom()) {
                    emitLog("🔀 Quá ${job.maxTransientRetries} lần lỗi → phòng kế: ${job.currentTargetRoom()}")
                    backInWindow(winId, root)
                } else if (job.switchToNextBackupHotel()) {
                    emitLog("🔀 Quá ${job.maxTransientRetries} lần lỗi → KS Backup: ${job.currentHotel()}")
                    backInWindow(winId, root)
                } else {
                    job.resetForNextBooking()
                    emitLog("↻ Quá ${job.maxTransientRetries} lần lỗi — reset thử lại từ đầu.")
                }
            }
            return true
        }

        return false
    }

    private fun dismissPopupIfAny(root: AccessibilityNodeInfo): Boolean {
        val btn = findFirst(root, VpIds.IV_CLOSE)
            ?: findByTextContains(root, "Đồng ý")
            ?: findByTextContains(root, "Đóng")
            ?: findByTextContains(root, "OK")
        return if (btn != null) clickNodeOrParent(btn) else false
    }

    // ---------------------------------------------------------------- số phòng & số khách

    /**
     * Chọn số phòng & số người lớn cho TỪNG phòng (MyVinpearl 6.2.4: fragment_occupy.xml + row_guest_room.xml).
     * Xử lý triệt để quirk của MyVinpearl: khi tăng Số lượng phòng lên 2, Phòng 2 mặc định nhảy lên 2 Người lớn
     * → tự duyệt từng dòng Phòng 1, Phòng 2... trong rvRooms và bấm imgMinusAdult / imgPlusAdult đưa về đúng `job.adults`
     * → bấm Xác nhận (2 phòng, 2 khách).
     */
    private fun handleOccupancy(root: AccessibilityNodeInfo, job: BookingUiJob): Boolean {
        val targetRooms = job.roomsPerOrder.coerceIn(1, 8)
        val targetAdults = job.adults.coerceIn(1, 10)
        val vRooms = findFirst(root, VpIds.V_ROOMS)
        val plusRoom = findFirst(root, VpIds.IMG_PLUS_ROOM)
        val minusRoom = findFirst(root, VpIds.IMG_MINUS_ROOM)
        val rvRooms = findFirst(root, VpIds.RV_ROOMS)
        val adultContainers = collectAdultRows(root, rvRooms)

        val onOccupyScreen = vRooms != null || plusRoom != null || minusRoom != null ||
            rvRooms != null || adultContainers.isNotEmpty() ||
            findFirst(root, VpIds.IMG_PLUS_ADULT) != null ||
            findFirst(root, VpIds.IMG_MINUS_ADULT) != null

        if (onOccupyScreen) {
            // Bước 1: Chỉnh Số lượng phòng (vRooms: imgMinusRoom / tvAdult|tvRoom / imgPlusRoom)
            if (vRooms != null || plusRoom != null || minusRoom != null) {
                val curRooms = readCurrentRooms(root, vRooms)
                if (curRooms != null && curRooms != targetRooms && job.occupancyAdjustClicks < 25) {
                    val btn = if (curRooms < targetRooms) plusRoom else minusRoom
                    if (btn != null && clickNodeOrParent(btn)) {
                        job.occupancyAdjustClicks++
                        emitLog("➜ Chỉnh Số lượng phòng: $curRooms → $targetRooms")
                        return true
                    }
                }
            }

            // Bước 2: Chỉnh Người lớn cho TỪNG phòng (Phòng 1, Phòng 2, ... trong rvRooms)
            if (adultContainers.isNotEmpty()) {
                for ((idx, row) in adultContainers.withIndex()) {
                    val curAdults = readAdultsInContainer(row)
                    if (curAdults != null && curAdults != targetAdults && job.occupancyAdjustClicks < 30) {
                        val btn = if (curAdults < targetAdults) {
                            findFirst(row, VpIds.IMG_PLUS_ADULT)
                        } else {
                            findFirst(row, VpIds.IMG_MINUS_ADULT)
                        }
                        if (btn != null && clickNodeOrParent(btn)) {
                            job.occupancyAdjustClicks++
                            emitLog("➜ Chỉnh Phòng ${idx + 1} (Người lớn): $curAdults → $targetAdults")
                            return true
                        }
                    }
                }
                // Nếu đặt >= 3 phòng mà phòng phía dưới chưa hiện ra trên màn hình -> cuộn rvRooms xuống
                if (rvRooms != null && adultContainers.size < targetRooms && job.occupancyAdjustClicks < 30) {
                    if (rvRooms.performAction(AccessibilityNodeInfo.ACTION_SCROLL_FORWARD)) {
                        job.occupancyAdjustClicks++
                        return true
                    }
                }
            } else {
                // Fallback cho layout cũ chỉ có 1 bộ imgPlusAdult/imgMinusAdult
                val curAdults = readCurrentAdults(root)
                if (curAdults != null && curAdults != targetAdults && job.occupancyAdjustClicks < 20) {
                    val btn = if (curAdults < targetAdults) findFirst(root, VpIds.IMG_PLUS_ADULT) else findFirst(root, VpIds.IMG_MINUS_ADULT)
                    if (btn != null && clickNodeOrParent(btn)) {
                        job.occupancyAdjustClicks++
                        emitLog("➜ Chỉnh số người lớn: $curAdults → $targetAdults")
                        return true
                    }
                }
            }

            // Bước 3: Bấm Xác nhận (fragment_occupy dùng btnSearchRoom, modal cũ dùng btnSave)
            val confirmBtn = findFirst(root, VpIds.BTN_SAVE)
                ?: findFirst(root, VpIds.BTN_SEARCH_ROOM)
                ?: findByTextContains(root, "Xác nhận")
                ?: findByTextContains(root, "Confirm")
            if (confirmBtn != null && clickNodeOrParent(confirmBtn)) {
                job.occupancyDone = true
                emitLog("✓ Đã xác nhận: $targetRooms phòng · ${targetRooms * targetAdults} khách ($targetAdults NL/phòng).")
                return true
            }
            return false
        }

        // Chưa mở màn Chọn số phòng: kiểm tra nhanh trên form tìm kiếm (vOccupany)
        if (job.hotelPicked && job.datesDone) {
            val occNode = findFirst(root, VpIds.V_OCCUPANY) ?: return false
            val occText = collectRowText(occNode).lowercase()
            val totalGuests = targetRooms * targetAdults
            val roomsOk = Regex("\\b$targetRooms\\s*(?:phòng|phong|room)").containsMatchIn(occText) ||
                (targetRooms == 1 && !occText.contains("phòng") && !occText.contains("room"))
            val guestsOk = Regex("\\b$totalGuests\\s*(?:người lớn|nguoi lon|khách|khach|adult|guest)").containsMatchIn(occText)
            if (roomsOk && guestsOk) {
                job.occupancyDone = true
                return false
            }
            if (clickNodeOrParent(occNode)) {
                emitLog("➜ Mở Chọn số phòng (vOccupany → $targetRooms phòng, $totalGuests khách).")
                return true
            }
        }
        return false
    }

    private fun readCurrentRooms(root: AccessibilityNodeInfo, vRooms: AccessibilityNodeInfo?): Int? {
        if (vRooms != null) {
            findFirst(vRooms, VpIds.TV_ROOM)?.text?.toString()?.trim()?.toIntOrNull()?.let { return it }
            // Trong fragment_occupy.xml của 6.2.4, TextView đếm số phòng bên trong vRooms mang id/tvAdult!
            findFirst(vRooms, VpIds.TV_ADULT)?.text?.toString()?.trim()?.toIntOrNull()?.let { return it }
            val txt = collectRowText(vRooms)
            Regex("\\b(\\d{1,2})\\b").find(txt)?.groupValues?.get(1)?.toIntOrNull()?.let { return it }
        }
        return findFirst(root, VpIds.TV_ROOM)?.text?.toString()?.trim()?.toIntOrNull()
    }

    private fun collectAdultRows(root: AccessibilityNodeInfo, rvRooms: AccessibilityNodeInfo?): List<AccessibilityNodeInfo> {
        val searchRoot = rvRooms ?: root
        return searchRoot.findAccessibilityNodeInfosByViewId(VpIds.V_ADULT) ?: emptyList()
    }

    private fun readAdultsInContainer(adultContainer: AccessibilityNodeInfo): Int? {
        findFirst(adultContainer, VpIds.TV_ADULT)?.text?.toString()?.trim()?.toIntOrNull()?.let { return it }
        val txt = collectRowText(adultContainer)
        return Regex("\\b(\\d{1,2})\\b").find(txt)?.groupValues?.get(1)?.toIntOrNull()
    }

    private fun readCurrentAdults(root: AccessibilityNodeInfo): Int? {
        val adultContainer = findFirst(root, VpIds.V_ADULT)
        if (adultContainer != null) return readAdultsInContainer(adultContainer)
        return findFirst(root, VpIds.TV_ADULT)?.text?.toString()?.trim()?.toIntOrNull()
    }

    // ---------------------------------------------------------------- lịch

    /** F2: điều hướng tháng theo tv_month_name trước khi bấm ngày. Trả true nếu vừa bấm gì đó. */
    private fun handleCalendar(
        winId: Int,
        root: AccessibilityNodeInfo,
        job: BookingUiJob,
        activeHotel: String
    ): Boolean {
        val inIso = resolveIso(job.checkInIso, job.checkInDay)
        val outIso = resolveIso(job.checkOutIso, job.checkOutDay)
        if (inIso.isEmpty()) return false

        if (job.monthNavClicks > MAX_MONTH_NAV) {
            emitLog("⚠ Không điều hướng được tới tháng cần đặt tại $activeHotel — dừng để tránh đặt sai ngày.")
            pendingJob = null
            return true
        }

        if (!job.checkInClicked) {
            if (!ensureMonthVisible(winId, root, inIso, job)) return true
            if (clickDay(root, inIso)) {
                job.checkInClicked = true
                // Giống PointSniper: nếu đặt đúng 1 đêm (checkOut == checkIn + 1 ngày), MyVinpearl tự chọn sẵn ngày trả -> không cần bấm ngày trả lần 2!
                if (outIso.isNotEmpty() && isOneNightStay(inIso, outIso)) {
                    job.checkOutClicked = true
                }
                emitLog("✓ Chọn ngày nhận $inIso")
                return true
            }
            return false
        }

        if (outIso.isNotEmpty() && !job.checkOutClicked) {
            if (!ensureMonthVisible(winId, root, outIso, job)) return true
            if (clickDay(root, outIso)) {
                job.checkOutClicked = true
                emitLog("✓ Chọn ngày trả $outIso")
                return true
            }
            return false
        }

        // REC #43: Nút xác nhận ngày trên lịch 6.2.4 là id/btnSave ("Xác nhận 1 đêm"), fallback btnDone
        val doneBtn = findFirst(root, VpIds.BTN_SAVE)
            ?: findFirst(root, VpIds.BTN_DONE)
            ?: findByTextContains(root, "Xác nhận")
        if (doneBtn != null && clickNodeOrParent(doneBtn)) {
            job.datesDone = true
            emitLog("✓ Xác nhận ngày ${job.checkInIso.ifEmpty { job.checkInDay }} → ${job.checkOutIso.ifEmpty { job.checkOutDay }}.")
            return true
        }
        return false
    }

    /**
     * Trả về false nếu vừa bấm chuyển tháng hoặc không xác nhận được đúng tháng (không bấm mù sai tháng).
     * Trả true CHỈ khi tháng/năm hiển thị khớp mục tiêu.
     */
    private fun ensureMonthVisible(
        winId: Int,
        root: AccessibilityNodeInfo,
        iso: String,
        job: BookingUiJob
    ): Boolean {
        val targetYear = iso.substring(0, 4).toIntOrNull() ?: return false
        val targetMonth = iso.substring(5, 7).toIntOrNull() ?: return false

        val monthNodes = (root.findAccessibilityNodeInfosByViewId(VpIds.TV_MONTH_NAME) ?: emptyList())
            .filter { it.isVisibleToUser && !it.text.isNullOrBlank() }
        if (monthNodes.isEmpty()) return false

        // Nếu bất kỳ tiêu đề tháng nào đang hiển thị trên màn hình khớp đúng (targetMonth, targetYear) -> OK ngay!
        for (mn in monthNodes) {
            val p = parseMonthYear(mn.text?.toString().orEmpty()) ?: continue
            if (p.first == targetMonth && p.second == targetYear) return true
        }

        // Lấy tháng hiển thị đầu tiên (trên cùng màn hình) để biết đi tiến hay lùi
        val firstMonthNode = monthNodes.minByOrNull { n ->
            val r = android.graphics.Rect(); n.getBoundsInScreen(r); r.top
        } ?: monthNodes.first()
        val shown = firstMonthNode.text?.toString().orEmpty()
        val parsed = parseMonthYear(shown)
        if (parsed == null) {
            emitLog("⚠ Không parse được tháng lịch \"$shown\" — không bấm mù.")
            return false
        }

        if (job.monthNavClicks >= MAX_MONTH_NAV) {
            job.monthNavClicks++
            return false
        }

        val goNext = parsed.second * 12 + parsed.first < targetYear * 12 + targetMonth
        val navId = if (goNext) VpIds.IV_NEXT_MONTH else VpIds.IV_PREV_MONTH
        val navBtn = findFirst(root, navId)
        if (navBtn != null && clickNodeOrParent(navBtn)) {
            job.monthNavClicks++
            // Nghỉ 450ms cho animation chuyển tháng hoàn tất trước khi đọc lại tv_month_name (tránh bấm đúp nhảy lố tháng)
            synchronized(states) { states[winId]?.cooldownUntil = SystemClock.uptimeMillis() + 450L }
            emitLog("➜ Chuyển tháng tới ${"%02d/%04d".format(targetMonth, targetYear)} ($shown → ?)")
            return false
        }
        return false
    }

    private fun parseMonthYear(text: String): Pair<Int, Int>? {
        if (text.isBlank()) return null
        Regex("(\\d{1,2})\\s*[/\\-]\\s*(\\d{4})").find(text)?.let {
            val m = it.groupValues[1].toIntOrNull() ?: return null
            val y = it.groupValues[2].toIntOrNull() ?: return null
            return m to y
        }
        Regex("(?i)(?:th[aá]ng|thg)\\s*(\\d{1,2})\\D{0,6}(\\d{4})").find(text)?.let {
            val m = it.groupValues[1].toIntOrNull() ?: return null
            val y = it.groupValues[2].toIntOrNull() ?: return null
            return m to y
        }
        val enMonths = mapOf(
            "jan" to 1, "feb" to 2, "mar" to 3, "apr" to 4, "may" to 5, "jun" to 6,
            "jul" to 7, "aug" to 8, "sep" to 9, "oct" to 10, "nov" to 11, "dec" to 12
        )
        Regex("(?i)\\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\\D{0,6}(\\d{4})").find(text)?.let {
            val m = enMonths[it.groupValues[1].lowercase().take(3)] ?: return null
            val y = it.groupValues[2].toIntOrNull() ?: return null
            return m to y
        }
        return null
    }

    private fun clickDay(
        root: AccessibilityNodeInfo,
        iso: String
    ): Boolean {
        val targetYear = iso.substring(0, 4).toIntOrNull() ?: return false
        val targetMonth = iso.substring(5, 7).toIntOrNull() ?: return false
        val dayInt = iso.substring(8, 10).toIntOrNull() ?: return false
        val day = dayInt.toString()

        val rootRect = android.graphics.Rect()
        root.getBoundsInScreen(rootRect)
        val screenW = if (rootRect.width() > 100) rootRect.width() else 1080

        // Xác định khung toạ độ Y [minY, maxY] của đúng tháng mục tiêu (tránh bấm nhầm ngày tháng kế hoặc trang ViewPager ẩn)
        val visibleMonths = (root.findAccessibilityNodeInfosByViewId(VpIds.TV_MONTH_NAME) ?: emptyList())
            .filter { it.isVisibleToUser && !it.text.isNullOrBlank() }
            .map { n ->
                val r = android.graphics.Rect(); n.getBoundsInScreen(r)
                Triple(n, r, parseMonthYear(n.text?.toString().orEmpty()))
            }
            .sortedBy { it.second.top }

        val matchIdx = visibleMonths.indexOfFirst { it.third?.first == targetMonth && it.third?.second == targetYear }
        val minY = if (matchIdx >= 0) visibleMonths[matchIdx].second.bottom else 0
        val maxY = if (matchIdx >= 0 && matchIdx + 1 < visibleMonths.size) visibleMonths[matchIdx + 1].second.top else Int.MAX_VALUE

        val nodes = root.findAccessibilityNodeInfosByViewId(VpIds.TV_DAY_NUMBER) ?: return false
        val candidates = nodes.mapNotNull { n ->
            if (!n.isVisibleToUser || !n.isEnabled) return@mapNotNull null
            if (n.text?.toString()?.trim() != day) return@mapNotNull null
            val r = android.graphics.Rect()
            n.getBoundsInScreen(r)
            if (r.width() < 8 || r.height() < 8) return@mapNotNull null
            // Loại bỏ hoàn toàn các ô đang nằm ngoài màn hình (trang ViewPager trái/phải)
            if (r.right <= 0 || r.left >= screenW) return@mapNotNull null
            n to r
        }
        if (candidates.isEmpty()) return false

        val inMonthBand = candidates.filter { (_, r) -> r.top >= minY && r.bottom <= maxY }
            .ifEmpty { candidates }

        // Tránh bấm nhầm ngày đầu tháng sau ở hàng cuối (day 1..7 -> lấy hàng cao nhất) hoặc cuối tháng trước ở hàng đầu (day 22..31 -> lấy hàng thấp nhất)
        val picked = when {
            dayInt <= 7 -> inMonthBand.minByOrNull { it.second.top }
            dayInt >= 22 -> inMonthBand.maxByOrNull { it.second.top }
            else -> inMonthBand.firstOrNull()
        }?.first ?: return false

        return clickNodeOrParent(picked)
    }

    private fun ancestorText(node: AccessibilityNodeInfo?, depth: Int): String {
        val sb = StringBuilder()
        var cur = node
        var d = 0
        while (cur != null && d < depth) {
            cur.text?.let { sb.append(it).append(' ') }
            cur = cur.parent
            d++
        }
        return sb.toString()
    }

    /** "2027-01-13" từ checkInIso, hoặc suy ra từ checkInDay + tháng hiện tại. */
    private fun resolveIso(iso: String, day: String): String {
        if (iso.matches(Regex("\\d{4}-\\d{2}-\\d{2}"))) return iso
        val d = day.trim().toIntOrNull() ?: return ""
        val cal = Calendar.getInstance()
        return "%04d-%02d-%02d".format(cal.get(Calendar.YEAR), cal.get(Calendar.MONTH) + 1, d)
    }

    // ---------------------------------------------------------------- tiện ích node

    private fun collectLimitedScreenText(root: AccessibilityNodeInfo): String {
        val sb = StringBuilder()
        var visited = 0
        fun walk(n: AccessibilityNodeInfo?) {
            if (n == null || visited > 120 || sb.length > 1200) return
            visited++
            n.text?.let { if (it.isNotBlank()) sb.append(it).append(' ') }
            for (i in 0 until n.childCount) walk(n.getChild(i))
        }
        walk(root)
        return sb.toString()
    }

    private fun extractPointsFromText(text: String): Int? {
        Regex("(?i)(\\d{1,4})\\s*(?:điểm|diem|pts?\\b)").find(text)?.let {
            return it.groupValues[1].toIntOrNull()
        }
        Regex("\\b(\\d{1,4})\\b(?![.,]\\d{3})").find(text)?.let {
            return it.groupValues[1].toIntOrNull()
        }
        return null
    }

    private fun pickPointRateNode(
        rateNodes: List<AccessibilityNodeInfo>,
        preferredPoints: Int,
        allowFallbackPoints: Boolean
    ): Boolean {
        if (rateNodes.isEmpty()) return true
        if (rateNodes.size == 1) {
            val only = rateNodes[0]
            if (!only.isChecked) clickNodeOrParent(only)
            emitLog("✓ 1 gói điểm mặc định → chọn thẳng.")
            return true
        }

        val scored = rateNodes.map { node -> node to extractPointsFromText(collectRowText(node)) }
        val lowestPair = scored.filter { it.second != null }.minByOrNull { it.second!! }

        // Mặc định (preferredPoints <= 0): luôn chọn gói ĐIỂM THẤP NHẤT (phù hợp mọi hạng acc 20đ / 100đ / 150đ)
        if (preferredPoints <= 0) {
            val pick = lowestPair?.first ?: rateNodes[0]
            if (!pick.isChecked) clickNodeOrParent(pick)
            emitLog("✓ Tự chọn gói điểm thấp nhất (${lowestPair?.second?.toString() ?: "?"}đ / ${rateNodes.size} lựa chọn).")
            return true
        }

        val targetStr = Regex.escape(preferredPoints.toString())
        val strictPointRegex = Regex("(?i)(?:^|\\D)$targetStr\\s*(?:điểm|diem|đ\\b|pts?\\b)")
        val safeNumRegex = Regex("\\b$targetStr\\b(?![.,]\\d{3})")
        val matched = rateNodes.firstOrNull { node ->
            val rowText = collectRowText(node)
            strictPointRegex.containsMatchIn(rowText) || safeNumRegex.containsMatchIn(rowText)
        }
        if (matched != null) {
            if (!matched.isChecked) clickNodeOrParent(matched)
            emitLog("✓ Gói $preferredPoints điểm (${rateNodes.size} lựa chọn).")
            return true
        }

        if (allowFallbackPoints) {
            val fallback = lowestPair?.first ?: rateNodes[0]
            if (!fallback.isChecked) clickNodeOrParent(fallback)
            emitLog("⚡ Không có gói ${preferredPoints}đ → fallback gói thấp nhất (${lowestPair?.second?.toString() ?: "?"}đ).")
            return true
        }
        return false
    }

    private fun collectRowText(node: AccessibilityNodeInfo): String {
        val sb = StringBuilder()
        fun walk(n: AccessibilityNodeInfo?, depth: Int) {
            if (n == null || depth > 3) return
            n.text?.let { sb.append(it).append(' ') }
            n.contentDescription?.let { sb.append(it).append(' ') }
            for (i in 0 until n.childCount) walk(n.getChild(i), depth + 1)
        }
        walk(node.parent ?: node, 0)
        return sb.toString()
    }

    private fun findFirst(root: AccessibilityNodeInfo, fullId: String): AccessibilityNodeInfo? {
        val list = root.findAccessibilityNodeInfosByViewId(fullId)
        return if (!list.isNullOrEmpty()) list[0] else null
    }

    /** F8: nếu node nằm ngoài viewport (chia đôi màn / RecyclerView) thì cuộn tìm. */
    private fun findWithScroll(
        winId: Int,
        root: AccessibilityNodeInfo,
        fullId: String,
        cycles: Int = 3
    ): AccessibilityNodeInfo? {
        findFirst(root, fullId)?.let { return it }
        var currentRoot = root
        repeat(cycles) {
            val scrollable = findScrollable(currentRoot) ?: return null
            if (!scrollable.performAction(AccessibilityNodeInfo.ACTION_SCROLL_FORWARD)) return null
            currentRoot = rerooted(winId) ?: currentRoot
            findFirst(currentRoot, fullId)?.let { return it }
        }
        return null
    }

    private fun rerooted(winId: Int): AccessibilityNodeInfo? =
        runCatching { windows.firstOrNull { it.id == winId }?.root }.getOrNull()
            ?: rootInActiveWindow

    private fun findScrollable(root: AccessibilityNodeInfo?): AccessibilityNodeInfo? {
        if (root == null) return null
        var found: AccessibilityNodeInfo? = null
        var visited = 0
        fun walk(n: AccessibilityNodeInfo?, depth: Int) {
            if (found != null || n == null || depth > 14 || visited > 250) return
            visited++
            if (n.isScrollable && n.isVisibleToUser) {
                found = n
                return
            }
            for (i in 0 until n.childCount) walk(n.getChild(i), depth + 1)
        }
        walk(root, 0)
        return found
    }

    private fun findByTextContains(root: AccessibilityNodeInfo, query: String): AccessibilityNodeInfo? {
        val list = root.findAccessibilityNodeInfosByText(query)
        return if (!list.isNullOrEmpty()) list[0] else null
    }

    private fun setNodeText(node: AccessibilityNodeInfo, text: String) {
        val args = Bundle().apply {
            putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, text)
        }
        node.performAction(AccessibilityNodeInfo.ACTION_FOCUS)
        node.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, args)
    }

    /** Giống PointSniper.dateOnSearchMatches: đọc trực tiếp check_in_date_tv + check_in_month_tv trên form Tìm phòng. */
    private fun dateOnSearchFormMatches(root: AccessibilityNodeInfo, inIso: String, outIso: String): Boolean {
        fun matchOne(dateId: String, monthId: String, iso: String): Boolean {
            if (!iso.matches(Regex("\\d{4}-\\d{2}-\\d{2}"))) return true
            val y = iso.substring(0, 4).toIntOrNull() ?: return false
            val m = iso.substring(5, 7).toIntOrNull() ?: return false
            val d = iso.substring(8, 10).toIntOrNull() ?: return false
            val dTxt = findFirst(root, dateId)?.text?.toString()?.trim()?.toIntOrNull() ?: return false
            val mTxt = findFirst(root, monthId)?.text?.toString().orEmpty()
            val pm = parseMonthYear(mTxt) ?: return false
            return dTxt == d && pm.first == m && pm.second == y
        }
        if (findFirst(root, VpIds.CHECK_IN_DATE_TV) == null) return false
        return matchOne(VpIds.CHECK_IN_DATE_TV, VpIds.CHECK_IN_MONTH_TV, inIso) &&
            (outIso.isEmpty() || matchOne(VpIds.CHECK_OUT_DATE_TV, VpIds.CHECK_OUT_MONTH_TV, outIso))
    }

    private fun isOneNightStay(inIso: String, outIso: String): Boolean {
        return runCatching {
            val c1 = Calendar.getInstance().apply {
                set(inIso.substring(0, 4).toInt(), inIso.substring(5, 7).toInt() - 1, inIso.substring(8, 10).toInt(), 0, 0, 0)
                set(Calendar.MILLISECOND, 0)
            }
            c1.add(Calendar.DAY_OF_MONTH, 1)
            val nextIso = "%04d-%02d-%02d".format(c1.get(Calendar.YEAR), c1.get(Calendar.MONTH) + 1, c1.get(Calendar.DAY_OF_MONTH))
            nextIso == outIso
        }.getOrDefault(false)
    }

    private fun tapAt(x: Int, y: Int): Boolean {
        if (Build.VERSION.SDK_INT < 24 || x <= 0 || y <= 0) return false
        return runCatching {
            val path = Path().apply { moveTo(x.toFloat(), y.toFloat()) }
            val stroke = GestureDescription.StrokeDescription(path, 0L, 12L)
            dispatchGesture(GestureDescription.Builder().addStroke(stroke).build(), null, null)
        }.getOrDefault(false)
    }

    /** Giống PointSniper.clickNode + FastActionEngine: thử ACTION_CLICK lên tối đa 6 cấp cha, nếu thất bại thì tap thẳng tọa độ tâm bằng dispatchGesture (10ms)! */
    private fun clickNodeOrParent(node: AccessibilityNodeInfo): Boolean {
        var cur: AccessibilityNodeInfo? = node
        var level = 0
        while (cur != null && level <= 6) {
            val target = cur
            if (target.isClickable && target.isEnabled) {
                if (runCatching { target.performAction(AccessibilityNodeInfo.ACTION_CLICK) }.getOrDefault(false)) {
                    return true
                }
                break
            }
            cur = target.parent
            level++
        }
        if (runCatching { node.performAction(AccessibilityNodeInfo.ACTION_CLICK) }.getOrDefault(false)) {
            return true
        }
        val sent = FastActionEngine.tapCenter(this, node)
        if (sent) {
            lastGestureTs[node.windowId] = SystemClock.uptimeMillis()
        }
        return sent
    }

    /**
     * F6: GLOBAL_ACTION_BACK chỉ tác động lên cửa sổ đang focus.
     * Nếu cửa sổ này không focus thì KHÔNG bấm (tránh đóng nhầm cửa sổ khác).
     */
    private fun backInWindow(winId: Int, @Suppress("UNUSED_PARAMETER") root: AccessibilityNodeInfo) {
        if (!isWindowFocused(winId)) {
            emitLog("⏸ Cửa sổ $winId không focus — không bấm BACK để tránh đóng nhầm cửa sổ khác.")
            return
        }
        performGlobalAction(GLOBAL_ACTION_BACK)
    }

    private fun emitLog(msg: String) {
        BridgePollerService.onLogCallback?.invoke(msg)
    }
}
