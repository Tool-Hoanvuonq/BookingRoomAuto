package com.hoanvuonq.bookingmobile.accessibility

import android.accessibilityservice.AccessibilityService
import android.os.Bundle
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo

data class BookingUiJob(
    val lastName: String,
    val firstName: String,
    val email: String,
    val phone: String,
    val hotelName: String,
    var filledGuest: Boolean = false,
    var clickedDone: Boolean = false,
    var clickedNext: Boolean = false
)

class MyVinpearlAccessibilityService : AccessibilityService() {

    companion object {
        private const val TARGET_PKG = "net.cloudhms.booking.vinpearl"
        @Volatile var pendingJob: BookingUiJob? = null
        @Volatile var isConnected: Boolean = false
    }

    override fun onServiceConnected() {
        super.onServiceConnected()
        isConnected = true
    }

    override fun onInterrupt() {}

    override fun onDestroy() {
        isConnected = false
        super.onDestroy()
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        val job = pendingJob ?: return
        val root = rootInActiveWindow ?: return
        if (root.packageName?.toString() != TARGET_PKG) return

        // 1. Điền thông tin khách nếu đang ở màn nhập Guest Info
        if (!job.filledGuest) {
            val lnNode = findByIdSuffix(root, "tietLastName")
            val fnNode = findByIdSuffix(root, "tietFirstName")
            val mailNode = findByIdSuffix(root, "tietEmail")
            val phoneNode = findByIdSuffix(root, "tietPhone")

            if (lnNode != null && fnNode != null) {
                setNodeText(lnNode, job.lastName)
                setNodeText(fnNode, job.firstName)
                if (mailNode != null && job.email.isNotEmpty()) setNodeText(mailNode, job.email)
                if (phoneNode != null && job.phone.isNotEmpty()) setNodeText(phoneNode, job.phone)
                job.filledGuest = true
            }
        }

        // 2. Bấm nút Xong (btnDone)
        if (job.filledGuest && !job.clickedDone) {
            val btnDone = findByIdSuffix(root, "btnDone")
            if (btnDone != null && clickNodeOrParent(btnDone)) {
                job.clickedDone = true
                return
            }
        }

        // 3. Bấm nút Tiếp tục / Xác nhận (btnNext hoặc text đặt phòng)
        if (!job.clickedNext) {
            val btnNext = findByIdSuffix(root, "btnNext")
                ?: findByTextContains(root, "Tiếp tục")
                ?: findByTextContains(root, "Xác nhận đặt phòng")
            if (btnNext != null && clickNodeOrParent(btnNext)) {
                job.clickedNext = true
                // Hoàn tất luồng tự điền + bấm chốt -> xóa job chờ
                if (job.filledGuest && job.clickedDone) {
                    pendingJob = null
                }
            }
        }
    }

    private fun findByIdSuffix(root: AccessibilityNodeInfo, suffix: String): AccessibilityNodeInfo? {
        val fullId = "$TARGET_PKG:id/$suffix"
        val exact = root.findAccessibilityNodeInfosByViewId(fullId)
        if (!exact.isNullOrEmpty()) return exact[0]
        return null
    }

    private fun findByTextContains(root: AccessibilityNodeInfo, query: String): AccessibilityNodeInfo? {
        val list = root.findAccessibilityNodeInfosByText(query)
        if (!list.isNullOrEmpty()) return list[0]
        return null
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
}

