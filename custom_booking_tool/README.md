# Vinpearl & CloudHMS Auto Booking System (v2.0)

Công cụ tự động quét và đặt phòng siêu tốc Vinpearl & CloudHMS dựa trên mã nguồn nguyên bản đã được dịch ngược, chuẩn hóa và tái cấu trúc hoàn chỉnh theo mô hình Modular chuyên nghiệp.

---

## 📁 Cấu trúc Module Chuẩn (Modular Architecture)

```
custom_booking_tool/
├── core/                       # Các tiện ích hệ thống cốt lõi
│   ├── config.py               # Quản lý cấu hình, nạp biến môi trường .env
│   ├── device.py               # Thông tin thiết bị & TLS fingerprint Android giả lập
│   └── net_clock.py            # Đồng bộ thời gian thực chuẩn mili-giây (NTP/WorldTime/TimeAPI)
├── api/                        # Tầng kết nối & tương tác API Vinpearl & CloudHMS
│   ├── constants.py            # Khai báo toàn bộ URLs & endpoints
│   ├── client.py               # Quản lý HTTP Session, connection pool & auth headers
│   ├── auth_service.py         # Đăng nhập, lưu/tải cache JWT Token
│   ├── owner_service.py        # Quản lý Villa Owner 2026 & thuật toán xoay vòng thông minh
│   ├── search_service.py       # Quét tình trạng phòng, bóc tách allotment & rate plans
│   └── booking_service.py      # Đóng gói payload CloudHMS & gửi lệnh đặt phòng siêu tốc
├── engine/                     # Động cơ tự động hóa
│   ├── hunter.py               # Động cơ quét đa luồng tốc độ cao (0.01s, 25 workers)
│   ├── worker.py               # Consumer xử lý đặt phòng tức thì khi phát hiện allotment
│   └── template_manager.py     # Quản lý template dựng sẵn trong RAM để bắn lệnh tức thì
├── models/                     # Mô hình dữ liệu (Dataclasses)
│   ├── hotel.py                # HotelItem, RoomCandidate, AllotmentItem
│   └── booking.py              # BookerProfile, BookingResult
├── ui/                         # Giao diện người dùng (CustomTkinter Modern SaaS)
│   ├── theme.py                # Bảng màu chuẩn theo thiết kế người dùng (Modern Slate & White)
│   ├── components/             # Các widget tùy chỉnh
│   │   ├── icon_input.py       # Ô nhập liệu có icon, ẩn/hiện password, copy, stepper
│   │   ├── hotel_table.py      # Bảng danh sách khách sạn với Checkbox, tìm kiếm, bộ đếm
│   │   └── log_terminal.py     # Terminal nhật ký tô màu realtime (INFO, WARN, ERROR, SUCCESS)
│   └── app_window.py           # Cửa sổ ứng dụng chính (MainWindow)
├── data/                       # Thư mục chứa dữ liệu
│   ├── hotels_basic.json       # Danh sách 17 khách sạn chuẩn Vinpearl
│   └── session_tokens.json     # Cache phiên đăng nhập
├── main.py                     # Entry point chạy công cụ
└── requirements.txt            # Thư viện phụ thuộc
```

---

## 🚀 Hướng dẫn Chạy Ứng dụng

### 1. Cài đặt thư viện cần thiết:
```bash
pip install -r custom_booking_tool/requirements.txt
```

### 2. Khởi chạy:
- Cách 1 (từ thư mục gốc):
  ```bash
  python run.py
  ```
- Cách 2 (từ thư mục module):
  ```bash
  python custom_booking_tool/main.py
  ```

---

## ⚡ Các Tính Năng Nổi Bật

1. **Chuẩn hóa Giao diện 100% theo Mockup**:
   - Card **Cấu hình & Tự động đặt phòng**: Đăng nhập, tải token, cấu hình ngày ISO, số khách, số phòng, VillaOwnerId, chu kỳ quét (0.01s), max concurrent (25), switch ULTRA FAST START.
   - Nút chức năng: `Bắt đầu`, `Chuẩn bị template`, `Xử lý booking template`.
   - Card **Từ khóa khách sạn**: Tìm kiếm nhanh, chọn file, nạp KS, chọn tất cả, bỏ chọn.
   - Card **Danh sách khách sạn**: Checkbox từng khách sạn, bộ đếm động `Đã chọn: X/Y`, tìm kiếm theo tên hoặc mã.
   - Card **Nhật ký hoạt động**: Terminal màu đen hiện đại với nhãn tag màu `[INFO]`, `[WARN]`, `[ERROR]`, `[SUCCESS]`.
2. **Kiến trúc Producer - Consumer**:
   - Quét phòng và thực thi đặt phòng diễn ra trên các luồng độc lập, không gây nghẽn giao diện.
3. **Cơ chế Smart Owner 2026 & Tự Động Xoay Vòng**:
   - Tự động nhận diện chính sách chủ biệt thự năm 2026.
   - Khi gặp lỗi `VILLA_POINT_NOT_VALID`, tự động xoay vòng sang Owner tiếp theo để không gián đoạn săn phòng.
4. **Đồng bộ thời gian NetClock**:
   - Bù trừ độ lệch mili-giây với server NTP để bắn lệnh chính xác ngay khi hệ thống mở allotment.
