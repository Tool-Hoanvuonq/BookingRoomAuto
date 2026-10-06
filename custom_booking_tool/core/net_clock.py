import time
import logging
from datetime import datetime
import requests

logger = logging.getLogger("NetClock")


class NetClock:
    """Đồng bộ thời gian mạng chính xác cao để bắt thời điểm mở phòng."""

    def __init__(self):
        self.clock_offset_sec: float = 0.0
        self.is_synced: bool = False

    def sync(self) -> float:
        """Đồng bộ thời gian từ nhiều nguồn máy chủ NTP/HTTP."""
        # Thử 1: WorldTimeAPI
        try:
            t0 = time.time()
            resp = requests.get("https://worldtimeapi.org/api/timezone/Asia/Ho_Chi_Minh", timeout=4)
            if resp.status_code == 200:
                data = resp.json()
                server_unix = data.get("unixtime", 0)
                round_trip = time.time() - t0
                self.clock_offset_sec = server_unix - (time.time() - round_trip / 2)
                self.is_synced = True
                logger.info(f"[NetClock] WorldTimeAPI OK. Offset: {self.clock_offset_sec:.3f}s")
                return self.clock_offset_sec
        except Exception:
            pass

        # Thử 2: TimeAPI.io
        try:
            t0 = time.time()
            resp = requests.get("https://timeapi.io/api/time/current/zone?timeZone=Asia%2FHo_Chi_Minh", timeout=4)
            if resp.status_code == 200:
                round_trip = time.time() - t0
                self.clock_offset_sec = round_trip / 2
                self.is_synced = True
                logger.info(f"[NetClock] TimeAPI.io OK. Offset: {self.clock_offset_sec:.3f}s")
                return self.clock_offset_sec
        except Exception:
            pass

        # Thử 3: Google HTTP Date Header
        try:
            t0 = time.time()
            resp = requests.head("https://www.google.com", timeout=3)
            date_str = resp.headers.get("Date")
            if date_str:
                from email.utils import parsedate_to_datetime
                server_dt = parsedate_to_datetime(date_str)
                server_ts = server_dt.timestamp()
                round_trip = time.time() - t0
                self.clock_offset_sec = server_ts - (time.time() - round_trip / 2)
                self.is_synced = True
                logger.info(f"[NetClock] Google Date Header OK. Offset: {self.clock_offset_sec:.3f}s")
                return self.clock_offset_sec
        except Exception:
            pass

        logger.warning("[NetClock] Không thể kết nối server giờ mạng, dùng giờ hệ thống máy tính.")
        self.clock_offset_sec = 0.0
        return 0.0

    def current_timestamp(self) -> float:
        """Lấy unix timestamp đã bù trừ sai số."""
        return time.time() + self.clock_offset_sec

    def now_vn(self) -> datetime:
        """Lấy datetime hiện tại chuẩn theo giờ Việt Nam."""
        return datetime.fromtimestamp(self.current_timestamp())


net_clock = NetClock()
