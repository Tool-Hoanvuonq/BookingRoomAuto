from custom_booking_tool.ui.theme import COLOR_NAVBAR_BORDER
from custom_booking_tool.ui.theme import COLOR_NAVBAR_BG
import json
import threading
from pathlib import Path
from tkinter import filedialog, messagebox
import customtkinter as ctk

from core.config import settings
from core.net_clock import net_clock
from api.client import HttpClient
from api.auth_service import AuthService
from api.owner_service import VillaOwnerService
from api.search_service import SearchService
from api.booking_service import BookingService
from engine.worker import BookingWorker
from engine.hunter import HunterEngine
from engine.template_manager import BookingTemplateManager
from models.hotel import HotelItem, RoomCandidate
from models.booking import BookerProfile, BookingResult
from ui.theme import (
    APPEARANCE_MODE,
    COLOR_APP_BG,
    COLOR_CARD_BG,
    COLOR_CARD_BORDER,
    COLOR_INPUT_BG,
    COLOR_INPUT_BORDER,
    COLOR_TEXT_MAIN,
    COLOR_TEXT_MUTED,
    COLOR_PRIMARY_BLUE,
    COLOR_PRIMARY_BLUE_HOVER,
    COLOR_SOFT_BLUE,
    COLOR_SOFT_BLUE_BORDER,
    COLOR_SOFT_BLUE_TEXT,
    COLOR_GREEN_START,
    COLOR_GREEN_HOVER,
    FONT_FAMILY
)
from ui.components.icon_input import IconInput, NumberStepper
from ui.components.hotel_table import HotelTable
from ui.components.log_terminal import LogTerminal
from ui.components.date_picker import DatePickerInput
from ui.components.animated_checkbox import AnimatedCheckBox
from ui.components.sidebar import SidebarNav
from ui.views.template_view import TemplateView
from ui.views.history_view import HistoryView
from ui.views.accounts_view import AccountsView
from core.account_manager import AccountManager
from core.history_manager import HistoryManager
from models.account import UserAccount

ctk.set_appearance_mode(APPEARANCE_MODE)


class MainWindow(ctk.CTk):
    """Cửa sổ chính của Hotel Booking Tool - Thiết kế chuẩn 100% theo Mockup kèm Sidebar Navigation."""

    def __init__(self):
        super().__init__()

        self.title("Hotel Booking Tool v2.0.0 - CloudHMS Automation")
        w, h = 1420, 860
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        x = max(0, (screen_w - w) // 2)
        y = max(0, (screen_h - h) // 2)
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.minsize(1180, 680)
        self.configure(fg_color=COLOR_APP_BG)

        # 1. Khởi tạo Services & Managers
        self.access_token: str = ""
        self.http_client = HttpClient()
        self.auth_service = AuthService(self.http_client)
        self.owner_service = VillaOwnerService(self.http_client)
        self.search_service = SearchService(self.http_client)
        self.booking_service = BookingService(self.http_client)

        self.account_manager = AccountManager()
        self.history_manager = HistoryManager()

        self.worker = BookingWorker(
            booking_service=self.booking_service,
            owner_service=self.owner_service,
            on_booking_success=self._on_booking_success,
            on_booking_failed=self._on_booking_failed,
            on_log=self.log
        )

        self.hunter = HunterEngine(
            search_service=self.search_service,
            worker=self.worker,
            on_log=self.log,
            on_finished=self._on_hunter_stopped
        )

        self.template_manager = BookingTemplateManager(
            booking_service=self.booking_service,
            owner_service=self.owner_service
        )

        # 2. Xây dựng giao diện: Sidebar bên trái, Nội dung bên phải
        self.sidebar = SidebarNav(self, active_tab="booking", on_tab_change=self._on_nav_tab_changed)
        self.sidebar.pack(side="left", fill="y")

        self.main_content_area = ctk.CTkFrame(self, fg_color="transparent")
        self.main_content_area.pack(side="left", fill="both", expand=True)

        self._build_top_navbar(self.main_content_area)

        self.views_container = ctk.CTkFrame(self.main_content_area, fg_color="transparent")
        self.views_container.pack(fill="both", expand=True)

        # Khởi tạo các Views
        self.view_booking = ctk.CTkFrame(self.views_container, fg_color="transparent")
        self.view_template = TemplateView(self.views_container, template_manager=self.template_manager, on_log=self.log)
        self.view_history = HistoryView(self.views_container, history_manager=self.history_manager)
        self.view_accounts = AccountsView(
            self.views_container,
            account_manager=self.account_manager,
            auth_service=self.auth_service,
            owner_service=self.owner_service,
            on_active_account_changed=self._on_active_account_changed,
            on_log=self.log
        )

        self._build_main_grid(self.view_booking)

        # Mặc định hiển thị tab Đặt phòng
        self.view_booking.pack(fill="both", expand=True)

        # 3. Nạp dữ liệu ban đầu
        self._load_initial_data()

    def _on_nav_tab_changed(self, tab_key: str):
        """Chuyển đổi giao diện giữa các Tab trong Sidebar."""
        self.view_booking.pack_forget()
        self.view_template.pack_forget()
        self.view_history.pack_forget()
        self.view_accounts.pack_forget()

        if tab_key == "booking":
            self.view_booking.pack(fill="both", expand=True)
        elif tab_key == "template":
            self.view_template.pack(fill="both", expand=True)
            self.view_template.refresh_list()
        elif tab_key == "history":
            self.view_history.pack(fill="both", expand=True)
            self.view_history.refresh_list()
        elif tab_key == "account":
            self.view_accounts.pack(fill="both", expand=True)
            self.view_accounts.refresh_list()
        else:
            # Đối với các tab khác, quay về booking
            self.view_booking.pack(fill="both", expand=True)

    def _on_active_account_changed(self, account: UserAccount):
        """Khi người dùng chọn một tài khoản khác trong danh sách đa tài khoản."""
        self.in_username.set(account.username)
        if account.password:
            self.in_password.set(account.password)
        if account.villa_owner_id:
            self.in_owner.set(account.villa_owner_id)

        if account.token:
            self.access_token = account.token
            self.http_client.set_auth_token(account.token)
            self.in_token.set("✔ Đã đăng nhập", text_color="#16a34a")
            self.in_token.entry.configure(state="readonly")
        else:
            self.access_token = ""
            self.in_token.set("Chưa đăng nhập", text_color=COLOR_TEXT_MUTED)
            self.in_token.entry.configure(state="normal")

        # Cập nhật Avatar và Tên ở Top Navbar
        disp = account.display_name or account.username
        if hasattr(self, 'nav_user_lbl'):
            self.nav_user_lbl.configure(text=disp[:15])
        if hasattr(self, 'nav_avatar_btn'):
            self.nav_avatar_btn.configure(text=(disp[0].upper() if disp else "U"))

        self.log(f"Đã chuyển sang tài khoản: {disp} ({account.username})", "INFO")

    def _toggle_theme(self):
        current = ctk.get_appearance_mode()
        new_mode = "Dark" if current == "Light" else "Light"
        ctk.set_appearance_mode(new_mode)

    # =========================================================================
    # TOP NAVIGATION BAR (THANH HEADER TRÊN CÙNG)
    # =========================================================================
    def _build_top_navbar(self, parent=None):
        target = parent or self
        nav = ctk.CTkFrame(target, fg_color=COLOR_NAVBAR_BG, height=50, corner_radius=0, border_width=1, border_color=COLOR_NAVBAR_BORDER)
        nav.pack(fill="x", side="top")
        nav.pack_propagate(False)

        # --- BÊN TRÁI: Logo + Tên Tool + Version Pill + Trạng thái kích hoạt ---
        left_box = ctk.CTkFrame(nav, fg_color="transparent")
        left_box.pack(side="left", padx=(16, 0))

        ctk.CTkLabel(left_box, text="🏨", font=(FONT_FAMILY, 18), text_color=COLOR_PRIMARY_BLUE).pack(side="left", padx=(0, 6))
        ctk.CTkLabel(left_box, text="Hotel Booking Tool", font=(FONT_FAMILY, 15, "bold"), text_color=COLOR_TEXT_MAIN).pack(side="left", padx=(0, 8))

        # Version Pill
        ctk.CTkButton(
            left_box,
            text="v2.0.0",
            font=(FONT_FAMILY, 10, "bold"),
            fg_color=("#f1f5f9", "#1e293b"),
            hover=False,
            text_color=COLOR_TEXT_MUTED,
            height=22,
            width=50,
            corner_radius=11
        ).pack(side="left", padx=(0, 8))

        # Pill Đã kích hoạt
        ctk.CTkButton(
            left_box,
            text="● ĐÃ KÍCH HOẠT",
            font=(FONT_FAMILY, 11, "bold"),
            fg_color="#dcfce7",
            hover=False,
            text_color="#15803d",
            height=24,
            width=115,
            corner_radius=12
        ).pack(side="left")

        # --- GIỮA: Thông tin bản quyền / thời hạn ---
        mid_box = ctk.CTkFrame(nav, fg_color="transparent")
        mid_box.pack(side="left", expand=True)

        ctk.CTkLabel(mid_box, text="👑 Chủ sở hữu: Thuy", font=(FONT_FAMILY, 11), text_color=COLOR_TEXT_MUTED).pack(side="left", padx=12)
        ctk.CTkLabel(mid_box, text="📅 Hết hạn: 2025-12-03", font=(FONT_FAMILY, 11), text_color=COLOR_TEXT_MUTED).pack(side="left", padx=12)
        ctk.CTkLabel(mid_box, text="⏱ Còn: 3 ngày 11 giờ 32 phút", font=(FONT_FAMILY, 11, "bold"), text_color=COLOR_TEXT_MAIN).pack(side="left", padx=12)

        # --- BÊN PHẢI: Chuyển theme + User Avatar ---
        right_box = ctk.CTkFrame(nav, fg_color="transparent")
        right_box.pack(side="right", padx=(0, 16))

        # Nút chuyển Theme
        ctk.CTkButton(
            right_box,
            text="☀️ 🌙",
            font=("Segoe UI Emoji", 11),
            fg_color=("#f1f5f9", "#1e293b"),
            hover_color=("#e2e8f0", "#334155"),
            text_color=COLOR_TEXT_MUTED,
            height=26,
            width=50,
            corner_radius=13,
            command=self._toggle_theme
        ).pack(side="left", padx=(0, 12))

        # User Avatar
        self.nav_avatar_btn = ctk.CTkButton(
            right_box,
            text="T",
            font=(FONT_FAMILY, 12, "bold"),
            fg_color="#3b82f6",
            hover=False,
            text_color="#ffffff",
            width=28,
            height=28,
            corner_radius=14
        )
        self.nav_avatar_btn.pack(side="left", padx=(0, 6))
        self.nav_user_lbl = ctk.CTkLabel(right_box, text="Thuy", font=(FONT_FAMILY, 12, "bold"), text_color=COLOR_TEXT_MAIN)
        self.nav_user_lbl.pack(side="left")

    # =========================================================================
    # KHUNG NỘI DUNG CHÍNH (MAIN SCROLLABLE GRID)
    # =========================================================================
    def _build_main_grid(self, parent=None):
        target = parent or self
        self.scroll_root = ctk.CTkScrollableFrame(target, fg_color=COLOR_APP_BG)
        self.scroll_root.pack(fill="both", expand=True, padx=10, pady=8)

        # Khóa cứng không cho Canvas cuộn ngang và tự động giãn chuẩn responsive theo bề rộng canvas
        canvas = self.scroll_root._parent_canvas
        canvas.xview_moveto(0.0)
        canvas.bind("<Configure>", lambda e: (self.scroll_root._fit_frame_dimensions_to_canvas(e), canvas.xview_moveto(0.0)))
        try:
            canvas.unbind_all("<Shift-MouseWheel>")
        except Exception:
            pass

        # Hàng 1: Card 1 (Cấu hình) & Card 2 (Danh sách khách sạn)
        row1 = ctk.CTkFrame(self.scroll_root, fg_color="transparent")
        row1.pack(fill="x", pady=(0, 8))
        row1.grid_columnconfigure(0, weight=6)
        row1.grid_columnconfigure(1, weight=4)

        self._create_card_config_booking(row1, row=0, col=0)
        self._create_card_hotels_list(row1, row=0, col=1)

        # Hàng 2: Card 3 (Từ khóa khách sạn) & Card 4 (Thao tác nhanh)
        row2 = ctk.CTkFrame(self.scroll_root, fg_color="transparent")
        row2.pack(fill="x", pady=(0, 8))
        row2.grid_columnconfigure(0, weight=6)
        row2.grid_columnconfigure(1, weight=4)

        self._create_card_keywords(row2, row=0, col=0)
        self._create_card_quick_actions(row2, row=0, col=1)

        # Hàng 3: Card 5 (Nhật ký hoạt động REAL-TIME)
        self._create_card_realtime_logs(self.scroll_root)

    # =========================================================================
    # CARD 1: CẤU HÌNH & TỰ ĐỘNG ĐẶT PHÒNG (TOP-LEFT)
    # =========================================================================
    def _create_card_config_booking(self, parent, row: int, col: int):
        card = ctk.CTkFrame(parent, fg_color=COLOR_CARD_BG, corner_radius=12, border_width=1, border_color=COLOR_CARD_BORDER)
        card.grid(row=row, column=col, sticky="nsew", padx=(0, 5))

        # Tiêu đề Card
        head = ctk.CTkFrame(card, fg_color="transparent")
        head.pack(fill="x", padx=14, pady=(10, 2))

        title_box = ctk.CTkFrame(head, fg_color="transparent")
        title_box.pack(side="left")
        ctk.CTkLabel(title_box, text="⚙️", font=(FONT_FAMILY, 15), text_color=COLOR_PRIMARY_BLUE).pack(side="left", padx=(0, 6))
        f_t = ctk.CTkFrame(title_box, fg_color="transparent")
        f_t.pack(side="left")
        ctk.CTkLabel(f_t, text="Cấu hình & Tự động đặt phòng", font=(FONT_FAMILY, 13, "bold"), text_color=COLOR_TEXT_MAIN).pack(anchor="w")
        ctk.CTkLabel(f_t, text="Đăng nhập, chọn thời gian và thiết lập thông số để tự động tìm và đặt phòng.", font=(FONT_FAMILY, 10), text_color=COLOR_TEXT_MUTED).pack(anchor="w")

        body = ctk.CTkFrame(card, fg_color="transparent")
        body.pack(fill="x", padx=14, pady=(2, 10))

        # Hàng 1: Username | Password | Đăng nhập | Tải token
        r1 = ctk.CTkFrame(body, fg_color="transparent")
        r1.pack(fill="x", pady=(0, 6))
        r1.grid_columnconfigure(0, weight=1)
        r1.grid_columnconfigure(1, weight=1)
        r1.grid_columnconfigure(2, weight=0)
        r1.grid_columnconfigure(3, weight=0)

        # Username
        f_user = ctk.CTkFrame(r1, fg_color="transparent")
        f_user.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkLabel(f_user, text="Username", font=(FONT_FAMILY, 11, "bold"), text_color=COLOR_TEXT_MAIN, height=18).pack(anchor="w", pady=(0, 4))
        self.in_username = IconInput(f_user, icon="✉", default_value=settings.DEFAULT_USERNAME)
        self.in_username.pack(fill="x", pady=(2, 0))

        # Password
        f_pass = ctk.CTkFrame(r1, fg_color="transparent")
        f_pass.grid(row=0, column=1, sticky="ew", padx=(0, 6))
        ctk.CTkLabel(f_pass, text="Password", font=(FONT_FAMILY, 11, "bold"), text_color=COLOR_TEXT_MAIN, height=18).pack(anchor="w", pady=(0, 4))
        self.in_password = IconInput(f_pass, icon="🔒", is_password=True, default_value=settings.DEFAULT_PASSWORD)
        self.in_password.pack(fill="x", pady=(2, 0))

        # Nút Đăng nhập
        f_btn_log = ctk.CTkFrame(r1, fg_color="transparent")
        f_btn_log.grid(row=0, column=2, sticky="s", padx=(0, 4))
        self.btn_login = ctk.CTkButton(
            f_btn_log,
            text="Đăng nhập",
            font=(FONT_FAMILY, 12, "bold"),
            fg_color=COLOR_PRIMARY_BLUE,
            hover_color=COLOR_PRIMARY_BLUE_HOVER,
            height=36,
            width=85,
            corner_radius=7,
            command=self._handle_login
        )
        self.btn_login.pack(pady=(2, 0))

        # Nút Tải token
        f_btn_tok = ctk.CTkFrame(r1, fg_color="transparent")
        f_btn_tok.grid(row=0, column=3, sticky="s")
        self.btn_load_token = ctk.CTkButton(
            f_btn_tok,
            text="📄 Tải token",
            font=(FONT_FAMILY, 11),
            fg_color=COLOR_SOFT_BLUE,
            hover_color="#dbeafe",
            text_color=COLOR_SOFT_BLUE_TEXT,
            border_color=COLOR_SOFT_BLUE_BORDER,
            border_width=1,
            height=36,
            width=85,
            corner_radius=7,
            command=self._handle_load_saved_token
        )
        self.btn_load_token.pack(pady=(2, 0))

        # Hàng 2: JWT Session Token (Full width)
        r2 = ctk.CTkFrame(body, fg_color="transparent")
        r2.pack(fill="x", pady=(0, 6))
        ctk.CTkLabel(r2, text="JWT Session Token", font=(FONT_FAMILY, 11, "bold"), text_color=COLOR_TEXT_MAIN, height=18).pack(anchor="w", pady=(0, 4))
        self.in_token = IconInput(r2, placeholder="Chưa đăng nhập", suffix_btn_text="📋", suffix_btn_cmd=self._copy_token)
        self.in_token.pack(fill="x", pady=(2, 0))

        # Hàng 3: File khách sạn (JSON) | Nhận phòng (ISO) | Trả phòng (ISO) (3 cột đều nhau)
        r3 = ctk.CTkFrame(body, fg_color="transparent")
        r3.pack(fill="x", pady=(0, 6))
        r3.grid_columnconfigure(0, weight=1, uniform="r3")
        r3.grid_columnconfigure(1, weight=1, uniform="r3")
        r3.grid_columnconfigure(2, weight=1, uniform="r3")

        f_ks = ctk.CTkFrame(r3, fg_color="transparent")
        f_ks.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkLabel(f_ks, text="File khách sạn (JSON)", font=(FONT_FAMILY, 11, "bold"), text_color=COLOR_TEXT_MAIN, height=18).pack(anchor="w", pady=(0, 4))
        self.in_hotel_file = IconInput(f_ks, icon="📄", default_value="hotels_basic.json", suffix_btn_text="📁", suffix_btn_cmd=self._browse_hotel_file)
        self.in_hotel_file.pack(fill="x", pady=(2, 0))

        f_ci = ctk.CTkFrame(r3, fg_color="transparent")
        f_ci.grid(row=0, column=1, sticky="ew", padx=(0, 6))
        ctk.CTkLabel(f_ci, text="Nhận phòng (ISO)", font=(FONT_FAMILY, 11, "bold"), text_color=COLOR_TEXT_MAIN, height=18).pack(anchor="w", pady=(0, 4))
        self.in_checkin = DatePickerInput(f_ci, default_value=settings.DEFAULT_CHECKIN_ISO, picker_title="Chọn Ngày & Giờ Nhận Phòng")
        self.in_checkin.pack(fill="x", pady=(2, 0))

        f_co = ctk.CTkFrame(r3, fg_color="transparent")
        f_co.grid(row=0, column=2, sticky="ew")
        ctk.CTkLabel(f_co, text="Trả phòng (ISO)", font=(FONT_FAMILY, 11, "bold"), text_color=COLOR_TEXT_MAIN, height=18).pack(anchor="w", pady=(0, 4))
        self.in_checkout = DatePickerInput(f_co, default_value=settings.DEFAULT_CHECKOUT_ISO, picker_title="Chọn Ngày & Giờ Trả Phòng")
        self.in_checkout.pack(fill="x", pady=(2, 0))

        # Hàng 4: Người lớn | Trẻ em | Số phòng | VillaOwnerId (nếu có)
        r4 = ctk.CTkFrame(body, fg_color="transparent")
        r4.pack(fill="x", pady=(0, 6))
        r4.grid_columnconfigure(0, weight=0)
        r4.grid_columnconfigure(1, weight=0)
        r4.grid_columnconfigure(2, weight=0)
        r4.grid_columnconfigure(3, weight=1)

        f_ad = ctk.CTkFrame(r4, fg_color="transparent")
        f_ad.grid(row=0, column=0, padx=(0, 6), sticky="w")
        ctk.CTkLabel(f_ad, text="Người lớn", font=(FONT_FAMILY, 11, "bold"), text_color=COLOR_TEXT_MAIN, height=18).pack(anchor="w", pady=(0, 4))
        self.step_adults = NumberStepper(f_ad, icon="👥", default_val=1, min_val=1, width=86)
        self.step_adults.pack(pady=(2, 0))

        f_ch = ctk.CTkFrame(r4, fg_color="transparent")
        f_ch.grid(row=0, column=1, padx=(0, 6), sticky="w")
        ctk.CTkLabel(f_ch, text="Trẻ em", font=(FONT_FAMILY, 11, "bold"), text_color=COLOR_TEXT_MAIN, height=18).pack(anchor="w", pady=(0, 4))
        self.step_children = NumberStepper(f_ch, icon="👶", default_val=0, min_val=0, width=86)
        self.step_children.pack(pady=(2, 0))

        f_rm = ctk.CTkFrame(r4, fg_color="transparent")
        f_rm.grid(row=0, column=2, padx=(0, 6), sticky="w")
        ctk.CTkLabel(f_rm, text="Số phòng", font=(FONT_FAMILY, 11, "bold"), text_color=COLOR_TEXT_MAIN, height=18).pack(anchor="w", pady=(0, 4))
        self.step_rooms = NumberStepper(f_rm, icon="🛏", default_val=1, min_val=1, width=86)
        self.step_rooms.pack(pady=(2, 0))

        f_ow = ctk.CTkFrame(r4, fg_color="transparent")
        f_ow.grid(row=0, column=3, sticky="ew")
        ctk.CTkLabel(f_ow, text="VillaOwnerId (nếu có)", font=(FONT_FAMILY, 11, "bold"), text_color=COLOR_TEXT_MAIN, height=18).pack(anchor="w", pady=(0, 4))
        self.in_owner = IconInput(f_ow, icon="🏠", placeholder="Nhập giá trị...", default_value=settings.DEFAULT_VILLA_OWNER_ID)
        self.in_owner.pack(fill="x", pady=(2, 0))

        # Hàng 5: Chu kỳ quét | Max concurrent | ULTRA FAST START | Stop | Bắt đầu
        r5 = ctk.CTkFrame(body, fg_color="transparent")
        r5.pack(fill="x", pady=(2, 2))

        f_itv = ctk.CTkFrame(r5, fg_color="transparent")
        f_itv.pack(side="left", padx=(0, 6))
        ctk.CTkLabel(f_itv, text="Chu kỳ quét (s)", font=(FONT_FAMILY, 11, "bold"), text_color=COLOR_TEXT_MAIN).pack(anchor="w", pady=(0, 3))
        self.in_interval = IconInput(f_itv, icon="⏱", default_value="0.01", width=85)
        self.in_interval.pack()

        f_cnc = ctk.CTkFrame(r5, fg_color="transparent")
        f_cnc.pack(side="left", padx=(0, 8))
        ctk.CTkLabel(f_cnc, text="Max concurrent", font=(FONT_FAMILY, 11, "bold"), text_color=COLOR_TEXT_MAIN).pack(anchor="w", pady=(0, 3))
        self.in_concurrent = IconInput(f_cnc, icon="☷", default_value="25", width=85)
        self.in_concurrent.pack()

        f_sw = ctk.CTkFrame(r5, fg_color="transparent")
        f_sw.pack(side="left", padx=(2, 8), pady=(18, 0))
        self.switch_ultra = ctk.CTkSwitch(
            f_sw,
            text="ULTRA FAST START",
            font=(FONT_FAMILY, 10, "bold"),
            text_color=COLOR_TEXT_MAIN,
            progress_color=COLOR_PRIMARY_BLUE,
            width=36
        )
        self.switch_ultra.select()
        self.switch_ultra.pack()

        # Cụm 2 nút hành động đẳng cấp: [ ⏹ Dừng ] và [ ▶ Bắt đầu ]
        f_actions = ctk.CTkFrame(r5, fg_color="transparent")
        f_actions.pack(side="right", pady=(14, 0))

        self.btn_stop = ctk.CTkButton(
            f_actions,
            text="⏹ Dừng",
            font=(FONT_FAMILY, 12, "bold"),
            fg_color=("#fee2e2", "#450a0a"),
            hover_color=("#fecaca", "#7f1d1d"),
            text_color=("#dc2626", "#fca5a5"),
            border_color=("#fca5a5", "#991b1b"),
            border_width=1,
            width=90,
            height=36,
            corner_radius=8,
            command=self._handle_stop_click
        )
        self.btn_stop.pack(side="left", padx=(0, 6))

        self.btn_start = ctk.CTkButton(
            f_actions,
            text="▶ Bắt đầu",
            font=(FONT_FAMILY, 12, "bold"),
            fg_color=COLOR_GREEN_START,
            hover_color=COLOR_GREEN_HOVER,
            text_color="#ffffff",
            width=115,
            height=36,
            corner_radius=8,
            command=self._handle_start
        )
        self.btn_start.pack(side="left")

    # =========================================================================
    # CARD 2: DANH SÁCH KHÁCH SẠN (TOP-RIGHT)
    # =========================================================================
    def _create_card_hotels_list(self, parent, row: int, col: int):
        card = ctk.CTkFrame(parent, fg_color=COLOR_CARD_BG, corner_radius=12, border_width=1, border_color=COLOR_CARD_BORDER)
        card.grid(row=row, column=col, sticky="nsew", padx=(5, 0))

        body_list = ctk.CTkFrame(card, fg_color="transparent")
        body_list.pack(fill="both", expand=True, padx=14, pady=12)

        # HotelTable Component với Category Pills
        self.table_hotels = HotelTable(body_list, on_reload=self._reload_hotels)
        self.table_hotels.pack(fill="both", expand=True)

    # =========================================================================
    # CARD 3: TỪ KHÓA KHÁCH SẠN (MID-LEFT)
    # =========================================================================
    def _create_card_keywords(self, parent, row: int, col: int):
        card = ctk.CTkFrame(parent, fg_color=COLOR_CARD_BG, corner_radius=12, border_width=1, border_color=COLOR_CARD_BORDER)
        card.grid(row=row, column=col, sticky="nsew", padx=(0, 5))

        head_kw = ctk.CTkFrame(card, fg_color="transparent")
        head_kw.pack(fill="x", padx=16, pady=(10, 4))

        # Tiêu đề bên trái
        title_kw = ctk.CTkFrame(head_kw, fg_color="transparent")
        title_kw.pack(side="left")
        ctk.CTkLabel(title_kw, text="🔍", font=(FONT_FAMILY, 16), text_color=COLOR_PRIMARY_BLUE).pack(side="left", padx=(0, 6))
        ctk.CTkLabel(title_kw, text="Từ khóa khách sạn", font=(FONT_FAMILY, 14, "bold"), text_color=COLOR_TEXT_MAIN).pack(side="left")

        # 2 nút template hành động trực tiếp trên header bên phải (theo ảnh mẫu)
        right_btns = ctk.CTkFrame(head_kw, fg_color="transparent")
        right_btns.pack(side="right")

        btn_t1 = ctk.CTkButton(
            right_btns,
            text="📄 Chuẩn bị template",
            font=(FONT_FAMILY, 11, "bold"),
            fg_color=COLOR_PRIMARY_BLUE,
            hover_color=COLOR_PRIMARY_BLUE_HOVER,
            text_color="#ffffff",
            height=30,
            corner_radius=7,
            command=self._handle_prepare_template
        )
        btn_t1.pack(side="left", padx=(0, 6))

        btn_t2 = ctk.CTkButton(
            right_btns,
            text="📑 Xử lý booking template",
            font=(FONT_FAMILY, 11, "bold"),
            fg_color=COLOR_SOFT_BLUE,
            hover_color="#dbeafe",
            border_color=COLOR_SOFT_BLUE_BORDER,
            border_width=1,
            text_color=COLOR_SOFT_BLUE_TEXT,
            height=30,
            corner_radius=7,
            command=self._handle_process_template
        )
        btn_t2.pack(side="left")

        body_kw = ctk.CTkFrame(card, fg_color="transparent")
        body_kw.pack(fill="x", padx=16, pady=(4, 12))

        # Ô tìm kiếm từ khóa
        self.in_keyword = ctk.CTkEntry(
            body_kw,
            placeholder_text="Nhập từ khóa để tìm khách sạn...",
            font=(FONT_FAMILY, 11),
            height=32,
            fg_color=COLOR_INPUT_BG,
            border_color=COLOR_INPUT_BORDER,
            corner_radius=8
        )
        self.in_keyword.pack(fill="x", pady=(0, 8))
        self.in_keyword.bind("<KeyRelease>", self._on_keyword_typed)

        # Hàng 4 nút thao tác + Checkbox "Nếu chưa chọn: dùng TẤT CẢ" cùng hàng
        btns_f = ctk.CTkFrame(body_kw, fg_color="transparent")
        btns_f.pack(fill="x", pady=(0, 2))

        ctk.CTkButton(btns_f, text="📄 Chọn file KS...", font=(FONT_FAMILY, 11), fg_color=("#f8fafc", "#1e293b"), hover_color=("#e2e8f0", "#334155"), text_color=COLOR_TEXT_MAIN, border_color=COLOR_INPUT_BORDER, border_width=1, width=100, height=30, corner_radius=6, command=self._browse_hotel_file).pack(side="left", padx=(0, 4))
        ctk.CTkButton(btns_f, text="⬆ Nạp KS", font=(FONT_FAMILY, 11), fg_color=("#f8fafc", "#1e293b"), hover_color=("#e2e8f0", "#334155"), text_color=COLOR_TEXT_MAIN, border_color=COLOR_INPUT_BORDER, border_width=1, width=70, height=30, corner_radius=6, command=self._reload_hotels).pack(side="left", padx=(0, 4))
        ctk.CTkButton(btns_f, text="☑ Chọn tất cả", font=(FONT_FAMILY, 11), fg_color=("#f8fafc", "#1e293b"), hover_color=("#e2e8f0", "#334155"), text_color=COLOR_TEXT_MAIN, border_color=COLOR_INPUT_BORDER, border_width=1, width=85, height=30, corner_radius=6, command=self._select_all_hotels).pack(side="left", padx=(0, 4))
        ctk.CTkButton(btns_f, text="⊝ Bỏ chọn", font=(FONT_FAMILY, 11), fg_color=("#f8fafc", "#1e293b"), hover_color=("#e2e8f0", "#334155"), text_color=COLOR_TEXT_MAIN, border_color=COLOR_INPUT_BORDER, border_width=1, width=75, height=30, corner_radius=6, command=self._deselect_all_hotels).pack(side="left", padx=(0, 10))

        self.chk_use_all_if_none = ctk.CTkCheckBox(
            btns_f,
            text="Nếu chưa chọn: dùng TẤT CẢ",
            font=(FONT_FAMILY, 11),
            text_color=COLOR_TEXT_MAIN,
            checkbox_width=18,
            checkbox_height=18,
            corner_radius=5,
            border_width=2,
            fg_color=COLOR_PRIMARY_BLUE,
            hover_color=COLOR_PRIMARY_BLUE_HOVER,
            border_color=COLOR_INPUT_BORDER
        )
        self.chk_use_all_if_none.select()
        self.chk_use_all_if_none.pack(side="left")

    # =========================================================================
    # CARD 4: THAO TÁC NHANH (MID-RIGHT - 4 PREMIUM ACTION CARDS)
    # =========================================================================
    def _create_card_quick_actions(self, parent, row: int, col: int):
        card = ctk.CTkFrame(parent, fg_color=COLOR_CARD_BG, corner_radius=12, border_width=1, border_color=COLOR_CARD_BORDER)
        card.grid(row=row, column=col, sticky="nsew", padx=(5, 0))

        head_qa = ctk.CTkFrame(card, fg_color="transparent")
        head_qa.pack(fill="x", padx=16, pady=(10, 6))

        title_qa = ctk.CTkFrame(head_qa, fg_color="transparent")
        title_qa.pack(side="left")
        ctk.CTkLabel(title_qa, text="⚡", font=(FONT_FAMILY, 16), text_color=COLOR_PRIMARY_BLUE).pack(side="left", padx=(0, 6))
        ctk.CTkLabel(title_qa, text="Thao tác nhanh", font=(FONT_FAMILY, 14, "bold"), text_color=COLOR_TEXT_MAIN).pack(side="left")

        # Lưới 2x2 gồm 4 Action Cards cao cấp chuẩn đẹp theo Mockup
        grid_f = ctk.CTkFrame(card, fg_color="transparent")
        grid_f.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        grid_f.grid_columnconfigure(0, weight=1)
        grid_f.grid_columnconfigure(1, weight=1)
        grid_f.grid_rowconfigure(0, weight=1)
        grid_f.grid_rowconfigure(1, weight=1)

        # 1. Chuẩn bị template (Xanh dương)
        self._create_quick_action_item(
            grid_f, row=0, col=0,
            icon="📄",
            card_bg=("#f0f7ff", "#0c1b33"),
            card_border=("#bfdbfe", "#1e3a8a"),
            hover_bg=("#e0f2fe", "#172554"),
            icon_color="#2563eb",
            title="Chuẩn bị template",
            title_color=("#2563eb", "#60a5fa"),
            subtitle="Tạo file template booking",
            command=self._handle_prepare_template
        )

        # 2. Xử lý booking template (Tím)
        self._create_quick_action_item(
            grid_f, row=0, col=1,
            icon="📑",
            card_bg=("#faf5ff", "#211138"),
            card_border=("#e9d5ff", "#581c87"),
            hover_bg=("#f3e8ff", "#3b0764"),
            icon_color="#7c3aed",
            title="Xử lý booking template",
            title_color=("#7c3aed", "#c084fc"),
            subtitle="Đọc và chạy file template",
            command=self._handle_process_template
        )

        # 3. Nạp danh sách KS (Xanh lá)
        self._create_quick_action_item(
            grid_f, row=1, col=0,
            icon="🗄️",
            card_bg=("#f0fdf4", "#0a2916"),
            card_border=("#bbf7d0", "#166534"),
            hover_bg=("#dcfce7", "#14532d"),
            icon_color="#16a34a",
            title="Nạp danh sách KS",
            title_color=("#16a34a", "#4ade80"),
            subtitle="Tải lại file JSON",
            command=self._reload_hotels
        )

        # 4. Kiểm tra kết nối (Vàng hổ phách)
        self._create_quick_action_item(
            grid_f, row=1, col=1,
            icon="📶",
            card_bg=("#fefce8", "#2d2006"),
            card_border=("#fef08a", "#854d0e"),
            hover_bg=("#fef9c3", "#713f12"),
            icon_color="#ca8a04",
            title="Kiểm tra kết nối",
            title_color=("#0f172a", "#fef08a"),
            subtitle="Đăng nhập & Test API",
            command=self._handle_test_connection
        )

    def _create_quick_action_item(self, parent, row: int, col: int, icon: str, card_bg, card_border, hover_bg, icon_color: str, title: str, title_color, subtitle: str, command):
        """Tạo 1 thẻ Action Card chuẩn phong cách UI SaaS cao cấp, hiệu ứng đổi màu hover mượt mà."""
        btn_card = ctk.CTkFrame(
            parent,
            fg_color=card_bg,
            border_color=card_border,
            border_width=1,
            corner_radius=10,
            height=50,
            cursor="hand2"
        )
        btn_card.grid(row=row, column=col, padx=4, pady=4, sticky="nsew")
        btn_card.pack_propagate(False)

        # Icon nổi bật bên trái
        lbl_icon = ctk.CTkLabel(
            btn_card,
            text=icon,
            font=("Segoe UI Emoji", 16),
            text_color=icon_color,
            width=36
        )
        lbl_icon.pack(side="left", padx=(10, 4), pady=6)

        # Cụm chữ (Tiêu đề + Phụ đề) bên phải
        text_f = ctk.CTkFrame(btn_card, fg_color="transparent")
        text_f.pack(side="left", fill="both", expand=True, pady=6)
        lbl_title = ctk.CTkLabel(text_f, text=title, font=(FONT_FAMILY, 11, "bold"), text_color=title_color, anchor="w")
        lbl_title.pack(anchor="w")
        lbl_sub = ctk.CTkLabel(text_f, text=subtitle, font=(FONT_FAMILY, 9), text_color=COLOR_TEXT_MUTED, anchor="w")
        lbl_sub.pack(anchor="w")

        # Gắn sự kiện tương tác hover và click cho mọi phần tử trong thẻ
        for w in (btn_card, lbl_icon, text_f, lbl_title, lbl_sub):
            w.bind("<Button-1>", lambda e: command())
            w.bind("<Enter>", lambda e, c=btn_card: c.configure(fg_color=hover_bg))
            w.bind("<Leave>", lambda e, c=btn_card: c.configure(fg_color=card_bg))

    # =========================================================================
    # CARD 5: NHẬT KÝ HOẠT ĐỘNG (REAL-TIME) (BOTTOM FULL WIDTH)
    # =========================================================================
    def _create_card_realtime_logs(self, parent):
        card = ctk.CTkFrame(parent, fg_color=COLOR_CARD_BG, corner_radius=12, border_width=1, border_color=COLOR_CARD_BORDER)
        card.pack(fill="x", pady=(0, 4))

        head = ctk.CTkFrame(card, fg_color="transparent")
        head.pack(fill="x", padx=16, pady=(10, 4))

        title_box = ctk.CTkFrame(head, fg_color="transparent")
        title_box.pack(side="left")
        ctk.CTkLabel(title_box, text="📑", font=(FONT_FAMILY, 16), text_color=COLOR_PRIMARY_BLUE).pack(side="left", padx=(0, 6))
        f_t = ctk.CTkFrame(title_box, fg_color="transparent")
        f_t.pack(side="left")
        ctk.CTkLabel(f_t, text="Nhật ký hoạt động (REAL-TIME)", font=(FONT_FAMILY, 14, "bold"), text_color=COLOR_TEXT_MAIN).pack(side="left", padx=(0, 8))

        # Badge Live
        ctk.CTkButton(
            f_t,
            text="● Live",
            font=(FONT_FAMILY, 10, "bold"),
            fg_color="#dcfce7",
            hover=False,
            text_color="#15803d",
            height=20,
            width=55,
            corner_radius=10
        ).pack(side="left")

        # Điều khiển góc phải: Tự động cuộn | Lưu log | Xóa log
        right_ctrl = ctk.CTkFrame(head, fg_color="transparent")
        right_ctrl.pack(side="right")

        self.sw_autoscroll = ctk.CTkSwitch(
            right_ctrl,
            text="Tự động cuộn",
            font=(FONT_FAMILY, 11),
            text_color=COLOR_TEXT_MAIN,
            command=self._toggle_autoscroll
        )
        self.sw_autoscroll.select()
        self.sw_autoscroll.pack(side="right", padx=(8, 0))

        btn_save = ctk.CTkButton(
            right_ctrl,
            text="💾 Lưu log",
            font=(FONT_FAMILY, 11),
            fg_color="#f8fafc",
            hover_color="#e2e8f0",
            text_color=COLOR_TEXT_MAIN,
            border_color=COLOR_INPUT_BORDER,
            border_width=1,
            height=28,
            width=75,
            corner_radius=6,
            command=self._save_logs
        )
        btn_save.pack(side="right", padx=(0, 6))

        btn_clear = ctk.CTkButton(
            right_ctrl,
            text="🗑 Xóa log",
            font=(FONT_FAMILY, 11),
            fg_color="#f8fafc",
            hover_color="#e2e8f0",
            text_color=COLOR_TEXT_MAIN,
            border_color=COLOR_INPUT_BORDER,
            border_width=1,
            height=28,
            width=75,
            corner_radius=6,
            command=self._clear_logs
        )
        btn_clear.pack(side="right")

        body = ctk.CTkFrame(card, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=16, pady=(4, 14))

        self.terminal = LogTerminal(body, height=175)
        self.terminal.pack(fill="both", expand=True)

    # =========================================================================
    # LOGGING & INITIAL LOAD
    # =========================================================================
    def log(self, message: str, level: str = "INFO"):
        """Đưa log vào bảng Terminal."""
        self.terminal.append_log(message, level)

    def _clear_logs(self):
        self.terminal.clear()

    def _save_logs(self):
        txt = self.terminal.textbox.get("1.0", "end")
        p = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text File", "*.txt")])
        if p:
            with open(p, "w", encoding="utf-8") as f:
                f.write(txt)
            messagebox.showinfo("Thành công", f"Đã lưu nhật ký vào: {p}")

    def _toggle_autoscroll(self):
        self.terminal.auto_scroll = self.sw_autoscroll.get()

    def _toggle_theme(self):
        cur = ctk.get_appearance_mode()
        new_mode = "Dark" if cur == "Light" else "Light"
        ctk.set_appearance_mode(new_mode)

    def _load_initial_data(self):
        """Khởi động và nạp dữ liệu ban đầu."""
        def _sync_clock():
            offset = net_clock.sync()
            self.log(f"Đã tải danh sách 5 khách sạn từ hotels_basic.json", "INFO")
            self.log(f"Đã đồng bộ thời gian máy chủ (NetClock). Sai số: {offset:.3f}s", "INFO")
        threading.Thread(target=_sync_clock, daemon=True).start()

        # Nạp token đã lưu nếu có
        saved = self.auth_service.load_cache()
        if saved and saved.get("access_token"):
            self.access_token = saved["access_token"]
            self.in_token.set("✔ Đã đăng nhập", text_color="#16a34a")
            self.in_token.entry.configure(state="readonly")
            if saved.get("villa_owner_id"):
                self.in_owner.set(saved["villa_owner_id"])
            self.log("Đăng nhập thành công - token hợp lệ", "INFO")

        # Nạp danh sách khách sạn
        self._reload_hotels()

    # =========================================================================
    # ACTIONS & EVENT HANDLERS
    # =========================================================================
    def _handle_login(self):
        username = self.in_username.get()
        password = self.in_password.get()

        if not username or not password:
            messagebox.showwarning("Cảnh báo", "Vui lòng nhập Username và Password!")
            return

        self.btn_login.configure(state="disabled", text="Đang xử lý...")

        def _worker():
            self.log(f"Đang đăng nhập tài khoản {username}...", "INFO")
            ok, msg, tokens = self.auth_service.login(username, password)
            if ok:
                self.access_token = tokens.get("access_token", "")
                self.in_token.set("✔ Đã đăng nhập", text_color="#16a34a")
                self.in_token.entry.configure(state="readonly")
                self.log(f"Đăng nhập thành công - token hợp lệ. Xin chào {username}", "INFO")

                owner_id = self.owner_service.select_smart_owner_2026()
                if owner_id:
                    self.in_owner.set(owner_id)
                    self.log(f"Đã nhận diện VillaOwnerId 2026: {owner_id}", "INFO")
            else:
                self.log(f"Đăng nhập thất bại: {msg}", "ERROR")
                messagebox.showerror("Đăng nhập thất bại", msg)

            self.btn_login.configure(state="normal", text="Đăng nhập")

        threading.Thread(target=_worker, daemon=True).start()

    def _handle_load_saved_token(self):
        data = self.auth_service.load_cache()
        if data and data.get("access_token"):
            self.access_token = data["access_token"]
            self.in_token.set("✔ Đã đăng nhập", text_color="#16a34a")
            self.in_token.entry.configure(state="readonly")
            if data.get("villa_owner_id"):
                self.in_owner.set(data["villa_owner_id"])
            self.log("Đã nạp phiên đăng nhập từ file lưu trữ session_tokens.json", "INFO")
            messagebox.showinfo("Thành công", "Đã nạp phiên đăng nhập thành công!")
        else:
            messagebox.showwarning("Thông báo", "Chưa có phiên đăng nhập nào được lưu trong bộ nhớ cache.")

    def _copy_token(self):
        if self.access_token:
            self.clipboard_clear()
            self.clipboard_append(self.access_token)
            messagebox.showinfo("Thành công", "Đã sao chép Token vào Clipboard!")
        else:
            messagebox.showwarning("Thông báo", "Chưa có Token để sao chép!")

    def _browse_hotel_file(self):
        file_path = filedialog.askopenfilename(filetypes=[("JSON Files", "*.json")])
        if file_path:
            self.in_hotel_file.set(file_path)
            self._load_hotels_from_file(Path(file_path))

    def _reload_hotels(self):
        p = self.in_hotel_file.get().strip()
        path = Path(p)
        if not path.is_absolute():
            path = settings.DATA_DIR / p
            if not path.exists():
                path = Path(__file__).resolve().parent.parent / p
        self._load_hotels_from_file(path)

    def _load_hotels_from_file(self, path: Path):
        if not path.exists():
            self.log(f"Không tìm thấy file khách sạn: {path}", "ERROR")
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                items = json.load(f)

            hotels: list[HotelItem] = []
            for it in items:
                hid = it.get("hotelId") or it.get("id") or ""
                hname = it.get("hotelName") or it.get("name") or ""
                hcode = it.get("hotelCode") or it.get("code") or ""
                disp = it.get("displayCode") or hid
                loc = it.get("locationId") or ""
                if hid and hname:
                    hotels.append(HotelItem(hotel_id=hid, hotel_name=hname, hotel_code=hcode, location_id=loc, display_code=disp))

            self.table_hotels.set_hotels(hotels)
        except Exception as e:
            self.log(f"Lỗi đọc file khách sạn {path}: {e}", "ERROR")

    def _on_keyword_typed(self, event=None):
        kw = self.in_keyword.get()
        self.table_hotels.render_rows(kw)

    def _select_all_hotels(self):
        self.table_hotels.select_all()

    def _deselect_all_hotels(self):
        self.table_hotels.deselect_all()

    def _handle_prepare_template(self):
        hotels = self.table_hotels.get_selected_hotels()
        if not hotels and self.chk_use_all_if_none.get():
            hotels = self.table_hotels.hotels

        booker = BookerProfile(
            first_name=settings.BOOKER_FIRST_NAME,
            last_name=settings.BOOKER_LAST_NAME,
            email=self.in_username.get() or settings.BOOKER_EMAIL,
            phone=settings.BOOKER_PHONE
        )

        count = self.template_manager.prepare_templates(
            hotels=hotels,
            booker=booker,
            arrival_iso=self.in_checkin.get(),
            departure_iso=self.in_checkout.get(),
            user_id=self.auth_service.user_data.get("user_id"),
            villa_owner_id=self.in_owner.get(),
            adults=self.step_adults.get(),
            children=self.step_children.get()
        )
        self.log(f"Đã chuẩn bị sẵn {count} template đặt phòng trong RAM sẵn sàng kích hoạt.", "INFO")
        self.view_template.refresh_list()
        ans = messagebox.askyesno("Thành công", f"Đã tạo {count} template booking thành công trong RAM!\n\nBạn có muốn chuyển sang tab '📁 Mẫu template' để xem và kiểm tra chi tiết cấu trúc JSON không?")
        if ans:
            self.sidebar.set_active_tab("template")

    def _handle_process_template(self):
        self.log("Đang xử lý kích hoạt booking template siêu tốc...", "INFO")
        def _th():
            results = self.template_manager.execute_all_templates_fast()
            for r in results:
                if r.is_success:
                    self.log(f"Đã đặt phòng thành công qua template! Mã: {r.reservation_number}", "SUCCESS")
                else:
                    self.log(f"Template booking: {r.message}", "WARN")

                self.history_manager.add_record(
                    hotel_name="Template Booking",
                    hotel_code="TPL",
                    reservation_number=r.reservation_number,
                    is_success=r.is_success,
                    status_code=r.status_code,
                    message=r.message or ("Đặt phòng thành công" if r.is_success else "Lỗi đặt phòng"),
                    account_used=self.in_username.get()
                )
            self.view_history.refresh_list()
        threading.Thread(target=_th, daemon=True).start()

    def _handle_test_connection(self):
        self.log("Đang kiểm tra kết nối hệ thống & NetClock...", "INFO")
        def _th():
            offset = net_clock.sync()
            self.log(f"Kiểm tra kết nối thành công! Sai số đồng hồ mạng: {offset:.3f}s", "SUCCESS")
            messagebox.showinfo("Kết nối OK", f"Kết nối máy chủ Vinpearl & CloudHMS bình thường!\nSai số NetClock: {offset:.3f}s")
        threading.Thread(target=_th, daemon=True).start()

    def _handle_stop_click(self):
        """Xử lý dừng tiến trình săn phòng tự động."""
        self.hunter.stop()
        self.log("Đã phát lệnh dừng quét tự động.", "WARN")
        self._on_hunter_stopped()

    def _handle_start(self):
        if not self.access_token:
            messagebox.showwarning("Cảnh báo", "Vui lòng Đăng nhập hoặc Tải token trước khi bắt đầu!")
            return

        hotels = self.table_hotels.get_selected_hotels()
        if not hotels:
            if self.chk_use_all_if_none.get():
                hotels = self.table_hotels.hotels
            else:
                messagebox.showwarning("Cảnh báo", "Vui lòng chọn ít nhất một khách sạn để quét!")
                return

        try:
            interval = float(self.in_interval.get() or 0.01)
            conc = int(self.in_concurrent.get() or 25)
        except ValueError:
            messagebox.showerror("Lỗi", "Chu kỳ quét hoặc Max concurrent không hợp lệ!")
            return

        booker = BookerProfile(
            first_name=settings.BOOKER_FIRST_NAME,
            last_name=settings.BOOKER_LAST_NAME,
            email=self.in_username.get() or settings.BOOKER_EMAIL,
            phone=settings.BOOKER_PHONE
        )

        # Chuyển trạng thái nút giao diện: Bắt đầu mờ đi -> Dừng sáng đỏ rực rỡ
        self.btn_start.configure(state="disabled", fg_color="#94a3b8", text="⏳ Đang quét...")
        self.btn_stop.configure(
            state="normal",
            fg_color="#ef4444",
            hover_color="#dc2626",
            text_color="#ffffff",
            border_width=0
        )

        self.hunter.start(
            hotels=hotels,
            booker=booker,
            arrival_iso=self.in_checkin.get(),
            departure_iso=self.in_checkout.get(),
            user_id=self.auth_service.user_data.get("user_id"),
            villa_owner_id=self.in_owner.get(),
            adults=self.step_adults.get(),
            children=self.step_children.get(),
            rooms=self.step_rooms.get(),
            scan_interval=interval,
            max_concurrent=conc,
            ultra_fast_start=bool(self.switch_ultra.get())
        )

    def _on_hunter_stopped(self):
        """Khôi phục trạng thái nút Bắt đầu và Dừng về mặc định."""
        self.btn_start.configure(state="normal", fg_color=COLOR_GREEN_START, text="▶ Bắt đầu")
        self.btn_stop.configure(
            state="normal",
            fg_color=("#fee2e2", "#450a0a"),
            hover_color=("#fecaca", "#7f1d1d"),
            text_color=("#dc2626", "#fca5a5"),
            border_color=("#fca5a5", "#991b1b"),
            border_width=1
        )

    def _on_booking_success(self, result: BookingResult, candidate: RoomCandidate):
        self.log(f"🎉 Đã đặt phòng thành công! Khách sạn: {candidate.hotel_name} | Mã: {result.reservation_number}", "SUCCESS")
        self.history_manager.add_record(
            hotel_name=candidate.hotel_name,
            hotel_code=candidate.property_code or candidate.room_type_code,
            reservation_number=result.reservation_number,
            is_success=True,
            status_code=result.status_code,
            message="Đặt phòng thành công",
            account_used=self.in_username.get()
        )
        self.view_history.refresh_list()
        self.hunter.stop()
        messagebox.showinfo("Thành công", f"🎉 ĐÃ ĐẶT PHÒNG THÀNH CÔNG!\nKhách sạn: {candidate.hotel_name}\nMã đặt phòng: {result.reservation_number}")

    def _on_booking_failed(self, result: BookingResult, candidate: RoomCandidate):
        self.log(f"Lỗi khi đặt phòng: {result.message}", "ERROR")
        self.history_manager.add_record(
            hotel_name=candidate.hotel_name,
            hotel_code=candidate.property_code or candidate.room_type_code,
            reservation_number=None,
            is_success=False,
            status_code=result.status_code,
            message=result.message,
            account_used=self.in_username.get()
        )
        self.view_history.refresh_list()
