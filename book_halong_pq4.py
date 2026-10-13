import sys
import time
from smart_phone_driver import phone_driver

sys.stdout.reconfigure(encoding='utf-8')

print("=" * 65)
print("  ĐẶT PHÒNG VINPEARL HẠ LONG 21/12 - 22/12 BẰNG CĂN PQ4-08-09 (106 ĐIỂM)")
print("=" * 65)

# BƯỚC 1: CHỌN MÃ CĂN PQ4-08-09
print("\n[Bước 1] Chọn loại thanh toán: Căn PQ4-08-09 (106 điểm)...")
phone_driver.click_element(res_id='tvPaymentType', desc='Nút chọn loại thanh toán')
time.sleep(2)

print("[*] Chọn căn PQ4-08-09...")
phone_driver.click_element(text='PQ4-08-09', desc='Căn PQ4-08-09')
time.sleep(2)

# BƯỚC 2: CHỌN NGÀY 21/12/2026 - 22/12/2026
print("\n[Bước 2] Mở lịch chọn ngày 21/12/2026 - 22/12/2026...")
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

# BƯỚC 3: BẤM TÌM KIẾM PHÒNG
print("\n[Bước 3] Bấm Tìm kiếm phòng...")
phone_driver.click_element(res_id='btnSearch', desc='Nút Tìm kiếm')
time.sleep(5)

# BƯỚC 4: MỞ DANH SÁCH PHÒNG
print("\n[Bước 4] Mở danh sách phòng...")
phone_driver.click_element(res_id='btnNext', desc='Nút Xem phòng')
time.sleep(4)

# BƯỚC 5: CHỌN PHÒNG DELUXE KING VÀ GÓI 20 ĐIỂM
print("\n[Bước 5] Chọn phòng Deluxe King & Tích gói 20 điểm...")
# Tìm nút chọn gói 20 điểm hoặc rbRateName
phone_driver.click_element(res_id='rbRateName', desc='Gói 20 điểm Voucher')
time.sleep(2)

# BƯỚC 6: BẤM ĐẶT PHÒNG
print("\n[Bước 6] Bấm Đặt phòng...")
phone_driver.click_element(res_id='btnNext', desc='Nút Đặt phòng')
time.sleep(4)

print("\n[*] Màn hình sau khi Đặt phòng:")
texts = phone_driver.get_all_screen_texts()
for t in texts:
    print("  ->", t)
