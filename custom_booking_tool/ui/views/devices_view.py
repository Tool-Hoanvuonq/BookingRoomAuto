import threading
import tkinter as tk
from tkinter import messagebox, simpledialog
import customtkinter as ctk
from typing import Optional, Callable
from ui.theme import (
    COLOR_CARD_BG,
    COLOR_CARD_BORDER,
    COLOR_INPUT_BG,
    COLOR_INPUT_BORDER,
    COLOR_TEXT_MAIN,
    COLOR_TEXT_MUTED,
    COLOR_PRIMARY_BLUE,
    COLOR_PRIMARY_BLUE_HOVER,
    FONT_FAMILY,
    FONT_MONO
)
from models.device import DeviceItem
from core.device_manager import DeviceManager


class DevicesView(ctk.CTkFrame):
    """Giao diện Quản lý Thiết bị & Môi trường kết nối (Device & Environment Manager) chuẩn UI Table."""

    def __init__(
        self,
        master,
        device_manager: DeviceManager,
        on_active_device_changed: Optional[Callable[[DeviceItem], None]] = None,
        on_log=None,
        **kwargs
    ):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.device_manager = device_manager
        self.on_active_device_changed = on_active_device_changed
        self.on_log = on_log

        self._build_ui()

    def _build_ui(self):
        # 1. Header Bar
        top_bar = ctk.CTkFrame(self, fg_color=COLOR_CARD_BG, corner_radius=12, height=60, border_width=1, border_color=COLOR_CARD_BORDER)
        top_bar.pack(fill="x", padx=16, pady=(16, 10))
        top_bar.pack_propagate(False)

        title_box = ctk.CTkFrame(top_bar, fg_color="transparent")
        title_box.pack(side="left", padx=16)

        ctk.CTkLabel(title_box, text="📱", font=(FONT_FAMILY, 20), text_color=COLOR_PRIMARY_BLUE).pack(side="left", padx=(0, 8))
        lbl_col = ctk.CTkFrame(title_box, fg_color="transparent")
        lbl_col.pack(side="left")
        ctk.CTkLabel(lbl_col, text="Quản Lý Thiết Bị & Môi Trường (Devices & Proxies)", font=(FONT_FAMILY, 15, "bold"), text_color=COLOR_TEXT_MAIN).pack(anchor="w")
        ctk.CTkLabel(lbl_col, text="Cấu hình máy ảo Android Emulator, điện thoại cắm USB và Proxy chuyên dụng", font=(FONT_FAMILY, 11), text_color=COLOR_TEXT_MUTED).pack(anchor="w")

        # Nút hành động
        action_box = ctk.CTkFrame(top_bar, fg_color="transparent")
        action_box.pack(side="right", padx=16)

        ctk.CTkButton(
            action_box,
            text="🔄 Quét ADB / USB",
            font=(FONT_FAMILY, 10, "bold"),
            fg_color="#1e293b",
            hover_color="#334155",
            text_color="#38bdf8",
            border_width=1,
            border_color="#334155",
            height=30,
            corner_radius=6,
            command=self._handle_scan_adb
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            action_box,
            text="➕ Thêm thiết bị",
            font=(FONT_FAMILY, 10, "bold"),
            fg_color=COLOR_PRIMARY_BLUE,
            hover_color=COLOR_PRIMARY_BLUE_HOVER,
            height=30,
            corner_radius=6,
            command=self._show_add_device_dialog
        ).pack(side="left", padx=3)

        # 2. Thống kê nhanh
        stats_bar = ctk.CTkFrame(self, fg_color="transparent")
        stats_bar.pack(fill="x", padx=16, pady=(0, 10))

        self.card_total = self._create_stat_card(stats_bar, "📱 Tổng thiết bị", "0", "#3b82f6")
        self.card_online = self._create_stat_card(stats_bar, "🟢 Đang Online", "0", "#10b981")
        self.card_active = self._create_stat_card(stats_bar, "⭐ Thiết bị đang dùng", "Chưa chọn", "#8b5cf6")

        # 3. Bảng danh sách thiết bị chuẩn Table Container
        main_card = ctk.CTkFrame(self, fg_color=COLOR_CARD_BG, corner_radius=12, border_width=1, border_color=COLOR_CARD_BORDER)
        main_card.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        # Table Box (Khung viền bao trọn bảng)
        self.table_box = ctk.CTkFrame(
            main_card,
            fg_color=("#ffffff", "#0f172a"),
            corner_radius=10,
            border_width=1,
            border_color=("#e2e8f0", "#334155")
        )
        self.table_box.pack(fill="both", expand=True, padx=12, pady=12)

        # Tiêu đề bảng (Header Bar)
        table_header = ctk.CTkFrame(self.table_box, fg_color=("#f8fafc", "#1e293b"), height=38, corner_radius=0)
        table_header.pack(fill="x")
        table_header.pack_propagate(False)

        # Cấu hình cột Header
        self._configure_grid_columns(table_header, is_header=True)

        ctk.CTkLabel(table_header, text="Kích hoạt", font=(FONT_FAMILY, 10, "bold"), text_color=COLOR_TEXT_MAIN, anchor="center").grid(row=0, column=0, padx=6, sticky="ew")
        ctk.CTkLabel(table_header, text="Tên thiết bị / ID", font=(FONT_FAMILY, 10, "bold"), text_color=COLOR_TEXT_MAIN, anchor="w").grid(row=0, column=1, padx=12, sticky="ew")
        ctk.CTkLabel(table_header, text="Hệ điều hành / OS", font=(FONT_FAMILY, 10, "bold"), text_color=COLOR_TEXT_MAIN, anchor="w").grid(row=0, column=2, padx=10, sticky="ew")
        ctk.CTkLabel(table_header, text="Proxy / IP", font=(FONT_FAMILY, 10, "bold"), text_color=COLOR_TEXT_MAIN, anchor="w").grid(row=0, column=3, padx=10, sticky="ew")
        ctk.CTkLabel(table_header, text="Trạng thái", font=(FONT_FAMILY, 10, "bold"), text_color=COLOR_TEXT_MAIN, anchor="center").grid(row=0, column=4, padx=6, sticky="ew")
        ctk.CTkLabel(table_header, text="Bypass & Sync", font=(FONT_FAMILY, 10, "bold"), text_color=COLOR_TEXT_MUTED, anchor="w").grid(row=0, column=5, padx=10, sticky="ew")
        ctk.CTkLabel(table_header, text="Xóa", font=(FONT_FAMILY, 10, "bold"), text_color=COLOR_TEXT_MAIN, anchor="center").grid(row=0, column=6, padx=6, sticky="ew")

        # Đường kẻ phân cách Header và Body
        header_divider = ctk.CTkFrame(self.table_box, fg_color=("#e2e8f0", "#334155"), height=1)
        header_divider.pack(fill="x")

        # Table Body (Scrollable Frame)
        self.scroll_table = ctk.CTkScrollableFrame(
            self.table_box,
            fg_color="transparent",
            corner_radius=0,
            scrollbar_button_color=("#cbd5e1", "#334155"),
            scrollbar_button_hover_color=("#94a3b8", "#475569"),
            scrollbar_fg_color="transparent"
        )
        self.scroll_table.pack(fill="both", expand=True)

        try:
            if hasattr(self.scroll_table, "_scrollbar"):
                self.scroll_table._scrollbar.configure(
                    width=4,
                    corner_radius=2
                )
        except Exception:
            pass

    def _configure_grid_columns(self, container: ctk.CTkFrame, is_header: bool = False):
        """Định cấu hình các cột với tỉ lệ & độ rộng minsize đồng bộ tuyệt đối 100%."""
        container.grid_columnconfigure(0, weight=0, minsize=110)  # Kích hoạt
        container.grid_columnconfigure(1, weight=3, minsize=180)  # Tên thiết bị
        container.grid_columnconfigure(2, weight=2, minsize=130)  # OS
        container.grid_columnconfigure(3, weight=2, minsize=150)  # Proxy IP
        container.grid_columnconfigure(4, weight=0, minsize=110)  # Trạng thái
        container.grid_columnconfigure(5, weight=2, minsize=140)  # Bypass
        container.grid_columnconfigure(6, weight=0, minsize=60)   # Xóa
        if is_header:
            container.grid_columnconfigure(7, weight=0, minsize=14)  # Bù trừ độ rộng Scrollbar

    def _create_stat_card(self, parent, title: str, val: str, color: str) -> ctk.CTkLabel:
        card = ctk.CTkFrame(parent, fg_color=COLOR_CARD_BG, corner_radius=10, height=54, border_width=1, border_color=COLOR_CARD_BORDER)
        card.pack(side="left", fill="x", expand=True, padx=4)
        card.pack_propagate(False)

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=12, pady=6)

        ctk.CTkLabel(inner, text=title, font=(FONT_FAMILY, 10), text_color=COLOR_TEXT_MUTED).pack(anchor="w")
        val_lbl = ctk.CTkLabel(inner, text=val, font=(FONT_FAMILY, 13, "bold"), text_color=color)
        val_lbl.pack(anchor="w")
        return val_lbl

    def refresh_list(self):
        """Làm mới danh sách thiết bị trên main thread an toàn."""
        if threading.current_thread() is not threading.main_thread():
            self.after(0, self.refresh_list)
            return

        for w in list(self.scroll_table.winfo_children()):
            try:
                if w.winfo_exists():
                    w.destroy()
            except Exception:
                pass

        devices = self.device_manager.devices
        total_cnt = len(devices)
        online_cnt = sum(1 for d in devices if d.status == "Online")
        active_dev = self.device_manager.get_active_device()

        self.card_total.configure(text=str(total_cnt))
        self.card_online.configure(text=f"{online_cnt}/{total_cnt}")
        self.card_active.configure(text=active_dev.device_name if active_dev else "Chưa chọn")

        if not devices:
            ctk.CTkLabel(
                self.scroll_table,
                text="Chưa có thiết bị nào được kết nối.\nBấm nút '➕ Thêm thiết bị' để thêm máy ảo hoặc thiết bị thực.",
                font=(FONT_FAMILY, 12),
                text_color=COLOR_TEXT_MUTED,
                justify="center"
            ).pack(expand=True, pady=40)
            return

        for idx, dev in enumerate(devices):
            row_bg = ("#eff6ff", "#1e293b") if dev.is_active else (("#ffffff", "#0f172a") if idx % 2 == 0 else ("#f8fafc", "#131d31"))

            row = ctk.CTkFrame(
                self.scroll_table,
                fg_color=row_bg,
                height=44,
                corner_radius=0
            )
            row.pack(fill="x")
            row.pack_propagate(False)

            self._configure_grid_columns(row, is_header=False)

            # 1. Cột Kích hoạt
            f_act = ctk.CTkFrame(row, fg_color="transparent")
            f_act.grid(row=0, column=0, padx=6, sticky="nsew")

            if dev.is_active:
                ctk.CTkButton(
                    f_act,
                    text="★ Đang dùng",
                    font=(FONT_FAMILY, 10, "bold"),
                    fg_color=COLOR_PRIMARY_BLUE,
                    hover=False,
                    text_color="#ffffff",
                    height=26,
                    width=88,
                    corner_radius=13
                ).pack(expand=True)
            else:
                ctk.CTkButton(
                    f_act,
                    text="Chọn dùng",
                    font=(FONT_FAMILY, 10),
                    fg_color=("#ffffff", "#1e293b"),
                    hover_color=("#eff6ff", "#334155"),
                    text_color=COLOR_TEXT_MAIN,
                    border_width=1,
                    border_color=("#e2e8f0", "#475569"),
                    height=26,
                    width=80,
                    corner_radius=13,
                    command=lambda d=dev.device_id: self._set_active_device(d)
                ).pack(expand=True)

            # 2. Cột Tên thiết bị
            ctk.CTkLabel(
                row,
                text=dev.device_name,
                font=(FONT_FAMILY, 11, "bold" if dev.is_active else "normal"),
                text_color=COLOR_PRIMARY_BLUE if dev.is_active else COLOR_TEXT_MAIN,
                anchor="w"
            ).grid(row=0, column=1, padx=12, sticky="ew")

            # 3. Cột OS
            ctk.CTkLabel(
                row,
                text=dev.os_type,
                font=(FONT_FAMILY, 10),
                text_color=COLOR_TEXT_MAIN,
                anchor="w"
            ).grid(row=0, column=2, padx=10, sticky="ew")

            # 4. Cột Proxy IP
            ctk.CTkLabel(
                row,
                text=dev.proxy_ip,
                font=(FONT_MONO, 10),
                text_color=COLOR_TEXT_MUTED if "Direct" in dev.proxy_ip else COLOR_TEXT_MAIN,
                anchor="w"
            ).grid(row=0, column=3, padx=10, sticky="ew")

            # 5. Cột Trạng thái (Status Pill)
            f_st = ctk.CTkFrame(row, fg_color="transparent")
            f_st.grid(row=0, column=4, padx=6, sticky="nsew")

            if dev.status == "Online":
                ctk.CTkButton(
                    f_st,
                    text="● Online",
                    font=(FONT_FAMILY, 9, "bold"),
                    fg_color=("#dcfce7", "#064e3b"),
                    hover=False,
                    text_color=("#15803d", "#4ade80"),
                    border_width=1,
                    border_color=("#bbf7d0", "#059669"),
                    height=22,
                    width=75,
                    corner_radius=11
                ).pack(expand=True)
            else:
                ctk.CTkButton(
                    f_st,
                    text="○ Offline",
                    font=(FONT_FAMILY, 9),
                    fg_color=("#f1f5f9", "#1e293b"),
                    hover=False,
                    text_color=COLOR_TEXT_MUTED,
                    border_width=1,
                    border_color=("#e2e8f0", "#334155"),
                    height=22,
                    width=75,
                    corner_radius=11
                ).pack(expand=True)

            # 6. Cột Bypass & Sync
            ctk.CTkLabel(
                row,
                text=dev.bypass_status,
                font=(FONT_FAMILY, 10),
                text_color="#16a34a" if "OK" in dev.bypass_status else COLOR_TEXT_MUTED,
                anchor="w"
            ).grid(row=0, column=5, padx=10, sticky="ew")

            # 7. Cột Xóa
            f_actions = ctk.CTkFrame(row, fg_color="transparent")
            f_actions.grid(row=0, column=6, padx=6, sticky="nsew")

            ctk.CTkButton(
                f_actions,
                text="🗑",
                font=("Segoe UI Emoji", 10),
                fg_color=("#fef2f2", "#450a0a"),
                hover_color=("#fee2e2", "#7f1d1d"),
                text_color=("#dc2626", "#fca5a5"),
                border_width=1,
                border_color=("#fecaca", "#991b1b"),
                height=26,
                width=28,
                corner_radius=6,
                command=lambda d=dev.device_id: self._remove_device(d)
            ).pack(expand=True)

            # Đường kẻ mờ ngăn cách từng dòng chuẩn Data Table
            divider = ctk.CTkFrame(self.scroll_table, fg_color=("#f1f5f9", "#1e293b"), height=1)
            divider.pack(fill="x")

    def _set_active_device(self, device_id: str):
        target = self.device_manager.set_active_device(device_id)
        self.refresh_list()
        if target and self.on_active_device_changed:
            self.on_active_device_changed(target)

    def _remove_device(self, device_id: str):
        self.device_manager.remove_device(device_id)
        self.refresh_list()

    def _show_add_device_dialog(self):
        name = simpledialog.askstring("Thêm thiết bị", "Nhập tên thiết bị (ví dụ: Pixel 7 Emulator):")
        if name:
            new_dev = DeviceItem(
                device_id=f"dev-{len(self.device_manager.devices)+1}",
                device_name=name.strip(),
                proxy_ip="103.90.224.18 (VN)",
                status="Online"
            )
            self.device_manager.add_device(new_dev)
            self.refresh_list()

    def _handle_scan_adb(self):
        """Quét và đồng bộ thiết bị thật qua ADB."""
        online, total = self.device_manager.sync_devices()
        self.refresh_list()
        msg = f"Đã quét ADB: {online}/{total} thiết bị đang Online."
        if self.on_log:
            self.on_log(msg, "SUCCESS")
        messagebox.showinfo("Quét Thiết Bị ADB", msg)
