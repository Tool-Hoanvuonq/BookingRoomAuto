import tkinter as tk
import customtkinter as ctk
from typing import Callable, Optional, Dict, List
from ui.theme import (
    COLOR_SIDEBAR_BG,
    COLOR_SIDEBAR_BORDER,
    COLOR_TEXT_MAIN,
    COLOR_TEXT_MUTED,
    COLOR_PRIMARY_BLUE,
    COLOR_PRIMARY_BLUE_HOVER,
    FONT_FAMILY
)


class SidebarItem:
    def __init__(self, key: str, label: str, icon: str):
        self.key = key
        self.label = label
        self.icon = icon


class SidebarNav(ctk.CTkFrame):
    """
    Thanh điều hướng Sidebar phong cách Hiện đại.
    Hỗ trợ hiệu ứng Animation trượt mềm mại (Smooth Sliding Indicator) khi chuyển tab.
    Đồng bộ 100% theo chế độ Light Mode / Dark Mode toàn hệ thống.
    """

    MENU_ITEMS: List[SidebarItem] = [
        SidebarItem("booking", "Đặt phòng", "📅"),
        SidebarItem("template", "Mẫu template", "📁"),
        SidebarItem("history", "Lịch sử", "🕒"),
        SidebarItem("account", "Tài khoản", "👤"),
    ]

    ITEM_HEIGHT = 42
    ITEM_GAP = 6
    STEP_SIZE = 48  # ITEM_HEIGHT + ITEM_GAP

    def __init__(
        self,
        master,
        active_tab: str = "booking",
        on_tab_change: Optional[Callable[[str], None]] = None,
        width: int = 190,
        **kwargs
    ):
        super().__init__(
            master,
            width=width,
            fg_color=COLOR_SIDEBAR_BG,
            border_color=COLOR_SIDEBAR_BORDER,
            border_width=1,
            corner_radius=0,
            **kwargs
        )
        self.active_tab = active_tab
        self.on_tab_change = on_tab_change
        self.buttons: Dict[str, ctk.CTkButton] = {}
        self.item_indices = {item.key: idx for idx, item in enumerate(self.MENU_ITEMS)}

        # Animation states
        init_idx = self.item_indices.get(active_tab, 0)
        self._current_y = float(init_idx * self.STEP_SIZE)
        self._target_y = float(init_idx * self.STEP_SIZE)
        self._anim_job = None

        self.pack_propagate(False)
        self._build_sidebar()

    def _build_sidebar(self):
        # 1. Header Logo
        header_f = ctk.CTkFrame(self, fg_color="transparent", height=60)
        header_f.pack(fill="x", padx=14, pady=(16, 12))
        header_f.pack_propagate(False)

        logo_box = ctk.CTkFrame(header_f, fg_color="transparent")
        logo_box.pack(side="left")
        ctk.CTkLabel(logo_box, text="⚡", font=(FONT_FAMILY, 20), text_color=COLOR_PRIMARY_BLUE).pack(side="left", padx=(0, 6))
        ctk.CTkLabel(logo_box, text="AUTO HOTEL", font=(FONT_FAMILY, 14, "bold"), text_color=COLOR_TEXT_MAIN).pack(side="left")

        # Đường phân cách
        sep = ctk.CTkFrame(self, height=1, fg_color=COLOR_SIDEBAR_BORDER)
        sep.pack(fill="x", padx=12, pady=(0, 10))

        # 2. Danh sách các nút Tab Menu kèm Thẻ trượt Animation
        self.menu_container = ctk.CTkFrame(self, fg_color="transparent")
        self.menu_container.pack(fill="both", expand=True, padx=10, pady=4)

        # Thẻ trượt sáng màu nền Active (Sliding Pill Indicator)
        self.sliding_indicator = ctk.CTkFrame(
            self.menu_container,
            fg_color=COLOR_PRIMARY_BLUE,
            corner_radius=12,
            height=self.ITEM_HEIGHT
        )
        self.sliding_indicator.place(x=0, y=int(self._current_y), relwidth=1.0)

        # Các nút bấm nằm trong suốt nổi lên trên Indicator
        for idx, item in enumerate(self.MENU_ITEMS):
            is_active = (item.key == self.active_tab)
            btn = ctk.CTkButton(
                self.menu_container,
                text=f"  {item.icon}   {item.label}",
                font=(FONT_FAMILY, 12, "bold" if is_active else "normal"),
                anchor="w",
                height=self.ITEM_HEIGHT,
                corner_radius=12,
                fg_color="transparent",
                hover_color=("#e0e7ff", "#1e293b"),
                text_color="#ffffff" if is_active else COLOR_TEXT_MUTED,
                command=lambda k=item.key: self.set_active_tab(k)
            )
            btn.place(x=0, y=int(idx * self.STEP_SIZE), relwidth=1.0)
            self.buttons[item.key] = btn

        # 3. Footer bên dưới: Trạng thái kết nối
        footer_f = ctk.CTkFrame(self, fg_color=("#f8fafc", "#1e293b"), border_color=COLOR_SIDEBAR_BORDER, border_width=1, corner_radius=10, height=48)
        footer_f.pack(fill="x", side="bottom", padx=10, pady=12)
        footer_f.pack_propagate(False)

        status_dot = ctk.CTkLabel(footer_f, text="●", font=(FONT_FAMILY, 10), text_color="#22c55e")
        status_dot.pack(side="left", padx=(10, 4))
        status_lbl = ctk.CTkLabel(footer_f, text="CloudHMS Online", font=(FONT_FAMILY, 10, "bold"), text_color=COLOR_TEXT_MAIN)
        status_lbl.pack(side="left")

    def set_active_tab(self, tab_key: str):
        if tab_key not in self.item_indices:
            return

        if tab_key == self.active_tab:
            return

        old_tab = self.active_tab
        self.active_tab = tab_key

        # Cập nhật chữ của tab cũ và tab mới
        if old_tab in self.buttons:
            self.buttons[old_tab].configure(
                text_color=COLOR_TEXT_MUTED,
                font=(FONT_FAMILY, 12, "normal")
            )
        if self.active_tab in self.buttons:
            self.buttons[self.active_tab].configure(
                text_color="#ffffff",
                font=(FONT_FAMILY, 12, "bold")
            )

        # Tính toán vị trí Y mục tiêu và kích hoạt chuỗi Animation trượt mượt mà
        target_idx = self.item_indices[self.active_tab]
        self._target_y = float(target_idx * self.STEP_SIZE)
        self._start_slide_animation()

        if self.on_tab_change:
            self.on_tab_change(tab_key)

    def _start_slide_animation(self):
        if self._anim_job:
            self.after_cancel(self._anim_job)
        self._step_animation()

    def _step_animation(self):
        diff = self._target_y - self._current_y
        if abs(diff) < 0.6:
            self._current_y = self._target_y
            self.sliding_indicator.place_configure(y=int(round(self._current_y)))
            self._anim_job = None
            return

        # Ease-out lerp interpolation (mượt mà 60 FPS)
        self._current_y += diff * 0.36
        self.sliding_indicator.place_configure(y=int(round(self._current_y)))
        self._anim_job = self.after(16, self._step_animation)
