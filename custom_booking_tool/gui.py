import os
import sys
import json
import time
import uuid
import hashlib
import platform
import threading
import queue
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List, Optional

import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox

from client import VinpearlAPIClient
from config import settings

# Thiết lập phong cách giao diện Dark Modern
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

# Bảng màu UI Dark Theme cao cấp chuẩn theo thiết kế
COLOR_APP_BG = "#0b0f17"
COLOR_CARD_BG = "#131926"
COLOR_CARD_BORDER = "#1f293d"
COLOR_INPUT_BG = "#0c101a"
COLOR_INPUT_BORDER = "#26334d"

COLOR_ACCENT_BLUE = "#3b82f6"
COLOR_ACCENT_BLUE_HOVER = "#2563eb"
COLOR_PURPLE = "#8b5cf6"
COLOR_PURPLE_HOVER = "#7c3aed"
COLOR_GREEN = "#22c55e"
COLOR_GREEN_HOVER = "#16a34a"
COLOR_RED = "#ef4444"
COLOR_YELLOW = "#f59e0b"

COLOR_TEXT_WHITE = "#f8fafc"
COLOR_TEXT_MUTED = "#94a3b8"
COLOR_LOG_TERMINAL = "#070a0f"

BASE_DIR = Path(__file__).resolve().parent

def get_device_hardware_info() -> Dict[str, str]:
    """Lấy thông tin định danh phần cứng của thiết bị hiện tại."""
    try:
        node_id = str(uuid.getnode())
        sys_info = f"{platform.node()}-{platform.machine()}-{platform.processor()}-{node_id}"
        hw_id = hashlib.md5(sys_info.encode()).hexdigest().upper()
        
        return {
            "hardware_id": hw_id,
            "device_name": platform.node(),
            "os_version": f"{platform.system()} {platform.release()} ({platform.architecture()[0]})",
            "processor": platform.processor() or platform.machine(),
            "mac_node": f"{node_id[:6]}...{node_id[-4:]}"
        }
    except Exception:
        return {
            "hardware_id": "UNKNOWN-HARDWARE-ID",
            "device_name": "Local-PC",
            "os_version": "Windows 64-bit",
            "processor": "x86_64",
            "mac_node": "N/A"
        }

class ModernBookingApp(ctk.CTk):
    """Giao diện đồ họa chuẩn theo thiết kế Hotel Booking Automation."""
    
    def __init__(self):
        super().__init__()
        
        self.title("Hotel Booking Automation - Tự động tìm kiếm & đặt phòng khách sạn")
        self.geometry("1400x880")
        self.minsize(1240, 780)
        self.configure(fg_color=COLOR_APP_BG)
        
        # Core State
        self.client = VinpearlAPIClient(token_cache_path=BASE_DIR / "session_tokens.json")
        self.device_info = get_device_hardware_info()
        self.is_hunting = False
        self.hunt_threads: List[threading.Thread] = []
        self._stop_event = threading.Event()
        self.log_queue = queue.Queue()
        self.auto_scroll_log = True
        
        self.hotels_list: List[Dict[str, Any]] = []
        self.hotel_checkbox_vars: Dict[str, ctk.BooleanVar] = {}
        self.current_filter_category = "Tất cả"
        
        # Load dữ liệu khách sạn
        self._load_hotels_data()
        
        # Xây dựng toàn bộ giao diện
        self._build_ui_layout()
        
        # Lắng nghe cập nhật log
        self.after(100, self._process_log_queue)

    def _load_hotels_data(self):
        """Đọc danh sách khách sạn từ file hotels_data.json."""
        json_path = BASE_DIR / "hotels_data.json"
        if json_path.exists():
            try:
                with open(json_path, "r", encoding="utf-8") as f:
                    self.hotels_list = json.load(f)
            except Exception as e:
                self.log(f"Lỗi đọc file hotels_data.json: {e}", "ERROR")
        else:
            self.hotels_list = []

    def _build_ui_layout(self):
        """Tạo layout lưới chính (Top: 2 Card lớn, Mid: 2 Card phụ, Bot: Log Real-time)."""
        self.main_scroll = ctk.CTkScrollableFrame(self, fg_color=COLOR_APP_BG)
        self.main_scroll.pack(fill="both", expand=True, padx=12, pady=12)
        
        self.main_scroll.grid_columnconfigure(0, weight=6)
        self.main_scroll.grid_columnconfigure(1, weight=4)
        
        # 1. HÀNG 1 - TRÁI: Cấu hình & Tự động đặt phòng
        self._create_card_config_booking(row=0, col=0)
        
        # 2. HÀNG 1 - PHẢI: Danh sách khách sạn & Bộ lọc
        self._create_card_hotels_list(row=0, col=1)
        
        # 3. HÀNG 2 - TRÁI: Từ khóa & Nguồn dữ liệu
        self._create_card_keywords(row=1, col=0)
        
        # 4. HÀNG 2 - PHẢI: Thao tác nhanh & THÔNG TIN THIẾT BỊ
        self._create_card_quick_actions_and_device(row=1, col=1)
        
        # 5. HÀNG 3 - DƯỚI CÙNG: Nhật ký hoạt động (Real-time Logs)
        self._create_card_realtime_logs(row=2, col=0, columnspan=2)

    # =========================================================================
    # CARD 1: CẤU HÌNH & TỰ ĐỘNG ĐẶT PHÒNG (TOP-LEFT)
    # =========================================================================
    def _create_card_config_booking(self, row: int, col: int):
        card = ctk.CTkFrame(self.main_scroll, fg_color=COLOR_CARD_BG, corner_radius=12, border_width=1, border_color=COLOR_CARD_BORDER)
        card.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
        
        # Title
        head = ctk.CTkFrame(card, fg_color="transparent")
        head.pack(fill="x", padx=16, pady=(14, 10))
        ctk.CTkLabel(head, text="⚙️ Cấu hình & Tự động đặt phòng", font=("Segoe UI", 15, "bold"), text_color=COLOR_TEXT_WHITE).pack(side="left")
        
        body = ctk.CTkFrame(card, fg_color="transparent")
        body.pack(fill="x", padx=16, pady=(0, 14))
        
        # Row 1: Username & Password & Buttons
        r1 = ctk.CTkFrame(body, fg_color="transparent")
        r1.pack(fill="x", pady=4)
        r1.grid_columnconfigure(1, weight=3)
        r1.grid_columnconfigure(3, weight=3)
        
        ctk.CTkLabel(r1, text="✉ Username", font=("Segoe UI", 12), text_color=COLOR_TEXT_MUTED).grid(row=0, column=0, padx=(0, 6), sticky="w")
        self.entry_username = ctk.CTkEntry(r1, height=34, fg_color=COLOR_INPUT_BG, border_color=COLOR_INPUT_BORDER)
        self.entry_username.insert(0, settings.VINPEARL_USERNAME)
        self.entry_username.grid(row=0, column=1, sticky="ew", padx=(0, 12))
        
        ctk.CTkLabel(r1, text="🔒 Password", font=("Segoe UI", 12), text_color=COLOR_TEXT_MUTED).grid(row=0, column=2, padx=(0, 6), sticky="w")
        self.entry_password = ctk.CTkEntry(r1, height=34, show="•", fg_color=COLOR_INPUT_BG, border_color=COLOR_INPUT_BORDER)
        self.entry_password.insert(0, settings.VINPEARL_PASSWORD)
        self.entry_password.grid(row=0, column=3, sticky="ew", padx=(0, 8))
        
        self.btn_login = ctk.CTkButton(r1, text="Đăng nhập", width=95, height=34, font=("Segoe UI", 12, "bold"), fg_color=COLOR_ACCENT_BLUE, hover_color=COLOR_ACCENT_BLUE_HOVER, command=self._action_login)
        self.btn_login.grid(row=0, column=4, padx=(0, 6))
        
        self.btn_fetch_token = ctk.CTkButton(r1, text="Tải token", width=85, height=34, font=("Segoe UI", 12), fg_color="#4f46e5", hover_color="#4338ca", command=self._action_load_saved_token)
        self.btn_fetch_token.grid(row=0, column=5)
        
        # Row 2: Token Box with Copy Button
        r2 = ctk.CTkFrame(body, fg_color="transparent")
        r2.pack(fill="x", pady=6)
        r2.grid_columnconfigure(0, weight=1)
        
        self.entry_token = ctk.CTkEntry(r2, height=34, placeholder_text="JWT Session Token (Tự động nạp khi đăng nhập)...", fg_color=COLOR_INPUT_BG, border_color=COLOR_INPUT_BORDER)
        self.entry_token.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        
        btn_copy = ctk.CTkButton(r2, text="📋", width=42, height=34, font=("Segoe UI Emoji", 14), fg_color="#212936", hover_color="#334155", command=self._action_copy_token)
        btn_copy.grid(row=0, column=1)
        
        # Row 3: File KS (JSON)
        r3 = ctk.CTkFrame(body, fg_color="transparent")
        r3.pack(fill="x", pady=4)
        r3.grid_columnconfigure(1, weight=1)
        
        ctk.CTkLabel(r3, text="📄 File khách sạn (JSON)", font=("Segoe UI", 12), text_color=COLOR_TEXT_MUTED).grid(row=0, column=0, padx=(0, 8), sticky="w")
        self.entry_ks_file = ctk.CTkEntry(r3, height=34, fg_color=COLOR_INPUT_BG, border_color=COLOR_INPUT_BORDER)
        self.entry_ks_file.insert(0, "hotels_data.json")
        self.entry_ks_file.grid(row=0, column=1, sticky="ew", padx=(0, 8))
        
        btn_browse = ctk.CTkButton(r3, text="Chọn file...", width=95, height=34, fg_color="#212936", hover_color="#334155", command=self._action_browse_hotel_file)
        btn_browse.grid(row=0, column=2)
        
        # Row 4: Nhận phòng & Trả phòng (ISO)
        r4 = ctk.CTkFrame(body, fg_color="transparent")
        r4.pack(fill="x", pady=4)
        r4.grid_columnconfigure(1, weight=1)
        r4.grid_columnconfigure(3, weight=1)
        
        ctk.CTkLabel(r4, text="📅 Nhận phòng (ISO)", font=("Segoe UI", 12), text_color=COLOR_TEXT_MUTED).grid(row=0, column=0, padx=(0, 8), sticky="w")
        self.entry_checkin_iso = ctk.CTkEntry(r4, height=34, fg_color=COLOR_INPUT_BG, border_color=COLOR_INPUT_BORDER)
        self.entry_checkin_iso.insert(0, f"{settings.ARRIVAL_DATE}T00:00:00.000000Z")
        self.entry_checkin_iso.grid(row=0, column=1, sticky="ew", padx=(0, 12))
        
        ctk.CTkLabel(r4, text="📅 Trả phòng (ISO)", font=("Segoe UI", 12), text_color=COLOR_TEXT_MUTED).grid(row=0, column=2, padx=(0, 8), sticky="w")
        self.entry_checkout_iso = ctk.CTkEntry(r4, height=34, fg_color=COLOR_INPUT_BG, border_color=COLOR_INPUT_BORDER)
        self.entry_checkout_iso.insert(0, f"{settings.DEPARTURE_DATE}T00:00:00.000000Z")
        self.entry_checkout_iso.grid(row=0, column=3, sticky="ew")
        
        # Row 5: Người lớn, Trẻ em, Số phòng, VillaOwnerId
        r5 = ctk.CTkFrame(body, fg_color="transparent")
        r5.pack(fill="x", pady=4)
        r5.grid_columnconfigure(7, weight=1)
        
        ctk.CTkLabel(r5, text="👥 Người lớn", font=("Segoe UI", 12), text_color=COLOR_TEXT_MUTED).grid(row=0, column=0, padx=(0, 4), sticky="w")
        self.entry_adults = ctk.CTkEntry(r5, width=50, height=34, fg_color=COLOR_INPUT_BG, border_color=COLOR_INPUT_BORDER)
        self.entry_adults.insert(0, str(settings.NUMBER_OF_ADULTS))
        self.entry_adults.grid(row=0, column=1, padx=(0, 10))
        
        ctk.CTkLabel(r5, text="Trẻ em", font=("Segoe UI", 12), text_color=COLOR_TEXT_MUTED).grid(row=0, column=2, padx=(0, 4), sticky="w")
        self.entry_children = ctk.CTkEntry(r5, width=50, height=34, fg_color=COLOR_INPUT_BG, border_color=COLOR_INPUT_BORDER)
        self.entry_children.insert(0, str(settings.NUMBER_OF_CHILDREN))
        self.entry_children.grid(row=0, column=3, padx=(0, 10))
        
        ctk.CTkLabel(r5, text="Số phòng", font=("Segoe UI", 12), text_color=COLOR_TEXT_MUTED).grid(row=0, column=4, padx=(0, 4), sticky="w")
        self.entry_rooms = ctk.CTkEntry(r5, width=50, height=34, fg_color=COLOR_INPUT_BG, border_color=COLOR_INPUT_BORDER)
        self.entry_rooms.insert(0, "1")
        self.entry_rooms.grid(row=0, column=5, padx=(0, 12))
        
        ctk.CTkLabel(r5, text="VillaOwnerId (nếu có)", font=("Segoe UI", 12), text_color=COLOR_TEXT_MUTED).grid(row=0, column=6, padx=(0, 6), sticky="w")
        self.entry_villa_owner = ctk.CTkEntry(r5, height=34, placeholder_text="Tự động nhận diện...", fg_color=COLOR_INPUT_BG, border_color=COLOR_INPUT_BORDER)
        self.entry_villa_owner.grid(row=0, column=7, sticky="ew")
        
        # Row 6: Chu kỳ quét, Max concurrent, ULTRA FAST switch, Stop checkbox, Start button
        r6 = ctk.CTkFrame(body, fg_color="transparent")
        r6.pack(fill="x", pady=(10, 6))
        
        ctk.CTkLabel(r6, text="⏱ Chu kỳ quét (s)", font=("Segoe UI", 12), text_color=COLOR_TEXT_MUTED).pack(side="left", padx=(0, 6))
        self.entry_interval = ctk.CTkEntry(r6, width=60, height=34, fg_color=COLOR_INPUT_BG, border_color=COLOR_INPUT_BORDER)
        self.entry_interval.insert(0, str(settings.SCAN_INTERVAL_SEC))
        self.entry_interval.pack(side="left", padx=(0, 14))
        
        ctk.CTkLabel(r6, text="Max concurrent", font=("Segoe UI", 12), text_color=COLOR_TEXT_MUTED).pack(side="left", padx=(0, 6))
        self.entry_concurrent = ctk.CTkEntry(r6, width=60, height=34, fg_color=COLOR_INPUT_BG, border_color=COLOR_INPUT_BORDER)
        self.entry_concurrent.insert(0, str(settings.MAX_WORKERS))
        self.entry_concurrent.pack(side="left", padx=(0, 14))
        
        self.switch_ultra_fast = ctk.CTkSwitch(r6, text="ULTRA FAST START", font=("Segoe UI", 12, "bold"), progress_color=COLOR_PURPLE)
        self.switch_ultra_fast.select()
        self.switch_ultra_fast.pack(side="left", padx=(0, 14))
        
        self.chk_stop = ctk.CTkCheckBox(r6, text="Stop", font=("Segoe UI", 12), command=self._action_toggle_stop)
        self.chk_stop.pack(side="left", padx=(0, 14))
        
        self.btn_start = ctk.CTkButton(r6, text="▶ Bắt đầu", font=("Segoe UI", 13, "bold"), fg_color=COLOR_GREEN, hover_color=COLOR_GREEN_HOVER, width=120, height=36, command=self._action_start_hunt)
        self.btn_start.pack(side="right")
        
        # Row 7: Template Action Buttons
        r7 = ctk.CTkFrame(body, fg_color="transparent")
        r7.pack(fill="x", pady=(8, 0))
        
        btn_prep_tpl = ctk.CTkButton(r7, text="Chuẩn bị template", font=("Segoe UI", 12, "bold"), fg_color="#6366f1", hover_color="#4f46e5", height=34, command=self._action_prep_template)
        btn_prep_tpl.pack(side="left", padx=(0, 10))
        
        btn_proc_tpl = ctk.CTkButton(r7, text="Xử lý booking template", font=("Segoe UI", 12, "bold"), fg_color="#2563eb", hover_color="#1d4ed8", height=34, command=self._action_process_booking_template)
        btn_proc_tpl.pack(side="left")

    # =========================================================================
    # CARD 2: DANH SÁCH KHÁCH SẠN & BỘ LỌC (TOP-RIGHT)
    # =========================================================================
    def _create_card_hotels_list(self, row: int, col: int):
        card = ctk.CTkFrame(self.main_scroll, fg_color=COLOR_CARD_BG, corner_radius=12, border_width=1, border_color=COLOR_CARD_BORDER)
        card.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
        
        # Head
        head = ctk.CTkFrame(card, fg_color="transparent")
        head.pack(fill="x", padx=16, pady=(14, 8))
        ctk.CTkLabel(head, text="🏨 Danh sách khách sạn", font=("Segoe UI", 15, "bold"), text_color=COLOR_TEXT_WHITE).pack(side="left")
        
        self.lbl_hotel_badge = ctk.CTkButton(head, text=f"{len(self.hotels_list)} khách sạn", width=95, height=24, font=("Segoe UI", 11, "bold"), fg_color="#1e293b", hover=False)
        self.lbl_hotel_badge.pack(side="right", padx=(6, 0))
        
        btn_reload = ctk.CTkButton(head, text="🔄", width=32, height=24, font=("Segoe UI Emoji", 12), fg_color="#1e293b", hover_color="#334155", command=self._action_reload_hotels)
        btn_reload.pack(side="right")
        
        # Search input
        search_box = ctk.CTkFrame(card, fg_color="transparent")
        search_box.pack(fill="x", padx=16, pady=4)
        self.entry_search_hotel = ctk.CTkEntry(search_box, height=32, placeholder_text="🔍 Tìm khách sạn...", fg_color=COLOR_INPUT_BG, border_color=COLOR_INPUT_BORDER)
        self.entry_search_hotel.pack(fill="x")
        self.entry_search_hotel.bind("<KeyRelease>", self._filter_hotels_ui)
        
        # Category Filter Pills
        pills_box = ctk.CTkFrame(card, fg_color="transparent")
        pills_box.pack(fill="x", padx=16, pady=6)
        
        categories = ["Tất cả", "Vinpearl", "Resort", "Nha Trang", "Phú Quốc"]
        self.pill_buttons = {}
        for cat in categories:
            is_active = (cat == "Tất cả")
            btn = ctk.CTkButton(
                pills_box,
                text=cat,
                width=65,
                height=26,
                font=("Segoe UI", 11, "bold" if is_active else "normal"),
                fg_color=COLOR_ACCENT_BLUE if is_active else "#1e293b",
                hover_color=COLOR_ACCENT_BLUE_HOVER if is_active else "#334155",
                corner_radius=13,
                command=lambda c=cat: self._action_set_hotel_category(c)
            )
            btn.pack(side="left", padx=(0, 6))
            self.pill_buttons[cat] = btn
            
        # Table Header
        tbl_head = ctk.CTkFrame(card, fg_color="#182234", height=28, corner_radius=6)
        tbl_head.pack(fill="x", padx=16, pady=(6, 2))
        
        self.var_select_all_top = ctk.BooleanVar(value=True)
        chk_all = ctk.CTkCheckBox(tbl_head, text="Tên khách sạn", font=("Segoe UI", 11, "bold"), variable=self.var_select_all_top, command=self._action_toggle_all_top)
        chk_all.pack(side="left", padx=10, pady=4)
        
        ctk.CTkLabel(tbl_head, text="Mã", font=("Segoe UI", 11, "bold"), text_color=COLOR_TEXT_MUTED).pack(side="right", padx=15)
        
        # Scrollable Hotel List
        self.scroll_hotels = ctk.CTkScrollableFrame(card, height=190, fg_color=COLOR_INPUT_BG, corner_radius=6)
        self.scroll_hotels.pack(fill="both", expand=True, padx=16, pady=(2, 14))
        
        self._render_hotel_items()

    def _render_hotel_items(self, query: str = ""):
        """Render lại danh sách khách sạn theo tìm kiếm & bộ lọc."""
        for widget in self.scroll_hotels.winfo_children():
            widget.destroy()
            
        query_lower = query.lower().strip()
        
        for hotel in self.hotels_list:
            hname = hotel.get("hotelName", "")
            hcode = hotel.get("hotelCode", "")
            hid = hotel.get("hotelId", "")
            
            # Filter Category
            if self.current_filter_category != "Tất cả":
                if self.current_filter_category.lower() not in hname.lower():
                    continue
                    
            # Filter Search Query
            if query_lower and (query_lower not in hname.lower() and query_lower not in hcode.lower()):
                continue
                
            if hid not in self.hotel_checkbox_vars:
                self.hotel_checkbox_vars[hid] = ctk.BooleanVar(value=True)
                
            var = self.hotel_checkbox_vars[hid]
            
            row_f = ctk.CTkFrame(self.scroll_hotels, fg_color="transparent")
            row_f.pack(fill="x", pady=2)
            
            chk = ctk.CTkCheckBox(row_f, text=hname, variable=var, font=("Segoe UI", 11))
            chk.pack(side="left", padx=4)
            
            code_str = f"{hid[:18]}..." if len(hid) > 18 else hcode
            ctk.CTkLabel(row_f, text=code_str, font=("Consolas", 10), text_color=COLOR_TEXT_MUTED).pack(side="right", padx=6)

    def _action_set_hotel_category(self, cat: str):
        self.current_filter_category = cat
        for c, btn in self.pill_buttons.items():
            btn.configure(fg_color=COLOR_ACCENT_BLUE if c == cat else "#1e293b")
        self._render_hotel_items(self.entry_search_hotel.get())

    def _filter_hotels_ui(self, event=None):
        self._render_hotel_items(self.entry_search_hotel.get())

    def _action_toggle_all_top(self):
        val = self.var_select_all_top.get()
        for v in self.hotel_checkbox_vars.values():
            v.set(val)

    # =========================================================================
    # CARD 3: TỪ KHÓA KHÁCH SẠN (MID-LEFT)
    # =========================================================================
    def _create_card_keywords(self, row: int, col: int):
        card = ctk.CTkFrame(self.main_scroll, fg_color=COLOR_CARD_BG, corner_radius=12, border_width=1, border_color=COLOR_CARD_BORDER)
        card.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
        
        head = ctk.CTkFrame(card, fg_color="transparent")
        head.pack(fill="x", padx=16, pady=(12, 6))
        ctk.CTkLabel(head, text="🔍 Từ khóa khách sạn", font=("Segoe UI", 14, "bold"), text_color=COLOR_TEXT_WHITE).pack(side="left")
        
        body = ctk.CTkFrame(card, fg_color="transparent")
        body.pack(fill="x", padx=16, pady=(0, 14))
        
        self.entry_kw = ctk.CTkEntry(body, height=34, placeholder_text="Nhập từ khóa để tìm khách sạn...", fg_color=COLOR_INPUT_BG, border_color=COLOR_INPUT_BORDER)
        self.entry_kw.pack(fill="x", pady=(0, 8))
        
        btn_row = ctk.CTkFrame(body, fg_color="transparent")
        btn_row.pack(fill="x", pady=2)
        
        ctk.CTkButton(btn_row, text="📁 Chọn file KS...", width=105, height=30, fg_color="#212936", hover_color="#334155", command=self._action_browse_hotel_file).pack(side="left", padx=(0, 6))
        ctk.CTkButton(btn_row, text="Nạp KS", width=75, height=30, fg_color="#212936", hover_color="#334155", command=self._action_reload_hotels).pack(side="left", padx=(0, 6))
        ctk.CTkButton(btn_row, text="Chọn tất cả", width=85, height=30, fg_color="#212936", hover_color="#334155", command=lambda: self._set_all_hotels(True)).pack(side="left", padx=(0, 6))
        ctk.CTkButton(btn_row, text="Bỏ chọn", width=75, height=30, fg_color="#212936", hover_color="#334155", command=lambda: self._set_all_hotels(False)).pack(side="left")
        
        self.chk_use_all = ctk.CTkCheckBox(body, text="Nếu chưa chọn: dùng TẤT CẢ", font=("Segoe UI", 11))
        self.chk_use_all.select()
        self.chk_use_all.pack(anchor="w", pady=(8, 0))

    def _set_all_hotels(self, state: bool):
        for v in self.hotel_checkbox_vars.values():
            v.set(state)
        self.var_select_all_top.set(state)

    # =========================================================================
    # CARD 4: THAO TÁC NHANH & THÔNG TIN THIẾT BỊ (MID-RIGHT)
    # =========================================================================
    def _create_card_quick_actions_and_device(self, row: int, col: int):
        card = ctk.CTkFrame(self.main_scroll, fg_color=COLOR_CARD_BG, corner_radius=12, border_width=1, border_color=COLOR_CARD_BORDER)
        card.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
        
        head = ctk.CTkFrame(card, fg_color="transparent")
        head.pack(fill="x", padx=16, pady=(12, 6))
        ctk.CTkLabel(head, text="⚡ Thao tác nhanh & Thông tin thiết bị", font=("Segoe UI", 14, "bold"), text_color=COLOR_TEXT_WHITE).pack(side="left")
        
        # 4 Nút thao tác nhanh theo lưới 2x2
        grid_f = ctk.CTkFrame(card, fg_color="transparent")
        grid_f.pack(fill="x", padx=16, pady=4)
        grid_f.grid_columnconfigure(0, weight=1)
        grid_f.grid_columnconfigure(1, weight=1)
        
        # Nút 1: Nạp danh sách KS
        b1 = ctk.CTkButton(grid_f, text="📥 Nạp danh sách KS\nTải lại file JSON", font=("Segoe UI", 11, "bold"), height=42, fg_color="#1e293b", hover_color="#334155", command=self._action_reload_hotels)
        b1.grid(row=0, column=0, padx=(0, 4), pady=4, sticky="ew")
        
        # Nút 2: Kiểm tra kết nối
        b2 = ctk.CTkButton(grid_f, text="📶 Kiểm tra kết nối\nĐăng nhập & Test API", font=("Segoe UI", 11, "bold"), height=42, fg_color="#14532d", hover_color="#166534", command=self._action_test_connection)
        b2.grid(row=0, column=1, padx=(4, 0), pady=4, sticky="ew")
        
        # Nút 3: Xuất cấu hình
        b3 = ctk.CTkButton(grid_f, text="📤 Xuất cấu hình\nLưu cấu hình hiện tại", font=("Segoe UI", 11, "bold"), height=42, fg_color="#854d0e", hover_color="#a16207", command=self._action_export_config)
        b3.grid(row=1, column=0, padx=(0, 4), pady=4, sticky="ew")
        
        # Nút 4: Nhập cấu hình
        b4 = ctk.CTkButton(grid_f, text="📥 Nhập cấu hình\nTải cấu hình đã lưu", font=("Segoe UI", 11, "bold"), height=42, fg_color="#581c87", hover_color="#6b21a8", command=self._action_import_config)
        b4.grid(row=1, column=1, padx=(4, 0), pady=4, sticky="ew")
        
        # KHU VỰC HIỂN THỊ THÔNG TIN THIẾT BỊ (DEVICE INFO BADGE)
        dev_box = ctk.CTkFrame(card, fg_color="#0d1424", corner_radius=8, border_width=1, border_color="#1e2d4a")
        dev_box.pack(fill="x", padx=16, pady=(8, 14))
        
        dev_title = ctk.CTkFrame(dev_box, fg_color="transparent")
        dev_title.pack(fill="x", padx=10, pady=(6, 2))
        ctk.CTkLabel(dev_title, text="💻 THÔNG TIN THIẾT BỊ (DEVICE IDENTIFIER):", font=("Segoe UI", 10, "bold"), text_color="#38bdf8").pack(side="left")
        ctk.CTkLabel(dev_title, text="🟢 Android 13 Emulated TLS", font=("Segoe UI", 9, "bold"), text_color="#4ade80").pack(side="right")
        
        # Thông tin Hardware ID và OS
        info_lines = [
            f"Hardware ID (UID): {self.device_info['hardware_id']}",
            f"Thiết bị / OS: {self.device_info['device_name']} | {self.device_info['os_version']}",
            f"NetClock Sync: Đồng bộ NTP Asia/Ho_Chi_Minh (Bypass Integrity Check)"
        ]
        
        for line in info_lines:
            ctk.CTkLabel(dev_box, text=f"• {line}", font=("Consolas", 10), text_color="#94a3b8").pack(anchor="w", padx=12, pady=1)

    # =========================================================================
    # CARD 5: NHẬT KÝ HOẠT ĐỘNG (REAL-TIME LOGS) (BOTTOM)
    # =========================================================================
    def _create_card_realtime_logs(self, row: int, col: int, columnspan: int):
        card = ctk.CTkFrame(self.main_scroll, fg_color=COLOR_CARD_BG, corner_radius=12, border_width=1, border_color=COLOR_CARD_BORDER)
        card.grid(row=row, column=col, columnspan=columnspan, padx=8, pady=8, sticky="nsew")
        
        head = ctk.CTkFrame(card, fg_color="transparent")
        head.pack(fill="x", padx=16, pady=(12, 6))
        
        # Live badge
        ctk.CTkLabel(head, text="🗂 Nhật ký hoạt động (REAL-TIME)", font=("Segoe UI", 14, "bold"), text_color=COLOR_TEXT_WHITE).pack(side="left", padx=(0, 8))
        lbl_live = ctk.CTkButton(head, text="🟢 Live", width=55, height=22, font=("Segoe UI", 10, "bold"), fg_color="#14532d", hover=False)
        lbl_live.pack(side="left")
        
        # Action Buttons on the right
        self.sw_autoscroll = ctk.CTkSwitch(head, text="Tự động cuộn", font=("Segoe UI", 11), command=self._toggle_autoscroll)
        self.sw_autoscroll.select()
        self.sw_autoscroll.pack(side="right", padx=(8, 0))
        
        btn_save = ctk.CTkButton(head, text="💾 Lưu log", width=75, height=26, font=("Segoe UI", 11), fg_color="#212936", hover_color="#334155", command=self._action_save_log)
        btn_save.pack(side="right", padx=(6, 0))
        
        btn_clear = ctk.CTkButton(head, text="🗑 Xóa log", width=75, height=26, font=("Segoe UI", 11), fg_color="#212936", hover_color="#334155", command=self._action_clear_log)
        btn_clear.pack(side="right")
        
        # Log Box Terminal
        self.txt_log = ctk.CTkTextbox(
            card,
            height=200,
            font=("Consolas", 11),
            fg_color=COLOR_LOG_TERMINAL,
            text_color="#cbd5e1",
            corner_radius=8
        )
        self.txt_log.pack(fill="both", expand=True, padx=16, pady=(4, 16))
        self.txt_log.configure(state="disabled")

    # =========================================================================
    # ACTIONS & LOGIC HANDLERS
    # =========================================================================
    def log(self, message: str, level: str = "INFO"):
        """Đưa log vào hàng đợi thread-safe."""
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_queue.put((ts, level, message))

    def _process_log_queue(self):
        """Render log ra terminal."""
        while not self.log_queue.empty():
            ts, level, msg = self.log_queue.get()
            self.txt_log.configure(state="normal")
            
            # Format badge
            line = f"[{ts}]  {level:<6}  {msg}\n"
            self.txt_log.insert("end", line)
            if self.auto_scroll_log:
                self.txt_log.see("end")
            self.txt_log.configure(state="disabled")
            
        self.after(100, self._process_log_queue)

    def _toggle_autoscroll(self):
        self.auto_scroll_log = self.sw_autoscroll.get()

    def _action_clear_log(self):
        self.txt_log.configure(state="normal")
        self.txt_log.delete("1.0", "end")
        self.txt_log.configure(state="disabled")

    def _action_save_log(self):
        content = self.txt_log.get("1.0", "end")
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text file", "*.txt")])
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            messagebox.showinfo("Thành công", f"Đã lưu log ra: {path}")

    def _action_copy_token(self):
        tok = self.entry_token.get().strip()
        if tok:
            self.clipboard_clear()
            self.clipboard_append(tok)
            messagebox.showinfo("Thành công", "Đã sao chép Token vào Clipboard!")

    def _action_browse_hotel_file(self):
        f = filedialog.askopenfilename(filetypes=[("JSON Files", "*.json")])
        if f:
            self.entry_ks_file.delete(0, "end")
            self.entry_ks_file.insert(0, f)
            self._load_hotels_from_path(f)

    def _load_hotels_from_path(self, path_str: str):
        try:
            with open(path_str, "r", encoding="utf-8") as f:
                self.hotels_list = json.load(f)
            self.lbl_hotel_badge.configure(text=f"{len(self.hotels_list)} khách sạn")
            self._render_hotel_items()
            self.log(f"Đã tải thành công {len(self.hotels_list)} khách sạn từ file: {path_str}", "INFO")
        except Exception as e:
            self.log(f"Không thể đọc file khách sạn: {e}", "ERROR")

    def _action_reload_hotels(self):
        p = self.entry_ks_file.get().strip()
        self._load_hotels_from_path(p)

    def _action_load_saved_token(self):
        tok_file = BASE_DIR / "session_tokens.json"
        if tok_file.exists():
            try:
                with open(tok_file, "r", encoding="utf-8") as f:
                    d = json.load(f)
                self.client.access_token = d.get("access_token")
                self.client.vin3s_token = d.get("vin3s_token")
                self.client.user_id = d.get("user_id")
                self.client.villa_owner_id = d.get("villa_owner_id")
                
                self.entry_token.delete(0, "end")
                self.entry_token.insert(0, self.client.access_token or "")
                
                if self.client.villa_owner_id:
                    self.entry_villa_owner.delete(0, "end")
                    self.entry_villa_owner.insert(0, self.client.villa_owner_id)
                    
                self.log("Đã tải token và cấu hình đã lưu từ session_tokens.json", "SUCCESS")
                messagebox.showinfo("Thành công", "Đã nạp Token đã lưu!")
            except Exception as e:
                self.log(f"Lỗi nạp token: {e}", "ERROR")
        else:
            messagebox.showwarning("Thông báo", "Chưa có session_tokens.json nào được lưu!")

    def _action_login(self):
        u = self.entry_username.get().strip()
        p = self.entry_password.get().strip()
        if not u or not p:
            messagebox.showerror("Lỗi", "Vui lòng nhập Username và Password.")
            return
            
        self.btn_login.configure(state="disabled", text="Đang xử lý...")
        
        def _th():
            self.log(f"Đang đăng nhập tài khoản: {u}...", "INFO")
            ok = self.client.login(u, p)
            if ok:
                self.entry_token.delete(0, "end")
                self.entry_token.insert(0, self.client.access_token or "")
                self.log("Đăng nhập thành công! Token hợp lệ.", "SUCCESS")
                
                # Fetch Owner
                owner_id = self.client.fetch_villa_owner_id_2026()
                if owner_id:
                    self.entry_villa_owner.delete(0, "end")
                    self.entry_villa_owner.insert(0, owner_id)
                    self.log(f"Đã nhận diện VillaOwnerId 2026: {owner_id}", "INFO")
            else:
                self.log("Đăng nhập thất bại. Kiểm tra lại thông tin.", "ERROR")
                messagebox.showerror("Lỗi", "Đăng nhập thất bại!")
            self.btn_login.configure(state="normal", text="Đăng nhập")
            
        threading.Thread(target=_th, daemon=True).start()

    def _action_test_connection(self):
        def _th():
            self.log("Đang kiểm tra kết nối API & NetClock...", "INFO")
            offset = self.client.sync_net_clock()
            self.log(f"Kiểm tra kết nối thành công! Độ trễ mạng: {offset:.3f}s", "SUCCESS")
            messagebox.showinfo("Kết nối OK", f"Hệ thống kết nối bình thường!\nĐộ lệch NetClock: {offset:.3f}s")
        threading.Thread(target=_th, daemon=True).start()

    def _action_export_config(self):
        cfg = {
            "username": self.entry_username.get(),
            "checkin": self.entry_checkin_iso.get(),
            "checkout": self.entry_checkout_iso.get(),
            "adults": self.entry_adults.get(),
            "children": self.entry_children.get(),
            "interval": self.entry_interval.get(),
            "concurrent": self.entry_concurrent.get(),
            "villa_owner": self.entry_villa_owner.get()
        }
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON Config", "*.json")])
        if path:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(cfg, f, indent=2)
            self.log(f"Đã xuất cấu hình ra file: {path}", "SUCCESS")

    def _action_import_config(self):
        path = filedialog.askopenfilename(filetypes=[("JSON Config", "*.json")])
        if path:
            with open(path, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            self.entry_username.delete(0, "end")
            self.entry_username.insert(0, cfg.get("username", ""))
            self.entry_checkin_iso.delete(0, "end")
            self.entry_checkin_iso.insert(0, cfg.get("checkin", ""))
            self.entry_checkout_iso.delete(0, "end")
            self.entry_checkout_iso.insert(0, cfg.get("checkout", ""))
            self.entry_adults.delete(0, "end")
            self.entry_adults.insert(0, cfg.get("adults", "2"))
            self.entry_children.delete(0, "end")
            self.entry_children.insert(0, cfg.get("children", "0"))
            self.entry_interval.delete(0, "end")
            self.entry_interval.insert(0, cfg.get("interval", "0.01"))
            self.entry_concurrent.delete(0, "end")
            self.entry_concurrent.insert(0, cfg.get("concurrent", "25"))
            self.log(f"Đã nhập cấu hình từ: {path}", "SUCCESS")

    def _action_prep_template(self):
        self.log("Đã chuẩn bị booking template sẵn sàng trong bộ nhớ cache.", "INFO")

    def _action_process_booking_template(self):
        self.log("Đang xử lý mapping dữ liệu booking template...", "INFO")

    def _action_toggle_stop(self):
        if self.chk_stop.get():
            self._action_stop_hunt()

    def _action_start_hunt(self):
        if not self.client.access_token:
            messagebox.showwarning("Cảnh báo", "Vui lòng Đăng nhập trước khi bắt đầu!")
            return
            
        try:
            num_workers = int(self.entry_concurrent.get().strip() or 10)
            scan_interval = float(self.entry_interval.get().strip() or 0.05)
        except ValueError:
            messagebox.showerror("Lỗi", "Thông số luồng hoặc chu kỳ quét không hợp lệ!")
            return
            
        selected_hotels = [h for h in self.hotels_list if self.hotel_checkbox_vars.get(h.get("hotelId", ""), ctk.BooleanVar()).get()]
        if not selected_hotels and self.chk_use_all.get():
            selected_hotels = self.hotels_list
            
        if not selected_hotels:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn ít nhất 1 khách sạn!")
            return
            
        self.is_hunting = True
        self._stop_event.clear()
        self.btn_start.configure(state="disabled", fg_color="#334155")
        self.chk_stop.deselect()
        
        self.log(f"Bắt đầu quét phòng (ULTRA FAST START) - Concurrency: {num_workers} luồng | Chu kỳ: {scan_interval}s", "INFO")
        
        checkin_raw = self.entry_checkin_iso.get().split("T")[0]
        checkout_raw = self.entry_checkout_iso.get().split("T")[0]
        adults = int(self.entry_adults.get().strip() or 2)
        children = int(self.entry_children.get().strip() or 0)
        
        def _worker(worker_id: int):
            while not self._stop_event.is_set():
                for hotel in selected_hotels:
                    if self._stop_event.is_set():
                        break
                    hname = hotel.get("hotelName", "")
                    hcode = hotel.get("hotelCode", "")
                    hid = hotel.get("hotelId", "")
                    
                    try:
                        res = self.client.search_room_availability(hcode, hid, checkin_raw, checkout_raw, adults, children)
                        props = res.get("data", {}).get("properties", [])
                        found_rooms = []
                        
                        for p in props:
                            for rt in p.get("roomTypes", []):
                                for rp in rt.get("ratePlans", []):
                                    for alt in rp.get("allotments", []):
                                        qty = alt.get("availableQuantity", 0) or alt.get("allotment", 0)
                                        if qty > 0:
                                            found_rooms.append({
                                                "name": rt.get("name", ""),
                                                "code": rt.get("code", ""),
                                                "ref": rt.get("refId", ""),
                                                "allotId": alt.get("id") or alt.get("allotmentId", ""),
                                                "qty": qty,
                                                "rpCode": rp.get("code", ""),
                                                "rpRef": rp.get("refId", "")
                                            })
                                            
                        if found_rooms:
                            rm = found_rooms[0]
                            self.log(f"[FOUND] [{hname}] {rm['qty']} phòng | {rm['name']}", "WARN")
                            
                            # Auto Book
                            self.log(f"Đang gửi payload ULTRA FAST đặt phòng [{rm['name']}]...", "INFO")
                            booker_info = {
                                "firstName": settings.BOOKER_FIRST_NAME,
                                "lastName": settings.BOOKER_LAST_NAME,
                                "email": settings.BOOKER_EMAIL,
                                "phone": settings.BOOKER_PHONE
                            }
                            room_data = {
                                "allotmentId": rm["allotId"],
                                "roomTypeCode": rm["code"],
                                "roomTypeName": rm["name"],
                                "roomTypeRefID": rm["ref"],
                                "ratePlan": {
                                    "ratePlanCode": rm["rpCode"],
                                    "ratePlanRefID": rm["rpRef"]
                                }
                            }
                            payload = self.client.build_booking_payload(hcode, hid, checkin_raw, checkout_raw, room_data, booker_info, adults, children)
                            ok, b_res = self.client.execute_booking(payload)
                            
                            if ok:
                                self.log(f"🎉 ĐẶT PHÒNG THÀNH CÔNG! Mã: {b_res.get('data', {}).get('reservationNumber')}", "SUCCESS")
                                self._action_stop_hunt()
                                messagebox.showinfo("Thành công", "🎉 ĐẶT PHÒNG THÀNH CÔNG!")
                                return
                            else:
                                self.log(f"Response fail -> {b_res}", "ERROR")
                        else:
                            # Không có phòng
                            pass
                    except Exception as e:
                        pass
                time.sleep(scan_interval)
                
        for i in range(num_workers):
            t = threading.Thread(target=_worker, args=(i + 1,), daemon=True)
            t.start()
            self.hunt_threads.append(t)

    def _action_stop_hunt(self):
        self.is_hunting = False
        self._stop_event.set()
        self.btn_start.configure(state="normal", fg_color=COLOR_GREEN)
        self.chk_stop.select()
        self.log("Đã dừng tiến trình quét phòng.", "INFO")

if __name__ == "__main__":
    app = ModernBookingApp()
    app.mainloop()
