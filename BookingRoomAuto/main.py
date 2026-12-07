import sys
import logging
import ctypes
from pathlib import Path

# Thêm đường dẫn thư mục BookingRoomAuto vào sys.path để import dễ dàng
CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
    datefmt="%H:%M:%S",
)

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def ensure_bridge_server():
    """Đảm bảo máy chủ cầu nối Ký Duyệt (Bridge Server) luôn chạy ngầm."""
    import requests
    import subprocess
    try:
        r = requests.get("http://127.0.0.1:8765/devices", timeout=1)
        if r.status_code == 200:
            return
    except Exception:
        pass
    bridge_script = CURRENT_DIR / "bridge" / "bridge_server.py"
    if bridge_script.exists():
        subprocess.Popen(
            [sys.executable, str(bridge_script)],
            cwd=str(bridge_script.parent),
            creationflags=0x08000000,
        )


def main():
    """Khởi chạy BookingRoomAuto (PyQt5 Edition)."""
    from PyQt5.QtWidgets import QApplication
    from PyQt5.QtCore import Qt
    from ui_qt.theme import apply_app_palette, install_theme_dialog_filter
    from ui_qt.main_window import BookingMainWindow
    from core.security_guard import start_security_guard

    start_security_guard()
    ensure_bridge_server()

    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    apply_app_palette(app, "dark")
    install_theme_dialog_filter(app)

    win = BookingMainWindow()
    win.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
