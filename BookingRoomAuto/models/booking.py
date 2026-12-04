from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List


@dataclass
class BookerProfile:
    """Thông tin cá nhân người đại diện đặt phòng (Booker) và khách lưu trú (Guest)."""
    first_name: str = "Tan Thinh"
    last_name: str = "Huynh"
    email: str = "huynhsonghuong1604@gmail.com"
    phone: str = "0908072486"
    guest_first_name: str = "s"
    guest_last_name: str = "t"
    guest_email: str = "abc@gmail.com"
    guest_phone: str = "09067967678"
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
