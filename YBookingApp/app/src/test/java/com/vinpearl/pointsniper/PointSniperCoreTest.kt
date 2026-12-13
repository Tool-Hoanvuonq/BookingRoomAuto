package com.vinpearl.pointsniper

import com.hoanvuonq.bookingmobile.otp.OtpCodeExtractor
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
            Xin chào Quý khách,
            Bạn đang đặt phòng bằng điểm tại Vinpearl. vui lòng nhập mã xác thực dưới đây vào ứng dụng MyVinpearl:
            985454
            Mã có hiệu lực trong 5 phút.
            CSKH: (+84) 1900 23 23 89 (nhánh 3)
        """.trimIndent()
        assertEquals("985454", OtpCodeExtractor.extract(realMail))
        assertEquals("576006", OtpCodeExtractor.extract("Mã xác thực MyVinpearl: 5 7 6 0 0 6"))
        assertNull(OtpCodeExtractor.extractStrict("Khuyen mai nam 2026 goi ngay 190023"))
    }
}

