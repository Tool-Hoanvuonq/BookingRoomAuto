import os
import sys
from pathlib import Path
from typing import Dict, Any

# Đường dẫn thư mục gốc ứng dụng:
# - Nuitka --onefile: sys.executable trỏ vào %TEMP%\onefile_xxx, còn sys.argv[0] / NUITKA_ONEFILE_BINARY mới là thư mục thật chứa .exe!
# - PyInstaller --onefile: sys.executable trỏ đúng thư mục chứa .exe.
if getattr(sys, "frozen", False) or "__compiled__" in globals() or os.environ.get("NUITKA_ONEFILE_BINARY"):
    _real_exe = os.environ.get("NUITKA_ONEFILE_BINARY") or (sys.argv[0] if sys.argv else "") or sys.executable
    BASE_DIR = Path(_real_exe).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Nạp file .env nếu tồn tại
env_file = BASE_DIR / ".env"
if not env_file.exists():
    env_example = BASE_DIR / ".env.example"
    if env_example.exists():
        env_file = env_example

if env_file.exists():
    try:
        from dotenv import load_dotenv
        load_dotenv(env_file)
    except ImportError:
        with open(env_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip())


class AppConfig:
    """Cấu hình ứng dụng và tham số mặc định."""
    BASE_DIR: Path = BASE_DIR
    DATA_DIR: Path = DATA_DIR

    # Tài khoản mặc định
    DEFAULT_USERNAME: str = os.getenv("VINPEARL_USERNAME", "soinguyenthi1968@gmail.com")
    DEFAULT_PASSWORD: str = os.getenv("VINPEARL_PASSWORD", "")

    # Ngày lưu trú mặc định (Định dạng ISO)
    DEFAULT_CHECKIN_ISO: str = os.getenv("CHECKIN_ISO", "2026-02-09T00:00:00.0000000Z")
    DEFAULT_CHECKOUT_ISO: str = os.getenv("CHECKOUT_ISO", "2026-02-10T00:00:00.0000000Z")

    # Số lượng khách & phòng
    DEFAULT_ADULTS: int = int(os.getenv("NUMBER_OF_ADULTS", "1"))
    DEFAULT_CHILDREN: int = int(os.getenv("NUMBER_OF_CHILDREN", "0"))
    DEFAULT_ROOMS: int = int(os.getenv("NUMBER_OF_ROOMS", "1"))
    DEFAULT_VILLA_OWNER_ID: str = os.getenv("VILLA_OWNER_ID", "")

    # Thông số Hunter Engine & Điểm Villa
    DEFAULT_SCAN_INTERVAL: float = float(os.getenv("SCAN_INTERVAL_SEC", "0.01"))
    DEFAULT_MAX_CONCURRENT: int = int(os.getenv("MAX_WORKERS", "25"))
    DEFAULT_ULTRA_FAST: bool = True
    POINTS_PER_ROOM_NIGHT: int = int(os.getenv("POINTS_PER_ROOM_NIGHT", "20"))

    # Captcha Service (reCAPTCHA Enterprise)
    CAPTCHA_PROVIDER: str = os.getenv("CAPTCHA_PROVIDER", "anticaptcha")
    CAPTCHA_API_KEY: str = os.getenv("CAPTCHA_API_KEY", "")

    # Đường dẫn file dữ liệu
    HOTELS_FILE_PATH: Path = DATA_DIR / "hotels_basic.json"
    TOKEN_CACHE_FILE: Path = DATA_DIR / "session_tokens.json"

    # Thông tin người đặt phòng (Booker Profile)
    BOOKER_FIRST_NAME: str = os.getenv("BOOKER_FIRST_NAME", "Minh")
    BOOKER_LAST_NAME: str = os.getenv("BOOKER_LAST_NAME", "Tran")
    BOOKER_EMAIL: str = os.getenv("BOOKER_EMAIL", "soinguyenthi1968@gmail.com")
    BOOKER_PHONE: str = os.getenv("BOOKER_PHONE", "0901234567")


settings = AppConfig()
