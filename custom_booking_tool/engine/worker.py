import logging
import queue
import threading
from typing import Callable, Optional, Dict, Any
from api.booking_service import BookingService
from api.owner_service import VillaOwnerService
from models.hotel import RoomCandidate
from models.booking import BookerProfile, BookingResult

logger = logging.getLogger("BookingWorker")


class BookingWorker:
    """Worker chuyên xử lý các lệnh đặt phòng tức thì từ hàng đợi."""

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

    def start(self):
        """Khởi động luồng consumer xử lý booking task."""
        self._stop_event.clear()
        self.consumer_thread = threading.Thread(target=self._process_queue, daemon=True)
        self.consumer_thread.start()

    def stop(self):
        """Dừng consumer."""
        self._stop_event.set()

    def submit_candidate(
        self,
        candidate: RoomCandidate,
        booker: BookerProfile,
        arrival_iso: str,
        departure_iso: str,
        user_id: Optional[str],
        villa_owner_id: Optional[str],
        adults: int,
        children: int
    ):
        """Đẩy ứng viên phòng vào hàng đợi xử lý."""
        task = {
            "candidate": candidate,
            "booker": booker,
            "arrival_iso": arrival_iso,
            "departure_iso": departure_iso,
            "user_id": user_id,
            "villa_owner_id": villa_owner_id,
            "adults": adults,
            "children": children
        }
        self.task_queue.put(task)

    def _process_queue(self):
        while not self._stop_event.is_set():
            try:
                task = self.task_queue.get(timeout=0.5)
            except queue.Empty:
                continue

            candidate: RoomCandidate = task["candidate"]
            booker: BookerProfile = task["booker"]
            owner_id = task["villa_owner_id"] or self.owner_service.selected_owner_id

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
                children=task["children"]
            )

            # 2. Gửi lệnh đặt phòng
            result = self.booking_service.execute_booking(payload)

            if result.is_success:
                msg = f"Đã đặt phòng thành công! Mã đặt phòng: {result.reservation_number or 'BK_SUCCESS'}"
                if self.on_log:
                    self.on_log(msg, "SUCCESS")
                if self.on_booking_success:
                    self.on_booking_success(result, candidate)
                self.task_queue.task_done()
                break
            else:
                # Kiểm tra nếu là lỗi điểm/owner thì tự động rotate owner
                if "VILLA_POINT_NOT_VALID" in result.message or "VILLA_POINT_NOT_VALID" in result.status_code:
                    if self.on_log:
                        self.on_log(f"Lỗi điểm Villa Owner. Đang tự động xoay vòng sang Owner khác...", "WARN")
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
                            children=task["children"]
                        )
                        retry_res = self.booking_service.execute_booking(retry_payload)
                        if retry_res.is_success:
                            msg = f"Đã đặt phòng thành công sau khi đổi Owner! Mã: {retry_res.reservation_number}"
                            if self.on_log:
                                self.on_log(msg, "SUCCESS")
                            if self.on_booking_success:
                                self.on_booking_success(retry_res, candidate)
                            self.task_queue.task_done()
                            break

                err_msg = f"Lỗi khi đặt phòng: {result.message or 'Hết phòng cho ngày đã chọn'}"
                if self.on_log:
                    self.on_log(err_msg, "ERROR")
                if self.on_booking_failed:
                    self.on_booking_failed(result, candidate)

            self.task_queue.task_done()
