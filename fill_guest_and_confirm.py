import sys
import time
from smart_phone_driver import phone_driver

sys.stdout.reconfigure(encoding='utf-8')

print("=" * 65)
print("  ĐIỀN DANH SÁCH KHÁCH PHÒNG 1 & HOÀN TẤT ĐẶT PHÒNG")
print("=" * 65)

# 1. Nhập Họ: Pham
print("[*] Nhập Họ: Pham...")
phone_driver.click_element(res_id='tietLastName', desc='Ô nhập Họ')
time.sleep(0.5)
phone_driver.exec_shell("input text Pham")
time.sleep(1)

# 2. Nhập Tên: Thi Ha Hai
print("[*] Nhập Tên đệm & Tên: Thi Ha Hai...")
phone_driver.click_element(res_id='tietFirstName', desc='Ô nhập Tên')
time.sleep(0.5)
phone_driver.exec_shell("input text Thi%sHa%sHai")
time.sleep(1)

# 3. Nhập Email: Pthhai205@gmail.com
print("[*] Nhập Email...")
phone_driver.click_element(res_id='tietEmail', desc='Ô nhập Email')
time.sleep(0.5)
phone_driver.exec_shell("input text Pthhai205\\@gmail.com")
time.sleep(1)

# 4. Nhập Số điện thoại: 0916071618
print("[*] Nhập Số điện thoại: 0916071618...")
phone_driver.click_element(res_id='tietPhone', desc='Ô nhập SĐT')
time.sleep(0.5)
phone_driver.exec_shell("input text 0916071618")
time.sleep(1)

# 5. Ẩn bàn phím ảo
print("[*] Ẩn bàn phím ảo...")
phone_driver.exec_shell("input keyevent 4")
time.sleep(1)

# 6. Bấm nút Xong (btnDone)
print("[*] Bấm nút Xong...")
phone_driver.click_element(res_id='btnDone', desc='Nút Xong')
time.sleep(3)

# 7. Bấm Tiếp tục (btnNext)
print("[*] Bấm Tiếp tục...")
phone_driver.click_element(res_id='btnNext', desc='Nút Tiếp tục')
time.sleep(5)

# 8. In màn hình kết quả
print("\n[*] Màn hình kết quả sau khi xác nhận thông tin khách:")
texts = phone_driver.get_all_screen_texts()
for t in texts:
    print("  ->", t)
