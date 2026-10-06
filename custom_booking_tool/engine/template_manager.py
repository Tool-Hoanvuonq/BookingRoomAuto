import logging
from typing import Dict, Any, List, Optional, Callable
from models.hotel import HotelItem, RoomCandidate
from models.booking import BookerProfile, BookingResult
from api.booking_service import BookingService
from api.owner_service import VillaOwnerService

logger = logging.getLogger("TemplateManager")


class BookingTemplateManager:
    """Quản lý các template đặt phòng được dựng sẵn trong RAM để bắn lệnh tốc độ cao."""

    def __init__(self, booking_service: BookingService, owner_service: VillaOwnerService):
        self.booking_service = booking_service
        self.owner_service = owner_service
        self.cached_templates: Dict[str, Dict[str, Any]] = {}

    def prepare_templates(
        self,
        hotels: List[HotelItem],
        booker: BookerProfile,
        arrival_iso: str,
        departure_iso: str,
        user_id: Optional[str],
        villa_owner_id: Optional[str],
        adults: int = 1,
        children: int = 0
    ) -> int:
        """
        Dựng sẵn khung template đặt phòng cho tất cả khách sạn được chọn.
        Giúp giảm độ trễ đóng gói JSON khi phát hiện phòng.
        """
        self.cached_templates.clear()
        count = 0
        for h in hotels:
            # Tạo dummy candidate template để chuẩn bị sẵn cấu trúc
            dummy_cand = RoomCandidate(
                property_code=h.hotel_code or "PROP_CODE",
                property_id=h.hotel_id,
                hotel_name=h.hotel_name,
                room_type_name="TEMPLATE_ROOM",
                room_type_code="STD",
                room_type_ref_id="",
                rate_plan_code="RO",
                rate_plan_ref_id="",
                allotment_id="",
                available_quantity=1
            )
            tpl = self.booking_service.build_payload(
                candidate=dummy_cand,
                booker=booker,
                arrival_iso=arrival_iso,
                departure_iso=departure_iso,
                user_id=user_id,
                villa_owner_id=villa_owner_id,
                adults=adults,
                children=children
            )
            self.cached_templates[h.hotel_id] = tpl
            count += 1

        logger.info(f"[TemplateManager] Đã chuẩn bị sẵn {count} template trong cache RAM.")
        return count

    def get_template(self, hotel_id: str) -> Optional[Dict[str, Any]]:
        """Lấy template sẵn có theo hotel_id."""
        return self.cached_templates.get(hotel_id)

    def execute_all_templates_fast(self) -> List[BookingResult]:
        """Bắn toàn bộ booking template hiện có (nếu đã được gán allotment)."""
        results = []
        for hid, tpl in self.cached_templates.items():
            res = self.booking_service.execute_booking(tpl)
            results.append(res)
        return results
