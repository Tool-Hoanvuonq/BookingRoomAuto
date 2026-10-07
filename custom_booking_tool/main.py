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

def main():
    """Khởi chạy ứng dụng Đặt phòng tự động Vinpearl & CloudHMS."""
    app = MainWindow()
    app.mainloop()

if __name__ == "__main__":
    main()
