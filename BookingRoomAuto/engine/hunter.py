import time
import logging
import threading
from concurrent.futures import ThreadPoolExecutor
from typing import List, Optional, Callable, Dict, Any

from api.search_service import SearchService
from engine.worker import BookingWorker
from models.hotel import HotelItem, RoomCandidate
from models.booking import BookerProfile, BookingResult

logger = logging.getLogger("HunterEngine")


class HunterEngine:
    """Động cơ săn phòng đa luồng tốc độ cao với cơ chế chống spam log & tối ưu điều phối luồng."""

    def __init__(
        self,
        search_service: SearchService,
        worker: BookingWorker,
        on_log: Optional[Callable[[str, str], None]] = None,
        on_room_found: Optional[Callable[[RoomCandidate], None]] = None,
        on_finished: Optional[Callable[[], None]] = None
    ):
        self.search_service = search_service
        self.worker = worker
        self.on_log = on_log
        self.on_room_found = on_room_found
        self.on_finished = on_finished

        self.is_running = False
        self._stop_event = threading.Event()
        self.executor: Optional[ThreadPoolExecutor] = None
        self.total_scans = 0
        self.found_rooms_count = 0
        self._lock = threading.Lock()
        self._last_found_log: Dict[str, float] = {}

    def start(
        self,
        hotels: List[HotelItem],
        booker: BookerProfile,
        arrival_iso: str,
        departure_iso: str,
        user_id: Optional[str],
        villa_owner_id: Optional[str],
        adults: int = 1,
        children: int = 0,
        rooms: int = 1,
        scan_interval: float = 0.01,
        max_concurrent: int = 25,
        ultra_fast_start: bool = True,
        alert_only: bool = False
    ):
        """Khởi chạy quét phòng."""
        if self.is_running:
            return

        self.is_running = True
        self._stop_event.clear()
        self.total_scans = 0
        self.found_rooms_count = 0
        self._last_found_log.clear()

        # Khởi động worker consumer (chỉ cần khi không chạy chế độ Radar iPhone)
        if not alert_only and self.worker:
            self.worker.start()

        mode_txt = "Radar iPhone (Chỉ săn & báo động)" if alert_only else "Auto Booking API"
        if self.on_log:
            self.on_log(f"Bắt đầu quét phòng [{mode_txt}]. Chu kỳ: {scan_interval}s | Max concurrent: {max_concurrent}", "INFO")

        # Phân chia luồng quét
        self.executor = ThreadPoolExecutor(max_workers=max_concurrent)
        for i in range(max_concurrent):
            self.executor.submit(
                self._worker_loop,
                worker_idx=i + 1,
                hotels=hotels,
                booker=booker,
                arrival_iso=arrival_iso,
                departure_iso=departure_iso,
                user_id=user_id,
                villa_owner_id=villa_owner_id,
                adults=adults,
                children=children,
                rooms=rooms,
                scan_interval=scan_interval,
                ultra_fast_start=ultra_fast_start,
                alert_only=alert_only
            )

    def stop(self):
        """Dừng toàn bộ luồng quét."""
        if not self.is_running:
            return
        self.is_running = False
        self._stop_event.set()
        if self.worker:
            self.worker.stop()
        if self.executor:
            self.executor.shutdown(wait=False, cancel_futures=True)
        if self.on_log:
            self.on_log("Đã dừng tiến trình quét phòng.", "INFO")
        if self.on_finished:
            self.on_finished()

    def _worker_loop(
        self,
        worker_idx: int,
        hotels: List[HotelItem],
        booker: BookerProfile,
        arrival_iso: str,
        departure_iso: str,
        user_id: Optional[str],
        villa_owner_id: Optional[str],
        adults: int,
        children: int,
        rooms: int,
        scan_interval: float,
        ultra_fast_start: bool,
        alert_only: bool = False
    ):
        while not self._stop_event.is_set():
            # Nếu worker đang bận giải Captcha hoặc đang gửi request đặt phòng, tạm hoãn luồng quét để tránh spam
            if self.worker and self.worker.is_busy:
                time.sleep(0.3)
                continue

            for hotel in hotels:
                if self._stop_event.is_set():
                    break

                # Nếu trong lúc lặp mà worker bận thì tạm dừng
                if self.worker and self.worker.is_busy:
                    time.sleep(0.3)
                    break

                with self._lock:
                    self.total_scans += 1
                    should_log_check = (self.total_scans == 1 or self.total_scans % 100 == 0)

                if should_log_check and self.on_log:
                    self.on_log(f"Đang kiểm tra: {hotel.hotel_name} ({hotel.display_code or hotel.hotel_code}) [Lượt {self.total_scans}]...", "INFO")

                # Quét phòng
                candidates = self.search_service.search_hotel_availability(
                    property_code=hotel.hotel_code,
                    property_id=hotel.hotel_id,
                    hotel_name=hotel.hotel_name,
                    arrival_date=arrival_iso,
                    departure_date=departure_iso,
                    user_id=user_id or "",
                    villa_owner_id=villa_owner_id or "",
                    adults=adults,
                    children=children,
                    rooms=rooms
                )

                if self._stop_event.is_set():
                    break

                if candidates:
                    hotel_key = hotel.hotel_id or hotel.hotel_code
                    now = time.time()
                    should_log_found = False

                    with self._lock:
                        self.found_rooms_count += len(candidates)
                        last_t = self._last_found_log.get(hotel_key, 0.0)
                        if (now - last_t) >= 2.0:
                            self._last_found_log[hotel_key] = now
                            should_log_found = True

                    first = candidates[0]
                    if should_log_found and self.on_log:
                        self.on_log(f"Tìm thấy {len(candidates)} phòng phù hợp cho: {hotel.hotel_name}", "INFO")

                    if should_log_found and self.on_room_found:
                        self.on_room_found(first)

                    # Kích hoạt đặt phòng tức thì qua Worker (bỏ qua nếu đang ở chế độ Radar iPhone)
                    if not alert_only and ultra_fast_start and not self._stop_event.is_set():
                        self.worker.submit_candidate(
                            candidate=first,
                            booker=booker,
                            arrival_iso=arrival_iso,
                            departure_iso=departure_iso,
                            user_id=user_id,
                            villa_owner_id=villa_owner_id,
                            adults=adults,
                            children=children,
                            rooms=rooms
                        )
                        # Sau khi submit, ngủ nhẹ một chút để worker nắm quyền ưu tiên
                        time.sleep(0.15)
                else:
                    if should_log_check and self.on_log:
                        self.on_log(f"Chưa có phòng trống tại {hotel.hotel_name} ({hotel.display_code or hotel.hotel_code})", "WARN")

                if scan_interval > 0:
                    time.sleep(scan_interval)

