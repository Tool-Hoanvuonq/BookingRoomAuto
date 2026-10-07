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
        self.template_labels: Dict[str, str] = {}

    def prepare_templates(
        self,
        hotels: List[HotelItem],
        booker: BookerProfile,
        arrival_iso: str,
        departure_iso: str,
        user_id: Optional[str],
        villa_owner_id: Optional[str],
        adults: int = 1,
        children: int = 0,
        rooms: int = 1
    ) -> int:
        """
        Dựng sẵn khung template đặt phòng cho tất cả khách sạn được chọn.
        Giúp giảm độ trễ đóng gói JSON khi phát hiện phòng.
        """
        self.cached_templates.clear()
        self.template_labels.clear()
        count = 0
        for h in hotels:
            # Tạo candidate template chuẩn bị sẵn cấu trúc
            dummy_cand = RoomCandidate(
                property_code=h.hotel_code or "PROP_CODE",
                property_id=h.hotel_id,
                hotel_name=h.hotel_name,
                room_type_name="Deluxe King / Twin",
                room_type_code="KDLN",
                room_type_ref_id="",
                rate_plan_code="VCBBCD",
                rate_plan_ref_id="",
                allotment_id="",
                available_quantity=1,
                points_required=20
            )
            tpl = self.booking_service.build_payload(
                candidate=dummy_cand,
                booker=booker,
                arrival_iso=arrival_iso,
                departure_iso=departure_iso,
                user_id=user_id,
                villa_owner_id=villa_owner_id,
                adults=adults,
                children=children,
                rooms=rooms
            )
            key = h.hotel_id or h.hotel_code
            self.cached_templates[key] = tpl
            self.template_labels[key] = h.hotel_name
            count += 1

        logger.info(f"[TemplateManager] Đã chuẩn bị sẵn {count} template trong cache RAM.")
        return count

    def add_candidate_template(
        self,
        candidate: RoomCandidate,
        booker: BookerProfile,
        arrival_iso: str,
        departure_iso: str,
        user_id: Optional[str],
        villa_owner_id: Optional[str],
        adults: int = 1,
        children: int = 0,
        rooms: int = 1
    ):
        """Thêm một template thực tế từ phòng đã tìm thấy."""
        tpl = self.booking_service.build_payload(
            candidate=candidate,
            booker=booker,
            arrival_iso=arrival_iso,
            departure_iso=departure_iso,
            user_id=user_id,
            villa_owner_id=villa_owner_id,
            adults=adults,
            children=children,
            rooms=rooms
        )
        key = f"{candidate.property_code}_{candidate.room_type_code}_{candidate.rate_plan_code}"
        self.cached_templates[key] = tpl
        self.template_labels[key] = f"{candidate.hotel_name} - {candidate.room_type_name} ({candidate.rate_plan_code})"

    def get_template(self, template_key: str) -> Optional[Dict[str, Any]]:
        """Lấy template sẵn có theo key."""
        return self.cached_templates.get(template_key)

    def execute_all_templates_fast(self) -> List[BookingResult]:
        """Bắn toàn bộ booking template hiện có (nếu đã được gán allotment)."""
        results = []
        for hid, tpl in self.cached_templates.items():
            res = self.booking_service.execute_booking(tpl)
            results.append(res)
        return results

