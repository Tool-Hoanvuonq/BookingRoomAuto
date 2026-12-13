package com.vinpearl.pointsniper

import com.hoanvuonq.bookingmobile.otp.OtpCodeExtractor
import com.hoanvuonq.bookingmobile.otp.OtpRouter
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.time.LocalDate

class PointSniperCoreTest {

    private data class FakeNode(
        val id: String? = null,
        val text: String = "",
        val visible: Boolean = true,
        val enabled: Boolean = true,
        val clickable: Boolean = false,
        val children: MutableList<FakeNode> = mutableListOf(),
        var parent: FakeNode? = null
    ) {
        fun add(child: FakeNode): FakeNode {
            child.parent = this
            children.add(child)
            return this
        }
    }

    private val fakeTree = object : BookingRules.Tree<FakeNode> {
        override fun id(n: FakeNode) = n.id
        override fun text(n: FakeNode) = n.text
        override fun childCount(n: FakeNode) = n.children.size
        override fun child(n: FakeNode, i: Int) = n.children[i]
        override fun visible(n: FakeNode) = n.visible
    }

    @Test
    fun testRoomSelectionMatchesPointSniperRules() {
        val rooms = listOf("Deluxe Twin", "Deluxe King", "3 Bedroom Villa")
        assertEquals(0, BookingRules.selectHotelRoom(rooms, "Deluxe Twin", true))
        assertEquals(1, BookingRules.selectHotelRoom(rooms, "Deluxe King", true))
        assertEquals(0, BookingRules.selectHotelRoom(rooms, "ANY", true))
        assertEquals(0, BookingRules.selectHotelRoom(rooms, "Grand Deluxe", true))
    }

    @Test
    fun testCalendarMonthParsingAndOneNightCheckout() {
        val mar2027 = 2027 * 12 + 3 - 1
        assertEquals(mar2027, BookingRules.monthIndex("Tháng 3 - 2027"))
        assertEquals(2026 * 12 + 12 - 1, BookingRules.monthIndex("Tháng 12 - 2026"))
        assertEquals(LocalDate.of(2027, 3, 5), BookingRules.checkOut(LocalDate.of(2027, 3, 4)))
        assertEquals(LocalDate.of(2027, 3, 1), BookingRules.checkOut(LocalDate.of(2027, 2, 28)))
    }

    @Test
    fun testContractOptionLookupMatchesRealLayout() {
        val root = FakeNode(id = "root")
            .add(FakeNode(id = "net.cloudhms.booking.vinpearl:id/tvCurrentYear", text = "2027"))
            .add(
                FakeNode(id = "net.cloudhms.booking.vinpearl:id/clPaymentType", clickable = true)
                    .add(FakeNode(id = "net.cloudhms.booking.vinpearl:id/tvPaymentType", text = "VEC-15-2A"))
                    .add(FakeNode(id = "net.cloudhms.booking.vinpearl:id/tvPoint", text = "250 điểm"))
            )
        val found = BookingRules.findContract(root, fakeTree, "VEC-15-2A", 2027)
        assertNotNull("Must find VEC-15-2A contract row for 2027", found)
    }

    @Test
    fun testUiActionGateAllowsInstantClickWhenUiChangesBlocksDuplicate() {
        val gate = UiActionGate()
        assertTrue(gate.canAct("click_book", 1000L))
        gate.actionAccepted(111L, 1000L, "click_book")
        assertFalse(gate.canProcess(111L, 1050L))
        assertTrue(gate.canProcess(222L, 1050L))
        // Fast action unblocks after 180ms even if fingerprint hasn't changed
        assertFalse(gate.canAct("click_book", 1150L))
        assertTrue(gate.canAct("click_book", 1180L))
        // Scroll / network retry action keeps longer 650ms cooldown
        gate.actionAccepted(333L, 2000L, "6. Danh sách phòng: Cuộn tìm phòng")
        assertFalse(gate.canAct("6. Danh sách phòng: Cuộn tìm phòng", 2400L))
        assertTrue(gate.canAct("6. Danh sách phòng: Cuộn tìm phòng", 2650L))
    }

    @Test
    fun testBookingConfirmationClicksAlertDialogConfirmButton() {
        val conf = BookingConfirmation()
        val clicked = mutableListOf<String>()
        var nowMs = 1000L
        var stalled = false

        val ui = object : BookingConfirmation.Ui<FakeNode> {
            override fun id(n: FakeNode) = n.id
            override fun text(n: FakeNode) = n.text
            override fun childCount(n: FakeNode) = n.children.size
            override fun child(n: FakeNode, i: Int) = n.children[i]
            override fun visible(n: FakeNode) = n.visible
            override fun enabled(n: FakeNode) = n.enabled
            override fun clickable(n: FakeNode) = n.clickable
            override fun parent(n: FakeNode) = n.parent
            override fun uptimeMs() = nowMs
            override fun click(n: FakeNode): Boolean {
                clicked.add(n.text)
                return true
            }
            override fun confirmationStalled() {
                stalled = true
            }
        }

        val dialog = FakeNode(id = "dialog")
            .add(FakeNode(id = "net.cloudhms.booking.vinpearl:id/tvTitle", text = "Xác nhận thanh toán"))
            .add(FakeNode(id = "net.cloudhms.booking.vinpearl:id/btnLeft", text = "Hủy", clickable = true))
            .add(FakeNode(id = "net.cloudhms.booking.vinpearl:id/btnRight", text = "Xác nhận", clickable = true))

        conf.paymentSubmitted()
        assertTrue(conf.handle(dialog, ui))
        assertEquals(listOf("Xác nhận"), clicked)
        assertFalse(stalled)
    }

    @Test
    fun testOtpExtractorHandlesRealMyVinpearl624EmailAndIgnoresNoise() {
        val realMail = """
            Vinpearl <experience@vinpearl.com>
            Xin chào Quý khách,
            Bạn đang đặt phòng bằng điểm tại Vinpearl. vui lòng nhập mã xác thực dưới đây vào ứng dụng MyVinpearl:
            985454
            Mã có hiệu lực trong 5 phút.
            CSKH: (+84) 1900 23 23 89 (nhánh 3)
        """.trimIndent()
        assertEquals("985454", OtpCodeExtractor.extract(realMail))
        assertEquals("985454", OtpCodeExtractor.extractVinpearl(realMail))
        assertEquals("576006", OtpCodeExtractor.extractVinpearl("Mã xác thực MyVinpearl: 5 7 6 0 0 6"))
        assertEquals("482917", OtpCodeExtractor.extractVinpearl("MyVinpearl - Mã xác thực: 4.8.2.9.1.7 (hiệu lực 10 phút)"))
        assertEquals("903112", OtpCodeExtractor.extractVinpearl("Vinpearl: Your verification code is 903112. Valid for 5 minutes."))
        // Mail từ ngân hàng / Shopee phải bị extractVinpearl từ chối để không bốc nhầm
        assertNull(OtpCodeExtractor.extractVinpearl("Vietcombank: Ma OTP giao dich cua ban la 654321"))
        assertNull(OtpCodeExtractor.extractVinpearl("Shopee: Ma xac thuc 789012 co hieu luc 5 phut"))
        // Placeholder & năm & mã hex bị loại bỏ giống otp_reader.py
        assertNull(OtpCodeExtractor.extract("Mã đặt phòng 123456 đã được xác nhận"))
        assertNull(OtpCodeExtractor.extract("Màu #482917 năm 202603 đơn 9988776655"))
        assertNull(OtpCodeExtractor.extractStrict("Khuyen mai nam 2026 goi ngay 190023"))
    }

    @Test
    fun testOtpRouterGenerationRejectsStaleCodeAfterBackOrResend() {
        OtpRouter.reset()
        val gen1 = OtpRouter.startNewOtpGeneration("initial", nowWallMs = 10_000L)
        OtpRouter.remember("111222")
        assertTrue(OtpRouter.isCodeAcceptableForCurrentGen("111222", postedAtWallMs = 10_500L, expectedGeneration = gen1))

        // User backs out or requests new OTP -> gen2 starts at t=20_000L
        val gen2 = OtpRouter.startNewOtpGeneration("user_back_from_otp", nowWallMs = 20_000L)
        assertTrue(gen2 > gen1)
        // Queued stale code from gen1 must be cleared
        assertNull(OtpRouter.consumeQueued())
        // Stale code 111222 arriving late must be rejected
        assertFalse(OtpRouter.isCodeAcceptableForCurrentGen("111222", postedAtWallMs = 20_500L))
        // Old timestamp from before gen2 (15_000 < 20_000 - 2_500) must be rejected
        assertFalse(OtpRouter.isCodeAcceptableForCurrentGen("333444", postedAtWallMs = 15_000L))
        // Wrong generation tag must be rejected
        assertFalse(OtpRouter.isCodeAcceptableForCurrentGen("333444", postedAtWallMs = 20_500L, expectedGeneration = gen1))
        // Fresh code for gen2 must be accepted
        assertTrue(OtpRouter.isCodeAcceptableForCurrentGen("333444", postedAtWallMs = 20_500L, expectedGeneration = gen2))
    }

    @Test
    fun testBookingConfirmationRetriesAfter250msAndStallsAfter3() {
        val conf = BookingConfirmation()
        val clicked = mutableListOf<String>()
        var nowMs = 1000L
        var stalled = false

        val ui = object : BookingConfirmation.Ui<FakeNode> {
            override fun id(n: FakeNode) = n.id
            override fun text(n: FakeNode) = n.text
            override fun childCount(n: FakeNode) = n.children.size
            override fun child(n: FakeNode, i: Int) = n.children[i]
            override fun visible(n: FakeNode) = n.visible
            override fun enabled(n: FakeNode) = n.enabled
            override fun clickable(n: FakeNode) = n.clickable
            override fun parent(n: FakeNode) = n.parent
            override fun uptimeMs() = nowMs
            override fun click(n: FakeNode): Boolean {
                clicked.add(n.text)
                return true
            }
            override fun confirmationStalled() {
                stalled = true
            }
        }

        val dialog = FakeNode(id = "dialog")
            .add(FakeNode(id = "net.cloudhms.booking.vinpearl:id/btnRight", text = "Xác nhận", clickable = true))

        conf.paymentSubmitted()
        assertTrue(conf.handle(dialog, ui))
        assertEquals(1, clicked.size)
        // Inside 250ms cooldown -> does not click again
        nowMs = 1150L
        assertTrue(conf.handle(dialog, ui))
        assertEquals(1, clicked.size)
        // At +250ms -> clicks 2nd time
        nowMs = 1250L
        assertTrue(conf.handle(dialog, ui))
        assertEquals(2, clicked.size)
        // At +500ms -> clicks 3rd time
        nowMs = 1500L
        assertTrue(conf.handle(dialog, ui))
        assertEquals(3, clicked.size)
        // At +750ms -> stalls cleanly
        nowMs = 1750L
        assertTrue(conf.handle(dialog, ui))
        assertTrue(stalled)
    }
}

