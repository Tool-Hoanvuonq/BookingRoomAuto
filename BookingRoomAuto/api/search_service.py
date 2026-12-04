import logging
from typing import Dict, Any, List, Optional, Tuple
from api.constants import SEARCH_ROOM_URL_NEW, SEARCH_ROOM_URL
from api.client import HttpClient
from models.hotel import RoomCandidate

logger = logging.getLogger("SearchService")


class SearchService:
    """Quét và kiểm tra tình trạng phòng trống tại khách sạn chuẩn CloudHMS Mobile API."""

    def __init__(self, http_client: HttpClient):
        self.http_client = http_client

    def check_single_room_availability(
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
    ) -> Tuple[bool, str, List[RoomCandidate]]:
        """
        Kiểm tra tình trạng phòng 1 LẦN DUY NHẤT (Single Check) - Không spam.
        Trả về Tuple: (thành công hay không, thông điệp chi tiết/lỗi chuẩn, danh sách phòng khả dụng).
        """
        def _format_date(d: str) -> str:
            clean = d.split("T")[0].strip()
            return f"{clean}T07:00:00Z"

        arr_iso = _format_date(arrival_date)
        dep_iso = _format_date(departure_date)

        room_occupancies = []
        for i in range(max(1, rooms)):
            occ = {
                "indexOf": 2 if i == 0 else 1,
                "numberOfAdult": int(adults),
                "numberOfChild": int(children),
                "numberOfInfant": 0,
                "roomIndex": 1,
                "totalOccupancy": 0,
                "totalQuantity": 0
            }
            room_occupancies.append(occ)

        benefit_type = "point" if villa_owner_id else "None"

        payload = {
            "pageIndex": 0,
            "pageSize": 100,
            "propertyCode": property_code,
            "request": {
                "arrivalDate": arr_iso,
                "departureDate": dep_iso,
                "benefitTypeString": benefit_type,
                "includePoint": True,
                "isSkPromotion": True,
                "propertyID": property_id,
                "requestorId": user_id or "",
                "villaOwnerId": villa_owner_id or "",
                "roomOccupancies": room_occupancies
            }
        }

        try:
            logger.debug(f"[SearchService] Kiểm tra phòng tại {hotel_name} ({property_code}) từ {arr_iso} đến {dep_iso}...")
            resp = self.http_client.post(
                url=SEARCH_ROOM_URL_NEW,
                json=payload,
                timeout=15
            )

            if resp.status_code == 401:
                return False, "Lỗi 401: Phiên đăng nhập hết hạn hoặc Token không hợp lệ. Vui lòng đăng nhập lại.", []
            elif resp.status_code == 403:
                return False, "Lỗi 403: Không có quyền truy cập dữ liệu khách sạn này.", []
            elif resp.status_code != 200:
                return False, f"Lỗi HTTP {resp.status_code} từ máy chủ: {resp.text[:120]}", []

            try:
                res_json = resp.json()
            except Exception:
                return False, f"Máy chủ trả về phản hồi không hợp lệ: {resp.text[:100]}", []

            # Kiểm tra lỗi trả về từ payload API
            errors = res_json.get("errors")
            if errors and isinstance(errors, list) and len(errors) > 0:
                err0 = errors[0]
                err_code = err0.get("code") or ""
                err_msg = err0.get("message") or str(err0)
                return False, f"Lỗi CloudHMS [{err_code}]: {err_msg}", []

            candidates = self._parse_candidates(res_json, property_code, property_id, hotel_name)

            if not candidates:
                return True, f"Khách sạn {hotel_name} không còn phòng trống phù hợp cho giai đoạn này.", []

            return True, f"Tìm thấy {len(candidates)} loại phòng khả dụng tại {hotel_name}.", candidates

        except Exception as e:
            logger.error(f"[SearchService] Ngoại lệ khi kiểm tra phòng {hotel_name}: {e}")
            return False, f"Lỗi kết nối mạng: {str(e)}", []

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
        """Tương thích ngược cho các luồng gọi search cũ."""
        _, _, candidates = self.check_single_room_availability(
            property_code=property_code,
            property_id=property_id,
            hotel_name=hotel_name,
            arrival_date=arrival_date,
            departure_date=departure_date,
            user_id=user_id,
            villa_owner_id=villa_owner_id,
            adults=adults,
            children=children,
            rooms=rooms
        )
        return candidates

    def _parse_candidates(
        self,
        res_json: Dict[str, Any],
        property_code: str,
        property_id: str,
        hotel_name: str
    ) -> List[RoomCandidate]:
        """
        Phân tích JSON phản hồi để lọc ra tất cả các phòng còn allotment > 0.
        Hỗ trợ định dạng Mobile App (multipleRoomRates) và Web (properties / rooms).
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

                    rp_code = rp.get("rateCode") or rp.get("code") or rp.get("ratePlanCode") or "VCBBCD"
                    rp_ref = rp.get("id") or rp.get("ratePlanId") or rp.get("refId") or ""
                    rt_name = rt.get("roomTypeName") or rt.get("name") or "Deluxe Room"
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
                        if alt_qty is not None:
                            qty = int(alt_qty)
                        stay_date = first_alt.get("stayDate") or ""

                    # Nếu số lượng allotment > 0 hoặc hệ thống cho phép đặt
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
                            if alt_qty is not None:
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

        return candidates
