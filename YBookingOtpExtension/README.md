# YBooking OTP Reader — Chrome / Edge Extension (Gmail & Yahoo)

Chạy trên **mọi máy Windows / macOS** (Chrome, Edge, Cốc Cốc, Brave — không cần MacBook, không cần tạo App Password Gmail).

## Cách cài đặt (30 giây)
1. Giải nén file `YBookingOtpExtension.zip` ra 1 thư mục cố định.
2. Mở Chrome / Edge → gõ vào thanh địa chỉ: `chrome://extensions/` (hoặc `edge://extensions/`).
3. Bật công tắc **Developer mode (Chế độ dành cho nhà phát triển)** ở góc trên bên phải.
4. Bấm **Load unpacked (Tải tiện ích đã giải nén)** → chọn thư mục `YBookingOtpExtension`.
5. Ghim icon **YBooking OTP Reader** lên thanh công cụ → bấm vào icon → nhập **License Key** (trùng Key trên YBooking PC & điện thoại) → bấm **Lưu & Kết nối**.

## Cách dùng (1 máy = 1 app = 1 tài khoản = 1 tab Gmail/Yahoo)
- Mở tab `https://mail.google.com` hoặc `https://mail.yahoo.com` và đăng nhập đúng email của tài khoản chủ Villa.
- Có thể mở nhiều tab hoặc nhiều Chrome Profile (mỗi Profile đăng nhập 1 Gmail riêng). Extension tự nhận diện email đang đăng nhập của từng tab để khớp đúng điện thoại đang chờ OTP.
- Khi điện thoại chạy MyVinpearl `6.2.4` tới màn **Xác thực OTP**:
  1. Điện thoại báo `waiting_otp` lên Server.
  2. Extension tự bắt tín hiệu, tự bấm Refresh tab Gmail/Yahoo đúng tài khoản, đọc mã 6 số và bắn thẳng về điện thoại.
  3. Điện thoại tự điền 6 số vào `otp_view` + bấm `Xác nhận` để chốt phòng.

