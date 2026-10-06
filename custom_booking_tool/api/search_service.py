import logging
from typing import Dict, Any, List, Optional
from api.constants import SEARCH_ROOM_URL
from api.client import HttpClient
from models.hotel import RoomCandidate

logger = logging.getLogger("SearchService")


class SearchService:
    """Quét và kiểm tra tình trạng phòng trống tại khách sạn."""

    def __init__(self, http_client: HttpClient):
        self.http_client = http_client

    def search_hotel_availability(
        self,
        property_code: str,
        property_id: str,
        hotel_name: str,
        arrival_date: str,
        departure_date: str,
        user_id: str,
        villa_owner_id: str,
        adults: int = 1,
        children: int = 0,
        rooms: int = 1
    ) -> List[RoomCandidate]:
        """
        Gửi yêu cầu quét phòng trống và trả về danh sách ứng viên phòng khả dụng.
        """
        # Đảm bảo định dạng YYYY-MM-DD
        arr_clean = arrival_date.split("T")[0]
        dep_clean = departure_date.split("T")[0]

        payload = {
            "pageIndex": 0,
            "pageSize": 1000,
            "propertyCode": property_code,
            "request": {
                "arrivalDate": arr_clean,
                "departureDate": dep_clean,
                "benefitTypeString": "",
                "includePoint": True,
                "isSkPromotion": True,
                "propertyID": property_id,
                "requestorId": user_id or "",
                "villaOwnerId": villa_owner_id or "",
                "roomOccupancies": [
                    {
                        "roomIndex": 0,
                        "indexOf": 0,
                        "numberOfAdult": adults,
                        "numberOfChild": children,
                        "numberOfInfant": 0,
                        "totalOccupancy": adults + children,
                        "totalQuantity": rooms
                    }
                ]
            }
        }

        try:
            resp = self.http_client.post(
                url=SEARCH_ROOM_URL,
                json=payload,
                timeout=12
            )

            if resp.status_code != 200:
                logger.debug(f"[Search] {hotel_name} HTTP {resp.status_code}")
                return []

            res_json = resp.json()
            return self._parse_candidates(res_json, property_code, property_id, hotel_name)

        except Exception as e:
            logger.debug(f"[Search] Lỗi quét {hotel_name}: {e}")
            return []

    def _parse_candidates(
        self,
        res_json: Dict[str, Any],
        property_code: str,
        property_id: str,
        hotel_name: str
    ) -> List[RoomCandidate]:
        """Phân tích JSON phản hồi để lọc ra tất cả các phòng còn allotment > 0."""
        candidates: List[RoomCandidate] = []
        data = res_json.get("data", {})
        properties = data.get("properties", []) if isinstance(data, dict) else []

        for p in properties:
            p_code = p.get("code") or property_code
            p_id = p.get("id") or property_id
            room_types = p.get("roomTypes", [])

            for rt in room_types:
                rt_name = rt.get("name", "")
                rt_code = rt.get("code", "")
                rt_ref = rt.get("refId", "")
                rate_plans = rt.get("ratePlans", [])

                for rp in rate_plans:
                    rp_code = rp.get("code", "")
                    rp_ref = rp.get("refId", "")
                    total_amount = float(rp.get("totalAmount", 0) or 0)
                    points = int(rp.get("totalPoint") or rp.get("averagePoint") or 0)
                    allotments = rp.get("allotments", [])

                    for alt in allotments:
                        qty = alt.get("availableQuantity", 0) or alt.get("allotment", 0) or alt.get("quantity", 0)
                        if qty > 0:
                            alt_id = alt.get("id") or alt.get("allotmentId", "")
                            stay_date = alt.get("stayDate", "")

                            candidate = RoomCandidate(
                                property_code=p_code,
                                property_id=p_id,
                                hotel_name=hotel_name,
                                room_type_name=rt_name,
                                room_type_code=rt_code,
                                room_type_ref_id=rt_ref,
                                rate_plan_code=rp_code,
                                rate_plan_ref_id=rp_ref,
                                allotment_id=alt_id,
                                available_quantity=qty,
                                points_required=points,
                                total_amount=total_amount,
                                stay_dates=[stay_date] if stay_date else []
                            )
                            candidates.append(candidate)

        return candidates
