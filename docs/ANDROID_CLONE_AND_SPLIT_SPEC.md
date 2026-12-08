# ĐẶC TẢ KỸ THUẬT: NHÂN BẢN APP SẠCH (MULTI-INSTANCE) & CHIA MÀN HÌNH SONG SONG TRÊN ANDROID

> Tài liệu mô tả kiến trúc hiện tại đang triển khai cho hệ thống **YUNO Booking Companion** (nhân bản & điều khiển song song ứng dụng `net.cloudhms.booking.vinpearl` — MyVinpearl) để đội ngũ kỹ thuật Android bên thứ 3 đánh giá, phản biện và đề xuất tối ưu.

---

## 1. Mục tiêu bài toán & Ràng buộc cứng

- **Mục tiêu vận hành**: Thay vì 1 điện thoại chỉ chạy 1 app MyVinpearl (19 máy = 19 luồng), nhân bản lên **2 đến 4 bản MyVinpearl độc lập** trên cùng 1 điện thoại (19 máy → 38 đến 76 luồng) để đăng nhập nhiều tài khoản và thao tác săn/đặt phòng song song.
- **Ràng buộc bảo mật cứng (bắt buộc tuân thủ)**:
  1. **Không root máy, không unlock bootloader**: Thiết bị phải pass **Google Play Integrity** (`MEETS_DEVICE_INTEGRITY` / `Play Protect Certified`).
  2. **Không sửa APK, không đổi `packageName`, không ký lại cert**: Dùng nguyên file APK chính hãng tải từ Google Play.
  3. **Không dùng các app nhân bản ảo hóa (Virtualization Sandbox)** như *Parallel Space, Multiple Accounts, Dual Space, Clone App* — vì sandbox ảo làm gãy chữ ký & rớt Play Integrity (backend trả lỗi `1012` / *"Thiết bị của bạn không đáp ứng yêu cầu bảo mật"*).
  4. **Không để bật `Developer Options` / `USB Debugging` / không cài `Shizuku` lúc chạy đặt phòng thật**: Qua test thực tế trên máy thật, app MyVinpearl có cơ chế quét môi trường (RASP) và báo *"Thiết bị của bạn không đáp ứng yêu cầu bảo mật"* khi đang bật Developer Mode hoặc cài Shizuku.

---

## 2. Cơ chế Nhân bản App hiện tại (OS-Level Multi-Profile — Zero-Mod)

Thay vì ảo hóa APK, hệ thống tận dụng cơ chế **Multi-Profile chuẩn của nhân Android**, trong đó nhiều User/Profile dùng chung 1 bản APK gốc ở `/data/app/` (giữ nguyên 100% chữ ký gốc) nhưng tách biệt hoàn toàn thư mục dữ liệu `/data/user/<userId>/` (tách cookie, token, cache, đăng nhập).

### 2.1. Ma trận Profile chuẩn theo từng hãng ROM (cập nhật sau Review)
Chỉ `MANAGED` là tạo được tự động trên hầu hết ROM; `CLONE` tùy ROM OEM; `PRIVATE` có cơ chế lock/thiếu GMS; **Secure Folder (Samsung)** là Knox container (không phải `PRIVATE`):

| Hãng / ROM | Slot 1 | Slot 2 (Chắc chắn) | Slot 3 | Slot 4 |
|---|---|---|---|---|
| **Samsung One UI 6.1+ (6–8GB)** | `User 0` | `MANAGED` (`0x1030`) qua ADB | **Secure Folder** (Knox, bật tay 1 lần) | `CLONE` (nếu One UI 7 / 12GB RAM) |
| **Xiaomi HyperOS 2 (Android 15)** | `User 0` | `CLONE` (`0x1010`) qua ADB | `CLONE #2` hoặc `MANAGED` (cài Play Store) | Chỉ khuyên 2 bản trên máy 6GB |
| **Pixel / AOSP Android 15** | `User 0` | `MANAGED` (`0x1030`) qua ADB | `PRIVATE` (cần mở khóa + cài GMS) | Tùy RAM |

> **Khuyến nghị điểm ngọt vận hành**: **19 máy × 2 bản = 38 luồng** (máy 6GB RAM) → mở rộng lên 3 bản trên máy 8GB và 4 bản chỉ trên Samsung 12GB.

> **Lưu ý kỹ thuật quan trọng**: Không dùng `pm create-user <name>` dạng *Full Secondary User* (`flag 400/410`), vì Full User không gắn với User 0 nên `UserManager.getUserProfiles()` và `LauncherApps` của User 0 không nhìn thấy và không thể mở song song trên cùng màn hình.

### 2.2. Quy trình nhân bản 1 lần duy nhất qua USB ADB (tích hợp sẵn trong Tool PC — bỏ hẳn Shizuku)
Khách hàng cắm cáp USB vào Tool PC **1 lần duy nhất (~5 giây/máy)** để Tool chạy chuỗi lệnh ADB:

```bash
# 1. Dọn các Full User cũ (flag 400/410) nếu có để giải phóng giới hạn 4 user
adb shell pm list users
adb shell pm remove-user <old_full_uid>

# 2. Tạo các Profile chuẩn gắn User 0 (không sửa APK)
adb shell pm create-user --profileOf 0 --user-type android.os.usertype.profile.CLONE CloneApp2
adb shell pm create-user --profileOf 0 --user-type android.os.usertype.profile.PRIVATE PrivateApp4
adb shell pm create-user --profileOf 0 --user-type android.os.usertype.profile.MANAGED WorkApp3

# 3. Khởi chạy từng profile phụ và gắn bản APK MyVinpearl gốc vào từng profile
adb shell am start-user <uid>
adb shell pm install-existing --user <uid> net.cloudhms.booking.vinpearl

# 4. Bật cờ hỗ trợ đa cửa sổ (tùy hãng ROM cho phép qua ADB hay bật tay)
adb shell settings put global enable_freeform_support 1
adb shell settings put global force_resizable_activities 1
adb shell settings put global enable_non_resizable_multi_window 1
```

### 2.3. Bước hậu kỳ bắt buộc (Clean State)
Sau khi nhân bản xong:
1. **Rút cáp USB**.
2. **Tắt hẳn `Tùy chọn nhà phát triển` (Developer Options = OFF)** và **không cài Shizuku**.
3. Toàn bộ các Profile (`User 0, 13, 14...`) và bản MyVinpearl đã cài được hệ điều hành lưu vĩnh viễn, hoạt động bình thường trên máy nguyên zin sạch 100%.

---

## 3. Cơ chế Chia màn hình & Điều khiển song song (Multi-Window Accessibility)

### 3.1. Hai chế độ chia màn hình
- **Chế độ 2 màn (Split Screen 50% trên / 50% dưới — Khuyên dùng cho vận hành ổn định)**:
  1. Phóng `Slot 1` (`User 0`) qua `LauncherApps.startMainActivity(...)`.
  2. Delay `850ms` → gọi `AccessibilityService.performGlobalAction(GLOBAL_ACTION_TOGGLE_SPLIT_SCREEN)`.
  3. Delay `750ms` → phóng `Slot 2` (`Clone / Work Profile`) để Android tự ghim vào nửa dưới.
  - **Ưu điểm**: 2 cửa sổ tách cứng 50/50, **tuyệt đối không che khuất nút bấm**, chạy được trên cả Samsung & Xiaomi không cần Freeform.
- **Chế độ 4 màn (Freeform Grid 2×2 — Phù hợp Samsung One UI / Android 15 có Freeform)**:
  - Đọc vùng hiển thị khả dụng từ `WindowMetrics.windowInsets.getInsetsIgnoringVisibility(systemBars())` để trừ thanh trạng thái & thanh điều hướng đáy.
  - Tính 4 khung tọa độ `Rect` 2×2 (dọc) hoặc 4 cột (ngang), truyền qua `ActivityOptions.setLaunchBounds(bounds)` + reflection `setLaunchWindowingMode(5)` + `MODE_BACKGROUND_ACTIVITY_START_ALLOWED` (Android 14/15 BAL) với khoảng cách stagger `350ms`/cửa sổ.

### 3.2. Kiến trúc `Agent-per-Profile` (mỗi Profile 1 AccessibilityService độc lập)
- Vì `AccessibilityManagerService` của Android là **per-user** (service ở `User 0` không nhìn thấy cửa sổ của `User 10/13`), Tool PC tự cài cùng 1 file `YUNO_Booking_Companion.apk` vào **từng user** (`adb install -r --user <uid>`) và ghi sẵn `settings --user <uid> put secure enabled_accessibility_services ...` (tồn tại vĩnh viễn sau khi tắt `Developer Options`).
- Mỗi Agent tự định danh theo `device_id` + `user_id` (VD: `SM-G990E` cho User 0, `SM-G990E_u10` cho User 10), tự `startActivity()` MyVinpearl trong chính user của mình (miễn BAL Android 14/15/16, không cần `INTERACT_ACROSS_PROFILES`), thao tác bằng `ACTION_CLICK` theo `resource-id` (không dùng `dispatchGesture` tọa độ), và **fail-fast ngay khi gặp `1012` / lỗi bảo mật** (không retry mù tránh đốt quota Play Integrity).

---

## 4. Các giới hạn thực tế đã ghi nhận khi test trên thiết bị thật

1. **Xiaomi HyperOS (Redmi Note 12 — Android 15)**:
   - Chặn `settings put` qua ADB (`SecurityException: WRITE_SECURE_SETTINGS`) nếu chưa bật *USB debugging (Security settings)*.
   - Work Profile tạo qua `DevicePolicyManager` (`User 10`, flag `1030`) chặn `adb shell pm install-existing --user 10` (`SecurityException: Shell does not have permission to access user 10`) → phải cài qua Play Store trong Work Profile, trong khi `CLONE` (`User 13/14`, flag `1010`) cài qua ADB thành công 100%.
   - Launcher mặc định của HyperOS ẩn icon của Profile `1010` khỏi màn hình chính (nhưng `LauncherApps` bên trong app vẫn mở bình thường).
   - Giới hạn số cửa sổ nổi Freeform chặt hơn Samsung.
2. **Samsung One UI (Galaxy S21 FE — Android 14/15/16)**:
   - Hỗ trợ gốc *Multi window for all apps* và mở được nhiều cửa sổ Pop-up View mượt hơn Xiaomi rất nhiều.
   - Đã test mở cửa sổ Pop-up View của MyVinpearl thành công trực tiếp trên máy thật.
3. **Android 14/15 Hidden API Restriction**:
   - `ActivityOptions.setLaunchWindowingMode(5)` bị hạn chế với app non-system; nếu máy chưa bật *Enable freeform windows* + khởi động lại máy 1 lần thì `setLaunchBounds` có thể bị bỏ qua và mở toàn màn hình.

---

## 5. Các câu hỏi nhờ chuyên gia / bên kỹ thuật tư vấn kiểm tra

1. **Tính chuẩn xác & độ bền của phương pháp nhân bản**:
   - Dùng `pm create-user --profileOf 0 --user-type CLONE / PRIVATE / MANAGED` + `pm install-existing` có đảm bảo 100% pass **Google Play Integrity (`MEETS_DEVICE_INTEGRITY`)** lâu dài trên Android 14–16 không? Có trường hợp nào Google Play Services trong Profile `CLONE` (`1010`) bị thiếu token Play Integrity hoặc reCAPTCHA Enterprise so với `User 0` không?
2. **Giải pháp tối ưu cho Xiaomi / Samsung không cần cáp USB**:
   - Ngoài ADB USB 1 lần và Shizuku (quá khó setup với khách cuối & bị RASP quét), có cơ chế Android chính thống nào khác để tạo 2–4 bản sạch mà không vi phạm Play Integrity không?
3. **Chia 2 màn 50/50 vs Chia 4 màn Freeform**:
   - Với đặc thù app đặt phòng (cần thao tác nhanh, không che nút `btnSelect` / `cbTermPolicy` / `btnNext`), có cách nào ép mở **4 cửa sổ Freeform chuẩn xác 100%** trên Samsung One UI (ví dụ dùng Good Lock / MultiStar hoặc Intent flags đặc thù của Samsung) mà không cần `setLaunchWindowingMode(5)` bị `@hide` không?
4. **Rủi ro phát hiện `AccessibilityService` (Trợ năng)**:
   - App mục tiêu hiện đã quét `Developer Options` / `Shizuku`. Có khả năng nào app mục tiêu quét luôn `AccessibilityManager.getEnabledAccessibilityServiceList()` hay `FLAG_WINDOW_IS_OBSCURED` khi thao tác đặt phòng không, và cách thiết kế an toàn nhất là gì?
5. **Đề xuất kiến trúc thay thế (nếu có)**:
   - Nếu mục tiêu là nâng tỷ lệ chốt từ 19 điện thoại vật lý lên 38–76 luồng ổn định, kiến trúc **19 máy × 2 bản (Chia đôi 50/50)** so với **19 máy × 4 bản (Samsung Pop-up / Freeform)** có điểm nghẽn nào về RAM, mạng, hoặc rate-limit cần lưu ý thêm không?

