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
        user_id: str = "",
        villa_owner_id: str = "",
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

        # Xây dựng roomOccupancies chuẩn theo logic tool gốc
        room_occupancies = []
        for i in range(max(1, rooms)):
            occ = {
                "indexOf": 0,
                "numberOfAdult": adults,
                "numberOfChild": children,
                "numberOfInfant": 0,
                "roomIndex": 2 if i == 0 else 1,
                "totalOccupancy": 0,
                "totalQuantity": 0
            }
            room_occupancies.append(occ)

        payload = {
            "pageIndex": 0,
            "pageSize": 1000,
            "propertyCode": property_code,
            "request": {
                "arrivalDate": arr_clean,
                "departureDate": dep_clean,
                "benefitTypeString": "None",
                "includePoint": True,
                "isSkPromotion": True,
                "propertyID": property_id,
                "requestorId": user_id or "",
                "villaOwnerId": villa_owner_id or "",
                "roomOccupancies": room_occupancies
            }
        }

        try:
            resp = self.http_client.post(
                url=SEARCH_ROOM_URL,
                json=payload,
                timeout=12
            )

            if resp.status_code == 401:
                logger.warning(f"[Search] {hotel_name} - HTTP 401 Unauthorized (Chưa đăng nhập hoặc Token hết hạn).")
                return []
            elif resp.status_code == 403:
                logger.warning(f"[Search] {hotel_name} - HTTP 403 Forbidden (Bị chặn quyền truy cập).")
                return []
            elif resp.status_code != 200:
                logger.warning(f"[Search] {hotel_name} - HTTP {resp.status_code}")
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
        """
        Phân tích JSON phản hồi để lọc ra tất cả các phòng còn allotment > 0.
        Hỗ trợ cả định dạng Mobile (multipleRoomRates) và Web (properties).
        """
        candidates: List[RoomCandidate] = []
        data = res_json.get("data") or {}

        # 1. Định dạng Mobile App: multipleRoomRates
        mrr_list = data.get("multipleRoomRates", [])
        if mrr_list:
            for mrr in mrr_list:
                rar_list = mrr.get("roomAvailabilityRates", [])
                for rar in rar_list:
                    rp = rar.get("ratePlan") or {}
                    rt = rar.get("roomType") or {}

                    rp_code = rp.get("rateCode") or rp.get("code") or rp.get("ratePlanCode") or ""
                    rp_ref = rp.get("id") or rp.get("ratePlanId") or rp.get("refId") or ""
                    rt_name = rt.get("roomTypeName") or rt.get("name") or ""
                    rt_code = rt.get("roomTypeCode") or rt.get("code") or ""
                    rt_ref = rt.get("roomTypeID") or rt.get("roomTypeId") or rt.get("id") or rt.get("refId") or ""

                    # Tính tổng tiền / điểm
                    ta = rar.get("totalAmount") or {}
                    if isinstance(ta, dict):
                        inner = ta.get("amount", 0)
                        if isinstance(inner, dict):
                            total_amount = float(inner.get("amount", 0) or 0)
                        else:
                            total_amount = float(inner or 0)
                    else:
                        total_amount = float(ta or 0)

                    points = int(rar.get("totalPoint") or rar.get("averagePoint") or rp.get("totalPoint") or 0)

                    allotments = rar.get("allotments", [])
                    allotment_id = ""
                    qty = int(rar.get("quantity") or 1)
                    stay_date = ""

                    if allotments:
                        first_alt = allotments[0]
                        allotment_id = first_alt.get("allotmentId") or first_alt.get("id") or ""
                        alt_qty = first_alt.get("quantity") or first_alt.get("availableQuantity") or first_alt.get("allotment")
                        if alt_qty:
                            qty = int(alt_qty)
                        stay_date = first_alt.get("stayDate") or ""

                    candidate = RoomCandidate(
                        property_code=property_code,
                        property_id=property_id,
                        hotel_name=hotel_name,
                        room_type_name=rt_name,
                        room_type_code=rt_code,
                        room_type_ref_id=rt_ref,
                        rate_plan_code=rp_code,
                        rate_plan_ref_id=rp_ref,
                        allotment_id=allotment_id,
                        available_quantity=qty,
                        points_required=points,
                        total_amount=total_amount,
                        stay_dates=[stay_date] if stay_date else []
                    )
                    candidates.append(candidate)

            if candidates:
                return candidates

        # 2. Định dạng Vinpearl App / Web Public: rooms -> roomRates -> roomtype & rates
        rooms_list = res_json.get("rooms") or data.get("rooms") or []
        if isinstance(rooms_list, list) and rooms_list:
            for r_item in rooms_list:
                room_rates = r_item.get("roomRates", [])
                for rr in room_rates:
                    rt = rr.get("roomtype") or rr.get("roomType") or {}
                    rt_name = rt.get("name") or rt.get("roomTypeName") or ""
                    rt_code = rt.get("code") or rt.get("roomTypeCode") or ""
                    rt_ref = rt.get("refId") or rt.get("id") or ""

                    rates = rr.get("rates", [])
                    for rate in rates:
                        rp = rate.get("ratePlan") or {}
                        rp_code = rp.get("rateCode") or rp.get("code") or ""
                        rp_ref = rp.get("ratePlanId") or rp.get("id") or rp.get("refId") or ""

                        # Tính giá tiền
                        tot = rate.get("totalAmountIncludeTax") or rate.get("totalAmount") or {}
                        if isinstance(tot, dict):
                            inner = tot.get("amount", 0)
                            if isinstance(inner, dict):
                                total_amount = float(inner.get("amount", 0) or 0)
                            else:
                                total_amount = float(inner or 0)
                        else:
                            total_amount = float(tot or 0)

                        if rate.get("memberRate"):
                            total_amount = float(rate.get("memberRate"))

                        points = int(rate.get("totalPoint") or rate.get("averagePoint") or 0)

                        allotments = rate.get("allotments", [])
                        allotment_id = ""
                        qty = int(rate.get("quantity") or rt.get("quantity") or 1)
                        stay_date = ""
                        if allotments:
                            first_alt = allotments[0]
                            allotment_id = first_alt.get("allotmentId") or first_alt.get("id") or ""
                            alt_qty = first_alt.get("quantity") or first_alt.get("availableQuantity")
                            if alt_qty:
                                qty = int(alt_qty)
                            stay_date = first_alt.get("stayDate") or ""

                        candidate = RoomCandidate(
                            property_code=property_code,
                            property_id=property_id,
                            hotel_name=hotel_name,
                            room_type_name=rt_name,
                            room_type_code=rt_code,
                            room_type_ref_id=rt_ref,
                            rate_plan_code=rp_code,
                            rate_plan_ref_id=rp_ref,
                            allotment_id=allotment_id,
                            available_quantity=qty,
                            points_required=points,
                            total_amount=total_amount,
                            stay_dates=[stay_date] if stay_date else []
                        )
                        candidates.append(candidate)

            if candidates:
                return candidates

        # 3. Định dạng Web: properties -> roomTypes -> ratePlans -> allotments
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
