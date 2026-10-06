from PIL import Image
import os
from pathlib import Path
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
    Thanh điều hướng Sidebar phong cách Hiện đại & Chuẩn tương phản cao.
    Tích hợp Logo chính thức hoanvuonq.png và trạng thái Active sắc nét, rõ ràng 100%.
    """

    MENU_ITEMS: List[SidebarItem] = [
        SidebarItem("booking", "Đặt phòng", "📅"),
        SidebarItem("template", "Mẫu template", "📁"),
        SidebarItem("history", "Lịch sử", "🕒"),
        SidebarItem("account", "Tài khoản", "👤"),
        SidebarItem("device", "Thiết bị", "📱"),
    ]

    ITEM_HEIGHT = 44

    def __init__(
        self,
        master,
        active_tab: str = "booking",
        on_tab_change: Optional[Callable[[str], None]] = None,
        width: int = 210,
        **kwargs
    ):
        super().__init__(
            master,
            width=width,
            fg_color="#ffffff",
            border_color="#e2e8f0",
            border_width=1,
            corner_radius=0,
            **kwargs
        )
        self.active_tab = active_tab
        self.on_tab_change = on_tab_change
        self.buttons: Dict[str, ctk.CTkButton] = {}

        self.pack_propagate(False)
        self._build_sidebar()

    def _build_sidebar(self):
        # 1. Header Logo chính thức Hoàn Vương (Chỉ hiển thị Logo nổi bật, không trùng lặp chữ)
        header_f = ctk.CTkFrame(self, fg_color="transparent")
        header_f.pack(fill="x", padx=14, pady=(14, 10))

        logo_path = Path(__file__).resolve().parent.parent.parent / "hoanvuonq.png"
        if not logo_path.exists():
            logo_path = Path("hoanvuonq.png")

        if logo_path.exists():
            try:
                pil_img = Image.open(logo_path).resize((68, 68), Image.Resampling.LANCZOS)
                self.logo_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(68, 68))
                ctk.CTkLabel(header_f, image=self.logo_img, text="").pack(anchor="center")
            except Exception:
                ctk.CTkLabel(header_f, text="⚡", font=(FONT_FAMILY, 28), text_color=COLOR_PRIMARY_BLUE).pack(anchor="center")
        else:
            ctk.CTkLabel(header_f, text="⚡", font=(FONT_FAMILY, 28), text_color=COLOR_PRIMARY_BLUE).pack(anchor="center")

        # Đường phân cách
        sep = ctk.CTkFrame(self, height=1, fg_color="#f1f5f9")
        sep.pack(fill="x", padx=14, pady=(10, 12))

        # 2. Danh sách các nút Tab Menu
        self.menu_container = ctk.CTkFrame(self, fg_color="transparent")
        self.menu_container.pack(fill="both", expand=True, padx=12, pady=0)

        for item in self.MENU_ITEMS:
            is_active = (item.key == self.active_tab)
            btn = ctk.CTkButton(
                self.menu_container,
                text=f"  {item.icon}   {item.label}",
                font=(FONT_FAMILY, 12, "bold" if is_active else "normal"),
                anchor="w",
                height=self.ITEM_HEIGHT,
                corner_radius=10,
                fg_color=COLOR_PRIMARY_BLUE if is_active else "transparent",
                hover_color=COLOR_PRIMARY_BLUE_HOVER if is_active else "#f1f5f9",
                text_color="#ffffff" if is_active else "#334155",
                command=lambda k=item.key: self.set_active_tab(k)
            )
            btn.pack(fill="x", pady=3)
            self.buttons[item.key] = btn

        # 3. Footer bên dưới: Trạng thái hệ thống
        footer_f = ctk.CTkFrame(self, fg_color="#f8fafc", border_color="#e2e8f0", border_width=1, corner_radius=10, height=44)
        footer_f.pack(fill="x", side="bottom", padx=12, pady=14)
        footer_f.pack_propagate(False)

        status_dot = ctk.CTkLabel(footer_f, text="●", font=(FONT_FAMILY, 11), text_color="#16a34a")
        status_dot.pack(side="left", padx=(10, 4))
        status_lbl = ctk.CTkLabel(footer_f, text="CloudHMS Online", font=(FONT_FAMILY, 10, "bold"), text_color="#0f172a")
        status_lbl.pack(side="left")

    def set_active_tab(self, tab_key: str):
        if tab_key not in self.buttons:
            return

        if tab_key == self.active_tab:
            return

        old_tab = self.active_tab
        self.active_tab = tab_key

        # Cập nhật màu sắc nút tab cũ (trở về inactive)
        if old_tab in self.buttons:
            self.buttons[old_tab].configure(
                fg_color="transparent",
                hover_color="#f1f5f9",
                text_color="#334155",
                font=(FONT_FAMILY, 12, "normal")
            )

        # Cập nhật màu sắc nút tab mới (sáng màu active)
        if self.active_tab in self.buttons:
            self.buttons[self.active_tab].configure(
                fg_color=COLOR_PRIMARY_BLUE,
                hover_color=COLOR_PRIMARY_BLUE_HOVER,
                text_color="#ffffff",
                font=(FONT_FAMILY, 12, "bold")
            )

        if self.on_tab_change:
            self.on_tab_change(tab_key)
