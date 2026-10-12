import threading
import tkinter as tk
from tkinter import messagebox, filedialog
import customtkinter as ctk
from typing import Optional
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
from core.history_manager import HistoryManager, BookingRecord


class HistoryView(ctk.CTkFrame):
    """
    Giao diện Quản lý & Lịch sử Đặt phòng (Booking History & Reservation Tracker).
    Hiển thị toàn bộ các lượt đặt phòng thành công / thất bại kèm mã xác nhận.
    """

    def __init__(self, master, history_manager: HistoryManager, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.history_manager = history_manager
        self.active_filter = "Tất cả"  # "Tất cả", "Thành công", "Thất bại"

        self._build_ui()

    def _build_ui(self):
        # 1. Header Bar của Tab Lịch sử
        top_bar = ctk.CTkFrame(self, fg_color=COLOR_CARD_BG, corner_radius=12, height=60, border_width=1, border_color=COLOR_CARD_BORDER)
        top_bar.pack(fill="x", padx=16, pady=(16, 10))
        top_bar.pack_propagate(False)

        title_box = ctk.CTkFrame(top_bar, fg_color="transparent")
        title_box.pack(side="left", padx=16)

        ctk.CTkLabel(title_box, text="🕒", font=(FONT_FAMILY, 20), text_color=COLOR_PRIMARY_BLUE).pack(side="left", padx=(0, 8))
        lbl_col = ctk.CTkFrame(title_box, fg_color="transparent")
        lbl_col.pack(side="left")
        ctk.CTkLabel(lbl_col, text="Lịch Sử & Đơn Đặt Phòng (Reservations)", font=(FONT_FAMILY, 15, "bold"), text_color=COLOR_TEXT_MAIN).pack(anchor="w")
        ctk.CTkLabel(lbl_col, text="Theo dõi danh sách các mã phòng đã săn thành công và chi tiết đơn đặt", font=(FONT_FAMILY, 11), text_color=COLOR_TEXT_MUTED).pack(anchor="w")

        # Nút thao tác bên phải
        action_box = ctk.CTkFrame(top_bar, fg_color="transparent")
        action_box.pack(side="right", padx=16)

        ctk.CTkButton(
            action_box,
            text="📥 Xuất File CSV",
            font=(FONT_FAMILY, 10, "bold"),
            fg_color="#1e293b",
            hover_color="#334155",
            text_color="#38bdf8",
            border_width=1,
            border_color="#334155",
            height=30,
            corner_radius=6,
            command=self._export_csv
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            action_box,
            text="🗑 Xóa lịch sử",
            font=(FONT_FAMILY, 10),
            fg_color="#450a0a",
            hover_color="#7f1d1d",
            text_color="#fb7185",
            border_width=1,
            border_color="#991b1b",
            height=30,
            corner_radius=6,
            command=self._clear_history
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            action_box,
            text="🔄 Làm mới",
            font=(FONT_FAMILY, 10),
            fg_color="#1e293b",
            hover_color="#334155",
            text_color=COLOR_TEXT_MAIN,
            border_width=1,
            border_color="#334155",
            height=30,
            corner_radius=6,
            command=self.refresh_list
        ).pack(side="left", padx=3)

        # 2. Thanh lọc và tìm kiếm
        filter_bar = ctk.CTkFrame(self, fg_color="transparent")
        filter_bar.pack(fill="x", padx=16, pady=(0, 8))

        self.entry_search = ctk.CTkEntry(
            filter_bar,
            placeholder_text="🔍 Tìm theo tên khách sạn, mã đặt phòng...",
            font=(FONT_FAMILY, 11),
            height=34,
            fg_color=COLOR_INPUT_BG,
            border_color=COLOR_INPUT_BORDER,
            corner_radius=8,
            width=320
        )
        self.entry_search.pack(side="left", padx=(0, 10))
        self.entry_search.bind("<KeyRelease>", lambda e: self.refresh_list())

        # Filter Pills
        self.pills_container = ctk.CTkFrame(filter_bar, fg_color="transparent")
        self.pills_container.pack(side="left")
        self._render_filter_pills()

        # 3. Bảng danh sách lịch sử chuẩn Table Container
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

        # Tiêu đề bảng
        table_header = ctk.CTkFrame(self.table_box, fg_color=("#f8fafc", "#1e293b"), height=38, corner_radius=0)
        table_header.pack(fill="x")
        table_header.pack_propagate(False)

        self._configure_grid_columns(table_header, is_header=True)

        ctk.CTkLabel(table_header, text="Thời gian", font=(FONT_FAMILY, 10, "bold"), text_color=COLOR_TEXT_MAIN, anchor="w").grid(row=0, column=0, padx=10, sticky="ew")
        ctk.CTkLabel(table_header, text="Khách sạn", font=(FONT_FAMILY, 10, "bold"), text_color=COLOR_TEXT_MAIN, anchor="w").grid(row=0, column=1, padx=10, sticky="ew")
        ctk.CTkLabel(table_header, text="Mã đặt phòng (Reservation)", font=(FONT_FAMILY, 10, "bold"), text_color="#2563eb", anchor="w").grid(row=0, column=2, padx=10, sticky="ew")
        ctk.CTkLabel(table_header, text="Trạng thái", font=(FONT_FAMILY, 10, "bold"), text_color=COLOR_TEXT_MAIN, anchor="center").grid(row=0, column=3, padx=6, sticky="ew")
        ctk.CTkLabel(table_header, text="Thông báo / Chi tiết", font=(FONT_FAMILY, 10, "bold"), text_color=COLOR_TEXT_MUTED, anchor="w").grid(row=0, column=4, padx=10, sticky="ew")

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
        container.grid_columnconfigure(0, weight=0, minsize=140)  # Thời gian
        container.grid_columnconfigure(1, weight=3, minsize=220)  # Tên khách sạn
        container.grid_columnconfigure(2, weight=2, minsize=180)  # Reservation Code
        container.grid_columnconfigure(3, weight=0, minsize=120)  # Trạng thái
        container.grid_columnconfigure(4, weight=3, minsize=200)  # Thông báo chi tiết
        if is_header:
            container.grid_columnconfigure(5, weight=0, minsize=14)  # Bù trừ Scrollbar

    def _render_filter_pills(self):
        for w in self.pills_container.winfo_children():
            w.destroy()

        filters = ["Tất cả", "Thành công", "Thất bại"]
        for f in filters:
            is_active = (f == self.active_filter)
            ctk.CTkButton(
                self.pills_container,
                text=f,
                font=(FONT_FAMILY, 10, "bold" if is_active else "normal"),
                height=26,
                width=75,
                corner_radius=13,
                fg_color=COLOR_PRIMARY_BLUE if is_active else ("#ffffff", "#1e293b"),
                hover_color=COLOR_PRIMARY_BLUE_HOVER if is_active else ("#eff6ff", "#334155"),
                text_color="#ffffff" if is_active else COLOR_TEXT_MAIN,
                border_width=0 if is_active else 1,
                border_color=("#e2e8f0", "#475569"),
                command=lambda val=f: self._set_filter(val)
            ).pack(side="left", padx=(0, 4))

    def _set_filter(self, val: str):
        self.active_filter = val
        self._render_filter_pills()
        self.refresh_list()

    def refresh_list(self):
        """Vẽ lại toàn bộ danh sách lịch sử đặt phòng chuẩn Data Table."""
        if threading.current_thread() is not threading.main_thread():
            try:
                self.after(0, self.refresh_list)
            except Exception:
                pass
            return

        for w in list(self.scroll_table.winfo_children()):
            try:
                if w.winfo_exists():
                    w.destroy()
            except Exception:
                pass

        records = self.history_manager.records
        query = self.entry_search.get().lower().strip()

        filtered: list[BookingRecord] = []
        for r in records:
            if self.active_filter == "Thành công" and not r.is_success:
                continue
            if self.active_filter == "Thất bại" and r.is_success:
                continue

            if query:
                full_text = f"{r.hotel_name} {r.hotel_code} {r.reservation_number or ''} {r.message} {r.timestamp}".lower()
                if query not in full_text:
                    continue

            filtered.append(r)

        if not filtered:
            ctk.CTkLabel(
                self.scroll_table,
                text="Chưa có dữ liệu lịch sử đặt phòng phù hợp.\nKhi hệ thống bắn lệnh đặt phòng thành công hay thất bại, thông tin sẽ được tự động ghi lại tại đây.",
                font=(FONT_FAMILY, 12),
                text_color=COLOR_TEXT_MUTED,
                justify="center"
            ).pack(expand=True, pady=40)
            return

        for idx, r in enumerate(filtered):
            row_bg = ("#ffffff", "#0f172a") if idx % 2 == 0 else ("#f8fafc", "#131d31")

            row = ctk.CTkFrame(
                self.scroll_table,
                fg_color=row_bg,
                height=42,
                corner_radius=0
            )
            row.pack(fill="x")
            row.pack_propagate(False)

            self._configure_grid_columns(row, is_header=False)

            # 1. Thời gian
            ctk.CTkLabel(
                row,
                text=r.timestamp,
                font=(FONT_MONO, 10),
                text_color=COLOR_TEXT_MUTED,
                anchor="w"
            ).grid(row=0, column=0, padx=10, sticky="ew")

            # 2. Tên khách sạn
            hname = r.hotel_name
            if len(hname) > 30:
                hname = f"{hname[:28]}..."
            ctk.CTkLabel(
                row,
                text=hname,
                font=(FONT_FAMILY, 10, "bold"),
                text_color=COLOR_TEXT_MAIN,
                anchor="w"
            ).grid(row=0, column=1, padx=10, sticky="ew")

            # 3. Mã đặt phòng (Reservation Number)
            res_box = ctk.CTkFrame(row, fg_color="transparent")
            res_box.grid(row=0, column=2, padx=10, sticky="ew")

            if r.reservation_number:
                ctk.CTkLabel(res_box, text=f"🎉 {r.reservation_number}", font=(FONT_MONO, 10, "bold"), text_color="#16a34a").pack(side="left")
                ctk.CTkButton(
                    res_box,
                    text="📋",
                    width=20,
                    height=20,
                    font=("Segoe UI Emoji", 8),
                    fg_color=("#f1f5f9", "#1e293b"),
                    hover_color=("#e2e8f0", "#334155"),
                    text_color="#475569",
                    border_width=1,
                    border_color=("#e2e8f0", "#334155"),
                    corner_radius=4,
                    command=lambda code=r.reservation_number: self._copy_code(code)
                ).pack(side="left", padx=(6, 0))
            else:
                ctk.CTkLabel(res_box, text="—", font=(FONT_MONO, 10), text_color=COLOR_TEXT_MUTED).pack(side="left")

            # 4. Pill Trạng thái
            status_box = ctk.CTkFrame(row, fg_color="transparent")
            status_box.grid(row=0, column=3, padx=6, sticky="nsew")

            if r.is_success:
                ctk.CTkButton(
                    status_box,
                    text="● THÀNH CÔNG",
                    font=(FONT_FAMILY, 8, "bold"),
                    fg_color=("#dcfce7", "#064e3b"),
                    hover=False,
                    text_color=("#15803d", "#4ade80"),
                    border_width=1,
                    border_color=("#bbf7d0", "#059669"),
                    height=22,
                    width=95,
                    corner_radius=11
                ).pack(expand=True)
            else:
                ctk.CTkButton(
                    status_box,
                    text="● THẤT BẠI",
                    font=(FONT_FAMILY, 8, "bold"),
                    fg_color=("#fee2e2", "#450a0a"),
                    hover=False,
                    text_color=("#b91c1c", "#f87171"),
                    border_width=1,
                    border_color=("#fecaca", "#991b1b"),
                    height=22,
                    width=85,
                    corner_radius=11
                ).pack(expand=True)

            # 5. Tin nhắn / Lý do
            msg_text = r.message or "Đặt phòng thành công qua hệ thống tự động"
            if len(msg_text) > 50:
                msg_text = f"{msg_text[:48]}..."
            ctk.CTkLabel(
                row,
                text=msg_text,
                font=(FONT_FAMILY, 9),
                text_color=COLOR_TEXT_MUTED,
                anchor="w"
            ).grid(row=0, column=4, padx=10, sticky="ew")

            # Đường kẻ mờ ngăn cách từng dòng chuẩn Data Table
            divider = ctk.CTkFrame(self.scroll_table, fg_color=("#f1f5f9", "#1e293b"), height=1)
            divider.pack(fill="x")

    def _copy_code(self, code: str):
        self.clipboard_clear()
        self.clipboard_append(code)
        messagebox.showinfo("Thành công", f"Đã sao chép mã đặt phòng '{code}' vào Clipboard!")

    def _clear_history(self):
        if not self.history_manager.records:
            return
        if messagebox.askyesno("Xác nhận", "Bạn có chắc chắn muốn xóa toàn bộ lịch sử đặt phòng không?"):
            self.history_manager.clear_all()
            self.refresh_list()
            messagebox.showinfo("Thông báo", "Đã xóa toàn bộ lịch sử đặt phòng!")

    def _export_csv(self):
        if not self.history_manager.records:
            messagebox.showwarning("Cảnh báo", "Chưa có dữ liệu để xuất file CSV!")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv")],
            initialfile="booking_history.csv"
        )
        if file_path:
            try:
                import csv
                with open(file_path, "w", newline="", encoding="utf-8-sig") as f:
                    writer = csv.writer(f)
                    writer.writerow(["ID", "Thời gian", "Khách sạn", "Mã KS", "Mã đặt phòng", "Kết quả", "Mã phản hồi", "Tin nhắn", "Người đặt", "Tài khoản"])
                    for r in self.history_manager.records:
                        writer.writerow([
                            r.id,
                            r.timestamp,
                            r.hotel_name,
                            r.hotel_code,
                            r.reservation_number or "",
                            "Thành công" if r.is_success else "Thất bại",
                            r.status_code,
                            r.message,
                            r.booker_name,
                            r.account_used
                        ])
                messagebox.showinfo("Thành công", f"Đã xuất lịch sử đặt phòng ra file CSV thành công:\n{file_path}")
            except Exception as e:
                messagebox.showerror("Lỗi", f"Không thể xuất file: {e}")
