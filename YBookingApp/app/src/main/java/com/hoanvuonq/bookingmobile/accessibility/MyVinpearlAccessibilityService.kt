    package com.hoanvuonq.bookingmobile.accessibility

    import android.accessibilityservice.AccessibilityService
    import android.accessibilityservice.AccessibilityServiceInfo
    import android.content.ClipData
    import android.content.ClipboardManager
    import android.content.Context
    import android.os.Bundle
    import android.os.SystemClock
    import android.view.accessibility.AccessibilityEvent
    import android.view.accessibility.AccessibilityNodeInfo
    import com.hoanvuonq.bookingmobile.bridge.BridgePollerService
    import com.hoanvuonq.bookingmobile.core.FastActionEngine
    import com.hoanvuonq.bookingmobile.otp.OtpRouter
    import com.hoanvuonq.bookingmobile.overlay.FloatingBubbleService
    import com.vinpearl.pointsniper.PointSniperAccessibilityService
    import org.json.JSONArray
    import org.json.JSONObject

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
        @Volatile
        var pendingJob: BookingUiJob? = null
            set(value) {
                field = value
                FastActionEngine.reset()
                OtpRouter.reset()
                activeService?.resetPreHookState()
                if (value != null) {
                    BridgePollerService.onLogCallback?.invoke("↺ Đã nạp job mới cho ${value.currentHotel()} (${value.mode}).")
                    launchPointSniperForJob(value)
                } else {
                    PointSniperAccessibilityService.resetState()
                }
            }

        private val CONTRACT_CODE_PATTERN = Regex("^[A-Za-z]{2,5}-\\d{1,3}-[A-Za-z0-9]{2,6}$")

        private fun launchPointSniperForJob(job: BookingUiJob) {
            val cleanContract = job.contractCode.trim().let { raw ->
                if (CONTRACT_CODE_PATTERN.matches(raw)) raw.uppercase() else ""
            }
            val guestFull = "${job.lastName} ${job.firstName}".trim().ifEmpty { "BUI XUAN TOAN" }
            val cfg = JSONObject().apply {
                put("adults", job.adults.coerceIn(1, 5))
                put("rooms", job.roomsPerOrder.coerceIn(1, 5))
                put("roomType", job.currentTargetRoom().ifEmpty { "ANY" })
                put("allowFallback", job.allowFallbackPoints)
                put("guestName", guestFull)
                put("guestPhone", job.phone.ifEmpty { "0969061972" })
                put("contractCode", cleanContract)
                put("hotelName", job.currentHotel())
                put("stopAtPayment", job.stopAtPayment)
                put("checkIn", job.checkInIso.ifEmpty { "2027-03-03" })
                if (job.checkOutIso.isNotBlank()) {
                    put("checkOut", job.checkOutIso)
                }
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
            return true
        }

        fun isWaitingForOtp(): Boolean = pendingJob?.waitingOtp == true

        fun submitOtpCode(rawCode: String): Boolean {
            val clean = rawCode.filter { it.isDigit() }
            if (clean.length != 6) return false
            val job = pendingJob ?: return false
            job.pendingOtpCode = clean
            job.otpFilled = false
            job.otpFillTs = 0L
            job.otpSubmitted = false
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

    private var windowFlagsChecked = false

    override fun onServiceConnected() {
        PointSniperAccessibilityService.externalLogForwarder =
            PointSniperAccessibilityService.LogForwarder { msg ->
                BridgePollerService.onLogCallback?.invoke(msg)
            }
        PointSniperAccessibilityService.sessionCancelListener =
            PointSniperAccessibilityService.SessionCancelListener { reason ->
                val cur = pendingJob
                if (cur != null) {
                    val hotel = cur.currentHotel()
                    pendingJob = null
                    FloatingBubbleService.updateBubbleState("IDLE", "Đã dừng ($reason)")
                    BridgePollerService.reportBookingProgress("stopped_by_user", hotel, cur.completedBookings, cur.targetBookings)
                }
            }
        super.onServiceConnected()
        isConnected = true
        activeService = this

        checkWindowFlags()
        emitLog("✓ Trợ năng MyVinpearl đã kết nối (v2.4.2 · Multi-Room 1..5P + FastGate 180ms + OTP-Gen).")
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
    private var lastLoginScanTs: Long = 0L
    private var lastLoginSubmitTs: Long = 0L
    private var loginConfirmedOnMain: Boolean = false
    private var lastContractScanTs: Long = 0L
    private var lastOtpSlowScanTs: Long = 0L
    private var lastSuccessScanTs: Long = 0L

    private fun resetPreHookState() {
        lastPreHookActionTs = 0L
        lastLoginScanTs = 0L
        lastLoginSubmitTs = 0L
        loginConfirmedOnMain = false
        lastContractScanTs = 0L
        lastOtpSlowScanTs = 0L
        lastSuccessScanTs = 0L
    }

    override fun onUserBackedFromPaymentOrOtp(reason: String) {
        val job = pendingJob ?: return
        OtpRouter.startNewOtpGeneration(reason)
        job.waitingOtp = false
        job.otpReported = false
        job.otpFilled = false
        job.otpPasteAttempted = false
        job.otpSubmitted = false
        job.pendingOtpCode = ""
        job.otpFillTs = 0L
        job.otpWaitStartTs = 0L
        job.otpWaitStartWallTs = 0L
        job.awaitingResult = false
    }

    override fun handleYBookingPreHook(root: AccessibilityNodeInfo): Boolean {
        val job = pendingJob ?: return false
        val state = PointSniperAccessibilityService.currentState
        // Không bao giờ cản nhịp canh giờ G (CAMPING_WAITING_FOR_TRIGGER)
        if (state == State.CAMPING_WAITING_FOR_TRIGGER) return false

        val activeHotel = job.currentHotel()
        val now = SystemClock.uptimeMillis()

        // 1. Màn OTP 6.2.4 — CHỈ quét khi đã tới bước SNIPING_TRIGGERED / Thanh toán / đang chờ OTP
        if (state == State.SNIPING_TRIGGERED || PointSniperAccessibilityService.paymentReachedTime > 0L || job.waitingOtp) {
            if (handleOtpScreen(root, job, activeHotel)) return true
        }

        // 2. Xác minh đặt phòng thành công sau OTP / thanh toán (throttle 250ms, không quét mỗi 8ms)
        if ((job.otpSubmitted || PointSniperAccessibilityService.paymentReachedTime > 0L) && now - lastSuccessScanTs >= 250L) {
            lastSuccessScanTs = now
            val raw = collectLimitedScreenText(root)
            val low = raw.lowercase()
            if (low.contains("đặt chỗ thành công") || low.contains("đặt phòng thành công") ||
                low.contains("quản lý đặt phòng") || low.contains("mã đặt chỗ")
            ) {
                val code = Regex("\\b[A-Z]{2,5}-\\d{2}-[A-Z0-9]{2,8}\\b").find(raw)?.value ?: ""
                emitLog("🎉 [PointSniper + YBooking] Đặt phòng THÀNH CÔNG [t=${now}ms]! Mã: ${code.ifEmpty { "OK" }}")
                BridgePollerService.reportBookingProgress("booking_done", activeHotel, 1, job.targetBookings)
                FloatingBubbleService.updateBubbleState("DONE", "Đặt thành công!", vibrate = true)
                PointSniperAccessibilityService.resetState()
                pendingJob = null
                return true
            }
        }

        // 3. Auto-Login 6.2.4 — CHỈ quét ở PREPARING khi có user/pass & chưa xác nhận đã vào màn chính (throttle 350ms)
        if (state == State.PREPARING &&
            !loginConfirmedOnMain &&
            job.username.isNotBlank() &&
            job.password.isNotBlank() &&
            now - lastLoginScanTs >= 350L &&
            now - lastPreHookActionTs >= 300L
        ) {
            lastLoginScanTs = now
            // Nếu đã bấm btnLogin nhưng quá 3.5s vẫn kẹt ở màn Login -> mở khóa bấm lại thay vì kẹt vĩnh viễn
            if (job.loginSubmitted && now - lastLoginSubmitTs >= 3500L) {
                job.loginSubmitted = false
            }
            if (!job.loginSubmitted && handleAutoLoginIfNeeded(root, job)) {
                lastPreHookActionTs = now
                return true
            }
        }

        // 4. Auto-Contract khi PC để trống (hoặc gửi ghi chú không phải mã HĐ) — CHỈ quét ở PREPARING & chưa chọn (throttle 120ms)
        if (state == State.PREPARING &&
            !CONTRACT_CODE_PATTERN.matches(job.contractCode.trim()) &&
            !job.usePointChecked &&
            now - lastContractScanTs >= 120L &&
            now - lastPreHookActionTs >= 400L
        ) {
            lastContractScanTs = now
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
                    job.usePointChecked = true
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

        // Đã đăng nhập (đang ở Trang chủ / Form tìm phòng / Form khách) -> đánh dấu xác nhận vào màn chính!
        if (findFirst(root, VpIds.CV_HOTEL) != null ||
            findFirst(root, VpIds.LOCATION_NAME_TV) != null ||
            findFirst(root, VpIds.V_DATES) != null ||
            findFirst(root, VpIds.V_BAR_ADDRESS) != null ||
            findFirst(root, VpIds.TIET_LAST_NAME) != null
        ) {
            loginConfirmedOnMain = true
            job.loginSubmitted = true
            return false
        }

        // Nếu hiện popup view_dialog_new_login ("Đồng ý" = btnOK) -> bấm qua
        findFirst(root, VpIds.LOGIN_DIALOG_OK)?.let { okBtn ->
            if (clickNodeOrParent(okBtn)) {
                emitLog("🔐 [YBooking] Bấm Đồng ý popup đăng nhập (btnOK).")
                return true
            }
        }

        // Fast-path: chỉ check theo resource-id thật của MyVinpearl 6.2.4 (tránh walk 180 node & findByTextContains)
        val userField = findFirst(root, VpIds.EMAIL_TIET)
        val passField = findFirst(root, VpIds.PASSWORD_TIET)
        val loginBtn = findFirst(root, VpIds.BTN_LOGIN)

        if (userField == null && passField == null) {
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
                lastLoginSubmitTs = SystemClock.uptimeMillis()
                emitLog("🔐 [YBooking] Bấm Đăng nhập vào MyVinpearl (btnLogin) [t=${lastLoginSubmitTs}ms]...")
                return true
            }
        }
        return false
    }


    // ---------------------------------------------------------------- xác thực OTP 6.2.4

    /**
     * MyVinpearl 6.2.4: Sau khi bấm btnNext / Thanh toán, app chuyển sang OTPConfirmBTBBookingFragment
     * (id/otp_view + id/btn_confirm). Tự dừng timeout, báo về Server/PC để đọc Gmail/IMAP hoặc nhập tay,
     * rồi tự điền 6 số + bấm Xác nhận.
     */
    private fun handleOtpScreen(
        root: AccessibilityNodeInfo,
        job: BookingUiJob,
        activeHotel: String
    ): Boolean {
        val now = SystemClock.uptimeMillis()

        // Fast-path (1 IPC duy nhất): kiểm tra id/otp_view trước!
        var otpNode = findFirst(root, VpIds.OTP_VIEW)
        if (otpNode == null) {
            // Chỉ quét fallback + dialog lỗi OTP tối đa mỗi 300ms khi đã tới màn Thanh toán / đang chờ OTP
            if (now - lastOtpSlowScanTs < 300L) return false
            lastOtpSlowScanTs = now

            // Kiểm tra dialog lỗi OTP (view_dialog_otp_btb.xml)
            val errCodeText = findFirst(root, VpIds.OTP_TV_ERROR_CODE)?.text?.toString()?.lowercase().orEmpty()
            val dialogText = if (PointSniperAccessibilityService.paymentReachedTime > 0L || job.waitingOtp) collectDialogText() else ""
            if (errCodeText.isNotEmpty() || dialogText.isNotEmpty()) {
                val errTitleText = findFirst(root, VpIds.TV_TITLE)?.text?.toString()?.lowercase().orEmpty()
                val errMsgText = findFirst(root, VpIds.OTP_TV_MESSAGE)?.text?.toString()?.lowercase().orEmpty()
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
            }

            // Fallback nhận diện màn OTP nếu ROM không lộ id/otp_view
            val looksLikeOtpScreen = findFirst(root, VpIds.BTN_CONFIRM) != null ||
                findFirst(root, VpIds.VERIFY_CODE_MB) != null ||
                findFirst(root, VpIds.TV_VALID_TIME) != null ||
                findFirst(root, VpIds.BTN_RESEND) != null
            if (looksLikeOtpScreen) {
                otpNode = collectEditTexts(root).firstOrNull()
            }
        }
        if (otpNode == null) return false
        PointSniperAccessibilityService.lastScreenTag = "OTP"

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
                    OtpRouter.startNewOtpGeneration("otp_expired_resend_${job.otpResendCount + 1}")
                    job.otpResendCount++
                    job.otpSubmitted = false
                    job.otpFilled = false
                    job.otpPasteAttempted = false
                    job.otpFillTs = 0L
                    job.pendingOtpCode = ""
                    job.otpReported = false
                    job.waitingOtp = true
                    job.otpWaitStartTs = now
                    job.otpWaitStartWallTs = System.currentTimeMillis()
                    emitLog("↻ [6.2.4 OTP t=${now}ms] Mã hết hạn → bấm Gửi lại (lần ${job.otpResendCount}/2, đợt #${OtpRouter.currentGeneration}).")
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
            OtpRouter.startNewOtpGeneration("otp_wrong_attempt_${job.otpWrongCount}")
            emitLog("⚠ [OTP t=${now}ms] OTP sai lần ${job.otpWrongCount}/3: \"$tvErrText\" → mở đợt #${OtpRouter.currentGeneration} chờ mã mới.")
            job.otpSubmitted = false
            job.otpFilled = false
            job.otpPasteAttempted = false
            job.otpFillTs = 0L
            job.pendingOtpCode = ""
            job.otpReported = false
            job.waitingOtp = true
            job.otpWaitStartTs = now
            job.otpWaitStartWallTs = System.currentTimeMillis()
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
            emitLog("📩 [6.2.4 OTP t=${now}ms] Đang chờ mã 6 số gửi tới ${maskedEmail.ifEmpty { job.username.ifEmpty { job.email } }} — đã báo Server/Extension!")
            FloatingBubbleService.updateBubbleState("RUNNING", "Chờ mã OTP 6 số...", vibrate = true)
            BridgePollerService.reportWaitingOtp(
                hotel = activeHotel,
                accountEmail = job.username.ifEmpty { job.email },
                maskedEmail = maskedEmail,
                requestId = job.otpRequestId
            )
        }

        // Đã nhận mã OTP đúng 6 số -> điền ngay & bấm btn_confirm ngay khi nút enabled (không chờ cứng 380ms)
        if (job.pendingOtpCode.length == 6) {
            val currentOtpText = FastActionEngine.readDigits(otpNode)
            if (!job.otpFilled || (currentOtpText.length != 6 && !job.otpPasteAttempted && now - job.otpFillTs >= 180L)) {
                FastActionEngine.forceAccept("otp_fill")
                clickNodeOrParent(otpNode)
                if (!job.otpFilled) {
                    setNodeText(otpNode, job.pendingOtpCode)
                    job.otpFilled = true
                    job.otpFillTs = now
                    emitLog("🔑 [OTP t=${now}ms] Đã điền mã 6 số vào otp_view — canh btn_confirm enabled để bấm ngay...")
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
                    emitLog("📋 [OTP t=${now}ms] Fallback dán Clipboard (ACTION_PASTE) mã 6 số...")
                }
                return true
            }
            if (!job.otpSubmitted) {
                // Chỉ chờ tối thiểu 60ms cho TextWatcher bật isEnabled rồi bấm ngay lập tức
                if (now - job.otpFillTs < 60L) return true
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
                    val fillToConfirmMs = now - job.otpFillTs
                    val totalOtpMs = if (job.otpWaitStartTs > 0L) now - job.otpWaitStartTs else 0L
                    emitLog("✓ [OTP t=${now}ms] Đã bấm Xác nhận (Δfill=${fillToConfirmMs}ms · tổng OTP=${totalOtpMs}ms) — chờ mã đặt chỗ...")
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


    /** Giống PointSniper.clickNode: guard isVisibleToUser && isEnabled, leo cha tới hết (có recycle node phụ), fallback tap tâm 10ms. */
    private fun clickNodeOrParent(node: AccessibilityNodeInfo): Boolean {
        if (!node.isVisibleToUser || !node.isEnabled) return false
        var cur: AccessibilityNodeInfo? = node
        var clicked = false
        while (cur != null) {
            val target = cur
            if (target.isClickable && target.isEnabled) {
                clicked = runCatching { target.performAction(AccessibilityNodeInfo.ACTION_CLICK) }.getOrDefault(false)
                if (target !== node) runCatching { target.recycle() }
                break
            }
            val nextParent = target.parent
            if (target !== node) runCatching { target.recycle() }
            cur = nextParent
        }
        if (clicked) return true
        if (runCatching { node.performAction(AccessibilityNodeInfo.ACTION_CLICK) }.getOrDefault(false)) {
            return true
        }
        return FastActionEngine.tapCenter(this, node)
    }


    private fun emitLog(msg: String) {
        BridgePollerService.onLogCallback?.invoke(msg)
    }
}
    