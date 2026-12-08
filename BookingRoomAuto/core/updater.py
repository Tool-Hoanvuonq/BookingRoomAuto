# -*- coding: utf-8 -*-
"""
core.updater - Auto-Update Manager cho YUNO Booking Auto (PC Tool)
Kiểm tra phiên bản từ Vercel Server (/api/updater/check), tải gói có tiến trình,
và tự động giải nén ghi đè + khởi động lại ứng dụng.
"""

import os
import sys
import json
import tempfile
import urllib.request
import urllib.parse
import subprocess
from PyQt5.QtCore import QThread, pyqtSignal

from api.constants import BRIDGE_SERVER_URL
from core.license_manager import load_license, load_security_config, _ssl_ctx

try:
    from ui_qt.theme import APP_VERSION as CURRENT_VERSION
except Exception:
    CURRENT_VERSION = "2.1.0"


def _resolve_check_url() -> str:
    cfg = load_security_config()
    base = str(cfg.get("server_url") or BRIDGE_SERVER_URL or "").strip().rstrip("/")
    return f"{base}/api/updater/check"


class CheckUpdateThread(QThread):
    """Thread kiểm tra phiên bản mới từ server chạy ngầm không gây đơ giao diện."""
    result_signal = pyqtSignal(dict)

    def __init__(self, check_url=None, parent=None):
        super().__init__(parent)
        self.check_url = check_url or _resolve_check_url()

    def run(self):
        lic_key = ""
        try:
            lic = load_license() or {}
            lic_key = str(lic.get("key") or "").strip().upper()
            if lic and lic.get("allow_update") is False:
                self.result_signal.emit({
                    "success": True,
                    "has_update": False,
                    "blocked": True,
                    "current_version": CURRENT_VERSION,
                    "latest_version": CURRENT_VERSION,
                    "message": "Key bản quyền của bạn đã bị Quản trị viên (Hoanvuonq) chặn cập nhật phiên bản mới.",
                })
                return
        except Exception:
            pass

        try:
            sep = "&" if "?" in self.check_url else "?"
            qs = urllib.parse.urlencode({
                "platform": "PC_WIN",
                "version": CURRENT_VERSION,
                "key": lic_key,
                "os": sys.platform,
            })
            req_url = f"{self.check_url}{sep}{qs}"
            req = urllib.request.Request(
                req_url,
                headers={"User-Agent": f"YunoBookingAuto/{CURRENT_VERSION}"},
            )
            with urllib.request.urlopen(req, timeout=8.0, context=_ssl_ctx()) as response:
                if response.status == 200:
                    data = json.loads(response.read().decode("utf-8"))
                    if data.get("blocked") or data.get("allow_update") is False:
                        self.result_signal.emit({
                            "success": True,
                            "has_update": False,
                            "blocked": True,
                            "current_version": CURRENT_VERSION,
                            "latest_version": data.get("latest_version", CURRENT_VERSION),
                            "message": data.get("message", "Key bản quyền đã bị chặn cập nhật."),
                        })
                        return

                    remote_ver = str(data.get("latest_version") or data.get("version") or CURRENT_VERSION).strip()
                    dl_url = str(data.get("download_url") or data.get("windows_url") or "").strip()
                    has_update = bool(dl_url) and self._compare_versions(remote_ver, CURRENT_VERSION)
                    self.result_signal.emit({
                        "success": True,
                        "has_update": has_update,
                        "current_version": CURRENT_VERSION,
                        "latest_version": remote_ver,
                        "changelog": data.get("changelog") or "Bản cập nhật tối ưu hiệu năng và sửa lỗi.",
                        "download_url": dl_url,
                        "windows_url": dl_url,
                        "force_update": bool(data.get("force_update", False)),
                    })
                    return
        except Exception as e:
            self.result_signal.emit({
                "success": False,
                "has_update": False,
                "current_version": CURRENT_VERSION,
                "latest_version": CURRENT_VERSION,
                "error": f"Không thể kết nối máy chủ cập nhật: {e}",
            })
            return

    @staticmethod
    def _compare_versions(ver_a: str, ver_b: str) -> bool:
        """So sánh version dạng x.y.z: trả về True nếu ver_a > ver_b."""
        try:
            parts_a = [int(p) for p in str(ver_a).lstrip("vV").split(".")]
            parts_b = [int(p) for p in str(ver_b).lstrip("vV").split(".")]
            return parts_a > parts_b
        except Exception:
            return str(ver_a).strip() != str(ver_b).strip()


class DownloadUpdateThread(QThread):
    """Thread tải file cập nhật với báo cáo tiến trình (Progress) chi tiết."""
    progress_signal = pyqtSignal(int, str)   # (percent, detail_str)
    finished_signal = pyqtSignal(bool, str)  # (success, file_path_or_msg)

    def __init__(self, download_url: str, dest_dir=None, parent=None):
        super().__init__(parent)
        self.download_url = download_url
        self.dest_dir = dest_dir or os.path.join(tempfile.gettempdir(), "yuno_booking_updates")
        self._is_cancelled = False

    def cancel(self):
        self._is_cancelled = True

    def run(self):
        try:
            os.makedirs(self.dest_dir, exist_ok=True)
            filename = os.path.basename(self.download_url.split("?")[0]) or "YUNO_Booking_Update.zip"
            target_path = os.path.join(self.dest_dir, filename)

            if not self.download_url or not self.download_url.startswith(("http://", "https://")):
                self.finished_signal.emit(False, "Đường dẫn tải bản cập nhật không hợp lệ.")
                return

            req = urllib.request.Request(
                self.download_url,
                headers={"User-Agent": f"YunoBookingUpdater/{CURRENT_VERSION}"},
            )
            with urllib.request.urlopen(req, timeout=30.0, context=_ssl_ctx()) as resp:
                total_size = int(resp.headers.get("Content-Length", 0) or 0)
                downloaded = 0
                chunk_size = 1024 * 64

                with open(target_path, "wb") as f:
                    while not self._is_cancelled:
                        chunk = resp.read(chunk_size)
                        if not chunk:
                            break
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total_size > 0:
                            percent = min(100, int(downloaded * 100 / total_size))
                            mb_down = downloaded / (1024 * 1024)
                            mb_total = total_size / (1024 * 1024)
                            self.progress_signal.emit(percent, f"{mb_down:.1f} MB / {mb_total:.1f} MB ({percent}%)")
                        else:
                            mb_down = downloaded / (1024 * 1024)
                            self.progress_signal.emit(50, f"Đã tải {mb_down:.1f} MB...")

            if self._is_cancelled:
                if os.path.exists(target_path):
                    os.remove(target_path)
                self.finished_signal.emit(False, "Người dùng đã hủy tải cập nhật.")
                return

            if not os.path.exists(target_path) or os.path.getsize(target_path) < 1024:
                self.finished_signal.emit(False, "File tải về bị rỗng hoặc không hợp lệ.")
                return

            self.progress_signal.emit(100, "Tải về hoàn tất 100%!")
            self.finished_signal.emit(True, target_path)
        except Exception as e:
            self.finished_signal.emit(False, f"Lỗi khi tải gói cập nhật: {e}")


def launch_installer_and_exit(pkg_path: str):
    """
    Chạy script độc lập trong %TEMP% để ghi đè bản mới và khởi động lại Tool:
    - Windows .exe: chờ 2s rồi chạy trực tiếp.
    - Windows .zip: chờ 2s, giải nén đè vào thư mục ứng dụng (giữ nguyên data/), rồi mở lại Tool.
    """
    pkg_path = os.path.abspath(pkg_path)
    is_frozen = getattr(sys, "frozen", False) or "__compiled__" in globals() or bool(os.environ.get("NUITKA_ONEFILE_BINARY"))
    real_exe = os.path.abspath(os.environ.get("NUITKA_ONEFILE_BINARY") or (sys.argv[0] if sys.argv else "") or sys.executable)
    app_dir = os.path.dirname(real_exe) if is_frozen else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    tmp_dir = tempfile.gettempdir()

    if sys.platform == "win32":
        relaunch_cmd = f'"{real_exe}"' if is_frozen else f'"{sys.executable}" "{os.path.join(app_dir, "main.py")}"'
        bat_path = os.path.join(tmp_dir, "yuno_booking_updater.bat")
        if pkg_path.lower().endswith(".exe"):
            bat_content = (
                "@echo off\r\n"
                "timeout /t 2 /nobreak >nul\r\n"
                f'start "" "{pkg_path}"\r\n'
                '(goto) 2>nul & del "%~f0"\r\n'
            )
        else:
            bat_content = (
                "@echo off\r\n"
                "echo [YUNO Booking Updater] Waiting for app to close...\r\n"
                "timeout /t 2 /nobreak >nul\r\n"
                "echo [YUNO Booking Updater] Extracting update...\r\n"
                f'powershell -NoProfile -Command "$tmp = Join-Path $env:TEMP (\'yuno_ext_\' + [guid]::NewGuid().ToString(\'N\')); '
                f"Expand-Archive -LiteralPath '{pkg_path}' -DestinationPath $tmp -Force; "
                f"$items = Get-ChildItem -LiteralPath $tmp; "
                f"if ($items.Count -eq 1 -and $items[0].PSIsContainer) {{ $src = $items[0].FullName }} else {{ $src = $tmp }}; "
                f"Copy-Item -Path (Join-Path $src '*') -Destination '{app_dir}' -Recurse -Force; "
                f'Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue"\r\n'
                f'if exist "{pkg_path}" del /f /q "{pkg_path}"\r\n'
                f'start "" {relaunch_cmd}\r\n'
                '(goto) 2>nul & del "%~f0"\r\n'
            )
        with open(bat_path, "wb") as f:
            f.write(bat_content.encode("ascii", errors="ignore"))
        try:
            subprocess.Popen(["cmd.exe", "/c", bat_path], cwd=tmp_dir, creationflags=0x08000000)
        except Exception:
            os.system(f'start "" "{bat_path}"')

    from PyQt5.QtWidgets import QApplication
    app = QApplication.instance()
    if app:
        app.quit()
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:
        pass
    sys.exit(0)

