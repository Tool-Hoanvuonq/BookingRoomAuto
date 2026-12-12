HƯỚNG DẪN - otp_reader.py (đọc OTP Vinpearl bằng IMAP + App Password)
=====================================================================

TRẢ LỜI NGẮN CHO CÂU HỎI "tool tao code bằng Python thì cần gì?":
  Chỉ cần 1 file otp_reader.py. KHÔNG cần extension, KHÔNG cần server Node,
  KHÔNG cần Vercel, KHÔNG cần OAuth/client_id. Python có imaplib trong stdlib.

  Tool Python -> imap.gmail.com / imap.mail.yahoo.com (993 SSL) -> đọc mail OTP -> trả mã 6 số.

  Cần đúng 2 thứ: EMAIL + APP PASSWORD (16 ký tự).


1. LẤY APP PASSWORD
-------------------
GMAIL (bắt buộc phải có 2 bước trước):
  1) myaccount.google.com/security -> bật "Xác minh 2 bước" (2-Step Verification).
     Không bật 2FA thì Google KHÔNG cho tạo App Password.
  2) Vào myaccount.google.com/apppasswords -> đặt tên "YBooking" -> Create.
  3) Nhận 16 ký tự dạng "abcd efgh ijkl mnop". Có thể bỏ trống khoảng, code tự bỏ.
  Lưu ý: tài khoản Google Workspace có thể bị admin chặn App Password -> sẽ báo AUTH_FAILED.

YAHOO:
  1) mail.yahoo.com -> Account Info -> Account Security -> "Generate app password"
  2) Nhận 16 ký tự. Dùng cho IMAP.
  Lưu ý: lần đăng nhập IMAP đầu tiên Yahoo hay gửi mail "Unusual sign-in activity"
  -> phải mở mail đó xác nhận, không thì app password bị vô hiệu.


2. CHẠY THỬ BẰNG DÒNG LỆNH
--------------------------
  python otp_reader.py --email letrananhthu7832580@gmail.com --pass "abcd efgh ijkl mnop"

  Ra:  OTP: 985454  (folder=INBOX, 32s trước, 480ms)

Tuỳ chọn:
  --max-age 10        cửa sổ mail tối đa (phút), mặc định 10
  --since 1797077000  chỉ nhận mail tới sau mốc epoch giây này (dùng trong luồng booking)
  --wait 180          chờ tối đa 180s cho tới khi có OTP (poll 6s/lần, giữ 1 kết nối)
  --json              in JSON đầy đủ
  --folders "INBOX,Bulk Mail"   ép danh sách folder
  --allow-unbranded   cho phép lấy cả mail không phải Vinpearl (mặc định TẮT)
  --selftest          chạy 8 test parse offline
  --serve --listen-port 8787    dựng HTTP server (tuỳ chọn, khi app Android cần gọi qua mạng)


3. DÙNG TRONG TOOL PYTHON (cách khuyên dùng)
--------------------------------------------
  from otp_reader import MailOtpReader
  import time

  r = MailOtpReader("letrananhthu7832580@gmail.com", "abcd efgh ijkl mnop", max_age_min=10)

  t0 = time.time()              # GHI MỐC TRƯỚC KHI bấm "Gửi OTP" trên app
  ... bấm gửi OTP ...
  res = r.wait_for_new(since_ts=t0, timeout_s=180)
  if res["ok"]:
      otp_view.setText(res["otp"])      # 985454
  else:
      print(res["error"])               # TIMEOUT / AUTH_FAILED / NO_MAIL ...
  r.close()

quan trọng: truyền since_ts = thời điểm trước khi bấm gửi OTP.
 Như vậy dù hộp thư còn mail OTP của đơn trước, nó cũng không bốc nhầm mã cũ.


4. MÃ LỖI
---------
  AUTH_FAILED     sai app password / chưa bật 2FA / admin Workspace chặn / IP lạ
  IMAP_DISABLED   Gmail chưa bật IMAP
  NO_MAIL         không có mail Vinpearl trong cửa sổ thời gian
  AGE_TOO_OLD     có mail Vinpearl nhưng cũ hơn max_age
  TIMEOUT         (wait_for_new) hết giờ chờ
  NETWORK_ERROR   không nối được imap server (mạng / firewall / port 993)


5. VÌ SAO KHÔNG BỐC NHẦM OTP
---------------------------
  - Lọc theo thương hiệu: mail phải chứa vinpearl / myvinpearl / cloudhms / vinwonders
    VÀ có chủ đề OTP (mã xác thực, xác thực, otp, verification...).
    -> OTP ngân hàng, Shopee, Google... bị bỏ qua.
  - Tuổi mail tính bằng timestamp tuyệt đối (Date/INTERNALDATE), KHÔNG so phút đồng hồ.
  - Mã đã dùng được nhớ 6 giờ trong ~/.ybooking_otp_used.json -> đơn sau không nhận lại mã cũ.
  - Gộp mã bị tách: "5 7 6 0 0 6", "4.8.2.9.1.7", tab, &nbsp; -> đều ra 576006 / 482917.
  - Bỏ qua năm 19xx/20xx, chuỗi số dài, 123456 template, mã màu hex #123456.
  - Yahoo: quét cả INBOX + Bulk Mail + Spam (Yahoo hay đẩy mail lạ vào Bulk Mail).
  - Đọc được cả text/plain, text/html, base64, quoted-printable, UTF-8, cp1258.


6. CHẠY HTTP SERVER (CHỈ KHI CẦN)
---------------------------------
Nếu tool Python của bro và app Android chạy khác máy, muốn app gọi qua mạng:

  python otp_reader.py --serve --listen 0.0.0.0 --listen-port 8787

  GET  /health
  POST /api/ext/otp_imap
       {"email":"...", "app_password":"...", "max_age_min":10,
        "not_before":1797077000, "wait":true, "timeout_s":180}
       -> {"ok":true,"otp":"985454","age_s":2,"folder":"INBOX",...}

Đây là server HTTP nội bộ, không phải IMAP server. Nó không nhận mail,
không lưu mail; chỉ login IMAP rồi trả mã. App password nằm trên máy bro.


7. GIỚI HẠN THẬT
----------------
  - Mỗi lần đọc = 1 lần login IMAP. Đừng poll dày hơn 5-8 giây/lần, Gmail dễ chặn tạm.
  - Máy sleep / mất mạng = không đọc được OTP. Chạy 24/7 thì tắt sleep, cắm sạc.
  - OTP Vinpearl có hiệu lực ~5 phút; mail tới chậm vài giây tới vài chục giây là bình thường.
  - File test_otp_reader.py chạy: python3 test_otp_reader.py (24 test, dùng IMAP giả, không cần mạng).
  - Code không chứa key, không gọi dịch vụ ngoài, không gửi mail đi đâu.

  Yêu cầu: Python 3.8+ (đã test trên 3.12), không cần pip install gì.
