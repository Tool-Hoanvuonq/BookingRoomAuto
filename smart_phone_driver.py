import requests
import time
import xml.etree.ElementTree as ET
from typing import Optional, Tuple, Dict, Any, List

BRIDGE_URL = "http://127.0.0.1:8765/execute"

class SmartPhoneDriver:
    """
    Trình điều khiển Phone Thông Minh kết nối 2 chiều Redfinger qua Bridge Server.
    Định vị phần tử bằng ngữ nghĩa (ID, Text, Class) - Tuyệt đối không click tọa độ mù!
    """

    def __init__(self, bridge_url: str = BRIDGE_URL):
        self.bridge_url = bridge_url

    def exec_shell(self, cmd: str, timeout: int = 15) -> str:
        """Gửi lệnh shell tới Redfinger qua Bridge."""
        try:
            r = requests.post(self.bridge_url, json={
                "action": "shell",
                "type": "shell",
                "command": cmd
            }, timeout=timeout)
            return r.json().get("result", {}).get("output", "")
        except Exception as e:
            print(f"[!] Lỗi kết nối Bridge: {e}")
            return ""

    def dump_hierarchy(self) -> Optional[ET.Element]:
        """Lấy toàn bộ cây giao diện (UI Tree) hiện tại của màn hình."""
        out = self.exec_shell("uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; cat /sdcard/ui.xml")
        if not out or "<hierarchy" not in out:
            # Thu lay file da dump
            out = self.exec_shell("cat /sdcard/ui.xml")
        
        if "<hierarchy" in out:
            try:
                # Cat lay dung xml neu co rac
                start = out.find("<hierarchy")
                end = out.rfind("</hierarchy>") + len("</hierarchy>")
                return ET.fromstring(out[start:end])
            except Exception as e:
                print(f"[!] Lỗi parse UI XML: {e}")
        return None

    def find_element(self, text: Optional[str] = None, res_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Tìm phần tử theo Text hoặc Resource-ID.
        Trả về {text, id, bounds, center: (cx, cy)}
        """
        root = self.dump_hierarchy()
        if root is None:
            return None

        for node in root.iter("node"):
            n_text = node.attrib.get("text", "").strip()
            n_id = node.attrib.get("resource-id", "").strip()
            bounds = node.attrib.get("bounds", "")

            # Kiem tra tieu chi
            matched = False
            if text and text.lower() in n_text.lower():
                matched = True
            elif res_id and res_id.lower() in n_id.lower():
                matched = True

            if matched and bounds:
                # Parse bounds "[x1,y1][x2,y2]"
                import re
                m = re.match(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", bounds)
                if m:
                    x1, y1, x2, y2 = map(int, m.groups())
                    cx = (x1 + x2) // 2
                    cy = (y1 + y2) // 2
                    return {
                        "text": n_text,
                        "resource_id": n_id,
                        "bounds": bounds,
                        "center": (cx, cy)
                    }
        return None

    def click_element(self, text: Optional[str] = None, res_id: Optional[str] = None, desc: str = "") -> bool:
        """Tìm phần tử và click chính xác 100% vào tâm của nó."""
        name = desc or text or res_id or "Phần tử"
        print(f"[*] Đang tìm '{name}' trên màn hình...")
        
        elem = self.find_element(text=text, res_id=res_id)
        if elem:
            cx, cy = elem["center"]
            print(f"[+] Tìm thấy '{name}' (ID: {elem['resource_id']}) tại tâm ({cx}, {cy}). Bấm ngay!")
            self.exec_shell(f"input tap {cx} {cy}")
            time.sleep(1)
            return True
        else:
            print(f"[-] Không tìm thấy '{name}' trên màn hình hiện tại!")
            return False

    def input_text_into(self, res_id: str, text_value: str, desc: str = "") -> bool:
        """Click vào ô nhập liệu rồi nhập văn bản."""
        name = desc or res_id
        if self.click_element(res_id=res_id, desc=f"Ô nhập {name}"):
            time.sleep(0.5)
            # Xoa noi dung cu neu co bang backspace
            self.exec_shell("input keyevent 123") # MOVE_END
            self.exec_shell("input text " + text_value)
            print(f"[+] Đã nhập dữ liệu vào '{name}' thành công.")
            return True
        return False

    def get_all_screen_texts(self) -> List[str]:
        """Lấy tất cả các đoạn text đang xuất hiện trên màn hình."""
        root = self.dump_hierarchy()
        if root is None:
            return []
        texts = []
        for node in root.iter("node"):
            t = node.attrib.get("text", "").strip()
            if t and t not in texts:
                texts.append(t)
        return texts

# Khởi tạo singleton
phone_driver = SmartPhoneDriver()

if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    print("=== TEST KẾT NỐI SMART PHONE DRIVER ===")
    texts = phone_driver.get_all_screen_texts()
    print(f"-> Số đoạn text trên màn hình: {len(texts)}")
    for t in texts:
        print(f"   * {t}")
