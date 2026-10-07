from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any


@dataclass
class HotelItem:
    """Thông tin khách sạn."""
    hotel_id: str
    hotel_name: str
    hotel_code: str = ""
    location_id: str = ""
    location_name: str = ""
    url_slug: str = ""
    display_code: str = ""
    is_selected: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "hotelId": self.hotel_id,
            "hotelName": self.hotel_name,
            "hotelCode": self.hotel_code,
            "locationId": self.location_id,
            "locationName": self.location_name,
            "urlSlug": self.url_slug,
            "displayCode": self.display_code
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "HotelItem":
        return cls(
            hotel_id=data.get("hotelId", data.get("hotel_id", "")),
            hotel_name=data.get("hotelName", data.get("hotel_name", "")),
            hotel_code=data.get("hotelCode", data.get("hotel_code", "")),
            location_id=data.get("locationId", data.get("location_id", "")),
            location_name=data.get("locationName", data.get("location_name", "")),
            url_slug=data.get("urlSlug", data.get("url_slug", "")),
            display_code=data.get("displayCode", data.get("display_code", "")),
            is_selected=data.get("isSelected", data.get("is_selected", False))
        )



@dataclass
class AllotmentItem:
    """Thông tin xuất phòng allotment."""
    allotment_id: str
    quantity: int
    stay_date: str = ""


@dataclass
class RoomCandidate:
    """Ứng viên phòng trống được phát hiện."""
    property_code: str
    property_id: str
    hotel_name: str
    room_type_name: str
    room_type_code: str
    room_type_ref_id: str
    rate_plan_code: str
    rate_plan_ref_id: str
    allotment_id: str
    available_quantity: int
    points_required: int = 0
    total_amount: float = 0.0
    stay_dates: List[str] = field(default_factory=list)
