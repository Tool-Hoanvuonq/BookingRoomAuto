from PIL import Image
import json
import threading
from pathlib import Path
from tkinter import filedialog, messagebox
import customtkinter as ctk

from core.config import settings
from core.net_clock import net_clock
from core.settings_manager import SettingsManager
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
    COLOR_NAVBAR_BORDER,
    COLOR_NAVBAR_BG,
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
from ui.components.sidebar import SidebarNav
from ui.views.template_view import TemplateView
from ui.views.history_view import HistoryView
from ui.views.accounts_view import AccountsView
from ui.views.devices_view import DevicesView
from core.account_manager import AccountManager
from core.device_manager import DeviceManager
from core.history_manager import HistoryManager
from models.account import UserAccount
from models.device import DeviceItem

ctk.set_appearance_mode(APPEARANCE_MODE)


class MainWindow(ctk.CTk):
    """Cửa sổ chính của Hotel Booking Tool - Thiết kế chuẩn 100% theo Mockup Hotel Booking Automation v2.0.6."""

    def __init__(self):
        super().__init__()

        self.title("Hotel Booking Automation v2.0.6 - Hoàn Vương CloudHMS")
        w, h = 1520, 900
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        x = max(0, (screen_w - w) // 2)
        y = max(0, (screen_h - h) // 2)
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.minsize(1280, 740)
        self.configure(fg_color=COLOR_APP_BG)

        # Cài đặt Logo cho biểu tượng thanh tiêu đề cửa sổ (Window Titlebar Icon)
        self._set_app_icon()

        # 1. Khởi tạo Services & Managers
        self.access_token: str = ""
        self.http_client = HttpClient()
        self.auth_service = AuthService(self.http_client)
        self.owner_service = VillaOwnerService(self.http_client)
        self.search_service = SearchService(self.http_client)
        self.booking_service = BookingService(self.http_client)

        self.account_manager = AccountManager()
        self.device_manager = DeviceManager()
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

        self.views_container = ctk.CTkFrame(self.main_content_area, fg_color="transparent")
        self.views_container.pack(fill="both", expand=True)

        # Khởi tạo các Views
        self.view_booking = ctk.CTkFrame(self.views_container, fg_color="transparent")
        self.view_template = TemplateView(
            self.views_container,
            template_manager=self.template_manager,
            on_auto_generate=self._auto_generate_templates,
            on_log=self.log
        )
        self.view_history = HistoryView(self.views_container, history_manager=self.history_manager)

        self.view_accounts = AccountsView(
            self.views_container,
            account_manager=self.account_manager,
            auth_service=self.auth_service,
            owner_service=self.owner_service,
            on_active_account_changed=self._on_active_account_changed,
            on_log=self.log
        )
        self.view_devices = DevicesView(
            self.views_container,
            device_manager=self.device_manager,
            on_active_device_changed=self._on_active_device_changed,
            on_log=self.log
        )

        self._build_main_grid(self.view_booking)

        # Ánh xạ views và thiết lập chuyển động mượt mà
        self.views_map = {
            "booking": self.view_booking,
            "template": self.view_template,
            "history": self.view_history,
            "account": self.view_accounts,
            "device": self.view_devices
        }
        self.active_tab_key = "booking"
        self._tab_anim_id = None

        # Mặc định hiển thị tab Đặt phòng
        self.view_booking.place(relx=0, rely=0, relwidth=1.0, relheight=1.0)

        # 3. Nạp dữ liệu ban đầu
        self._load_initial_data()

        # Bắt sự kiện đóng cửa sổ để tự động lưu cấu hình
        self.protocol("WM_DELETE_WINDOW", self._on_app_close)

    def _on_nav_tab_changed(self, tab_key: str):
        """Chuyển đổi giao diện giữa các Tab trong Sidebar với hiệu ứng chuyển cảnh siêu mượt (Smooth Slide & Fade Animation)."""
        if tab_key == self.active_tab_key:
            return

        if tab_key not in self.views_map:
            tab_key = "booking"

        # Hủy animation trước đó nếu người dùng click liên tục
        if self._tab_anim_id is not None:
            try:
                self.after_cancel(self._tab_anim_id)
            except Exception:
                pass
            self._tab_anim_id = None

        old_key = self.active_tab_key
        self.active_tab_key = tab_key
        target_view = self.views_map[tab_key]

        # Nạp dữ liệu mới cho tab đích
        if tab_key == "template":
            if not self.template_manager.cached_templates:
                self._auto_generate_templates()
            if hasattr(self.view_template, 'refresh_list'):
                self.view_template.refresh_list()
        elif tab_key == "history" and hasattr(self.view_history, 'refresh_list'):
            self.view_history.refresh_list()
        elif tab_key == "account" and hasattr(self.view_accounts, 'refresh_list'):
            self.view_accounts.refresh_list()
        elif tab_key == "device" and hasattr(self.view_devices, 'refresh_list'):
            self.view_devices.refresh_list()

        # Hiệu ứng chuyển động mượt mà 60 FPS (Quartic Ease-Out)
        total_steps = 8
        frame_interval_ms = 14  # ~60fps
        target_view.lift()

        def _step_anim(step_idx: int):
            if step_idx > total_steps:
                # Kết thúc animation: Ẩn tất cả các tab cũ để giải phóng tài nguyên
                for k, v in self.views_map.items():
                    if k != self.active_tab_key:
                        v.place_forget()
                target_view.place(relx=0, rely=0, relwidth=1.0, relheight=1.0)
                self._tab_anim_id = None
                return

            # Hàm nội suy Cubic Ease-Out
            t = step_idx / total_steps
            eased = 1.0 - ((1.0 - t) ** 3)
            current_relx = 0.035 * (1.0 - eased)

            target_view.place(relx=current_relx, rely=0, relwidth=1.0, relheight=1.0)
            self._tab_anim_id = self.after(frame_interval_ms, lambda: _step_anim(step_idx + 1))

        _step_anim(0)

    def _auto_generate_templates(self) -> int:
        """Tự động đóng gói và tạo sẵn danh sách Template đặt phòng từ cấu hình hiện tại."""
        hotels = self.table_hotels.get_selected_hotels()
        if not hotels:
            hotels = self.table_hotels.hotels

        if not hotels:
            return 0

        act_acc = self.account_manager.get_active_account()
        user_email = act_acc.username if act_acc else (self.auth_service.user_data.get("email") or settings.BOOKER_EMAIL)

        user_id = (act_acc.user_id if act_acc and act_acc.user_id else self.auth_service.user_data.get("user_id"))
        if not user_id and self.access_token:
            try:
                import base64
                parts = self.access_token.split(".")
                if len(parts) >= 2:
                    p = parts[1] + "=" * (-len(parts[1]) % 4)
                    j = json.loads(base64.b64decode(p).decode("utf-8"))
                    user_id = j.get("sub") or j.get("nameid")
            except Exception:
                pass

        villa_owner_id = self.in_owner.get().strip() or (act_acc.villa_owner_id if act_acc else "")

        booker = self._get_current_booker_profile()

        count = self.template_manager.prepare_templates(
            hotels=hotels,
            booker=booker,
            arrival_iso=self.in_checkin.get(),
            departure_iso=self.in_checkout.get(),
            user_id=user_id,
            villa_owner_id=villa_owner_id,
            adults=self.step_adults.get(),
            children=self.step_children.get(),
            rooms=self.step_rooms.get()
        )
        return count


    def _on_active_device_changed(self, device: DeviceItem):
        """Khi người dùng chuyển thiết bị active."""
        if hasattr(self, 'lbl_active_dev_name'):
            self.lbl_active_dev_name.configure(text=device.device_name)
        if hasattr(self, 'lbl_active_dev_os'):
            self.lbl_active_dev_os.configure(text=device.os_type)
        if hasattr(self, 'lbl_active_dev_proxy'):
            self.lbl_active_dev_proxy.configure(text=f"🇻🇳 {device.proxy_ip}")
        self._update_resource_summary()
        self.log(f"Đã chuyển môi trường sang: {device.device_name} ({device.device_id})", "INFO")

    def _on_active_account_changed(self, account: UserAccount):
        """Khi người dùng chọn một tài khoản khác trong danh sách đa tài khoản."""
        if account.villa_owner_id and hasattr(self, 'in_owner'):
            self.in_owner.set(account.villa_owner_id)

        if account.token:
            self.access_token = account.token
            self.http_client.set_auth_token(account.token)
        else:
            self.access_token = ""
            self.http_client.set_auth_token("")

        self._update_resource_summary()

        # Cập nhật Avatar và Tên ở Top Navbar
        disp = account.note or account.display_name or account.username
        if hasattr(self, 'nav_user_lbl'):
            self.nav_user_lbl.configure(text=disp[:15])
        if hasattr(self, 'nav_avatar_btn'):
            self.nav_avatar_btn.configure(text=(disp[0].upper() if disp else "U"))

        self.log(f"Đã chuyển sang tài khoản: {disp} ({account.username})", "INFO")

    def _update_resource_summary(self):
        """Cập nhật bộ đếm tài khoản & thiết bị ở thẻ tóm tắt Dashboard."""
        if hasattr(self, 'lbl_summary_acc_count'):
            accs = self.account_manager.accounts
            logged = sum(1 for a in accs if a.status == "Đã đăng nhập")
            self.lbl_summary_acc_count.configure(text=f"{logged}/{len(accs)} online")

        if hasattr(self, 'lbl_summary_dev_count'):
            devs = self.device_manager.devices
            online = sum(1 for d in devs if d.status == "Online")
            act_dev = self.device_manager.get_active_device()
            dev_title = act_dev.device_name if act_dev else "Chưa chọn"
            if len(dev_title) > 14:
                dev_title = f"{dev_title[:12]}..."
            self.lbl_summary_dev_count.configure(text=f"{dev_title} ({online} on)")

    def _toggle_theme(self):
        current = ctk.get_appearance_mode()
        new_mode = "Dark" if current == "Light" else "Light"
        ctk.set_appearance_mode(new_mode)



    def _set_app_icon(self):
        """Cài đặt Logo ứng dụng hoanvuonq.png cho thanh tiêu đề cửa sổ hệ điều hành và taskbar."""
        try:
            from PIL import ImageTk
            logo_path = Path(__file__).resolve().parent.parent.parent / "hoanvuonq.png"
            if not logo_path.exists():
                logo_path = Path("hoanvuonq.png")
            if logo_path.exists():
                self._app_icon_img = ImageTk.PhotoImage(file=str(logo_path))
                self.iconphoto(False, self._app_icon_img)
                self.wm_iconphoto(True, self._app_icon_img)
        except Exception:
            pass

    # =========================================================================
    # KHUNG NỘI DUNG CHÍNH (MAIN 2-COLUMN DASHBOARD - COMPACT & NO SCROLL)
    # =========================================================================
    def _build_main_grid(self, parent=None):
        target = parent or self

        # Khung phân chia 2 cột rộng rãi tỉ lệ cân đối hoàn hảo
        main_cols = ctk.CTkFrame(target, fg_color="transparent")
        main_cols.pack(fill="both", expand=True, padx=8, pady=6)
        main_cols.grid_columnconfigure(0, weight=6, minsize=580)
        main_cols.grid_columnconfigure(1, weight=5, minsize=520)
        main_cols.grid_rowconfigure(0, weight=1)

        # ==========================================
        # CỘT TRÁI (LEFT COLUMN): CẤU HÌNH & THIẾT LẬP (SCROLLABLE FRAME AN TOÀN 100%)
        # ==========================================
        left_col = ctk.CTkScrollableFrame(
            main_cols,
            fg_color="transparent",
            scrollbar_button_color=("#cbd5e1", "#334155"),
            scrollbar_button_hover_color=("#94a3b8", "#475569"),
            scrollbar_fg_color="transparent"
        )
        left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        try:
            if hasattr(left_col, "_scrollbar"):
                left_col._scrollbar.configure(width=6, corner_radius=3)
        except Exception:
            pass

        # 1. Thẻ tóm tắt Tài nguyên (Tài khoản & Thiết bị) siêu gọn
        self._create_card_accounts_and_devices_summary(left_col)

        # 2. Thẻ Thông tin người đặt (Booker) & Khách ở (Guest)
        self._create_card_booker_and_guest(left_col)

        # 3. Thẻ Thông số đặt phòng & Khởi chạy (Checkin, Checkout, Steppers, Nút Bắt đầu)
        self._create_card_booking_parameters(left_col)

        # 4. Thẻ Chọn & Lọc danh sách khách sạn
        self._create_card_hotel_selection(left_col)

        # ==========================================
        # CỘT PHẢI (RIGHT COLUMN): MÀN HÌNH MÁY TÍNH GIÁM SÁT REALTIME
        # ==========================================
        right_col = ctk.CTkFrame(main_cols, fg_color="transparent")
        right_col.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        self._create_card_computer_monitor_console(right_col)

    # =========================================================================
    # =========================================================================
    # CARD 1: ❶ TÀI NGUYÊN HỆ THỐNG (TÀI KHOẢN & THIẾT BỊ)
    # =========================================================================
    def _create_card_accounts_and_devices_summary(self, parent):
        card = ctk.CTkFrame(parent, fg_color=COLOR_CARD_BG, corner_radius=10, border_width=1, border_color=COLOR_CARD_BORDER, height=48)
        card.pack(fill="x", pady=(0, 6))
        card.pack_propagate(False)

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=12, pady=4)

        # 1. Khối Tài khoản bên trái
        acc_box = ctk.CTkFrame(inner, fg_color="transparent")
        acc_box.pack(side="left", fill="y")

        ctk.CTkLabel(acc_box, text="👤", font=("Segoe UI Emoji", 13), text_color="#38bdf8").pack(side="left", padx=(2, 6))
        ctk.CTkLabel(acc_box, text="Tài khoản:", font=(FONT_FAMILY, 10, "bold"), text_color=COLOR_TEXT_MAIN).pack(side="left", padx=(0, 4))
        self.lbl_summary_acc_count = ctk.CTkLabel(acc_box, text="0/0 online", font=(FONT_FAMILY, 10, "bold"), text_color="#34d399")
        self.lbl_summary_acc_count.pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            acc_box,
            text="Chi tiết ↗",
            font=(FONT_FAMILY, 9, "bold"),
            fg_color="#1e293b",
            hover_color="#334155",
            text_color="#38bdf8",
            border_width=1,
            border_color="#334155",
            height=26,
            width=62,
            corner_radius=6,
            command=lambda: self.sidebar.set_active_tab("account")
        ).pack(side="left")

        # Đường phân cách đứng ở giữa
        ctk.CTkFrame(inner, width=1, height=22, fg_color="#1e293b").pack(side="left", padx=14, pady=2)

        # 2. Khối Thiết bị bên phải
        dev_box = ctk.CTkFrame(inner, fg_color="transparent")
        dev_box.pack(side="left", fill="y", expand=True)

        ctk.CTkLabel(dev_box, text="📱", font=("Segoe UI Emoji", 13), text_color="#34d399").pack(side="left", padx=(0, 6))
        ctk.CTkLabel(dev_box, text="Thiết bị:", font=(FONT_FAMILY, 10, "bold"), text_color=COLOR_TEXT_MAIN).pack(side="left", padx=(0, 4))
        self.lbl_summary_dev_count = ctk.CTkLabel(dev_box, text="Chưa chọn", font=(FONT_FAMILY, 10, "bold"), text_color="#34d399")
        self.lbl_summary_dev_count.pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            dev_box,
            text="Chi tiết ↗",
            font=(FONT_FAMILY, 9, "bold"),
            fg_color="#1e293b",
            hover_color="#334155",
            text_color="#34d399",
            border_width=1,
            border_color="#334155",
            height=26,
            width=62,
            corner_radius=6,
            command=lambda: self.sidebar.set_active_tab("device")
        ).pack(side="left")

    # =========================================================================
    # CARD 2: ❷ THÔNG TIN NGƯỜI ĐẶT (BOOKER) & KHÁCH Ở (GUEST)
    # =========================================================================
    def _create_card_booker_and_guest(self, parent):
        card = ctk.CTkFrame(parent, fg_color=COLOR_CARD_BG, corner_radius=10, border_width=1, border_color=COLOR_CARD_BORDER)
        card.pack(fill="x", pady=(0, 6))

        body = ctk.CTkFrame(card, fg_color="transparent")
        body.pack(fill="x", padx=12, pady=(6, 8))

        # Tiêu đề card + Trạng thái
        head = ctk.CTkFrame(body, fg_color="transparent")
        head.pack(fill="x", pady=(0, 4))
        ctk.CTkLabel(head, text="👤 Thông tin người đặt & khách ở", font=(FONT_FAMILY, 11, "bold"), text_color=COLOR_TEXT_MAIN).pack(side="left")
        
        lbl_status = ctk.CTkLabel(head, text="✔ ĐÃ XÁC NHẬN – sẽ dùng cho AUTO BOOKING", font=(FONT_FAMILY, 9, "bold"), text_color="#16a34a")
        lbl_status.pack(side="right")

        # --- KHỐI 1: NGƯỜI ĐẶT (BOOKER) ---
        ctk.CTkLabel(body, text="Người đặt (Booker):", font=(FONT_FAMILY, 9, "bold"), text_color=COLOR_PRIMARY_BLUE).pack(anchor="w", pady=(1, 1))
        r_b1 = ctk.CTkFrame(body, fg_color="transparent")
        r_b1.pack(fill="x", pady=(0, 2))
        r_b1.grid_columnconfigure(0, weight=2)
        r_b1.grid_columnconfigure(1, weight=2)
        r_b1.grid_columnconfigure(2, weight=3)
        r_b1.grid_columnconfigure(3, weight=3)

        # Họ Booker
        f_b_last = ctk.CTkFrame(r_b1, fg_color="transparent")
        f_b_last.grid(row=0, column=0, sticky="ew", padx=(0, 4))
        ctk.CTkLabel(f_b_last, text="Họ", font=(FONT_FAMILY, 8, "bold"), text_color=COLOR_TEXT_MUTED).pack(anchor="w")
        self.in_booker_last = ctk.CTkEntry(f_b_last, height=26, font=(FONT_FAMILY, 9), fg_color=COLOR_INPUT_BG, border_color=COLOR_INPUT_BORDER)
        self.in_booker_last.insert(0, "Huynh")
        self.in_booker_last.pack(fill="x")
        self.in_booker_last.bind("<KeyRelease>", lambda e: self._save_current_settings())

        # Tên Booker
        f_b_first = ctk.CTkFrame(r_b1, fg_color="transparent")
        f_b_first.grid(row=0, column=1, sticky="ew", padx=(0, 4))
        ctk.CTkLabel(f_b_first, text="Tên", font=(FONT_FAMILY, 8, "bold"), text_color=COLOR_TEXT_MUTED).pack(anchor="w")
        self.in_booker_first = ctk.CTkEntry(f_b_first, height=26, font=(FONT_FAMILY, 9), fg_color=COLOR_INPUT_BG, border_color=COLOR_INPUT_BORDER)
        self.in_booker_first.insert(0, "Tan Thinh")
        self.in_booker_first.pack(fill="x")
        self.in_booker_first.bind("<KeyRelease>", lambda e: self._save_current_settings())

        # Email Booker
        f_b_email = ctk.CTkFrame(r_b1, fg_color="transparent")
        f_b_email.grid(row=0, column=2, sticky="ew", padx=(0, 4))
        ctk.CTkLabel(f_b_email, text="Email", font=(FONT_FAMILY, 8, "bold"), text_color=COLOR_TEXT_MUTED).pack(anchor="w")
        self.in_booker_email = ctk.CTkEntry(f_b_email, height=26, font=(FONT_FAMILY, 9), fg_color=COLOR_INPUT_BG, border_color=COLOR_INPUT_BORDER)
        self.in_booker_email.insert(0, "huynhsonghuong1604@gmail.com")
        self.in_booker_email.pack(fill="x")
        self.in_booker_email.bind("<KeyRelease>", lambda e: self._save_current_settings())

        # SĐT Booker
        f_b_phone = ctk.CTkFrame(r_b1, fg_color="transparent")
        f_b_phone.grid(row=0, column=3, sticky="ew")
        ctk.CTkLabel(f_b_phone, text="SĐT", font=(FONT_FAMILY, 8, "bold"), text_color=COLOR_TEXT_MUTED).pack(anchor="w")
        self.in_booker_phone = ctk.CTkEntry(f_b_phone, height=26, font=(FONT_FAMILY, 9), fg_color=COLOR_INPUT_BG, border_color=COLOR_INPUT_BORDER)
        self.in_booker_phone.insert(0, "+840908072486")
        self.in_booker_phone.pack(fill="x")
        self.in_booker_phone.bind("<KeyRelease>", lambda e: self._save_current_settings())

        # --- KHỐI 2: KHÁCH Ở (GUEST) ---
        ctk.CTkLabel(body, text="Khách ở (Guest):", font=(FONT_FAMILY, 9, "bold"), text_color=COLOR_PRIMARY_BLUE).pack(anchor="w", pady=(3, 1))
        r_g1 = ctk.CTkFrame(body, fg_color="transparent")
        r_g1.pack(fill="x", pady=(0, 4))
        r_g1.grid_columnconfigure(0, weight=2)
        r_g1.grid_columnconfigure(1, weight=2)
        r_g1.grid_columnconfigure(2, weight=3)
        r_g1.grid_columnconfigure(3, weight=3)

        # Họ Guest
        f_g_last = ctk.CTkFrame(r_g1, fg_color="transparent")
        f_g_last.grid(row=0, column=0, sticky="ew", padx=(0, 4))
        ctk.CTkLabel(f_g_last, text="Họ", font=(FONT_FAMILY, 8, "bold"), text_color=COLOR_TEXT_MUTED).pack(anchor="w")
        self.in_guest_last = ctk.CTkEntry(f_g_last, height=26, font=(FONT_FAMILY, 9), fg_color=COLOR_INPUT_BG, border_color=COLOR_INPUT_BORDER)
        self.in_guest_last.insert(0, "t")
        self.in_guest_last.pack(fill="x")
        self.in_guest_last.bind("<KeyRelease>", lambda e: self._save_current_settings())

        # Tên Guest
        f_g_first = ctk.CTkFrame(r_g1, fg_color="transparent")
        f_g_first.grid(row=0, column=1, sticky="ew", padx=(0, 4))
        ctk.CTkLabel(f_g_first, text="Tên", font=(FONT_FAMILY, 8, "bold"), text_color=COLOR_TEXT_MUTED).pack(anchor="w")
        self.in_guest_first = ctk.CTkEntry(f_g_first, height=26, font=(FONT_FAMILY, 9), fg_color=COLOR_INPUT_BG, border_color=COLOR_INPUT_BORDER)
        self.in_guest_first.insert(0, "s")
        self.in_guest_first.pack(fill="x")
        self.in_guest_first.bind("<KeyRelease>", lambda e: self._save_current_settings())

        # Email Guest
        f_g_email = ctk.CTkFrame(r_g1, fg_color="transparent")
        f_g_email.grid(row=0, column=2, sticky="ew", padx=(0, 4))
        ctk.CTkLabel(f_g_email, text="Email", font=(FONT_FAMILY, 8, "bold"), text_color=COLOR_TEXT_MUTED).pack(anchor="w")
        self.in_guest_email = ctk.CTkEntry(f_g_email, height=26, font=(FONT_FAMILY, 9), fg_color=COLOR_INPUT_BG, border_color=COLOR_INPUT_BORDER)
        self.in_guest_email.insert(0, "abc@gmail.com")
        self.in_guest_email.pack(fill="x")
        self.in_guest_email.bind("<KeyRelease>", lambda e: self._save_current_settings())

        # SĐT Guest
        f_g_phone = ctk.CTkFrame(r_g1, fg_color="transparent")
        f_g_phone.grid(row=0, column=3, sticky="ew")
        ctk.CTkLabel(f_g_phone, text="SĐT", font=(FONT_FAMILY, 8, "bold"), text_color=COLOR_TEXT_MUTED).pack(anchor="w")
        self.in_guest_phone = ctk.CTkEntry(f_g_phone, height=26, font=(FONT_FAMILY, 9), fg_color=COLOR_INPUT_BG, border_color=COLOR_INPUT_BORDER)
        self.in_guest_phone.insert(0, "9067967678")
        self.in_guest_phone.pack(fill="x")
        self.in_guest_phone.bind("<KeyRelease>", lambda e: self._save_current_settings())

        # Hàng nút thao tác template
        r_t_btn = ctk.CTkFrame(body, fg_color="transparent")
        r_t_btn.pack(fill="x", pady=(2, 0))

        ctk.CTkButton(
            r_t_btn,
            text="⚡ Chuẩn bị template",
            font=(FONT_FAMILY, 10, "bold"),
            fg_color="#1e293b",
            hover_color="#334155",
            text_color="#38bdf8",
            border_width=1,
            border_color="#334155",
            height=28,
            corner_radius=6,
            command=self._handle_manual_prepare_template
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            r_t_btn,
            text="📋 Nạp Booker sang Guest",
            font=(FONT_FAMILY, 10),
            fg_color="#1e293b",
            hover_color="#334155",
            text_color="#a5b4fc",
            border_width=1,
            border_color="#334155",
            height=28,
            corner_radius=6,
            command=self._copy_booker_to_guest
        ).pack(side="left", padx=(0, 6))

    def _copy_booker_to_guest(self):
        """Sao chép toàn bộ thông tin Booker sang Guest."""
        if hasattr(self, 'in_booker_last') and hasattr(self, 'in_guest_last'):
            self.in_guest_last.delete(0, "end")
            self.in_guest_last.insert(0, self.in_booker_last.get().strip())
        if hasattr(self, 'in_booker_first') and hasattr(self, 'in_guest_first'):
            self.in_guest_first.delete(0, "end")
            self.in_guest_first.insert(0, self.in_booker_first.get().strip())
        if hasattr(self, 'in_booker_email') and hasattr(self, 'in_guest_email'):
            self.in_guest_email.delete(0, "end")
            self.in_guest_email.insert(0, self.in_booker_email.get().strip())
        if hasattr(self, 'in_booker_phone') and hasattr(self, 'in_guest_phone'):
            self.in_guest_phone.delete(0, "end")
            self.in_guest_phone.insert(0, self.in_booker_phone.get().strip())
        self._save_current_settings()
        self.log("Đã sao chép thông tin Người đặt (Booker) sang Khách ở (Guest)!", "INFO")

    def _get_current_booker_profile(self) -> BookerProfile:
        """Lấy thông tin Booker & Guest hiện tại từ các ô nhập liệu giao diện."""
        act_acc = self.account_manager.get_active_account()
        user_email = act_acc.username if act_acc else (self.auth_service.user_data.get("email") or settings.BOOKER_EMAIL)

        b_last = self.in_booker_last.get().strip() if hasattr(self, 'in_booker_last') else settings.BOOKER_LAST_NAME
        b_first = self.in_booker_first.get().strip() if hasattr(self, 'in_booker_first') else settings.BOOKER_FIRST_NAME
        b_email = self.in_booker_email.get().strip() if hasattr(self, 'in_booker_email') else user_email
        b_phone = self.in_booker_phone.get().strip() if hasattr(self, 'in_booker_phone') else settings.BOOKER_PHONE

        g_last = self.in_guest_last.get().strip() if hasattr(self, 'in_guest_last') else b_last
        g_first = self.in_guest_first.get().strip() if hasattr(self, 'in_guest_first') else b_first
        g_email = self.in_guest_email.get().strip() if hasattr(self, 'in_guest_email') else b_email
        g_phone = self.in_guest_phone.get().strip() if hasattr(self, 'in_guest_phone') else b_phone

        return BookerProfile(
            first_name=b_first or "Minh",
            last_name=b_last or "Tran",
            email=b_email or "user@example.com",
            phone=b_phone or "+84901234567",
            guest_first_name=g_first,
            guest_last_name=g_last,
            guest_email=g_email,
            guest_phone=g_phone
        )

    def _handle_manual_prepare_template(self):
        """Xử lý khi bấm nút ⚡ Chuẩn bị template trong card Booker & Guest."""
        self._save_current_settings()
        count = self._prepare_booking_templates()
        self._update_hud_metrics()
        self.log(f"Đã chuẩn bị sẵn {count} template đặt phòng với thông tin Booker & Guest!", "INFO")
        messagebox.showinfo("Template Đặt Phòng", f"Đã nạp sẵn {count} template đặt phòng vào bộ nhớ RAM!\nSẵn sàng kích hoạt tức thì khi có phòng trống.")

    # =========================================================================
    # CARD 3: ❸ KHÁCH SẠN MỤC TIÊU
    # =========================================================================
    def _create_card_hotel_selection(self, parent):
        card = ctk.CTkFrame(parent, fg_color=COLOR_CARD_BG, corner_radius=10, border_width=1, border_color=COLOR_CARD_BORDER)
        card.pack(fill="both", expand=True, pady=(0, 6))

        # Hàng 1: Tiêu đề + Chọn file JSON + Nạp + Badge đếm
        head = ctk.CTkFrame(card, fg_color="transparent")
        head.pack(fill="x", padx=12, pady=(8, 4))

        ctk.CTkLabel(head, text="🏨 Chọn & Lọc khách sạn mục tiêu", font=(FONT_FAMILY, 12, "bold"), text_color=COLOR_TEXT_MAIN).pack(side="left", padx=(0, 8))

        # Badge số lượng đã chọn
        self.lbl_hotel_badge = ctk.CTkButton(
            head,
            text="0/0 đã chọn",
            font=(FONT_FAMILY, 9, "bold"),
            fg_color="#1e293b",
            hover=False,
            text_color="#38bdf8",
            border_width=1,
            border_color="#334155",
            height=26,
            width=88,
            corner_radius=13
        )
        self.lbl_hotel_badge.pack(side="right")

        # Hàng 2: File JSON input + Nút Nạp
        f_row = ctk.CTkFrame(card, fg_color="transparent")
        f_row.pack(fill="x", padx=12, pady=(0, 4))

        f_in = ctk.CTkFrame(f_row, fg_color="transparent")
        f_in.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.in_hotel_file = IconInput(f_in, icon="📄", default_value="hotels_basic.json", suffix_btn_text="📁 Chọn file...", suffix_btn_cmd=self._browse_hotel_file, height=32)
        self.in_hotel_file.pack(fill="x")

        ctk.CTkButton(
            f_row,
            text="⬆ Nạp KS",
            font=(FONT_FAMILY, 10, "bold"),
            fg_color="#1e293b",
            hover_color="#334155",
            text_color="#38bdf8",
            border_width=1,
            border_color="#334155",
            height=32,
            width=72,
            corner_radius=6,
            command=self._reload_hotels
        ).pack(side="left")

        # Hàng 3: Chọn nhanh + Checkbox Dùng tất cả + Ô tìm kiếm
        r_ctrl = ctk.CTkFrame(card, fg_color="transparent")
        r_ctrl.pack(fill="x", padx=12, pady=(0, 4))

        ctk.CTkButton(r_ctrl, text="☑ Chọn tất cả", font=(FONT_FAMILY, 9, "bold"), fg_color="#1e293b", hover_color="#334155", text_color=COLOR_TEXT_MAIN, border_color="#334155", border_width=1, width=78, height=26, corner_radius=5, command=self._select_all_hotels).pack(side="left", padx=(0, 4))
        ctk.CTkButton(r_ctrl, text="⊝ Bỏ chọn", font=(FONT_FAMILY, 9), fg_color="#1e293b", hover_color="#334155", text_color=COLOR_TEXT_MAIN, border_color="#334155", border_width=1, width=66, height=26, corner_radius=5, command=self._deselect_all_hotels).pack(side="left", padx=(0, 8))

        self.chk_use_all_if_none = ctk.CTkCheckBox(
            r_ctrl,
            text="Nếu chưa chọn: dùng TẤT CẢ",
            font=(FONT_FAMILY, 9),
            text_color=COLOR_TEXT_MAIN,
            checkbox_width=14,
            checkbox_height=14,
            corner_radius=3,
            border_width=2,
            fg_color=COLOR_PRIMARY_BLUE,
            hover_color=COLOR_PRIMARY_BLUE_HOVER,
            border_color="#334155",
            command=self._save_current_settings
        )
        self.chk_use_all_if_none.select()
        self.chk_use_all_if_none.pack(side="left")

        # Ô tìm kiếm nằm góc phải hàng 3
        self.search_hotel_entry = ctk.CTkEntry(
            r_ctrl,
            placeholder_text="🔍 Tìm khách sạn...",
            font=(FONT_FAMILY, 9),
            height=26,
            width=150,
            fg_color=COLOR_INPUT_BG,
            border_color=COLOR_INPUT_BORDER,
            corner_radius=5
        )
        self.search_hotel_entry.pack(side="right")
        self.search_hotel_entry.bind("<KeyRelease>", lambda e: self.table_hotels.filter_by_query(self.search_hotel_entry.get()))

        # Bảng danh sách khách sạn (Hiển thị gọn gàng danh mục + header + list)
        self.table_hotels = HotelTable(
            card,
            on_selection_change=self._on_hotel_selection_changed,
            on_reload=self._reload_hotels,
            show_title_bar=False
        )
        self.table_hotels.pack(fill="both", expand=True, padx=12, pady=(0, 8))

    def _on_hotel_selection_changed(self):
        """Callback khi lựa chọn khách sạn thay đổi."""
        if hasattr(self, 'lbl_hotel_badge') and hasattr(self, 'table_hotels'):
            self.lbl_hotel_badge.configure(text=self.table_hotels.get_count_text())
        self._update_hud_metrics()
        self._save_current_settings()

    def _on_date_range_selected(self, start_iso: str, end_iso: str):
        """Callback khi người dùng chọn khoảng ngày từ Popup Lịch Range Picker."""
        self._update_nights_badge()
        if hasattr(self, 'in_checkin') and hasattr(self, 'in_checkout'):
            self.log(f"Đã chọn khoảng ngày lưu trú: {self.in_checkin.get_display()} ➔ {self.in_checkout.get_display()}", "INFO")
        self._save_current_settings()

    def _update_nights_badge(self):
        """Cập nhật badge đếm số đêm lưu trú."""
        if hasattr(self, 'lbl_nights_badge') and hasattr(self, 'in_checkin') and hasattr(self, 'in_checkout'):
            d1 = self.in_checkin.get_date()
            d2 = self.in_checkout.get_date()
            nights = max(1, (d2 - d1).days)
            self.lbl_nights_badge.configure(text=f"• {nights} đêm")


    # =========================================================================
    # CARD 4: ❹ THÔNG SỐ ĐẶT PHÒNG & NÚT KHỞI CHẠY
    # =========================================================================
    def _create_card_booking_parameters(self, parent):
        card = ctk.CTkFrame(parent, fg_color=COLOR_CARD_BG, corner_radius=10, border_width=1, border_color=COLOR_CARD_BORDER)
        card.pack(fill="x", pady=(0, 4))

        body = ctk.CTkFrame(card, fg_color="transparent")
        body.pack(fill="x", padx=12, pady=(8, 10))

        # Tiêu đề card
        ctk.CTkLabel(body, text="⚙️ Thông số đặt phòng & Khởi chạy", font=(FONT_FAMILY, 12, "bold"), text_color=COLOR_TEXT_MAIN).pack(anchor="w", pady=(0, 6))

        # Hàng 1: VillaOwnerId (Full width rộng rãi)
        f_owner = ctk.CTkFrame(body, fg_color="transparent")
        f_owner.pack(fill="x", pady=(0, 6))
        ctk.CTkLabel(f_owner, text="VillaOwnerId (nếu có)", font=(FONT_FAMILY, 10, "bold"), text_color=COLOR_TEXT_MUTED).pack(anchor="w", pady=(0, 2))
        self.in_owner = IconInput(
            f_owner,
            icon="🏠",
            placeholder="Nhập VillaOwnerId nếu có...",
            default_value=settings.DEFAULT_VILLA_OWNER_ID,
            height=34,
            on_change=lambda val: self._save_current_settings()
        )
        self.in_owner.pack(fill="x")

        # Hàng 2: Ngày nhận phòng | Ngày trả phòng (Khoảng thời gian lưu trú)
        r_dates = ctk.CTkFrame(body, fg_color="transparent")
        r_dates.pack(fill="x", pady=(0, 6))
        r_dates.grid_columnconfigure(0, weight=1)
        r_dates.grid_columnconfigure(1, weight=1)

        f_ci = ctk.CTkFrame(r_dates, fg_color="transparent")
        f_ci.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ci_head = ctk.CTkFrame(f_ci, fg_color="transparent")
        ci_head.pack(fill="x", pady=(0, 2))
        ctk.CTkLabel(ci_head, text="📅 Ngày nhận phòng", font=(FONT_FAMILY, 10, "bold"), text_color=COLOR_TEXT_MUTED).pack(side="left")

        self.in_checkin = DatePickerInput(
            f_ci,
            default_value=settings.DEFAULT_CHECKIN_ISO,
            picker_title="Chọn Ngày Nhận & Trả Phòng",
            height=34,
            on_range_selected=self._on_date_range_selected
        )
        self.in_checkin.pack(fill="x")

        f_co = ctk.CTkFrame(r_dates, fg_color="transparent")
        f_co.grid(row=0, column=1, sticky="ew", padx=(6, 0))

        co_head = ctk.CTkFrame(f_co, fg_color="transparent")
        co_head.pack(fill="x", pady=(0, 2))
        ctk.CTkLabel(co_head, text="📅 Ngày trả phòng", font=(FONT_FAMILY, 10, "bold"), text_color=COLOR_TEXT_MUTED).pack(side="left")
        self.lbl_nights_badge = ctk.CTkLabel(co_head, text="• 1 đêm", font=(FONT_FAMILY, 10, "bold"), text_color=COLOR_PRIMARY_BLUE)
        self.lbl_nights_badge.pack(side="right")

        self.in_checkout = DatePickerInput(
            f_co,
            default_value=settings.DEFAULT_CHECKOUT_ISO,
            picker_title="Chọn Ngày Nhận & Trả Phòng",
            height=34,
            on_range_selected=self._on_date_range_selected
        )
        self.in_checkout.pack(fill="x")

        # Gắn kết 2 ô ngày với nhau
        self.in_checkin.set_buddy(self.in_checkout)
        self.in_checkout.set_buddy(self.in_checkin)
        self._update_nights_badge()

        # Hàng 3: Người lớn | Trẻ em | Số phòng | Chu kỳ quét | Max concurrent | ULTRA FAST
        r_params = ctk.CTkFrame(body, fg_color="transparent")
        r_params.pack(fill="x", pady=(0, 10))

        f_ad = ctk.CTkFrame(r_params, fg_color="transparent")
        f_ad.pack(side="left", padx=(0, 6))
        ctk.CTkLabel(f_ad, text="Người lớn", font=(FONT_FAMILY, 9, "bold"), text_color=COLOR_TEXT_MUTED).pack(anchor="w", pady=(0, 2))
        self.step_adults = NumberStepper(
            f_ad,
            icon="👥",
            default_val=2,
            min_val=1,
            on_change=lambda val: self._save_current_settings()
        )
        self.step_adults.pack()

        f_ch = ctk.CTkFrame(r_params, fg_color="transparent")
        f_ch.pack(side="left", padx=(0, 6))
        ctk.CTkLabel(f_ch, text="Trẻ em", font=(FONT_FAMILY, 9, "bold"), text_color=COLOR_TEXT_MUTED).pack(anchor="w", pady=(0, 2))
        self.step_children = NumberStepper(
            f_ch,
            icon="👶",
            default_val=0,
            min_val=0,
            on_change=lambda val: self._save_current_settings()
        )
        self.step_children.pack()

        f_rm = ctk.CTkFrame(r_params, fg_color="transparent")
        f_rm.pack(side="left", padx=(0, 8))
        ctk.CTkLabel(f_rm, text="Phòng", font=(FONT_FAMILY, 9, "bold"), text_color=COLOR_TEXT_MUTED).pack(anchor="w", pady=(0, 2))
        self.step_rooms = NumberStepper(
            f_rm,
            icon="🛏",
            default_val=1,
            min_val=1,
            on_change=lambda val: self._save_current_settings()
        )
        self.step_rooms.pack()

        f_itv = ctk.CTkFrame(r_params, fg_color="transparent")
        f_itv.pack(side="left", padx=(0, 6))
        ctk.CTkLabel(f_itv, text="Chu kỳ (s)", font=(FONT_FAMILY, 9, "bold"), text_color=COLOR_TEXT_MUTED).pack(anchor="w", pady=(0, 2))
        self.in_interval = IconInput(
            f_itv,
            icon="⏱",
            default_value="0.01",
            width=72,
            height=32,
            on_change=lambda val: self._save_current_settings()
        )
        self.in_interval.pack()

        f_cnc = ctk.CTkFrame(r_params, fg_color="transparent")
        f_cnc.pack(side="left", padx=(0, 8))
        ctk.CTkLabel(f_cnc, text="Concurrent", font=(FONT_FAMILY, 9, "bold"), text_color=COLOR_TEXT_MUTED).pack(anchor="w", pady=(0, 2))
        self.in_concurrent = IconInput(
            f_cnc,
            icon="☷",
            default_value="25",
            width=72,
            height=32,
            on_change=lambda val: self._save_current_settings()
        )
        self.in_concurrent.pack()

        f_sw = ctk.CTkFrame(r_params, fg_color="transparent")
        f_sw.pack(side="left", padx=(4, 0), pady=(14, 0))
        self.switch_ultra = ctk.CTkSwitch(
            f_sw,
            text="ULTRA FAST",
            font=(FONT_FAMILY, 9, "bold"),
            text_color=COLOR_TEXT_MAIN,
            progress_color=COLOR_PRIMARY_BLUE,
            width=36,
            command=self._save_current_settings
        )
        self.switch_ultra.select()
        self.switch_ultra.pack()

        # Hàng 4: Hàng Nút Hành Động
        r_btns = ctk.CTkFrame(body, fg_color="transparent")
        r_btns.pack(fill="x", pady=(2, 0))

        self.btn_check = ctk.CTkButton(
            r_btns,
            text="🔍 Check phòng",
            font=(FONT_FAMILY, 11, "bold"),
            fg_color="#1e293b",
            hover_color="#334155",
            text_color="#38bdf8",
            border_width=1,
            border_color="#334155",
            height=38,
            width=115,
            corner_radius=8,
            command=self._handle_single_check
        )
        self.btn_check.pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            r_btns,
            text="📁 Template",
            font=(FONT_FAMILY, 11),
            fg_color="#1e293b",
            hover_color="#334155",
            text_color=COLOR_TEXT_MAIN,
            border_width=1,
            border_color="#334155",
            height=38,
            width=88,
            corner_radius=8,
            command=lambda: self.sidebar.set_active_tab("template")
        ).pack(side="left", padx=(0, 6))

        self.btn_stop = ctk.CTkButton(
            r_btns,
            text="⏹ Dừng",
            font=(FONT_FAMILY, 12, "bold"),
            fg_color="#450a0a",
            hover_color="#7f1d1d",
            text_color="#fb7185",
            border_color="#991b1b",
            border_width=1,
            width=80,
            height=38,
            corner_radius=8,
            command=self._handle_stop_click
        )
        self.btn_stop.pack(side="left", padx=(0, 6))

        self.btn_start = ctk.CTkButton(
            r_btns,
            text="▶ BẮT ĐẦU SĂN PHÒNG",
            font=(FONT_FAMILY, 12, "bold"),
            fg_color=COLOR_GREEN_START,
            hover_color=COLOR_GREEN_HOVER,
            text_color="#ffffff",
            height=38,
            corner_radius=8,
            command=self._handle_start
        )
        self.btn_start.pack(side="left", fill="x", expand=True)

    # =========================================================================
    # CỘT PHẢI: MÀN HÌNH MÁY TÍNH GIÁM SÁT REALTIME (COMPUTER MONITOR CONSOLE)
    # =========================================================================
    def _create_card_computer_monitor_console(self, parent):
        monitor_wrapper = ctk.CTkFrame(parent, fg_color="transparent")
        monitor_wrapper.pack(fill="both", expand=True)

        # Thân màn hình máy tính (Sleek Dark Slate Container)
        monitor_screen = ctk.CTkFrame(
            monitor_wrapper,
            fg_color=COLOR_CARD_BG,
            corner_radius=10,
            border_width=1,
            border_color=COLOR_CARD_BORDER
        )
        monitor_screen.pack(fill="both", expand=True)

        # 1. Bezel trên cùng (Top Monitor Header Bar)
        bezel_top = ctk.CTkFrame(monitor_screen, fg_color="#0c1322", height=38, corner_radius=8)
        bezel_top.pack(fill="x", padx=6, pady=(6, 4))
        bezel_top.pack_propagate(False)

        # 3 nút chấm tròn Mac / Workstation (Đỏ, Vàng, Xanh)
        dots_box = ctk.CTkFrame(bezel_top, fg_color="transparent")
        dots_box.pack(side="left", padx=(8, 6))
        for color in ("#f43f5e", "#f59e0b", "#10b981"):
            ctk.CTkFrame(dots_box, fg_color=color, width=10, height=10, corner_radius=5).pack(side="left", padx=2)

        # Tiêu đề Monitor
        ctk.CTkLabel(
            bezel_top,
            text="HOAN VUONG WORKSTATION CONSOLE · v2.0",
            font=(FONT_FAMILY, 10, "bold"),
            text_color="#f8fafc"
        ).pack(side="left", padx=6)

        self.lbl_hud_live_status = ctk.CTkLabel(
            bezel_top,
            text="● SẴN SÀNG",
            font=(FONT_FAMILY, 9, "bold"),
            text_color="#10b981"
        )
        self.lbl_hud_live_status.pack(side="left", padx=6)

        # Điều khiển bên phải: Nút lưu log
        ctrl_right = ctk.CTkFrame(bezel_top, fg_color="transparent")
        ctrl_right.pack(side="right", padx=(0, 6))

        ctk.CTkButton(
            ctrl_right,
            text="💾 Xuất Log",
            font=(FONT_FAMILY, 9),
            fg_color="#1e293b",
            hover_color="#334155",
            text_color="#cbd5e1",
            height=24,
            width=68,
            corner_radius=4,
            command=self._save_logs
        ).pack(side="right", padx=2)

        # 2. Bên trong màn hình (Screen Content)
        screen_content = ctk.CTkFrame(monitor_screen, fg_color="transparent")
        screen_content.pack(fill="both", expand=True, padx=6, pady=(0, 6))

        # A. Dải 6 KPI Metrics HUD Display
        kpi_bar = ctk.CTkFrame(screen_content, fg_color="transparent")
        kpi_bar.pack(fill="x", pady=(0, 6))
        kpi_bar.grid_columnconfigure((0, 1, 2, 3, 4, 5), weight=1)

        # HUD Card 1: Khách sạn
        f_k1 = ctk.CTkFrame(kpi_bar, fg_color="#0d1322", height=48, corner_radius=6, border_width=1, border_color="#1e293b")
        f_k1.grid(row=0, column=0, sticky="ew", padx=2)
        f_k1.pack_propagate(False)
        ctk.CTkLabel(f_k1, text="🏨 Khách sạn", font=(FONT_FAMILY, 8, "bold"), text_color="#94a3b8").pack(anchor="w", padx=6, pady=(3, 0))
        self.lbl_hud_hotels = ctk.CTkLabel(f_k1, text="0 đã chọn", font=(FONT_FAMILY, 10, "bold"), text_color="#38bdf8")
        self.lbl_hud_hotels.pack(anchor="w", padx=6)

        # HUD Card 2: Template
        f_k2 = ctk.CTkFrame(kpi_bar, fg_color="#0d1322", height=48, corner_radius=6, border_width=1, border_color="#1e293b")
        f_k2.grid(row=0, column=1, sticky="ew", padx=2)
        f_k2.pack_propagate(False)
        ctk.CTkLabel(f_k2, text="📁 Template", font=(FONT_FAMILY, 8, "bold"), text_color="#94a3b8").pack(anchor="w", padx=6, pady=(3, 0))
        self.lbl_hud_templates = ctk.CTkLabel(f_k2, text="0 sẵn sàng", font=(FONT_FAMILY, 10, "bold"), text_color="#c084fc")
        self.lbl_hud_templates.pack(anchor="w", padx=6)

        # HUD Card 3: NetClock
        f_k3 = ctk.CTkFrame(kpi_bar, fg_color="#0d1322", height=48, corner_radius=6, border_width=1, border_color="#1e293b")
        f_k3.grid(row=0, column=2, sticky="ew", padx=2)
        f_k3.pack_propagate(False)
        ctk.CTkLabel(f_k3, text="🌐 NetClock", font=(FONT_FAMILY, 8, "bold"), text_color="#94a3b8").pack(anchor="w", padx=6, pady=(3, 0))
        self.lbl_hud_netclock = ctk.CTkLabel(f_k3, text="< 50ms", font=(FONT_FAMILY, 10, "bold"), text_color="#34d399")
        self.lbl_hud_netclock.pack(anchor="w", padx=6)

        # HUD Card 4: Lượt quét
        f_k4 = ctk.CTkFrame(kpi_bar, fg_color="#0d1322", height=48, corner_radius=6, border_width=1, border_color="#1e293b")
        f_k4.grid(row=0, column=3, sticky="ew", padx=2)
        f_k4.pack_propagate(False)
        ctk.CTkLabel(f_k4, text="⚡ Lượt quét", font=(FONT_FAMILY, 8, "bold"), text_color="#94a3b8").pack(anchor="w", padx=6, pady=(3, 0))
        self.lbl_hud_scans = ctk.CTkLabel(f_k4, text="0 loops", font=(FONT_FAMILY, 10, "bold"), text_color="#fbbf24")
        self.lbl_hud_scans.pack(anchor="w", padx=6)

        # HUD Card 5: Thành công
        f_k5 = ctk.CTkFrame(kpi_bar, fg_color="#0d1322", height=48, corner_radius=6, border_width=1, border_color="#1e293b")
        f_k5.grid(row=0, column=4, sticky="ew", padx=2)
        f_k5.pack_propagate(False)
        ctk.CTkLabel(f_k5, text="🎯 Thành công", font=(FONT_FAMILY, 8, "bold"), text_color="#94a3b8").pack(anchor="w", padx=6, pady=(3, 0))
        self.lbl_hud_success = ctk.CTkLabel(f_k5, text="0 đơn", font=(FONT_FAMILY, 10, "bold"), text_color="#10b981")
        self.lbl_hud_success.pack(anchor="w", padx=6)

        # HUD Card 6: Động cơ
        f_k6 = ctk.CTkFrame(kpi_bar, fg_color="#0d1322", height=48, corner_radius=6, border_width=1, border_color="#1e293b")
        f_k6.grid(row=0, column=5, sticky="ew", padx=2)
        f_k6.pack_propagate(False)
        ctk.CTkLabel(f_k6, text="🚀 Động cơ", font=(FONT_FAMILY, 8, "bold"), text_color="#94a3b8").pack(anchor="w", padx=6, pady=(3, 0))
        self.lbl_hud_engine = ctk.CTkLabel(f_k6, text="Ultra Fast", font=(FONT_FAMILY, 10, "bold"), text_color="#38bdf8")
        self.lbl_hud_engine.pack(anchor="w", padx=6)

        # C. Màn hình Console Terminal
        term_wrapper = ctk.CTkFrame(screen_content, fg_color="transparent")
        term_wrapper.pack(fill="both", expand=True, pady=(2, 0))

        self.terminal = LogTerminal(term_wrapper, height=480)
        self.terminal.pack(fill="both", expand=True)

    def _update_hud_metrics(self):
        """Cập nhật các số liệu trên thanh HUD theo thời gian thực."""
        try:
            if hasattr(self, 'lbl_hud_hotels') and hasattr(self, 'table_hotels'):
                sel = len(self.table_hotels.get_selected_hotels())
                total = len(self.table_hotels.hotels)
                self.lbl_hud_hotels.configure(text=f"{sel}/{total} chọn")

            if hasattr(self, 'lbl_hud_templates') and hasattr(self, 'template_manager'):
                cnt = len(self.template_manager.cached_templates)
                self.lbl_hud_templates.configure(text=f"{cnt} sẵn sàng")

            if hasattr(self, 'lbl_hud_scans') and hasattr(self, 'hunter'):
                self.lbl_hud_scans.configure(text=f"{self.hunter.total_scans} loops")

            if hasattr(self, 'lbl_hud_success') and hasattr(self, 'history_manager'):
                succ = sum(1 for r in self.history_manager.records if r.is_success)
                self.lbl_hud_success.configure(text=f"{succ} đơn")

            if hasattr(self, 'lbl_hud_live_status'):
                if self.hunter and self.hunter.is_running:
                    self.lbl_hud_live_status.configure(text="● ĐANG SĂN PHÒNG", text_color="#38bdf8")
                else:
                    self.lbl_hud_live_status.configure(text="● SẴN SÀNG", text_color="#10b981")
        except Exception:
            pass

        # Lên lịch tự động cập nhật lại sau 400ms
        try:
            self.after(400, self._update_hud_metrics)
        except Exception:
            pass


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
            def _log():
                try:
                    self.log("Đã tải danh sách khách sạn từ hotels_basic.json", "INFO")
                    self.log(f"Đã đồng bộ thời gian máy chủ (NetClock). Sai số: {offset:.3f}s", "INFO")
                except Exception:
                    pass
            try:
                self.after(0, _log)
            except Exception:
                pass
        threading.Thread(target=_sync_clock, daemon=True).start()

        # Nạp token từ active account hoặc cache
        act_acc = self.account_manager.get_active_account()
        if act_acc and act_acc.access_token:
            self.access_token = act_acc.access_token
            self.http_client.set_tokens(act_acc.access_token, act_acc.extra.get("vin3s_token", act_acc.access_token))
            if act_acc.villa_owner_id:
                self.in_owner.set(act_acc.villa_owner_id)
            self.log(f"Tài khoản đang hoạt động: {act_acc.username} (Trạng thái: {act_acc.status})", "INFO")
        else:
            saved = self.auth_service.load_cache()
            if saved and saved.get("access_token"):
                self.access_token = saved["access_token"]
                self.http_client.set_tokens(saved["access_token"], saved.get("vin3s_token"))
                if saved.get("villa_owner_id"):
                    self.in_owner.set(saved["villa_owner_id"])
                self.log("Đăng nhập thành công - token hợp lệ", "INFO")

        # Nạp danh sách khách sạn & cập nhật tóm tắt tài nguyên
        self._reload_hotels()
        self._update_resource_summary()

        # Nạp lại toàn bộ cấu hình đã lưu trước đó (Auto-Restore Settings)
        saved_settings = SettingsManager.load_settings()
        import datetime
        from ui.components.date_picker import parse_date
        today = datetime.date.today()

        if saved_settings:
            if saved_settings.get("villa_owner_id"):
                self.in_owner.set(saved_settings["villa_owner_id"])
            if saved_settings.get("checkin_iso"):
                try:
                    c_date = parse_date(saved_settings["checkin_iso"])
                    if c_date < today:
                        # Nếu ngày lưu trong settings là ngày cũ trong quá khứ, tự động chuyển về ngày hiện tại
                        self.in_checkin.set_date(today)
                        self.in_checkout.set_date(today + datetime.timedelta(days=1))
                    else:
                        self.in_checkin.set_iso(saved_settings["checkin_iso"])
                        if saved_settings.get("checkout_iso"):
                            self.in_checkout.set_iso(saved_settings["checkout_iso"])
                    self._update_nights_badge()
                except Exception:
                    pass
            if saved_settings.get("adults") is not None:
                try:
                    self.step_adults.set(int(saved_settings["adults"]))
                except Exception:
                    pass
            if saved_settings.get("children") is not None:
                try:
                    self.step_children.set(int(saved_settings["children"]))
                except Exception:
                    pass
            if saved_settings.get("rooms") is not None:
                try:
                    self.step_rooms.set(int(saved_settings["rooms"]))
                except Exception:
                    pass
            if saved_settings.get("interval"):
                self.in_interval.set(str(saved_settings["interval"]))
            if saved_settings.get("concurrent"):
                self.in_concurrent.set(str(saved_settings["concurrent"]))
            if "ultra_fast" in saved_settings:
                if saved_settings["ultra_fast"]:
                    self.switch_ultra.select()
                else:
                    self.switch_ultra.deselect()
            if "use_all_if_none" in saved_settings and hasattr(self, 'chk_use_all_if_none'):
                if saved_settings["use_all_if_none"]:
                    self.chk_use_all_if_none.select()
                else:
                    self.chk_use_all_if_none.deselect()
            if saved_settings.get("selected_hotel_ids") and hasattr(self, 'table_hotels'):
                try:
                    sel_ids = set(saved_settings["selected_hotel_ids"])
                    for hid, var in self.table_hotels.checkbox_vars.items():
                        var.set(hid in sel_ids)
                    self.table_hotels._update_counter()
                    if hasattr(self, 'lbl_hotel_badge'):
                        self.lbl_hotel_badge.configure(text=self.table_hotels.get_count_text())
                except Exception:
                    pass
            if saved_settings.get("booker_last") and hasattr(self, 'in_booker_last'):
                self.in_booker_last.delete(0, "end")
                self.in_booker_last.insert(0, saved_settings["booker_last"])
            if saved_settings.get("booker_first") and hasattr(self, 'in_booker_first'):
                self.in_booker_first.delete(0, "end")
                self.in_booker_first.insert(0, saved_settings["booker_first"])
            if saved_settings.get("booker_email") and hasattr(self, 'in_booker_email'):
                self.in_booker_email.delete(0, "end")
                self.in_booker_email.insert(0, saved_settings["booker_email"])
            if saved_settings.get("booker_phone") and hasattr(self, 'in_booker_phone'):
                self.in_booker_phone.delete(0, "end")
                self.in_booker_phone.insert(0, saved_settings["booker_phone"])

            if saved_settings.get("guest_last") and hasattr(self, 'in_guest_last'):
                self.in_guest_last.delete(0, "end")
                self.in_guest_last.insert(0, saved_settings["guest_last"])
            if saved_settings.get("guest_first") and hasattr(self, 'in_guest_first'):
                self.in_guest_first.delete(0, "end")
                self.in_guest_first.insert(0, saved_settings["guest_first"])
            if saved_settings.get("guest_email") and hasattr(self, 'in_guest_email'):
                self.in_guest_email.delete(0, "end")
                self.in_guest_email.insert(0, saved_settings["guest_email"])
            if saved_settings.get("guest_phone") and hasattr(self, 'in_guest_phone'):
                self.in_guest_phone.delete(0, "end")
                self.in_guest_phone.insert(0, saved_settings["guest_phone"])

            self.log("Đã tự động phục hồi cấu hình & thông số đặt phòng từ phiên trước.", "INFO")

    def _save_current_settings(self):
        """Lưu lại toàn bộ thông số đặt phòng hiện tại vào app_settings.json."""
        try:
            if not hasattr(self, 'in_owner') or not hasattr(self, 'in_checkin'):
                return
            sel_hotels = []
            if hasattr(self, 'table_hotels') and hasattr(self.table_hotels, 'get_selected_hotels'):
                sel_hotels = [h.hotel_id for h in self.table_hotels.get_selected_hotels()]

            data = {
                "villa_owner_id": self.in_owner.get().strip(),
                "checkin_iso": self.in_checkin.get_iso(),
                "checkout_iso": self.in_checkout.get_iso(),
                "adults": self.step_adults.get(),
                "children": self.step_children.get(),
                "rooms": self.step_rooms.get(),
                "interval": self.in_interval.get().strip(),
                "concurrent": self.in_concurrent.get().strip(),
                "ultra_fast": bool(self.switch_ultra.get()),
                "use_all_if_none": bool(self.chk_use_all_if_none.get()) if hasattr(self, 'chk_use_all_if_none') else True,
                "selected_hotel_ids": sel_hotels
            }
            if hasattr(self, 'in_booker_last'):
                data["booker_last"] = self.in_booker_last.get().strip()
                data["booker_first"] = self.in_booker_first.get().strip()
                data["booker_email"] = self.in_booker_email.get().strip()
                data["booker_phone"] = self.in_booker_phone.get().strip()

            if hasattr(self, 'in_guest_last'):
                data["guest_last"] = self.in_guest_last.get().strip()
                data["guest_first"] = self.in_guest_first.get().strip()
                data["guest_email"] = self.in_guest_email.get().strip()
                data["guest_phone"] = self.in_guest_phone.get().strip()

            SettingsManager.save_settings(data)
        except Exception:
            pass

    def _on_app_close(self):
        """Xử lý tự động lưu cấu hình và dọn dẹp khi đóng ứng dụng."""
        self._save_current_settings()
        if self.hunter and self.hunter.is_running:
            self.hunter.stop()
        self.destroy()

    # =========================================================================
    # ACTIONS & EVENT HANDLERS
    # =========================================================================
    def _handle_sync_tokens(self):
        """Đồng bộ lại token từ cache cho tất cả tài khoản."""
        self.log("Đang đồng bộ lại token từ bộ nhớ phiên...", "INFO")
        saved = self.auth_service.load_cache()
        if saved and saved.get("access_token"):
            self.access_token = saved["access_token"]
            if saved.get("villa_owner_id"):
                self.in_owner.set(saved["villa_owner_id"])
            self.log("Đã đồng bộ token thành công từ session_tokens.json", "SUCCESS")
            messagebox.showinfo("Thành công", "Đã đồng bộ lại phiên làm việc và token thành công!")
        else:
            self.log("Không tìm thấy token lưu trong cache.", "WARN")
            messagebox.showinfo("Thông báo", "Hiện chưa có token mới trong bộ nhớ đệm cache.")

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
                h = HotelItem.from_dict(it)
                if h.hotel_id and h.hotel_name:
                    hotels.append(h)

            self.table_hotels.set_hotels(hotels)
            self._on_hotel_selection_changed()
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
        self._save_current_settings()
        hotels = self.table_hotels.get_selected_hotels()
        if not hotels and self.chk_use_all_if_none.get():
            hotels = self.table_hotels.hotels

        act_acc = self.account_manager.get_active_account()
        user_email = act_acc.username if act_acc else (self.auth_service.user_data.get("email") or settings.BOOKER_EMAIL)

        user_id = (act_acc.user_id if act_acc and act_acc.user_id else self.auth_service.user_data.get("user_id"))
        if not user_id and self.access_token:
            try:
                import base64
                parts = self.access_token.split(".")
                if len(parts) >= 2:
                    p = parts[1] + "=" * (-len(parts[1]) % 4)
                    j = json.loads(base64.b64decode(p).decode("utf-8"))
                    user_id = j.get("sub") or j.get("nameid")
            except Exception:
                pass

        villa_owner_id = self.in_owner.get().strip() or (act_acc.villa_owner_id if act_acc else "")

        booker = self._get_current_booker_profile()

        count = self.template_manager.prepare_templates(
            hotels=hotels,
            booker=booker,
            arrival_iso=self.in_checkin.get(),
            departure_iso=self.in_checkout.get(),
            user_id=user_id,
            villa_owner_id=villa_owner_id,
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
        act_acc = self.account_manager.get_active_account()
        user_email = act_acc.username if act_acc else settings.BOOKER_EMAIL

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
                    account_used=user_email
                )
            self.after(0, self.view_history.refresh_list)
        threading.Thread(target=_th, daemon=True).start()

    def _handle_test_connection(self):
        self.log("Đang kiểm tra kết nối hệ thống & NetClock...", "INFO")
        def _th():
            offset = net_clock.sync()
            def _ui():
                self.log(f"Kiểm tra kết nối thành công! Sai số đồng hồ mạng: {offset:.3f}s", "SUCCESS")
                messagebox.showinfo("Kết nối OK", f"Kết nối máy chủ Vinpearl & CloudHMS bình thường!\nSai số NetClock: {offset:.3f}s")
            self.after(0, _ui)
        threading.Thread(target=_th, daemon=True).start()

    def _handle_stop_click(self):
        """Xử lý dừng tiến trình săn phòng tự động."""
        self.hunter.stop()
        self.log("Đã phát lệnh dừng quét tự động.", "WARN")
        self._on_hunter_stopped()

    def _handle_single_check(self):
        """Kiểm tra tình trạng phòng 1 lần và in bảng chi tiết ra Console mà không đặt phòng."""
        self._save_current_settings()
        act_acc = self.account_manager.get_active_account()
        if act_acc and act_acc.access_token:
            self.access_token = act_acc.access_token
            self.http_client.set_tokens(act_acc.access_token, act_acc.extra.get("vin3s_token", act_acc.access_token))
        elif not self.access_token:
            messagebox.showwarning("Cảnh báo", "Vui lòng Đăng nhập hoặc cấu hình Tài khoản trước khi kiểm tra phòng!")
            return
        else:
            self.http_client.set_tokens(self.access_token)

        hotels = self.table_hotels.get_selected_hotels()
        if not hotels:
            if self.chk_use_all_if_none.get():
                hotels = self.table_hotels.hotels
            else:
                messagebox.showwarning("Cảnh báo", "Vui lòng chọn ít nhất một khách sạn để kiểm tra!")
                return

        arr_iso = self.in_checkin.get()
        dep_iso = self.in_checkout.get()
        adults = self.step_adults.get()
        children = self.step_children.get()
        rooms = self.step_rooms.get()
        owner_id = self.in_owner.get().strip() or (act_acc.villa_owner_id if act_acc else "")

        user_id = (act_acc.user_id if act_acc and act_acc.user_id else self.auth_service.user_data.get("user_id", ""))
        if not user_id and self.access_token:
            try:
                import base64
                parts = self.access_token.split(".")
                if len(parts) >= 2:
                    p = parts[1] + "=" * (-len(parts[1]) % 4)
                    j = json.loads(base64.b64decode(p).decode("utf-8"))
                    user_id = j.get("sub") or j.get("nameid") or ""
            except Exception:
                pass

        self.log(f"🔍 Bắt đầu kiểm tra phòng cho {len(hotels)} khách sạn ({self.in_checkin.get_display()} ➔ {self.in_checkout.get_display()}) ...", "INFO")

        def _worker():
            total_found = 0
            for h in hotels:
                self.log(f"Đang kiểm tra: {h.hotel_name} ({h.hotel_code or h.display_code}) ...", "INFO")
                ok, msg, candidates = self.search_service.check_single_room_availability(
                    property_code=h.hotel_code,
                    property_id=h.hotel_id,
                    hotel_name=h.hotel_name,
                    arrival_date=arr_iso,
                    departure_date=dep_iso,
                    user_id=user_id,
                    villa_owner_id=owner_id,
                    adults=adults,
                    children=children,
                    rooms=rooms
                )
                if ok and candidates:
                    total_found += len(candidates)
                    self.log(f"✅ TÌM THẤY {len(candidates)} HẠNG PHÒNG TRỐNG TẠI: {h.hotel_name}", "SUCCESS")
                    booker_obj = self._get_current_booker_profile()
                    for c in candidates:
                        pts = f"{c.points_required} điểm" if c.points_required > 0 else f"{c.total_amount:,.0f} đ"
                        self.log(f"  • {c.room_type_name} [{c.room_type_code}] - Gói: {c.rate_plan_code} - Còn: {c.available_quantity} suất ({pts})", "INFO")
                        # Tự động nạp cấu trúc phòng thực tế vào kho Template
                        self.template_manager.add_candidate_template(
                            candidate=c,
                            booker=booker_obj,
                            arrival_iso=arr_iso,
                            departure_iso=dep_iso,
                            user_id=user_id,
                            villa_owner_id=owner_id,
                            adults=adults,
                            children=children,
                            rooms=rooms
                        )
                elif not ok:
                    self.log(f"⚠️ {msg}", "ERROR")
                else:
                    self.log(f"❌ {msg}", "WARN")
            
            if total_found > 0:
                self.log(f"🎉 Hoàn tất kiểm tra: Tổng cộng tìm thấy {total_found} phòng khả dụng (Đã tự động tạo {total_found} Template).", "SUCCESS")
            else:
                self.log("Đã kiểm tra xong: Hiện tại tất cả khách sạn đã chọn đều chưa mở allotment hoặc hết phòng.", "WARN")

        threading.Thread(target=_worker, daemon=True).start()

    def _handle_start(self):
        self._save_current_settings()
        act_acc = self.account_manager.get_active_account()
        if act_acc and act_acc.access_token:
            self.access_token = act_acc.access_token
            self.http_client.set_tokens(act_acc.access_token, act_acc.extra.get("vin3s_token", act_acc.access_token))
        elif not self.access_token:
            messagebox.showwarning("Cảnh báo", "Vui lòng Đăng nhập hoặc cấu hình Tài khoản trước khi bắt đầu!")
            return
        else:
            self.http_client.set_tokens(self.access_token)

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

        act_acc = self.account_manager.get_active_account()
        user_email = act_acc.username if act_acc else (self.auth_service.user_data.get("email") or settings.BOOKER_EMAIL)

        user_id = (act_acc.user_id if act_acc and act_acc.user_id else self.auth_service.user_data.get("user_id"))
        if not user_id and self.access_token:
            try:
                import base64
                parts = self.access_token.split(".")
                if len(parts) >= 2:
                    p = parts[1] + "=" * (-len(parts[1]) % 4)
                    j = json.loads(base64.b64decode(p).decode("utf-8"))
                    user_id = j.get("sub") or j.get("nameid")
            except Exception:
                pass

        villa_owner_id = self.in_owner.get().strip() or (act_acc.villa_owner_id if act_acc else "")

        booker = self._get_current_booker_profile()

        # Chuyển trạng thái nút giao diện: Bắt đầu hiển thị trạng thái đang săn -> Dừng sáng đỏ rực rỡ
        self.btn_start.configure(
            state="disabled",
            fg_color="#065f46",
            text_color_disabled="#34d399",
            text="⏳ ĐANG SĂN PHÒNG..."
        )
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
            user_id=user_id,
            villa_owner_id=villa_owner_id,
            adults=self.step_adults.get(),
            children=self.step_children.get(),
            rooms=self.step_rooms.get(),
            scan_interval=interval,
            max_concurrent=conc,
            ultra_fast_start=bool(self.switch_ultra.get())
        )

    def _on_hunter_stopped(self):
        """Khôi phục trạng thái nút Bắt đầu và Dừng về mặc định."""
        self.btn_start.configure(state="normal", fg_color=COLOR_GREEN_START, text="▶ BẮT ĐẦU SĂN PHÒNG")
        self.btn_stop.configure(
            state="normal",
            fg_color="#450a0a",
            hover_color="#7f1d1d",
            text_color="#fb7185",
            border_color="#991b1b",
            border_width=1
        )
        self._update_hud_metrics()

    def _on_booking_success(self, result: BookingResult, candidate: RoomCandidate):
        self.log(f"🎉 Đã đặt phòng thành công! Khách sạn: {candidate.hotel_name} | Mã: {result.reservation_number}", "SUCCESS")
        self._update_hud_metrics()
        act_acc = self.account_manager.get_active_account()
        user_email = act_acc.username if act_acc else settings.BOOKER_EMAIL
        self.history_manager.add_record(
            hotel_name=candidate.hotel_name,
            hotel_code=candidate.property_code or candidate.room_type_code,
            reservation_number=result.reservation_number,
            is_success=True,
            status_code=result.status_code,
            message="Đặt phòng thành công",
            account_used=user_email
        )
        self.view_history.refresh_list()
        self.hunter.stop()
        messagebox.showinfo("Thành công", f"🎉 ĐÃ ĐẶT PHÒNG THÀNH CÔNG!\nKhách sạn: {candidate.hotel_name}\nMã đặt phòng: {result.reservation_number}")

    def _on_booking_failed(self, result: BookingResult, candidate: RoomCandidate):
        self.log(f"Lỗi khi đặt phòng: {result.message}", "ERROR")
        act_acc = self.account_manager.get_active_account()
        user_email = act_acc.username if act_acc else settings.BOOKER_EMAIL
        self.history_manager.add_record(
            hotel_name=candidate.hotel_name,
            hotel_code=candidate.property_code or candidate.room_type_code,
            reservation_number=None,
            is_success=False,
            status_code=result.status_code,
            message=result.message,
            account_used=user_email
        )
        self.view_history.refresh_list()
