package com.hoanvuonq.bookingmobile.otp

/**
 * OtpCodeExtractor — bóc mã OTP 6 số từ MỌI nguồn text: notification Gmail/Outlook/Yahoo/SMS,
 * nội dung tin nhắn, hay 1 chuỗi bất kỳ tool đẩy từ PC xuống.
 *
 * Quy tắc (theo thứ tự ưu tiên, giống cách app cũ đọc màn hình):
 *  1. Gộp mã bị bẻ khoảng trắng / dấu chấm: "5 7 6 0 0 6", "576 006", "57.60.06" -> "576006"
 *  2. Ưu tiên mã nằm ngay cạnh từ khoá: "mã xác thực", "mã OTP", "verification code", "MyVinpearl"...
 *  3. Fallback: lấy 6 số đứng riêng đầu tiên, bỏ số hotline 1900xxxx và năm 2024..2030
 */
object OtpCodeExtractor {

    /**
     * Gộp các nhóm số bị ngăn bởi khoảng trắng / dấu chấm / gạch:
     * "883 421" -> "883421", "5 7 6 0 0 6" -> "576006", "57.60.06" -> "576006".
     * Chỉ gộp khi 2 bên đều là chữ số và dấu ngăn <= 2 ký tự (không phá "2027-01-13" thành mã giả).
     */
    private val DIGIT_JOINER = Regex("(?<=\\d)[\\s.\\u00A0\\t\\-]{1,2}(?=\\d)")

    private val ANCHORED_6_DIGITS = Regex(
        "(?:mã\\s*xác\\s*thực|ma\\s*xac\\s*thuc|mã\\s*otp|ma\\s*otp|otp|verification\\s*code|" +
            "security\\s*code|one[\\s-]*time\\s*code|myvinpearl|vinpearl)[^\\d]{0,80}(\\d{6})(?!\\d)",
        RegexOption.IGNORE_CASE
    )

    private val PLAIN_6_DIGITS = Regex("(?<!\\d)(\\d{6})(?!\\d)")

    private val EMAIL = Regex("[A-Za-z0-9*._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}")

    private val STRONG_ANCHORS = listOf(
        "mã xác thực", "ma xac thuc", "mã otp", "ma otp", "otp",
        "verification code", "security code", "one-time", "one time code",
        "myvinpearl", "vinpearl", "xác thực tài khoản", "xac thuc tai khoan",
        "đặt phòng bằng điểm", "dat phong bang diem", "verify account"
    )

    private val NOISE_PREFIX = listOf("1900", "1800")

    private val YEAR_PREFIX = listOf("2024", "2025", "2026", "2027", "2028", "2029", "2030")

    fun looksLikeOtpContext(fullText: String): Boolean {
        if (fullText.isBlank()) return false
        val low = fullText.lowercase()
        return STRONG_ANCHORS.any { low.contains(it) }
    }

    fun extract(fullText: String?): String? {
        if (fullText.isNullOrBlank()) return null

        // 1) gộp mã bị bẻ khoảng trắng / dấu chấm
        val normalized = DIGIT_JOINER.replace(fullText, "")

        // 2) mã nằm cạnh từ khoá
        ANCHORED_6_DIGITS.find(normalized)?.let { return it.groupValues[1] }

        // 3) fallback: 6 số đứng riêng, bỏ hotline / năm
        for (m in PLAIN_6_DIGITS.findAll(normalized)) {
            val cand = m.groupValues[1]
            if (NOISE_PREFIX.any { cand.startsWith(it) }) continue
            if (YEAR_PREFIX.any { cand.startsWith(it) }) continue
            return cand
        }
        return null
    }

    /** Chỉ nhận khi text có ngữ cảnh OTP rõ ràng — dùng cho nguồn "lạ" (app khác, SMS lạ). */
    fun extractStrict(fullText: String?): String? {
        if (fullText.isNullOrBlank()) return null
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
