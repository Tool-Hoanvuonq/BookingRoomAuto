package com.hoanvuonq.bookingmobile.accessibility

import android.accessibilityservice.AccessibilityService
import android.os.Bundle
import android.os.SystemClock
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo
import com.hoanvuonq.bookingmobile.bridge.BridgePollerService
import com.hoanvuonq.bookingmobile.overlay.FloatingBubbleService

/**
 * Toàn bộ 40+ resource-id thật của app MyVinpearl (net.cloudhms.booking.vinpearl).
 */
object VpIds {
    const val PKG = "net.cloudhms.booking.vinpearl"
    private fun id(name: String) = "$PKG:id/$name"

    // 1. Chọn khách sạn / khu vực
    val CV_HOTEL = id("cvHotel")
    val V_BAR_ADDRESS = id("vBarAddress")
    val ET_KEYWORD = id("etKeyword")
    val SEARCH_ET = id("search_et")
    val LOCATION_NAME_TV = id("location_name_tv")
    val V_ITEM = id("vItem")

    // 2. Chọn ngày Check-in / Check-out & Dùng điểm
    val V_DATES = id("vDates")
    val V_CALENDAR = id("vCalendar")
    val TV_MONTH_NAME = id("tv_month_name")
    val TV_DAY_NUMBER = id("tv_day_number")
    val BTN_DONE = id("btnDone")
    val SWITCH_USE_POINT = id("switchUsePoint")

    // 3. Chọn số khách
    val V_OCCUPANY = id("vOccupany")
    val V_ADULT = id("vAdult")
    val IMG_PLUS_ADULT = id("imgPlusAdult")
    val IMG_MINUS_ADULT = id("imgMinusAdult")
    val IMG_MINUS_CHILDREN = id("imgMinusChildren")
    val IMG_MINUS_INFANT = id("imgMinusInfant")
    val BTN_SAVE = id("btnSave")

    // 4. Tìm phòng & Thử lại
    val BTN_SEARCH = id("btnSearch")
    val BTN_SEARCH_ROOM = id("btnSearchRoom")
    val BTN_RESEARCH = id("btnResearch")
    val BTN_BOTTOM_RETRY = id("btnBottomRetry")

    // 5. Chọn phòng & gói điểm
    val VIEW_PAGER_CHOOSE_ROOM = id("viewPagerChooseRoom")
    val TV_ROOM_NAME = id("tvRoomName")
    val TV_ROOM_LABEL = id("tvRoomLabel")
    val RB_RATE_NAME = id("rbRateName")
    val TV_SELECTED_ROOM = id("tvSelectedRoom")
    val BTN_SELECT = id("btnSelect")
    val TV_PRICE_BOTTOM = id("tvPriceBottom")

    // 6. Điền thông tin khách & Xác nhận chốt đơn
    val CB_COPY_BOOKER_BTB = id("cbAgreeCopyBookerProfileBTB")
    val TIET_LAST_NAME = id("tietLastName")
    val TIET_FIRST_NAME = id("tietFirstName")
    val TIET_PHONE = id("tietPhone")
    val TIET_NATIONALITY = id("tietNationality")
    val TV_PAYMENT_TYPE = id("tvPaymentType")
    val CB_TERM_POLICY = id("cbTermPolicy")
    val BTN_NEXT = id("btnNext")
    val IV_CLOSE = id("ivClose")
    val TV_TITLE = id("tvTitle")
    val TV_HEADER_DEFAULT = id("tvHeaderDefault")
}

data class BookingUiJob(
    val lastName: String,
    val firstName: String,
    val email: String,
    val phone: String,
    val hotelName: String,
    val checkInDay: String = "",
    val checkOutDay: String = "",
    val adults: Int = 1,
    val preferredRoom: String = "",
    val preferredRooms: List<String> = emptyList(),
    val backupHotels: List<String> = emptyList(),
    val preferredPoints: Int = 20,
    val allowFallbackPoints: Boolean = true,
    val targetBookings: Int = 1,
    val copyBooker: Boolean = true,
    @Volatile var mode: String = "FIRE", // "PREPARE" (11:57 điền sẵn chờ) | "FIRE" (12:00 bấm tìm & chốt)
    var currentHotelIdx: Int = 0,
    var currentRoomIdx: Int = 0,
    var completedBookings: Int = 0,
    var noRoomRetries: Int = 0,
    var maxRetriesBeforeBackup: Int = 2,
    var transientErrorRetries: Int = 0,
    var maxTransientRetries: Int = 3,
    var hotelTyped: Boolean = false,
    var hotelPicked: Boolean = false,
    var datesDone: Boolean = false,
    var usePointChecked: Boolean = false,
    var preparedReady: Boolean = false,
    var roomPicked: Boolean = false,
    var filledGuest: Boolean = false,
    var policyChecked: Boolean = false,
    var clickedDone: Boolean = false,
    var clickedNext: Boolean = false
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
        policyChecked = false
        clickedDone = false
        clickedNext = false
        noRoomRetries = 0
        transientErrorRetries = 0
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
        resetForNextBooking()
        return true
    }
}

/**
 * Dịch vụ Trợ năng tự động thao tác MyVinpearl bằng bộ 40+ resource-id thật:
 * - Hỗ trợ 2 pha PREPARE (11:57 mở sẵn & điền trước) -> FIRE (12:00 bấm tìm & chốt).
 * - Bắt chuẩn gói điểm 20đ / 40đ / 1 gói mặc định.
 * - Vòng lặp đặt nối tiếp Phòng 1 -> 2 -> 3 & tự nhảy sang Khách sạn Backup khi hết phòng.
 * - Quét đa cửa sổ (`windows`) chuẩn khi chia 2 hoặc 4 ô Freeform.
 */
class MyVinpearlAccessibilityService : AccessibilityService() {

    companion object {
        @Volatile var pendingJob: BookingUiJob? = null
            set(value) {
                field = value
                activeService?.resetWindowJobs(value)
            }
        @Volatile var isConnected: Boolean = false
        @Volatile private var activeService: MyVinpearlAccessibilityService? = null

        fun firePreparedJobNow(): Boolean {
            val job = pendingJob ?: return false
            job.mode = "FIRE"
            job.preparedReady = false
            activeService?.fireAllWindowJobsNow()
            return true
        }

        fun triggerToggleSplitScreen(): Boolean {
            val svc = activeService ?: return false
            return runCatching {
                svc.performGlobalAction(GLOBAL_ACTION_TOGGLE_SPLIT_SCREEN)
            }.getOrDefault(false)
        }
    }

    private val perWindowJobs = HashMap<Int, BookingUiJob>()
    private val perWindowLastActionTs = HashMap<Int, Long>()
    private var cooldownUntilTs: Long = 0L
    private val minActionIntervalMs = 220L

    private fun resetWindowJobs(template: BookingUiJob?) {
        synchronized(perWindowJobs) {
            perWindowJobs.clear()
            perWindowLastActionTs.clear()
            if (template == null) return
        }
    }

    private fun getOrCreateWindowJob(windowId: Int, template: BookingUiJob): BookingUiJob {
        synchronized(perWindowJobs) {
            return perWindowJobs.getOrPut(windowId) { template.copy() }
        }
    }

    private fun fireAllWindowJobsNow() {
        synchronized(perWindowJobs) {
            for (wj in perWindowJobs.values) {
                wj.mode = "FIRE"
                wj.preparedReady = false
            }
        }
        triggerManualPulse()
    }

    override fun onServiceConnected() {
        super.onServiceConnected()
        isConnected = true
        activeService = this
        emitLog("✓ Trợ năng MyVinpearl (2 pha + 20/40đ + Backup KS) đã kết nối.")
    }

    override fun onInterrupt() {}

    override fun onDestroy() {
        isConnected = false
        if (activeService === this) activeService = null
        super.onDestroy()
    }

    fun triggerManualPulse() {
        val template = pendingJob ?: return
        val targets = collectTargetWindows()
        val now = SystemClock.uptimeMillis()
        for ((winId, root) in targets) {
            val wJob = getOrCreateWindowJob(winId, template)
            if (processBookingScreen(root, wJob)) {
                perWindowLastActionTs[winId] = now
            }
        }
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        val template = pendingJob ?: return
        val now = SystemClock.uptimeMillis()
        if (now < cooldownUntilTs) return

        val targets = collectTargetWindows()
        if (targets.isEmpty()) return

        // Xử lý SONG SONG ĐỘC LẬP từng cửa sổ (Chia 2 màn / 4 màn đều chạy state riêng, không cửa sổ nào chặn cửa sổ nào)
        for ((winId, root) in targets) {
            val lastTs = perWindowLastActionTs[winId] ?: 0L
            if (now - lastTs < minActionIntervalMs) continue
            val wJob = getOrCreateWindowJob(winId, template)
            if (processBookingScreen(root, wJob)) {
                perWindowLastActionTs[winId] = now
            }
        }
    }

    private fun collectTargetWindows(): List<Pair<Int, AccessibilityNodeInfo>> {
        val result = mutableListOf<Pair<Int, AccessibilityNodeInfo>>()
        runCatching {
            for (win in windows) {
                val r = win.root ?: continue
                if (r.packageName?.toString() == VpIds.PKG) {
                    result.add(win.id to r)
                }
            }
        }
        if (result.isEmpty()) {
            val active = rootInActiveWindow
            if (active != null && active.packageName?.toString() == VpIds.PKG) {
                result.add(active.windowId to active)
            }
        }
        return result
    }

    private fun processBookingScreen(root: AccessibilityNodeInfo, job: BookingUiJob): Boolean {
        val isPrepare = job.mode.equals("PREPARE", ignoreCase = true)
        val activeHotel = job.currentHotel()

        // -1. Bắt & phân loại 3 nhóm Popup lỗi (FATAL / SOLD_OUT / TRANSIENT 403-429-500)
        if (!isPrepare && handleErrorPopupIfPresent(root, job, activeHotel)) {
            return true
        }

        // 0. Kiểm tra màn hình báo Hết phòng / Thử lại (chỉ chạy trong pha FIRE)
        if (!isPrepare) {
            val retryBtn = findFirst(root, VpIds.BTN_BOTTOM_RETRY) ?: findFirst(root, VpIds.BTN_RESEARCH)
            if (retryBtn != null) {
                if (job.noRoomRetries < job.maxRetriesBeforeBackup) {
                    job.noRoomRetries++
                    if (clickNodeOrParent(retryBtn)) {
                        emitLog("↻ [$activeHotel] Hết/chưa tải phòng — thử lại (${job.noRoomRetries}/${job.maxRetriesBeforeBackup}).")
                        return true
                    }
                } else if (job.switchToNextBackupHotel()) {
                    val nextH = job.currentHotel()
                    emitLog("🔀 Hết phòng tại $activeHotel → tự nhảy sang KS Backup: $nextH")
                    FloatingBubbleService.updateBubbleState("RUNNING", "Backup → $nextH")
                    val addr = findFirst(root, VpIds.V_BAR_ADDRESS)
                    if (addr != null) {
                        clickNodeOrParent(addr)
                    } else {
                        performGlobalAction(GLOBAL_ACTION_BACK)
                    }
                    return true
                } else {
                    if (clickNodeOrParent(retryBtn)) {
                        emitLog("↻ Đã thử hết KS Backup — tiếp tục bấm tải lại ($activeHotel).")
                        return true
                    }
                }
            }
        }

        // 1. Màn hình điền thông tin khách & Chốt đơn (chỉ chạy trong pha FIRE)
        if (!isPrepare) {
            val cbCopy = findFirst(root, VpIds.CB_COPY_BOOKER_BTB)
            val lnNode = findFirst(root, VpIds.TIET_LAST_NAME)
            val fnNode = findFirst(root, VpIds.TIET_FIRST_NAME)
            val phoneNode = findFirst(root, VpIds.TIET_PHONE)
            val cbPolicy = findFirst(root, VpIds.CB_TERM_POLICY)

            if (cbCopy != null || lnNode != null || cbPolicy != null) {
                if (!job.filledGuest) {
                    if (job.copyBooker && cbCopy != null && !cbCopy.isChecked) {
                        if (clickNodeOrParent(cbCopy)) {
                            job.filledGuest = true
                            emitLog("✓ Tick copy người đặt (cbAgreeCopyBookerProfileBTB).")
                            FloatingBubbleService.updateBubbleState("RUNNING", "Đã tick Copy Booker")
                            return true
                        }
                    } else if (lnNode != null && fnNode != null) {
                        setNodeText(lnNode, job.lastName)
                        setNodeText(fnNode, job.firstName)
                        if (phoneNode != null && job.phone.isNotEmpty()) setNodeText(phoneNode, job.phone)
                        job.filledGuest = true
                        emitLog("✓ Đã điền khách (${job.lastName} ${job.firstName}).")
                        FloatingBubbleService.updateBubbleState("RUNNING", "Đã điền thông tin khách")
                        return true
                    }
                }

                if (cbPolicy != null && !cbPolicy.isChecked && !job.policyChecked) {
                    if (clickNodeOrParent(cbPolicy)) {
                        job.policyChecked = true
                        emitLog("✓ Đã tick đồng ý điều khoản (cbTermPolicy).")
                        return true
                    }
                }

                if (!job.clickedDone) {
                    findFirst(root, VpIds.BTN_DONE)?.let { doneBtn ->
                        if (clickNodeOrParent(doneBtn)) {
                            job.clickedDone = true
                            emitLog("✓ Bấm Xong (btnDone).")
                            return true
                        }
                    }
                }

                if (!job.clickedNext) {
                    val nextBtn = findFirst(root, VpIds.BTN_NEXT)
                        ?: findByTextContains(root, "Tiếp tục")
                        ?: findByTextContains(root, "Xác nhận đặt phòng")
                    if (nextBtn != null && clickNodeOrParent(nextBtn)) {
                        job.clickedNext = true
                        job.completedBookings++
                        emitLog("⚡ Chốt đơn ${job.completedBookings}/${job.targetBookings} tại $activeHotel!")
                        BridgePollerService.reportBookingProgress(
                            status = if (job.completedBookings >= job.targetBookings) "booking_done" else "booking_step_done",
                            hotel = activeHotel,
                            completed = job.completedBookings,
                            target = job.targetBookings
                        )
                        if (job.completedBookings < job.targetBookings) {
                            // Quay lại đặt tiếp Phòng 2 -> Phòng 3
                            if (job.currentRoomIdx + 1 < job.roomQueue().size) {
                                job.currentRoomIdx++
                            }
                            job.resetForNextBooking()
                            FloatingBubbleService.updateBubbleState(
                                "RUNNING",
                                "Xong ${job.completedBookings}/${job.targetBookings} → đặt tiếp..."
                            )
                            performGlobalAction(GLOBAL_ACTION_BACK)
                        } else {
                            FloatingBubbleService.updateBubbleState(
                                "DONE",
                                "Hoàn tất ${job.completedBookings}/${job.targetBookings} đơn!",
                                vibrate = true
                            )
                            pendingJob = null
                        }
                        return true
                    }
                }
                return false
            }
        }

        // 2. Màn hình chọn hạng phòng & gói điểm 20đ / 40đ / 1 gói mặc định (chỉ chạy pha FIRE)
        if (!isPrepare) {
            val btnSelect = findFirst(root, VpIds.BTN_SELECT)
            if (btnSelect != null && !job.roomPicked) {
                val targetRoom = job.currentTargetRoom()
                if (targetRoom.isNotEmpty()) {
                    val roomNodes = root.findAccessibilityNodeInfosByViewId(VpIds.TV_ROOM_NAME)
                    val matchedRoom = roomNodes?.firstOrNull {
                        (it.text?.toString() ?: "").contains(targetRoom, ignoreCase = true)
                    }
                    if (matchedRoom != null) {
                        clickNodeOrParent(matchedRoom)
                    }
                }

                // Xử lý thông minh gói điểm: 20đ vs 40đ vs mặc định 1 gói duy nhất
                val rateNodes = root.findAccessibilityNodeInfosByViewId(VpIds.RB_RATE_NAME) ?: emptyList()
                val ratePicked = pickPointRateNode(rateNodes, job.preferredPoints, job.allowFallbackPoints)
                if (!ratePicked && rateNodes.size > 1 && !job.allowFallbackPoints) {
                    // Không có gói điểm khớp (VD chỉ còn 40đ mà chỉ cho phép 20đ) -> thử KS Backup
                    if (job.switchToNextBackupHotel()) {
                        emitLog("⚠ Không có gói ${job.preferredPoints} điểm tại $activeHotel → chuyển KS Backup: ${job.currentHotel()}")
                        performGlobalAction(GLOBAL_ACTION_BACK)
                        return true
                    }
                }

                if (clickNodeOrParent(btnSelect)) {
                    job.roomPicked = true
                    job.noRoomRetries = 0
                    emitLog("✓ Chọn phòng [$targetRoom] · gói ${job.preferredPoints}đ (btnSelect).")
                    FloatingBubbleService.updateBubbleState("RUNNING", "Đã chọn phòng ($activeHotel)")
                    return true
                }
            }
        }

        // 3. Màn hình nhập từ khóa khách sạn (etKeyword / search_et)
        val kwInput = findFirst(root, VpIds.ET_KEYWORD) ?: findFirst(root, VpIds.SEARCH_ET)
        if (kwInput != null && activeHotel.isNotEmpty()) {
            if (!job.hotelTyped) {
                setNodeText(kwInput, activeHotel)
                job.hotelTyped = true
                emitLog("✓ Nhập khách sạn: $activeHotel")
                return true
            }
            if (!job.hotelPicked) {
                val locNode = findFirst(root, VpIds.LOCATION_NAME_TV) ?: findFirst(root, VpIds.V_ITEM)
                if (locNode != null && clickNodeOrParent(locNode)) {
                    job.hotelPicked = true
                    emitLog("✓ Đã chọn khách sạn: $activeHotel")
                    return true
                }
            }
        }

        // 4. Màn hình Lịch chọn ngày (vCalendar / tv_day_number)
        if (findFirst(root, VpIds.V_CALENDAR) != null && !job.datesDone) {
            if (job.checkInDay.isNotEmpty()) {
                val dayNodes = root.findAccessibilityNodeInfosByViewId(VpIds.TV_DAY_NUMBER) ?: emptyList()
                dayNodes.firstOrNull { it.text?.toString()?.trim() == job.checkInDay }?.let { clickNodeOrParent(it) }
                if (job.checkOutDay.isNotEmpty()) {
                    dayNodes.firstOrNull { it.text?.toString()?.trim() == job.checkOutDay }?.let { clickNodeOrParent(it) }
                }
            }
            findFirst(root, VpIds.BTN_DONE)?.let { doneBtn ->
                if (clickNodeOrParent(doneBtn)) {
                    job.datesDone = true
                    emitLog("✓ Xác nhận ngày ${job.checkInDay} → ${job.checkOutDay} (btnDone).")
                    return true
                }
            }
        }

        // 4b. Tự bật nút Dùng điểm Villa Owner (switchUsePoint) nếu đang tắt
        if (!job.usePointChecked) {
            findFirst(root, VpIds.SWITCH_USE_POINT)?.let { sw ->
                job.usePointChecked = true
                if (!sw.isChecked) {
                    if (clickNodeOrParent(sw)) {
                        emitLog("✓ Đã bật chế độ Dùng điểm (switchUsePoint).")
                        return true
                    }
                }
            }
        }

        // 4c. Mở Lịch chọn ngày nếu đã chọn KS mà chưa chọn ngày
        if (job.hotelPicked && !job.datesDone && job.checkInDay.isNotEmpty()) {
            findFirst(root, VpIds.V_DATES)?.let { datesBtn ->
                if (clickNodeOrParent(datesBtn)) {
                    emitLog("➜ Mở lịch chọn ngày (vDates).")
                    return true
                }
            }
        }

        // 5. Màn hình có nút Tìm phòng (btnSearch / btnSearchRoom)
        val searchBtn = findFirst(root, VpIds.BTN_SEARCH_ROOM) ?: findFirst(root, VpIds.BTN_SEARCH)
        if (searchBtn != null && (job.hotelPicked || activeHotel.isEmpty())) {
            if (isPrepare) {
                // Pha 11:57 PREPARE: DỪNG CHỜ NGAY TRƯỚC NÚT TÌM PHÒNG, CHƯA BẤM!
                if (!job.preparedReady) {
                    job.preparedReady = true
                    emitLog("⏸ [PREPARE XONG] Đã điền sẵn $activeHotel (${job.checkInDay}→${job.checkOutDay}) — đứng chờ lệnh FIRE!")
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
                emitLog("🔍 [FIRE] Bấm Tìm phòng tại $activeHotel (btnSearch).")
                FloatingBubbleService.updateBubbleState("RUNNING", "Đang tải phòng ($activeHotel)...")
                return true
            }
        }

        // 6. Trang chủ -> bấm vào mục Đặt Khách sạn (cvHotel / vBarAddress)
        if (!job.hotelPicked && activeHotel.isNotEmpty()) {
            val openHotel = findFirst(root, VpIds.V_BAR_ADDRESS) ?: findFirst(root, VpIds.CV_HOTEL)
            if (openHotel != null && clickNodeOrParent(openHotel)) {
                emitLog("➜ Mở khung chọn khách sạn (cvHotel / vBarAddress).")
                return true
            }
        }

        return false
    }

    /**
     * Phân loại & xử lý 3 nhóm lỗi trên màn hình MyVinpearl:
     * 1. FATAL (1012, không đủ điểm, 401 hết phiên): dừng slot + báo đỏ về PC, không retry mù.
     * 2. SOLD_OUT (hết phòng / phòng vừa bị đặt): đóng popup -> nhảy sang Phòng kế tiếp (1->2->3) hoặc KS Backup.
     * 3. TRANSIENT (403, 429, 500, timeout, hệ thống bận): đóng popup -> nghỉ cooldown 2-3s -> đặt lại (tối đa 3 lần), quá 3 lần thì đổi phòng/KS Backup.
     */
    private fun handleErrorPopupIfPresent(
        root: AccessibilityNodeInfo,
        job: BookingUiJob,
        activeHotel: String
    ): Boolean {
        val screenText = collectLimitedScreenText(root).lowercase()
        if (screenText.isBlank()) return false

        val fatalKeywords = listOf(
            "1012",
            "android version not support",
            "không đủ điểm",
            "khong du diem",
            "hết điểm",
            "insufficient point",
            "phiên đăng nhập hết hạn",
            "hết phiên đăng nhập",
            "session expired",
            "error 401",
            "401 unauthorized"
        )
        val matchedFatal = fatalKeywords.firstOrNull { screenText.contains(it) }
        if (matchedFatal != null) {
            dismissPopupIfAny(root)
            emitLog("🛑 [LỖI CỨNG] Phát hiện '$matchedFatal' tại $activeHotel → Dừng slot, báo về PC!")
            FloatingBubbleService.updateBubbleState("ERROR", "Lỗi cứng: $matchedFatal", vibrate = true)
            BridgePollerService.reportBookingError(
                status = "error_fatal",
                hotel = activeHotel,
                errorType = "FATAL",
                message = "Phát hiện lỗi cứng: $matchedFatal"
            )
            pendingJob = null
            return true
        }

        val soldOutKeywords = listOf(
            "hết phòng",
            "het phong",
            "không còn phòng",
            "khong con phong",
            "phòng không khả dụng",
            "đã được đặt",
            "sold out",
            "no rooms available",
            "no room available",
            "allotment"
        )
        val matchedSoldOut = soldOutKeywords.firstOrNull { screenText.contains(it) }
        if (matchedSoldOut != null && (job.roomPicked || job.clickedNext)) {
            dismissPopupIfAny(root)
            BridgePollerService.reportBookingError(
                status = "room_sold_out",
                hotel = activeHotel,
                errorType = "SOLD_OUT",
                message = "Phòng đã hết ($matchedSoldOut) — tự đổi phòng/KS Backup"
            )
            if (job.advanceToNextRoom()) {
                val nextRoom = job.currentTargetRoom().ifEmpty { "Phòng #${job.currentRoomIdx + 1}" }
                emitLog("🔀 [$activeHotel] Phòng vừa hết ($matchedSoldOut) → tự đổi sang: $nextRoom")
                FloatingBubbleService.updateBubbleState("RUNNING", "Đổi sang $nextRoom")
                performGlobalAction(GLOBAL_ACTION_BACK)
            } else if (job.switchToNextBackupHotel()) {
                val nextH = job.currentHotel()
                emitLog("🔀 Hết toàn bộ phòng tại $activeHotel → tự nhảy sang KS Backup: $nextH")
                FloatingBubbleService.updateBubbleState("RUNNING", "Backup → $nextH")
                performGlobalAction(GLOBAL_ACTION_BACK)
            } else {
                job.resetForNextBooking()
                cooldownUntilTs = SystemClock.uptimeMillis() + 1800L
                emitLog("↻ [$activeHotel] Hết phòng & hết KS Backup — chờ 1.8s rồi quét lại.")
                performGlobalAction(GLOBAL_ACTION_BACK)
            }
            return true
        }

        val transientKeywords = listOf(
            "403",
            "429",
            "500",
            "502",
            "503",
            "504",
            "forbidden",
            "too many requests",
            "có lỗi xảy ra",
            "co loi xay ra",
            "hệ thống đang bận",
            "he thong dang ban",
            "lỗi hệ thống",
            "lỗi kết nối",
            "kết nối mạng",
            "timed out",
            "timeout",
            "something went wrong"
        )
        val matchedTransient = transientKeywords.firstOrNull { screenText.contains(it) }
        if (matchedTransient != null) {
            dismissPopupIfAny(root)
            job.transientErrorRetries++
            val waitMs = 1500L + job.transientErrorRetries * 600L
            cooldownUntilTs = SystemClock.uptimeMillis() + waitMs
            BridgePollerService.reportBookingError(
                status = "error_transient",
                hotel = activeHotel,
                errorType = "TRANSIENT",
                message = "Lỗi '$matchedTransient' (lần ${job.transientErrorRetries}/${job.maxTransientRetries})"
            )
            if (job.transientErrorRetries <= job.maxTransientRetries) {
                job.clickedNext = false
                job.clickedDone = false
                emitLog("⚠ [$activeHotel] Bắt lỗi '$matchedTransient' (${job.transientErrorRetries}/${job.maxTransientRetries}) → nghỉ ${waitMs}ms rồi đặt lại.")
                FloatingBubbleService.updateBubbleState("RUNNING", "Lỗi $matchedTransient — thử lại (${job.transientErrorRetries}/${job.maxTransientRetries})")
            } else {
                job.transientErrorRetries = 0
                if (job.advanceToNextRoom()) {
                    emitLog("🔀 Quá ${job.maxTransientRetries} lần lỗi '$matchedTransient' → đổi sang phòng kế tiếp: ${job.currentTargetRoom()}")
                    performGlobalAction(GLOBAL_ACTION_BACK)
                } else if (job.switchToNextBackupHotel()) {
                    emitLog("🔀 Quá ${job.maxTransientRetries} lần lỗi '$matchedTransient' → nhảy KS Backup: ${job.currentHotel()}")
                    performGlobalAction(GLOBAL_ACTION_BACK)
                } else {
                    job.resetForNextBooking()
                    emitLog("↻ Quá ${job.maxTransientRetries} lần lỗi '$matchedTransient' — reset thử lại từ đầu.")
                }
            }
            return true
        }

        return false
    }

    private fun dismissPopupIfAny(root: AccessibilityNodeInfo): Boolean {
        val btn = findFirst(root, VpIds.IV_CLOSE)
            ?: findByTextContains(root, "Thử lại")
            ?: findByTextContains(root, "Đồng ý")
            ?: findByTextContains(root, "Đóng")
            ?: findByTextContains(root, "OK")
        return if (btn != null) clickNodeOrParent(btn) else false
    }

    private fun collectLimitedScreenText(root: AccessibilityNodeInfo): String {
        val sb = StringBuilder()
        var visited = 0
        fun walk(n: AccessibilityNodeInfo?) {
            if (n == null || visited > 90 || sb.length > 900) return
            visited++
            n.text?.let { if (it.isNotBlank()) sb.append(it).append(' ') }
            for (i in 0 until n.childCount) {
                walk(n.getChild(i))
            }
        }
        walk(root)
        return sb.toString()
    }

    /**
     * Xử lý 3 trường hợp gói điểm trên màn chọn phòng:
     * - 0 hoặc 1 gói mặc định: giữ nguyên / tích nếu chưa tích -> trả true.
     * - Nhiều gói (20 điểm / 40 điểm): tìm đúng node có text chứa `preferredPoints` (VD "20").
     * - Nếu không khớp mức điểm ưu tiên: fallback sang gói đầu tiên nếu `allowFallbackPoints = true`.
     */
    private fun pickPointRateNode(
        rateNodes: List<AccessibilityNodeInfo>,
        preferredPoints: Int,
        allowFallbackPoints: Boolean
    ): Boolean {
        if (rateNodes.isEmpty()) return true
        if (rateNodes.size == 1) {
            val only = rateNodes[0]
            if (!only.isChecked) clickNodeOrParent(only)
            emitLog("✓ Phòng có 1 gói điểm mặc định → chọn thẳng.")
            return true
        }

        val targetStr = preferredPoints.toString()
        val matched = rateNodes.firstOrNull { node ->
            val combined = collectRowText(node)
            Regex("\\b${Regex.escape(targetStr)}\\b").containsMatchIn(combined)
        }
        if (matched != null) {
            if (!matched.isChecked) clickNodeOrParent(matched)
            emitLog("✓ Bắt đúng gói $preferredPoints điểm (${rateNodes.size} lựa chọn).")
            return true
        }

        if (allowFallbackPoints) {
            val first = rateNodes[0]
            if (!first.isChecked) clickNodeOrParent(first)
            emitLog("⚡ Không có gói ${preferredPoints}đ → fallback gói khả dụng đầu tiên.")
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
            for (i in 0 until n.childCount) {
                walk(n.getChild(i), depth + 1)
            }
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

    private fun clickNodeOrParent(node: AccessibilityNodeInfo): Boolean {
        var cur: AccessibilityNodeInfo? = node
        while (cur != null) {
            if (cur.isClickable) {
                return cur.performAction(AccessibilityNodeInfo.ACTION_CLICK)
            }
            cur = cur.parent
        }
        return false
    }

    private fun emitLog(msg: String) {
        BridgePollerService.onLogCallback?.invoke(msg)
    }
}
