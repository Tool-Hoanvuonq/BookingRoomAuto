"""
Khởi chạy ứng dụng CloudHMS với Giao diện PyWebView (HTML5/CSS3).
"""
import sys
from pathlib import Path

# Thêm thư mục mã nguồn vào sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent / "custom_booking_tool"))

if __name__ == "__main__":
    # pyrefly: ignore [missing-import]
    from webview_app import start_webview_app
    start_webview_app()
