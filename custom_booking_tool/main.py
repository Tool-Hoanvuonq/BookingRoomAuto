import sys
import logging
from pathlib import Path

# Thêm đường dẫn thư mục custom_booking_tool vào sys.path để import dễ dàng
CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

# Cấu hình logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
    datefmt="%H:%M:%S"
)

import ctypes
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

from ui.app_window import MainWindow

def ensure_bridge_server():
    """Đảm bảo máy chủ cầu nối Ký Duyệt (Bridge Server) luôn chạy ngầm."""
    import requests, subprocess
    try:
        requests.get("http://127.0.0.1:8765/", timeout=1)
    except Exception:
        bridge_script = CURRENT_DIR.parent / "bridge_server.py"
        if bridge_script.exists():
            subprocess.Popen([sys.executable, str(bridge_script)], creationflags=0x08000000)

def main():
    """Khởi chạy ứng dụng Đặt phòng tự động Vinpearl & CloudHMS."""
    ensure_bridge_server()
    app = MainWindow()
    app.mainloop()

if __name__ == "__main__":
    main()
