# TÀI LIỆU BÀN GIAO KỸ THUẬT & HƯỚNG DẪN TIẾP TỤC DỰ ÁN
**Dự án:** Tool Auto Booking Vinpearl / CloudHMS (Hạn mức Chủ Villa 2026)  
**Tác giả:** Hoanvuonq  
**Ngày cập nhật:** 10/10/2026  
**Thư mục làm việc:** `c:\Tool\BookingTour\custom_booking_tool`  
**Lệnh khởi chạy ứng dụng:** `python run.py` (từ thư mục gốc `c:\Tool\BookingTour`)

---

## 1. TỔNG QUAN KIẾN TRÚC DỰ ÁN

Hệ thống được xây dựng bằng **Python 3.13**, sử dụng mô hình đa luồng hiệu năng cao kết hợp giao diện **CustomTkinter (Slate Pro Dark UI)**:
* `custom_booking_tool/api/`:
  * `auth_service.py`: Xử lý đăng nhập Vinpearl Identity, lưu và phục hồi Token.
  * `search_service.py`: Quét kiểm tra phòng trống qua CloudHMS API.
  * `booking_service.py`: Đóng gói payload và gửi lệnh tạo đơn đặt phòng + thanh toán điểm villa.
  * `captcha_service.py`: Giải reCAPTCHA Enterprise tự động qua API AntiCaptcha.top.
  * `client.py`: Quản lý HTTP Session, connection pooling và headers xác thực.
* `custom_booking_tool/core/`:
  * `hunter_engine.py`: Động cơ quét 25 luồng song song, chu kỳ 0.01s, tự động tạm dừng khi giải Captcha/đặt phòng.
  * `device.py`: Quản lý thông số phần cứng, Hardware ID, profiles thiết bị (Android/iOS).
  * `config.py`: Quản lý cấu hình toàn cục.
* `custom_booking_tool/ui/`:
  * `app_window.py`: Cửa sổ trung tâm Slate Pro (HUD 6 thẻ metrics, Logs live, Quản lý tài khoản, Cài đặt).

---

## 2. CÁC HẠNG MỤC ĐÃ HOÀN THÀNH 100% & ĐANG CHẠY CỰC KỲ ỔN ĐỊNH

### ✅ 2.1. Đăng nhập & Quản lý phiên làm việc (Login & Session)
* **API:** `https://booking-identity-api.vinpearl.com/api/frontend/externallogin/login`
* **Cơ chế:** Tự động lấy bộ đôi Token (`accessToken` + `vin3sToken`) và tự động gọi API `fetch_villa_owner_profiles` để bốc `villaOwnerId` hạn mức năm 2026.
* **Auto-Restore:** Tự động lưu và tải lại tại `custom_booking_tool/data/session_tokens.json`. Mở tool lên là sẵn sàng ngay không cần gõ lại pass.
* Tài khoản mẫu hiện tại đã lưu trong `accounts.json`: `Yen64dhhp@yahoo.com.vn` / `Chiyen64@`.

### ✅ 2.2. Động cơ săn phòng siêu tốc (HunterEngine)
* **API:** `https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/get-multiple-room-availability-with-paging-new`
* Chạy **25 worker song song**, chu kỳ 0.01s.
* Tự động đồng bộ thời gian thực chuẩn miligiây qua **NetClock** (sai số < 0.5s với máy chủ Vinpearl).
* **Tối ưu log:** Đã tắt spam log tìm phòng vô nghĩa, chỉ hiển thị báo cáo tóm tắt hoặc khi phát hiện có phòng trống.

### ✅ 2.3. Giải reCAPTCHA Enterprise siêu tốc (CaptchaService)
* **Dịch vụ:** Tích hợp trực tiếp **AntiCaptcha.top**.
* **Sitekey:** `6Ld_e7AqAAAAAEe_R0-K6G06b8n3E1y4qf8Uu58s`
* **Hiệu năng:** Tốc độ giải cực nhanh, chỉ **2 – 3 giây** cho mỗi mã.
* **Tự động đính kèm:** Token giải xong được gắn chuẩn xác vào trường `"CaptchaToken"` trong payload đặt phòng.

### ✅ 2.4. Cơ chế chống nghẽn & chống lãng phí Captcha (Smart Pause)
* Đã tích hợp cờ `worker.is_busy`: Khi phát hiện phòng và chuẩn bị gọi Captcha / gửi lệnh đặt phòng, toàn bộ **25 luồng quét tự động tạm dừng (pause 0.3s)** để nhường trọn băng thông cho request đặt phòng, không gửi request dư thừa gây tốn tiền giải Captcha.

### ✅ 2.5. Giao diện người dùng cao cấp (Slate Pro UI)
* HUD 6 thẻ metrics thời gian thực (Cập nhật 400ms/lần).
* Bảng điều khiển tài khoản, chọn khách sạn, chọn khoảng ngày lưu trú trực quan.

---

## 3. VẤN ĐỀ ĐANG XỬ LÝ DỞ & BẢN CHẤT KỸ THUẬT (CẦN LÀM TIẾP)

### Hiện tượng:
Khi gửi request tạo đơn đặt phòng đến:
`POST https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create`
Server trả về:
```json
HTTP 400 | {"isSuccess":false,"errors":[{"code":"1012","message":"Android version not support"}],"httpStatus":0}
```
Nếu gửi kèm `X-App-Platform: ios`, server trả về:
```json
HTTP 400 | {"isSuccess":false,"errors":[{"code":"1013","message":"iOS version not support"}],"httpStatus":0}
```

### Kết quả điều tra dịch ngược (Reverse Engineering):
Đã dịch ngược file APK gốc `C:\Tool\BookingTour\myvinpearl_base.apk` và tool cũ `BookingTool.exe`:
1. **Tool cũ (`vinpearl_booking_tool.pyc`):**
   * Sử dụng User-Agent: `VinHMS/vinpearl_experience_android-5.4.7`
   * Trước đây tool cũ đặt được vì lúc đó Gateway CloudHMS chưa kích hoạt luật chặn phiên bản cũ.
2. **App MyVinpearl hiện tại:**
   * Phiên bản chính thức trên Google Play / App Store: **v6.2.2**.
   * Trong `classes2.dex` của APK, class `AuthenticationInterceptor` tạo ra headers:
     ```python
     "User-Agent": "VinHMS/vinpearl_experience_android-6.2.2"
     "Accept-Language": "vi-VN,vi;q=0.9"
     "X-App-Platform": "android"
     "X-Device-Model": "Samsung Galaxy S22" (hoặc iPhone 16 Pro Max)
     "Accept": "application/json"
     "Content-Type": "application/json; charset=UTF-8"
     "Authorization": "Bearer {access_token}"
     "Vin3S-Authorization": "https://vin3s.au.auth0.com/api/v2 bearer {vin3s_token}"
     ```
   * Đã cập nhật toàn bộ bộ headers này vào [core/device.py](file:///c:/Tool/BookingTour/custom_booking_tool/core/device.py) và [client.py](file:///c:/Tool/BookingTour/custom_booking_tool/client.py).
3. **Phát hiện quan trọng trong `classes4.dex`:**
   * Trong method `ConfirmBookingViewModel$createBooking$1` của APK, trước khi gọi `MobileRepository.createBooking`, app Android có gọi:
     `Lnet/cloudhms/hmsbase/helper/PlayIntegrityHelper;->createActionHash` (Google Play Integrity API) và `SignatureBtb`.
   * Đối với iOS thì có cơ chế kiểm tra chứng thực thiết bị tương ứng (mã lỗi `1013`).

---

## 4. CÁC HƯỚNG TRIỂN KHAI TIẾP THEO CHO ANTIGRAVITY

Khi Antigravity mở workspace ở máy nhà, hãy tập trung giải quyết chốt chặn `1012 / 1013` bằng 1 trong các phương án sau:

### 👉 Hướng 1: Khảo sát bắt gói tin từ App MyVinpearl thật (Khuyên dùng)
* Cài đặt **HTTP Toolkit** hoặc **Charles Proxy** / **Mitmproxy** trên máy tính.
* Kết nối máy điện thoại thật (Android hoặc iPhone của bạn) vào proxy, mở app MyVinpearl thực hiện thao tác đặt phòng (đến bước thanh toán hoặc giữ phòng).
* **Mục tiêu:** Bắt trọn gói tin `POST /booking/create` để xem chính xác:
  * Headers thực tế máy gửi lên gồm những trường nào (đặc biệt các trường liên quan đến build, integrity token, hoặc app hash).
  * Payload JSON thực tế có trường `signature`, `signatureBtb` hay `distributionChannel` nào đặc biệt hay không.

### 👉 Hướng 2: Chuyển đổi Channel Token từ Mobile sang Web / VPT
* Khi đăng nhập qua Identity API:
  * `channel: "3"` -> cấp token có claim `"Channel": "MOBILE"` (Bị Gateway CloudHMS ép kiểm tra phiên bản di động `1012/1013`).
  * `channel: "2"` -> cấp token có claim `"Channel": "VP"` (Vinpearl Web).
  * `channel: "1"` -> cấp token có claim `"Channel": "VPT"` (Vinpearl Travel Portal).
* Hãy thử nghiệm khảo sát luồng tạo đơn đặt phòng của Website `vinpearl.com`:
  * Website dùng reCAPTCHA Enterprise (`sitekey: 6Ld_e7AqAAAAAEe_R0-K6G06b8n3E1y4qf8Uu58s`) mà tool chúng ta **đã giải cực kỳ thành công**!
  * Nếu tìm ra endpoint đặt phòng dành cho Web hoặc bypass được middleware `MOBILE`, lệnh đặt phòng sẽ được duyệt 100% mà không bị lỗi phiên bản thiết bị.

### 👉 Hướng 3: Thử nghiệm bổ sung các trường chứng thực trong `BookingRequest`
* Trong `classes2.dex`, model `BookingRequest` có 11 trường:
  ```
  1. CaptchaToken
  2. arrivalDate
  3. benefitTypeString
  4. departureDate
  5. distributionChannel
  6. propertyCode
  7. propertyId
  8. reservations
  9. signature
  10. specialRequests
  11. villaInfo
  ```
* Hiện tại payload thiếu trường `signature`. Kiểm tra xem nếu bỏ qua hoặc truyền chuỗi ký hợp lệ vào `signature` thì server có bỏ qua kiểm tra app version hay không.

---

## 5. CÁC FILE TEST SẴN ĐỂ TIẾP TỤC DEBUG
* `test_full_payload.py`: Script gửi payload đầy đủ của đơn đặt phòng thật.
* `test_login_channels.py`: Script test đăng nhập với Channel 1, 2, 3 và in JWT claims.
* `test_web_channel_booking.py`: Script test gọi các endpoint booking bằng Token Web.
* `scan_header_values.py`: Script brute-force các header để dò tìm header hợp lệ.

---
*Chúc Antigravity ở nhà tiếp tục giải quyết thành công chốt chặn cuối cùng!*
