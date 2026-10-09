import time
import logging
import queue
import threading
from typing import Callable, Optional, Dict, Any, Set
from api.booking_service import BookingService
from api.owner_service import VillaOwnerService
from models.hotel import RoomCandidate
from models.booking import BookerProfile, BookingResult

logger = logging.getLogger("BookingWorker")


class BookingWorker:
    """Worker chuyên xử lý các lệnh đặt phòng tức thì từ hàng đợi với cơ chế khử trùng lặp (Anti-Spam Deduplication)."""

    def __init__(
        self,
        booking_service: BookingService,
        owner_service: VillaOwnerService,
        on_booking_success: Optional[Callable[[BookingResult, RoomCandidate], None]] = None,
        on_booking_failed: Optional[Callable[[BookingResult, RoomCandidate], None]] = None,
        on_log: Optional[Callable[[str, str], None]] = None
    ):
        self.booking_service = booking_service
        self.owner_service = owner_service
        self.on_booking_success = on_booking_success
        self.on_booking_failed = on_booking_failed
        self.on_log = on_log

        self.task_queue: queue.Queue = queue.Queue()
        self._stop_event = threading.Event()
        self.consumer_thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._active_task_keys: Set[str] = set()
        self._task_cooldowns: Dict[str, float] = {}
        self.is_processing_booking = False

    @property
    def is_busy(self) -> bool:
        """Kiểm tra xem worker có đang bận giải captcha hoặc đặt phòng hay không."""
        return self.is_processing_booking or not self.task_queue.empty()

    def start(self):
        """Khởi động luồng consumer xử lý booking task."""
        self._stop_event.clear()
        self.is_processing_booking = False
        with self._lock:
            self._active_task_keys.clear()
            self._task_cooldowns.clear()

        # Dọn sạch queue cũ nếu còn sót lại
        while not self.task_queue.empty():
            try:
                self.task_queue.get_nowait()
                self.task_queue.task_done()
            except Exception:
                break

        self.consumer_thread = threading.Thread(target=self._process_queue, daemon=True)
        self.consumer_thread.start()

    def stop(self):
        """Dừng consumer và dọn sạch toàn bộ hàng đợi ngay lập tức."""
        self._stop_event.set()
        self.is_processing_booking = False
        with self._lock:
            self._active_task_keys.clear()
            while not self.task_queue.empty():
                try:
                    self.task_queue.get_nowait()
                    self.task_queue.task_done()
                except Exception:
                    break

    def submit_candidate(
        self,
        candidate: RoomCandidate,
        booker: BookerProfile,
        arrival_iso: str,
        departure_iso: str,
        user_id: Optional[str],
        villa_owner_id: Optional[str],
        adults: int,
        children: int,
        rooms: int = 1
    ):
        """Đẩy ứng viên phòng vào hàng đợi xử lý (tự động lọc trùng lặp siêu tốc)."""
        if self._stop_event.is_set():
            return

        task_key = f"{candidate.property_id}_{candidate.room_type_code}_{candidate.rate_plan_code}"
        now = time.time()

        with self._lock:
            # 1. Đang có task này xử lý -> bỏ qua
            if task_key in self._active_task_keys:
                return

            # 2. Vừa gửi task tương tự trong vòng 2.0s -> bỏ qua để tránh nghẽn gateway
            last_time = self._task_cooldowns.get(task_key, 0.0)
            if (now - last_time) < 2.0:
                return

            # 3. Queue đã có việc chờ xử lý -> tránh đẩy thêm hàng loạt
            if self.task_queue.qsize() >= 2:
                return

            self._active_task_keys.add(task_key)
            self._task_cooldowns[task_key] = now

        task = {
            "task_key": task_key,
            "candidate": candidate,
            "booker": booker,
            "arrival_iso": arrival_iso,
            "departure_iso": departure_iso,
            "user_id": user_id,
            "villa_owner_id": villa_owner_id,
            "adults": adults,
            "children": children,
            "rooms": rooms
        }
        self.task_queue.put(task)

    def _process_queue(self):
        while not self._stop_event.is_set():
            try:
                task = self.task_queue.get(timeout=0.2)
            except queue.Empty:
                continue

            if self._stop_event.is_set():
                self.task_queue.task_done()
                break

            task_key = task.get("task_key", "")
            candidate: RoomCandidate = task["candidate"]
            booker: BookerProfile = task["booker"]
            owner_id = task["villa_owner_id"] or self.owner_service.selected_owner_id

            self.is_processing_booking = True
            try:
                if self.on_log:
                    self.on_log(f"Đang tiến hành đặt phòng siêu tốc cho: {candidate.hotel_name} - {candidate.room_type_name}...", "INFO")

                # 1. Đóng gói payload
                payload = self.booking_service.build_payload(
                    candidate=candidate,
                    booker=booker,
                    arrival_iso=task["arrival_iso"],
                    departure_iso=task["departure_iso"],
                    user_id=task["user_id"],
                    villa_owner_id=owner_id,
                    adults=task["adults"],
                    children=task["children"],
                    rooms=task.get("rooms", 1)
                )

                # 2. Gửi lệnh đặt phòng
                result = self.booking_service.execute_booking(payload)

                if result.is_success:
                    msg = f"Đã đặt phòng thành công! Mã đặt phòng: {result.reservation_number or 'BK_SUCCESS'}"
                    if self.on_log:
                        self.on_log(msg, "SUCCESS")
                    if self.on_booking_success:
                        self.on_booking_success(result, candidate)
                    break
                else:
                    # Kiểm tra nếu là lỗi điểm/owner thì tự động rotate owner
                    if "VILLA_POINT_NOT_VALID" in result.message or "VILLA_POINT_NOT_VALID" in result.status_code:
                        if self.on_log:
                            self.on_log("Lỗi điểm Villa Owner. Đang tự động xoay vòng sang Owner khác...", "WARN")
                        new_owner = self.owner_service.rotate_next_owner()
                        if new_owner:
                            task["villa_owner_id"] = new_owner
                            # Retry 1 lần với owner mới
                            retry_payload = self.booking_service.build_payload(
                                candidate=candidate,
                                booker=booker,
                                arrival_iso=task["arrival_iso"],
                                departure_iso=task["departure_iso"],
                                user_id=task["user_id"],
                                villa_owner_id=new_owner,
                                adults=task["adults"],
                                children=task["children"],
                                rooms=task.get("rooms", 1)
                            )
                            retry_res = self.booking_service.execute_booking(retry_payload)
                            if retry_res.is_success:
                                msg = f"Đã đặt phòng thành công sau khi đổi Owner! Mã: {retry_res.reservation_number}"
                                if self.on_log:
                                    self.on_log(msg, "SUCCESS")
                                if self.on_booking_success:
                                    self.on_booking_success(retry_res, candidate)
                                break

                    err_msg = f"Lỗi khi đặt phòng: [{result.status_code}] {result.message or 'Hết phòng cho ngày đã chọn'}"
                    if self.on_log:
                        self.on_log(err_msg, "ERROR")
                        if result.raw_response:
                            import json
                            raw_str = json.dumps(result.raw_response, ensure_ascii=False)
                            if len(raw_str) > 200:
                                raw_str = f"{raw_str[:197]}..."
                            self.on_log(f"Chi tiết máy chủ: {raw_str}", "WARN")

                    if self.on_booking_failed:
                        self.on_booking_failed(result, candidate)

            finally:
                self.is_processing_booking = False
                with self._lock:
                    if task_key:
                        self._active_task_keys.discard(task_key)
                self.task_queue.task_done()

