"""
GUI Entry point - Tương thích ngược.
Khởi chạy MainWindow từ module ui.app_window mới chuẩn hóa.
"""
import sys
from pathlib import Path

# Đảm bảo đường dẫn module
CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

from ui.app_window import MainWindow

def main():
    app = MainWindow()
    app.mainloop()

if __name__ == "__main__":
    main()
