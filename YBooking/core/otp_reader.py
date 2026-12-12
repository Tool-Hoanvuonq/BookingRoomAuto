# -*- coding: utf-8 -*-
"""
core.otp_reader - Tự động đọc mã OTP 6 số MyVinpearl 6.2.4 từ Gmail / Yahoo / IMAP.

Hỗ trợ:
- Tự nhận diện IMAP host theo đuôi email (gmail.com, yahoo.com, outlook.com, icloud.com...).
- Quét cả INBOX lẫn thư mục Spam / Junk / Bulk (MyVinpearl hay rơi vào Spam).
- Lọc email Vinpearl trong khung thời gian gần nhất (mặc định 180s), loại trừ mã cũ đã dùng.
- Chỉ dùng stdlib Python (imaplib, email, ssl) — không cần cài thêm thư viện ngoài.
"""
import email
import imaplib
import logging
import re
import ssl
import time
from email.header import decode_header
from email.utils import parsedate_to_datetime
from typing import Dict, List, Optional, Set, Tuple

logger = logging.getLogger("OtpReader")

DEFAULT_IMAP_HOSTS: Dict[str, Tuple[str, int]] = {
    "gmail.com": ("imap.gmail.com", 993),
    "googlemail.com": ("imap.gmail.com", 993),
    "yahoo.com": ("imap.mail.yahoo.com", 993),
    "yahoo.com.vn": ("imap.mail.yahoo.com", 993),
    "ymail.com": ("imap.mail.yahoo.com", 993),
    "outlook.com": ("outlook.office365.com", 993),
    "hotmail.com": ("outlook.office365.com", 993),
    "live.com": ("outlook.office365.com", 993),
    "icloud.com": ("imap.mail.me.com", 993),
    "me.com": ("imap.mail.me.com", 993),
}

SPAM_FOLDER_CANDIDATES = (
    "INBOX",
    '"[Gmail]/Spam"',
    "[Gmail]/Spam",
    "Spam",
    "Bulk",
    "Bulk Mail",
    "Junk",
    "Junk Email",
)

VINPEARL_KEYWORDS = (
    "vinpearl",
    "cloudhms",
    "myvinpearl",
    "xác thực",
    "xac thuc",
    "mã xác thực",
    "ma xac thuc",
    "otp",
    "đặt phòng",
    "dat phong",
    "booking",
)


def infer_imap_host(email_addr: str, custom_host: str = "", custom_port: int = 993) -> Tuple[str, int]:
    """Tự suy ra IMAP host/port từ đuôi email nếu người dùng để trống."""
    host = (custom_host or "").strip()
    port = int(custom_port or 993)
    if host:
        return host, port
    domain = ""
    if "@" in (email_addr or ""):
        domain = email_addr.strip().lower().split("@", 1)[1]
    if domain in DEFAULT_IMAP_HOSTS:
        return DEFAULT_IMAP_HOSTS[domain]
    if domain:
        return f"imap.{domain}", port
    return "imap.gmail.com", port


def _decode_mime_str(val: Optional[str]) -> str:
    if not val:
        return ""
    parts = []
    for chunk, enc in decode_header(val):
        if isinstance(chunk, bytes):
            parts.append(chunk.decode(enc or "utf-8", errors="replace"))
        else:
            parts.append(str(chunk))
    return "".join(parts)


def _extract_plain_text(msg: email.message.Message) -> str:
    texts: List[str] = []
    if msg.is_multipart():
        for part in msg.walk():
            ctype = (part.get_content_type() or "").lower()
            if ctype not in ("text/plain", "text/html"):
                continue
            disp = str(part.get("Content-Disposition") or "").lower()
            if "attachment" in disp:
                continue
            payload = part.get_payload(decode=True)
            if not payload:
                continue
            charset = part.get_content_charset() or "utf-8"
            raw = payload.decode(charset, errors="replace")
            if ctype == "text/html":
                raw = re.sub(r"<style[^>]*>.*?</style>", " ", raw, flags=re.I | re.S)
                raw = re.sub(r"<script[^>]*>.*?</script>", " ", raw, flags=re.I | re.S)
                raw = re.sub(r"<[^>]+>", " ", raw)
            texts.append(raw)
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            charset = msg.get_content_charset() or "utf-8"
            raw = payload.decode(charset, errors="replace")
            raw = re.sub(r"<style[^>]*>.*?</style>", " ", raw, flags=re.I | re.S)
            raw = re.sub(r"<[^>]+>", " ", raw)
            texts.append(raw)
    return " ".join(texts)


def extract_otp_code(subject: str, body: str) -> Optional[str]:
    """Trích xuất mã OTP 6 số từ nội dung email Vinpearl (ưu tiên gần từ khóa OTP/xác thực)."""
    full = f"{subject}\n{body}"
    # Bỏ mã màu hex (#123456) & chuỗi số quá dài (>6 chữ số như SĐT/mã giao dịch)
    cleaned = re.sub(r"#[0-9a-fA-F]{6}\b", " ", full)

    # Ưu tiên 1: 6 chữ số đứng ngay gần cụm từ khóa xác thực / OTP
    near_patterns = [
        r"(?:mã\s*xác\s*thực|ma\s*xac\s*thuc|mã\s*otp|ma\s*otp|verification\s*code|otp\s*code|otp)\D{0,40}(?<!\d)(\d{6})(?!\d)",
        r"(?<!\d)(\d{6})(?!\d)\D{0,35}(?:hiệu\s*lực|hieu\s*luc|valid\s*for|phút|phut|minutes)",
    ]
    for pat in near_patterns:
        m = re.search(pat, cleaned, flags=re.I)
        if m:
            return m.group(1)

    # Ưu tiên 2: bất kỳ chuỗi đúng 6 chữ số độc lập (không phải năm/giá)
    for m in re.finditer(r"(?<!\d)(\d{6})(?!\d)", cleaned):
        code = m.group(1)
        if code.startswith("0000") or code == "123456":
            continue
        return code
    return None


def _is_vinpearl_otp_email(sender: str, subject: str, body: str) -> bool:
    hay = f"{sender} {subject} {body[:600]}".lower()
    return any(k in hay for k in VINPEARL_KEYWORDS)


def _msg_timestamp(msg: email.message.Message) -> float:
    date_hdr = msg.get("Date")
    if not date_hdr:
        return 0.0
    try:
        dt = parsedate_to_datetime(date_hdr)
        if dt is None:
            return 0.0
        return dt.timestamp()
    except Exception:
        return 0.0


def fetch_latest_vinpearl_otp(
    email_addr: str,
    app_password: str,
    imap_host: str = "",
    imap_port: int = 993,
    max_age_seconds: int = 240,
    min_epoch: float = 0.0,
    seen_message_ids: Optional[Set[str]] = None,
    check_spam: bool = True,
) -> Tuple[Optional[str], Optional[str], str]:
    """
    Quét 1 lượt IMAP tìm mã OTP 6 số mới nhất của MyVinpearl.
    Trả về: (otp_code | None, message_id | None, status_note)
    """
    addr = (email_addr or "").strip()
    pwd = (app_password or "").strip()
    if not addr or not pwd:
        return None, None, "Chưa cấu hình Email / App Password IMAP"

    host, port = infer_imap_host(addr, imap_host, imap_port)
    ctx = ssl.create_default_context()
    conn = None
    try:
        conn = imaplib.IMAP4_SSL(host, port, ssl_context=ctx, timeout=12)
        conn.login(addr, pwd)

        folders = ["INBOX"]
        if check_spam:
            folders.extend(f for f in SPAM_FOLDER_CANDIDATES if f != "INBOX")

        now_ts = time.time()
        best_code: Optional[str] = None
        best_mid: Optional[str] = None
        best_ts: float = -1.0

        checked_folders = set()
        for folder in folders:
            if folder.lower() in checked_folders:
                continue
            try:
                typ, _ = conn.select(folder, readonly=True)
                if typ != "OK":
                    continue
                checked_folders.add(folder.lower())
            except Exception:
                continue

            typ, data = conn.search(None, "ALL")
            if typ != "OK" or not data or not data[0]:
                continue
            ids = data[0].split()
            recent_ids = ids[-8:][::-1]  # 8 thư mới nhất, từ mới -> cũ

            for num in recent_ids:
                typ, msg_data = conn.fetch(num, "(RFC822)")
                if typ != "OK" or not msg_data or not msg_data[0]:
                    continue
                raw_bytes = msg_data[0][1]
                if not isinstance(raw_bytes, (bytes, bytearray)):
                    continue
                msg = email.message_from_bytes(raw_bytes)
                mid = (msg.get("Message-ID") or f"{folder}:{num.decode('ascii', 'ignore')}").strip()
                if seen_message_ids and mid in seen_message_ids:
                    continue

                ts = _msg_timestamp(msg)
                if ts > 0:
                    if max_age_seconds > 0 and (now_ts - ts) > max_age_seconds:
                        continue
                    if min_epoch > 0 and ts < (min_epoch - 20):
                        continue

                sender = _decode_mime_str(msg.get("From"))
                subject = _decode_mime_str(msg.get("Subject"))
                body = _extract_plain_text(msg)
                if not _is_vinpearl_otp_email(sender, subject, body):
                    continue

                code = extract_otp_code(subject, body)
                if code and ts >= best_ts:
                    best_ts = ts
                    best_code = code
                    best_mid = mid
            if best_code:
                break

        if best_code:
            return best_code, best_mid, f"Đọc thành công từ {addr} ({host})"
        return None, None, f"Kết nối {host} OK nhưng chưa thấy email OTP mới trong {max_age_seconds}s"
    except imaplib.IMAP4.error as e:
        return None, None, f"Lỗi đăng nhập IMAP ({host}): {e}"
    except Exception as e:
        return None, None, f"Lỗi kết nối IMAP ({host}:{port}): {e}"
    finally:
        if conn is not None:
            try:
                conn.logout()
            except Exception:
                pass


def poll_vinpearl_otp(
    email_addr: str,
    app_password: str,
    imap_host: str = "",
    imap_port: int = 993,
    timeout_seconds: int = 60,
    poll_interval: float = 2.0,
    min_epoch: float = 0.0,
    seen_message_ids: Optional[Set[str]] = None,
    stop_event=None,
) -> Tuple[Optional[str], Optional[str], str]:
    """Lặp quét IMAP mỗi `poll_interval` giây cho tới khi có OTP 6 số hoặc hết `timeout_seconds`."""
    deadline = time.time() + max(5, int(timeout_seconds))
    last_note = ""
    while time.time() < deadline:
        if stop_event is not None and stop_event.is_set():
            return None, None, "Đã hủy chờ OTP"
        code, mid, note = fetch_latest_vinpearl_otp(
            email_addr=email_addr,
            app_password=app_password,
            imap_host=imap_host,
            imap_port=imap_port,
            max_age_seconds=240,
            min_epoch=min_epoch,
            seen_message_ids=seen_message_ids,
            check_spam=True,
        )
        last_note = note
        if code:
            return code, mid, note
        # Nếu sai mật khẩu IMAP thì dừng sớm, không spam login
        if "Lỗi đăng nhập IMAP" in note:
            return None, None, note
        time.sleep(poll_interval)
    return None, None, last_note or f"Hết {timeout_seconds}s chưa nhận được email OTP"


def test_imap_connection(
    email_addr: str,
    app_password: str,
    imap_host: str = "",
    imap_port: int = 993,
) -> Tuple[bool, str]:
    """Kiểm tra đăng nhập IMAP và thử đọc mã OTP Vinpearl gần nhất (trong 24h)."""
    addr = (email_addr or "").strip()
    pwd = (app_password or "").strip()
    if not addr or not pwd:
        return False, "Vui lòng nhập Email và App Password IMAP."
    host, port = infer_imap_host(addr, imap_host, imap_port)
    code, _, note = fetch_latest_vinpearl_otp(
        email_addr=addr,
        app_password=pwd,
        imap_host=host,
        imap_port=port,
        max_age_seconds=86400,
        min_epoch=0.0,
        check_spam=True,
    )
    if "Lỗi " in note:
        return False, note
    if code:
        return True, f"Kết nối {host}:{port} thành công! Tìm thấy OTP Vinpearl gần nhất: {code}"
    return True, f"Kết nối {host}:{port} thành công! (Chưa có email OTP Vinpearl mới trong 24h qua)."

