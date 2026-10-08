import os
from pathlib import Path

# Load .env nếu có python-dotenv
BASE_DIR = Path(__file__).resolve().parent
env_file = BASE_DIR / ".env"

if env_file.exists():
    try:
        from dotenv import load_dotenv
        load_dotenv(env_file)
    except ImportError:
        with open(env_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    os.environ.setdefault(key.strip(), val.strip())

class Settings:
    """Class cấu hình tự động đọc từ biến môi trường .env."""
    
    VINPEARL_USERNAME: str = os.getenv("VINPEARL_USERNAME", "soinguyenthi1968@gmail.com")
    VINPEARL_PASSWORD: str = os.getenv("VINPEARL_PASSWORD", "")

    HOTEL_CODE: str = os.getenv("HOTEL_CODE", "VPRSLNT")
    HOTEL_ID: str = os.getenv("HOTEL_ID", "24386cea-907e-93d5-0755-b4b1d8f5858a")
    HOTEL_NAME: str = os.getenv("HOTEL_NAME", "Vinpearl Beachfront Nha Trang")
    ARRIVAL_DATE: str = os.getenv("ARRIVAL_DATE", "2026-02-09")
    DEPARTURE_DATE: str = os.getenv("DEPARTURE_DATE", "2026-02-10")
    NUMBER_OF_ADULTS: int = int(os.getenv("NUMBER_OF_ADULTS", "2"))
    NUMBER_OF_CHILDREN: int = int(os.getenv("NUMBER_OF_CHILDREN", "0"))

    # Booker Info
    BOOKER_FIRST_NAME: str = os.getenv("BOOKER_FIRST_NAME", "Minh")
    BOOKER_LAST_NAME: str = os.getenv("BOOKER_LAST_NAME", "Tran")
    BOOKER_EMAIL: str = os.getenv("BOOKER_EMAIL", "soinguyenthi1968@gmail.com")
    BOOKER_PHONE: str = os.getenv("BOOKER_PHONE", "0901234567")

    # Captcha Settings
    CAPTCHA_API_KEY: str = os.getenv("CAPTCHA_API_KEY", "1a9fcacc3b4b954c5a5a64811fb0b769")
    CAPTCHA_PROVIDER: str = os.getenv("CAPTCHA_PROVIDER", "anticaptcha")

    # Engine Settings
    MAX_WORKERS: int = int(os.getenv("MAX_WORKERS", "10"))
    SCAN_INTERVAL_SEC: float = float(os.getenv("SCAN_INTERVAL_SEC", "0.05"))
    AUTO_BOOK_ON_FOUND: bool = os.getenv("AUTO_BOOK_ON_FOUND", "true").lower() in ("true", "1", "yes")
    MAX_BOOKING_RETRIES: int = int(os.getenv("MAX_BOOKING_RETRIES", "5"))

settings = Settings()
