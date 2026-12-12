#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
vi_du_tich_hop.py - 3 kiểu cắm otp_reader vào tool booking Python đang có.

Copy nguyên 1 trong 3 khối dưới vào tool của bạn là chạy.
Đừng import file này trong production, nó chỉ để xem mẫu.
"""

import os
import threading
import time

from otp_reader import MailOtpReader

EMAIL = os.environ.get("OTP_EMAIL", "letrananhthu7832580@gmail.com")
APP_PASSWORD = os.environ.get("OTP_APP_PASSWORD", "abcd efgh ijkl mnop")


# ===========================================================================
# CÁCH 1 - ĐƠN GIẢN NHẤT: gọi 1 hàm, lấy OTP mới nhất trong 10 phút
# ===========================================================================
def lay_otp_don_gian() -> str:
    with MailOtpReader(EMAIL, APP_PASSWORD, max_age_min=10) as r:
        res = r.fetch_latest()
    if res.get("ok"):
        return res["otp"]
    raise RuntimeError(f"Không lấy được OTP: {res.get('error')} - {res.get('detail', '')}")


# ===========================================================================
# CÁCH 2 - CHUẨN CHO BOOKING: ghi mốc trước khi bấm gửi OTP, không bốc mã cũ
# ===========================================================================
def dat_phong_co_otp(tao_don_hang):
    """
    tao_don_hang: hàm của bạn, bấm nút "Gửi OTP" trên app/API.
    Trả về mã OTP mới tương ứng đơn này.
    """
    r = MailOtpReader(EMAIL, APP_PASSWORD, max_age_min=10)
    try:
        t0 = time.time() - 2          # trừ 2s cho lệch đồng hồ giữa máy và server mail
        tao_don_hang()                # <- bấm gửi OTP ở đây
        res = r.wait_for_new(since_ts=t0, timeout_s=180, interval_s=6)
    finally:
        r.close()

    if res.get("ok"):
        print(f"[OTP] {res['otp']}  ({res['age_s']}s, {res.get('folder')}, {res.get('elapsed_ms')}ms)")
        return res["otp"]

    # Không có -> trả lỗi rõ ràng để tool đổi trạng thái đơn
    raise RuntimeError(f"OTP_FAILED:{res.get('error')}")


# ===========================================================================
# CÁCH 3 - CHẠY NỀN, KHÔNG TREO UI
# ===========================================================================
class OtpWorker:
    """Canh OTP ở thread riêng, UI không bị đơ khi chờ mail."""

    def __init__(self, email: str, app_password: str):
        self.email = email
        self.password = app_password
        self._result = None
        self._thread = None

    def start(self, since_ts: float, timeout_s: int = 180):
        self._result = None

        def run():
            r = MailOtpReader(self.email, self.password, max_age_min=10)
            try:
                self._result = r.wait_for_new(since_ts=since_ts, timeout_s=timeout_s)
            finally:
                r.close()

        self._thread = threading.Thread(target=run, daemon=True)
        self._thread.start()
        return self

    @property
    def done(self) -> bool:
        return self._thread is not None and not self._thread.is_alive()

    @property
    def result(self):
        return self._result


# ===========================================================================
# DEMO
# ===========================================================================
if __name__ == "__main__":
    print("Email:", EMAIL)
    print("Cần App Password thật thì mới chạy được. Đang thử đọc mail mới nhất...")
    try:
        print("OTP:", lay_otp_don_gian())
    except Exception as exc:
        print("Lỗi:", exc)
