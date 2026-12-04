# -*- coding: utf-8 -*-
"""
core.alert_service - Báo động âm thanh PC & Đẩy thông báo Telegram tức thì về iPhone
khi HunterEngine phát hiện phòng trống / allotment.
"""

import logging
import threading
import time
from typing import Dict, Optional, Tuple

import requests
from core.settings_manager import SettingsManager

logger = logging.getLogger("AlertService")


class AlertService:
    """Phát chuông cảnh báo trên PC và gửi tin nhắn Telegram về iPhone (có chống spam)."""

    def __init__(self, cooldown_sec: float = 8.0):
        self.cooldown_sec = cooldown_sec
        self._last_alert_ts: Dict[str, float] = {}
        self._lock = threading.Lock()

    @staticmethod
    def play_sound_async():
        """Phát 3 tiếng bíp tăng dần trên loa Windows (không chặn UI)."""
        def _beep():
            try:
                import winsound
                winsound.Beep(1200, 140)
                winsound.Beep(1600, 140)
                winsound.Beep(2100, 260)
            except Exception:
                try:
                    print("\a", end="", flush=True)
                except Exception:
                    pass
        threading.Thread(target=_beep, daemon=True).start()

    @staticmethod
    def send_telegram(bot_token: str, chat_id: str, text: str, timeout: int = 8) -> Tuple[bool, str]:
        """Gửi tin nhắn HTML tới Telegram Bot (hiển thị ngay trên iPhone)."""
        token = (bot_token or "").strip()
        cid = (chat_id or "").strip()
        if not token or not cid:
            return False, "Chưa cấu hình Telegram Bot Token hoặc Chat ID"
        try:
            url = f"https://api.telegram.org/bot{token}/sendMessage"
            resp = requests.post(
                url,
                json={
                    "chat_id": cid,
                    "text": text,
                    "parse_mode": "HTML",
                    "disable_web_page_preview": True,
                },
                timeout=timeout,
            )
            if resp.status_code == 200 and resp.json().get("ok"):
                return True, "Đã gửi thông báo Telegram về iPhone!"
            return False, f"Telegram HTTP {resp.status_code}: {resp.text[:140]}"
        except Exception as e:
            return False, str(e)

    def notify_room_found(
        self,
        hotel_name: str,
        room_type: str,
        rate_plan: str,
        available_qty: int,
        points_required: int,
        checkin: str,
        checkout: str,
        account_name: str = "",
        force: bool = False,
    ) -> bool:
        """Kích hoạt báo động âm thanh + Telegram khi phát hiện phòng (có cooldown chống spam)."""
        key = f"{hotel_name}|{room_type}|{checkin}"
        now = time.time()
        with self._lock:
            if not force and (now - self._last_alert_ts.get(key, 0.0)) < self.cooldown_sec:
                return False
            self._last_alert_ts[key] = now

        cfg = SettingsManager.load_settings() or {}
        if cfg.get("alert_sound", True):
            self.play_sound_async()

        bot_token = str(cfg.get("telegram_bot_token", "")).strip()
        chat_id = str(cfg.get("telegram_chat_id", "")).strip()
        if bot_token and chat_id:
            msg = (
                f"🚨 <b>ĐÃ CÓ PHÒNG VINPEARL! MỞ IPHONE CHỐT NGAY!</b>\n\n"
                f"🏨 <b>Khách sạn:</b> {hotel_name}\n"
                f"🛏 <b>Loại phòng:</b> {room_type} ({rate_plan})\n"
                f"📦 <b>Còn trống:</b> {available_qty} phòng\n"
                f"💎 <b>Điểm yêu cầu:</b> {points_required} điểm\n"
                f"📅 <b>Ngày ở:</b> {checkin[:10]} → {checkout[:10]}\n"
                f"👤 <b>Tài khoản:</b> {account_name or '—'}"
            )
            threading.Thread(
                target=self.send_telegram,
                args=(bot_token, chat_id, msg),
                daemon=True,
            ).start()
        return True


alert_service = AlertService()

