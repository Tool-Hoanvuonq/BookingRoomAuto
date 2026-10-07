import calendar
import datetime
import tkinter as tk
import customtkinter as ctk
from typing import Optional, Callable, Tuple
from ui.theme import (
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
    FONT_FAMILY,
    FONT_MONO
)
from ui.components.icon_input import IconInput

# Tông màu cam ấm chuẩn theo giao diện App Mobile (như trong ảnh mẫu)
COLOR_ORANGE_ACTIVE = "#e08b22"
COLOR_ORANGE_HOVER = "#c8781a"
COLOR_ORANGE_RANGE_BG = ("#ffedd5", "#431407")
COLOR_ORANGE_RANGE_TEXT = ("#9a3412", "#fdba74")

VIETNAMESE_WEEKDAYS = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "CN"]
SHORT_WEEKDAYS = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]


def parse_date(val: str) -> datetime.date:
    """Parse linh hoạt chuỗi ngày ISO (2026-02-09T00:00:00.0000000Z), YYYY-MM-DD hoặc DD/MM/YYYY thành datetime.date."""
    if not val or not str(val).strip():
        return datetime.date.today()

    clean_s = str(val).strip()

    # Dạng ISO hoặc có ký tự 'T'
    if "T" in clean_s:
        try:
            date_part = clean_s.split("T")[0]
            parts = date_part.split("-")
            return datetime.date(int(parts[0]), int(parts[1]), int(parts[2]))
        except Exception:
            pass

    # Dạng YYYY-MM-DD
    if "-" in clean_s:
        try:
            parts = clean_s.split("-")
            if len(parts) >= 3:
                return datetime.date(int(parts[0]), int(parts[1]), int(parts[2][:2]))
        except Exception:
            pass

    # Dạng DD/MM/YYYY
    if "/" in clean_s:
        try:
            parts = clean_s.split("/")
            if len(parts) >= 3:
                return datetime.date(int(parts[2][:4]), int(parts[1]), int(parts[0]))
        except Exception:
            pass

    return datetime.date.today()


def format_iso_datetime(d: datetime.date) -> str:
    """Format datetime.date thành chuỗi ISO CloudHMS chuẩn: YYYY-MM-DDT00:00:00.0000000Z."""
    return f"{d.strftime('%Y-%m-%d')}T00:00:00.0000000Z"


def format_human_date(d: datetime.date, show_weekday: bool = True) -> str:
    """Format date thành định dạng dễ đọc cho con người: DD/MM/YYYY (Thứ X)."""
    wd_str = SHORT_WEEKDAYS[d.weekday()]
    if show_weekday:
        return f"{d.strftime('%d/%m/%Y')} ({wd_str})"
    return d.strftime("%d/%m/%Y")


class DateRangeDialog(ctk.CTkToplevel):
    """
    Cửa sổ Popup Chọn Khoảng Ngày (Check-in ➔ Check-out) chuẩn 100% phong cách App Mobile.
    Click lần 1: Chọn ngày bắt đầu (Nhận phòng).
    Click lần 2: Chọn ngày kết thúc (Trả phòng).
    Tô màu dải ngày chọn trực quan, tính số đêm lưu trú và áp dụng đồng thời cả 2 ngày.
    """

    def __init__(
        self,
        parent,
        initial_start: str = "",
        initial_end: str = "",
        on_range_selected: Optional[Callable[[datetime.date, datetime.date], None]] = None
    ):
        super().__init__(parent)
        self.title("Chọn Ngày Nhận & Trả Phòng")
        self.geometry("420x540")
        self.resizable(False, False)
        self.configure(fg_color=COLOR_APP_BG)
        self.transient(parent)
        self.grab_set()

        self.on_range_selected = on_range_selected

        # Khởi tạo ngày
        self.start_date = parse_date(initial_start)
        self.end_date = parse_date(initial_end)

        if self.end_date <= self.start_date:
            self.end_date = self.start_date + datetime.timedelta(days=1)

        self.view_year = self.start_date.year
        self.view_month = self.start_date.month

        # Trạng thái chọn: True nếu vừa click chọn start, chờ click end
        self.is_selecting_end = False

        self._build_ui()
        self._render_calendar()

        # Căn giữa cửa sổ cha
        self.update_idletasks()
        try:
            px = parent.winfo_rootx() + (parent.winfo_width() - 420) // 2
            py = parent.winfo_rooty() + (parent.winfo_height() - 540) // 2
            self.geometry(f"+{max(0, px)}+{max(0, py)}")
        except Exception:
            pass

    def _build_ui(self):
        # 1. Header Banner: Hiển thị Ngày nhận ➔ Ngày trả và số đêm
        banner_f = ctk.CTkFrame(self, fg_color=COLOR_CARD_BG, corner_radius=10, border_width=1, border_color=COLOR_CARD_BORDER)
        banner_f.pack(fill="x", padx=14, pady=(12, 6))

        b_inner = ctk.CTkFrame(banner_f, fg_color="transparent")
        b_inner.pack(fill="both", expand=True, padx=12, pady=10)

        top_info = ctk.CTkFrame(b_inner, fg_color="transparent")
        top_info.pack(fill="x")

        # Cột nhận phòng
        f_in = ctk.CTkFrame(top_info, fg_color="transparent")
        f_in.pack(side="left", expand=True, fill="x")
        ctk.CTkLabel(f_in, text="NHẬN PHÒNG", font=(FONT_FAMILY, 9, "bold"), text_color=COLOR_TEXT_MUTED).pack(anchor="w")
        self.lbl_banner_checkin = ctk.CTkLabel(f_in, text="", font=(FONT_FAMILY, 12, "bold"), text_color=COLOR_TEXT_MAIN)
        self.lbl_banner_checkin.pack(anchor="w")

        # Mũi tên ở giữa
        ctk.CTkLabel(top_info, text="➔", font=(FONT_FAMILY, 14, "bold"), text_color=COLOR_ORANGE_ACTIVE).pack(side="left", padx=8)

        # Cột trả phòng
        f_out = ctk.CTkFrame(top_info, fg_color="transparent")
        f_out.pack(side="left", expand=True, fill="x")
        ctk.CTkLabel(f_out, text="TRẢ PHÒNG", font=(FONT_FAMILY, 9, "bold"), text_color=COLOR_TEXT_MUTED).pack(anchor="w")
        self.lbl_banner_checkout = ctk.CTkLabel(f_out, text="", font=(FONT_FAMILY, 12, "bold"), text_color=COLOR_TEXT_MAIN)
        self.lbl_banner_checkout.pack(anchor="w")

        # Dòng hướng dẫn / số đêm
        self.lbl_guide = ctk.CTkLabel(
            b_inner,
            text="",
            font=(FONT_FAMILY, 10, "bold"),
            text_color=COLOR_ORANGE_ACTIVE
        )
        self.lbl_guide.pack(anchor="w", pady=(4, 0))

        # 2. Thanh điều hướng Tháng / Năm (Tháng X - YYYY)
        nav_f = ctk.CTkFrame(self, fg_color="transparent")
        nav_f.pack(fill="x", padx=14, pady=(2, 4))

        ctk.CTkButton(
            nav_f,
            text="◀",
            width=32,
            height=28,
            font=(FONT_FAMILY, 11),
            fg_color=("#f1f5f9", "#1e293b"),
            hover_color=("#e2e8f0", "#334155"),
            text_color=COLOR_TEXT_MAIN,
            corner_radius=6,
            command=self._prev_month
        ).pack(side="left")

        self.lbl_month_year = ctk.CTkLabel(
            nav_f,
            text="",
            font=(FONT_FAMILY, 13, "bold"),
            text_color=COLOR_TEXT_MAIN
        )
        self.lbl_month_year.pack(side="left", expand=True)

        ctk.CTkButton(
            nav_f,
            text="▶",
            width=32,
            height=28,
            font=(FONT_FAMILY, 11),
            fg_color=("#f1f5f9", "#1e293b"),
            hover_color=("#e2e8f0", "#334155"),
            text_color=COLOR_TEXT_MAIN,
            corner_radius=6,
            command=self._next_month
        ).pack(side="right")

        # 3. Khung Lịch Tháng (Grid các ngày)
        self.cal_card = ctk.CTkFrame(self, fg_color=COLOR_CARD_BG, corner_radius=10, border_width=1, border_color=COLOR_CARD_BORDER)
        self.cal_card.pack(fill="both", expand=True, padx=14, pady=4)

        # 4. Phím tắt chọn nhanh tiện lợi
        preset_f = ctk.CTkFrame(self, fg_color="transparent")
        preset_f.pack(fill="x", padx=14, pady=(6, 2))

        ctk.CTkButton(preset_f, text="Hôm nay (1 đêm)", font=(FONT_FAMILY, 9), fg_color="#f8fafc", hover_color="#e2e8f0", text_color=COLOR_TEXT_MAIN, border_width=1, border_color=COLOR_CARD_BORDER, height=24, corner_radius=5, command=lambda: self._set_preset_relative(0, 1)).pack(side="left", padx=(0, 4))
        ctk.CTkButton(preset_f, text="Ngày mai (1 đêm)", font=(FONT_FAMILY, 9), fg_color="#f8fafc", hover_color="#e2e8f0", text_color=COLOR_TEXT_MAIN, border_width=1, border_color=COLOR_CARD_BORDER, height=24, corner_radius=5, command=lambda: self._set_preset_relative(1, 1)).pack(side="left", padx=(0, 4))
        ctk.CTkButton(preset_f, text="+2 đêm", font=(FONT_FAMILY, 9), fg_color="#f8fafc", hover_color="#e2e8f0", text_color=COLOR_TEXT_MAIN, border_width=1, border_color=COLOR_CARD_BORDER, height=24, corner_radius=5, command=lambda: self._set_preset_nights(2)).pack(side="left", padx=(0, 4))
        ctk.CTkButton(preset_f, text="+3 đêm", font=(FONT_FAMILY, 9), fg_color="#f8fafc", hover_color="#e2e8f0", text_color=COLOR_TEXT_MAIN, border_width=1, border_color=COLOR_CARD_BORDER, height=24, corner_radius=5, command=lambda: self._set_preset_nights(3)).pack(side="left")

        # 5. Hàng nút Hành động & Nút Xác Nhận To Nổi Bật (Như App Mobile)
        action_f = ctk.CTkFrame(self, fg_color="transparent")
        action_f.pack(fill="x", padx=14, pady=(6, 12))

        ctk.CTkButton(
            action_f,
            text="Đóng",
            font=(FONT_FAMILY, 11),
            fg_color="#f1f5f9",
            hover_color="#e2e8f0",
            text_color=COLOR_TEXT_MAIN,
            width=65,
            height=38,
            corner_radius=8,
            command=self.destroy
        ).pack(side="left", padx=(0, 8))

        self.btn_confirm = ctk.CTkButton(
            action_f,
            text="Xác nhận 1 đêm",
            font=(FONT_FAMILY, 12, "bold"),
            fg_color=COLOR_ORANGE_ACTIVE,
            hover_color=COLOR_ORANGE_HOVER,
            text_color="#ffffff",
            height=38,
            corner_radius=8,
            command=self._confirm_apply
        )
        self.btn_confirm.pack(side="left", fill="x", expand=True)

    def _update_banner(self):
        """Cập nhật thông tin hiển thị trên banner và nút xác nhận."""
        in_str = format_human_date(self.start_date)
        self.lbl_banner_checkin.configure(text=in_str)

        if self.is_selecting_end or not self.end_date:
            self.lbl_banner_checkout.configure(text="Chọn ngày trả...")
            self.lbl_guide.configure(text="👉 Vui lòng chọn ngày trả phòng (Click thứ 2)")
            self.btn_confirm.configure(text="Chọn ngày trả phòng", state="disabled", fg_color="#94a3b8")
        else:
            out_str = format_human_date(self.end_date)
            self.lbl_banner_checkout.configure(text=out_str)
            nights = (self.end_date - self.start_date).days
            if nights < 1:
                nights = 1
            self.lbl_guide.configure(text=f"🌙 Tổng thời gian lưu trú: {nights} đêm ({in_str} ➔ {out_str})")
            self.btn_confirm.configure(text=f"Xác nhận {nights} đêm", state="normal", fg_color=COLOR_ORANGE_ACTIVE)

    def _render_calendar(self):
        """Vẽ lại bảng lịch theo chuẩn App Mobile."""
        for w in list(self.cal_card.winfo_children()):
            try:
                if w.winfo_exists():
                    w.destroy()
            except Exception:
                pass

        self.lbl_month_year.configure(text=f"Tháng {self.view_month} - {self.view_year}")
        self._update_banner()

        # Hàng thứ trong tuần: Thứ 2 -> CN (Thứ 7 & CN màu đỏ/cam như app)
        for col, wd in enumerate(VIETNAMESE_WEEKDAYS):
            is_weekend = (col >= 5)
            lbl = ctk.CTkLabel(
                self.cal_card,
                text=wd,
                font=(FONT_FAMILY, 10, "bold"),
                text_color="#ef4444" if is_weekend else COLOR_TEXT_MUTED,
                width=50,
                height=24
            )
            lbl.grid(row=0, column=col, padx=1, pady=(6, 4))

        # Lưới các ngày
        cal = calendar.monthcalendar(self.view_year, self.view_month)
        today = datetime.date.today()

        for r_idx, week in enumerate(cal):
            for c_idx, day_num in enumerate(week):
                if day_num == 0:
                    continue

                curr_date = datetime.date(self.view_year, self.view_month, day_num)
                is_start = (curr_date == self.start_date)
                is_end = (self.end_date is not None and curr_date == self.end_date and not self.is_selecting_end)
                is_in_range = (
                    self.end_date is not None and
                    not self.is_selecting_end and
                    self.start_date < curr_date < self.end_date
                )
                is_today = (curr_date == today)

                # Xác định style nút
                if is_start or is_end:
                    btn_fg = COLOR_ORANGE_ACTIVE
                    btn_text_color = "#ffffff"
                    btn_hover = COLOR_ORANGE_HOVER
                    btn_font = (FONT_FAMILY, 11, "bold")
                    radius = 16
                elif is_in_range:
                    btn_fg = COLOR_ORANGE_RANGE_BG
                    btn_text_color = COLOR_ORANGE_RANGE_TEXT
                    btn_hover = "#fed7aa"
                    btn_font = (FONT_FAMILY, 11, "bold")
                    radius = 4
                elif is_today:
                    btn_fg = ("#fef3c7", "#451a03")
                    btn_text_color = ("#b45309", "#fcd34d")
                    btn_hover = "#fde68a"
                    btn_font = (FONT_FAMILY, 10, "bold")
                    radius = 6
                else:
                    btn_fg = "transparent"
                    btn_text_color = COLOR_TEXT_MAIN
                    btn_hover = ("#f1f5f9", "#334155")
                    btn_font = (FONT_FAMILY, 10)
                    radius = 6

                btn = ctk.CTkButton(
                    self.cal_card,
                    text=str(day_num),
                    width=46,
                    height=30,
                    font=btn_font,
                    fg_color=btn_fg,
                    hover_color=btn_hover,
                    text_color=btn_text_color,
                    corner_radius=radius,
                    command=lambda d=curr_date: self._handle_day_click(d)
                )
                btn.grid(row=r_idx + 1, column=c_idx, padx=1, pady=2)

    def _handle_day_click(self, d: datetime.date):
        """
        Xử lý cơ chế chọn thông minh:
        - Lần click 1: Đặt ngày nhận (Start Date)
        - Lần click 2: Đặt ngày trả (End Date)
        """
        if not self.is_selecting_end:
            # Click lần 1: Đặt ngày nhận phòng
            self.start_date = d
            self.end_date = None
            self.is_selecting_end = True
        else:
            # Click lần 2: Đặt ngày trả phòng
            if d > self.start_date:
                self.end_date = d
                self.is_selecting_end = False
            elif d == self.start_date:
                # Chọn cùng ngày -> Tự động thành 1 đêm
                self.end_date = self.start_date + datetime.timedelta(days=1)
                self.is_selecting_end = False
            else:
                # Nếu click ngày nhỏ hơn -> Reset thành ngày bắt đầu mới
                self.start_date = d
                self.end_date = None
                self.is_selecting_end = True

        self._render_calendar()

    def _prev_month(self):
        if self.view_month == 1:
            self.view_month = 12
            self.view_year -= 1
        else:
            self.view_month -= 1
        self._render_calendar()

    def _next_month(self):
        if self.view_month == 12:
            self.view_month = 1
            self.view_year += 1
        else:
            self.view_month += 1
        self._render_calendar()

    def _set_preset_relative(self, start_offset: int, nights: int):
        today = datetime.date.today()
        self.start_date = today + datetime.timedelta(days=start_offset)
        self.end_date = self.start_date + datetime.timedelta(days=nights)
        self.is_selecting_end = False
        self.view_year = self.start_date.year
        self.view_month = self.start_date.month
        self._render_calendar()

    def _set_preset_nights(self, nights: int):
        self.end_date = self.start_date + datetime.timedelta(days=nights)
        self.is_selecting_end = False
        self._render_calendar()

    def _confirm_apply(self):
        if not self.end_date or self.end_date <= self.start_date:
            self.end_date = self.start_date + datetime.timedelta(days=1)

        if self.on_range_selected:
            self.on_range_selected(self.start_date, self.end_date)

        self.destroy()


class DatePickerInput(IconInput):
    """
    Ô nhập ngày tháng thông minh:
    - Hiển thị ngày dạng Người đọc được: `DD/MM/YYYY (Thứ X)`.
    - Trả về ISO string `YYYY-MM-DDT00:00:00.0000000Z` khi gọi `.get()` hoặc `.get_iso()` cho API.
    - Click vào mở Popup Range Calendar chọn cả ngày nhận và trả phòng cùng lúc 1 chạm!
    """

    def __init__(
        self,
        master,
        default_value: str = "",
        picker_title: str = "Chọn Ngày Nhận & Trả Phòng",
        on_range_selected: Optional[Callable[[str, str], None]] = None,
        on_change: Optional[Callable[[str], None]] = None,
        **kwargs
    ):
        self.picker_title = picker_title
        self.on_range_selected = on_range_selected
        self.on_change_callback = on_change

        self._current_date: datetime.date = parse_date(default_value)
        human_text = format_human_date(self._current_date)

        # Tham chiếu tới buddy widget (ô ngày còn lại)
        self.buddy_widget: Optional["DatePickerInput"] = None

        super().__init__(
            master,
            icon="📅",
            default_value=human_text,
            suffix_btn_text="🗓️",
            suffix_btn_cmd=self.open_range_picker,
            **kwargs
        )

        # Mở lịch khi click đúp hoặc click icon
        self.lbl_icon.bind("<Button-1>", lambda e: self.open_range_picker())
        self.entry.bind("<Double-Button-1>", lambda e: self.open_range_picker())

    def set_buddy(self, buddy: "DatePickerInput"):
        """Gắn kết ô ngày nhận với ô ngày trả phòng."""
        self.buddy_widget = buddy

    def set_date(self, d: datetime.date):
        """Cập nhật giá trị ngày."""
        self._current_date = d
        self.set(format_human_date(d))

    def set_iso(self, iso_str: str):
        """Cập nhật giá trị từ chuỗi ISO."""
        self.set_date(parse_date(iso_str))

    def get_date(self) -> datetime.date:
        """Lấy giá trị datetime.date."""
        return self._current_date

    def get_iso(self) -> str:
        """Lấy giá trị chuỗi ISO 8601 chuẩn API CloudHMS."""
        return format_iso_datetime(self._current_date)

    def get(self) -> str:
        """Override phương thức get() để luôn trả về chuỗi ISO chuẩn cho API/Engine."""
        return self.get_iso()

    def get_display(self) -> str:
        """Lấy chuỗi hiển thị người đọc (DD/MM/YYYY)."""
        return format_human_date(self._current_date)

    def open_range_picker(self):
        """Mở Popup Lịch chọn khoảng ngày nhận - trả phòng."""
        start_val = self.get_iso()
        end_val = self.buddy_widget.get_iso() if self.buddy_widget else format_iso_datetime(self._current_date + datetime.timedelta(days=1))

        DateRangeDialog(
            parent=self.winfo_toplevel(),
            initial_start=start_val,
            initial_end=end_val,
            on_range_selected=self._on_range_picked
        )

    def _on_range_picked(self, start_d: datetime.date, end_d: datetime.date):
        """Khi người dùng xác nhận khoảng ngày trên popup."""
        self.set_date(start_d)
        if self.buddy_widget:
            self.buddy_widget.set_date(end_d)

        start_iso = format_iso_datetime(start_d)
        end_iso = format_iso_datetime(end_d)

        if self.on_range_selected:
            self.on_range_selected(start_iso, end_iso)

# Alias tương thích ngược
CalendarDialog = DateRangeDialog
