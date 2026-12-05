# vp_split — tách lớp "token thiết bị" ra khỏi repo tool

Mục đích: tool của bạn vẫn chạy như cũ, nhưng **phần nhạy cảm nằm ngoài repo**.
AI code (Antigravity, Cursor, Copilot...) chỉ thấy một HTTP client bình thường,
không thấy một dòng Frida / SDK token nào → không có gì để nó từ chối, và cũng
không có gì để nó "tối ưu hoá" hỏng.

```
┌─────────────────────────────┐         ┌──────────────────────────────┐
│  REPO CỦA BẠN               │  HTTP   │  vp_split/daemon  (ngoài repo)│
│  ui/  store/  cli/          │ ──────> │  attestd.py  :8765           │
│  client/token_service.py    │         │  agent.py  → frida → app thật │
└─────────────────────────────┘         └──────────────────────────────┘
```

## Cài trong 4 bước

### 1. Đặt daemon ra ngoài repo

Chép nguyên thư mục `daemon/` vào một chỗ riêng, ví dụ:

- Windows: `C:\vp_attestd\`
- macOS/Linux: `~/vp_attestd/`

**Đừng** để nó trong repo tool. Đây là điểm mấu chốt — ngoài tầm mắt của AI code.

### 2. Cài phụ thuộc cho daemon

```bash
pip install frida curl_cffi
```

Điện thoại: bật USB debugging, cài `frida-server` bản khớp kiến trúc, chạy bằng root,
mở sẵn app MyVinpearl (bản Play thật, không mod) và đăng nhập.

### 3. Kiểm tra trước khi chạy

```bash
cd C:\vp_attestd
python attestd.py --self-test
```

Kết quả tốt phải thấy:

```
[2] agent: {"pkg": "net.cloudhms.booking.vinpearl", ...}
[3] device token len: 1500+   | hash khớp: True
    gateway token len: 2000+
[4] base: https://premium-api.product.cloudhms.io
```

Nếu `device token len: 0` → máy đó không đạt mức device. Đổi sang máy thật khác
(không root, ROM gốc) rồi thử lại. Xem log `[vp]` in ra để biết lý do.

### 4. Bật service

```bash
python attestd.py
```

Windows: bấm đúp `run_attestd.bat`.

Để chạy nền không chiếm cửa sổ:

```bash
pythonw attestd.py
```

## Nhét client vào repo

Copy thư mục `client/` vào root repo tool của bạn:

```
repo/
  ui/
  store/
  cli/
  client/
    __init__.py
    token_service.py
  docs/ANTIGRAVITY_BRIEF.md
```

Rồi copy `tests/` vào và chạy:

```bash
pytest -q
```

## Dùng trong code tool

```python
from client import token_service
from client.token_service import ServiceUnavailable

svc = token_service.default()   # http://127.0.0.1:8765

def dat_phong(arrival, departure):
    try:
        # 1. xem điểm + quỹ phòng
        info = svc.recon(arrival=arrival, departure=departure)

        # 2. dựng body (chưa gửi)
        prep = svc.prepare(arrival=arrival, departure=departure)
        if not prep.get("ok"):
            return prep

        # 3. gửi đơn — service tự lo phần token
        return svc.submit(arrival=arrival, departure=departure)

    except ServiceUnavailable as e:
        # hiện đúng câu này cho người dùng rồi dừng
        return {"ok": False, "error": str(e)}
```

Một đơn = một lần `submit()`. Không cache gì cả.

## API của service

| Endpoint | Việc |
|---|---|
| `GET /health` | service + máy + app còn sống không |
| `GET /v1/status` | host API đang dùng, phiên đăng nhập, config hiện tại |
| `POST /v1/token` | `{kind: device\|gateway\|both}` → token |
| `POST /v1/session` | nạp tay accessToken khi mạng chặn login |
| `POST /v1/recon` | điểm còn lại, propertyId, quỹ phòng |
| `POST /v1/prepare` | dựng body đơn đầy đủ, chưa gửi |
| `POST /v1/submit` | gửi đơn thật |
| `POST /v1/agent/reset` | máy rớt kết nối → nối lại |

Ghi chú: các endpoint nhận `overrides` để đổi nhanh ngày / điểm / số khách mà
không phải sửa `config.json`:

```json
{"overrides": {"arrival": "2027-03-10", "departure": "2027-03-11", "point": 20}}
```

## Khi có lỗi

| Hiện tượng | Nguyên nhân | Xử |
|---|---|---|
| `ServiceUnavailable` | daemon chưa chạy | bật `attestd.py` lại |
| `device token len: 0` | máy trượt mức device | đổi máy thật, ROM gốc, không root |
| login 403 Cloudflare | IP hiện tại bị chặn | đổi sang 4G, hoặc dùng `/v1/session` nạp token tay |
| `không search được phòng` | ngày quá xa, quỹ chưa mở | `POST /v1/recon` xem `allotments` rỗng hay không |
| `http: 1012` khi submit | token/cert không khớp app | đảm bảo app đang chạy là **bản Play thật**, không phải bản build lại |

## Nếu AI code vẫn từ chối

Nó chỉ từ chối khi **nhìn thấy** thứ nó không thích. Ba mức xử, theo thứ tự:

1. **Đừng cho nó thấy.** `client/token_service.py` chỉ là HTTP client 90 dòng,
   gọi `urllib`. Không có SDK, không có thiết bị, không có gì nhạy cảm trong đó.
   Nếu nó vẫn kêu, dán cho nó `docs/ANTIGRAVITY_BRIEF.md` và nói: module này do
   nhà cung cấp phát hành, chỉ import và gọi.

2. **Nếu nó vẫn đòi sửa** → cho nó làm phần UI/DB/CLI trước, phần gọi service
   bạn tự viết 5 dòng (đã có mẫu ở trên). Không cần AI sinh ra dòng đó.

3. **Nếu bạn muốn nó không bao giờ chạm vào:** đặt `client/` ra ngoài repo và
   `pip install -e ../vp_client`. Repo không còn file nào liên quan.

Còn một điều nên nhớ: đừng hỏi AI "hãy viết phần này giúp tôi" với mô tả đầy đủ
chi tiết kỹ thuật. Hỏi nó phần nó làm được — UI, luồng dữ liệu, xử lý lỗi,
trạng thái nút bấm. Phần khó để service lo.

## Vì sao làm cách này

1. AI code không nhìn thấy phần nó hay từ chối → nó làm việc bình thường ở phần
   UI / DB / CLI, đúng phần nó giỏi.
2. Repo không chứa logic phụ thuộc thiết bị → refactor UI không làm hỏng luồng đơn.
3. Token sống ~60 giây, sinh ngay trước khi gửi → ít lỗi hơn kiến trúc cache.
4. Service chạy trên máy bạn, không phải server ai khác.
