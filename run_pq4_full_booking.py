import sys
import time
from smart_phone_driver import phone_driver

sys.stdout.reconfigure(encoding='utf-8')

print("=" * 65)
print("  ĐẶT PHÒNG HẠ LONG 21/12 - 22/12 BẰNG CĂN PQ4-08-09 (106 ĐIỂM)")
print("=" * 65)

# 1. Chọn Vinpearl Resort & Spa Hạ Long
print("\n[Bước 1] Chọn khách sạn 'Vinpearl Resort & Spa Hạ Long'...")
phone_driver.click_element(text='Vinpearl Resort & Spa Hạ Long', desc='Khách sạn Hạ Long')
time.sleep(2)

# 2. Kiểm tra loại thanh toán: Căn PQ4-08-09
print("\n[Bước 2] Kiểm tra loại thanh toán...")
root = phone_driver.dump_hierarchy()
pay_node = phone_driver.find_element(res_id='tvPaymentType')
pay_text = pay_node['text'] if pay_node else ""
print(f"    Thanh toán hiện tại: {pay_text}")

if "PQ4" not in pay_text:
    print("    -> Đổi sang căn PQ4-08-09...")
    phone_driver.click_element(res_id='tvPaymentType', desc='Nút chọn loại thanh toán')
    time.sleep(2)
    phone_driver.click_element(text='PQ4-08-09', desc='Căn PQ4-08-09')
    time.sleep(2)

# 3. Mở lịch chọn ngày 21/12/2026 - 22/12/2026
print("\n[Bước 3] Mở lịch chọn ngày 21/12/2026 - 22/12/2026...")
phone_driver.click_element(res_id='vDates', desc='Mục chọn ngày')
time.sleep(2)

# Cuộn tới tháng 12/2026
for i in range(15):
    m_node = phone_driver.find_element(res_id='tv_month_name')
    m_text = m_node['text'] if m_node else ""
    print(f"    -> Đang ở: {m_text}")
    if "12" in m_text and "2026" in m_text:
        print("    [OK] Đã tới Tháng 12 / 2026!")
        break
    if not phone_driver.click_element(res_id='iv_next_month', desc='Tháng sau'):
        phone_driver.exec_shell("input tap 664 306")
    time.sleep(1)

# Chọn ngày 21 và ngày 22
print("[*] Chọn ngày 21 và ngày 22...")
phone_driver.click_element(text='21', desc='Ngày 21')
time.sleep(1)
phone_driver.click_element(text='22', desc='Ngày 22')
time.sleep(1)

# Bấm Lưu ngày (btnSave)
print("[*] Bấm nút Lưu ngày...")
phone_driver.click_element(res_id='btnSave', desc='Nút Lưu ngày')
time.sleep(2)

# 4. BẤM TÌM KIẾM PHÒNG
print("\n[Bước 4] Bấm Tìm kiếm phòng...")
phone_driver.click_element(res_id='btnSearch', desc='Nút Tìm kiếm')
time.sleep(5)

# 5. MỞ DANH SÁCH PHÒNG
print("\n[Bước 5] Mở danh sách phòng...")
phone_driver.click_element(res_id='btnNext', desc='Nút Xem phòng')
time.sleep(4)

# 6. CHỌN PHÒNG DELUXE KING VÀ GÓI 20 ĐIỂM
print("\n[Bước 6] Tích chọn gói 20 điểm Deluxe King...")
phone_driver.click_element(res_id='rbRateName', desc='Gói 20 điểm Voucher')
time.sleep(2)

# Kiểm tra tổng điểm
root = phone_driver.dump_hierarchy()
for n in root.iter('node'):
    text = n.attrib.get('text', '')
    if 'điểm' in text.lower():
        print(f"    Điểm: {repr(text)}")

# 7. BẤM ĐẶT PHÒNG
print("\n[Bước 7] Bấm Đặt phòng...")
phone_driver.click_element(res_id='btnNext', desc='Nút Đặt phòng')
time.sleep(4)

print("\n[*] Màn hình sau khi bấm Đặt phòng:")
for t in phone_driver.get_all_screen_texts()[:12]:
    print("  ->", t)
