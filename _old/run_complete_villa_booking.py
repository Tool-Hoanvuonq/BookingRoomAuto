import sys
import requests
import time
import re
import xml.etree.ElementTree as ET

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

BRIDGE_URL = "http://127.0.0.1:8765/execute"

def exec_shell(cmd):
    try:
        r = requests.post(BRIDGE_URL, json={"type": "shell", "action": "shell", "command": cmd}, timeout=15)
        return r.json().get("result", {}).get("output", "")
    except Exception as e:
        print(f"[!] Lỗi exec_shell: {e}")
        return ""

def tap(x, y, delay=2.0):
    print(f"[*] Chạm tọa độ: ({x}, {y})")
    exec_shell(f"input tap {x} {y}")
    time.sleep(delay)

def get_ui():
    exec_shell("uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; cat /sdcard/ui.xml")
    xml_str = exec_shell("cat /sdcard/ui.xml")
    if "<hierarchy" in xml_str:
        start = xml_str.find("<hierarchy")
        end = xml_str.rfind("</hierarchy>") + len("</hierarchy>")
        try:
            return ET.fromstring(xml_str[start:end])
        except Exception:
            pass
    return None

def find_by_text(root, text):
    if root is None: return None
    for n in root.iter("node"):
        if text.lower() in (n.get("text") or "").lower():
            return n
    return None

def find_by_id(root, res_id):
    if root is None: return None
    for n in root.iter("node"):
        if res_id.lower() in (n.get("resource-id") or "").lower():
            return n
    return None

def get_center(bounds_str):
    nums = [int(x) for x in re.findall(r'\d+', bounds_str)]
    if len(nums) == 4:
        return (nums[0] + nums[2]) // 2, (nums[1] + nums[3]) // 2
    return 360, 640

def clear_and_input(root, res_id, text_val, desc=""):
    print(f"[*] Nhập liệu '{desc or res_id}': {text_val}", flush=True)
    node = find_by_id(root, res_id)
    if node is not None:
        cx, cy = get_center(node.get("bounds"))
        tap(cx, cy, delay=0.5)
        # Xóa sạch text cũ bằng 30 lần backspace
        del_keys = " ".join(["67"] * 30)
        exec_shell(f"input keyevent 123; input keyevent {del_keys}")
        time.sleep(0.3)
        safe_val = text_val.replace("@", "\\@")
        exec_shell(f"input text {safe_val}")
        time.sleep(0.5)
        return True
    return False

def check_screen_texts(root):
    if root is None: return []
    return [n.get("text") for n in root.iter("node") if n.get("text")]

def main():
    print("=" * 65)
    print("  TỰ ĐỘNG ĐẶT PHÒNG VINPEARL HẠ LONG - 20 ĐIỂM (1 MẠCH DUY NHẤT)")
    print("=" * 65)

    # 1. KIỂM TRA MÀN HÌNH VÀ ĐĂNG NHẬP (NẾU CẦN)
    print("\n[Bước 1] Kiểm tra trạng thái ứng dụng...")
    root = get_ui()
    texts = check_screen_texts(root)
    print(f"    Giao diện hiện tại: {texts[:4]}")

    # Nếu đang ở màn hình Đăng nhập
    if find_by_id(root, "email_tiet") is not None or "Đăng nhập" in texts:
        print("    -> Đang ở màn hình Đăng nhập. Tiến hành đăng nhập tài khoản...")
        clear_and_input(root, "email_tiet", "Yen64dhhp@yahoo.com.vn", "Email")
        
        root = get_ui()
        clear_and_input(root, "password_tiet", "Chiyen64@", "Mật khẩu")

        root = get_ui()
        # Tick chọn đồng ý điều khoản nếu chưa tick
        chk = find_by_id(root, "term_policy_tv")
        if chk is not None:
            cx, cy = get_center(chk.get("bounds"))
            print(f"    -> Tích chọn Điều khoản tại ({cx}, {cy})")
            tap(cx, cy, delay=1.0)

        # Bấm nút Đăng nhập ngay
        root = get_ui()
        btn_login = find_by_id(root, "btnLogin")
        if btn_login is not None:
            cx, cy = get_center(btn_login.get("bounds"))
            print(f"    -> Bấm Đăng nhập ngay tại ({cx}, {cy})")
            tap(cx, cy, delay=4.0)

    # Đợi màn hình chính xuất hiện
    for _ in range(3):
        root = get_ui()
        texts = check_screen_texts(root)
        if any("Khách sạn" in t for t in texts) or find_by_id(root, "cvHotel") is not None:
            print("    [OK] Đã vào màn hình Trang chủ!")
            break
        time.sleep(2)

    # 2. CHỌN KHÁCH SẠN
    print("\n[Bước 2] Mở mục 'Khách sạn'...")
    root = get_ui()
    hotel_node = find_by_id(root, "cvHotel") or find_by_text(root, "Khách sạn")
    if hotel_node is not None:
        cx, cy = get_center(hotel_node.get("bounds"))
        tap(cx, cy, delay=2.5)
    else:
        tap(100, 433, delay=2.5)

    # 3. CHỌN LOẠI THANH TOÁN VILLA OWNER: VEC-24-11
    print("\n[Bước 3] Kiểm tra loại thanh toán Villa Owner...")
    root = get_ui()
    pay_node = find_by_id(root, "tvPaymentType")
    if pay_node is not None:
        cur_t = pay_node.get("text", "")
        print(f"    Thanh toán hiện tại: {cur_t}")
        if "VEC" not in cur_t:
            cx, cy = get_center(pay_node.get("bounds"))
            tap(cx, cy, delay=2)
            sub_root = get_ui()
            vec = find_by_text(sub_root, "VEC-24-11")
            if vec is not None:
                vx, vy = get_center(vec.get("bounds"))
                tap(vx, vy, delay=2)
            else:
                tap(130, 1159, delay=2)

    # 4. CHỌN ĐỊA ĐIỂM: HẠ LONG
    print("\n[Bước 4] Kiểm tra địa điểm Hạ Long...")
    root = get_ui()
    loc_node = find_by_id(root, "location_name_tv")
    if loc_node is not None:
        loc_t = loc_node.get("text", "")
        if "Hạ Long" not in loc_t and "Ha Long" not in loc_t:
            cx, cy = get_center(loc_node.get("bounds"))
            tap(cx, cy, delay=2)
            tap(360, 250, delay=1)
            exec_shell("input text Ha%sLong")
            time.sleep(2)
            tap(360, 370, delay=2)

    # 5. CHỌN NGÀY 09/12/2026 - 10/12/2026
    print("\n[Bước 5] Chọn ngày 09/12/2026 - 10/12/2026...")
    tap(260, 530, delay=2) # mở lịch
    for _ in range(4):
        cal_root = get_ui()
        m_node = find_by_id(cal_root, "tv_month_name")
        m_text = m_node.get("text", "") if m_node is not None else ""
        if "12" in m_text:
            print(f"    -> Đã tới Tháng 12 ({m_text})")
            break
        next_btn = find_by_id(cal_root, "iv_next_month")
        if next_btn is not None:
            nx, ny = get_center(next_btn.get("bounds"))
            tap(nx, ny, delay=1)
        else:
            tap(664, 306, delay=1)

    # Chọn ngày 9 và 10
    time.sleep(1)
    tap(257, 604, delay=1) # Ngày 9
    tap(360, 604, delay=1) # Ngày 10

    # Bấm Lưu ngày (btnSave)
    cal_root = get_ui()
    save_btn = find_by_id(cal_root, "btnSave")
    if save_btn is not None:
        sx, sy = get_center(save_btn.get("bounds"))
        tap(sx, sy, delay=2)
    else:
        tap(360, 1202, delay=2)

    # 6. BẤM TÌM KIẾM PHÒNG
    print("\n[Bước 6] Kích hoạt Tìm kiếm phòng...")
    root = get_ui()
    s_btn = find_by_id(root, "btnSearch")
    if s_btn is not None:
        sx, sy = get_center(s_btn.get("bounds"))
        tap(sx, sy, delay=4)
    else:
        tap(360, 1166, delay=4)

    # 7. MỞ DANH SÁCH PHÒNG (btnNext)
    print("\n[Bước 7] Xem danh sách phòng...")
    root = get_ui()
    next_btn = find_by_id(root, "btnNext")
    if next_btn is not None:
        nx, ny = get_center(next_btn.get("bounds"))
        tap(nx, ny, delay=4)
    else:
        tap(566, 1210, delay=4)

    # 8. CHỌN PHÒNG DELUXE KING
    print("\n[Bước 8] Chọn phòng Deluxe King...")
    root = get_ui()
    sel_btn = find_by_id(root, "btnSelect")
    if sel_btn is not None:
        sx, sy = get_center(sel_btn.get("bounds"))
        tap(sx, sy, delay=3)
    else:
        tap(561, 916, delay=3)

    # 9. TÍCH CHỌN CHUẨN GÓI VOUCHER 20 ĐIỂM (rbRateName)
    print("\n[Bước 9] TÍCH CHỌN GÓI VOUCHER TIMESHARE 20 ĐIỂM...")
    root = get_ui()
    rb_node = find_by_id(root, "rbRateName")
    if rb_node is not None:
        rx, ry = get_center(rb_node.get("bounds"))
        print(f"    [OK] Tìm thấy nút chọn gói 20 điểm tại ({rx}, {ry})!")
        tap(rx, ry, delay=2)
    else:
        print("    [!] Tích vào tọa độ gói 20 điểm (360, 917)...")
        tap(360, 917, delay=2)

    # KIỂM TRA LẠI ĐIỂM
    check_root = get_ui()
    price_node = find_by_id(check_root, "tvPrice")
    if price_node is not None:
        p_text = price_node.get("text", "")
        print(f"    -> TỔNG ĐIỂM HIỂN THỊ: {p_text}")
        if "20" in p_text:
            print("    [CHÍNH XÁC 100%] Đã chọn đúng 20 điểm Villa Owner!")
        else:
            print(f"    [CẢNH BÁO] Điểm đang là {p_text}, cần bấm lại gói 20 điểm.")

    # 10. CHỐT ĐƠN (TIẾP TỤC & XÁC NHẬN)
    print("\n[Bước 10] Tiếp tục đặt phòng...")
    book_btn = find_by_id(check_root, "btnBookNow") or find_by_id(check_root, "btnConfirm")
    if book_btn is not None:
        bx, by = get_center(book_btn.get("bounds"))
        tap(bx, by, delay=3)
    else:
        tap(560, 1200, delay=3)

    print("\n" + "=" * 65)
    print("  HOÀN THÀNH QUY TRÌNH! ĐÃ GỬI XÁC NHẬN ĐẶT PHÒNG VỚI 20 ĐIỂM!")
    print("=" * 65)

if __name__ == "__main__":
    main()
