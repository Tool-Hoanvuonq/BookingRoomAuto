package com.hoanvuonq.bookingmobile.otp

import java.text.Normalizer

/**
 * OtpCodeExtractor — đồng bộ 100% logic trích mã OTP 6 số của IMAP (YBooking/core/otp_reader.py)
 * sang Android Notification / SMS / PC push.
 *
 * Thứ tự ưu tiên:
 *  1. Chuẩn hoá text: NFC, xoá zero-width, xoá mã màu #RRGGBB, gộp số bị tách ("5 7 6 0 0 6" -> "576006").
 *  2. Khớp 6 mẫu strict bám đúng mail thật MyVinpearl 6.2.4 (VN + EN, cả neo trước lẫn neo sau "hiệu lực / phút").
 *  3. Fallback: 6 số đứng riêng đầu tiên, lọc bỏ năm 19xx/20xx, hotline 1900/1800, placeholder 000000/111111/123456.
 *  4. Lọc thương hiệu Vinpearl (isVinpearlText = BRAND_KEYS && TOPIC_KEYS) để tránh bốc nhầm OTP ngân hàng/Shopee.
 */
object OtpCodeExtractor {

    private val BRAND_KEYS = listOf(
        "experience@vinpearl.com",
        "vinpearl",
        "myvinpearl",
        "cloudhms",
        "vinholidays",
        "vinwonders"
    )

    private val TOPIC_KEYS = listOf(
        "xác thực", "xac thuc", "xác nhận", "xac nhan",
        "mã otp", "ma otp", "mã xác thực", "ma xac thuc", "mã xác nhận", "ma xac nhan",
        "verification", "verify", "otp", "code",
        "đặt phòng bằng điểm", "dat phong bang diem",
        "one-time password", "one-time", "one time code", "security code"
    )

    private val HEX_COLOR = Regex("#[0-9a-fA-F]{6}\\b")
    private val DIGIT_JOINER = Regex("(?<=\\d)[ \\t.\\-–—•·|\\u00A0](?=\\d)")
    private val PLAIN_6_DIGITS = Regex("(?<!\\d)(\\d{6})(?!\\d)")
    private val YEAR_6 = Regex("^(?:19|20)\\d{4}$")
    private val EMAIL = Regex("[A-Za-z0-9*._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}")

    private val NOISE_PREFIX = listOf("1900", "1800")
    private val PLACEHOLDERS = setOf("000000", "111111", "123456")

    /**
     * 6 mẫu strict giống hệt _STRICT_PATTERNS trong YBooking/core/otp_reader.py:
     * bám sát mail thật MyVinpearl 6.2.4 (VN + EN).
     */
    private val STRICT_PATTERNS = listOf(
        Regex("ứng\\s*dụng\\s*my\\s*vinpearl\\D{0,25}?(?<!\\d)(\\d{6})(?!\\d)", RegexOption.IGNORE_CASE),
        Regex("in\\s+the\\s+my\\s*vinpearl\\s+app\\D{0,25}?(?<!\\d)(\\d{6})(?!\\d)", RegexOption.IGNORE_CASE),
        Regex("vào\\s*ứng\\s*dụng\\D{0,25}?(?<!\\d)(\\d{6})(?!\\d)", RegexOption.IGNORE_CASE),
        Regex("(?<!\\d)(\\d{6})(?!\\d)\\D{0,45}?(?:mã\\s*có\\s*hiệu\\s*lực|this\\s+code\\s+is\\s+valid\\s+for)", RegexOption.IGNORE_CASE),
        Regex(
            "(?:mã\\s*xác\\s*thực|ma\\s*xac\\s*thuc|mã\\s*xác\\s*nhận|ma\\s*xac\\s*nhan|" +
                "verification\\s*code|security\\s*code|one[\\s-]*time\\s*(?:password|code)|" +
                "otp(?:\\s*code)?)\\D{0,70}?(?<!\\d)(\\d{6})(?!\\d)",
            RegexOption.IGNORE_CASE
        ),
        Regex("(?<!\\d)(\\d{6})(?!\\d)\\D{0,50}?(?:hiệu\\s*lực|valid\\s*for|expires?\\s*in|phút|minutes)", RegexOption.IGNORE_CASE)
    )

    fun normalize(text: String?): String {
        if (text.isNullOrBlank()) return ""
        var s = Normalizer.normalize(text, Normalizer.Form.NFC)
        s = s.replace("\u200b", "")
            .replace("\u200c", "")
            .replace("\u200d", "")
            .replace("\ufeff", "")
            .replace("\u00a0", " ")
            .replace("\u202f", " ")
        s = HEX_COLOR.replace(s, " ")
        // Lặp 3 lần để gộp sạch "5 7 6 . 0 0 6" hoặc "576 - 006"
        repeat(3) {
            s = DIGIT_JOINER.replace(s, "")
        }
        return s
    }

    fun isValidCode(code: String?): Boolean {
        if (code == null || code.length != 6 || !code.all { it.isDigit() }) return false
        if (code in PLACEHOLDERS) return false
        if (NOISE_PREFIX.any { code.startsWith(it) }) return false
        // Loại ngày dạng YYYYMM (202401..203012) hoặc năm 19xx/20xx bị ghép
        if (YEAR_6.matches(code)) {
            val year = code.substring(0, 4).toIntOrNull() ?: 0
            if (year in 2020..2035) return false
        }
        return true
    }

    /** Khớp chuẩn Vinpearl/CloudHMS (BRAND + TOPIC) — giống is_vinpearl_text() của IMAP. */
    fun isVinpearlText(fullText: String?): Boolean {
        if (fullText.isNullOrBlank()) return false
        val low = Normalizer.normalize(fullText, Normalizer.Form.NFC).lowercase()
        val hasBrand = BRAND_KEYS.any { low.contains(it) }
        val hasTopic = TOPIC_KEYS.any { low.contains(it) }
        return hasBrand && hasTopic
    }

    /** Có ngữ cảnh OTP nói chung (dùng cho Test OTP hoặc nguồn không rõ brand). */
    fun looksLikeOtpContext(fullText: String?): Boolean {
        if (fullText.isNullOrBlank()) return false
        val low = Normalizer.normalize(fullText, Normalizer.Form.NFC).lowercase()
        return BRAND_KEYS.any { low.contains(it) } || TOPIC_KEYS.any { low.contains(it) }
    }

    fun extractCandidates(fullText: String?): List<String> {
        val s = normalize(fullText)
        if (s.isEmpty()) return emptyList()
        val out = ArrayList<String>(4)
        for (pat in STRICT_PATTERNS) {
            for (m in pat.findAll(s)) {
                val code = m.groupValues[1]
                if (isValidCode(code) && code !in out) {
                    out.add(code)
                }
            }
        }
        for (m in PLAIN_6_DIGITS.findAll(s)) {
            val code = m.groupValues[1]
            if (isValidCode(code) && code !in out) {
                out.add(code)
            }
        }
        return out
    }

    fun extract(fullText: String?): String? {
        return extractCandidates(fullText).firstOrNull()
    }

    /** Chỉ nhận khi đúng mail/SMS của Vinpearl/CloudHMS (BRAND + TOPIC) — tránh bốc nhầm OTP ngân hàng/Shopee. */
    fun extractVinpearl(fullText: String?): String? {
        if (!isVinpearlText(fullText)) return null
        return extract(fullText)
    }

    /** Chỉ nhận khi text có ngữ cảnh OTP rõ ràng — dùng cho nguồn phụ / Test OTP. */
    fun extractStrict(fullText: String?): String? {
        if (!looksLikeOtpContext(fullText)) return null
        return extract(fullText)
    }

    fun maskEmail(fullText: String?): String {
        if (fullText.isNullOrBlank()) return ""
        val found = EMAIL.find(fullText)?.value ?: return ""
        val at = found.indexOf('@')
        if (at <= 1) return found
        val name = found.substring(0, at)
        val domain = found.substring(at)
        val keep = if (name.length >= 3) name.substring(0, 2) else name.substring(0, 1)
        return keep + "***" + domain
    }
}
