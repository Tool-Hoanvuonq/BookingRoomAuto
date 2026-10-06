import time
import threading
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, Any, List, Optional, Callable
from client import VinpearlAPIClient
from config import settings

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
        """Phân tích và trích xuất danh sách phòng có allotment > 0."""
        available_rooms = []
        data = search_response.get("data", {})
        
        # Cấu trúc trả về: properties -> roomTypes -> ratePlans -> allotments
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
                        # Kiểm tra allotment còn phòng
                        qty = alt.get("availableQuantity", 0) or alt.get("allotment", 0) or alt.get("quantity", 0)
                        if qty > 0:
                            available_rooms.append({
                                "roomTypeName": rt_name,
                                "roomTypeCode": rt_code,
                                "roomTypeRefID": rt_ref,
                                "allotmentId": alt.get("id") or alt.get("allotmentId", ""),
                                "quantity": qty,
                                "ratePlan": {
                                    "ratePlanCode": rp.get("code", ""),
                                    "ratePlanRefID": rp.get("refId", ""),
                                    "totalAmount": rp.get("totalAmount", 0)
                                }
                            })
        return available_rooms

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
                                self.last_log = f"🎉 ĐẶT PHÒNG THÀNH CÔNG! Mã đơn: {res.get('data', {}).get('reservationNumber')}"
                                logger.info(self.last_log)
                            self.stop()
                            break
                        else:
                            logger.warning(f"Đặt phòng thất bại: {res.get('message') or res}")
                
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
