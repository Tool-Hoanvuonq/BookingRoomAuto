# -*- coding: utf-8 -*-
"""
core.emulator_controller - Điều khiển giả lập Android qua ADB để test:
1. Tạo 4-5 profile Multi-User sạch (giữ nguyên package & chữ ký gốc MyVinpearl)
2. Bật chế độ chia cửa sổ tự do (Freeform / Multi-Window)
3. Bắn 1 lệnh tín hiệu mở đúng App theo User ID + tự điền form Login qua UI dump
"""

import re
import time
import subprocess
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple

from core.device_manager import DeviceManager

PACKAGE_MYVINPEARL = "net.cloudhms.booking.vinpearl"
MAIN_ACTIVITY = "net.cloudhms.booking.base.LoadingActivity"


@dataclass
class EmulatorSlot:
    slot_index: int
    user_id: int
    user_name: str
    installed: bool
    package_name: str = PACKAGE_MYVINPEARL


class EmulatorSignalController:
    """Bộ điều khiển ADB gọn nhẹ để test luồng tín hiệu mở app & login trên giả lập."""

    def __init__(self, adb_path: Optional[str] = None, log_cb: Optional[Callable[[str], None]] = None):
        self.adb = adb_path or DeviceManager.find_adb_path() or "adb"
        self._log = log_cb or print

    def _run_adb(self, args: List[str], serial: Optional[str] = None, timeout: int = 15) -> Tuple[int, str, str]:
        cmd = [self.adb]
        if serial:
            cmd += ["-s", serial]
        cmd += args
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
            return res.returncode, res.stdout.strip(), res.stderr.strip()
        except Exception as e:
            return -1, "", str(e)

    def _shell(self, serial: str, shell_cmd: str, timeout: int = 15) -> Tuple[int, str]:
        code, out, err = self._run_adb(["shell", shell_cmd], serial=serial, timeout=timeout)
        return code, (out or err).strip()

    def list_devices(self) -> List[str]:
        """Liệt kê tất cả serial giả lập / điện thoại đang kết nối ADB."""
        code, out, _ = self._run_adb(["devices"])
        if code != 0:
            return []
        serials: List[str] = []
        for line in out.splitlines()[1:]:
            parts = line.strip().split()
            if len(parts) >= 2 and parts[1] == "device":
                serials.append(parts[0])
        return serials

    def get_screen_size(self, serial: str) -> Tuple[int, int]:
        _, out = self._shell(serial, "wm size")
        m = re.search(r"(\d+)x(\d+)", out)
        if m:
            return int(m.group(1)), int(m.group(2))
        return 1080, 1920

    def enable_freeform_multiwindow(self, serial: str, quad_dpi: Optional[int] = None) -> None:
        """Bật hỗ trợ cửa sổ tự do (Freeform / Multi-Window) và tùy chọn hạ DPI để 4 ô hiển thị đủ UI không bị cắt."""
        cmds = [
            "settings put global enable_freeform_support 1",
            "settings put global force_resizable_activities 1",
            "settings put global enable_non_resizable_multi_window 1",
        ]
        for c in cmds:
            self._shell(serial, c)
        if quad_dpi and 160 <= quad_dpi <= 420:
            self._shell(serial, f"wm density {quad_dpi}")
            self._log(f"[ADB:{serial}] Đã đặt mật độ hiển thị {quad_dpi} dpi (chia 4 ô không bị cắt/vỡ UI).")
        self._log(f"[ADB:{serial}] Đã bật chế độ Freeform / Chia cửa sổ đa nhiệm.")

    def reset_display_density(self, serial: str) -> None:
        """Khôi phục DPI gốc của màn hình."""
        self._shell(serial, "wm density reset")

    def list_slots(self, serial: str) -> List[EmulatorSlot]:
        """Quét danh sách Android User hiện có và kiểm tra bản cài MyVinpearl trong từng User."""
        _, out = self._shell(serial, "pm list users")
        users = re.findall(r"UserInfo\{(\d+):([^:]+):", out)
        if not users:
            users = [("0", "Owner")]

        slots: List[EmulatorSlot] = []
        for idx, (uid_str, uname) in enumerate(users, start=1):
            uid = int(uid_str)
            _, pkg_out = self._shell(serial, f"pm list packages --user {uid} {PACKAGE_MYVINPEARL}")
            installed = PACKAGE_MYVINPEARL in pkg_out
            slots.append(EmulatorSlot(slot_index=idx, user_id=uid, user_name=uname, installed=installed))
        return slots

    def setup_multi_users(self, serial: str, count: int = 4, apk_path: Optional[str] = None) -> List[EmulatorSlot]:
        """
        Tạo đủ `count` Android User trên giả lập và nhân bản sạch MyVinpearl bằng `pm install-existing`
        (giữ nguyên 100% package & chữ ký gốc).
        """
        self.enable_freeform_multiwindow(serial)

        # Kiểm tra User 0 đã cài MyVinpearl chưa
        _, pkg0 = self._shell(serial, f"pm list packages --user 0 {PACKAGE_MYVINPEARL}")
        if PACKAGE_MYVINPEARL not in pkg0:
            if apk_path:
                self._log(f"[ADB:{serial}] Đang cài đặt APK gốc vào User 0: {apk_path}")
                code, out, err = self._run_adb(["install", "-r", apk_path], serial=serial, timeout=60)
                self._log(f"[ADB:{serial}] Kết quả cài User 0: {out or err} (code={code})")
            else:
                self._log(f"[ADB:{serial}] ⚠ User 0 chưa cài {PACKAGE_MYVINPEARL}. Hãy cài APK trước hoặc truyền --apk.")

        slots = self.list_slots(serial)
        while len(slots) < count:
            next_num = len(slots) + 1
            self._log(f"[ADB:{serial}] Đang tạo Android User thứ {next_num} (VP_Slot_{next_num})...")
            _, cr_out = self._shell(serial, f"pm create-user VP_Slot_{next_num}")
            m = re.search(r"id\s+(\d+)", cr_out)
            if not m:
                self._log(f"[ADB:{serial}] ⚠ Không tạo thêm được User (giới hạn ROM giả lập): {cr_out}")
                break
            new_uid = int(m.group(1))
            self._shell(serial, f"am start-user {new_uid}")
            _, inst_out = self._shell(serial, f"pm install-existing --user {new_uid} {PACKAGE_MYVINPEARL}")
            self._log(f"[ADB:{serial}] User {new_uid} → pm install-existing: {inst_out}")
            slots = self.list_slots(serial)

        # Đảm bảo tất cả user hiện có đều đã cài MyVinpearl
        for sl in slots:
            if not sl.installed:
                _, inst_out = self._shell(serial, f"pm install-existing --user {sl.user_id} {PACKAGE_MYVINPEARL}")
                self._log(f"[ADB:{serial}] Gắn MyVinpearl vào User {sl.user_id}: {inst_out}")

        return self.list_slots(serial)

    def compute_quadrant_bounds(self, serial: str, slot_index: int) -> Tuple[int, int, int, int]:
        """Tính tọa độ 4 góc màn hình (Q1..Q4) cho chế độ cửa sổ nổi Freeform."""
        w, h = self.get_screen_size(serial)
        hw, hh = w // 2, h // 2
        pad = 12
        q = (slot_index - 1) % 4
        if q == 0:
            return (pad, pad, hw - pad, hh - pad)
        if q == 1:
            return (hw + pad, pad, w - pad, hh - pad)
        if q == 2:
            return (pad, hh + pad, hw - pad, h - pad)
        return (hw + pad, hh + pad, w - pad, h - pad)

    def launch_app_signal(
        self,
        serial: str,
        user_id: int = 0,
        switch_user: bool = True,
        freeform_bounds: Optional[Tuple[int, int, int, int]] = None,
    ) -> bool:
        """Bắn 1 tín hiệu mở đúng App MyVinpearl trên User ID chỉ định."""
        self._shell(serial, "input keyevent KEYCODE_WAKEUP")
        self._shell(serial, "wm dismiss-keyguard")

        if user_id != 0:
            self._shell(serial, f"am start-user {user_id}")
            if switch_user:
                self._log(f"[SIGNAL] Chuyển foreground sang User {user_id}...")
                self._shell(serial, f"am switch-user {user_id}")
                time.sleep(2.0)

        extra_win = ""
        if freeform_bounds:
            extra_win = "--windowingMode 5"

        cmd = (
            f"am start --user {user_id} {extra_win} "
            f"-n {PACKAGE_MYVINPEARL}/{MAIN_ACTIVITY}"
        ).strip()
        code, out = self._shell(serial, cmd)
        self._log(f"[SIGNAL] Mở MyVinpearl (User {user_id}): {out}")

        # Nếu có bounds cửa sổ nổi và Android hỗ trợ resize task, thử áp khung tọa độ
        if freeform_bounds and code == 0:
            time.sleep(1.0)
            _, stack_out = self._shell(serial, "am stack list")
            m_task = re.search(r"taskId=(\d+).*?" + re.escape(PACKAGE_MYVINPEARL), stack_out)
            if m_task:
                tid = m_task.group(1)
                x1, y1, x2, y2 = freeform_bounds
                self._shell(serial, f"am task resize {tid} {x1} {y1} {x2} {y2}")
                self._log(f"[SIGNAL] Áp khung Freeform task #{tid} → ({x1},{y1},{x2},{y2})")
        return code == 0

    def _dump_ui_nodes(self, serial: str) -> List[Dict[str, str]]:
        """Dump cây UI hiện tại bằng uiautomator để tìm đúng ô nhập Email / Mật khẩu / Nút Đăng nhập."""
        self._shell(serial, "uiautomator dump /sdcard/vp_ui.xml")
        code, xml_text = self._shell(serial, "cat /sdcard/vp_ui.xml")
        if code != 0 or "<hierarchy" not in xml_text:
            return []
        xml_clean = xml_text[xml_text.index("<hierarchy"):]
        nodes: List[Dict[str, str]] = []
        try:
            root = ET.fromstring(xml_clean)
            for el in root.iter("node"):
                nodes.append(dict(el.attrib))
        except Exception:
            return []
        return nodes

    @staticmethod
    def _bounds_center(bounds_str: str) -> Optional[Tuple[int, int]]:
        m = re.match(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", bounds_str or "")
        if not m:
            return None
        x1, y1, x2, y2 = map(int, m.groups())
        return (x1 + x2) // 2, (y1 + y2) // 2

    def _tap(self, serial: str, x: int, y: int):
        self._shell(serial, f"input tap {x} {y}")

    def _input_text(self, serial: str, text: str):
        # Escape ký tự đặc biệt cho `adb shell input text`
        safe = text.replace(" ", "%s").replace("&", r"\&").replace("@", r"\@")
        self._shell(serial, f'input text "{safe}"')

    def dispatch_login_signal(
        self,
        serial: str,
        user_id: int,
        email: str,
        password: str,
        use_freeform: bool = False,
        slot_index: int = 1,
    ) -> Dict[str, object]:
        """
        Luồng test tín hiệu trọn gói trên giả lập:
        [1] Bật đúng App (User ID) → [2] Đợi UI lên → [3] Tìm nút/ô Login → [4] Điền Email & Pass → [5] Bấm Đăng nhập.
        """
        bounds = self.compute_quadrant_bounds(serial, slot_index) if use_freeform else None
        ok_open = self.launch_app_signal(serial, user_id=user_id, switch_user=not use_freeform, freeform_bounds=bounds)
        if not ok_open:
            return {"ok": False, "stage": "OPEN_APP", "message": "Không mở được MyVinpearl"}

        self._log("[SIGNAL] Đợi app khởi động (4s) rồi quét màn hình Login...")
        time.sleep(4.0)
        nodes = self._dump_ui_nodes(serial)

        # Nếu đang ở màn hình chào/Home có nút "Đăng nhập" / "Login", bấm vào trước
        for nd in nodes:
            txt = (nd.get("text") or "").strip().lower()
            desc = (nd.get("content-desc") or "").strip().lower()
            if txt in ("đăng nhập", "login", "sign in") or desc in ("đăng nhập", "login"):
                pt = self._bounds_center(nd.get("bounds", ""))
                if pt:
                    self._log(f"[SIGNAL] Thấy nút '{nd.get('text') or nd.get('content-desc')}' → chạm {pt}")
                    self._tap(serial, *pt)
                    time.sleep(2.0)
                    nodes = self._dump_ui_nodes(serial)
                break

        # Tìm 2 ô EditText (Email & Mật khẩu)
        edits = [nd for nd in nodes if "EditText" in (nd.get("class") or "")]
        if len(edits) < 2:
            self._log(f"[SIGNAL] Tìm thấy {len(edits)} ô nhập liệu trên màn hình (có thể đã đăng nhập sẵn hoặc đang ở màn hình khác).")
            return {"ok": True, "stage": "APP_OPENED_NO_LOGIN_FORM", "edit_fields": len(edits)}

        pt_email = self._bounds_center(edits[0].get("bounds", ""))
        pt_pass = self._bounds_center(edits[1].get("bounds", ""))

        if pt_email:
            self._log(f"[SIGNAL] Điền Email ({email}) tại {pt_email}...")
            self._tap(serial, *pt_email)
            time.sleep(0.4)
            self._input_text(serial, email)
            time.sleep(0.4)

        if pt_pass:
            self._log(f"[SIGNAL] Điền Mật khẩu (********) tại {pt_pass}...")
            self._tap(serial, *pt_pass)
            time.sleep(0.4)
            self._input_text(serial, password)
            time.sleep(0.4)
            self._shell(serial, "input keyevent KEYCODE_BACK")
            time.sleep(0.4)

        # Tìm nút submit Đăng nhập
        nodes_after = self._dump_ui_nodes(serial)
        for nd in nodes_after:
            txt = (nd.get("text") or "").strip().lower()
            if any(k in txt for k in ("đăng nhập", "login", "tiếp tục")) and "EditText" not in (nd.get("class") or ""):
                pt_btn = self._bounds_center(nd.get("bounds", ""))
                if pt_btn:
                    self._log(f"[SIGNAL] Bấm nút xác nhận '{nd.get('text')}' tại {pt_btn}")
                    self._tap(serial, *pt_btn)
                    return {"ok": True, "stage": "LOGIN_SUBMITTED", "user_id": user_id, "email": email}

        return {"ok": True, "stage": "FILLED_WAITING_SUBMIT", "user_id": user_id, "email": email}

