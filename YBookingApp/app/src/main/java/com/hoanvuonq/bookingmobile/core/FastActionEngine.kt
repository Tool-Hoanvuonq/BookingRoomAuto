package com.hoanvuonq.bookingmobile.core

import android.accessibilityservice.AccessibilityService
import android.accessibilityservice.GestureDescription
import android.content.ClipData
import android.content.ClipboardManager
import android.graphics.Path
import android.graphics.Rect
import android.os.Bundle
import android.os.SystemClock
import android.view.accessibility.AccessibilityNodeInfo

/**
 * FastActionEngine — "cỗ máy bấm" port 1:1 từ app cũ (Vinpearl Point Sniper).
 *
 * Vì sao app cũ bấm nhanh:
 *  - Bấm node: nếu node không clickable -> leo parent -> nếu vẫn fail thì TAP THEO TOẠ ĐỘ
 *    (gesture 10ms). Nhờ vậy không bao giờ "bấm trượt trong im lặng rồi đứng chờ".
 *  - Gate theo UI fingerprint: UI vừa đổi thì được bấm tiếp NGAY (0ms), chỉ khi UI chưa đổi
 *    mới phải chờ -> không double-click mà vẫn không bị "khựng".
 *  - setText bằng ACTION_SET_TEXT, không ăn thì fallback Clipboard + ACTION_PASTE (PinView OTP).
 *
 * Toàn bộ hàm ở đây KHÔNG giữ state theo cửa sổ, chỉ giữ 1 gate cuối cùng -> rất nhẹ.
 */
object FastActionEngine {

    /** Cùng 1 hành động + UI chưa đổi -> chờ 1000ms (giống UiActionGate của app cũ, chống bấm đúp). */
    private const val SAME_ACTION_SAME_UI_MS = 1000L

    /** Cùng 1 hành động nhưng UI đã đổi -> chỉ chờ 60ms (đây là chỗ tạo ra tốc độ). */
    private const val SAME_ACTION_UI_CHANGED_MS = 60L

    private const val MAX_CLICK_PARENT_LEVELS = 6

    private var lastKey: String = ""
    private var lastAt: Long = 0L
    private var lastFingerprint: Long = 0L

    // ------------------------------------------------------------------ gate

    @Synchronized
    fun canAct(key: String, fingerprint: Long = 0L): Boolean {
        if (key.isEmpty()) return true
        if (key != lastKey) return true
        val now = SystemClock.uptimeMillis()
        val wait = if (fingerprint != 0L && fingerprint != lastFingerprint) {
            SAME_ACTION_UI_CHANGED_MS
        } else {
            SAME_ACTION_SAME_UI_MS
        }
        return now - lastAt >= wait
    }

    @Synchronized
    fun accept(key: String, fingerprint: Long = 0L) {
        if (key.isEmpty()) return
        lastKey = key
        lastAt = SystemClock.uptimeMillis()
        lastFingerprint = fingerprint
    }

    @Synchronized
    fun reset() {
        lastKey = ""
        lastAt = 0L
        lastFingerprint = 0L
    }

    /** Gate dùng riêng cho OTP (mã mới về phải bấm được ngay, không bị gate cũ chặn). */
    @Synchronized
    fun forceAccept(key: String) {
        lastKey = key
        lastAt = 0L
        lastFingerprint = 0L
    }

    // ------------------------------------------------------------------ tap

    /** Tap 1 điểm 10ms — y như tapAt() của app cũ. */
    fun tapAt(svc: AccessibilityService, x: Int, y: Int): Boolean {
        return try {
            val path = Path().apply { moveTo(x.toFloat(), y.toFloat()) }
            val stroke = GestureDescription.StrokeDescription(path, 0L, 10L)
            svc.dispatchGesture(GestureDescription.Builder().addStroke(stroke).build(), null, null)
        } catch (t: Throwable) {
            false
        }
    }

    /** Tap giữa node (kể cả node không clickable / nằm trong WebView). */
    fun tapCenter(svc: AccessibilityService, node: AccessibilityNodeInfo?): Boolean {
        if (node == null) return false
        return try {
            val r = Rect()
            node.getBoundsInScreen(r)
            if (r.isEmpty || r.width() <= 0 || r.height() <= 0) return false
            tapAt(svc, r.centerX(), r.centerY())
        } catch (t: Throwable) {
            false
        }
    }

    fun swipe(svc: AccessibilityService, x: Int, fromY: Int, toY: Int, durationMs: Long = 80L): Boolean {
        return try {
            val path = Path().apply {
                moveTo(x.toFloat(), fromY.toFloat())
                lineTo(x.toFloat(), toY.toFloat())
            }
            val stroke = GestureDescription.StrokeDescription(path, 0L, durationMs)
            svc.dispatchGesture(GestureDescription.Builder().addStroke(stroke).build(), null, null)
        } catch (t: Throwable) {
            false
        }
    }

    // ---------------------------------------------------------------- click

    /**
     * Click "chuẩn app cũ": node -> parent clickable -> toạ độ.
     * @param key khoá gate (thường là "id|text"), rỗng = không gate.
     */
    fun click(
        svc: AccessibilityService,
        node: AccessibilityNodeInfo?,
        key: String = "",
        fingerprint: Long = 0L
    ): Boolean {
        if (node == null) return false
        if (!canAct(key, fingerprint)) return false

        var cur: AccessibilityNodeInfo? = node
        var level = 0
        while (cur != null && level <= MAX_CLICK_PARENT_LEVELS) {
            if (cur.isClickable && cur.isEnabled) {
                if (cur.performAction(AccessibilityNodeInfo.ACTION_CLICK)) {
                    accept(key, fingerprint)
                    return true
                }
                break
            }
            cur = cur.parent
            level++
        }

        // Fallback quan trọng nhất: bấm bằng toạ độ (app cũ có, bản mới thiếu -> đây là lý do "khựng").
        val ok = tapCenter(svc, node)
        if (ok) accept(key, fingerprint)
        return ok
    }

    /** Click chỉ bằng toạ độ, dùng khi node là null nhưng biết vùng bấm. */
    fun clickRect(svc: AccessibilityService, rect: Rect, key: String = ""): Boolean {
        if (rect.isEmpty) return false
        if (!canAct(key)) return false
        val ok = tapAt(svc, rect.centerX(), rect.centerY())
        if (ok) accept(key)
        return ok
    }

    // --------------------------------------------------------------- setText

    /** Gõ text: ACTION_SET_TEXT trước, không ăn thì Clipboard + ACTION_PASTE. */
    fun setText(
        node: AccessibilityNodeInfo?,
        text: String,
        clipboard: ClipboardManager? = null,
        allowPasteFallback: Boolean = true
    ): Boolean {
        if (node == null) return false
        return try {
            node.performAction(AccessibilityNodeInfo.ACTION_FOCUS)
            val args = Bundle().apply {
                putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, text)
            }
            if (node.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, args)) return true
            if (!allowPasteFallback || clipboard == null) return false
            clipboard.setPrimaryClip(ClipData.newPlainText("text", text))
            node.performAction(AccessibilityNodeInfo.ACTION_FOCUS)
            node.performAction(AccessibilityNodeInfo.ACTION_PASTE)
        } catch (t: Throwable) {
            false
        }
    }

    /** Đọc các chữ số đang có trong 1 node (dùng để verify OTP đã vào ô chưa). */
    fun readDigits(node: AccessibilityNodeInfo?): String {
        if (node == null) return ""
        val direct = node.text?.toString()?.filter { it.isDigit() }.orEmpty()
        if (direct.isNotEmpty()) return direct
        // PinView nhiều ô: gom text của các con
        val sb = StringBuilder()
        try {
            val stack = ArrayDeque<AccessibilityNodeInfo>()
            stack.addLast(node)
            var guard = 0
            while (stack.isNotEmpty() && guard < 40) {
                guard++
                val n = stack.removeLast()
                n.text?.toString()?.forEach { ch -> if (ch.isDigit()) sb.append(ch) }
                for (i in 0 until n.childCount) {
                    n.getChild(i)?.let { stack.addLast(it) }
                }
            }
        } catch (t: Throwable) {
            // bỏ qua
        }
        return sb.toString()
    }

    // ----------------------------------------------------------- fingerprint

    /**
     * Fingerprint nhẹ: chỉ quét tối đa [maxNodes] node / [maxDepth] tầng.
     * Bản cũ quét cả cây nên mất 100-300ms -> bản này < 5ms, vẫn đủ để biết "UI đã đổi".
     */
    fun fingerprint(root: AccessibilityNodeInfo?, maxDepth: Int = 6, maxNodes: Int = 60): Long {
        if (root == null) return 0L
        var h = 527L
        var visited = 0
        try {
            val stack = ArrayDeque<Pair<AccessibilityNodeInfo, Int>>()
            stack.addLast(root to 0)
            while (stack.isNotEmpty() && visited < maxNodes) {
                val (n, d) = stack.removeLast()
                visited++
                h = h * 31 + (n.viewIdResourceName?.hashCode() ?: 0)
                h = h * 31 + (n.text?.toString()?.hashCode() ?: 0)
                h = h * 31 + (n.contentDescription?.toString()?.hashCode() ?: 0)
                h = h * 31 + if (n.isChecked) 1 else 0
                h = h * 31 + if (n.isEnabled) 1 else 0
                if (d < maxDepth) {
                    for (i in 0 until n.childCount) {
                        n.getChild(i)?.let { stack.addLast(it to d + 1) }
                    }
                }
            }
        } catch (t: Throwable) {
            return h
        }
        return h
    }
}
