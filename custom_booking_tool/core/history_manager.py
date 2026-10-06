import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
from core.config import settings

logger = logging.getLogger("HistoryManager")


class BookingRecord:
    """Mô hình lưu trữ một lượt đặt phòng (thành công hoặc thất bại)."""

    def __init__(
        self,
        id: str,
        timestamp: str,
        hotel_name: str,
        hotel_code: str,
        reservation_number: Optional[str],
        is_success: bool,
        status_code: str,
        message: str,
        booker_name: str = "",
        booker_phone: str = "",
        stay_dates: str = "",
        account_used: str = "",
        raw_data: Optional[Dict[str, Any]] = None
    ):
        self.id = id
        self.timestamp = timestamp
        self.hotel_name = hotel_name
        self.hotel_code = hotel_code
        self.reservation_number = reservation_number
        self.is_success = is_success
        self.status_code = status_code
        self.message = message
        self.booker_name = booker_name
        self.booker_phone = booker_phone
        self.stay_dates = stay_dates
        self.account_used = account_used
        self.raw_data = raw_data or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "timestamp": self.timestamp,
            "hotel_name": self.hotel_name,
            "hotel_code": self.hotel_code,
            "reservation_number": self.reservation_number,
            "is_success": self.is_success,
            "status_code": self.status_code,
            "message": self.message,
            "booker_name": self.booker_name,
            "booker_phone": self.booker_phone,
            "stay_dates": self.stay_dates,
            "account_used": self.account_used,
            "raw_data": self.raw_data
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BookingRecord":
        return cls(
            id=data.get("id", ""),
            timestamp=data.get("timestamp", ""),
            hotel_name=data.get("hotel_name", ""),
            hotel_code=data.get("hotel_code", ""),
            reservation_number=data.get("reservation_number"),
            is_success=data.get("is_success", False),
            status_code=data.get("status_code", ""),
            message=data.get("message", ""),
            booker_name=data.get("booker_name", ""),
            booker_phone=data.get("booker_phone", ""),
            stay_dates=data.get("stay_dates", ""),
            account_used=data.get("account_used", ""),
            raw_data=data.get("raw_data", {})
        )


class HistoryManager:
    """Quản lý và lưu trữ lịch sử đặt phòng (Booking History Tracker)."""

    def __init__(self, data_file: Optional[Path] = None):
        self.data_file = data_file or (settings.DATA_DIR / "booking_history.json")
        self.records: List[BookingRecord] = []
        self.load_history()

    def load_history(self) -> List[BookingRecord]:
        if not self.data_file.exists():
            self.records = []
            return self.records

        try:
            with open(self.data_file, "r", encoding="utf-8") as f:
                raw_list = json.load(f)
            self.records = [BookingRecord.from_dict(it) for it in raw_list]
        except Exception as e:
            logger.error(f"[HistoryManager] Lỗi đọc booking_history.json: {e}")
            self.records = []

        return self.records

    def save_history(self):
        try:
            self.data_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.data_file, "w", encoding="utf-8") as f:
                json.dump([r.to_dict() for r in self.records], f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"[HistoryManager] Lỗi lưu booking_history.json: {e}")

    def add_record(
        self,
        hotel_name: str,
        hotel_code: str,
        reservation_number: Optional[str],
        is_success: bool,
        status_code: str,
        message: str,
        booker_name: str = "",
        booker_phone: str = "",
        stay_dates: str = "",
        account_used: str = "",
        raw_data: Optional[Dict[str, Any]] = None
    ) -> BookingRecord:
        """Ghi nhận một đơn đặt phòng mới vào lịch sử."""
        rec_id = f"BK_{int(datetime.now().timestamp() * 1000)}"
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        record = BookingRecord(
            id=rec_id,
            timestamp=now_str,
            hotel_name=hotel_name,
            hotel_code=hotel_code,
            reservation_number=reservation_number,
            is_success=is_success,
            status_code=status_code,
            message=message,
            booker_name=booker_name,
            booker_phone=booker_phone,
            stay_dates=stay_dates,
            account_used=account_used,
            raw_data=raw_data
        )

        # Chèn lên đầu danh sách để thấy mới nhất
        self.records.insert(0, record)
        self.save_history()
        return record

    def clear_all(self):
        """Xóa toàn bộ lịch sử."""
        self.records.clear()
        self.save_history()
