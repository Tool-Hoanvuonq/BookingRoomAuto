import sys
import time
import re
import xml.etree.ElementTree as ET
from smart_phone_driver import phone_driver

sys.stdout.reconfigure(encoding='utf-8')

print("=" * 65)
print("  TỰ ĐỘNG ĐĂNG NHẬP & ĐẶT PHÒNG 21/12 - 22/12 (TÀI KHOẢN MỚI)")
print("=" * 65)

# BƯỚC 1: ĐĂNG NHẬP
print("\n[Bước 1] Mở trang đăng nhập...")
phone_driver.click_element(text='Đăng nhập ngay', desc='Nút Đăng nhập ngay trang chào mừng')
time.sleep(2)

print("[*] Nhập Email: pthhai205@gmail.com...")
phone_driver.click_element(res_id='email_tiet', desc='Ô nhập Email')
time.sleep(0.5)
phone_driver.exec_shell("input text pthhai205\\@gmail.com")
time.sleep(1)

print("[*] Nhập Mật khẩu: VinPearl2005@...")
phone_driver.click_element(res_id='password_tiet', desc='Ô nhập Mật khẩu')
time.sleep(0.5)
phone_driver.exec_shell("input text VinPearl2005\\@")
time.sleep(1)

print("[*] Ẩn bàn phím ảo...")
phone_driver.exec_shell("input keyevent 4")
time.sleep(1)

print("[*] Tích chọn Điều khoản...")
phone_driver.click_element(res_id='term_policy_tv', desc='Checkbox Điều khoản')
time.sleep(1)

print("[*] Bấm Đăng nhập ngay...")
phone_driver.click_element(res_id='btnLogin', desc='Nút Đăng nhập')
time.sleep(5)

# BƯỚC 2: CHỜ MÀN HÌNH CHÍNH
print("\n[Bước 2] Chờ vào màn hình chính...")
for i in range(5):
    texts = phone_driver.get_all_screen_texts()
    print("    Giao diện:", texts[:4])
    if any("Khách sạn" in t for t in texts):
        print("    [OK] Đã vào Trang chủ!")
        break
    time.sleep(2)

# BƯỚC 3: MỞ MỤC KHÁCH SẠN
print("\n[Bước 3] Mở mục 'Khách sạn'...")
phone_driver.click_element(text='Khách sạn', desc='Mục Khách sạn')
time.sleep(3)

# BƯỚC 4: CHỌN MÃ CĂN / THANH TOÁN
print("\n[Bước 4] Kiểm tra loại thanh toán Villa Owner...")
phone_driver.click_element(res_id='tvPaymentType', desc='Chọn loại thanh toán')
time.sleep(2)

pay_texts = phone_driver.get_all_screen_texts()
print("    Các quỹ điểm tìm thấy:", pay_texts)
# Tìm và bấm vào mã căn đầu tiên dưới mục Theo điểm
for t in pay_texts:
    if "VEC" in t or "V" in t and "-" in t:
        print(f"    -> Chọn mã căn: {t}")
        phone_driver.click_element(text=t, desc=f"Mã căn {t}")
        break
time.sleep(2)

# BƯỚC 5: CHỌN ĐỊA ĐIỂM HẠ LONG
print("\n[Bước 5] Chọn địa điểm Hạ Long...")
phone_driver.click_element(res_id='location_name_tv', desc='Ô địa điểm')
time.sleep(2)
phone_driver.exec_shell("input text Ha%sLong")
time.sleep(2)
phone_driver.click_element(text='Hạ Long', desc='Kết quả Hạ Long')
time.sleep(2)

# BƯỚC 6: CHỌN NGÀY 21/12/2026 - 22/12/2026
print("\n[Bước 6] Chọn ngày lưu trú 21/12/2026 - 22/12/2026...")
phone_driver.click_element(res_id='vDates', desc='Mục chọn ngày')
time.sleep(2)

for i in range(15):
    m_node = phone_driver.find_element(res_id='tv_month_name')
    m_text = m_node['text'] if m_node else ""
    if "12" in m_text and "2026" in m_text:
        print(f"    -> Đã tới: {m_text}")
        break
    if not phone_driver.click_element(res_id='iv_next_month', desc='Tháng sau'):
        phone_driver.exec_shell("input tap 664 306")
    time.sleep(1)

# Bấm ngày 21 và ngày 22
print("[*] Chọn ngày 21 và ngày 22...")
phone_driver.click_element(text='21', desc='Ngày 21')
time.sleep(1)
phone_driver.click_element(text='22', desc='Ngày 22')
time.sleep(1)

# Lưu ngày
phone_driver.click_element(res_id='btnSave', desc='Nút Lưu ngày')
time.sleep(2)

# BƯỚC 7: TÌM KIẾM PHÒNG
print("\n[Bước 7] Bấm Tìm kiếm phòng...")
phone_driver.click_element(res_id='btnSearch', desc='Nút Tìm kiếm')
time.sleep(5)

# BƯỚC 8: MỞ DANH SÁCH PHÒNG
print("\n[Bước 8] Mở danh sách phòng...")
phone_driver.click_element(res_id='btnNext', desc='Nút Xem phòng')
time.sleep(4)

# BƯỚC 9: TÍCH CHỌN GÓI 20 ĐIỂM
print("\n[Bước 9] Tích chọn gói 20 điểm Deluxe King...")
phone_driver.click_element(res_id='rbRateName', desc='Gói 20 điểm Voucher')
time.sleep(2)

# Kiểm tra tổng điểm
root = phone_driver.dump_hierarchy()
for n in root.iter('node'):
    text = n.attrib.get('text', '')
    if 'điểm' in text.lower():
        print(f"    Điểm: {repr(text)}")

# BƯỚC 10: TIẾP TỤC ĐẶT PHÒNG
print("\n[Bước 10] Bấm Đặt phòng...")
phone_driver.click_element(res_id='btnNext', desc='Nút Đặt phòng')
time.sleep(4)

print("\n[*] Màn hình sau khi Đặt phòng:")
for t in phone_driver.get_all_screen_texts()[:8]:
    print("  ->", t)
