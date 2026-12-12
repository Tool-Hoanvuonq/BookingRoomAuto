#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
otp_reader.py - Đọc OTP Vinpearl / MyVinpearl từ Gmail hoặc Yahoo bằng IMAP + App Password.

KHÔNG cần: OAuth, client_id, Chrome extension, Node bridge, Vercel, mở tab Gmail.
CHỈ cần: email + App Password (16 ký tự). Chỉ dùng thư viện chuẩn Python 3.8+.

Cách dùng nhanh (trong tool Python của bạn):

    from otp_reader import MailOtpReader

    r = MailOtpReader("letrananhthu7832580@gmail.com", "abcd efgh ijkl mnop")

    # Đơn giản nhất: lấy OTP mới nhất trong 10 phút
    res = r.fetch_latest()
    if res["ok"]:
        ma = res["otp"]

    # Chuẩn nhất cho luồng booking (khuyên dùng):
    t0 = time.time()                       # ghi lại TRƯỚC khi bấm "Gửi OTP" trên app
    ... bấm gửi OTP ...
    res = r.wait_for_new(since_ts=t0, timeout_s=180)   # chờ mail mới, tự poll 6s/lần
    if res["ok"]:
        otp_view.setText(res["otp"])

Command line:

    python otp_reader.py --email you@gmail.com --pass "abcd efgh ijkl mnop"
    python otp_reader.py --email ... --pass ... --wait 180
    python otp_reader.py --email ... --pass ... --json
    python otp_reader.py --serve --port 8787     # dựng HTTP cho app Android gọi vào
    python otp_reader.py --selftest

Mã lỗi trả về (field "error"):
    AUTH_FAILED      sai app password / chưa bật 2FA / admin chặn app password / IP bị coi là lạ
    IMAP_DISABLED    Gmail chưa bật IMAP (Gmail bản mới mặc định bật, Yahoo luôn bật)
    NO_MAIL          không có mail Vinpearl nào trong cửa sổ thời gian
    AGE_TOO_OLD      có mail nhưng cũ hơn max_age_min
    TIMEOUT          (chỉ ở wait_for_new) hết thời gian chờ mà chưa có mail mới
    NETWORK_ERROR    không kết nối được imap server
"""

from __future__ import annotations

import argparse
import email
import imaplib
import json
import os
import re
import socket
import ssl
import sys
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from email.header import decode_header, make_header
from html import unescape
from typing import Any, Dict, Iterable, List, Optional, Sequence

__all__ = ["MailOtpReader", "read_otp", "wait_for_otp", "extract_otp", "extract_otp_candidates"]

# ----------------------------------------------------------------------------
# Cấu hình mặc định
# ----------------------------------------------------------------------------

HOST_MAP = {
    "gmail.com": ("imap.gmail.com", 993),
    "googlemail.com": ("imap.gmail.com", 993),
    "yahoo.com": ("imap.mail.yahoo.com", 993),
    "yahoo.com.vn": ("imap.mail.yahoo.com", 993),
    "ymail.com": ("imap.mail.yahoo.com", 993),
    "rocketmail.com": ("imap.mail.yahoo.com", 993),
    "outlook.com": ("outlook.office365.com", 993),
    "hotmail.com": ("outlook.office365.com", 993),
    "live.com": ("outlook.office365.com", 993),
    "msn.com": ("outlook.office365.com", 993),
}

# Thư mục cần quét. Yahoo hay đẩy mail lạ vào Bulk Mail -> phải quét cả đó.
DEFAULT_FOLDERS = {
    "gmail": ["INBOX", "[Gmail]/Spam"],
    "yahoo": ["INBOX", "Bulk Mail", "Bulk", "Spam", "Junk"],
    "outlook": ["INBOX", "Junk"],
    "other": ["INBOX"],
}

BRAND_KEYS = ("experience@vinpearl.com", "vinpearl", "myvinpearl", "cloudhms", "vinholidays", "vinwonders")
TOPIC_KEYS = (
    "xác thực", "xac thuc", "xác nhận", "xac nhan", "mã otp", "ma otp",
    "mã xác thực", "mã xác nhận", "verification", "verify", "otp", "code",
    "đặt phòng bằng điểm", "dat phong bang diem", "one-time password",
)

# Bao nhiêu mail gần nhất mỗi folder được tải về để phân tích.
MAX_MESSAGES = 20
# Quét lùi bao nhiêu ngày khi SEARCH (server-side, không tải hết hộp thư).
SCAN_DAYS = 3

STATE_PATH = os.path.join(os.path.expanduser("~"), ".ybooking_otp_used.json")

# ----------------------------------------------------------------------------
# Trích OTP từ text (thuần hàm, test được offline)
# ----------------------------------------------------------------------------

# Mẫu ưu tiên, bám đúng mail thật MyVinpearl 6.2.4:
#   "...vui lòng nhập mã xác thực dưới đây vào ứng dụng MyVinpearl:\n 985454\nMã có hiệu lực trong 5 phút..."
_STRICT_PATTERNS = (
    r"ứng\s*dụng\s*my\s*vinpearl\D{0,25}?(?<!\d)(\d{6})(?!\d)",
    r"in\s+the\s+my\s*vinpearl\s+app\D{0,25}?(?<!\d)(\d{6})(?!\d)",
    r"vào\s*ứng\s*dụng\D{0,25}?(?<!\d)(\d{6})(?!\d)",
    r"(?<!\d)(\d{6})(?!\d)\D{0,45}?(?:mã\s*có\s*hiệu\s*lực|this\s+code\s+is\s+valid\s+for)",
    r"(?:mã\s*xác\s*thực|ma\s*xac\s*thuc|mã\s*xác\s*nhận|verification\s*code|"
    r"one[\s-]*time\s*password|otp(?:\s*code)?)\D{0,70}?(?<!\d)(\d{6})(?!\d)",
    r"(?<!\d)(\d{6})(?!\d)\D{0,50}?(?:hiệu\s*lực|valid\s*for|expires?\s*in|phút|minutes)",
)

_HEX_COLOR = re.compile(r"#[0-9a-fA-F]{6}\b")
_SIX = re.compile(r"(?<!\d)(\d{6})(?!\d)")
_YEAR = re.compile(r"^(?:19|20)\d{2}$")


def _normalize(text: str) -> str:
    """Chuẩn hoá text trước khi tìm mã: NFC, bỏ zero-width, gộp '5 7 6 0 0 6' -> '576006'."""
    if not text:
        return ""
    s = unicodedata.normalize("NFC", str(text))
    s = s.replace("\u200b", "").replace("\u200c", "").replace("\u200d", "").replace("\ufeff", "")
    s = s.replace("\u00a0", " ").replace("\u202f", " ")
    s = _HEX_COLOR.sub(" ", s)
    # gộp nhóm số bị tách bằng space/tab/dấu chấm/gạch, lặp 3 lần cho "5 7 6 . 0 0 6"
    for _ in range(3):
        s = re.sub(r"(?<=\d)[ \t.\-–—•·|](?=\d)", "", s)
    return s


def _is_valid_code(code: str) -> bool:
    """Loại mã giả: năm 19xx/20xx, mã nằm trong chuỗi số dài, số lặp vô nghĩa."""
    if not code or len(code) != 6 or not code.isdigit():
        return False
    if _YEAR.match(code):
        return False
    if code in ("000000", "111111", "123456"):  # 123456 hay là placeholder trong template
        return False
    return True


def extract_otp_candidates(text: str) -> List[str]:
    """Trả về tất cả mã 6 số hợp lệ theo thứ tự ưu tiên (đã lọc nhiễu)."""
    s = _normalize(text)
    if not s:
        return []
    out: List[str] = []
    for pat in _STRICT_PATTERNS:
        for m in re.finditer(pat, s, flags=re.IGNORECASE):
            code = m.group(1)
            if _is_valid_code(code) and code not in out:
                out.append(code)
    for m in _SIX.finditer(s):
        code = m.group(1)
        if _is_valid_code(code) and code not in out:
            out.append(code)
    return out


def extract_otp(text: str, is_vinpearl: bool = False) -> Optional[str]:
    """Lấy 1 mã OTP từ text. Trả None nếu không có."""
    if is_vinpearl and not is_vinpearl_text(text):
        return None
    codes = extract_otp_candidates(text)
    return codes[0] if codes else None


def is_vinpearl_text(text: str) -> bool:
    """Mail có phải của Vinpearl/CloudHMS không (tránh bốc OTP ngân hàng/Shopee/Google)."""
    low = (text or "").lower()
    has_brand = any(k in low for k in BRAND_KEYS)
    has_topic = any(k in low for k in TOPIC_KEYS)
    return has_brand and has_topic


# ----------------------------------------------------------------------------
# Tiện ích mail
# ----------------------------------------------------------------------------

def _decode_hdr(value: Optional[str]) -> str:
    if not value:
        return ""
    try:
        out: List[str] = []
        for chunk, cs in decode_header(value):
            if isinstance(chunk, bytes):
                for enc in (cs, "utf-8", "cp1258", "windows-1252", "latin-1"):
                    if not enc:
                        continue
                    try:
                        out.append(chunk.decode(enc))
                        break
                    except (UnicodeDecodeError, LookupError):
                        continue
                else:
                    out.append(chunk.decode("utf-8", errors="replace"))
            else:
                out.append(chunk)
        return "".join(out)
    except Exception:
        return str(value)


def _part_to_text(part) -> str:
    try:
        payload = part.get_payload(decode=True)
    except Exception:
        payload = None
    if payload is None:
        raw = part.get_payload()
        return raw if isinstance(raw, str) else ""

    charset = part.get_content_charset() or "utf-8"
    for cs in (charset, "utf-8", "cp1258", "windows-1252", "latin-1"):
        try:
            return payload.decode(cs, errors="strict")
        except Exception:
            continue
    return payload.decode("utf-8", errors="replace")


def _html_to_text(html: str) -> str:
    s = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", html or "")
    s = re.sub(r"(?i)<br\s*/?>", "\n", s)
    s = re.sub(r"(?i)</(p|div|tr|td|h\d|li)>", "\n", s)
    s = re.sub(r"(?s)<[^>]+>", " ", s)
    s = unescape(s)
    s = re.sub(r"[ \t]{2,}", " ", s)
    return s


def message_body_text(msg) -> str:
    """Lấy toàn bộ text (plain + html đã strip) của 1 email."""
    chunks: List[str] = []
    if msg.is_multipart():
        for part in msg.walk():
            ctype = (part.get_content_type() or "").lower()
            if part.get_content_maintype() == "multipart":
                continue
            if ctype in ("text/plain", "text/html"):
                body = _part_to_text(part)
                chunks.append(body if ctype == "text/plain" else _html_to_text(body))
    else:
        body = _part_to_text(msg)
        ctype = (msg.get_content_type() or "").lower()
        chunks.append(body if ctype != "text/html" else _html_to_text(body))
    return "\n".join(chunks)


def _parse_internaldate(meta: bytes) -> Optional[datetime]:
    try:
        m = re.search(rb'INTERNALDATE\s+"([^"]+)"', meta or b"")
        if not m:
            return None
        t = imaplib.Internaldate2tuple(b'"' + m.group(1) + b'"')  # type: ignore[attr-defined]
        if t is None:
            return None
        return datetime(*t[:6], tzinfo=timezone.utc)
    except Exception:
        return None


def _num_from_meta(meta: bytes, key: bytes) -> Optional[int]:
    m = re.search(rb"\b" + key + rb"\s+(\d+)", meta or b"", re.IGNORECASE)
    return int(m.group(1)) if m else None


# ----------------------------------------------------------------------------
# Reader
# ----------------------------------------------------------------------------

class MailOtpReader:
    """Đọc OTP từ 1 hộp thư bằng IMAP + App Password."""

    def __init__(
        self,
        email_addr: str,
        app_password: str,
        *,
        max_age_min: int = 10,
        folders: Optional[Sequence[str]] = None,
        host: Optional[str] = None,
        port: Optional[int] = None,
        timeout: float = 20.0,
        allow_unbranded: bool = False,
        state_path: Optional[str] = STATE_PATH,
    ) -> None:
        self.email = (email_addr or "").strip()
        # App Password hay hiển thị dạng "abcd efgh ijkl mnop" -> phải bỏ space
        self.password = re.sub(r"\s+", "", str(app_password or ""))
        self.max_age_min = max(1, int(max_age_min))
        self.timeout = timeout
        self.allow_unbranded = allow_unbranded
        self.state_path = state_path

        domain = self.email.split("@")[-1].lower() if "@" in self.email else ""
        auto_host, auto_port = HOST_MAP.get(domain, (f"imap.{domain}" if domain else "", 993))
        self.host = host or auto_host
        self.port = int(port or auto_port)
        self.folders = list(folders) if folders else self._default_folders(domain)

        self._conn: Optional[imaplib.IMAP4_SSL] = None
        self._used: set = self._load_state()
        self.last_error: Optional[str] = None

    # -- state (nhớ mã đã dùng, tránh gửi lại mã cũ cho đơn sau) ------------
    @staticmethod
    def _default_folders(domain: str) -> List[str]:
        if "gmail" in domain or "googlemail" in domain:
            return list(DEFAULT_FOLDERS["gmail"])
        if "yahoo" in domain or "ymail" in domain or "rocketmail" in domain:
            return list(DEFAULT_FOLDERS["yahoo"])
        if domain in ("outlook.com", "hotmail.com", "live.com", "msn.com"):
            return list(DEFAULT_FOLDERS["outlook"])
        return list(DEFAULT_FOLDERS["other"])

    def _load_state(self) -> set:
        if not self.state_path or not os.path.exists(self.state_path):
            return set()
        try:
            with open(self.state_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            now = time.time()
            # giữ trong 6 giờ
            return {k for k, ts in (data.items() if isinstance(data, dict) else []) if now - float(ts) < 21600}
        except Exception:
            return set()

    def _save_state(self) -> None:
        if not self.state_path:
            return
        try:
            now = time.time()
            data = {k: ts for k, ts in getattr(self, "_used_ts", {}).items() if now - ts < 21600}
            with open(self.state_path, "w", encoding="utf-8") as f:
                json.dump(data, f)
        except Exception:
            pass

    def _remember(self, key: str) -> None:
        self._used.add(key)
        if not hasattr(self, "_used_ts"):
            self._used_ts: Dict[str, float] = {}
        self._used_ts[key] = time.time()
        self._save_state()

    # -- kết nối ----------------------------------------------------------
    def connect(self) -> None:
        if self._conn is not None:
            return
        if not self.host:
            raise ValueError("Không xác định được IMAP host, truyền host=...")
        ctx = ssl.create_default_context()
        try:
            self._conn = imaplib.IMAP4_SSL(self.host, self.port, ssl_context=ctx, timeout=self.timeout)
        except TypeError:  # Python < 3.9
            self._conn = imaplib.IMAP4_SSL(self.host, self.port, ssl_context=ctx)
        try:
            self._conn.login(self.email, self.password)
        except imaplib.IMAP4.error as exc:
            self._conn = None
            msg = str(exc).lower()
            if "application-specific password" in msg or "invalid credentials" in msg or "auth" in msg:
                raise RuntimeError("AUTH_FAILED") from exc
            raise

    def close(self) -> None:
        if self._conn is None:
            return
        try:
            self._conn.logout()
        except Exception:
            pass
        self._conn = None

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, *exc):
        self.close()

    # -- quét hộp thư ------------------------------------------------------
    def _fetch_folder(self, folder: str) -> List[Dict[str, Any]]:
        assert self._conn is not None
        out: List[Dict[str, Any]] = []
        try:
            typ, _ = self._conn.select(f'"{folder}"' if " " in folder else folder, readonly=True)
        except Exception:
            return out
        if typ != "OK":
            return out

        since = (datetime.now() - timedelta(days=SCAN_DAYS)).strftime("%d-%b-%Y")
        try:
            typ, data = self._conn.search(None, "SINCE", since)
        except Exception:
            return out
        if typ != "OK" or not data or not data[0]:
            return out

        ids = data[0].split()[-MAX_MESSAGES:]
        if not ids:
            return out
        try:
            typ, fetched = self._conn.fetch(b",".join(ids), "(INTERNALDATE BODY.PEEK[])")
        except Exception:
            return out
        if typ != "OK" or not fetched:
            return out

        for item in fetched:
            if not isinstance(item, tuple) or len(item) < 2:
                continue
            meta, raw = item[0], item[1]
            if not isinstance(raw, (bytes, bytearray)):
                continue
            try:
                msg = email.message_from_bytes(bytes(raw))
            except Exception:
                continue

            dt = _parse_internaldate(meta if isinstance(meta, bytes) else b"")
            if dt is None:
                try:
                    from email.utils import parsedate_to_datetime
                    dt = parsedate_to_datetime(msg.get("Date"))
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=timezone.utc)
                except Exception:
                    dt = datetime.now(timezone.utc)

            subject = _decode_hdr(msg.get("Subject"))
            sender = _decode_hdr(msg.get("From"))
            body = message_body_text(msg)
            blob = f"{subject}\n{sender}\n{body}"

            out.append({
                "folder": folder,
                "uid": _num_from_meta(meta if isinstance(meta, bytes) else b"", b"UID"),
                "msgid": (msg.get("Message-ID") or "").strip() or f"{folder}:{_num_from_meta(meta if isinstance(meta, bytes) else b'', b'UID')}",
                "dt": dt,
                "ts": dt.timestamp(),
                "subject": subject,
                "from": sender,
                "text": blob,
                "vinpearl": is_vinpearl_text(blob),
            })
        return out

    def _scan_all(self) -> List[Dict[str, Any]]:
        assert self._conn is not None
        rows: List[Dict[str, Any]] = []
        for folder in self.folders:
            try:
                rows.extend(self._fetch_folder(folder))
            except (imaplib.IMAP4.abort, socket.error, OSError):
                # mất kết nối -> thử nối lại 1 lần
                self.close()
                self.connect()
                try:
                    rows.extend(self._fetch_folder(folder))
                except Exception:
                    pass
        rows.sort(key=lambda r: r["ts"], reverse=True)
        return rows

    # -- API chính ---------------------------------------------------------
    def fetch_latest(
        self,
        *,
        since_ts: Optional[float] = None,
        max_age_min: Optional[int] = None,
        allow_reuse: bool = False,
    ) -> Dict[str, Any]:
        """
        Quét 1 lần, trả về OTP mới nhất.

        since_ts : chỉ nhận mail tới SAU mốc này (epoch giây). Đây là tham số nên dùng
                   trong luồng booking: lấy time.time() ngay trước khi bấm "Gửi OTP".
        """
        started = time.time()
        max_age = int(max_age_min or self.max_age_min)
        try:
            self.connect()
        except RuntimeError as exc:
            return {"ok": False, "error": str(exc), "detail": self._auth_hint()}
        except (socket.error, OSError, ssl.SSLError) as exc:
            return {"ok": False, "error": "NETWORK_ERROR", "detail": f"{type(exc).__name__}: {exc}"}

        try:
            rows = self._scan_all()
        except Exception as exc:
            self.close()
            return {"ok": False, "error": "NETWORK_ERROR", "detail": f"{type(exc).__name__}: {exc}"}

        if not rows:
            return {"ok": False, "error": "NO_MAIL", "scanned": 0, "elapsed_ms": int((time.time() - started) * 1000)}

        if since_ts:
            rows = [r for r in rows if r["ts"] >= float(since_ts) - 5]
            if not rows:
                return {"ok": False, "error": "NO_MAIL", "scanned": 0, "note": "chưa có mail mới sau mốc since_ts"}

        now = time.time()
        best_old: Optional[Dict[str, Any]] = None
        scanned = 0
        for row in rows:
            age_s = now - row["ts"]
            if age_s > max_age * 60:
                if row["vinpearl"]:
                    best_old = best_old or row
                continue
            if row["vinpearl"] or self.allow_unbranded:
                scanned += 1
                code = extract_otp(row["text"], is_vinpearl=row["vinpearl"])
                if not code:
                    continue
                if not allow_reuse:
                    if row["msgid"] in self._used or f"{row['msgid']}:{code}" in self._used:
                        continue
                    self._remember(row["msgid"])
                    self._remember(f"{row['msgid']}:{code}")
                return {
                    "ok": True,
                    "otp": code,
                    "source": "imap",
                    "folder": row["folder"],
                    "subject": row["subject"],
                    "from": row["from"],
                    "mail_ts": int(row["ts"]),
                    "mail_time": row["dt"].astimezone().strftime("%Y-%m-%d %H:%M:%S"),
                    "age_s": int(age_s),
                    "scanned": scanned,
                    "elapsed_ms": int((time.time() - started) * 1000),
                }

        if best_old is not None:
            return {
                "ok": False,
                "error": "AGE_TOO_OLD",
                "subject": best_old["subject"],
                "age_s": int(now - best_old["ts"]),
                "max_age_min": max_age,
                "scanned": scanned,
            }
        return {"ok": False, "error": "NO_MAIL", "scanned": scanned,
                "note": "không có mail Vinpearl trong cửa sổ thời gian"}

    def wait_for_new(
        self,
        *,
        since_ts: Optional[float] = None,
        timeout_s: float = 180.0,
        interval_s: float = 6.0,
        max_age_min: Optional[int] = None,
        stop_flag: Optional[Any] = None,
    ) -> Dict[str, Any]:
        """Poll tới khi có OTP hoặc hết timeout. Giữ 1 kết nối, không login lại mỗi lần."""
        t_start = time.time()
        since = since_ts if since_ts else t_start - 45
        last: Dict[str, Any] = {"ok": False, "error": "TIMEOUT"}
        while time.time() - t_start < timeout_s:
            if stop_flag is not None and stop_flag():
                return {"ok": False, "error": "CANCELLED", "wait_s": int(time.time() - t_start)}
            res = self.fetch_latest(since_ts=since, max_age_min=max_age_min)
            if res.get("ok"):
                res["wait_s"] = int(time.time() - t_start)
                return res
            last = res
            if res.get("error") in ("AUTH_FAILED", "IMAP_DISABLED", "NETWORK_ERROR"):
                res["wait_s"] = int(time.time() - t_start)
                return res
            time.sleep(interval_s)
        out = dict(last)
        out.update({"ok": False, "error": "TIMEOUT", "wait_s": int(time.time() - t_start)})
        return out

    @staticmethod
    def _auth_hint() -> str:
        return (
            "Kiểm tra: (1) đã bật xác minh 2 bước chưa (Gmail bắt buộc), "
            "(2) App Password 16 ký tự đã bỏ khoảng trắng chưa, "
            "(3) tài khoản Workspace có thể bị admin chặn app password, "
            "(4) Yahoo/Gmail có thể chặn nếu IP bị coi là đăng nhập lạ."
        )

    # -- tự kiểm tra offline ----------------------------------------------
    @staticmethod
    def selftest() -> int:
        cases = [
            ("vui lòng nhập mã xác thực dưới đây vào ứng dụng MyVinpearl:\n 985454 \nMã có hiệu lực trong 5 phút", "985454"),
            ("Mã xác thực của bạn là 5 7 6 0 0 6", "576006"),
            ("Mã xác thực: 4.8.2.9.1.7 (hiệu lực 10 phút)", "482917"),
            ("Your verification code is 903112. Valid for 5 minutes.", "903112"),
            ("Mã OTP: 771234", "771234"),
        ]
        bad = [
            "Mã đặt phòng 123456 đã được xác nhận",   # placeholder
            "Năm 2026 tháng 12",                      # năm
            "Mã đơn 9988776655",                      # chuỗi số dài
        ]
        fail = 0
        for text, want in cases:
            got = extract_otp(text)
            ok = got == want
            print(("  OK   " if ok else "  FAIL ") + f"{want} <- {got!r} :: {text[:50]!r}")
            fail += 0 if ok else 1
        for text in bad:
            got = extract_otp_candidates(text)
            ok = got == []
            print(("  OK   " if ok else "  FAIL ") + f"reject :: got={got} :: {text[:50]!r}")
            fail += 0 if ok else 1
        print("SELFTEST", "PASS" if fail == 0 else f"FAIL ({fail})")
        return 0 if fail == 0 else 1


# ----------------------------------------------------------------------------
# Hàm tiện dụng 1 dòng
# ----------------------------------------------------------------------------

def read_otp(email_addr: str, app_password: str, *, max_age_min: int = 10,
             since_ts: Optional[float] = None, **kw) -> Dict[str, Any]:
    with MailOtpReader(email_addr, app_password, max_age_min=max_age_min, **kw) as r:
        return r.fetch_latest(since_ts=since_ts)


def wait_for_otp(email_addr: str, app_password: str, *, timeout_s: int = 180,
                 since_ts: Optional[float] = None, max_age_min: int = 10, **kw) -> Dict[str, Any]:
    with MailOtpReader(email_addr, app_password, max_age_min=max_age_min, **kw) as r:
        return r.wait_for_new(since_ts=since_ts, timeout_s=timeout_s)


# ----------------------------------------------------------------------------
# HTTP server nhỏ (chỉ khi app Android cần gọi qua mạng - tuỳ chọn)
# ----------------------------------------------------------------------------

def serve(port: int = 8787, host: str = "127.0.0.1") -> None:
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class Handler(BaseHTTPRequestHandler):
        server_version = "OtpReaderPy/1.0"

        def _json(self, code: int, payload: Dict[str, Any]) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.end_headers()
            self.wfile.write(body)

        def do_OPTIONS(self):  # noqa: N802
            self._json(200, {"ok": True})

        def do_GET(self):  # noqa: N802
            if self.path.split("?")[0] in ("/health", "/"):
                self._json(200, {"ok": True, "service": "otp-reader-py", "ts": int(time.time())})
            else:
                self._json(404, {"ok": False, "error": "NOT_FOUND"})

        def do_POST(self):  # noqa: N802
            path = self.path.split("?")[0]
            if path not in ("/api/ext/otp_imap", "/api/otp", "/otp"):
                self._json(404, {"ok": False, "error": "NOT_FOUND"})
                return
            try:
                length = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(length) or b"{}")
            except Exception:
                self._json(400, {"ok": False, "error": "BAD_JSON"})
                return

            addr = body.get("email") or os.environ.get("OTP_EMAIL")
            pwd = body.get("app_password") or body.get("password") or os.environ.get("OTP_APP_PASSWORD")
            if not addr or not pwd:
                self._json(400, {"ok": False, "error": "MISSING_CREDENTIALS"})
                return
            try:
                reader = MailOtpReader(
                    addr, pwd,
                    max_age_min=int(body.get("max_age_min") or 10),
                    allow_unbranded=bool(body.get("allow_unbranded")),
                )
                if body.get("wait"):
                    res = reader.wait_for_new(
                        since_ts=float(body["not_before"]) if body.get("not_before") else None,
                        timeout_s=int(body.get("timeout_s") or 180),
                    )
                else:
                    res = reader.fetch_latest(
                        since_ts=float(body["not_before"]) if body.get("not_before") else None,
                    )
                reader.close()
                self._json(200 if res.get("ok") else 200, res)
            except Exception as exc:
                self._json(200, {"ok": False, "error": "SERVER_ERROR", "detail": f"{type(exc).__name__}: {exc}"})

        def log_message(self, fmt, *args):  # bớt ồn
            sys.stderr.write("[http] " + (fmt % args) + "\n")

    srv = ThreadingHTTPServer((host, port), Handler)
    print(f"OTP reader đang chạy: http://{host}:{port}", flush=True)
    print(f"  GET  /health", flush=True)
    print(f"  POST /api/ext/otp_imap  {{email, app_password, max_age_min, not_before, wait, timeout_s}}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nstop.")
    finally:
        srv.server_close()


# ----------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------

def _parse_host_list(raw: Optional[str]) -> Optional[List[str]]:
    if not raw:
        return None
    return [x.strip() for x in raw.split(",") if x.strip()]


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Đọc OTP Vinpearl từ Gmail/Yahoo qua IMAP + App Password")
    ap.add_argument("--email", default=os.environ.get("OTP_EMAIL"))
    ap.add_argument("--pass", dest="password", default=os.environ.get("OTP_APP_PASSWORD"))
    ap.add_argument("--max-age", type=int, default=10, help="cửa sổ mail tối đa (phút), mặc định 10")
    ap.add_argument("--since", type=float, default=None, help="chỉ lấy mail sau mốc epoch giây này")
    ap.add_argument("--wait", type=int, default=0, help="chờ tối đa N giây cho tới khi có OTP")
    ap.add_argument("--interval", type=float, default=6.0, help="giây giữa mỗi lần poll")
    ap.add_argument("--folders", default=None, help='danh sách folder, vd "INBOX,Bulk Mail"')
    ap.add_argument("--host", default=None)
    ap.add_argument("--port", type=int, default=None)
    ap.add_argument("--allow-unbranded", action="store_true", help="cho phép mail không phải Vinpearl")
    ap.add_argument("--json", action="store_true", help="in JSON")
    ap.add_argument("--serve", action="store_true", help="chạy HTTP server")
    ap.add_argument("--listen", default="127.0.0.1", help="địa chỉ bind khi --serve")
    ap.add_argument("--listen-port", type=int, default=8787)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)

    if args.selftest:
        return MailOtpReader.selftest()
    if args.serve:
        serve(port=args.listen_port, host=args.listen)
        return 0

    if not args.email or not args.password:
        ap.error("cần --email và --pass (hoặc env OTP_EMAIL / OTP_APP_PASSWORD)")

    reader = MailOtpReader(
        args.email, args.password,
        max_age_min=args.max_age,
        folders=_parse_host_list(args.folders),
        host=args.host, port=args.port,
        allow_unbranded=args.allow_unbranded,
    )
    if args.wait:
        res = reader.wait_for_new(since_ts=args.since, timeout_s=args.wait, interval_s=args.interval)
    else:
        res = reader.fetch_latest(since_ts=args.since)
    reader.close()

    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif res.get("ok"):
        print(f"OTP: {res['otp']}  (folder={res.get('folder')}, {res.get('age_s')}s trước, "
              f"{res.get('elapsed_ms')}ms)")
        print(f"Subject: {res.get('subject')}")
    else:
        print(f"KHÔNG LẤY ĐƯỢC OTP -> {res.get('error')}")
        if res.get("detail"):
            print(f"Chi tiết: {res['detail']}")
    return 0 if res.get("ok") else 2


def infer_imap_host(email_addr: str, custom_host: str = "", custom_port: int = 993):
    host = (custom_host or "").strip()
    port = int(custom_port or 993)
    if host:
        return host, port
    domain = (email_addr or "").strip().lower().split("@")[-1] if "@" in (email_addr or "") else ""
    if domain in HOST_MAP:
        return HOST_MAP[domain]
    return (f"imap.{domain}", port) if domain else ("imap.gmail.com", port)


def fetch_latest_vinpearl_otp(
    email_addr: str,
    app_password: str,
    imap_host: str = "",
    imap_port: int = 993,
    max_age_seconds: int = 600,
    min_epoch: float = 0.0,
    seen_message_ids=None,
    check_spam: bool = True,
):
    reader = MailOtpReader(
        email_addr=email_addr,
        app_password=app_password,
        max_age_min=max(1, int(max_age_seconds // 60) or 10),
        host=(imap_host or None),
        port=int(imap_port or 993),
    )
    try:
        res = reader.fetch_latest(since_ts=(min_epoch if min_epoch and min_epoch > 0 else None))
        if res.get("ok"):
            return res.get("otp"), res.get("message_id"), f"Đọc thành công từ {email_addr} ({res.get('folder')}, {res.get('age_s')}s)"
        return None, None, f"{res.get('error')}: {res.get('detail') or 'Chưa có email OTP mới'}"
    finally:
        reader.close()


def poll_vinpearl_otp(
    email_addr: str,
    app_password: str,
    imap_host: str = "",
    imap_port: int = 993,
    timeout_seconds: int = 120,
    poll_interval: float = 2.0,
    min_epoch: float = 0.0,
    seen_message_ids=None,
    stop_event=None,
):
    reader = MailOtpReader(
        email_addr=email_addr,
        app_password=app_password,
        max_age_min=10,
        host=(imap_host or None),
        port=int(imap_port or 993),
    )
    try:
        res = reader.wait_for_new(
            since_ts=(min_epoch if min_epoch and min_epoch > 0 else None),
            timeout_s=float(timeout_seconds),
            interval_s=float(poll_interval),
            stop_flag=(stop_event.is_set if stop_event is not None else None),
        )
        if res.get("ok"):
            return res.get("otp"), res.get("message_id"), f"Đọc thành công từ {email_addr} ({res.get('folder')}, {res.get('age_s')}s)"
        return None, None, f"{res.get('error')}: {res.get('detail') or 'Hết thời gian chờ OTP'}"
    finally:
        reader.close()


def test_imap_connection(
    email_addr: str,
    app_password: str,
    imap_host: str = "",
    imap_port: int = 993,
):
    addr = (email_addr or "").strip()
    pwd = (app_password or "").strip()
    if not addr or not pwd:
        return False, "Vui lòng nhập Email và App Password IMAP (16 ký tự)."
    host, port = infer_imap_host(addr, imap_host, imap_port)
    reader = MailOtpReader(
        email_addr=addr,
        app_password=pwd,
        max_age_min=1440,
        host=(imap_host or None),
        port=port,
    )
    try:
        res = reader.fetch_latest(allow_reuse=True)
        if res.get("ok"):
            return True, f"Kết nối {host}:{port} thành công! OTP Vinpearl gần nhất: {res['otp']} (folder={res.get('folder')}, {res.get('age_s')}s trước)."
        err = res.get("error") or ""
        if err in ("NO_MAIL", "AGE_TOO_OLD"):
            return True, f"Kết nối {host}:{port} thành công! (Chưa có email OTP Vinpearl trong 24h qua)."
        return False, f"Lỗi {err} ({host}:{port}): {res.get('detail') or 'Kiểm tra lại App Password / 2FA.'}"
    finally:
        reader.close()


if __name__ == "__main__":
    sys.exit(main())
