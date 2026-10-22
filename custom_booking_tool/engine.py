import time
import threading
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, Any, List, Optional, Callable, Tuple

try:
    from client import VinpearlAPIClient
    from config import settings
except ImportError:
    from custom_booking_tool.client import VinpearlAPIClient
    from custom_booking_tool.config import settings

logger = logging.getLogger("HunterEngine")

class BookingHunterEngine:
    """Engine đa luồng quét phòng và kích hoạt đặt phòng tức thì."""
    
    def __init__(self, client: VinpearlAPIClient):
        self.client = client
        self.is_running = False
        self._stop_event = threading.Event()
        self.executor: Optional[ThreadPoolExecutor] = None
        
        # Thống kê
        self.scan_count = 0
        self.found_count = 0
        self.booked_success = False
        self.last_log = ""
        self.booking_result: Optional[Dict[str, Any]] = None
        self._lock = threading.Lock()

    def _extract_available_rooms(self, search_response: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Phân tích và trích xuất danh sách phòng có allotment > 0 từ phản hồi Mobile App & Web."""
        available_rooms = []
        data = search_response.get("data", {}) if isinstance(search_response, dict) else {}

        # 1. Định dạng Mobile App CloudHMS: multipleRoomRates
        mrr_list = data.get("multipleRoomRates", [])
        if mrr_list and isinstance(mrr_list, list):
            for mrr in mrr_list:
                rar_list = mrr.get("roomAvailabilityRates", [])
                for rar in rar_list:
                    rp = rar.get("ratePlan") or {}
                    rt = rar.get("roomType") or {}
                    allotments = rar.get("allotments", [])

                    rt_name = rt.get("roomTypeName") or rt.get("name") or "Deluxe Room"
                    rt_code = rt.get("roomTypeCode") or rt.get("code") or ""
                    rt_ref = rt.get("roomTypeID") or rt.get("roomTypeId") or rt.get("id") or rt.get("refId") or ""

                    rp_code = rp.get("rateCode") or rp.get("code") or rp.get("ratePlanCode") or "VCBBCD"
                    rp_ref = rp.get("id") or rp.get("ratePlanId") or rp.get("refId") or ""

                    ta = rar.get("totalAmount") or {}
                    if isinstance(ta, dict):
                        inner = ta.get("amount", 0)
                        total_amount = float(inner.get("amount", 0) if isinstance(inner, dict) else inner or 0)
                    else:
                        total_amount = float(ta or 0)

                    points_req = int(rar.get("point") or rp.get("point") or 0)

                    for alt in allotments:
                        qty = alt.get("availableQuantity", 0) or alt.get("allotment", 0) or alt.get("quantity", 0)
                        if qty > 0:
                            alt_id = alt.get("id") or alt.get("allotmentId", "")
                            stay_d = alt.get("stayDate") or alt.get("date")
                            available_rooms.append({
                                "roomTypeName": rt_name,
                                "roomTypeCode": rt_code,
                                "roomTypeRefID": rt_ref,
                                "allotmentId": alt_id,
                                "quantity": qty,
                                "stay_dates": [stay_d] if stay_d else None,
                                "points_required": points_req,
                                "total_amount": total_amount,
                                "ratePlan": {
                                    "ratePlanCode": rp_code,
                                    "ratePlanRefID": rp_ref,
                                    "totalAmount": total_amount,
                                    "points": points_req
                                }
                            })

        # 2. Định dạng Web / Gateway cũ: properties -> roomTypes -> ratePlans -> allotments
        properties = data.get("properties", []) if isinstance(data, dict) else []
        for prop in properties:
            room_types = prop.get("roomTypes", [])
            for rt in room_types:
                rt_name = rt.get("name", "")
                rt_code = rt.get("code", "")
                rt_ref = rt.get("refId", "")

                rate_plans = rt.get("ratePlans", [])
                for rp in rate_plans:
                    allotments = rp.get("allotments", [])
                    for alt in allotments:
                        qty = alt.get("availableQuantity", 0) or alt.get("allotment", 0) or alt.get("quantity", 0)
                        if qty > 0:
                            available_rooms.append({
                                "roomTypeName": rt_name,
                                "roomTypeCode": rt_code,
                                "roomTypeRefID": rt_ref,
                                "allotmentId": alt.get("id") or alt.get("allotmentId", ""),
                                "quantity": qty,
                                "points_required": int(rp.get("point", 0) or 0),
                                "total_amount": float(rp.get("totalAmount", 0) or 0.0),
                                "ratePlan": {
                                    "ratePlanCode": rp.get("code", ""),
                                    "ratePlanRefID": rp.get("refId", ""),
                                    "totalAmount": rp.get("totalAmount", 0)
                                }
                            })
        return available_rooms

    def test_booking_now(self, custom_room_data: Optional[Dict[str, Any]] = None) -> Tuple[bool, Dict[str, Any]]:
        """Gửi 1 request đặt phòng ngay lập tức để kiểm tra Gateway và chốt chặn bảo mật."""
        logger.info("🧪 [TEST BOOKING] Đang đóng gói dữ liệu và gửi test đặt phòng ngay lập tức...")
        dummy_room = custom_room_data or {
            "roomTypeName": "Deluxe King",
            "roomTypeCode": "KDLN",
            "roomTypeRefID": "591765a2-536c-a02b-3ff0-8c2baf514f2e",
            "allotmentId": "04ed8c78-c5e2-423e-80b6-0313e8396685",
            "quantity": 1,
            "points_required": 20,
            "total_amount": 2379000.0,
            "ratePlan": {
                "ratePlanCode": "VCBBCD",
                "ratePlanRefID": "797d1027-993b-4811-bd10-f407d269642b",
                "totalAmount": 2379000.0
            }
        }

        booker_info = {
            "firstName": settings.BOOKER_FIRST_NAME,
            "lastName": settings.BOOKER_LAST_NAME,
            "email": settings.BOOKER_EMAIL,
            "phone": settings.BOOKER_PHONE
        }

        payload = self.client.build_booking_payload(
            property_code=settings.HOTEL_CODE,
            property_id=settings.HOTEL_ID,
            arrival_date=settings.ARRIVAL_DATE,
            departure_date=settings.DEPARTURE_DATE,
            room_data=dummy_room,
            booker_info=booker_info,
            adults=settings.NUMBER_OF_ADULTS,
            children=settings.NUMBER_OF_CHILDREN
        )

        success, res = self.client.execute_booking(payload)
        return success, res

    def _worker_scan_cycle(self, worker_id: int, on_status_update: Optional[Callable] = None):
        """Vòng lặp quét của từng luồng worker."""
        while not self._stop_event.is_set():
            try:
                # 1. Gửi request quét phòng
                resp = self.client.search_room_availability(
                    property_code=settings.HOTEL_CODE,
                    property_id=settings.HOTEL_ID,
                    arrival_date=settings.ARRIVAL_DATE,
                    departure_date=settings.DEPARTURE_DATE,
                    adults=settings.NUMBER_OF_ADULTS,
                    children=settings.NUMBER_OF_CHILDREN
                )

                with self._lock:
                    self.scan_count += 1

                # 2. Kiểm tra xem có phòng trống không
                rooms = self._extract_available_rooms(resp)
                if rooms:
                    with self._lock:
                        self.found_count += len(rooms)
                        room = rooms[0]
                        msg = f"🔥 [FOUND] Phát hiện {len(rooms)} phòng trống: {room['roomTypeName']} (Số lượng: {room['quantity']})"
                        self.last_log = msg
                        logger.info(msg)

                    # 3. Tự động kích hoạt Đặt phòng nếu được cấu hình
                    if settings.AUTO_BOOK_ON_FOUND and not self.booked_success:
                        logger.info("⚡ Đang lập tức gửi lệnh đặt phòng siêu tốc...")

                        booker_info = {
                            "firstName": settings.BOOKER_FIRST_NAME,
                            "lastName": settings.BOOKER_LAST_NAME,
                            "email": settings.BOOKER_EMAIL,
                            "phone": settings.BOOKER_PHONE
                        }

                        payload = self.client.build_booking_payload(
                            property_code=settings.HOTEL_CODE,
                            property_id=settings.HOTEL_ID,
                            arrival_date=settings.ARRIVAL_DATE,
                            departure_date=settings.DEPARTURE_DATE,
                            room_data=room,
                            booker_info=booker_info,
                            adults=settings.NUMBER_OF_ADULTS,
                            children=settings.NUMBER_OF_CHILDREN
                        )

                        # Thực hiện gửi lệnh book phòng
                        success, res = self.client.execute_booking(payload)
                        if success:
                            with self._lock:
                                self.booked_success = True
                                self.booking_result = res
                                res_no = res.get("reservationNumber") or res.get("data", {}).get("reservationNumber") or res.get("data", {}).get("itineraryNumber")
                                self.last_log = f"🎉 ĐẶT PHÒNG THÀNH CÔNG! Mã đơn: {res_no}"
                                logger.info(self.last_log)
                            self.stop()
                            if on_status_update:
                                on_status_update("SUCCESS", self.last_log)
                            break
                        else:
                            err_detail = res.get("message") or res.get("errors") or res
                            logger.warning(f"Đặt phòng chưa thành công: {err_detail}")
                            if on_status_update:
                                on_status_update("FAILED", f"Lỗi: {err_detail}")

            except Exception as e:
                # Bắt lỗi nhẹ để worker tiếp tục vòng lặp
                pass

            # Nghỉ theo chu kỳ cấu hình
            time.sleep(settings.SCAN_INTERVAL_SEC)

    def start(self, on_status_update: Optional[Callable] = None):
        """Khởi động toàn bộ luồng quét săn phòng."""
        if self.is_running:
            return
            
        self.is_running = True
        self._stop_event.clear()
        self.scan_count = 0
        self.found_count = 0
        self.booked_success = False
        
        logger.info(f"Bắt đầu săn phòng với {settings.MAX_WORKERS} luồng song song (Chu kỳ: {settings.SCAN_INTERVAL_SEC}s)...")
        
        self.executor = ThreadPoolExecutor(max_workers=settings.MAX_WORKERS)
        for i in range(settings.MAX_WORKERS):
            self.executor.submit(self._worker_scan_cycle, i + 1, on_status_update)

    def stop(self):
        """Dừng toàn bộ luồng săn phòng."""
        if not self.is_running:
            return
        self._stop_event.set()
        if self.executor:
            self.executor.shutdown(wait=False)
        self.is_running = False
        logger.info("Đã dừng săn phòng.")
