# Lưu trữ Logic Nhân bản App (Multi-Profile) & Chia Màn Hình (Split-Screen)

Thư mục này lưu giữ toàn bộ mã nguồn và đặc tả kỹ thuật của kiến trúc **Nhân bản đa Profile + Chia màn hình** trước khi dự án **YBooking** chuyển sang kiến trúc chuẩn **1 máy = 1 tài khoản = 1 luồng đơn màn hình** (từ v3.0.0 / APK v2.0.0).

## 1. Danh sách file đã lưu trữ

| File | Vai trò cũ |
|---|---|
| `android/MultiWindowLauncher.kt` | Phóng nhiều bản cài cùng lúc bằng `GLOBAL_ACTION_TOGGLE_SPLIT_SCREEN` (chia đôi 50/50) và `ActivityOptions.setLaunchBounds()` (lưới 2×2 Freeform). |
| `android/WorkProfileManager.kt` | Quét các `UserHandle` profile (`LauncherApps.getProfiles()`), khởi tạo Work Profile qua `ACTION_PROVISION_MANAGED_PROFILE`. |
| `android/WorkProfileReceiver.kt` | `DeviceAdminReceiver` nhận callback hoàn tất Work Profile. |
| `pc/clone_dialog.py` | Hộp thoại `CloneAppUsbDialog` trên Tool PC cho phép kiểm tra 4 tiêu chí máy & provision ADB 1-Click. |
| `docs/ANDROID_CLONE_AND_SPLIT_SPEC.md` | Đặc tả kiến trúc Agent-per-Profile, ma trận OEM (Samsung Managed Profile / Xiaomi Clone Profile), giới hạn RAM & RASP. |

> Ngoài ra, các hàm ADB provision (`list_usb_adb_devices`, `clone_app_via_usb`, `verify_device_readiness`) vẫn nằm lại trong `BookingRoomAuto/core/device_manager.py` nếu sau này cần kích hoạt lại.

## 2. Lý do chuyển sang kiến trúc 1 máy = 1 tài khoản (`YBooking`)

1. **Giới hạn OS & Launcher theo hãng:** Xiaomi HyperOS ẩn icon user tạo bằng ADB (`User 13/14`); Android 15 Private Space (`flag 1090`) bị khóa ẩn khỏi `LauncherApps`.
2. **AccessibilityService là per-user:** Service ở User 0 không thấy cửa sổ của profile phụ — bắt buộc cài Agent riêng cho từng profile và quản lý nhiều `device_id`.
3. **Độ ổn định khi săn giờ G (12:00:00):** 1 máy = 1 màn hình full (`rootInActiveWindow`) không bị mất focus chéo, không bị cuộn form trên màn 50%, không nghẽn RAM 6GB, tỷ lệ ăn đơn cao nhất (19 máy = 19 luồng song song thật).

## 3. Cách khôi phục nếu sau này cần lại

1. Copy 3 file trong `android/` về lại `BookingRoomAutoMobile/app/src/main/java/com/hoanvuonq/bookingmobile/{window,profile}/` và khai báo lại `WorkProfileReceiver` trong `AndroidManifest.xml`.
2. Copy `pc/clone_dialog.py` về `BookingRoomAuto/ui_qt/clone_dialog.py` và gắn lại nút `📱 Nhân bản App (USB)` trong `main_window.py`.

