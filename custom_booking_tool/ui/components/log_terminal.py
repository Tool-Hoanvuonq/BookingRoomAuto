import queue
import tkinter as tk
from datetime import datetime
from typing import Optional
import customtkinter as ctk

from ui.theme import (
    COLOR_TERMINAL_BG,
    COLOR_TERMINAL_BORDER,
    COLOR_TERMINAL_TEXT,
    FONT_MONO,
    FONT_FAMILY,
    FONT_SMALL,
    FONT_SMALL_BOLD
)


class LogTerminal(ctk.CTkFrame):
    """
    Console Terminal thời gian thực chuẩn Sleek Dark & Slate Pro.
    Tích hợp thanh công cụ Filter (Tất cả, Thành công, Cảnh báo, Lỗi, Booking),
    Sao chép nhật ký, Xóa nhanh, Tự động cuộn và Xuất file.
    """

    def __init__(self, master, height: int = 360, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)

        self.log_queue: queue.Queue = queue.Queue()
        self.all_logs: list = []  # Lưu lại toàn bộ log để phục vụ lọc filter
        self.active_filter: str = "ALL"
        self.auto_scroll_var = ctk.BooleanVar(value=True)

        # 1. Khung chứa chính (Card Dark Slate)
        self.container = ctk.CTkFrame(
            self,
            fg_color=COLOR_TERMINAL_BG,
            corner_radius=10,
            border_width=1,
            border_color=COLOR_TERMINAL_BORDER
        )
        self.container.pack(fill="both", expand=True)

        # 2. Thanh công cụ phía trên (Terminal Header Bar)
        self._build_header_toolbar(self.container)

        # 3. Màn hình Textbox Console
        self.textbox = ctk.CTkTextbox(
            self.container,
            font=(FONT_MONO, 11),
            fg_color="transparent",
            text_color="#f8fafc",
            corner_radius=0,
            activate_scrollbars=True,
            scrollbar_button_color="#334155",
            scrollbar_button_hover_color="#475569"
        )
        self.textbox.pack(fill="both", expand=True, padx=2, pady=(0, 2))

        try:
            if hasattr(self.textbox, "_y_scrollbar"):
                self.textbox._y_scrollbar.configure(width=6, corner_radius=3)
        except Exception:
            pass

        # Cấu hình màu sắc thẻ định dạng (Tkinter text tags)
        self._setup_tags()

        # Bắt đầu vòng lặp xử lý hàng đợi
        self.after(50, self._process_log_queue)

    def _build_header_toolbar(self, parent):
        """Xây dựng thanh công cụ lọc và thao tác nhanh của Terminal."""
        bar = ctk.CTkFrame(parent, fg_color="#0c1322", height=36, corner_radius=8)
        bar.pack(fill="x", padx=4, pady=4)
        bar.pack_propagate(False)

        # Cụm bên trái: Icon + Tiêu đề + Nút Filter
        left_box = ctk.CTkFrame(bar, fg_color="transparent")
        left_box.pack(side="left", fill="y", padx=6)

        ctk.CTkLabel(left_box, text="⚡", font=("Segoe UI Emoji", 12), text_color="#38bdf8").pack(side="left", padx=(2, 4))
        ctk.CTkLabel(left_box, text="CONSOLE", font=(FONT_MONO, 10, "bold"), text_color="#94a3b8").pack(side="left", padx=(0, 8))

        # Filter Chips
        self.filter_buttons = {}
        filters = [
            ("ALL", "Tất cả", "#38bdf8"),
            ("SUCCESS", "✔ Thành công", "#34d399"),
            ("INFO", "ℹ Thông tin", "#60a5fa"),
            ("WARN", "⚠ Cảnh báo", "#fbbf24"),
            ("ERROR", "✖ Lỗi", "#fb7185")
        ]

        for code, label, color in filters:
            btn = ctk.CTkButton(
                left_box,
                text=label,
                font=(FONT_FAMILY, 9, "bold" if code == "ALL" else "normal"),
                fg_color="#1e293b" if code == "ALL" else "transparent",
                hover_color="#334155",
                text_color=color if code == "ALL" else "#94a3b8",
                height=24,
                width=62 if len(label) > 6 else 48,
                corner_radius=4,
                command=lambda c=code: self._set_filter(c)
            )
            btn.pack(side="left", padx=2)
            self.filter_buttons[code] = btn

        # Cụm bên phải: Switch Auto-scroll + Nút Copy + Nút Xóa
        right_box = ctk.CTkFrame(bar, fg_color="transparent")
        right_box.pack(side="right", fill="y", padx=6)

        self.chk_scroll = ctk.CTkCheckBox(
            right_box,
            text="Tự cuộn",
            font=(FONT_FAMILY, 9),
            text_color="#94a3b8",
            variable=self.auto_scroll_var,
            checkbox_width=14,
            checkbox_height=14,
            corner_radius=3,
            border_width=1,
            fg_color="#3b82f6"
        )
        self.chk_scroll.pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            right_box,
            text="📋 Copy",
            font=(FONT_FAMILY, 9),
            fg_color="#1e293b",
            hover_color="#334155",
            text_color="#cbd5e1",
            height=24,
            width=54,
            corner_radius=4,
            command=self._copy_to_clipboard
        ).pack(side="left", padx=2)

        ctk.CTkButton(
            right_box,
            text="🗑 Xóa",
            font=(FONT_FAMILY, 9),
            fg_color="#1e293b",
            hover_color="#450a0a",
            text_color="#fca5a5",
            height=24,
            width=48,
            corner_radius=4,
            command=self.clear
        ).pack(side="left", padx=2)

    def _setup_tags(self):
        """Định nghĩa style màu thẻ log chuẩn sắc nét."""
        txt: tk.Text = self.textbox._textbox
        txt.configure(
            spacing1=3,
            spacing2=2,
            spacing3=3,
            padx=12,
            pady=8
        )

        txt.tag_config("prompt", foreground="#38bdf8", font=(FONT_MONO, 10, "bold"))
        txt.tag_config("time", foreground="#64748b", font=(FONT_MONO, 9))

        # Tag badges
        txt.tag_config("INFO", foreground="#ffffff", background="#0369a1", font=(FONT_MONO, 8, "bold"))
        txt.tag_config("WARN", foreground="#ffffff", background="#b45309", font=(FONT_MONO, 8, "bold"))
        txt.tag_config("ERROR", foreground="#ffffff", background="#be123c", font=(FONT_MONO, 8, "bold"))
        txt.tag_config("SUCCESS", foreground="#ffffff", background="#059669", font=(FONT_MONO, 8, "bold"))
        txt.tag_config("BOOKING", foreground="#ffffff", background="#6d28d9", font=(FONT_MONO, 8, "bold"))
        txt.tag_config("EVENT", foreground="#ffffff", background="#4338ca", font=(FONT_MONO, 8, "bold"))

        # Message colors
        txt.tag_config("info_msg", foreground="#e2e8f0", font=(FONT_MONO, 10))
        txt.tag_config("warn_msg", foreground="#fde047", font=(FONT_MONO, 10))
        txt.tag_config("error_msg", foreground="#fda4af", font=(FONT_MONO, 10, "bold"))
        txt.tag_config("success_msg", foreground="#86efac", font=(FONT_MONO, 10, "bold"))
        txt.tag_config("booking_msg", foreground="#c084fc", font=(FONT_MONO, 10, "bold"))
        txt.tag_config("event_msg", foreground="#a5b4fc", font=(FONT_MONO, 10))

    def append_log(self, message: str, level: str = "INFO"):
        """Đưa log vào hàng đợi an toàn."""
        ts = datetime.now().strftime("%H:%M:%S")
        lvl = level.upper()
        self.all_logs.append((ts, lvl, message))
        if len(self.all_logs) > 3000:
            self.all_logs.pop(0)
        self.log_queue.put((ts, lvl, message))

    def _process_log_queue(self):
        """Xử lý render log ra màn hình."""
        while not self.log_queue.empty():
            ts, level, msg = self.log_queue.get()
            if self._matches_filter(level):
                self._render_single_line(ts, level, msg)

        self.after(50, self._process_log_queue)

    def _matches_filter(self, level: str) -> bool:
        if self.active_filter == "ALL":
            return True
        if self.active_filter == "SUCCESS":
            return level in ("SUCCESS", "BOOKING")
        return level == self.active_filter

    def _render_single_line(self, ts: str, level: str, msg: str):
        txt: tk.Text = self.textbox._textbox
        txt.insert("end", " ❯ ", "prompt")
        txt.insert("end", f"[{ts}] ", "time")

        lvl_tag = level if level in ("INFO", "WARN", "ERROR", "SUCCESS", "EVENT", "BOOKING") else "INFO"
        padded_lvl = f" {lvl_tag.center(7)} "
        txt.insert("end", padded_lvl, lvl_tag)

        if lvl_tag == "ERROR" or "lỗi" in msg.lower() or "fail" in msg.lower():
            msg_tag = "error_msg"
        elif lvl_tag == "WARN" or "không tìm thấy" in msg.lower() or "timeout" in msg.lower():
            msg_tag = "warn_msg"
        elif lvl_tag == "BOOKING" or "đã đặt" in msg.lower():
            msg_tag = "booking_msg"
        elif lvl_tag == "SUCCESS" or "thành công" in msg.lower():
            msg_tag = "success_msg"
        elif lvl_tag == "EVENT":
            msg_tag = "event_msg"
        else:
            msg_tag = "info_msg"

        txt.insert("end", f"  {msg}\n", msg_tag)

        if self.auto_scroll_var.get():
            txt.see("end")

    def _set_filter(self, filter_code: str):
        self.active_filter = filter_code
        for code, btn in self.filter_buttons.items():
            if code == filter_code:
                btn.configure(fg_color="#1e293b", font=(FONT_FAMILY, 9, "bold"))
            else:
                btn.configure(fg_color="transparent", font=(FONT_FAMILY, 9, "normal"))

        # Re-render toàn bộ log theo filter
        txt: tk.Text = self.textbox._textbox
        txt.delete("1.0", "end")
        for ts, lvl, msg in self.all_logs:
            if self._matches_filter(lvl):
                self._render_single_line(ts, lvl, msg)

    def _copy_to_clipboard(self):
        try:
            txt: tk.Text = self.textbox._textbox
            content = txt.get("1.0", "end-1c")
            self.clipboard_clear()
            self.clipboard_append(content)
        except Exception:
            pass

    def clear(self):
        """Xóa toàn bộ nội dung nhật ký."""
        txt: tk.Text = self.textbox._textbox
        txt.delete("1.0", "end")
        self.all_logs.clear()
