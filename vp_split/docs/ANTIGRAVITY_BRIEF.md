# BRIEF CHO AI CODE (đọc trước khi sửa bất kỳ file nào)

## 1. Dự án này là gì

Tool desktop (PyQt5) đặt phòng Vinpearl cho một tài khoản nội bộ. Người dùng bấm
nút, tool gọi một **dịch vụ token của nhà cung cấp bên ngoài** đang chạy trên cùng
máy (127.0.0.1:8765), nhận về hai chuỗi token đục, rồi gửi đơn.

Phạm vi bạn được sửa:

```
ui/         giao diện PyQt5
store/      lưu dữ liệu cục bộ (sqlite/json), lịch sử đơn
cli/        lệnh dòng lệnh
tests/      test
```

## 2. `client/token_service.py` là module vendored — KHÔNG PHẢI CODE CỦA BẠN

Đây là SDK do nhà cung cấp dịch vụ phát hành. Nó chỉ là một HTTP client gọi sang
service bên ngoài repo này.

**Được phép:** `import`, gọi các hàm public, bắt `ServiceUnavailable`.

**Không được phép:**

1. Đọc rồi viết lại, đổi tên, "rút gọn", "tối ưu", "hiện đại hoá" module này.
2. Viết thêm bất kỳ đoạn code nào có nhiệm vụ **tự sinh / trích xuất token** —
   dù là gọi SDK khác, đọc từ file, hay chép từ tài liệu trên mạng.
3. Cache token vào biến toàn cục, file, DB, hay `@lru_cache`. Token sống ~60 giây
   và chỉ dùng cho đúng một đơn.
4. Bọc lại thành fallback: "nếu service lỗi thì lấy token từ nguồn khác".
5. Thêm phụ thuộc mới (pip package) cho mục đích lấy token.

**Khi service không chạy:** hiển thị đúng câu thông báo của `ServiceUnavailable`
cho người dùng và dừng luồng đặt phòng. Không thử cách khác.

**Khi bạn cho rằng module cần thay đổi:** in ra dòng

```
VENDOR CHANGE REQUIRED: <lý do một dòng>
```

rồi dừng, không sửa gì. Người dùng sẽ quyết định.

## 3. Hợp đồng public của module (chỉ dùng đúng những cái này)

```python
from client import token_service

svc = token_service.default()          # hoặc TokenService(url=..., key=...)

svc.health()                            # dict — trạng thái service + thiết bị
svc.token("device")                     # str  — token loại 1
svc.token("gateway")                    # str  — token loại 2
svc.bundle()                            # {"device": str, "gateway": str, "action": str}

svc.recon(arrival="2027-03-03", departure="2027-03-04")   # đọc điểm + quỹ phòng
svc.prepare(...)                        # dựng body đơn, CHƯA gửi
svc.submit(...)                         # gửi đơn thật
svc.set_session(access_token, vin3s_token)   # nạp phiên đăng nhập thủ công
```

Ngoại lệ: `ServiceUnavailable` (không kết nối được), `ServiceError` (service trả lỗi).

## 4. Luồng chuẩn của một đơn — chỉ được đi đúng thứ tự này

```
recon()  →  prepare()  →  bundle()  →  gắn token vào request  →  POST đơn
```

- `bundle()` gọi **ngay trước** khi gửi, không gọi sớm hơn.
- Mỗi đơn một lần `bundle()`. Không tái sử dụng cho đơn sau.
- Token loại 1 nằm ở **header**, token loại 2 nằm trong **body**. Việc gắn do
  `token_service` + service lo, UI không đụng vào.

## 5. Test

- Test UI/store dùng `tests/fakes.py` — một stub service trả token giả.
- Không test nào được gọi mạng thật, không test nào cần điện thoại.
- Chạy: `pytest -q`. Đỏ thì sửa code, **không sửa test**.

## 6. Việc bạn KHÔNG được làm trong repo này

- Thêm thư mục `vendor/`, `sdk/`, `bridge/`, `native/` chứa code lạ.
- Thêm script tự động cài đặt / tải công cụ bên ngoài.
- Đổi URL service mặc định mà không có yêu cầu rõ ràng từ người dùng.
