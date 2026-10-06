# VINPEARL AUTO BOOKING TOOL v2.0 (MODERN DARK UI)

Ứng dụng tự động quét và săn đặt phòng Vinpearl tốc độ cao với giao diện đồ họa **Dark Modern** cao cấp.

---

## 📁 Cấu trúc thư mục

```text
custom_booking_tool/
├── .env                  # Cấu hình tài khoản và thông số đặt phòng mặc định
├── .env.example          # File mẫu cấu hình biến môi trường
├── requirements.txt      # Danh sách thư viện Python cần cài đặt
├── config.py             # Module đọc & validate cấu hình tự động
├── hotels_data.json      # Danh sách thông tin ID, mã các khách sạn Vinpearl
├── client.py             # Module giao tiếp API chính thức (SSO, HMS, Villa Owner, NetClock)
├── engine.py             # Engine đa luồng quét phòng tốc độ cao
├── gui.py                # Giao diện đồ họa Dark Modern GUI (CustomTkinter)
├── main.py               # Chạy dưới dạng CLI Terminal Dashboard
└── README.md             # Hướng dẫn sử dụng
```

---

## 🚀 Hướng dẫn khởi chạy

### 1. Cài đặt thư viện

Mở PowerShell tại thư mục `custom_booking_tool`:

```powershell
pip install -r requirements.txt
```

### 2. Khởi chạy Giao diện Đồ họa (GUI)

```powershell
python gui.py
```

### 3. Hoặc khởi chạy dưới dạng dòng lệnh (CLI Dashboard)

```powershell
python main.py
```

---

## 🎨 Tính năng giao diện `gui.py` (Dark Theme)

1. **Sidebar Navigation**: Thiết kế thanh bên chuyên nghiệp giống các ứng dụng SaaS hiện đại.
2. **Card 1 (Xác thực & Tự động)**: Đăng nhập tài khoản, tự động nạp Token JWT, nút sao chép và đồng bộ NetClock.
3. **Card 2 (Tiêu chí tìm kiếm)**: Chọn ngày nhận/trả phòng, số người lớn, trẻ em và tự động nhận diện `villaOwnerId` (2026).
4. **Card 3 (Hiệu suất & Điều khiển)**: Tùy chỉnh chu kỳ quét (0.01s - 0.1s), số luồng (10 - 25 threads), nút Bắt đầu (Xanh) / Dừng (Đỏ).
5. **Card 4 (Danh sách Khách sạn)**: Tích chọn linh hoạt các khách sạn muốn quét (Hạ Long, Nha Trang, Phú Quốc...).
6. **Card 5 (Live Terminal Log)**: Bảng log giao diện Console màu đen chuẩn với thời gian thực và tự động cuộn.
