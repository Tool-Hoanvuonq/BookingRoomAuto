# MyVinpearl 6.2.4 — Màn OTP: APK đọc được gì, tool phải sửa gì

**APK phân tích:** `myvinpearl_6.2.4_base.apk`
package `net.cloudhms.booking.vinpearl` · versionName **6.2.4** · versionCode **2011261977**
md5 `251fb7bd94c13e7aa020c72f9d8b5696` · 27.4 MB · 6 file dex

> Tất cả kết luận dưới đây lấy từ bytecode + resource table của chính file APK này.
> Chỗ nào suy luận (chưa chạy trên máy thật) mình ghi rõ **[cần verify]**.

---

## 1. Kết luận trong 5 dòng

1. Màn OTP của 6.2.4 là **`OTPConfirmBTBBookingFragment`** ("Enter verification code"), không phải màn OTP đăng nhập.
2. Ô nhập mã tên thật là **`otpView`** — và nó là **1 EditText duy nhất**, không phải 6 ô rời. `ACTION_SET_TEXT` ăn trực tiếp.
3. Nút xác nhận là **`btnConfirm`**, gửi lại là **`btnResend`**, lỗi là **`tvError`**, mô tả là **`descriptionTv`**.
   → 5 ID trong service hiện tại (`otp_view`, `btn_confirm`, `btn_resend`, `tv_error`, `description_tv`) **đều sai** ⇒ `handleOtpScreen()` không bao giờ chạy.
4. Với luồng BTB (đặt bằng điểm), sau khi xác nhận OTP app đi thẳng **`action_otpConfirmBTBBookingFragment_to_finishBookingFragment`** — **KHÔNG qua màn Payment nữa**. Đây là thay đổi lớn nhất so với 6.2.3.
5. App **không** quét Accessibility. Nó chỉ còn `RootDetector` (`test-keys`, `magisk -c`). Nên 1 máy 1 app + AccessibilityService vẫn là đường hợp lệ.

---

## 2. Ô nhập OTP: tại sao nó là 1 node, không phải 6

`otpView` có kiểu `Lnet/cloudhms/booking/base/widget/pinview/PinView;`.
Đọc hàm khởi tạo của `PinView`:

```
invoke-direct v6, v7, v8, v9, Landroidx/appcompat/widget/AppCompatEditText;-><init>(...)
```

`PinView extends AppCompatEditText` — nó **vẽ** 6 ô bằng `onDraw` (có `mPinItemCount`, `mItemBorderRect`, `mPath`, `mCursorColor`…), chứ không add 6 `EditText` con.

Hệ quả cho tool:

| Việc | Cách đúng |
|---|---|
| Điền mã | `ACTION_SET_TEXT` với `ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE = "123456"` lên node `otpView` |
| Kiểm tra đã đủ | `node.text.length == 6` (đúng điều kiện app dùng, xem mục 4) |
| Bấm từng ô | ❌ không có ô nào để bấm — đừng `dispatchGesture` theo toạ độ 6 ô |
| Đọc mã đang có | `node.text` (1 chuỗi), không phải ghép 6 node |

**[cần verify]** Trên vài ROM, `ACTION_SET_TEXT` vào `AppCompatEditText` không ở foreground có thể trả `true` nhưng text rỗng. Patch đã verify lại `node.text` sau khi set.

---

## 3. Luồng thật của 6.2.4 (đọc từ nav action + ViewModel)

```
Search → Room list → chọn rate điểm → ConfirmBookingFragment
        (cbTermPolicy + btnNext ở ViewPriceBottomBar)
                    │
                    │ POST mobile-vinpearl/booking/create
                    ▼
        server trả REQUIRE_OTP  (ConfirmBookingViewModel.CODE_REQUIRE_OTP)
                    │
                    ▼
   action_confirmBookingFragment_to_OTPConfirmBTBBookingFragment
        OTPConfirmBTBBookingFragment  ← màn "Enter verification code"
        ├─ otpView            (PinView, 1 EditText)
        ├─ btnResend          ("Resend in %s" → "Resend code")
        ├─ btnConfirm         (enable khi text == 6 ký tự)
        ├─ tvError            ("Incorrect OTP code. You have N attempt(s) left.")
        └─ descriptionTv      ("...code sent to email x***@gmail.com")
                    │  bấm Confirm → createBooking(otp)
                    ▼
        POST mobile-vinpearl/proxy-booking/verify-otp-confirm-booking   {email, token}
                    │
                    ▼
   action_otpConfirmBTBBookingFragment_to_finishBookingFragment
        FinishBookingFragment  → "Mã đặt chỗ"   (KHÔNG qua Payment)
```

Nhánh cũ vẫn còn trong APK nhưng chỉ dùng cho luồng khác (SK user / trả tiền mặt):

```
action_confirmBookingFragment_to_OTPConfirmBookingFragment → OTPConfirmBookingFragment
        → action_otpConfirmBookingFragment_to_paymentFragment  → Payment
```

**Việc phải sửa trong tool:** `stopAtPayment` và mọi logic "chờ màn Thanh toán" **không còn đúng** cho đơn điểm. Sau `otp_submitted`, trạng thái phải chờ **màn Finish Booking / mã đặt chỗ**, nếu không job sẽ treo đến timeout rồi báo fail sai.

---

## 4. Nút Confirm bật/tắt thế nào (để không bấm hụt)

`OTPConfirmBTBBookingFragment.isOTPFullFilled()`:

```
binding.otpView.getText() ... CharSequence.length() == 6   →  true
```

`setupVerifyOtpButton$lambda$5` (onClick):

```
if (!isOTPFullFilled()) return            // bấm không ăn
KeyboardUtil.hide(otpView)
tvError.setVisibility(8)                  // 8 = GONE
createBooking()                           // → gọi API verify
```

⇒ Patch phải: set text → **chờ ~400ms cho TextWatcher** → mới click `btnConfirm`. Bấm cùng frame là mất click.

---

## 5. Mã lỗi & text hiển thị (để tool phân loại)

Từ `R.string` (bản mặc định, tiếng Anh — máy bro có thể là tiếng Việt, nên patch so khớp **cả 2**):

| Tình huống | Title | Nội dung |
|---|---|---|
| Sai mã | — | `otp_btb_wrong_msg` = "Incorrect OTP code. You have %d attempt(s) left." |
| Sai mã (không còn số lần) | — | `otp_btb_wrong_generic_msg` = "Incorrect OTP code, please try again." |
| Hết hạn mã | — | `otp_btb_expired_msg` = "The OTP code has expired. Please tap "Resend code" to get a new one." |
| **Khóa OTP** | `otp_btb_locked_title` "OTP temporarily locked" | `otp_btb_locked_msg` "…OTP is locked for %s. **No booking has been created and no points have been deducted.**" |
| **Hết lượt/ngày** | `otp_btb_quota_title` "OTP attempts exhausted" | `otp_btb_quota_msg` "…used all OTP attempts allowed per day. Please book again **after 12:30**." |
| Không gửi được mail | `otp_btb_send_fail_title` | `otp_btb_send_fail_msg` "…could not send the verification code…" |

Error code trong `ConfirmBookingViewModel`: `CODE_REQUIRE_OTP`, `CODE_INVALID_OTP`, `CODE_OTP_LOCKED`, `CODE_OTP_DAILY_LIMIT_EXCEEDED`, kèm field `otpCooldownSeconds`, `otpRetryAfterTime`, `otpRemainingAttempts`, `otpIsLockBooking`.
`OTPValidate` enum chỉ có `NONE / SUCCESS / WRONG`.

**Quan trọng:** mã OTP **chỉ dùng cho 1 booking** — string `otp_btb_note`: "This OTP code can only be used for this booking (account, room and stay dates selected). Do not share your OTP with anyone."
⇒ Không cache mã, không dùng lại mã cho đơn sau, mỗi đơn phải đọc mail mới.

---

## 6. API (đọc từ interface + request class)

| Việc | Endpoint | Body |
|---|---|---|
| Gửi OTP | `mobile-vinpearl/proxy-booking/send-otp-confirm-booking-email` | `SendOtpConfirmBookingRequest{ email, emailLanguage }` |
| Xác thực OTP | `mobile-vinpearl/proxy-booking/verify-otp-confirm-booking` | `VerifyOtpConfirmBookingRequest{ email, token }` |
| Gửi lại | `mobile-vinpearl/booking/resend-otp` | — |
| Tạo booking | `mobile-vinpearl/booking/create` | như 6.2.3 |

`token` = đúng 6 số nhập vào `otpView`.

---

## 7. RASP: cái gì có, cái gì không

Quét toàn bộ class `net.cloudhms.*` tìm chuỗi liên quan:

| Dấu hiệu | Kết quả |
|---|---|
| `isAccessibilityEnabled` / `getEnabledAccessibilityServiceList` trong code app | **Không có** (chuỗi này đến từ thư viện AndroidX, không phải detector) |
| `isMagiskPresent` / `"magisk -c"` / `"Magisk"` | **Có** — `net.cloudhms.hmscore.utils.RootDetector` |
| `test-keys` | **Có** — `RootDetector.checkRootMethod1` |
| `frida` / `xposed` / `TracerPid` / `ptrace` | Không thấy trong code app |

⇒ Máy sạch, không root, chỉ bật Accessibility: **không có bằng chứng app phát hiện**.
Nhưng vì vẫn còn `RootDetector`, đừng root máy chạy tool.

---

## 8. Code repo hiện tại sai ở đâu (bản `MyVinpearlAccessibilityService.kt` trên GitHub)

| # | Chỗ | Hiện tại | Đúng (6.2.4) | Hậu quả |
|---|---|---|---|---|
| 1 | `VpIds.OTP_VIEW` | `id("otp_view")` | `id("otpView")` | `handleOtpScreen` return false ⇒ **tool đứng ở màn OTP đến hết timeout**, báo fail sai |
| 2 | `BTN_CONFIRM` / `BTN_CONFIRM_ALT` | `btn_confirm` / `btnConfirm` | `btnConfirm` (chỉ 1) | nếu #1 sửa mà #2 không, không bấm được Confirm |
| 3 | `BTN_RESEND` | `btn_resend` | `btnResend` | không gửi lại được khi mail chậm |
| 4 | `TV_ERROR` | `tv_error` | `tvError` | không đọc được "còn N lần" ⇒ không biết sắp bị khóa |
| 5 | `DESCRIPTION_TV` | `description_tv` | `descriptionTv` | không lấy được email masked để log/đối chiếu |
| 6 | `OTP_TV_ERROR_CODE` / `OTP_BTN_PRIMARY` / `OTP_BTN_SECONDARY` | `tvErrorCode` / `btnPrimary` / `btnSecondary` | **không tồn tại trong 6.2.4** — dialog dùng `StatusDialog` không có id | nhánh phát hiện dialog khóa/quota không bao giờ chạy |
| 7 | Nhánh dialog | dò "otp_locked", "khóa đặt phòng", "hết lượt" | text thật là "OTP temporarily locked…", "…used all OTP attempts allowed per day…/12:30" | phải so khớp theo text thật (patch làm sẵn, cả EN + VI) |
| 8 | Sau khi submit OTP | `awaitingResult` chờ màn Payment (comment F3) | BTB đi thẳng `finishBookingFragment` | job treo / báo fail dù đơn đã tạo |
| 9 | `setNodeText` | `ACTION_FOCUS` + `ACTION_SET_TEXT` trên node cũ | phải **lấy lại node** sau mỗi vòng (UI refresh làm node stale) rồi mới set | thỉnh thoảng điền rỗng, bấm Confirm không ăn |
| 10 | Không có giới hạn sai | retry vô hạn | app khóa sau vài lần sai | **đốt lượt OTP/ngày → khóa tài khoản** |

---

## 9. Bộ file trong gói này

| File | Dùng làm gì |
|---|---|
| `app/MyVinpearlAccessibilityService.otp624.patch.kt` | Thay `VpIds` OTP + thay toàn bộ `handleOtpScreen()`; có phát hiện dialog khóa/quota/send-fail, resend 1 lần sau 45s, dừng sau 3 lần sai |
| `app/BookingUiJob.otpFields.patch.kt` | 3 field mới: `otpResendCount`, `otpWrongCount`, `otpTapTs` |
| `otp_reader_624.py` | Đọc OTP qua IMAP: UID + INTERNALDATE, SEARCH SINCE, khử trùng Message-ID/thread/mã đã dùng, nhận mã bị tách `1 2 3 4 5 6` |
| `content_mail.js` | Extension Gmail v2: chỉ đọc đúng mail Vinpearl mới hơn `since_ts`, khử trùng theo thread, POST về bridge |
| `bridge_otp_endpoints.py` | 4 route: `/otp/waiting`, `/otp/pending`, `/otp`, `/otp/result` (mã dùng 1 lần) |
| `contract_otp_624.json` | Hợp đồng giữa phone ↔ PC: id, endpoint, state, timeout |
| `verify_otp_screen.sh` | Chạy trên máy thật: dump cây Accessibility, in PASS/FAIL từng ID |

---

## 10. Thứ tự làm (đừng nhảy bước)

1. **Chạy `verify_otp_screen.sh`** khi app đang ở màn OTP. Đây là bước duy nhất trả lời được "ROM của bro có lộ `otpView` không".
   - Nếu PASS 5/5 → build patch là chạy.
   - Nếu `otpView` FAIL nhưng `btnConfirm` PASS → ô nhập bị đổi tên ⇒ gửi mình output, mình sửa id.
   - Nếu không thấy gì → đang không ở màn OTP, hoặc màn OTP nằm trong WebView (khi đó phải chuyển sang OCR).
2. Gắn patch vào service, build APK agent.
3. Test **1 đơn thật, 1 account, đọc mail bằng tay** trước — để chắc luồng `OTP → FinishBooking` đúng như mình đọc.
4. Bật `otp_reader_624.py` (IMAP app password) → chạy lại 1 đơn.
5. Chỉ khi 3–4 ổn mới bật extension Gmail (dự phòng, vì DOM Gmail đổi là gãy).
6. Đo: `t_request_otp → t_mail_arrived → t_code_filled → t_success`. Con số này quyết định 1 máy chạy được bao nhiêu đơn/giờ.

---

## 11. Cái mình CHƯA làm được (nói thẳng)

- **Không chạy được trên máy thật**: mình không có thiết bị + không build được project Android của bro ở đây (thiếu `android.jar` + module bridge). File `.kt` là **patch để dán**, không phải bản đã compile.
- **Chưa đọc được file layout XML** (`res/layout/fragment_otp_confirm_btb_booking.xml`) vì resource trong APK bị obfuscate tên file; ID mình lấy từ **databinding field** + bytecode (field name = id trong layout, databinding bắt buộc đúng tên). Vì vậy bước 1 ở trên là bắt buộc, không phải tuỳ chọn.
- **Chưa xác nhận text tiếng Việt** của dialog (mình đọc bộ string mặc định EN). Patch so khớp cả EN + VI phổ biến; nếu máy bro hiện tiếng Việt mà câu khác, gửi mình ảnh dialog để bổ sung keyword.
- **Chưa có mail OTP thật** để kiểm tra regex trên nội dung thật. Hiện tại dựa trên mẫu "verification code … 123456" + biến thể tiếng Việt.

---

## 12. Ghi chú về mô hình 1 máy = 1 app

Với 6.2.4, yêu cầu của bro (bỏ nhân bản, bỏ chia màn) là **đúng hướng**:

- 1 máy 1 account ⇒ 1 process, 1 session, 1 profile ⇒ Integrity không bị gắn cờ nhóm.
- OTP là **theo từng booking** ⇒ mỗi máy phải có mail riêng hoặc 1 mail nhận được nhiều account (nếu Vinpearl gửi cùng hộp thư, phải lọc theo `email` trong description + `request_id`).
- Nếu nhiều máy dùng chung 1 hộp mail: **bắt buộc** dùng `request_id` + `since_ts`, không thì máy A lấy mã của máy B và cả 2 fail.
