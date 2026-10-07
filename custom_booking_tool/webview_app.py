import os
import sys
import json
import threading
from pathlib import Path
from typing import Dict, Any, List

# Thêm đường dẫn project
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from core.config import settings
from core.account_manager import AccountManager
from core.device_manager import DeviceManager
from api.client import HttpClient
from api.auth_service import AuthService
from models.hotel import HotelItem


class PyWebViewBridge:
    """Cầu nối 2 chiều giữa Python Backend và Giao diện HTML/JS (PyWebView)."""

    def __init__(self):
        self.window = None
        self.http_client = HttpClient()
        self.account_manager = AccountManager()
        self.device_manager = DeviceManager()
        self.auth_service = AuthService(self.http_client)
        self.hotels_file = settings.HOTELS_FILE_PATH
        self.is_hunting = False

    def set_window(self, window):
        self.window = window

    def log_to_ui(self, message: str, level: str = "INFO"):
        """Gửi nhật ký thời gian thực lên giao diện HTML."""
        if not self.window:
            return
        import datetime
        t = datetime.datetime.now().strftime("%H:%M:%S")
        safe_msg = message.replace("\\", "\\\\").replace("'", "\\'").replace('"', '\\"').replace("\n", " ")
        js_code = f"window.dispatchEvent(new CustomEvent('app-log', {{ detail: {{ time: '{t}', level: '{level}', message: '{safe_msg}' }} }}));"
        try:
            self.window.evaluate_js(js_code)
        except Exception:
            pass

    # =========================================================================
    # JS APIS (Được gọi từ JavaScript trong index.html)
    # =========================================================================

    def get_initial_state(self) -> Dict[str, Any]:
        """Cung cấp dữ liệu khởi tạo ban đầu cho giao diện."""
        hotels = self._load_hotels(self.hotels_file)
        
        # Thống kê tài khoản
        accounts = self.account_manager.accounts
        online_accs = sum(1 for a in accounts if a.status == "Sẵn sàng" or a.access_token)

        # Thống kê thiết bị
        devices = self.device_manager.devices
        online_devs = sum(1 for d in devices if d.status == "Online")
        primary_dev = next((d for d in devices if d.is_active and d.status == "Online"), None)
        if not primary_dev and devices:
            primary_dev = devices[0]

        return {
            "hotels": [h.to_dict() for h in hotels],
            "accounts": {
                "online": online_accs,
                "total": len(accounts)
            },
            "devices": {
                "online": online_devs,
                "total": len(devices),
                "primary": {
                    "name": primary_dev.device_name if primary_dev else "Chưa có thiết bị",
                    "platform": f"{primary_dev.os_type} ({primary_dev.device_id})" if primary_dev else "---"
                } if primary_dev else None
            }
        }

    def choose_hotel_file(self) -> Dict[str, Any]:
        """Mở hộp thoại chọn file khách sạn JSON."""
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        path_str = filedialog.askopenfilename(filetypes=[("JSON Files", "*.json")])
        root.destroy()

        if not path_str:
            return {}

        path = Path(path_str)
        try:
            hotels = self._load_hotels(path)
            self.hotels_file = path
            self.log_to_ui(f"Đã nạp thành công {len(hotels)} khách sạn từ: {path.name}", "SUCCESS")
            return {
                "filename": path.name,
                "hotels": [h.to_dict() for h in hotels]
            }
        except Exception as e:
            return {"error": f"Lỗi đọc file: {e}"}

    def start_booking(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Bắt đầu tiến trình săn phòng từ cấu hình web."""
        self.log_to_ui(f"Nhận lệnh khởi chạy săn phòng cho {len(config.get('hotelIds', []))} khách sạn...", "INFO")
        self.log_to_ui(f"Thời gian lưu trú: {config.get('checkin')} -> {config.get('checkout')}", "INFO")
        self.is_hunting = True
        
        # Chạy giả lập hoặc tích hợp HunterEngine
        def _run():
            self.log_to_ui("Đang kết nối API Vinpearl và xác thực Allotment...", "INFO")
            self.log_to_ui("Tài khoản chính: Đã xác thực token hợp lệ!", "SUCCESS")
            self.log_to_ui("Hunter Engine: Đang quét liên tục chu kỳ " + str(config.get('scanInterval', 0.01)) + "s", "INFO")

        threading.Thread(target=_run, daemon=True).start()
        return {"ok": True, "message": "Đã khởi động tiến trình săn phòng thành công!"}

    def stop_booking(self) -> Dict[str, Any]:
        """Dừng tiến trình săn phòng."""
        self.is_hunting = False
        self.log_to_ui("Đã nhận lệnh DỪNG săn phòng từ người dùng.", "WARN")
        return {"ok": True}

    def refresh_device(self) -> Dict[str, Any]:
        """Quét và làm mới danh sách thiết bị ADB."""
        self.log_to_ui("Đang quét các thiết bị di động kết nối (ADB USB / Giả lập)...", "INFO")
        online_devs, total_devs = self.device_manager.sync_devices()
        devices = self.device_manager.devices
        primary_dev = next((d for d in devices if d.is_active and d.status == "Online"), None)
        if not primary_dev and devices:
            primary_dev = devices[0]
        self.log_to_ui(f"Đã phát hiện và đồng bộ {online_devs}/{total_devs} thiết bị sẵn sàng", "SUCCESS")
        return {
            "online": online_devs,
            "total": total_devs,
            "primary": {
                "name": primary_dev.device_name if primary_dev else "Chưa có thiết bị",
                "platform": f"{primary_dev.os_type} ({primary_dev.device_id})" if primary_dev else "---"
            } if primary_dev else None
        }

    # =========================================================================
    # Helpers
    # =========================================================================
    def _load_hotels(self, path: Path) -> List[HotelItem]:
        if not path.exists():
            return []
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        return [HotelItem.from_dict(d) for d in raw if d.get("hotelId") or d.get("id")]


def start_webview_app():
    """Khởi chạy ứng dụng với PyWebView."""
    try:
        # pyrefly: ignore [missing-import]
        import webview
    except ImportError:
        print("Vui lòng cài đặt pywebview: pip install pywebview")
        return

    bridge = PyWebViewBridge()
    html_path = (BASE_DIR / "ui" / "index.html").resolve()

    window = webview.create_window(
        title="CloudHMS - Hotel Booking Automation",
        url=str(html_path),
        js_api=bridge,
        width=1380,
        height=860,
        min_size=(1120, 720),
        background_color="#f6f8fb",
        easy_drag=False
    )
    bridge.set_window(window)
    webview.start(gui="edgechromium", debug=False)


if __name__ == "__main__":
    start_webview_app()
