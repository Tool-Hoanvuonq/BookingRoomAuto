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
    Chạy script PowerShell UTF-8 độc lập trong %TEMP% để ghi đè bản mới và tự khởi động lại Tool:
    - Xóa sạch toàn bộ biến môi trường _PYI_* / _MEI* để tránh lỗi PyInstaller 6.x
      ('Security validation failure: failed to obtain executable path for parent proces!').
    - Chờ đúng PID hiện tại thoát hẳn rồi mới giải nén đè (hỗ trợ đường dẫn có dấu tiếng Việt).
    - Tự bật lại đúng file YBooking.exe trong thư mục cài đặt (giữ nguyên thư mục data/).
    """
    pkg_path = os.path.abspath(pkg_path)
    is_frozen = getattr(sys, "frozen", False) or "__compiled__" in globals() or bool(os.environ.get("NUITKA_ONEFILE_BINARY"))
    real_exe = os.path.abspath(os.environ.get("NUITKA_ONEFILE_BINARY") or (sys.argv[0] if sys.argv else "") or sys.executable)
    app_dir = os.path.dirname(real_exe) if is_frozen else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    tmp_dir = tempfile.gettempdir()
    cur_pid = os.getpid()

    if sys.platform == "win32":
        def _ps_quote(s: str) -> str:
            return "'" + s.replace("'", "''") + "'"

        ps1_path = os.path.join(tmp_dir, f"yuno_booking_updater_{cur_pid}.ps1")
        is_exe = pkg_path.lower().endswith(".exe")
        if is_frozen:
            relaunch_block = (
                f"Start-Process -FilePath {_ps_quote(real_exe)} -WorkingDirectory {_ps_quote(app_dir)}\r\n"
            )
        else:
            main_py = os.path.join(app_dir, "main.py")
            relaunch_block = (
                f"Start-Process -FilePath {_ps_quote(sys.executable)} -ArgumentList @({_ps_quote(main_py)}) "
                f"-WorkingDirectory {_ps_quote(app_dir)}\r\n"
            )

        if is_exe:
            copy_block = (
                f"for ($i = 0; $i -lt 10; $i++) {{\r\n"
                f"  try {{ Copy-Item -LiteralPath {_ps_quote(pkg_path)} -Destination {_ps_quote(real_exe)} -Force; break }}\r\n"
                f"  catch {{ Start-Sleep -Milliseconds 500 }}\r\n"
                f"}}\r\n"
            )
        else:
            copy_block = (
                f"$tmp = Join-Path $env:TEMP ('yuno_ext_' + [guid]::NewGuid().ToString('N'))\r\n"
                f"Expand-Archive -LiteralPath {_ps_quote(pkg_path)} -DestinationPath $tmp -Force\r\n"
                f"$items = Get-ChildItem -LiteralPath $tmp\r\n"
                f"if ($items.Count -eq 1 -and $items[0].PSIsContainer) {{ $src = $items[0].FullName }} else {{ $src = $tmp }}\r\n"
                f"for ($i = 0; $i -lt 10; $i++) {{\r\n"
                f"  try {{ Copy-Item -Path (Join-Path $src '*') -Destination {_ps_quote(app_dir)} -Recurse -Force; break }}\r\n"
                f"  catch {{ Start-Sleep -Milliseconds 500 }}\r\n"
                f"}}\r\n"
                f"Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue\r\n"
            )

        ps1_content = (
            "$ErrorActionPreference = 'SilentlyContinue'\r\n"
            f"$oldPid = {cur_pid}\r\n"
            "for ($w = 0; $w -lt 30; $w++) {\r\n"
            "  if (-not (Get-Process -Id $oldPid -ErrorAction SilentlyContinue)) { break }\r\n"
            "  Start-Sleep -Milliseconds 500\r\n"
            "}\r\n"
            "Start-Sleep -Milliseconds 600\r\n"
            + copy_block +
            f"Remove-Item -LiteralPath {_ps_quote(pkg_path)} -Force -ErrorAction SilentlyContinue\r\n"
            "Get-ChildItem Env: | Where-Object { $_.Name -like '_PYI_*' -or $_.Name -like '_MEI*' } | ForEach-Object { Remove-Item ('Env:' + $_.Name) -ErrorAction SilentlyContinue }\r\n"
            + relaunch_block +
            "Remove-Item -LiteralPath $MyInvocation.MyCommand.Path -Force -ErrorAction SilentlyContinue\r\n"
        )
        # UTF-8 with BOM để Windows PowerShell 5.1 đọc chuẩn đường dẫn tiếng Việt
        with open(ps1_path, "wb") as f:
            f.write(b"\xef\xbb\xbf" + ps1_content.encode("utf-8"))

        clean_env = {
            k: v for k, v in os.environ.items()
            if not k.upper().startswith(("_PYI_", "_MEI"))
        }
        flags = 0x08000000 | 0x00000200 | 0x00000008  # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP | DETACHED_PROCESS
        try:
            subprocess.Popen(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps1_path],
                cwd=tmp_dir,
                env=clean_env,
                creationflags=flags,
                close_fds=True,
            )
        except Exception:
            os.system(f'start "" powershell.exe -NoProfile -ExecutionPolicy Bypass -File "{ps1_path}"')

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

