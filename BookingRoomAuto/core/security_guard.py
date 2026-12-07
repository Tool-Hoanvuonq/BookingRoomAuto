# -*- coding: utf-8 -*-
"""
core.security_guard - Hệ thống Giăng Tơ Chống Crack & Cảnh Báo Đa Tầng (YUNO TECH)
Dựa trên kiến trúc Spiderweb Security System từ Yuno OrderFast Pro:
1. Bẫy Debugger & Tracer (sys.gettrace, IsDebuggerPresent, CheckRemoteDebuggerPresent)
2. Bẫy Tiêu Đề Cửa Sổ (x64dbg, IDA Pro, Cheat Engine, dnSpy, Fiddler, Charles, Ghidra...)
3. Bẫy Tiến Trình Ngầm (Windows CreateToolhelp32Snapshot)
4. Bẫy Hook & Frida (cổng TCP 27042, sys.modules)
5. Bẫy Proxy Sniffer (HTTP_PROXY / Windows Registry ProxyEnable)
6. Bẫy Chỉnh Sửa File Hosts (chặn trỏ firebaseio.com / yuno về localhost)
7. Bẫy Chia Sẻ Tool (1 Key = 1 HWID + 1 IP Mạng) & Sửa license.json offline
8. Watchdog nền 15 giây -> gửi cảnh báo tức thì về Firebase Realtime DB + Telegram + khóa tool
"""

import os
import socket
import sys
import threading
import time
from typing import Optional, Tuple

BLACKLISTED_PROCESSES = [
    "x64dbg.exe", "x32dbg.exe", "x96dbg.exe",
    "ida64.exe", "ida.exe", "idag.exe", "idag64.exe",
    "ollydbg.exe", "radare2.exe",
    "cheatengine-x86_64.exe", "cheatengine-i386.exe", "cheatengine.exe",
    "dnspy.exe", "de4dot.exe", "ilspy.exe", "ghidra.exe",
    "processhacker.exe", "procexp.exe",
    "httpdebuggerui.exe", "httpdebugger.exe",
    "fiddler.exe", "charles.exe", "wireshark.exe",
    "mitmproxy", "burpsuite", "frida", "frida-server",
    "scylla.exe", "reclass.exe",
]

BLACKLISTED_WINDOW_TITLES = [
    "x64dbg", "x32dbg", "ida pro", "cheat engine",
    "http debugger", "process hacker", "dnspy",
    "fiddler classic", "charles proxy", "wireshark",
    "ghidra", "scylla", "reclass.net",
]


def is_dev_bypass_enabled() -> bool:
    """Chỉ bật khi chạy mã nguồn dev có YUNO_DEV_MODE=1; bản build đóng gói (.exe) luôn khóa cứng."""
    if getattr(sys, "frozen", False):
        return False
    return os.environ.get("YUNO_DEV_MODE", "0") == "1"


def is_debugger_active() -> Tuple[bool, Optional[str]]:
    try:
        if sys.gettrace() is not None:
            return True, "Python Tracer/Debugger (sys.gettrace) đang đính kèm"
    except Exception:
        pass

    if sys.platform == "win32":
        try:
            import ctypes
            if ctypes.windll.kernel32.IsDebuggerPresent():
                return True, "Windows IsDebuggerPresent() phát hiện debugger"
            remote_dbg = ctypes.c_bool(False)
            ctypes.windll.kernel32.CheckRemoteDebuggerPresent(
                ctypes.windll.kernel32.GetCurrentProcess(),
                ctypes.byref(remote_dbg),
            )
            if remote_dbg.value:
                return True, "Windows CheckRemoteDebuggerPresent() phát hiện remote debugger"
        except Exception:
            pass
    return False, None


def check_suspicious_windows() -> Tuple[bool, Optional[str]]:
    if sys.platform != "win32":
        return False, None
    try:
        import ctypes
        user32 = ctypes.windll.user32
        found = []

        def _enum_cb(hwnd, _lparam):
            if user32.IsWindowVisible(hwnd):
                length = user32.GetWindowTextLengthW(hwnd)
                if length > 0:
                    buf = ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, buf, length + 1)
                    tl = buf.value.lower()
                    for kw in BLACKLISTED_WINDOW_TITLES:
                        if kw in tl:
                            found.append(buf.value)
                            return False
            return True

        WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        user32.EnumWindows(WNDENUMPROC(_enum_cb), 0)
        if found:
            return True, f"Cửa sổ công cụ dịch ngược đang mở: '{found[0]}'"
    except Exception:
        pass
    return False, None


def check_hook_and_frida() -> Tuple[bool, Optional[str]]:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(0.15)
        res = s.connect_ex(("127.0.0.1", 27042))
        s.close()
        if res == 0:
            return True, "Phát hiện Frida Server lắng nghe tại 127.0.0.1:27042"
    except Exception:
        pass

    for mod in ("frida", "pymem", "cheat_engine"):
        if mod in sys.modules:
            return True, f"Module hook '{mod}' được tiêm vào Python runtime"
    return False, None


def check_blacklisted_processes() -> Tuple[bool, Optional[str]]:
    if sys.platform != "win32":
        return False, None
    try:
        import ctypes
        import ctypes.wintypes

        TH32CS_SNAPPROCESS = 0x00000002

        class PROCESSENTRY32(ctypes.Structure):
            _fields_ = [
                ("dwSize", ctypes.wintypes.DWORD),
                ("cntUsage", ctypes.wintypes.DWORD),
                ("th32ProcessID", ctypes.wintypes.DWORD),
                ("th32DefaultHeapID", ctypes.c_size_t),
                ("th32ModuleID", ctypes.wintypes.DWORD),
                ("cntThreads", ctypes.wintypes.DWORD),
                ("th32ParentProcessID", ctypes.wintypes.DWORD),
                ("pcPriClassBase", ctypes.c_long),
                ("dwFlags", ctypes.wintypes.DWORD),
                ("szExeFile", ctypes.c_char * 260),
            ]

        snap = ctypes.windll.kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
        if snap and snap != -1:
            pe = PROCESSENTRY32()
            pe.dwSize = ctypes.sizeof(PROCESSENTRY32)
            if ctypes.windll.kernel32.Process32First(snap, ctypes.byref(pe)):
                while True:
                    exe = pe.szExeFile.decode("latin-1", errors="ignore").lower()
                    for proc in BLACKLISTED_PROCESSES:
                        if proc == exe or proc in exe:
                            ctypes.windll.kernel32.CloseHandle(snap)
                            return True, f"Tiến trình dịch ngược đang chạy: {exe}"
                    if not ctypes.windll.kernel32.Process32Next(snap, ctypes.byref(pe)):
                        break
            ctypes.windll.kernel32.CloseHandle(snap)
    except Exception:
        pass
    return False, None


def check_proxy_interception() -> Tuple[bool, Optional[str]]:
    for env_k in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"):
        val = os.environ.get(env_k)
        if val and any(x in val for x in ("127.0.0.1", "localhost", "8888", "8080", "8081")):
            return True, f"Environment Proxy can thiệp: {val}"

    if sys.platform == "win32":
        try:
            import winreg
            k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Internet Settings")
            en, _ = winreg.QueryValueEx(k, "ProxyEnable")
            srv, _ = winreg.QueryValueEx(k, "ProxyServer")
            winreg.CloseKey(k)
            if en == 1 and srv and any(x in str(srv) for x in ("127.0.0.1", "localhost", "8888", "8080", "8081")):
                return True, f"Windows Proxy bắt gói tin: {srv}"
        except Exception:
            pass
    return False, None


def check_hosts_file_hijack() -> Tuple[bool, Optional[str]]:
    if sys.platform != "win32":
        return False, None
    try:
        hosts_path = r"C:\Windows\System32\drivers\etc\hosts"
        if os.path.exists(hosts_path):
            content = open(hosts_path, "r", encoding="utf-8", errors="ignore").read().lower()
            for domain in ("firebaseio.com", "firebasedatabase.app", "yuno-orderfast", "yuno-booking"):
                if domain in content:
                    return True, f"Phát hiện sửa file hosts chặn domain '{domain}'!"
    except Exception:
        pass
    return False, None


def trigger_security_lockdown(threat_type: str, details: str) -> None:
    """Đẩy cảnh báo về Firebase + Telegram, xóa license cục bộ, tự hủy tiến trình."""
    from core.license_manager import LICENSE_FILE, push_security_event

    print(f"\n🚨 [YUNO SECURITY LOCKDOWN - {threat_type}] {details}")
    event = push_security_event(threat_type, details, lock_key_remote=True)

    try:
        if LICENSE_FILE.exists():
            LICENSE_FILE.unlink()
    except Exception:
        pass

    if is_dev_bypass_enabled():
        print("[YunoGuard] YUNO_DEV_MODE=1 -> chỉ ghi cảnh báo, không kill tiến trình.")
        return

    try:
        from PyQt5.QtWidgets import QApplication, QMessageBox
        if QApplication.instance():
            box = QMessageBox()
            box.setIcon(QMessageBox.Critical)
            box.setWindowTitle("🛡️ VI PHẠM BẢO MẬT & BẢN QUYỀN — YUNO TECH")
            box.setText(
                f"⚠️ HỆ THỐNG PHÁT HIỆN HÀNH VI CAN THIỆP / CHIA SẺ TRÁI PHÉP!\n\n"
                f"• Hành vi: [{threat_type}]\n"
                f"• Chi tiết: {details}\n"
                f"• Thời gian: {event.get('timestamp')}\n"
                f"• IP Mạng: {event.get('public_ip')} (LAN: {event.get('local_ip')})\n"
                f"• Khu vực: {event.get('geo_location')}\n"
                f"• HWID: {event.get('hwid')}\n\n"
                f"Dữ liệu vi phạm đã được gửi về máy chủ quản trị YUNO TECH.\n"
                f"Key bản quyền đã bị khóa."
            )
            box.exec_()
    except Exception:
        pass

    time.sleep(0.25)
    os._exit(1)


def run_security_scan() -> Tuple[bool, Optional[str], Optional[str]]:
    """Quét toàn bộ 7 tầng bẫy an ninh. Trả về (is_safe, threat_type, details)."""
    checks = [
        ("DEBUGGER_DETECTED", is_debugger_active),
        ("CRACK_WINDOW_DETECTED", check_suspicious_windows),
        ("HOOK_FRIDA_DETECTED", check_hook_and_frida),
        ("CRACK_PROCESS_DETECTED", check_blacklisted_processes),
        ("PROXY_SNIFFER_DETECTED", check_proxy_interception),
        ("HOSTS_HIJACK_DETECTED", check_hosts_file_hijack),
    ]
    for threat_code, fn in checks:
        hit, desc = fn()
        if hit:
            return False, threat_code, desc

    from core.license_manager import verify_key_and_ip_binding
    ok, code, msg = verify_key_and_ip_binding()
    if not ok:
        return False, code, msg

    return True, None, None


def _watchdog_loop() -> None:
    from core.license_manager import report_startup_telemetry
    report_startup_telemetry()

    while True:
        try:
            is_safe, threat_code, details = run_security_scan()
            if not is_safe and threat_code:
                trigger_security_lockdown(threat_code, details or "Vi phạm bảo mật")
        except Exception:
            pass
        time.sleep(15)


def start_security_guard() -> None:
    """Khởi chạy Watchdog bảo mật 15s trong luồng nền (không block UI)."""
    t = threading.Thread(target=_watchdog_loop, daemon=True, name="YunoSecurityGuard15s")
    t.start()

