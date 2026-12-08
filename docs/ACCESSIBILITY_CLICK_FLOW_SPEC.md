# ĐẶC TẢ LOGIC CLICK & TỰ ĐỘNG THAO TÁC UI (ACCESSIBILITY FLOW) — MYVINPEARL 6.2.3

> **File mã nguồn chính cần review**:
> `BookingRoomAutoMobile/app/src/main/java/com/hoanvuonq/bookingmobile/accessibility/MyVinpearlAccessibilityService.kt`
>
> **File phụ trợ liên quan**:
> - `BookingRoomAutoMobile/app/src/main/java/com/hoanvuonq/bookingmobile/bridge/BridgePollerService.kt` (nhận lệnh `prepare_ui_booking` / `fire_ui_booking` / `execute_ui_booking`, báo trạng thái)
> - `BookingRoomAutoMobile/app/src/main/java/com/hoanvuonq/bookingmobile/window/MultiWindowLauncher.kt` (mở cửa sổ chia 2 / chia 4)

---

## 1. Nguyên tắc thao tác cốt lõi

1. **100% Node Action — KHÔNG dùng `dispatchGesture` tọa độ X,Y**:
   - Mọi thao tác bấm đều đi qua `AccessibilityNodeInfo.performAction(ACTION_CLICK)` (nếu node con không `isClickable` thì leo ngược tối đa 5 cấp lên `parent` có `isClickable == true`).
   - Nhập chữ dùng `ACTION_SET_TEXT` (`Bundle.putCharSequence(ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, text)`).
   - **Lý do**: Không bị lệch tọa độ khi chia đôi 50/50 hoặc chia 4 cửa sổ, và không dính cờ `FLAG_WINDOW_IS_OBSCURED` của touch injection.
2. **Kiến trúc `Agent-per-Profile` + Per-Window State Machine**:
   - Mỗi Profile Android (`User 0`, `User 10`, `User 13`...) cài riêng 1 Agent APK + 1 `AccessibilityService` riêng (`settings --user <uid>`).
   - Bên trong service vẫn giữ map `perWindowJobs[window.id]` + `perWindowLastActionTs[window.id]` (throttle `220ms`/cửa sổ) để xử lý độc lập không chặn nhau.
3. **Cơ chế 2 pha chuẩn 12:00 (`PREPARE` → `FIRE`)**:
   - **Pha `PREPARE` (11:57 — trước giờ G 3 phút)**: Tự mở app → chọn khách sạn → chọn ngày Check-in/Check-out → bật công tắc dùng điểm (`switchUsePoint`) → **DỪNG CHỜ ngay trước nút Tìm phòng (`btnSearch`)**, gửi báo cáo `prepared_ready` về Server.
   - **Pha `FIRE` (11:59:59.700 / 12:00:00)**: Nhận lệnh `fire_ui_booking` → lập tức đổi toàn bộ `perWindowJobs` sang `mode = "FIRE"` + gọi `triggerManualPulse()` → bấm `btnSearch` → chọn phòng & gói điểm → điền/copy thông tin khách → tick điều khoản → chốt đơn (`btnNext`).

---

## 2. Danh sách `resource-id` thật của MyVinpearl (`net.cloudhms.booking.vinpearl`)

Toàn bộ ID lấy trực tiếp từ APK `net.cloudhms.booking.vinpearl` 6.2.3 (định nghĩa tại `object VpIds`):

| Bước | Chức năng | `resource-id` (`net.cloudhms.booking.vinpearl:id/...`) |
|---|---|---|
| 1. Chọn khách sạn | Mở màn chọn KS, ô tìm kiếm, chọn item | `cvHotel`, `vBarAddress`, `etKeyword`, `search_et`, `location_name_tv`, `vItem` |
| 2. Chọn ngày & Dùng điểm | Mở lịch, chọn ngày, xác nhận, bật dùng điểm | `vDates`, `vCalendar`, `tv_month_name`, `tv_day_number`, `btnDone`, `switchUsePoint` |
| 3. Chọn số khách | Mở bảng khách, tăng/giảm, lưu | `vOccupany`, `vAdult`, `imgPlusAdult`, `imgMinusAdult`, `imgMinusChildren`, `imgMinusInfant`, `btnSave` |
| 4. Tìm phòng & Thử lại | Nút tìm phòng, tải lại khi trống | `btnSearch`, `btnSearchRoom`, `btnResearch`, `btnBottomRetry` |
| 5. Chọn phòng & Gói điểm | Danh sách hạng phòng, radio gói điểm 20đ/40đ, chọn | `viewPagerChooseRoom`, `tvRoomName`, `tvRoomLabel`, `rbRateName`, `tvSelectedRoom`, `btnSelect`, `tvPriceBottom` |
| 6. Điền khách & Chốt đơn | Copy người đặt, họ tên/SĐT, điều khoản, tiếp tục | `cbAgreeCopyBookerProfileBTB`, `tietLastName`, `tietFirstName`, `tietPhone`, `tietNationality`, `tvPaymentType`, `cbTermPolicy`, `btnNext`, `ivClose`, `tvTitle`, `tvHeaderDefault` |

---

## 3. Luồng State Machine trong `processBookingScreen(root, job)`

Hàm chạy theo thứ tự ưu tiên từ **màn hình sâu nhất → màn hình nông nhất** (để không bao giờ bấm nhầm lùi bước):

```text
[-1] Bắt & phân loại Popup lỗi (chỉ pha FIRE)
     ├── FATAL / fail_attestation ("1012", "android version not support",
     │   "không đáp ứng yêu cầu bảo mật", "không đủ điểm", "401/hết phiên")
     │   => Đóng popup, DỪNG NGAY (pendingJob = null), KHÔNG RETRY, báo fail_attestation về Server
     ├── SOLD_OUT ("hết phòng", "không còn phòng", "sold out", "no room available")
     │   => Đóng popup -> advanceToNextRoom() (nhảy sang hạng phòng dự phòng)
     │   => Nếu hết hạng phòng -> switchToNextBackupHotel() (quay lại chọn KS Backup)
     └── TRANSIENT ("403", "429", "500", "502", "503", "timeout", "quá nhiều yêu cầu", "hệ thống đang bận")
         => Đóng popup -> backoff tăng dần 1.2s / 2.2s / 3.2s (tối đa 3 lần), rồi mới thử lại

[0]  Màn hình trống phòng / Nút Thử lại (`btnBottomRetry` / `btnResearch`, pha FIRE)
     ├── Thử bấm lại tối đa `maxRetriesBeforeBackup` (mặc định 2 lần)
     └── Vẫn trống -> `switchToNextBackupHotel()` -> bấm `vBarAddress` hoặc BACK đổi sang KS Backup

[1]  Màn hình Thông tin khách & Chốt đơn (`cbAgreeCopyBookerProfileBTB` / `tietLastName` / `cbTermPolicy`, pha FIRE)
     ├── Nếu chưa điền khách (`!filledGuest`):
     │   - Ưu tiên tick `cbAgreeCopyBookerProfileBTB` (copy thông tin chủ villa)
     │   - Hoặc điền `tietLastName`, `tietFirstName`, `tietPhone` bằng `ACTION_SET_TEXT`
     ├── Tick `cbTermPolicy` (đồng ý điều khoản)
     ├── Bấm `btnDone` (nếu có)
     └── Bấm `btnNext` (hoặc text `"Tiếp tục"` / `"Xác nhận đặt phòng"`)
         ├── Tăng `completedBookings++`, báo Server (`booking_step_done` / `booking_done`)
         └── Nếu `completedBookings < targetBookings`: `resetForNextBooking()`, sang phòng tiếp theo, gọi `GLOBAL_ACTION_BACK`

[2]  Màn hình Chọn hạng phòng & Gói điểm (`btnSelect`, pha FIRE)
     ├── Khớp tên phòng ưu tiên theo `tvRoomName` (chứa `preferredRooms[currentRoomIdx]`)
     ├── Chọn gói điểm (`rbRateName`) bằng `pickPointRateNode()`:
     │   - Nếu chỉ có 1 gói điểm duy nhất -> giữ mặc định (không đổi)
     │   - Nếu có nhiều gói (VD 20 điểm & 40 điểm) -> khớp theo `preferredPoints` (20/40/60)
     │   - Nếu không có gói mong muốn và `allowFallbackPoints == false` -> nhảy sang KS Backup
     └── Bấm `btnSelect`

[3]  Màn hình Nhập từ khóa khách sạn (`etKeyword` / `search_et`)
     ├── Nhập `activeHotel` bằng `ACTION_SET_TEXT`
     └── Chọn kết quả đầu tiên (`location_name_tv` / `vItem`)

[4]  Màn hình Lịch (`vCalendar`) & Công tắc Dùng điểm (`switchUsePoint`)
     ├── Tìm node `tv_day_number` khớp `checkInDay` và `checkOutDay` -> click -> bấm `btnDone`
     └── Kiểm tra `switchUsePoint`: nếu `!isChecked` -> click bật lên

[5]  Màn hình có nút Tìm phòng (`btnSearchRoom` / `btnSearch`)
     ├── Nếu `mode == "PREPARE"` -> DỪNG LẠI, set `preparedReady = true`, báo Server `prepared_ready`
     └── Nếu `mode == "FIRE"` -> Bấm `btnSearch`

[6]  Trang chủ (`vBarAddress` / `cvHotel`) -> Bấm mở khung chọn khách sạn
```

---

## 4. Các điểm nghi ngờ / nhờ bên thứ 3 audit kỹ trong `MyVinpearlAccessibilityService.kt`

1. **Chọn ngày qua tháng khác trên `vCalendar`**:
   - Hiện tại bước `[4]` chỉ tìm `tv_day_number` trùng số ngày trên tháng đang hiển thị, **chưa có logic cuộn lịch sang tháng kế tiếp** (dựa trên `tv_month_name`) khi ngày đặt rơi vào tháng sau (VD đặt ngày của năm 2027).
2. **Cuộn màn hình trong chế độ Chia đôi 50/50 (nửa chiều cao)**:
   - Ở bước `[1]` (form chốt đơn) và bước `[2]` (danh sách hạng phòng), khi màn hình chỉ cao 50%, nút `cbTermPolicy` / `btnNext` hoặc hạng phòng thứ 2–3 có thể nằm ngoài viewport → cần kiểm tra xem `findAccessibilityNodeInfosByViewId` có tìm thấy node nằm ngoài viewport trong `RecyclerView` / `NestedScrollView` của MyVinpearl không, hay cần bổ sung tự động `ACTION_SCROLL_FORWARD` trước khi bấm.
3. **Thao tác chọn gói điểm `rbRateName` khi nhiều phòng cùng hiện trên màn hình**:
   - `root.findAccessibilityNodeInfosByViewId(VpIds.RB_RATE_NAME)` đang quét toàn cây thay vì khoanh vùng theo container của hạng phòng vừa khớp (`tvRoomName`) → nếu danh sách có nhiều phòng mở rộng cùng lúc có thể bấm nhầm `rbRateName` của phòng khác.
4. **Cơ chế xác nhận đặt phòng thành công thật sự**:
   - Hiện tại sau khi bấm `btnNext`, code tăng ngay `completedBookings++` mà **chưa đợi màn hình kết quả / mã booking (hoặc kiểm tra lỗi trả về sau khi bấm `btnNext`)**. Nếu server trả 1012 hoặc hết phòng ngay sau `btnNext` thì có thể báo nhầm là `booking_done` trước khi popup lỗi kịp hiện.
5. **Màn hình thanh toán / OTP / bước xác nhận cuối sau `btnNext`**:
   - Cần xác nhận trên MyVinpearl 6.2.3 (luồng Villa Owner dùng điểm `create_booking_btb`): sau `btnNext` có thêm 1 màn hình *"Xác nhận thanh toán / Hoàn tất"* nữa không, hay `btnNext` chính là nút gọi `POST mobile-vinpearl/booking/create`?

