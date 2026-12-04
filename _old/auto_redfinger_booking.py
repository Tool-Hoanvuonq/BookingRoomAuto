import sys
sys.stdout.reconfigure(encoding='utf-8')
import requests
import time
import xml.etree.ElementTree as ET

BRIDGE_URL = "http://127.0.0.1:8765/execute"

def run_shell(cmd):
    resp = requests.post(BRIDGE_URL, json={"type": "shell", "command": cmd}, timeout=15)
    return resp.json().get("result", {}).get("output", "")

def tap(x, y, delay=1.5):
    print(f"[*] Tap: ({x}, {y})")
    run_shell(f"input tap {x} {y}")
    time.sleep(delay)

def dump_ui():
    run_shell("uiautomator dump /sdcard/ui.xml")
    xml_data = run_shell("cat /sdcard/ui.xml")
    try:
        return ET.fromstring(xml_data)
    except Exception:
        return None

def find_node_by_text(root, text, partial=True):
    if root is None: return None
    for n in root.iter("node"):
        t = n.get("text", "")
        if partial and text.lower() in t.lower():
            return n
        elif not partial and text.lower() == t.lower():
            return n
    return None

def find_node_by_id(root, res_id):
    if root is None: return None
    for n in root.iter("node"):
        if res_id in n.get("resource-id", ""):
            return n
    return None

def get_center(bounds_str):
    # format: [x1,y1][x2,y2]
    import re
    m = re.findall(r'\d+', bounds_str)
    if len(m) == 4:
        x1, y1, x2, y2 = map(int, m)
        return (x1 + x2) // 2, (y1 + y2) // 2
    return 360, 640

def main():
    print("=== BAT DAU QUY TRINH DAT PHONG TUDONG TREN REDFINGER ===")
    
    # 1. Mo app
    run_shell("am start -n net.cloudhms.booking.vinpearl/net.cloudhms.hmscore.feature.MainActivity")
    time.sleep(2)
    
    # 2. Bam vao Khach san
    root = dump_ui()
    node = find_node_by_text(root, "Khách sạn")
    if node is not None:
        cx, cy = get_center(node.get("bounds"))
        print(f"[OK] Tim thay 'Khach san' tai ({cx}, {cy})")
        tap(cx, cy, delay=2.5)
    else:
        print("[!] Khong tim thay 'Khach san', bam mac dinh (100, 433)")
        tap(100, 433, delay=2.5)

    # 3. Kiem tra loai thanh toan (Chon VEC-24-11)
    root = dump_ui()
    payment_node = find_node_by_id(root, "tvPaymentType")
    if payment_node is not None:
        cur_type = payment_node.get("text", "")
        print(f"[*] Loai thanh toan hien tai: {cur_type}")
        if "VEC" not in cur_type:
            cx, cy = get_center(payment_node.get("bounds"))
            tap(cx, cy, delay=2)
            # Chon VEC-24-11
            sub_root = dump_ui()
            vec_node = find_node_by_text(sub_root, "VEC-24-11")
            if vec_node is not None:
                vx, vy = get_center(vec_node.get("bounds"))
                print(f"[OK] Chon VEC-24-11 tai ({vx}, {vy})")
                tap(vx, vy, delay=2)
            else:
                tap(130, 1159, delay=2)

    # 4. Chon dia diem: Ha Long
    root = dump_ui()
    loc_node = find_node_by_id(root, "location_name_tv")
    if loc_node is not None:
        loc_text = loc_node.get("text", "")
        print(f"[*] Dia diem hien tai: {loc_text}")
        if "Hạ Long" not in loc_text and "Ha Long" not in loc_text:
            cx, cy = get_center(loc_node.get("bounds"))
            tap(cx, cy, delay=2)
            # go Ha Long
            run_shell("input tap 360 250")
            time.sleep(1)
            run_shell("input text Ha%sLong")
            time.sleep(2)
            res_root = dump_ui()
            hl_node = find_node_by_text(res_root, "Hạ Long")
            if hl_node is not None:
                hx, hy = get_center(hl_node.get("bounds"))
                tap(hx, hy, delay=2)
            else:
                tap(360, 370, delay=2)

    print("[SUCCESS] Hoan thanh buoc chon Khach san va Loai diem!")

if __name__ == "__main__":
    main()
