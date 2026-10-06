import calendar
import datetime
import tkinter as tk
import customtkinter as ctk
from typing import Optional, Callable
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
    FONT_FAMILY
)
from ui.components.icon_input import IconInput


def parse_iso_datetime(iso_str: str) -> datetime.datetime:
    """Chuyển chuỗi ISO hoặc định dạng ngày thông dụng thành datetime."""
    iso_clean = iso_str.strip()
    if not iso_clean:
        return datetime.datetime.now()

    # Thử parse ISO format: 2026-02-09T00:00:00.0000000Z hoặc 2026-02-09T00:00:00
    try:
        # Cắt bớt phần mili/micro giây thừa nếu có
        clean_prefix = iso_clean.replace("Z", "")
        if "." in clean_prefix:
            base, frac = clean_prefix.split(".", 1)
            frac_6 = (frac + "000000")[:6]
            clean_prefix = f"{base}.{frac_6}"
            return datetime.datetime.fromisoformat(clean_prefix)
        else:
            return datetime.datetime.fromisoformat(clean_prefix)
    except Exception:
        pass

    # Thử parse dạng YYYY-MM-DD
    try:
        parts = iso_clean.split("T")[0].split("-")
        if len(parts) == 3:
            return datetime.datetime(int(parts[0]), int(parts[1]), int(parts[2]), 0, 0, 0)
    except Exception:
        pass

    return datetime.datetime.now()


def format_iso_datetime(dt: datetime.datetime) -> str:
    """Format datetime thành định dạng CloudHMS ISO: YYYY-MM-DDTHH:MM:SS.0000000Z."""
    return dt.strftime("%Y-%m-%dT%H:%M:%S.0000000Z")


class CalendarDialog(ctk.CTkToplevel):
    """Cửa sổ Popup chọn Ngày và Giờ (Date & Time Picker) hiện đại theo tông màu hệ thống."""

    def __init__(
        self,
        parent,
        title: str = "Chọn Ngày & Giờ",
        initial_iso: str = "",
        on_apply: Optional[Callable[[str], None]] = None
    ):
        super().__init__(parent)
        self.title(title)
        self.geometry("380x470")
        self.resizable(False, False)
        self.configure(fg_color=COLOR_APP_BG)
        self.transient(parent)
        self.grab_set()

        self.on_apply = on_apply
        init_dt = parse_iso_datetime(initial_iso)

        self.view_year = init_dt.year
        self.view_month = init_dt.month
        self.selected_date = init_dt.date()
        self.hour_val = init_dt.hour
        self.minute_val = init_dt.minute

        self._build_ui()
        self._render_calendar()

        # Định vị giữa cửa sổ cha
        self.update_idletasks()
        try:
            px = parent.winfo_rootx() + (parent.winfo_width() - 380) // 2
            py = parent.winfo_rooty() + (parent.winfo_height() - 470) // 2
            self.geometry(f"+{max(0, px)}+{max(0, py)}")
        except Exception:
            pass

    def _build_ui(self):
        # 1. Header: Tháng / Năm + Nút chuyển tháng
        nav_f = ctk.CTkFrame(self, fg_color=COLOR_CARD_BG, corner_radius=8, border_width=1, border_color=COLOR_CARD_BORDER)
        nav_f.pack(fill="x", padx=14, pady=(12, 6))

        ctk.CTkButton(
            nav_f,
            text="◀",
            width=32,
            height=30,
            font=(FONT_FAMILY, 11),
            fg_color="#f1f5f9",
            hover_color="#e2e8f0",
            text_color=COLOR_TEXT_MAIN,
            corner_radius=6,
            command=self._prev_month
        ).pack(side="left", padx=6, pady=6)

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
            height=30,
            font=(FONT_FAMILY, 11),
            fg_color="#f1f5f9",
            hover_color="#e2e8f0",
            text_color=COLOR_TEXT_MAIN,
            corner_radius=6,
            command=self._next_month
        ).pack(side="right", padx=6, pady=6)

        # 2. Khung Lịch Tháng (Grid các ngày)
        self.cal_frame = ctk.CTkFrame(self, fg_color=COLOR_CARD_BG, corner_radius=10, border_width=1, border_color=COLOR_CARD_BORDER)
        self.cal_frame.pack(fill="both", expand=True, padx=14, pady=4)

        # 3. Khung chọn Giờ / Phút
        time_f = ctk.CTkFrame(self, fg_color=COLOR_CARD_BG, corner_radius=8, border_width=1, border_color=COLOR_CARD_BORDER)
        time_f.pack(fill="x", padx=14, pady=6)

        ctk.CTkLabel(time_f, text="⏱ Giờ & Phút:", font=(FONT_FAMILY, 11, "bold"), text_color=COLOR_TEXT_MAIN).pack(side="left", padx=(10, 8), pady=8)

        # Hour spinbox
        f_h = ctk.CTkFrame(time_f, fg_color=COLOR_INPUT_BG, border_color=COLOR_INPUT_BORDER, border_width=1, corner_radius=6, width=64, height=28)
        f_h.pack(side="left", padx=(0, 6), pady=6)
        f_h.pack_propagate(False)
        self.lbl_hour = ctk.CTkLabel(f_h, text=f"{self.hour_val:02d}", font=(FONT_FAMILY, 11, "bold"), text_color=COLOR_TEXT_MAIN)
        self.lbl_hour.pack(side="left", expand=True)
        bh = ctk.CTkFrame(f_h, fg_color="transparent", width=16)
        bh.pack(side="right", padx=2)
        ctk.CTkButton(bh, text="▲", width=14, height=10, font=("Arial", 6), fg_color="transparent", text_color=COLOR_TEXT_MUTED, command=self._inc_hour).pack()
        ctk.CTkButton(bh, text="▼", width=14, height=10, font=("Arial", 6), fg_color="transparent", text_color=COLOR_TEXT_MUTED, command=self._dec_hour).pack()

        ctk.CTkLabel(time_f, text=":", font=(FONT_FAMILY, 12, "bold"), text_color=COLOR_TEXT_MAIN).pack(side="left", padx=(0, 6))

        # Minute spinbox
        f_m = ctk.CTkFrame(time_f, fg_color=COLOR_INPUT_BG, border_color=COLOR_INPUT_BORDER, border_width=1, corner_radius=6, width=64, height=28)
        f_m.pack(side="left", padx=(0, 8), pady=6)
        f_m.pack_propagate(False)
        self.lbl_minute = ctk.CTkLabel(f_m, text=f"{self.minute_val:02d}", font=(FONT_FAMILY, 11, "bold"), text_color=COLOR_TEXT_MAIN)
        self.lbl_minute.pack(side="left", expand=True)
        bm = ctk.CTkFrame(f_m, fg_color="transparent", width=16)
        bm.pack(side="right", padx=2)
        ctk.CTkButton(bm, text="▲", width=14, height=10, font=("Arial", 6), fg_color="transparent", text_color=COLOR_TEXT_MUTED, command=self._inc_minute).pack()
        ctk.CTkButton(bm, text="▼", width=14, height=10, font=("Arial", 6), fg_color="transparent", text_color=COLOR_TEXT_MUTED, command=self._dec_minute).pack()

        # Nút set 00:00 nhanh
        ctk.CTkButton(
            time_f,
            text="00:00",
            width=48,
            height=26,
            font=(FONT_FAMILY, 10),
            fg_color="#f1f5f9",
            hover_color="#e2e8f0",
            text_color=COLOR_TEXT_MAIN,
            corner_radius=6,
            command=self._set_zero_time
        ).pack(side="right", padx=(0, 10))

        # 4. Hàng phím tắt nhanh (Hôm nay / Ngày mai / +2 ngày)
        preset_f = ctk.CTkFrame(self, fg_color="transparent")
        preset_f.pack(fill="x", padx=14, pady=2)

        ctk.CTkButton(preset_f, text="Hôm nay", font=(FONT_FAMILY, 10), fg_color="#f8fafc", hover_color="#e2e8f0", text_color=COLOR_TEXT_MAIN, border_width=1, border_color=COLOR_CARD_BORDER, height=26, corner_radius=6, command=lambda: self._set_preset(0)).pack(side="left", padx=(0, 4))
        ctk.CTkButton(preset_f, text="Ngày mai", font=(FONT_FAMILY, 10), fg_color="#f8fafc", hover_color="#e2e8f0", text_color=COLOR_TEXT_MAIN, border_width=1, border_color=COLOR_CARD_BORDER, height=26, corner_radius=6, command=lambda: self._set_preset(1)).pack(side="left", padx=(0, 4))
        ctk.CTkButton(preset_f, text="+2 ngày", font=(FONT_FAMILY, 10), fg_color="#f8fafc", hover_color="#e2e8f0", text_color=COLOR_TEXT_MAIN, border_width=1, border_color=COLOR_CARD_BORDER, height=26, corner_radius=6, command=lambda: self._set_preset(2)).pack(side="left", padx=(0, 4))
        ctk.CTkButton(preset_f, text="+7 ngày", font=(FONT_FAMILY, 10), fg_color="#f8fafc", hover_color="#e2e8f0", text_color=COLOR_TEXT_MAIN, border_width=1, border_color=COLOR_CARD_BORDER, height=26, corner_radius=6, command=lambda: self._set_preset(7)).pack(side="left")

        # 5. Hàng nút Hủy & Áp dụng
        action_f = ctk.CTkFrame(self, fg_color="transparent")
        action_f.pack(fill="x", padx=14, pady=(8, 12))

        ctk.CTkButton(
            action_f,
            text="Hủy",
            font=(FONT_FAMILY, 11),
            fg_color="#f1f5f9",
            hover_color="#e2e8f0",
            text_color=COLOR_TEXT_MAIN,
            width=70,
            height=32,
            corner_radius=6,
            command=self.destroy
        ).pack(side="left")

        ctk.CTkButton(
            action_f,
            text="✔ Chọn ngày này",
            font=(FONT_FAMILY, 11, "bold"),
            fg_color=COLOR_PRIMARY_BLUE,
            hover_color=COLOR_PRIMARY_BLUE_HOVER,
            text_color="#ffffff",
            width=130,
            height=32,
            corner_radius=6,
            command=self._confirm_apply
        ).pack(side="right")

    def _render_calendar(self):
        """Vẽ lại lưới ngày của tháng hiện tại."""
        for w in self.cal_frame.winfo_children():
            w.destroy()

        self.lbl_month_year.configure(text=f"Tháng {self.view_month}, {self.view_year}")

        # Hàng thứ trong tuần
        weekdays = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]
        for col, wd in enumerate(weekdays):
            lbl = ctk.CTkLabel(
                self.cal_frame,
                text=wd,
                font=(FONT_FAMILY, 10, "bold"),
                text_color=COLOR_PRIMARY_BLUE if col >= 5 else COLOR_TEXT_MUTED,
                width=42,
                height=24
            )
            lbl.grid(row=0, column=col, padx=2, pady=(6, 2))

        # Danh sách tuần trong tháng
        cal = calendar.monthcalendar(self.view_year, self.view_month)
        today = datetime.date.today()

        for r_idx, week in enumerate(cal):
            for c_idx, day_num in enumerate(week):
                if day_num == 0:
                    continue

                curr_date = datetime.date(self.view_year, self.view_month, day_num)
                is_selected = (curr_date == self.selected_date)
                is_today = (curr_date == today)

                if is_selected:
                    btn_fg = COLOR_PRIMARY_BLUE
                    btn_text_color = "#ffffff"
                    btn_hover = COLOR_PRIMARY_BLUE_HOVER
                    btn_font = (FONT_FAMILY, 11, "bold")
                elif is_today:
                    btn_fg = "#dbeafe"
                    btn_text_color = COLOR_PRIMARY_BLUE
                    btn_hover = "#bfdbfe"
                    btn_font = (FONT_FAMILY, 10, "bold")
                else:
                    btn_fg = "transparent"
                    btn_text_color = COLOR_TEXT_MAIN
                    btn_hover = "#f1f5f9"
                    btn_font = (FONT_FAMILY, 10)

                btn = ctk.CTkButton(
                    self.cal_frame,
                    text=str(day_num),
                    width=38,
                    height=28,
                    font=btn_font,
                    fg_color=btn_fg,
                    hover_color=btn_hover,
                    text_color=btn_text_color,
                    corner_radius=14 if is_selected else 6,
                    command=lambda d=curr_date: self._select_day(d)
                )
                btn.grid(row=r_idx + 1, column=c_idx, padx=2, pady=2)

    def _select_day(self, d: datetime.date):
        self.selected_date = d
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

    def _inc_hour(self):
        self.hour_val = (self.hour_val + 1) % 24
        self.lbl_hour.configure(text=f"{self.hour_val:02d}")

    def _dec_hour(self):
        self.hour_val = (self.hour_val - 1) % 24
        self.lbl_hour.configure(text=f"{self.hour_val:02d}")

    def _inc_minute(self):
        self.minute_val = (self.minute_val + 5) % 60
        self.lbl_minute.configure(text=f"{self.minute_val:02d}")

    def _dec_minute(self):
        self.minute_val = (self.minute_val - 5) % 60
        self.lbl_minute.configure(text=f"{self.minute_val:02d}")

    def _set_zero_time(self):
        self.hour_val = 0
        self.minute_val = 0
        self.lbl_hour.configure(text="00")
        self.lbl_minute.configure(text="00")

    def _set_preset(self, days_ahead: int):
        target = datetime.date.today() + datetime.timedelta(days=days_ahead)
        self.selected_date = target
        self.view_year = target.year
        self.view_month = target.month
        self._render_calendar()

    def _confirm_apply(self):
        dt = datetime.datetime(
            self.selected_date.year,
            self.selected_date.month,
            self.selected_date.day,
            self.hour_val,
            self.minute_val,
            0
        )
        iso_str = format_iso_datetime(dt)
        if self.on_apply:
            self.on_apply(iso_str)
        self.destroy()


class DatePickerInput(IconInput):
    """Ô nhập liệu ngày tháng tích hợp nút Popup Lịch chọn ngày và giờ (Visual Date Picker)."""

    def __init__(
        self,
        master,
        default_value: str = "",
        picker_title: str = "Chọn Ngày & Giờ",
        on_change: Optional[Callable[[str], None]] = None,
        **kwargs
    ):
        self.picker_title = picker_title
        self.on_change_callback = on_change

        super().__init__(
            master,
            icon="📅",
            default_value=default_value,
            suffix_btn_text="🗓️",
            suffix_btn_cmd=self.open_picker,
            **kwargs
        )

        # Cho phép click đúp hoặc click icon để mở lịch
        self.lbl_icon.bind("<Button-1>", lambda e: self.open_picker())
        self.entry.bind("<Double-Button-1>", lambda e: self.open_picker())

    def open_picker(self):
        """Mở hộp thoại CalendarDialog để chọn ngày."""
        cur_val = self.get()
        CalendarDialog(
            parent=self.winfo_toplevel(),
            title=self.picker_title,
            initial_iso=cur_val,
            on_apply=self._on_picked
        )

    def _on_picked(self, new_iso: str):
        self.set(new_iso)
        if self.on_change_callback:
            self.on_change_callback(new_iso)
