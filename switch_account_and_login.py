import sys
import time
from smart_phone_driver import phone_driver

sys.stdout.reconfigure(encoding='utf-8')

print("=" * 60)
print("  ĐĂNG XUẤT VÀ ĐĂNG NHẬP TÀI KHOẢN MỚI: pthhai205@gmail.com")
print("=" * 60)

# 1. Reset dữ liệu app để đăng xuất hoàn toàn
print("[*] Xóa dữ liệu app cũ và khởi động lại...")
phone_driver.exec_shell("pm clear net.cloudhms.booking.vinpearl")
time.sleep(1)

phone_driver.exec_shell("monkey -p net.cloudhms.booking.vinpearl 1")
time.sleep(4)

# 2. Xử lý các màn hình khởi động (bỏ qua / tiếp tục nếu có)
for _ in range(3):
    root = phone_driver.dump_hierarchy()
    texts = phone_driver.get_all_screen_texts()
    print("    Giao diện khởi động:", texts[:4])
    if any("Bỏ qua" in t for t in texts):
        phone_driver.click_element(text="Bỏ qua", desc="Bỏ qua giới thiệu")
        time.sleep(1)
    elif any("Tiếp tục" in t for t in texts):
        phone_driver.click_element(text="Tiếp tục", desc="Tiếp tục")
        time.sleep(1)
    elif any("Khám phá" in t for t in texts):
        phone_driver.click_element(text="Khám phá", desc="Khám phá")
        time.sleep(1)

# 3. Vào mục Tài khoản / Đăng nhập
print("[*] Vào mục Đăng nhập...")
if not phone_driver.click_element(text="Tài khoản", desc="Tab Tài khoản"):
    phone_driver.click_element(text="Đăng nhập", desc="Nút Đăng nhập")
time.sleep(2)

# Nếu thấy nút Đăng nhập / Đăng ký trên trang Profile
phone_driver.click_element(text="Đăng nhập / Đăng ký", desc="Đăng nhập / Đăng ký")
phone_driver.click_element(text="Đăng nhập", desc="Đăng nhập")
time.sleep(2)

# 4. Điền Email & Mật khẩu
print("[*] Nhập Email: pthhai205@gmail.com...")
phone_driver.click_element(res_id="email_tiet", desc="Ô nhập Email")
time.sleep(0.5)
phone_driver.exec_shell("input text pthhai205\\@gmail.com")
time.sleep(1)

print("[*] Nhập Mật khẩu: VinPearl2005@...")
phone_driver.click_element(res_id="password_tiet", desc="Ô nhập Mật khẩu")
time.sleep(0.5)
phone_driver.exec_shell("input text VinPearl2005\\@")
time.sleep(1)

# Ẩn bàn phím ảo
print("[*] Ẩn bàn phím ảo...")
phone_driver.exec_shell("input keyevent 4")
time.sleep(1)

# 5. Tích chọn điều khoản
print("[*] Tích chọn Điều khoản...")
phone_driver.click_element(res_id="term_policy_tv", desc="Checkbox Điều khoản")
time.sleep(1)

# 6. Bấm Đăng nhập ngay
print("[*] Bấm Đăng nhập ngay...")
phone_driver.click_element(res_id="btnLogin", desc="Nút Đăng nhập ngay")
time.sleep(5)

# 7. Kiểm tra trạng thái đăng nhập
print("\n[*] Màn hình sau khi đăng nhập tài khoản mới:")
texts = phone_driver.get_all_screen_texts()
for t in texts[:8]:
    print("  ->", t)
