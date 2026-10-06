import sys
from pathlib import Path

# Thêm custom_booking_tool vào sys.path
tool_dir = Path(__file__).resolve().parent / "custom_booking_tool"
if str(tool_dir) not in sys.path:
    sys.path.insert(0, str(tool_dir))

# pyrefly: ignore [missing-import]
from main import main

if __name__ == "__main__":
    main()
