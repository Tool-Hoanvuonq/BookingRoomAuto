import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional
try:
    from core.config import settings
except ImportError:
    from custom_booking_tool.core.config import settings

logger = logging.getLogger("SettingsManager")
SETTINGS_FILE = settings.DATA_DIR / "app_settings.json"


class SettingsManager:
    """Quản lý lưu và nạp lại toàn bộ thông số cấu hình đặt phòng (Auto-Save & Restore)."""

    @staticmethod
    def load_settings() -> Dict[str, Any]:
        """Đọc file cấu hình đã lưu."""
        if not SETTINGS_FILE.exists():
            return {}
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"[SettingsManager] Lỗi đọc app_settings.json: {e}")
            return {}

    @staticmethod
    def save_settings(data: Dict[str, Any]):
        """Ghi đè file cấu hình."""
        try:
            SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.warning(f"[SettingsManager] Lỗi ghi app_settings.json: {e}")
