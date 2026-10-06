import tkinter as tk
import customtkinter as ctk
from typing import Optional, Callable
from ui.theme import (
    COLOR_PRIMARY_BLUE,
    COLOR_PRIMARY_BLUE_HOVER,
    COLOR_TEXT_MAIN,
    COLOR_TEXT_MUTED,
    FONT_FAMILY
)


def hex_to_rgb(hex_color: str):
    hex_clean = hex_color.lstrip("#")
    if len(hex_clean) == 6:
        return tuple(int(hex_clean[i:i+2], 16) for i in (0, 2, 4))
    elif len(hex_clean) == 3:
        return tuple(int(hex_clean[i]*2, 16) for i in range(3))
    return (59, 130, 246)


def rgb_to_hex(rgb_tuple):
    return f"#{int(rgb_tuple[0]):02x}{int(rgb_tuple[1]):02x}{int(rgb_tuple[2]):02x}"


def interpolate_color(color_a: str, color_b: str, t: float) -> str:
    """Nội suy màu mượt mà giữa hai mã màu HEX."""
    rgb_a = hex_to_rgb(color_a)
    rgb_b = hex_to_rgb(color_b)
    r = rgb_a[0] + (rgb_b[0] - rgb_a[0]) * t
    g = rgb_a[1] + (rgb_b[1] - rgb_a[1]) * t
    b = rgb_a[2] + (rgb_b[2] - rgb_a[2]) * t
    return rgb_to_hex((r, g, b))


class AnimatedCheckBox(ctk.CTkFrame):
    """
    Checkbox tùy biến cao cấp với hiệu ứng hoạt họa (Micro-Animation) mượt mà:
    - Hiệu ứng bung nở nảy nhẹ (Spring / Scale Bounce) khi tích chọn
    - Hiệu ứng vẽ nét tích dấu kiểm (Checkmark Stroke Animation)
    - Hiệu ứng chuyển màu nền (Color Fade Transition)
    - Hiệu ứng Hover đổi màu viền nhạy bén
    """

    def __init__(
        self,
        master,
        text: str = "",
        variable: Optional[tk.BooleanVar] = None,
        command: Optional[Callable[[], None]] = None,
        size: int = 18,
        font=None,
        text_color: str = COLOR_TEXT_MAIN,
        fg_color: str = COLOR_PRIMARY_BLUE,
        hover_color: str = COLOR_PRIMARY_BLUE_HOVER,
        border_color: str = "#cbd5e1",
        border_hover_color: str = "#3b82f6",
        bg_color: str = "transparent",
        checkbox_bg: str = "#ffffff",
        **kwargs
    ):
        super().__init__(master, fg_color=bg_color, **kwargs)

        self.size = size
        self.text_str = text
        self.command = command
        self.variable = variable if variable is not None else tk.BooleanVar(value=False)

        self.fg_color = fg_color
        self.hover_color = hover_color
        self.border_color = border_color
        self.border_hover_color = border_hover_color
        self.checkbox_bg = checkbox_bg
        self.text_color = text_color
        self.font = font or (FONT_FAMILY, 11)

        # Trạng thái hoạt họa
        self._anim_progress = 1.0 if self.variable.get() else 0.0
        self._is_hovered = False
        self._animating = False

        # 1. Canvas vẽ hộp kiểm Checkbox
        self.canvas = tk.Canvas(
            self,
            width=self.size + 4,
            height=self.size + 4,
            bg=self._get_canvas_bg(),
            highlightthickness=0,
            cursor="hand2"
        )
        self.canvas.pack(side="left", padx=(2, 6), pady=2)

        # 2. Nhãn chữ bên cạnh
        if self.text_str:
            self.lbl = ctk.CTkLabel(
                self,
                text=self.text_str,
                font=self.font,
                text_color=self.text_color,
                cursor="hand2"
            )
            self.lbl.pack(side="left", fill="both", expand=True)
            self.lbl.bind("<Button-1>", self._on_clicked)
            self.lbl.bind("<Enter>", self._on_enter)
            self.lbl.bind("<Leave>", self._on_leave)

        # Gắn sự kiện cho Canvas
        self.canvas.bind("<Button-1>", self._on_clicked)
        self.canvas.bind("<Enter>", self._on_enter)
        self.canvas.bind("<Leave>", self._on_leave)

        # Lắng nghe thay đổi biến BooleanVar bên ngoài
        self.variable.trace_add("write", self._on_var_changed)

        self._redraw_box()

    def _get_canvas_bg(self) -> str:
        """Lấy màu nền tự nhiên từ parent frame theo Appearance Mode hiện tại."""
        try:
            cur_fg = self._apply_appearance_mode(self.cget("fg_color"))
            if cur_fg and cur_fg != "transparent":
                return cur_fg
        except Exception:
            pass

        try:
            p_fg = self._apply_appearance_mode(self.master.cget("fg_color"))
            if p_fg and p_fg != "transparent":
                return p_fg
        except Exception:
            pass

        return "#ffffff" if ctk.get_appearance_mode() == "Light" else "#1e293b"

    def _on_enter(self, event=None):
        self._is_hovered = True
        self._redraw_box()

    def _on_leave(self, event=None):
        self._is_hovered = False
        self._redraw_box()

    def _on_clicked(self, event=None):
        new_val = not self.variable.get()
        self.variable.set(new_val)
        if self.command:
            self.command()

    def _on_var_changed(self, *args):
        target = 1.0 if self.variable.get() else 0.0
        self._animate_to(target)

    def _animate_to(self, target: float):
        """Khởi chạy chuỗi hoạt họa chuyển đổi mượt mà (60fps)."""
        step = 0.22 if target == 1.0 else -0.25

        def _step():
            if abs(self._anim_progress - target) < 0.08:
                self._anim_progress = target
                self._redraw_box()
                self._animating = False
                return

            self._anim_progress += step
            self._anim_progress = max(0.0, min(1.0, self._anim_progress))
            self._redraw_box()
            self.after(16, _step)

        if not self._animating:
            self._animating = True
            _step()

    def _redraw_box(self):
        """Vẽ hộp checkbox với bo góc, màu nền nội suy và nét vẽ dấu kiểm động."""
        self.canvas.delete("all")
        w = self.size + 4
        h = self.size + 4
        cx = w / 2
        cy = h / 2

        t = self._anim_progress  # 0.0 (Unchecked) -> 1.0 (Checked)
        r = self.size / 2

        # 1. Tính toán màu sắc
        if t > 0:
            cur_fill = interpolate_color(self.checkbox_bg, self.hover_color if self._is_hovered else self.fg_color, t)
            cur_border = interpolate_color(self.border_hover_color if self._is_hovered else self.border_color, self.fg_color, t)
        else:
            cur_fill = self.checkbox_bg
            cur_border = self.border_hover_color if self._is_hovered else self.border_color

        # 2. Hiệu ứng Scale Bounce khi đang bật (phình nhẹ 1.08 rồi về 1.0)
        scale = 1.0
        if 0.1 < t < 0.9:
            scale = 1.0 + 0.12 * (1.0 - abs(t - 0.5) * 2)

        box_r = (r - 1) * scale
        x1 = cx - box_r
        y1 = cy - box_r
        x2 = cx + box_r
        y2 = cy + box_r

        # 3. Vẽ hình hộp bo góc (Rounded Rectangle)
        corner = 4 * scale
        points = [
            x1 + corner, y1,
            x2 - corner, y1,
            x2, y1 + corner,
            x2, y2 - corner,
            x2 - corner, y2,
            x1 + corner, y2,
            x1, y2 - corner,
            x1, y1 + corner
        ]
        self.canvas.create_polygon(
            points,
            smooth=True,
            fill=cur_fill,
            outline=cur_border,
            width=1.5 if (self._is_hovered or t > 0) else 1.2
        )

        # 4. Vẽ dấu kiểm hoạt họa (Animated Checkmark Stroke)
        if t > 0.05:
            # Tọa độ 3 điểm tạo thành dấu kiểm ✓
            p1 = (cx - r * 0.45, cy - r * 0.02)
            p2 = (cx - r * 0.12, cy + r * 0.35)
            p3 = (cx + r * 0.48, cy - r * 0.42)

            check_width = max(1.5, 2.0 * scale)

            if t <= 0.5:
                # Giai đoạn 1: Nét ngắn từ p1 đến p2
                sub_t = t / 0.5
                curr_p2 = (p1[0] + (p2[0] - p1[0]) * sub_t, p1[1] + (p2[1] - p1[1]) * sub_t)
                self.canvas.create_line(p1[0], p1[1], curr_p2[0], curr_p2[1], fill="#ffffff", width=check_width, capstyle="round", joinstyle="round")
            else:
                # Giai đoạn 2: Nét ngắn trọn vẹn + nét dài từ p2 đến p3
                sub_t = (t - 0.5) / 0.5
                curr_p3 = (p2[0] + (p3[0] - p2[0]) * sub_t, p2[1] + (p3[1] - p2[1]) * sub_t)
                self.canvas.create_line(p1[0], p1[1], p2[0], p2[1], fill="#ffffff", width=check_width, capstyle="round", joinstyle="round")
                self.canvas.create_line(p2[0], p2[1], curr_p3[0], curr_p3[1], fill="#ffffff", width=check_width, capstyle="round", joinstyle="round")

    def get(self) -> bool:
        return self.variable.get()

    def set(self, val: bool):
        self.variable.set(val)

    def select(self):
        self.variable.set(True)

    def deselect(self):
        self.variable.set(False)

    def toggle(self):
        self.variable.set(not self.variable.get())
