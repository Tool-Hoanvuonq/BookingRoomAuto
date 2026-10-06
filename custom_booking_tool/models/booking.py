from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List


@dataclass
class BookerProfile:
    """Thông tin cá nhân người đại diện đặt phòng."""
    first_name: str = "Minh"
    last_name: str = "Tran"
    email: str = ""
    phone: str = ""
    nationality: str = "VN"
    gender: str = "other"


@dataclass
class BookingResult:
    """Kết quả trả về sau khi thực thi lệnh đặt phòng."""
    is_success: bool
    status_code: str
    message: str
    reservation_number: Optional[str] = None
    raw_response: Dict[str, Any] = field(default_factory=dict)
