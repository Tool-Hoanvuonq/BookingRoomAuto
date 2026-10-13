import sys
import time
from smart_phone_driver import phone_driver

sys.stdout.reconfigure(encoding='utf-8')

print("=" * 60)
print("  SỬA LẠI THÔNG TIN KHÁCH TRÊN POPUP")
print("=" * 60)

# 1. Sửa ô Tên: Thi Ha Hai
print("[*] Sửa ô Tên đệm & Tên...")
phone_driver.click_element(res_id='tietFirstName', desc='Ô Tên')
time.sleep(0.5)
del_keys = " ".join(["67"] * 60)
phone_driver.exec_shell(f"input keyevent 123 {del_keys}")
time.sleep(0.5)
phone_driver.exec_shell("input text Thi%sHa%sHai")
time.sleep(1)

# Ẩn bàn phím để nhìn rõ các ô bên dưới
phone_driver.exec_shell("input keyevent 4")
time.sleep(1)

# 2. Sửa ô Email: Pthhai205@gmail.com
print("[*] Sửa ô Email...")
phone_driver.click_element(res_id='tietEmail', desc='Ô Email')
time.sleep(0.5)
phone_driver.exec_shell(f"input keyevent 123 {del_keys}")
time.sleep(0.5)
phone_driver.exec_shell("input text Pthhai205\\@gmail.com")
time.sleep(1)

# Ẩn bàn phím
phone_driver.exec_shell("input keyevent 4")
time.sleep(1)

# 3. Sửa ô SĐT: 0916071618
print("[*] Sửa ô SĐT...")
phone_driver.click_element(res_id='tietPhone', desc='Ô SĐT')
time.sleep(0.5)
phone_driver.exec_shell(f"input keyevent 123 {del_keys}")
time.sleep(0.5)
phone_driver.exec_shell("input text 0916071618")
time.sleep(1)

# Ẩn bàn phím
phone_driver.exec_shell("input keyevent 4")
time.sleep(1)

# 4. Bấm nút Xong
print("[*] Bấm nút Xong...")
phone_driver.click_element(res_id='btnDone', desc='Nút Xong')
time.sleep(3)

# 5. Kiểm tra màn hình sau khi đóng popup
print("\n[*] Màn hình sau khi đóng popup:")
texts = phone_driver.get_all_screen_texts()
for t in texts:
    print("  ->", t)
