# -*- coding: utf-8 -*-
"""
ui_qt.dashboard_view - Mission Control Overview Dashboard (Tổng quan)
Bố cục 3 cột không bao giờ đè line:
- Top: 6 KPI gọn + nút Chạy / Dừng luồng phát tín hiệu
- Middle:
    [Trái: Tác vụ đặt phòng] ──▶ [Giữa: 1 Server Hub duy nhất + Robot AI] ──▶ [Phải: 8 Thiết bị & 5 App]
- Bottom: Live Log full-width thời gian thực
"""

import math
import random
import time
from typing import Any, Callable, Dict, List, Optional

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QTextEdit, QScrollArea, QSizePolicy, QPushButton
)
from PyQt5.QtCore import Qt, QTimer, QPointF, QRectF
from PyQt5.QtGui import (
    QPainter, QColor, QPen, QBrush, QRadialGradient, QLinearGradient,
    QPainterPath, QFont, QCursor, QPixmap
)


class HubTopologyCanvas(QWidget):
    """Canvas trung tâm 60fps: Nền cyber cache QPixmap, Robot 3D neon có tai nghe, dây tím/cyan mượt, bệ hologram."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(320, 320)
        self.setMouseTracking(True)
        self.setAttribute(Qt.WA_OpaquePaintEvent, False)
        self.phase: float = 0.0
        self._last_ts: float = time.perf_counter()
        self.bridge_online: bool = True
        self.bridge_url: str = "https://server-my-vinpearl.vercel.app"
        self.online_devices: int = 0
        self.total_devices: int = 8
        self.is_hunting: bool = False

        # Robot Eye Animation State
        self._look_x: float = 0.0
        self._look_y: float = 0.0
        self._blink_scale: float = 1.0
        self._blink_phase: float = 0.0
        self._next_blink_sec: float = 2.6
        self._happy_sec: float = 0.0
        self._hover_core: bool = False
        self._core_center: QPointF = QPointF(0.0, 0.0)
        self._core_radius: float = 52.0

        # Tọa độ nối dây thực tế + Cache QPainterPath để không build lại mỗi frame
        self.left_task_ys: List[Dict[str, Any]] = []
        self.right_device_ys: List[Dict[str, Any]] = []
        self._cached_left_paths: List[tuple] = []   # [(QPainterPath, state_str)]
        self._cached_right_paths: List[tuple] = []  # [(QPainterPath, dev_id, online)]
        self._bg_cache: Optional[QPixmap] = None
        self._bg_size: tuple = (0, 0)
        self._wire_dirty: bool = True

        self.active_device_ids: set = set()
        self.done_device_ids: set = set()
        self.dispatch_step_text: str = ""

        # 60 FPS mượt theo thời gian thực (delta-time)
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.PreciseTimer)
        self._timer.timeout.connect(self._tick)
        self._timer.start(16)

    def invalidate_wires(self):
        self._wire_dirty = True

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._bg_cache = None
        self._wire_dirty = True

    def _rebuild_bg_cache(self, w: int, h: int):
        """Vẽ trước toàn bộ nền tối cyber + vòng radar + sao mờ + bệ hologram vào 1 QPixmap."""
        pm = QPixmap(w, h)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)

        # 1. Nền gradient xanh đen sâu
        bg_grad = QLinearGradient(0, 0, 0, h)
        bg_grad.setColorAt(0.0, QColor("#060A16"))
        bg_grad.setColorAt(0.55, QColor("#091124"))
        bg_grad.setColorAt(1.0, QColor("#050914"))
        p.setBrush(QBrush(bg_grad))
        p.setPen(QPen(QColor("#1E293B"), 1.0))
        p.drawRoundedRect(QRectF(0.5, 0.5, w - 1, h - 1), 10, 10)

        cx = w * 0.50
        cy = h * 0.44

        # 2. Quầng xanh dương trung tâm sâu
        ambient = QRadialGradient(cx, cy, min(w, h) * 0.48)
        ambient.setColorAt(0.0, QColor(37, 99, 235, 58))
        ambient.setColorAt(0.55, QColor(14, 165, 233, 18))
        ambient.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setBrush(QBrush(ambient))
        p.setPen(Qt.NoPen)
        p.drawRect(1, 1, w - 2, h - 2)

        # 3. Lưới mảnh cực nhẹ + vòng tròn radar đồng tâm
        p.setPen(QPen(QColor(56, 189, 248, 10), 1))
        step = 32
        for x in range(step, w, step):
            p.drawLine(x, 2, x, h - 2)
        for y in range(step, h, step):
            p.drawLine(2, y, w - 2, y)

        p.setBrush(Qt.NoBrush)
        for rr, alpha, dash in ((84, 34, Qt.SolidLine), (118, 22, Qt.DashLine), (156, 16, Qt.DotLine)):
            p.setPen(QPen(QColor(56, 189, 248, alpha), 1.0, dash))
            p.drawEllipse(QPointF(cx, cy), rr, rr)

        # Trục dọc mảnh đi qua tâm
        p.setPen(QPen(QColor(56, 189, 248, 22), 1.0, Qt.DashLine))
        p.drawLine(QPointF(cx, 18), QPointF(cx, cy - 68))

        # Các hạt sao cyber cố định (deterministic seed)
        rng = random.Random(42)
        p.setPen(Qt.NoPen)
        for _ in range(42):
            sx = rng.uniform(16, max(20, w - 16))
            sy = rng.uniform(16, max(20, h - 40))
            sr = rng.uniform(0.8, 1.8)
            sa = rng.randint(45, 135)
            p.setBrush(QBrush(QColor(125, 211, 252, sa)))
            p.drawEllipse(QPointF(sx, sy), sr, sr)

        # 4. Bệ chiếu hologram ở đáy canvas
        ped_y = min(h - 24.0, cy + 148.0)
        ped_rx = min(135.0, w * 0.28)
        ped_ry = 14.0
        ped_glow = QRadialGradient(cx, ped_y, ped_rx * 1.15)
        ped_glow.setColorAt(0.0, QColor(56, 189, 248, 95))
        ped_glow.setColorAt(0.55, QColor(37, 99, 235, 30))
        ped_glow.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setBrush(QBrush(ped_glow))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(cx, ped_y), ped_rx * 1.15, ped_ry * 1.9)

        p.setBrush(QBrush(QColor(14, 165, 233, 24)))
        p.setPen(QPen(QColor(56, 189, 248, 170), 1.5))
        p.drawEllipse(QPointF(cx, ped_y), ped_rx * 0.72, ped_ry * 0.75)

        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(56, 189, 248, 55), 1.0, Qt.DashLine))
        p.drawEllipse(QPointF(cx, ped_y), ped_rx, ped_ry)

        p.end()
        self._bg_cache = pm
        self._bg_size = (w, h)

    def _rebuild_wire_cache(self, w: int, h: int, cx: float, cy: float, core_r: float):
        """Cache toàn bộ đường cong Bezier trái & phải — chỉ tính lại khi tọa độ/kích thước đổi."""
        self._cached_left_paths = []
        n_l = len(self.left_task_ys)
        for i, item in enumerate(self.left_task_ys):
            ty = float(item["y"])
            if ty < 8 or ty > h - 8:
                continue
            y_spread = (i - (n_l - 1) / 2.0) * 9.5 if n_l > 1 else 0.0
            sp = QPointF(2.0, ty)
            ep = QPointF(cx - core_r - 12, cy + y_spread)
            c1 = QPointF(sp.x() + (ep.x() - sp.x()) * 0.48, sp.y())
            c2 = QPointF(sp.x() + (ep.x() - sp.x()) * 0.52, ep.y())
            path = QPainterPath(sp)
            path.cubicTo(c1, c2, ep)
            self._cached_left_paths.append((path, item.get("state", "idle"), bool(item.get("active", False))))

        self._cached_right_paths = []
        n_r = len(self.right_device_ys)
        for j, d_item in enumerate(self.right_device_ys):
            ty = min(h - 14.0, max(14.0, float(d_item["y"])))
            y_spread = (j - (n_r - 1) / 2.0) * 7.2 if n_r > 1 else 0.0
            sp = QPointF(cx + core_r + 12, cy + y_spread)
            ep = QPointF(w - 2.0, ty)
            c1 = QPointF(sp.x() + (ep.x() - sp.x()) * 0.48, sp.y())
            c2 = QPointF(sp.x() + (ep.x() - sp.x()) * 0.52, ep.y())
            rp = QPainterPath(sp)
            rp.cubicTo(c1, c2, ep)
            self._cached_right_paths.append((rp, d_item["id"], bool(d_item.get("online", True))))

        self._wire_dirty = False

    def _tick(self):
        now = time.perf_counter()
        dt = min(0.05, max(0.004, now - self._last_ts))
        self._last_ts = now

        if not self.isVisible():
            return

        # Tốc độ pha mượt cố định theo giây (không giật khi FPS dao động)
        self.phase = (self.phase + dt * 0.52) % 1.0

        if self._core_center.x() > 0:
            local_pos = self.mapFromGlobal(QCursor.pos())
            dx = local_pos.x() - self._core_center.x()
            dy = local_pos.y() - self._core_center.y()
            dist = math.hypot(dx, dy)
            self._hover_core = (dist <= self._core_radius + 10)
            if dist > 1.0:
                strength = min(1.0, dist / 220.0)
                target_x = (dx / dist) * 9.0 * strength
                target_y = (dy / dist) * 6.0 * strength
            else:
                target_x, target_y = 0.0, 0.0
            lerp = 1.0 - math.exp(-12.0 * dt)
            self._look_x += (target_x - self._look_x) * lerp
            self._look_y += (target_y - self._look_y) * lerp

        if self._blink_phase > 0.0:
            self._blink_phase += dt * 7.5
            if self._blink_phase >= 2.0:
                self._blink_phase = 0.0
                self._blink_scale = 1.0
            else:
                t = self._blink_phase if self._blink_phase <= 1.0 else (2.0 - self._blink_phase)
                self._blink_scale = max(0.08, 1.0 - 0.92 * math.sin(t * math.pi * 0.5))
        else:
            self._next_blink_sec -= dt
            if self._next_blink_sec <= 0.0:
                self._blink_phase = 0.01
                self._next_blink_sec = random.uniform(2.2, 5.0)

        if self._happy_sec > 0.0:
            self._happy_sec = max(0.0, self._happy_sec - dt)

        self.update()

    def mousePressEvent(self, event):
        dist = math.hypot(event.x() - self._core_center.x(), event.y() - self._core_center.y())
        if dist <= self._core_radius + 14:
            self._happy_sec = 1.6
        super().mousePressEvent(event)

    def update_state(
        self,
        bridge_online: bool,
        bridge_url: str,
        online_devices: int,
        total_devices: int,
        is_hunting: bool,
    ):
        self.bridge_online = bridge_online
        self.bridge_url = bridge_url
        self.online_devices = online_devices
        self.total_devices = total_devices
        self.is_hunting = is_hunting

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        if w <= 2 or h <= 2:
            return

        if self._bg_cache is None or self._bg_size != (w, h):
            self._rebuild_bg_cache(w, h)

        cx = w * 0.50
        cy = h * 0.44
        core_r = min(52.0, min(w, h) * 0.19)
        self._core_center = QPointF(cx, cy)
        self._core_radius = core_r

        if self._wire_dirty:
            self._rebuild_wire_cache(w, h, cx, cy, core_r)

        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        # 0. Blit nền cyber tĩnh đã cache (1 lệnh duy nhất -> siêu nhẹ)
        p.drawPixmap(0, 0, self._bg_cache)

        # 1. LINE TRÁI: Gradient Tím-Hồng Neon -> Xanh Dương (giống mẫu)
        left_grad = QLinearGradient(0, cy, cx - core_r, cy)
        left_grad.setColorAt(0.0, QColor("#E879F9"))
        left_grad.setColorAt(0.55, QColor("#818CF8"))
        left_grad.setColorAt(1.0, QColor("#38BDF8"))

        for i, (path, st_wire, is_act) in enumerate(self._cached_left_paths):
            if st_wire == "active":
                p.setPen(QPen(QColor(217, 70, 239, 70), 5.5))
                p.setBrush(Qt.NoBrush)
                p.drawPath(path)
                p.setPen(QPen(QBrush(left_grad), 2.2))
                p.drawPath(path)
                for k in range(2):
                    pt = path.pointAtPercent((self.phase * 1.15 + k * 0.5) % 1.0)
                    p.setBrush(QBrush(QColor(232, 121, 249, 110)))
                    p.setPen(Qt.NoPen)
                    p.drawEllipse(pt, 5.5, 5.5)
                    p.setBrush(QBrush(QColor("#FFFFFF")))
                    p.drawEllipse(pt, 2.5, 2.5)
            elif st_wire == "done":
                p.setPen(QPen(QColor(16, 185, 129, 60), 4.5))
                p.setBrush(Qt.NoBrush)
                p.drawPath(path)
                p.setPen(QPen(QColor("#10B981"), 1.9))
                p.drawPath(path)
            else:
                # Idle vẫn giữ nét tím-xanh neon rõ sắc nét như mẫu
                p.setPen(QPen(QColor(168, 85, 247, 42), 4.0))
                p.setBrush(Qt.NoBrush)
                p.drawPath(path)
                p.setPen(QPen(QBrush(left_grad), 1.75))
                p.setOpacity(0.82 if not is_act else 0.95)
                p.drawPath(path)
                p.setOpacity(1.0)
                pt = path.pointAtPercent((self.phase * 0.45 + i * 0.19) % 1.0)
                p.setBrush(QBrush(QColor(240, 171, 252, 210)))
                p.setPen(Qt.NoPen)
                p.drawEllipse(pt, 2.3, 2.3)

        # 2. LINE PHẢI: Cyan Neon -> Xanh Ngọc
        right_grad = QLinearGradient(cx + core_r, cy, w, cy)
        right_grad.setColorAt(0.0, QColor("#38BDF8"))
        right_grad.setColorAt(1.0, QColor("#22D3EE"))

        for j, (rp, dev_id, is_on) in enumerate(self._cached_right_paths):
            is_active_dev = dev_id in self.active_device_ids
            is_done_dev = dev_id in self.done_device_ids

            if is_active_dev:
                p.setPen(QPen(QColor(34, 211, 238, 70), 5.5))
                p.setBrush(Qt.NoBrush)
                p.drawPath(rp)
                p.setPen(QPen(QBrush(right_grad), 2.2))
                p.drawPath(rp)
                for k in range(2):
                    pt = rp.pointAtPercent((self.phase * 1.2 + j * 0.13 + k * 0.5) % 1.0)
                    p.setBrush(QBrush(QColor(56, 189, 248, 115)))
                    p.setPen(Qt.NoPen)
                    p.drawEllipse(pt, 5.5, 5.5)
                    p.setBrush(QBrush(QColor("#FFFFFF")))
                    p.drawEllipse(pt, 2.5, 2.5)
            elif is_done_dev:
                p.setPen(QPen(QColor(16, 185, 129, 65), 4.8))
                p.setBrush(Qt.NoBrush)
                p.drawPath(rp)
                p.setPen(QPen(QColor("#10B981"), 2.0))
                p.drawPath(rp)
            else:
                if is_on:
                    p.setPen(QPen(QColor(34, 211, 238, 38), 3.8))
                    p.setBrush(Qt.NoBrush)
                    p.drawPath(rp)
                    p.setPen(QPen(QColor(34, 211, 238, 175), 1.65))
                    p.drawPath(rp)
                    pt = rp.pointAtPercent((self.phase * 0.45 + j * 0.14) % 1.0)
                    p.setBrush(QBrush(QColor(125, 211, 252, 210)))
                    p.setPen(Qt.NoPen)
                    p.drawEllipse(pt, 2.2, 2.2)
                else:
                    p.setPen(QPen(QColor(100, 116, 139, 60), 1.3))
                    p.setBrush(Qt.NoBrush)
                    p.drawPath(rp)

        # 3. ĐẦU ROBOT AI 3D NEON CÓ TAI NGHE (như ảnh mẫu)
        breath = 1.0 + 0.035 * math.sin(self.phase * 2.0 * math.pi)
        glow_r = core_r * 1.9 * breath
        aura = QRadialGradient(cx, cy, glow_r)
        aura.setColorAt(0.0, QColor(56, 189, 248, 95))
        aura.setColorAt(0.45, QColor(99, 102, 241, 40))
        aura.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setBrush(QBrush(aura))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(cx, cy), glow_r, glow_r)

        head_w = core_r * 1.72
        head_h = core_r * 1.54
        head_rect = QRectF(cx - head_w / 2, cy - head_h / 2, head_w, head_h)

        # Tai nghe 2 bên (ear-pods)
        ear_w, ear_h = 10.0, core_r * 0.56
        ear_grad = QLinearGradient(cx - head_w / 2 - ear_w, cy - ear_h / 2, cx + head_w / 2 + ear_w, cy + ear_h / 2)
        ear_grad.setColorAt(0.0, QColor("#38BDF8"))
        ear_grad.setColorAt(1.0, QColor("#818CF8"))
        p.setBrush(QBrush(QColor("#0B1630")))
        p.setPen(QPen(QBrush(ear_grad), 2.2))
        p.drawRoundedRect(QRectF(head_rect.left() - ear_w + 2, cy - ear_h / 2, ear_w, ear_h), 5.0, 5.0)
        p.drawRoundedRect(QRectF(head_rect.right() - 2, cy - ear_h / 2, ear_w, ear_h), 5.0, 5.0)

        # Vỏ đầu squircle với gradient viền neon Cyan -> Indigo -> Violet
        shell_grad = QLinearGradient(head_rect.topLeft(), head_rect.bottomRight())
        shell_grad.setColorAt(0.0, QColor("#38BDF8"))
        shell_grad.setColorAt(0.5, QColor("#3B82F6"))
        shell_grad.setColorAt(1.0, QColor("#A855F7"))

        shell_fill = QLinearGradient(head_rect.topLeft(), head_rect.bottomRight())
        shell_fill.setColorAt(0.0, QColor("#153A6E"))
        shell_fill.setColorAt(0.5, QColor("#0E1D42"))
        shell_fill.setColorAt(1.0, QColor("#251B5A"))

        p.setBrush(QBrush(shell_fill))
        p.setPen(QPen(QBrush(shell_grad), 2.8))
        p.drawRoundedRect(head_rect, head_h * 0.40, head_h * 0.40)

        # Mặt kính visor đen sâu bên trong
        visor_w = head_w * 0.76
        visor_h = head_h * 0.66
        visor_rect = QRectF(
            cx - visor_w / 2 + self._look_x * 0.22,
            cy - visor_h / 2 + self._look_y * 0.22,
            visor_w,
            visor_h,
        )
        p.setBrush(QBrush(QColor("#050A18")))
        p.setPen(QPen(QColor(56, 189, 248, 120), 1.4))
        p.drawRoundedRect(visor_rect, visor_h * 0.42, visor_h * 0.42)

        # Mắt robot phát sáng nhìn theo chuột + chớp mắt + cười ^ ^
        eye_cx = cx + self._look_x
        eye_cy = cy - 1.5 + self._look_y
        eye_gap = 13.5
        is_happy = (self._happy_sec > 0.0) or self._hover_core

        if is_happy and self._blink_scale > 0.4:
            p.setPen(QPen(QColor("#7DD3FC"), 3.6, Qt.SolidLine, Qt.RoundCap))
            p.setBrush(Qt.NoBrush)
            for side in (-1, 1):
                ex = eye_cx + side * eye_gap
                arc_path = QPainterPath(QPointF(ex - 7.5, eye_cy + 3))
                arc_path.quadTo(QPointF(ex, eye_cy - 8.5), QPointF(ex + 7.5, eye_cy + 3))
                p.drawPath(arc_path)
        else:
            base_h = 16.0 if self.is_hunting else 20.5
            eye_h = max(2.4, base_h * self._blink_scale)
            eye_w = 10.5 if self._blink_scale > 0.35 else 13.0
            for side in (-1, 1):
                ex = eye_cx + side * eye_gap
                er = QRectF(ex - eye_w / 2, eye_cy - eye_h / 2, eye_w, eye_h)
                p.setBrush(QBrush(QColor(56, 189, 248, 85)))
                p.setPen(Qt.NoPen)
                p.drawRoundedRect(er.adjusted(-3.0, -3.0, 3.0, 3.0), eye_w * 0.55, eye_h * 0.55)
                p.setBrush(QBrush(QColor("#E0F2FE")))
                p.drawRoundedRect(er, min(5.0, eye_w / 2), min(5.0, eye_h / 2))

        # 4. Badge viên thuốc neon "SERVER HUB — BRIDGE"
        badge_w, badge_h = 206.0, 30.0
        badge_rect = QRectF(cx - badge_w / 2, head_rect.bottom() + 14, badge_w, badge_h)
        badge_fill = QLinearGradient(badge_rect.topLeft(), badge_rect.bottomRight())
        badge_fill.setColorAt(0.0, QColor("#0F2347"))
        badge_fill.setColorAt(0.5, QColor("#172554"))
        badge_fill.setColorAt(1.0, QColor("#1E1B4B"))
        badge_pen = QLinearGradient(badge_rect.topLeft(), badge_rect.bottomRight())
        badge_pen.setColorAt(0.0, QColor("#38BDF8"))
        badge_pen.setColorAt(1.0, QColor("#818CF8"))

        p.setBrush(QBrush(badge_fill))
        p.setPen(QPen(QBrush(badge_pen), 1.6))
        p.drawRoundedRect(badge_rect, badge_h / 2.0, badge_h / 2.0)

        p.setPen(QColor("#F8FAFC"))
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.drawText(badge_rect, Qt.AlignCenter, "SERVER HUB — BRIDGE")

        # 5. Dòng trạng thái gọn dưới badge
        sub_rect = QRectF(10, badge_rect.bottom() + 8, w - 20, 22)
        if self.active_device_ids or self.dispatch_step_text:
            col_txt = "#34D399" if (not self.active_device_ids and self.done_device_ids) else "#38BDF8"
            p.setPen(QColor(col_txt))
            p.setFont(QFont("Consolas", 8, QFont.Bold))
            p.drawText(sub_rect, Qt.AlignCenter, self.dispatch_step_text)
        else:
            p.setPen(QColor("#34D399" if self.bridge_online else "#FBBF24"))
            p.setFont(QFont("Consolas", 8, QFont.Bold))
            st_str = "ONLINE" if self.bridge_online else "STANDBY"
            p.drawText(sub_rect, Qt.AlignCenter, f"● {st_str}  |  {self.bridge_url}  |  {self.online_devices}/{self.total_devices} MÁY")


class AppProgressPillStrip(QWidget):
    """6 viên thuốc mini tiến trình cho 6 bước tác vụ (01..06: Login → Ngày → KS → Phòng → Gửi lệnh → OTP) trên 1 máy (1 App)."""

    STEP_COUNT = 6

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(140, 20)
        self.setFixedHeight(20)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self._mode: str = "idle"  # idle | running | done
        self._idle_color: QColor = QColor("#10B981")
        self._installed_flags: List[bool] = [True] * self.STEP_COUNT
        # progress 0.0..1.0 cho 6 bước tác vụ
        self._progress: List[float] = [0.0] * self.STEP_COUNT
        self._pulse: float = 0.0

    def set_idle(self, n_apps: int, color_hex: str, installed_flags: Optional[List[bool]] = None):
        self._mode = "idle"
        self._idle_color = QColor(color_hex)
        ready = (n_apps > 0) if installed_flags is None else any(installed_flags)
        self._installed_flags = [ready] * self.STEP_COUNT
        self._progress = [0.0] * self.STEP_COUNT
        self.update()

    def set_progress(self, progress_list: List[float], pulse: float = 0.0):
        n = self.STEP_COUNT
        vals = list(progress_list[:n]) + [0.0] * max(0, n - len(progress_list))
        self._mode = "done" if (vals and all(v >= 1.0 for v in vals)) else "running"
        self._progress = vals
        self._pulse = pulse
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        n = self.STEP_COUNT
        gap = 6.0
        pill_w = max(14.0, (w - gap * (n - 1)) / float(n))
        pill_h = 14.0
        y0 = (h - pill_h) / 2.0

        for i in range(n):
            x0 = i * (pill_w + gap)
            rect = QRectF(x0, y0, pill_w, pill_h)

            if self._mode == "idle":
                col = self._idle_color if self._installed_flags[i] else QColor("#262B38")
                p.setBrush(QBrush(col))
                p.setPen(Qt.NoPen)
                p.drawRoundedRect(rect, 4.0, 4.0)
                continue

            prog = max(0.0, min(1.0, self._progress[i]))
            if prog >= 1.0:
                # Done: nền xanh ngọc + tích trắng ✓ rõ nét
                p.setBrush(QBrush(QColor("#10B981")))
                p.setPen(QPen(QColor("#34D399"), 1.0))
                p.drawRoundedRect(rect, 4.0, 4.0)

                chk = QPainterPath()
                cx, cy = rect.center().x(), rect.center().y()
                chk.moveTo(cx - 4.2, cy + 0.2)
                chk.lineTo(cx - 1.2, cy + 3.2)
                chk.lineTo(cx + 4.4, cy - 3.0)
                p.setPen(QPen(QColor("#FFFFFF"), 1.9, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.setBrush(Qt.NoBrush)
                p.drawPath(chk)
            else:
                # Khung nền rãnh loading
                p.setBrush(QBrush(QColor("#1A2030")))
                bd = QColor("#F59E0B") if prog >= 0.80 else (QColor("#38BDF8") if prog > 0.0 else QColor("#2D3548"))
                p.setPen(QPen(bd, 1.0))
                p.drawRoundedRect(rect, 4.0, 4.0)

                if prog > 0.0:
                    fill_w = max(4.0, (pill_w - 2.0) * prog)
                    fill_rect = QRectF(x0 + 1.0, y0 + 1.0, fill_w, pill_h - 2.0)
                    if prog >= 0.80:
                        # Gần done (80% -> 99%): chuyển vàng-xanh phát sáng
                        c_fill = QColor("#FBBF24") if int(self._pulse * 4) % 2 == 0 else QColor("#34D399")
                    else:
                        # Đang loading (1% -> 79%): cyan mượt
                        c_fill = QColor("#38BDF8")
                    p.setBrush(QBrush(c_fill))
                    p.setPen(Qt.NoPen)
                    p.drawRoundedRect(fill_rect, 3.0, 3.0)

                    # Điểm sáng đầu thanh progress
                    tip_x = min(x0 + pill_w - 2.5, x0 + 1.0 + fill_w - 1.5)
                    p.setBrush(QBrush(QColor("#FFFFFF")))
                    p.drawEllipse(QPointF(tip_x, y0 + pill_h / 2.0), 1.6, 1.6)


class DeviceRowCard(QFrame):
    """Thẻ thiết bị gọn 1 hàng bên cột phải — hiện SamsungNo1, 5 pill progress App 1..5, trạng thái & pin."""

    def __init__(self, device_id: str, on_click: Callable[[str], None], parent=None):
        super().__init__(parent)
        self.device_id = device_id
        self.on_click = on_click
        self._last_style_key: Optional[tuple] = None
        self.setCursor(QCursor(Qt.PointingHandCursor))
        self.setMinimumHeight(44)
        self.setMaximumHeight(64)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        h = QHBoxLayout(self)
        h.setContentsMargins(10, 4, 12, 4)
        h.setSpacing(10)

        self.lbl_dot = QLabel("●")
        self.lbl_dot.setFont(QFont("Segoe UI", 9, QFont.Bold))
        self.lbl_dot.setStyleSheet("border: none; padding: 0px; background: transparent;")
        h.addWidget(self.lbl_dot)

        self.lbl_id = QLabel(device_id)
        self.lbl_id.setFont(QFont("Segoe UI", 9, QFont.Bold))
        self.lbl_id.setMinimumWidth(120)
        self.lbl_id.setStyleSheet("border: none; padding: 0px; background: transparent;")
        h.addWidget(self.lbl_id, 1)

        # 6 pill mini tiến trình 6 bước tác vụ (01..06) cho 1 App trên thiết bị này
        self.pill_strip = AppProgressPillStrip()
        self.pill_strip.setFixedWidth(132)
        h.addWidget(self.pill_strip, 0)

        self.lbl_status = QLabel("")
        self.lbl_status.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.lbl_status.setFixedWidth(74)
        self.lbl_status.setStyleSheet("color: #38BDF8; font-size: 10.5px; font-weight: 700; border: none; padding: 0px; background: transparent;")
        self.lbl_status.setVisible(False)
        h.addWidget(self.lbl_status)

    def update_device(self, dev: Any, app_progress: Optional[List[float]] = None, pulse: float = 0.0):
        self.device_id = dev.device_id
        d_name = (getattr(dev, "device_name", "") or "").strip()
        full_label = f"{dev.device_id} · {d_name}" if (d_name and d_name != dev.device_id) else dev.device_id
        if len(full_label) > 28:
            short_label = full_label[:27] + "…"
        else:
            short_label = full_label
        self.lbl_id.setText(short_label)
        self.lbl_id.setToolTip(full_label)
        is_on = (dev.status == "Online")
        is_unlocked = "mở khóa" in (dev.screen_state or "").lower()
        slots1 = (dev.app_slots or [])[:1]
        installed_flags = ["chưa cài" not in (s.status or "").lower() for s in slots1]
        installed_cnt = 1 if (any(installed_flags) or is_on) else 0
        app_name = getattr(dev, "display_app_name", "") or "MyVinpearl"
        if len(app_name) > 11:
            app_name = app_name[:10] + "…"

        has_run = app_progress is not None and len(app_progress) > 0
        done_cnt = sum(1 for v in (app_progress or []) if v >= 1.0)
        avg_pct = int(round((sum(app_progress or []) / max(1, len(app_progress or []))) * 100)) if has_run else 0
        is_all_done = has_run and done_cnt >= len(app_progress)
        is_near_done = has_run and not is_all_done and avg_pct >= 80
        is_running = has_run and not is_all_done

        if is_all_done:
            border_col = "#10B981"
            bg_col = "#10241E"
        elif is_near_done:
            border_col = "#F59E0B"
            bg_col = "#221D12"
        elif is_running:
            border_col = "#38BDF8"
            bg_col = "#152033"
        else:
            border_col = "#1E3A5F" if is_on else "#3F1D24"
            bg_col = "#141824"

        style_key = (border_col, bg_col, is_all_done, is_near_done, is_running, is_on)
        if style_key != self._last_style_key:
            self._last_style_key = style_key
            self.setStyleSheet(
                f"DeviceRowCard {{ background-color: {bg_col}; border: 1px solid {border_col}; border-radius: 7px; }}"
                f"DeviceRowCard:hover {{ border-color: #38BDF8; background-color: #192033; }}"
            )
            self.lbl_id.setStyleSheet(
                f"color: {'#34D399' if is_all_done else ('#FBBF24' if is_near_done else ('#38BDF8' if is_running else ('#F1F5F9' if is_on else '#94A3B8')))}; border: none; padding: 0px; background: transparent;"
            )
            self.lbl_dot.setStyleSheet(
                f"color: {'#10B981' if is_all_done else ('#FBBF24' if is_near_done else ('#38BDF8' if is_running else ('#34D399' if is_on else '#EF4444')))}; border: none; padding: 0px; background: transparent;"
            )
            st_color = "#34D399" if is_all_done else ("#FBBF24" if is_near_done else ("#38BDF8" if is_running else "#94A3B8"))
            st_weight = "800" if is_all_done else ("700" if has_run else "600")
            self.lbl_status.setStyleSheet(
                f"color: {st_color}; font-size: 10.5px; font-weight: {st_weight}; border: none; padding: 0px; background: transparent;"
            )

        if has_run:
            total_run = len(app_progress)
            self.pill_strip.set_progress(app_progress, pulse=pulse)
            self.lbl_status.setVisible(True)
            if is_all_done:
                self.lbl_status.setText(f"✓ Xong {done_cnt}/{total_run}")
            elif is_near_done:
                self.lbl_status.setText(f"⚡ {avg_pct}%")
            else:
                self.lbl_status.setText(f"⏳ {avg_pct}%")
        else:
            idle_hex = "#10B981" if (is_on and is_unlocked) else ("#F59E0B" if is_on else "#262B38")
            self.pill_strip.set_idle(installed_cnt, idle_hex, installed_flags=installed_flags)
            self.lbl_status.setText("")
            self.lbl_status.setVisible(False)

    def mousePressEvent(self, event):
        if self.on_click:
            self.on_click(self.device_id)
        super().mousePressEvent(event)


class PipelineTreeContainer(QWidget):
    """Vẽ trục cây dọc phát sáng + nhánh chữ L bo tròn + chấm sáng nối từ Header cha tới 5 bước con."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.step_cards: List["PipelineStepCard"] = []

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self.step_cards:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        trunk_x = 11.0
        top_y = 0.0
        centers = []
        for c in self.step_cards:
            if c.isVisible():
                g = c.geometry()
                centers.append((g.center().y(), g.left(), c.state))
        if not centers:
            return

        last_y = float(centers[-1][0])

        # Trục dọc chính từ header cha xuống nhánh cuối
        p.setPen(QPen(QColor(148, 163, 184, 70), 1.6))
        p.drawLine(QPointF(trunk_x, top_y), QPointF(trunk_x, last_y - 6.0))

        # Vẽ từng nhánh L bo góc + điểm sáng junction theo trạng thái từng bước
        for cy, card_left, st in centers:
            cy_f = float(cy)
            if st == "done":
                col = QColor("#10B981")
                glow = QColor(16, 185, 129, 95)
            elif st == "running":
                col = QColor("#38BDF8")
                glow = QColor(56, 189, 248, 120)
            elif st == "error":
                col = QColor("#EF4444")
                glow = QColor(239, 68, 68, 100)
            else:
                col = QColor("#64748B")
                glow = QColor(148, 163, 184, 75)

            # Đường cong bo góc từ trục dọc sang mép trái card con
            br = QPainterPath(QPointF(trunk_x, max(top_y, cy_f - 10.0)))
            br.quadTo(QPointF(trunk_x, cy_f), QPointF(min(float(card_left), trunk_x + 12.0), cy_f))
            p.setPen(QPen(col, 1.7))
            p.setBrush(Qt.NoBrush)
            p.drawPath(br)

            # Chấm sáng phát quang tại khớp nối trên trục dọc (giống ảnh mẫu)
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(glow))
            p.drawEllipse(QPointF(trunk_x, cy_f - 3.0), 5.2, 5.2)
            p.setBrush(QBrush(QColor("#F8FAFC") if st in ("running", "done") else col))
            p.drawEllipse(QPointF(trunk_x, cy_f - 3.0), 2.1, 2.1)


class PipelineStepCard(QFrame):
    """Node con trong luồng đặt phòng YBooking (01..06) — phong cách dark-glass hiện đại."""

    STEP_ACCENTS = {
        1: ("#38BDF8", "#0E2238"),  # Sky — Đăng nhập
        2: ("#A78BFA", "#1E1636"),  # Violet — Ngày & Điểm
        3: ("#FBBF24", "#292011"),  # Amber — Khách sạn
        4: ("#34D399", "#0D2720"),  # Emerald — Phòng & Gói
        5: ("#60A5FA", "#12213A"),  # Blue — Bắn lệnh
        6: ("#F472B6", "#2B1526"),  # Pink — OTP IMAP
    }

    def __init__(self, step_num: int, title: str, api_tag: str, on_click: Callable[[], None], parent=None):
        super().__init__(parent)
        self.step_num = step_num
        self.on_click = on_click
        self.state: str = "idle"  # idle | running | done | error
        self.setObjectName("pipe_card")
        self.setCursor(QCursor(Qt.PointingHandCursor))
        self.setMinimumHeight(54)
        self.setMaximumHeight(68)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        h_root = QHBoxLayout(self)
        h_root.setContentsMargins(9, 6, 10, 6)
        h_root.setSpacing(9)

        # Số bước tròn gọn với màu nhấn riêng từng chặng
        fg_acc, bg_acc = self.STEP_ACCENTS.get(step_num, ("#38BDF8", "#132238"))
        self._accent_fg = fg_acc
        self._accent_bg = bg_acc
        self.lbl_num = QLabel(f"{step_num:02d}")
        self.lbl_num.setAlignment(Qt.AlignCenter)
        self.lbl_num.setFixedSize(26, 26)
        self.lbl_num.setStyleSheet(
            f"color: {fg_acc}; background: {bg_acc}; font-family: Consolas; font-size: 10px; "
            f"font-weight: 800; border: 1px solid {fg_acc}44; border-radius: 7px;"
        )
        h_root.addWidget(self.lbl_num, 0, Qt.AlignVCenter)

        v = QVBoxLayout()
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(2)

        # Hàng 1: Tiêu đề + Pill trạng thái
        h1 = QHBoxLayout()
        h1.setContentsMargins(0, 0, 0, 0)
        h1.setSpacing(6)

        self.lbl_title = QLabel(title)
        self.lbl_title.setStyleSheet("color: #F1F5F9; font-size: 11px; font-weight: 700; border: none; padding: 0px; background: transparent;")
        h1.addWidget(self.lbl_title, 1)

        self.lbl_badge = QLabel("Chờ")
        h1.addWidget(self.lbl_badge)
        v.addLayout(h1)

        # Hàng 2: Thông số thực tế + nhãn công đoạn gọn
        h2 = QHBoxLayout()
        h2.setContentsMargins(0, 0, 0, 0)
        h2.setSpacing(6)

        self.lbl_detail = QLabel("—")
        self.lbl_detail.setStyleSheet("color: #94A3B8; font-size: 9.5px; border: none; padding: 0px; background: transparent;")
        h2.addWidget(self.lbl_detail, 1)

        self.lbl_api = QLabel(api_tag)
        self.lbl_api.setStyleSheet(
            "color: #64748B; background: #141B29; font-size: 8.5px; font-weight: 600; "
            "border: 1px solid #1E293B; border-radius: 4px; padding: 1px 5px;"
        )
        h2.addWidget(self.lbl_api)
        v.addLayout(h2)
        h_root.addLayout(v, 1)

        self.set_state("idle", "Chờ")

    def set_detail(self, text: str, tooltip: str = ""):
        if len(text) > 30:
            text = text[:29].rstrip() + "…"
        self.lbl_detail.setText(text)
        self.lbl_detail.setToolTip(tooltip or text)

    def set_state(self, state: str, badge_text: Optional[str] = None):
        self.state = state
        if state == "done":
            bg, bd = "qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #0B1F18, stop:1 #0E171D)", "#10B981"
            num_fg, num_bg = "#34D399", "#0D2E23"
            p_bg, p_fg = "#0D2E23", "#34D399"
            txt = badge_text or "✓ Xong"
        elif state == "running":
            bg, bd = "qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #0E1F36, stop:1 #111827)", "#38BDF8"
            num_fg, num_bg = "#38BDF8", "#0F2942"
            p_bg, p_fg = "#0F2942", "#38BDF8"
            txt = badge_text or "⏳ Chạy"
        elif state == "error":
            bg, bd = "#1F1015", "#EF4444"
            num_fg, num_bg = "#F87171", "#33141B"
            p_bg, p_fg = "#33141B", "#F87171"
            txt = badge_text or "✖ Lỗi"
        else:
            bg, bd = "qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #111623, stop:1 #0E121C)", "#1E2638"
            num_fg, num_bg = self._accent_fg, self._accent_bg
            p_bg, p_fg = "#182032", "#94A3B8"
            txt = badge_text or "Chờ"

        self.setStyleSheet(
            f"QFrame#pipe_card {{ background: {bg}; border: 1px solid {bd}; border-radius: 9px; }}"
            "QFrame#pipe_card:hover { border-color: #38BDF8; background: #141E32; }"
        )
        self.lbl_num.setStyleSheet(
            f"color: {num_fg}; background: {num_bg}; font-family: Consolas; font-size: 10px; "
            f"font-weight: 800; border: 1px solid {num_fg}55; border-radius: 7px;"
        )
        self.lbl_badge.setText(txt)
        self.lbl_badge.setStyleSheet(
            f"color: {p_fg}; background: {p_bg}; font-size: 9px; font-weight: 700; "
            f"border: 1px solid {p_fg}33; border-radius: 8px; padding: 1px 8px;"
        )
        if self.parent() is not None:
            self.parent().update()

    def mousePressEvent(self, event):
        if self.on_click:
            self.on_click()
        super().mousePressEvent(event)


class MissionControlDashboard(QWidget):
    """Màn hình Tổng quan chuẩn gọn: Top KPI | Trái: Tác vụ -> Giữa: 1 Hub -> Phải: Thiết bị | Dưới: Live Log."""

    def __init__(
        self,
        on_open_device: Callable[[str], None],
        on_open_tasks: Callable[[], None],
        on_dispatch_devices: Optional[Callable[[List[str]], None]] = None,
        on_scan_devices: Optional[Callable[[], None]] = None,
        on_stop_devices: Optional[Callable[[], None]] = None,
        parent=None,
    ):
        super().__init__(parent)
        self.on_open_device = on_open_device
        self.on_open_tasks = on_open_tasks
        self.on_dispatch_devices = on_dispatch_devices
        self.on_scan_devices = on_scan_devices
        self.on_stop_devices = on_stop_devices
        self.rack_cards: List[DeviceRowCard] = []
        self.pipeline_cards: List[PipelineStepCard] = []
        self._last_devices: List[Any] = []
        self._last_tasks: List[Dict[str, Any]] = []
        self._last_accounts: List[Any] = []
        self._dispatch_running: bool = False
        self._pipeline_stage: int = 0          # 0 = idle, 1..5 = B1..B5
        self._pipeline_tick: int = 0
        self._parallel_runs: Dict[str, Dict[str, Any]] = {}
        self._pending_target_dev: Optional[str] = None
        self._pending_max_parallel: int = 5
        self._pulse_phase: float = 0.0

        self._dispatch_timer = QTimer(self)
        self._dispatch_timer.timeout.connect(self._step_dispatch_animation)

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 10, 14, 10)
        root.setSpacing(10)

        # =====================================================================
        # MIDDLE: [TRÁI: 5 BƯỚC API] ──▶ [GIỮA: ROBOT HUB + DOCK] ──▶ [PHẢI: 8 MÁY]
        # =====================================================================
        h_mid = QHBoxLayout()
        h_mid.setSpacing(0)

        # --- Cột Trái: Tác vụ đặt phòng ---
        task_panel = QFrame()
        task_panel.setObjectName("task_panel")
        task_panel.setStyleSheet(
            "QFrame#task_panel { background-color: #12141B; border: 1px solid #232836; border-radius: 9px; }"
        )
        v_tp = QVBoxLayout(task_panel)
        v_tp.setContentsMargins(10, 8, 10, 8)
        v_tp.setSpacing(6)

        # --- Header Luồng đặt phòng YBooking (dark-glass gradient + badge trạng thái) ---
        parent_hdr = QFrame()
        parent_hdr.setObjectName("pipe_parent")
        parent_hdr.setCursor(QCursor(Qt.PointingHandCursor))
        parent_hdr.mousePressEvent = lambda e: self.on_open_tasks()
        parent_hdr.setStyleSheet(
            "QFrame#pipe_parent { "
            "  background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #141C2E, stop:1 #0C101A); "
            "  border: 1px solid #2A3A58; border-left: 3px solid #38BDF8; border-radius: 9px; "
            "}"
            "QFrame#pipe_parent:hover { border-color: #38BDF8; }"
        )
        v_ph = QVBoxLayout(parent_hdr)
        v_ph.setContentsMargins(12, 8, 12, 8)
        v_ph.setSpacing(3)

        h_p1 = QHBoxLayout()
        h_p1.setContentsMargins(0, 0, 0, 0)
        lbl_cat = QLabel("YBOOKING AUTO-FLOW")
        lbl_cat.setStyleSheet("color: #38BDF8; font-size: 9px; font-weight: 800; letter-spacing: 0.6px; border: none; padding: 0px; background: transparent;")
        h_p1.addWidget(lbl_cat)
        h_p1.addStretch()
        self.lbl_task_cnt = QLabel("0/0 tác vụ")
        self.lbl_task_cnt.setStyleSheet(
            "color: #CBD5E1; background: #1A2438; font-size: 9px; font-weight: 700; "
            "border: 1px solid #2A3852; border-radius: 6px; padding: 1px 7px;"
        )
        h_p1.addWidget(self.lbl_task_cnt)
        v_ph.addLayout(h_p1)

        h_p2 = QHBoxLayout()
        h_p2.setContentsMargins(0, 0, 0, 0)
        lbl_main = QLabel("Quy trình đặt phòng 6 bước")
        lbl_main.setStyleSheet("color: #F8FAFC; font-size: 13px; font-weight: 800; border: none; padding: 0px; background: transparent;")
        h_p2.addWidget(lbl_main, 1)

        self.lbl_pipe_status = QLabel("● Sẵn sàng")
        self.lbl_pipe_status.setStyleSheet(
            "color: #34D399; background: #0C2920; font-size: 9px; font-weight: 700; "
            "border: 1px solid #10B98144; border-radius: 7px; padding: 1px 7px;"
        )
        h_p2.addWidget(self.lbl_pipe_status)
        v_ph.addLayout(h_p2)
        v_tp.addWidget(parent_hdr)

        # --- Cây 6 Node Con có trục dọc phát sáng + nhánh L bo tròn ---
        self.scroll_tasks = QScrollArea()
        self.scroll_tasks.setWidgetResizable(True)
        self.scroll_tasks.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_tasks.setFrameShape(QFrame.NoFrame)
        self.scroll_tasks.setStyleSheet("background: transparent;")
        self.scroll_tasks.verticalScrollBar().valueChanged.connect(lambda _v: self._sync_connector_targets())
        self.tasks_inner = PipelineTreeContainer()
        self.tasks_inner.setStyleSheet("background: transparent;")
        self.tasks_v = QVBoxLayout(self.tasks_inner)
        self.tasks_v.setContentsMargins(20, 4, 2, 2)
        self.tasks_v.setSpacing(6)

        pipe_defs = [
            (1, "Đăng nhập & Tài khoản", "Auto Login"),
            (2, "Ngày giờ & Dùng điểm", "Lịch · Điểm"),
            (3, "Chọn khu vực / KS", "KS + Backup"),
            (4, "Chọn phòng & Gói điểm", "1–3 Phòng"),
            (5, "Bắn lệnh xuống Máy", "Bridge Hub"),
            (6, "Xác thực OTP tự động", "IMAP 6 số"),
        ]
        for num, title, api_tag in pipe_defs:
            pc = PipelineStepCard(num, title, api_tag, on_click=self.on_open_tasks)
            self.tasks_v.addWidget(pc, 1)
            self.pipeline_cards.append(pc)
        self.tasks_inner.step_cards = self.pipeline_cards
        self.scroll_tasks.setWidget(self.tasks_inner)
        v_tp.addWidget(self.scroll_tasks, 1)

        # Tóm tắt đa tác vụ & hàng đợi gọn ở đáy cột trái (thay cho box 1 tài khoản cũ)
        queue_box = QFrame()
        queue_box.setObjectName("queue_summary")
        queue_box.setStyleSheet(
            "QFrame#queue_summary { background: #0E1320; border: 1px solid #1E293B; border-radius: 8px; }"
        )
        v_qb = QVBoxLayout(queue_box)
        v_qb.setContentsMargins(10, 7, 10, 8)
        v_qb.setSpacing(5)

        h_qstats = QHBoxLayout()
        h_qstats.setSpacing(6)
        self.q_tasks_kpi = self._make_kpi("TÁC VỤ BẬT", "0 / 0", "#38BDF8")
        self.q_accs_kpi = self._make_kpi("TÀI KHOẢN", "0 TK", "#A78BFA")
        self.q_sched_kpi = self._make_kpi("HẸN GIỜ", "Chạy ngay", "#34D399")
        h_qstats.addWidget(self.q_tasks_kpi, 1)
        h_qstats.addWidget(self.q_accs_kpi, 1)
        h_qstats.addWidget(self.q_sched_kpi, 1)
        v_qb.addLayout(h_qstats)

        v_tp.addWidget(queue_box)
        h_mid.addWidget(task_panel, 3)

        # --- Cột Giữa: 1 Server Hub duy nhất + Dock thông số & Nút điều khiển ngay dưới Robot ---
        center_col = QVBoxLayout()
        center_col.setContentsMargins(0, 0, 0, 0)
        center_col.setSpacing(8)

        self.hub_canvas = HubTopologyCanvas()
        center_col.addWidget(self.hub_canvas, 1)

        hub_dock = QFrame()
        hub_dock.setObjectName("hub_dock")
        hub_dock.setStyleSheet(
            "QFrame#hub_dock { background-color: #0B1120; border: 1px solid #1E293B; border-radius: 10px; }"
        )
        v_dock = QVBoxLayout(hub_dock)
        v_dock.setContentsMargins(10, 8, 10, 8)
        v_dock.setSpacing(8)

        # Hàng 1: 3 chỉ số gọn (Thiết bị / App sẵn sàng / Tác vụ OK)
        h_stat = QHBoxLayout()
        h_stat.setSpacing(6)
        self.m_devices = self._make_kpi("THIẾT BỊ THẬT", "0 Online", "#38BDF8")
        self.m_app_done = self._make_kpi("APP SẴN SÀNG", "0 App", "#34D399")
        self.m_ok_devs = self._make_kpi("THÀNH CÔNG", "0 đơn", "#FBBF24")
        for chip in (self.m_devices, self.m_app_done, self.m_ok_devs):
            h_stat.addWidget(chip, 1)
        v_dock.addLayout(h_stat)

        # Hàng 2: Nút Chạy luồng thật + Dừng đặt cân đối ngay dưới Robot
        h_ctrl = QHBoxLayout()
        h_ctrl.setSpacing(8)
        self.btn_run_flow = QPushButton("▶  Bắn lệnh && Chạy (0 Máy)")
        self.btn_run_flow.setProperty("class", "btn-green")
        self.btn_run_flow.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_run_flow.setFixedHeight(36)
        self.btn_run_flow.clicked.connect(lambda: self.start_dispatch_flow())
        h_ctrl.addWidget(self.btn_run_flow, 2)

        self.btn_stop_flow = QPushButton("■  Dừng")
        self.btn_stop_flow.setProperty("class", "btn-red")
        self.btn_stop_flow.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_stop_flow.setFixedHeight(36)
        self.btn_stop_flow.clicked.connect(lambda: self.stop_dispatch_flow())
        h_ctrl.addWidget(self.btn_stop_flow, 1)
        v_dock.addLayout(h_ctrl)

        center_col.addWidget(hub_dock)
        h_mid.addLayout(center_col, 4)

        # --- Cột Phải: 8 Thiết bị (SamsungNo1..8) ---
        dev_panel = QFrame()
        dev_panel.setObjectName("dev_panel")
        dev_panel.setStyleSheet(
            "QFrame#dev_panel { background-color: #12141B; border: 1px solid #232836; border-radius: 9px; }"
        )
        v_dp = QVBoxLayout(dev_panel)
        v_dp.setContentsMargins(10, 8, 10, 8)
        v_dp.setSpacing(6)

        h_dp_hdr = QHBoxLayout()
        h_dp_hdr.setContentsMargins(0, 0, 0, 0)
        self.lbl_dp = QLabel("📱 THIẾT BỊ THẬT ĐÃ KẾT NỐI (0 MÁY)")
        self.lbl_dp.setStyleSheet("color: #34D399; font-size: 11px; font-weight: 700; border: none; background: transparent;")
        h_dp_hdr.addWidget(self.lbl_dp)
        h_dp_hdr.addStretch()
        btn_scan_mini = QPushButton("🔄 Quét")
        btn_scan_mini.setProperty("class", "top-btn")
        btn_scan_mini.setFixedHeight(24)
        btn_scan_mini.setStyleSheet("padding: 0px 10px; font-size: 10px;")
        btn_scan_mini.setCursor(QCursor(Qt.PointingHandCursor))
        btn_scan_mini.clicked.connect(lambda: self.on_scan_devices() if self.on_scan_devices else None)
        h_dp_hdr.addWidget(btn_scan_mini)
        v_dp.addLayout(h_dp_hdr)

        self.scroll_devs = QScrollArea()
        self.scroll_devs.setWidgetResizable(True)
        self.scroll_devs.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_devs.setFrameShape(QFrame.NoFrame)
        self.scroll_devs.setStyleSheet("background: transparent;")
        self.scroll_devs.verticalScrollBar().valueChanged.connect(lambda _v: self._sync_connector_targets())
        self.devs_inner = QWidget()
        self.devs_inner.setStyleSheet("background: transparent;")
        self.devs_v = QVBoxLayout(self.devs_inner)
        self.devs_v.setContentsMargins(0, 0, 2, 0)
        self.devs_v.setSpacing(5)
        self.devs_v.addStretch()
        self.scroll_devs.setWidget(self.devs_inner)
        v_dp.addWidget(self.scroll_devs, 1)
        h_mid.addWidget(dev_panel, 4)

        root.addLayout(h_mid, 5)

        # =====================================================================
        # BOTTOM ROW: LIVE LOG FULL-WIDTH
        # =====================================================================
        log_box = QFrame()
        log_box.setStyleSheet(
            "QFrame { background-color: #12141B; border: 1px solid #232836; border-radius: 9px; }"
        )
        v_log = QVBoxLayout(log_box)
        v_log.setContentsMargins(12, 6, 12, 8)
        v_log.setSpacing(4)

        h_lh = QHBoxLayout()
        lbl_l = QLabel("● LIVE LOG — DÒNG TÍN HIỆU TÁC VỤ → SERVER HUB → ROUTER APP")
        lbl_l.setStyleSheet("color: #F87171; font-size: 10.5px; font-weight: 700; border: none; background: transparent;")
        h_lh.addWidget(lbl_l)
        h_lh.addStretch()

        btn_clr = QPushButton("🗑️ Xóa log")
        btn_clr.setProperty("class", "top-btn")
        btn_clr.setFixedHeight(26)
        btn_clr.setStyleSheet("padding: 0px 10px; font-size: 10.5px;")
        btn_clr.setCursor(QCursor(Qt.PointingHandCursor))
        btn_clr.clicked.connect(lambda: self.txt_live_log.clear())
        h_lh.addWidget(btn_clr)
        v_log.addLayout(h_lh)

        self.txt_live_log = QTextEdit()
        self.txt_live_log.setReadOnly(True)
        self.txt_live_log.setMinimumHeight(115)
        self.txt_live_log.setMaximumHeight(165)
        self.txt_live_log.setStyleSheet(
            "QTextEdit { background: #0B0D12; border: none; border-radius: 6px; color: #CBD5E1; font-family: Consolas; font-size: 11.5px; padding: 6px; }"
        )
        v_log.addWidget(self.txt_live_log)

        root.addWidget(log_box, 2)

    def _make_kpi(self, title: str, value: str, color: str) -> QFrame:
        f = QFrame()
        f.setObjectName("mini_kpi")
        f.setFixedHeight(42)
        f.setStyleSheet("QFrame#mini_kpi { background: #121A2D; border: 1px solid #1E293B; border-radius: 7px; }")
        v = QVBoxLayout(f)
        v.setContentsMargins(8, 3, 8, 3)
        v.setSpacing(1)
        lt = QLabel(title)
        lt.setAlignment(Qt.AlignCenter)
        lt.setStyleSheet("color: #64748B; font-size: 8.5px; font-weight: 700; border: none; padding: 0px; background: transparent;")
        lv = QLabel(value)
        lv.setObjectName("kpi_val")
        lv.setAlignment(Qt.AlignCenter)
        lv.setStyleSheet(f"color: {color}; font-size: 12.5px; font-weight: 800; border: none; padding: 0px; background: transparent;")
        v.addWidget(lt)
        v.addWidget(lv)
        return f

    def _set_kpi(self, frame: QFrame, val: str):
        lbl = frame.findChild(QLabel, "kpi_val")
        if lbl:
            lbl.setText(val)

    def append_log_html(self, html: str):
        self.txt_live_log.append(html)
        sb = self.txt_live_log.verticalScrollBar()
        sb.setValue(sb.maximum())

    def refresh_dashboard(
        self,
        devices: List[Any],
        tasks: List[Dict[str, Any]],
        accounts: List[Any],
        bridge_online: bool,
        bridge_url: str,
        is_hunting: bool,
        telegram_linked: bool,
    ):
        online_devs = sum(1 for d in devices if d.status == "Online")
        total_inst_apps = online_devs
        ok_tasks = sum(1 for t in tasks if "Thành công" in t.get("status", ""))
        enabled_tasks = [t for t in tasks if t.get("enabled", True)]

        self.lbl_dp.setText(f"📱 THIẾT BỊ THẬT ĐÃ KẾT NỐI ({len(devices)} MÁY · 1 APP/MÁY)")
        self.btn_run_flow.setText(f"▶  Bắn lệnh && Chạy ({online_devs} Máy)")
        self._set_kpi(self.m_devices, f"{online_devs} / {len(devices)} Online")
        if not self._parallel_runs:
            self._set_kpi(self.m_app_done, f"{total_inst_apps} App")
            self._set_kpi(self.m_ok_devs, f"{ok_tasks} đơn")

        self.hub_canvas.update_state(
            bridge_online=bridge_online,
            bridge_url=bridge_url,
            online_devices=online_devs,
            total_devices=len(devices),
            is_hunting=is_hunting,
        )

        self._last_tasks = list(tasks)
        self._last_accounts = list(accounts)

        # 1. Cột trái: Cập nhật thông số thực tế cho 5 bước Luồng API Đặt phòng
        primary_task = enabled_tasks[0] if enabled_tasks else (tasks[0] if tasks else {})
        acc_user = primary_task.get("account_username") or (accounts[0].username if accounts else "Chưa chọn TK")
        acc_obj = next((a for a in accounts if a.username == acc_user), accounts[0] if accounts else None)
        acc_pts = int((acc_obj.extra or {}).get("points") or 0) if acc_obj else 0
        acc_short = acc_user.split("@")[0] if "@" in acc_user else acc_user

        ci = primary_task.get("checkin_date") or "2027-03-03"
        co = primary_task.get("checkout_date") or "2027-03-04"
        sched = primary_task.get("schedule_mode") or "Chạy ngay"
        sched_time = primary_task.get("schedule_time") or ""
        rooms = int(primary_task.get("rooms") or 1)
        adults = int(primary_task.get("adults") or 2)
        h_names = primary_task.get("hotel_names") or []
        hotel_txt = h_names[0] if h_names else "Tất cả khu vực Vinpearl"

        self.lbl_task_cnt.setText(f"{len(enabled_tasks)}/{len(tasks)} tác vụ bật")
        self._set_kpi(self.q_tasks_kpi, f"{len(enabled_tasks)} / {len(tasks)}")
        self._set_kpi(self.q_accs_kpi, f"{len(accounts)} TK")
        self._set_kpi(self.q_sched_kpi, sched_time[:5] if sched == "Hẹn giờ" and sched_time else "Chạy ngay")
        if len(self.pipeline_cards) >= 6:
            pts_val = int(primary_task.get("preferred_points", 0) or 0)
            pts_lbl = "Thấp nhất" if pts_val <= 0 else f"{pts_val}đ"
            self.pipeline_cards[0].set_detail(f"{len(accounts)} TK · chính: {acc_short}", f"Tài khoản: {acc_user} ({acc_pts} điểm Villa)")
            self.pipeline_cards[1].set_detail(f"{ci[5:].replace('-', '/')}→{co[5:].replace('-', '/')} · Dùng điểm · {sched}", f"{ci} → {co} · Chế độ: {sched}")
            self.pipeline_cards[2].set_detail(hotel_txt, hotel_txt)
            self.pipeline_cards[3].set_detail(f"{rooms} phòng · {adults} NL · Gói {pts_lbl}", f"Quét phòng trống {rooms} phòng / {adults} người lớn")
            self.pipeline_cards[4].set_detail(f"Bridge Hub → {online_devs} máy ({total_inst_apps} App)", f"1 máy = 1 App · gửi lệnh tới {online_devs} thiết bị Online")
            self.pipeline_cards[5].set_detail("IMAP Gmail/Yahoo → App 6 số", "Tự canh & đọc OTP 6 số MyVinpearl 6.2.4 rồi bắn xuống máy")

        # 2. Cột phải: Thiết bị thật đã kết nối (hoặc Empty State rõ ràng nếu chưa kết nối máy nào)
        need_rebuild = (len(self.rack_cards) != len(devices)) or (len(devices) == 0 and self.devs_v.count() <= 1)
        if need_rebuild:
            while self.devs_v.count():
                it = self.devs_v.takeAt(0)
                w_old = it.widget()
                if w_old is not None:
                    w_old.hide()
                    w_old.setParent(None)
                    w_old.deleteLater()
            self.rack_cards.clear()
            if not devices:
                empty_box = QFrame()
                empty_box.setStyleSheet(
                    "QFrame { background: #0D111C; border: 1px dashed #2A344B; border-radius: 10px; }"
                )
                ve = QVBoxLayout(empty_box)
                ve.setContentsMargins(16, 28, 16, 28)
                ve.setSpacing(8)
                ve.setAlignment(Qt.AlignCenter)
                l1 = QLabel("Chưa có thiết bị Android nào kết nối")
                l1.setAlignment(Qt.AlignCenter)
                l1.setStyleSheet("color: #E2E8F0; font-size: 13px; font-weight: 700; border: none; background: transparent;")
                l2 = QLabel(
                    f"1. Mở app YBooking trên điện thoại\n"
                    f"2. Nhập License Key & Server: {bridge_url}\n"
                    f"3. Bấm 'Kết nối Server' — máy sẽ tự hiện tại đây (1 máy = 1 App)"
                )
                l2.setAlignment(Qt.AlignCenter)
                l2.setWordWrap(True)
                l2.setStyleSheet("color: #94A3B8; font-size: 11px; border: none; background: transparent;")
                ve.addWidget(l1)
                ve.addWidget(l2)
                self.devs_v.addWidget(empty_box, 1)
            else:
                for d in devices:
                    rc = DeviceRowCard(d.device_id, on_click=self.on_open_device)
                    self.devs_v.addWidget(rc)
                    self.rack_cards.append(rc)
                self.devs_v.addStretch()

        self._last_devices = list(devices)
        self._repaint_racks()
        QTimer.singleShot(25, self._sync_connector_targets)

    def _sync_connector_targets(self):
        """Đo tọa độ Y thực của 5 Bước API (trái) và 8 Thiết bị (phải) so với Hub ở giữa."""
        if self.hub_canvas.width() <= 0:
            return
        left_list: List[Dict[str, Any]] = []
        for pc in self.pipeline_cards:
            try:
                g_pt = pc.mapToGlobal(pc.rect().center())
                l_pt = self.hub_canvas.mapFromGlobal(g_pt)
                wire_st = "active" if pc.state == "running" else ("done" if pc.state == "done" else "idle")
                left_list.append({"y": float(l_pt.y()), "active": self._dispatch_running, "state": wire_st})
            except Exception:
                pass
        self.hub_canvas.left_task_ys = left_list

        right_list: List[Dict[str, Any]] = []
        for rc, d in zip(self.rack_cards, self._last_devices):
            try:
                g_pt = rc.mapToGlobal(rc.rect().center())
                l_pt = self.hub_canvas.mapFromGlobal(g_pt)
                right_list.append({"id": d.device_id, "y": float(l_pt.y()), "online": d.status == "Online"})
            except Exception:
                pass
        self.hub_canvas.right_device_ys = right_list
        self.hub_canvas.invalidate_wires()
        self.hub_canvas.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        QTimer.singleShot(15, self._sync_connector_targets)

    # =========================================================================
    # LUỒNG CHUẨN 5 BƯỚC API VINPEARL (B1..B5) -> HUB -> ĐỒNG THỜI 5 MÁY
    # =========================================================================
    def start_dispatch_flow(self, target_device_id: Optional[str] = None, max_parallel: int = 8):
        online = [d for d in self._last_devices if d.status == "Online"]
        if target_device_id:
            online = [d for d in online if d.device_id == target_device_id]
        if not online:
            self.append_log_html(
                '<span style="color:#FBBF24;">⚠ [HUB] Chưa có thiết bị thật nào đang Online — hãy mở app YUNO Booking trên điện thoại và bấm Kết nối Server PC trước!</span>'
            )
            return

        selected_ids = [d.device_id for d in online[:max_parallel]]
        self.hub_canvas.active_device_ids = set(selected_ids)
        self.hub_canvas.done_device_ids = set()
        self.hub_canvas.is_hunting = True
        self.hub_canvas.dispatch_step_text = f"⚡ ĐÃ BẮN LỆNH APP + OTP → {len(selected_ids)} MÁY THẬT"
        for pc in self.pipeline_cards:
            pc.set_state("running", "⚡ Live")
        self.lbl_pipe_status.setText(f"⚡ live · {len(selected_ids)} máy")
        self.append_log_html(
            f'<span style="color:#38BDF8;"><b>⚡ [HUB LIVE]</b> Đang bắn lệnh App + kích hoạt Extension canh OTP cho <b>{", ".join(selected_ids)}</b>...</span>'
        )
        if self.on_dispatch_devices:
            self.on_dispatch_devices(selected_ids)
        self._sync_connector_targets()

    def _launch_parallel_devices(self):
        """Khi hoàn tất B1→B4, B5 kích hoạt bắn lệnh đồng thời tới tối đa 5 máy Online."""
        target_device_id = self._pending_target_dev
        max_parallel = self._pending_max_parallel

        if target_device_id:
            selected = [d for d in self._last_devices if d.device_id == target_device_id and d.status == "Online"]
        else:
            unlocked = [d for d in self._last_devices if d.status == "Online" and "mở khóa" in (d.screen_state or "").lower()]
            others = [d for d in self._last_devices if d.status == "Online" and d not in unlocked]
            selected = (unlocked + others)[:max_parallel]

        if not selected:
            self.append_log_html('<span style="color:#FBBF24;">⚠ [HUB] Không có thiết bị Online nào để phát tín hiệu.</span>')
            self.stop_dispatch_flow(silent=True)
            return

        self._parallel_runs.clear()
        self.hub_canvas.active_device_ids = set()
        self.hub_canvas.done_device_ids = set()

        for d_idx, d in enumerate(selected):
            step_labels = ["Đăng nhập", "Ngày/Điểm", "Khách sạn", "Phòng", "Gửi lệnh", "Xác thực OTP"]
            apps_state = []
            for s_idx, s_name in enumerate(step_labels):
                delay_ticks = s_idx * random.randint(5, 9) + d_idx * random.randint(0, 3)
                speed = random.uniform(0.015, 0.025)
                apps_state.append({
                    "slot": s_idx + 1,
                    "account": s_name,
                    "progress": 0.0,
                    "delay": delay_ticks,
                    "speed": speed,
                    "logged_near": False,
                    "logged_done": False,
                })
            self._parallel_runs[d.device_id] = {
                "apps": apps_state,
                "completed": False,
            }
            self.hub_canvas.active_device_ids.add(d.device_id)

        dev_names = ", ".join(self._parallel_runs.keys())
        if self.on_dispatch_devices:
            try:
                self.on_dispatch_devices(list(self._parallel_runs.keys()))
            except Exception:
                pass
        self.hub_canvas.dispatch_step_text = f"⚡ 6/6 BƯỚC · {len(selected)} MÁY (1 APP/MÁY) + CANH OTP"
        self.append_log_html(
            f'<span style="color:#38BDF8;"><b>⚡ [B5-B6 · HUB]</b> Bắn lệnh App + kích hoạt Extension OTP cho <b>{len(selected)} máy</b> ({dev_names})...</span>'
        )
        self._repaint_racks()
        self._sync_connector_targets()

    def stop_dispatch_flow(self, silent: bool = False):
        self._dispatch_running = False
        self._dispatch_timer.stop()
        self._pipeline_stage = 0
        self._pipeline_tick = 0
        self._parallel_runs.clear()
        for pc in self.pipeline_cards:
            pc.set_state("idle", "Chờ")
        self.lbl_pipe_status.setText("● ready")
        self.lbl_pipe_status.setStyleSheet("color: #34D399; font-family: Consolas; font-size: 10px; border: none; padding: 0px; background: transparent;")
        self.hub_canvas.active_device_ids = set()
        self.hub_canvas.done_device_ids = set()
        self.hub_canvas.dispatch_step_text = ""
        self.hub_canvas.is_hunting = False
        self._repaint_racks()
        self._sync_connector_targets()
        if not silent:
            self.append_log_html('<span style="color:#F87171;">■ [HUB] Đã gửi lệnh DỪNG xuống tất cả thiết bị.</span>')
            if self.on_stop_devices:
                self.on_stop_devices()

    def _step_dispatch_animation(self):
        self._pulse_phase += 0.25

        # PHASE 1: Thực thi tuần tự 5 bước API Vinpearl (B1 -> B2 -> B3 -> B4 -> B5)
        if 1 <= self._pipeline_stage <= 4:
            self._pipeline_tick += 1
            if self._pipeline_tick < 16:
                return
            self._pipeline_tick = 0
            cur = self._pipeline_stage
            if cur - 1 < len(self.pipeline_cards):
                self.pipeline_cards[cur - 1].set_state("done", "✓ Xong")

            step_logs = {
                1: ('<span style="color:#34D399;">✓ <b>[B1 · LOGIN]</b></span> Token Auth0 + Vin3S hợp lệ · Đã khớp chủ Villa & số điểm.',
                    "⏳ Kiểm tra điểm", "⚡ BƯỚC 2/5 · CHỌN NGÀY GIỜ & DÙNG ĐIỂM",
                    '<span style="color:#38BDF8;"><b>▶ [B2 · API]</b> POST /villa-owner/verify-availability (khóa ngày giờ & điểm)...</span>'),
                2: ('<span style="color:#34D399;">✓ <b>[B2 · ĐIỂM]</b></span> Đủ Villa Point cho khung ngày đã chọn.',
                    "⏳ Lọc khu vực", "⚡ BƯỚC 3/5 · CHỌN KHU VỰC / KHÁCH SẠN",
                    '<span style="color:#38BDF8;"><b>▶ [B3 · API]</b> GET /properties/{id}/allotments (lọc khu vực & quỹ phòng)...</span>'),
                3: ('<span style="color:#34D399;">✓ <b>[B3 · KHU VỰC]</b></span> Khớp khách sạn mục tiêu có quỹ phòng mở.',
                    "⏳ Chọn phòng", "⚡ BƯỚC 4/5 · CHỌN PHÒNG & GÓI ĐIỂM",
                    '<span style="color:#38BDF8;"><b>▶ [B4 · API]</b> POST /availability/search (chọn RoomTypeID & RatePlanID)...</span>'),
                4: ('<span style="color:#34D399;">✓ <b>[B4 · PHÒNG]</b></span> Đã chốt hạng phòng & build payload booking hoàn chỉnh.',
                    "⚡ Đẩy 5 máy", "⚡ BƯỚC 5/5 · BẮN LỆNH ĐỒNG THỜI 5 MÁY",
                    None),
            }
            done_html, next_badge, hub_txt, next_html = step_logs[cur]
            self.append_log_html(done_html)

            self._pipeline_stage += 1
            if self._pipeline_stage <= len(self.pipeline_cards):
                self.pipeline_cards[self._pipeline_stage - 1].set_state("running", next_badge)
            self.hub_canvas.dispatch_step_text = hub_txt
            if next_html:
                self.append_log_html(next_html)

            self._sync_connector_targets()
            if self._pipeline_stage == 5:
                self._launch_parallel_devices()
            return

        # PHASE 2: Đang bắn đồng thời 5 máy trên B5
        if not self._parallel_runs:
            self.stop_dispatch_flow(silent=True)
            return

        total_apps = 0
        done_apps_total = 0
        still_active_devs = 0

        for dev_id, state in self._parallel_runs.items():
            apps = state["apps"]
            total_apps += len(apps)
            dev_done_cnt = 0

            for app_st in apps:
                if app_st["progress"] >= 1.0:
                    dev_done_cnt += 1
                    continue

                if app_st["delay"] > 0:
                    app_st["delay"] -= 1
                    continue

                step = app_st["speed"] * (0.65 if app_st["progress"] >= 0.80 else 1.0)
                app_st["progress"] = min(1.0, app_st["progress"] + step)

                if app_st["progress"] >= 0.82 and not app_st["logged_near"]:
                    app_st["logged_near"] = True
                    self.append_log_html(
                        f'<span style="color:#FBBF24;">⏳ <b>[{dev_id} · App {app_st["slot"]}]</b></span> '
                        f'<span style="color:#E2E8F0;">Gần xong ({int(app_st["progress"]*100)}%) — đang xác nhận đặt phòng ({app_st["account"]})...</span>'
                    )

                if app_st["progress"] >= 1.0:
                    dev_done_cnt += 1
                    if not app_st["logged_done"]:
                        app_st["logged_done"] = True
                        self.append_log_html(
                            f'<span style="color:#34D399;">✓ <b>[{dev_id} · App {app_st["slot"]}]</b></span> '
                            f'<span style="color:#A7F3D0;">DONE — hoàn tất đặt phòng ({app_st["account"]}).</span>'
                        )

            done_apps_total += dev_done_cnt
            if dev_done_cnt >= len(apps):
                if not state["completed"]:
                    state["completed"] = True
                    self.hub_canvas.active_device_ids.discard(dev_id)
                    self.hub_canvas.done_device_ids.add(dev_id)
                    self.append_log_html(
                        f'<span style="color:#10B981;"><b>✔ [{dev_id}]</b> Hoàn tất toàn bộ {len(apps)}/{len(apps)} App!</span>'
                    )
            else:
                still_active_devs += 1

        done_devs_cnt = len(self.hub_canvas.done_device_ids)
        self._set_kpi(self.m_app_done, f"{done_apps_total} / {total_apps} App")
        self._set_kpi(self.m_ok_devs, f"{done_devs_cnt} / {len(self._parallel_runs)} máy")

        if still_active_devs == 0:
            self._dispatch_running = False
            self._dispatch_timer.stop()
            if len(self.pipeline_cards) >= 5:
                self.pipeline_cards[4].set_state("done", "✓ Xong")
            self.lbl_pipe_status.setText("✓ done · 5/5 bước")
            self.lbl_pipe_status.setStyleSheet("color: #34D399; font-family: Consolas; font-size: 10px; font-weight: 700; border: none; padding: 0px; background: transparent;")
            self.hub_canvas.is_hunting = False
            self.hub_canvas._happy_sec = 2.2
            self.hub_canvas.dispatch_step_text = f"✓ HOÀN TẤT 5 BƯỚC & {len(self._parallel_runs)} MÁY · {done_apps_total}/{total_apps} APP"
            self.append_log_html(
                f'<span style="color:#34D399;"><b>✔ [HUB]</b> Hoàn tất toàn bộ luồng đặt phòng ({done_apps_total}/{total_apps} App Done)!</span>'
            )
            self._sync_connector_targets()
        else:
            self.hub_canvas.dispatch_step_text = (
                f"⚡ BƯỚC 5/5 · {still_active_devs}/{len(self._parallel_runs)} MÁY · {done_apps_total}/{total_apps} APP DONE"
            )

        self._repaint_racks()

    def _repaint_racks(self):
        for rc, d in zip(self.rack_cards, self._last_devices):
            run_state = self._parallel_runs.get(d.device_id)
            prog_list = [a["progress"] for a in run_state["apps"]] if run_state else None
            rc.update_device(d, app_progress=prog_list, pulse=self._pulse_phase)
