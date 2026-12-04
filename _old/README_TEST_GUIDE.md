# HƯỚNG DẪN TEST VÀ VẬN HÀNH TOOL ĐẶT PHÒNG VINPEARL & CLOUDHMS

Tài liệu này tổng hợp toàn bộ kiến trúc, cơ chế bảo mật và các bước thực nghiệm chi tiết để test hệ thống đặt phòng tự động tại nhà.

---

## 1. Cơ Chế Bảo Mật Của Gateway Vinpearl (Phân Tích Từ APK v6.2.2)

Qua giải mã chi tiết mã nguồn APK `myvinpearl_base.apk` (Package: `net.cloudhms.booking.vinpearl`):
1. **Google Play Integrity API**:
   * App sử dụng `com.google.android.play.core.integrity.StandardIntegrityManager`.
   * Class điều phối: `net.cloudhms.hmsbase.helper.PlayIntegrityHelper`.
   * Khi gọi các hành động: `ConfirmBookingViewModel.createBooking` hoặc `PaymentViewModel.createPayment`, app sẽ băm chuỗi hành động `create_booking_...` qua SHA-256 (`createActionHash`) và yêu cầu Google Play Services trên máy ký token.
   * Token này được gửi trong header **`X-Integrity-Token`**.
2. **Mã lỗi 1012 (`Android version not support`)**:
   * Khi gửi request trực tiếp từ PC/Script mà thiếu token `X-Integrity-Token` phần cứng hợp lệ, Gateway Vinpearl sẽ trả về mã `1012`.
3. **Giải pháp Hybrid (PC Tool + Redfinger/Termux Bridge)**:
   * **PC Tool**: Đảm nhận tốc độ cao nhất trong việc săn phòng, dò tìm Allotment theo chu kỳ mili-giây, đóng gói toàn bộ payload phức tạp (Chữ ký RSA 2048-bit `SignatureBtb`, thông tin `villaInfo`, `profiles`, v.v.).
   * **Bridge Server + Redfinger**: Khi gặp mã 1012, Tool trên PC tự động bắn tín hiệu qua `bridge_server.py` để Termux trên điện thoại Android chính hãng / máy ảo Redfinger tự động kích hoạt ký duyệt trên app MyVinpearl, bypass hoàn toàn chốt chặn 1012 mà không sợ bị khoá acc.
   * **Bước 2 (Thanh toán điểm)**: Sau khi đơn tạo thành công, PC Tool lập tức gọi endpoint `create-payment` cổng `villaPoint` để chốt đơn.

---

## 2. Chuẩn Bị Môi Trường Tại Nhà

### Yêu cầu:
* Python 3.10 trở lên.
* Cài đặt các thư viện phụ thuộc:
```bash
pip install requests cryptography pycryptodome flask python-dotenv
```

---

## 3. Quy Trình 3 Bước Để Test Đặt Phòng

### Bước 1: Khởi động Bridge Server (Cầu nối Ký Duyệt)
Mở một cửa sổ Terminal/CMD và chạy:
```bash
python bridge_server.py
```
* Server chạy tại cổng `http://127.0.0.1:8765`.
* Bridge Server có nhiệm vụ nhận lệnh từ Tool và chuyển tiếp cho điện thoại/Redfinger.

### Bước 2: Kết nối Termux trên Điện thoại Android / Redfinger
1. Mở app **MyVinpearl** trên điện thoại/Redfinger, đăng nhập sẵn tài khoản.
2. Mở ứng dụng **Termux**, chạy lệnh kết nối tới Bridge Server:
```bash
curl -s http://<IP_MAY_TINH>:8765/setup.sh | bash
```
*(Hoặc chạy trực tiếp file worker: `python termux_worker.py`)*
3. Giữ màn hình điện thoại ở trạng thái sẵn sàng để nhận lệnh ký tự động.

### Bước 3: Chạy Tool Đặt Phòng

#### Cách A: Chạy giao diện đồ họa đầy đủ (GUI)
```bash
python custom_booking_tool/main.py
```
* Giao diện cho phép chọn khách sạn, ngày đi/về, số lượng phòng, xem log săn phòng thời gian thực và quản lý tài khoản.

#### Cách B: Chạy kiểm tra tức thì (Test đặt phòng 1-Click không cần chờ quét)
Chạy lệnh Python một dòng để test Gateway và chốt chặn bảo mật ngay lập tức:
```bash
python -c "import sys; sys.path.insert(0, 'custom_booking_tool'); from client import VinpearlAPIClient; from engine import BookingHunterEngine; c = VinpearlAPIClient(); eng = BookingHunterEngine(c); success, res = eng.test_booking_now(); print('Ket qua:', success, res)"
```

---

## 4. Cấu Hình Tài Khoản & Thông Số Đặt Phòng

* **Thông tin đăng nhập & Cấu hình mặc định**: Chỉnh sửa tại file `custom_booking_tool/config.py` hoặc tạo file `.env`:
  * `VINPEARL_USERNAME`: Email tài khoản Vinpearl.
  * `HOTEL_CODE`: Mã khách sạn (ví dụ: `VPRSLNT`, `VPRSHL`, ...).
  * `ARRIVAL_DATE` / `DEPARTURE_DATE`: Ngày nhận/trả phòng (ví dụ: `2026-02-09` -> `2026-02-10`).
  * `AUTO_BOOK_ON_FOUND`: Đặt là `true` để tự động đặt ngay khi có phòng trống.
* **Token phiên làm việc**: Được lưu tự động tại `custom_booking_tool/data/session_tokens.json`.

---

## 5. Về File Keybox XML (evokerrkey41.xml)

* File `evokerrkey41.xml` là chứng chỉ cấp phát động chuẩn **ECDSA Key Attestation**.
* **Thời hạn hiệu lực**: Đến ngày **30/10/2026**.
* **Trạng thái**: Chưa bị Google thu hồi (chưa có trong `android.googleapis.com/attestation/status`).
* **Cách dùng**: Dành cho thiết bị Android đã Root cài module **TrickyStore** hoặc **PlayIntegrityFix** để giả lập chứng thực phần cứng TEE vượt Play Integrity trực tiếp trên app.
