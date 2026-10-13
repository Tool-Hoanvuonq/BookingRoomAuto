import sys
import time
from smart_phone_driver import phone_driver

sys.stdout.reconfigure(encoding='utf-8')

print("=" * 60)
print("  TIẾN TRÌNH ĐẶT PHÒNG VILLA VEC-24-11 TỰ ĐỘNG")
print("=" * 60)

# 1. Chọn địa điểm: Hạ Long
print("\n[Bước 1] Chọn địa điểm Hạ Long...")
phone_driver.click_element(res_id='location_name_tv', desc='Ô địa điểm')
time.sleep(2)

# Gõ tìm kiếm Ha Long
print("[*] Gõ 'Ha Long' vào ô tìm kiếm...")
phone_driver.exec_shell("input text Ha%sLong")
time.sleep(2)

# Chọn kết quả đầu tiên xuất hiện
print("[*] Chọn kết quả 'Hạ Long'...")
phone_driver.click_element(text='Hạ Long', desc='Kết quả Hạ Long')
time.sleep(2)

# 2. Chọn ngày: 09/12/2026 - 10/12/2026
print("\n[Bước 2] Chọn ngày lưu trú 09/12/2026 - 10/12/2026...")
phone_driver.click_element(res_id='vDates', desc='Mục chọn ngày')
time.sleep(2)

# Cuộn lịch tới tháng 12 năm 2026
for i in range(15):
    root = phone_driver.dump_hierarchy()
    m_node = phone_driver.find_element(res_id='tv_month_name')
    m_text = m_node['text'] if m_node else ""
    print(f"    -> Đang ở: {m_text}")
    if "12" in m_text and "2026" in m_text:
        print("    [OK] Đã tới Tháng 12 / 2026!")
        break
    # Bấm nút tháng tiếp theo
    if not phone_driver.click_element(res_id='iv_next_month', desc='Tháng sau'):
        phone_driver.exec_shell("input tap 664 306")
    time.sleep(1)

# Chọn ngày 09 và 10
print("[*] Chọn ngày 09 và ngày 10...")
phone_driver.click_element(text='9', desc='Ngày 9')
time.sleep(1)
phone_driver.click_element(text='10', desc='Ngày 10')
time.sleep(1)

# Bấm Lưu ngày (btnSave)
print("[*] Bấm nút Lưu ngày...")
phone_driver.click_element(res_id='btnSave', desc='Nút Lưu ngày')
time.sleep(2)

# 3. Bấm Tìm kiếm (btnSearch)
print("\n[Bước 3] Bấm Tìm kiếm phòng...")
phone_driver.click_element(res_id='btnSearch', desc='Nút Tìm kiếm')
time.sleep(5)

# Kiểm tra màn hình danh sách phòng
print("\n[*] Màn hình danh sách phòng:")
texts = phone_driver.get_all_screen_texts()
for t in texts[:10]:
    print("  ->", t)
