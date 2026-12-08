# -*- coding: utf-8 -*-
"""
core.license_manager - Hệ thống Bản quyền 1 Key = 1 HWID + 1 IP Mạng + Cảnh báo Firebase/Telegram
- Đồng bộ siêu nhanh qua Firebase Realtime Database REST API (edge CDN, không cold-start).
- Phát hiện chia sẻ tool sang máy khác (lệch HWID hoặc đổi IP Public/LAN) -> đẩy cảnh báo chi tiết ngay lập tức.
- Chữ ký HMAC-SHA256 chống sửa file license.json offline.
- Lưu log truy cập (khi nào mở tool, IP nào, máy nào, khu vực Geo-IP).
"""

import hashlib
import hmac
import json
import os
import socket
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from core.config import settings

LICENSE_FILE = settings.DATA_DIR / "license.json"
SECURITY_CONFIG_FILE = settings.DATA_DIR / "security_config.json"
SECURITY_AUDIT_FILE = settings.DATA_DIR / "security_audit.json"

_SECRET_SALT = "YunoBookingAuto#2026@HoanVuonq$AntiCrackKey"
DEFAULT_SERVER_URL = "https://server-my-vinpearl.vercel.app"
_CACHED_HWID: Optional[str] = None
_CACHED_PUBLIC_IP: Optional[str] = None
_CACHED_GEO: Dict[str, str] = {}


def _ssl_ctx():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


def load_security_config() -> Dict[str, Any]:
    """Đọc cấu hình Firebase & Telegram từ env var hoặc file local gitignored (security_config.json)."""
    cfg: Dict[str, Any] = {}
    if SECURITY_CONFIG_FILE.exists():
        try:
            cfg = json.loads(SECURITY_CONFIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            cfg = {}
    return {
        "server_url": (os.environ.get("YUNO_SERVER_URL") or cfg.get("server_url") or DEFAULT_SERVER_URL).strip().rstrip("/"),
        "firebase_db_url": (os.environ.get("YUNO_FIREBASE_DB_URL") or cfg.get("firebase_db_url") or "").strip().rstrip("/"),
        "firebase_auth": (os.environ.get("YUNO_FIREBASE_AUTH") or cfg.get("firebase_auth") or "").strip(),
        "telegram_bot_token": (os.environ.get("YUNO_ALERT_BOT_TOKEN") or cfg.get("telegram_bot_token") or "").strip(),
        "telegram_chat_id": (os.environ.get("YUNO_ALERT_CHAT_ID") or cfg.get("telegram_chat_id") or "").strip(),
        "strict_ip_lock": bool(cfg.get("strict_ip_lock", False)),
    }


def get_hardware_id() -> str:
    """Sinh HWID cố định theo phần cứng máy tính (Windows MachineGuid / UUID)."""
    global _CACHED_HWID
    if _CACHED_HWID:
        return _CACHED_HWID
    raw_id = ""
    if sys.platform == "win32":
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography")
            guid, _ = winreg.QueryValueEx(key, "MachineGuid")
            winreg.CloseKey(key)
            raw_id = str(guid).strip()
        except Exception:
            pass
    if not raw_id:
        node = uuid.getnode()
        host = os.environ.get("COMPUTERNAME") or os.environ.get("HOSTNAME") or "PC"
        raw_id = f"{node}:{host}"
    h = hashlib.sha256(f"{raw_id}::{_SECRET_SALT}".encode("utf-8")).hexdigest().upper()
    _CACHED_HWID = f"YUNO-{h[0:4]}-{h[4:8]}-{h[8:12]}-{h[12:16]}"
    return _CACHED_HWID


def get_local_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def get_public_ip(force_refresh: bool = False, timeout: float = 1.5) -> str:
    global _CACHED_PUBLIC_IP
    if _CACHED_PUBLIC_IP and not force_refresh and _CACHED_PUBLIC_IP != "Unknown":
        return _CACHED_PUBLIC_IP
    for url in ("https://api.ipify.org", "https://icanhazip.com", "https://checkip.amazonaws.com"):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "YunoBookingGuard/2.0"})
            with urllib.request.urlopen(req, timeout=timeout, context=_ssl_ctx()) as resp:
                if resp.status == 200:
                    ip = resp.read().decode("utf-8").strip()
                    if ip:
                        _CACHED_PUBLIC_IP = ip
                        return ip
        except Exception:
            continue
    return _CACHED_PUBLIC_IP or "Unknown"


def get_device_name() -> str:
    try:
        host = socket.gethostname()
    except Exception:
        host = "PC"
    os_name = "Windows" if sys.platform == "win32" else sys.platform
    return f"{host} ({os_name})"


def get_geo_location(ip: str) -> str:
    if not ip or ip in ("127.0.0.1", "Unknown", "localhost"):
        return "Local"
    if ip in _CACHED_GEO:
        return _CACHED_GEO[ip]
    try:
        url = f"http://ip-api.com/json/{ip}?fields=status,country,city,isp"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=1.8) as r:
            if r.status == 200:
                d = json.loads(r.read().decode("utf-8"))
                if d.get("status") == "success":
                    geo = f"{d.get('city', '')}, {d.get('country', '')} ({d.get('isp', '')})".strip(", ")
                    _CACHED_GEO[ip] = geo
                    return geo
    except Exception:
        pass
    return "Việt Nam"


def compute_license_signature(lic: Dict[str, Any]) -> str:
    """Ký HMAC-SHA256 toàn bộ trường cốt lõi để chống sửa file license.json offline."""
    canonical = "|".join([
        str(lic.get("key", "")),
        str(lic.get("hwid", "")),
        str(lic.get("bound_public_ip", "")),
        str(lic.get("bound_local_ip", "")),
        str(lic.get("expires_at", 0)),
        str(lic.get("plan", "")),
    ])
    return hmac.new(_SECRET_SALT.encode("utf-8"), canonical.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_local_license_signature(lic: Dict[str, Any]) -> bool:
    sig = str(lic.get("signature", ""))
    if not sig:
        return False
    expected = compute_license_signature(lic)
    return hmac.compare_digest(sig, expected)


def load_license() -> Optional[Dict[str, Any]]:
    if not LICENSE_FILE.exists():
        return None
    try:
        return json.loads(LICENSE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return None


def save_license(lic: Dict[str, Any]) -> None:
    lic = dict(lic)
    lic["signature"] = compute_license_signature(lic)
    LICENSE_FILE.parent.mkdir(parents=True, exist_ok=True)
    LICENSE_FILE.write_text(json.dumps(lic, indent=2, ensure_ascii=False), encoding="utf-8")


def _append_local_audit(event: Dict[str, Any]) -> None:
    try:
        SECURITY_AUDIT_FILE.parent.mkdir(parents=True, exist_ok=True)
        arr = []
        if SECURITY_AUDIT_FILE.exists():
            try:
                arr = json.loads(SECURITY_AUDIT_FILE.read_text(encoding="utf-8"))
                if not isinstance(arr, list):
                    arr = []
            except Exception:
                arr = []
        arr.append(event)
        arr = arr[-200:]
        SECURITY_AUDIT_FILE.write_text(json.dumps(arr, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def _vercel_server_post(endpoint: str, payload: Dict[str, Any], timeout: float = 4.0) -> Tuple[int, Optional[Dict[str, Any]]]:
    cfg = load_security_config()
    base = cfg["server_url"]
    if not base:
        return 0, None
    url = f"{base}/{endpoint.lstrip('/')}"
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={"Content-Type": "application/json", "User-Agent": "YunoBookingGuard/2.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_ssl_ctx()) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        try:
            raw = e.read().decode("utf-8")
            return e.code, (json.loads(raw) if raw else {})
        except Exception:
            return e.code, None
    except Exception:
        return 0, None


def _firebase_request(path: str, method: str = "GET", payload: Optional[Dict[str, Any]] = None, timeout: float = 3.5) -> Optional[Any]:
    cfg = load_security_config()
    base = cfg["firebase_db_url"]
    if not base:
        return None
    auth = cfg["firebase_auth"]
    clean_path = path.lstrip("/")
    url = f"{base}/{clean_path}.json" + (f"?auth={auth}" if auth else "")
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={"Content-Type": "application/json", "User-Agent": "YunoBookingGuard/2.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_ssl_ctx()) as resp:
            if resp.status in (200, 204):
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else {}
    except Exception:
        return None
    return None


def _send_telegram_security_alert(text: str) -> None:
    cfg = load_security_config()
    token = cfg["telegram_bot_token"]
    chat_id = cfg["telegram_chat_id"]
    if not token or not chat_id:
        return
    try:
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        payload = json.dumps({"chat_id": chat_id, "text": text, "parse_mode": "HTML"}).encode("utf-8")
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=3.0, context=_ssl_ctx()).close()
    except Exception:
        pass


def push_security_event(threat_type: str, details: str, extra: Optional[Dict[str, Any]] = None, lock_key_remote: bool = False) -> Dict[str, Any]:
    """
    Ghi nhận & đẩy cảnh báo an ninh (chia sẻ tool, đổi IP, crack, debugger, sửa file)
    lên Firebase Realtime DB + Telegram + file audit cục bộ.
    """
    lic = load_license() or {}
    key_str = str(lic.get("key") or "UNACTIVATED")
    hwid = get_hardware_id()
    pub_ip = get_public_ip(force_refresh=True)
    lan_ip = get_local_ip()
    dev_name = get_device_name()
    geo = get_geo_location(pub_ip)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ts_key = str(int(time.time() * 1000))

    event: Dict[str, Any] = {
        "key": key_str,
        "threat_type": threat_type,
        "details": details,
        "hwid": hwid,
        "bound_hwid": lic.get("hwid", ""),
        "public_ip": pub_ip,
        "bound_public_ip": lic.get("bound_public_ip", ""),
        "local_ip": lan_ip,
        "bound_local_ip": lic.get("bound_local_ip", ""),
        "device_name": dev_name,
        "geo_location": geo,
        "timestamp": now_str,
    }
    if extra:
        event.update(extra)

    _append_local_audit(event)
    _vercel_server_post("/api/license/report-tamper", event)
    _firebase_request(f"security_alerts/{ts_key}", method="PUT", payload=event)
    if lock_key_remote and key_str != "UNACTIVATED":
        _firebase_request(
            f"licenses/{key_str}",
            method="PATCH",
            payload={"status": "locked", "is_active": False, "lock_reason": f"{threat_type}: {details}", "locked_at": now_str},
        )

    tg_msg = (
        f"🚨 <b>YUNO SECURITY ALERT [{threat_type}]</b>\n"
        f"• Key: <code>{key_str}</code>\n"
        f"• Chi tiết: {details}\n"
        f"• Thời gian: {now_str}\n"
        f"• Máy: <code>{dev_name}</code>\n"
        f"• HWID: <code>{hwid}</code>\n"
        f"• IP Public: <code>{pub_ip}</code> (Gốc: <code>{lic.get('bound_public_ip', '-')}</code>)\n"
        f"• IP LAN: <code>{lan_ip}</code> · Khu vực: {geo}"
    )
    _send_telegram_security_alert(tg_msg)
    return event


def verify_key_and_ip_binding() -> Tuple[bool, str, str]:
    """
    Kiểm tra 1 Key = 1 HWID + 1 IP Mạng + Trạng thái từ Firebase.
    Trả về: (ok, threat_code, message)
    """
    lic = load_license()
    if not lic:
        return True, "", "Chưa kích hoạt key cục bộ"

    # 1. Chống sửa file license.json offline
    if not verify_local_license_signature(lic):
        return False, "TAMPER_LICENSE_FILE", "File license.json bị chỉnh sửa chữ ký HMAC trái phép!"

    cur_hwid = get_hardware_id()
    bound_hwid = str(lic.get("hwid") or "")
    if bound_hwid and bound_hwid != cur_hwid:
        return (
            False,
            "KEY_SHARED_OTHER_PC",
            f"Tool bị copy sang máy khác! HWID gốc {bound_hwid} ≠ HWID hiện tại {cur_hwid}",
        )

    cur_pub_ip = get_public_ip(force_refresh=True)
    bound_pub_ip = str(lic.get("bound_public_ip") or "")
    cfg = load_security_config()
    if bound_pub_ip and cur_pub_ip != "Unknown" and bound_pub_ip != cur_pub_ip:
        push_security_event(
            "IP_CHANGED_ALERT",
            f"Key {lic.get('key')} đổi IP mạng từ {bound_pub_ip} -> {cur_pub_ip}",
            lock_key_remote=cfg["strict_ip_lock"],
        )
        if cfg["strict_ip_lock"]:
            return False, "IP_LOCK_VIOLATION", f"IP mạng không khớp ({bound_pub_ip} ≠ {cur_pub_ip})!"

    # 2. Kiểm tra trực tuyến với Node.js Vercel Server (Google Sheets DB)
    key_str = str(lic.get("key") or "")
    if key_str and cfg["server_url"]:
        code, res = _vercel_server_post(
            "/api/license/heartbeat",
            {
                "key": key_str,
                "hwid": cur_hwid,
                "public_ip": cur_pub_ip,
                "local_ip": get_local_ip(),
                "device_name": get_device_name(),
                "geo_location": get_geo_location(cur_pub_ip),
            },
            timeout=4.0,
        )
        if code in (403, 404) or (isinstance(res, dict) and res.get("is_active") is False):
            reason = (res or {}).get("reason") or "KEY_LOCKED_REMOTE"
            return False, str(reason), f"Server Vercel từ chối bản quyền ({reason})!"

    # 3. Kiểm tra bổ sung với Firebase Realtime DB nếu có cấu hình
    if key_str and cfg["firebase_db_url"]:
        remote = _firebase_request(f"licenses/{key_str}", method="GET", timeout=3.0)
        if isinstance(remote, dict) and remote:
            if remote.get("is_active") is False or str(remote.get("status", "")).lower() == "locked":
                return False, "KEY_LOCKED_REMOTE", "Key bản quyền đã bị Admin khóa từ xa trên Firebase!"
            remote_hwid = str(remote.get("hwid") or "")
            if remote_hwid and remote_hwid != cur_hwid:
                return False, "KEY_SHARED_OTHER_PC", f"Key đang gắn máy {remote_hwid}, không khớp máy {cur_hwid}!"
            remote_ip = str(remote.get("bound_public_ip") or "")
            if remote_ip and cur_pub_ip != "Unknown" and remote_ip != cur_pub_ip:
                push_security_event(
                    "IP_MISMATCH_CLOUD",
                    f"IP máy ({cur_pub_ip}) khác IP đăng ký trên Firebase ({remote_ip})",
                    lock_key_remote=bool(remote.get("strict_ip_lock", cfg["strict_ip_lock"])),
                )
                if remote.get("strict_ip_lock") or cfg["strict_ip_lock"]:
                    return False, "IP_LOCK_VIOLATION", f"IP không khớp bản ghi Firebase ({remote_ip})!"

    return True, "", "OK"


def activate_license_online(key_str: str) -> Tuple[bool, str]:
    """Kích hoạt License Key trực tuyến lên Vercel Node.js Server và lưu license.json đã ký HMAC."""
    key_clean = key_str.strip().upper()
    if not key_clean:
        return False, "Vui lòng nhập License Key."
    cfg = load_security_config()
    if not cfg["server_url"]:
        return False, "Chưa cấu hình server_url trong security_config.json."

    hwid = get_hardware_id()
    pub_ip = get_public_ip(force_refresh=True)
    lan_ip = get_local_ip()
    dev_name = get_device_name()
    code, res = _vercel_server_post(
        "/api/license/activate",
        {
            "key": key_clean,
            "hwid": hwid,
            "public_ip": pub_ip,
            "local_ip": lan_ip,
            "device_name": dev_name,
        },
        timeout=6.0,
    )
    if code == 200 and isinstance(res, dict) and res.get("success"):
        lic_data = res.get("license") or {}
        save_license({
            "key": key_clean,
            "hwid": hwid,
            "bound_public_ip": lic_data.get("bound_public_ip") or pub_ip,
            "bound_local_ip": lic_data.get("bound_local_ip") or lan_ip,
            "device_name": dev_name,
            "plan": lic_data.get("plan", "30_DAYS"),
            "expires_at": int(lic_data.get("expires_at") or 0),
            "allow_update": bool(lic_data.get("allow_update", True)),
        })
        return True, "Kích hoạt bản quyền thành công!"
    msg = (res or {}).get("message") or f"Không thể kết nối máy chủ bản quyền (HTTP {code})."
    return False, msg


def check_app_update(platform: str = "PC_WIN", current_version: str = "2.1.0") -> Optional[Dict[str, Any]]:
    """Kiểm tra phiên bản mới từ Vercel Server theo quyền allow_update của Key."""
    cfg = load_security_config()
    server_url = str(cfg.get("server_url") or "").strip().rstrip("/")
    if not server_url:
        try:
            from api.constants import BRIDGE_SERVER_URL
            server_url = str(BRIDGE_SERVER_URL or "").strip().rstrip("/")
        except Exception:
            server_url = ""
    if not server_url:
        return None
    lic = load_license() or {}
    key_str = str(lic.get("key") or "")
    url = f"{server_url}/api/updater/check?platform={platform}&version={current_version}&key={key_str}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "YunoBookingUpdater/2.0"})
        with urllib.request.urlopen(req, timeout=5.0, context=_ssl_ctx()) as resp:
            if resp.status == 200:
                return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None
    return None


def report_startup_telemetry() -> None:
    """Báo cáo ngầm mỗi khi mở tool (IP máy, IP mạng, HWID, thời gian) lên Firebase."""
    def _worker():
        try:
            lic = load_license() or {}
            key_str = str(lic.get("key") or "UNACTIVATED")
            pub_ip = get_public_ip(force_refresh=True)
            lan_ip = get_local_ip()
            hwid = get_hardware_id()
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            payload = {
                "key": key_str,
                "hwid": hwid,
                "public_ip": pub_ip,
                "local_ip": lan_ip,
                "device_name": get_device_name(),
                "geo_location": get_geo_location(pub_ip),
                "timestamp": now_str,
                "event": "APP_STARTUP",
            }
            _append_local_audit(payload)
            _firebase_request(f"access_logs/{key_str}/{int(time.time() * 1000)}", method="PUT", payload=payload)
        except Exception:
            pass
    threading.Thread(target=_worker, daemon=True, name="YunoStartupTelemetry").start()

