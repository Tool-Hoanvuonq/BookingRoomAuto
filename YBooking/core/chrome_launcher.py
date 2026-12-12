# -*- coding: utf-8 -*-
"""
core.chrome_launcher - Tự động tìm đúng Chrome Profile khớp Email tài khoản
và tự bật trình duyệt Chrome thẳng tới màn Gmail in:anywhere (cả Spam)
ngay khi YBooking PC bấm Chạy — khách không cần mở tay Chrome hay tab Gmail.
"""
import json
import logging
import os
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger("ChromeLauncher")

GMAIL_OTP_SEARCH_URL = (
    "https://mail.google.com/mail/u/0/#search/"
    "in%3Aanywhere+vinpearl+(%22X%C3%A1c+th%E1%BB%B1c+t%C3%A0i+kho%E1%BA%A3n%22+OR+%22Verify+account%22)"
)
YAHOO_MAIL_URL = "https://mail.yahoo.com/"


def find_chrome_exe() -> Optional[str]:
    """Tìm đường dẫn chrome.exe (ưu tiên Chrome, fallback Edge)."""
    candidates = [
        Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")) / "Google" / "Chrome" / "Application" / "chrome.exe",
        Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")) / "Google" / "Chrome" / "Application" / "chrome.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Google" / "Chrome" / "Application" / "chrome.exe",
        Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
        Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
    ]
    for p in candidates:
        if p.exists():
            return str(p)
    return None


def list_chrome_profiles() -> List[Dict[str, str]]:
    """
    Đọc %LOCALAPPDATA%\\Google\\Chrome\\User Data\\Local State để lấy danh sách Profile
    kèm email đăng nhập (user_name) và tên hiển thị.
    """
    local_app = os.environ.get("LOCALAPPDATA", "")
    if not local_app:
        return []
    local_state = Path(local_app) / "Google" / "Chrome" / "User Data" / "Local State"
    if not local_state.exists():
        return []
    try:
        data = json.loads(local_state.read_text(encoding="utf-8", errors="ignore"))
        info_cache = (data.get("profile") or {}).get("info_cache") or {}
        profiles: List[Dict[str, str]] = []
        for dir_name, info in info_cache.items():
            if not isinstance(info, dict):
                continue
            email = str(info.get("user_name") or "").strip().lower()
            name = str(info.get("name") or dir_name).strip()
            profiles.append({
                "profile_dir": dir_name,
                "name": name,
                "email": email,
            })
        return profiles
    except Exception as e:
        logger.warning(f"[ChromeLauncher] Không đọc được Local State: {e}")
        return []


def find_profiles_with_ybooking_extension() -> List[str]:
    """Quét nhanh các Chrome Profile đã cài sẵn YBooking OTP Reader (kể cả khi chưa bật Chrome Sync)."""
    local_app = os.environ.get("LOCALAPPDATA", "")
    if not local_app:
        return []
    user_data = Path(local_app) / "Google" / "Chrome" / "User Data"
    if not user_data.exists():
        return []
    matched: List[str] = []
    for p in list_chrome_profiles():
        for fname in ("Secure Preferences", "Preferences"):
            pref = user_data / p["profile_dir"] / fname
            if not pref.exists():
                continue
            try:
                raw = pref.read_text(encoding="utf-8", errors="ignore")
                if "YBookingOtpExtension" in raw or "YBooking OTP Reader" in raw:
                    matched.append(p["profile_dir"])
                    break
            except Exception:
                continue
    return matched


def resolve_profile_for_email(account_email: str, explicit_profile: str = "") -> Optional[str]:
    """Tự tìm Chrome profile_dir khớp đúng email tài khoản -> fallback sang Profile đã cài YBooking OTP Reader."""
    if explicit_profile and explicit_profile.strip():
        return explicit_profile.strip()
    target = (account_email or "").strip().lower()
    profiles = list_chrome_profiles()
    if target:
        # 1. Khớp chính xác user_name (email Google Profile)
        for p in profiles:
            if p["email"] == target:
                return p["profile_dir"]
        # 2. Khớp theo prefix trước @ trong tên Profile
        prefix = target.split("@", 1)[0]
        for p in profiles:
            if prefix and prefix in p["name"].lower():
                return p["profile_dir"]
    # 3. Fallback: chọn đúng Profile Chrome đã cài YBooking OTP Reader
    ext_profs = find_profiles_with_ybooking_extension()
    if ext_profs:
        return ext_profs[0]
    return None


def launch_browser_for_otp(
    account_email: str = "",
    explicit_profile: str = "",
) -> Tuple[bool, str]:
    """
    Tự động mở đúng Chrome Profile của tài khoản thẳng tới Gmail in:anywhere (hoặc Yahoo Mail)
    để Extension sẵn sàng bắt OTP ngay cả khi khách đã tắt hẳn trình duyệt.
    """
    exe = find_chrome_exe()
    if not exe:
        return False, "Không tìm thấy Chrome/Edge trên máy."

    email_low = (account_email or "").strip().lower()
    target_url = YAHOO_MAIL_URL if ("yahoo." in email_low or "ymail." in email_low) else GMAIL_OTP_SEARCH_URL
    profile_dir = resolve_profile_for_email(email_low, explicit_profile)

    cmd = [exe]
    if profile_dir:
        cmd.append(f"--profile-directory={profile_dir}")
    cmd.append(target_url)

    try:
        creationflags = 0x00000008 | 0x08000000  # DETACHED_PROCESS | CREATE_NO_WINDOW
        subprocess.Popen(cmd, creationflags=creationflags)
        prof_note = f"Profile '{profile_dir}'" if profile_dir else "Profile mặc định"
        return True, f"Đã tự mở Chrome ({prof_note}) → Gmail canh OTP cho {email_low or 'tài khoản'}"
    except Exception as e:
        return False, f"Lỗi mở Chrome: {e}"
