import sys
import ctypes
from pathlib import Path

# Bật chế độ High-DPI chuẩn Windows để font chữ sắc nét 100%, không bị mờ/nhòe
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

# Thêm custom_booking_tool vào sys.path
tool_dir = Path(__file__).resolve().parent / "custom_booking_tool"
if str(tool_dir) not in sys.path:
    sys.path.insert(0, str(tool_dir))

# pyrefly: ignore [missing-import]
from main import main

if __name__ == "__main__":
    main()
