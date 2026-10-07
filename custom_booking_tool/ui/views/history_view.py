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
            font=(FONT_FAMILY, 11, "bold"),
            fg_color="#eff6ff",
            hover_color="#dbeafe",
            text_color="#2563eb",
            border_width=1,
            border_color="#bfdbfe",
            height=32,
            corner_radius=8,
            command=self._export_csv
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            action_box,
            text="🗑 Xóa lịch sử",
            font=(FONT_FAMILY, 11),
            fg_color="#fef2f2",
            hover_color="#fee2e2",
            text_color="#dc2626",
            border_width=1,
            border_color="#fecaca",
            height=32,
            corner_radius=8,
            command=self._clear_history
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            action_box,
            text="🔄 Làm mới",
            font=(FONT_FAMILY, 11),
            fg_color="#f8fafc",
            hover_color="#e2e8f0",
            text_color=COLOR_TEXT_MAIN,
            border_width=1,
            border_color=COLOR_CARD_BORDER,
            height=32,
            corner_radius=8,
            command=self.refresh_list
        ).pack(side="left", padx=4)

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

        # 3. Khu vực danh sách cuộn Lịch sử
        main_card = ctk.CTkFrame(self, fg_color=COLOR_CARD_BG, corner_radius=12, border_width=1, border_color=COLOR_CARD_BORDER)
        main_card.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        # Tiêu đề bảng
        table_header = ctk.CTkFrame(main_card, fg_color="#f8fafc", height=36, corner_radius=8, border_width=1, border_color="#e2e8f0")
        table_header.pack(fill="x", padx=12, pady=(12, 6))
        table_header.pack_propagate(False)

        ctk.CTkLabel(table_header, text="Thời gian", font=(FONT_FAMILY, 11, "bold"), text_color=COLOR_TEXT_MAIN, width=130, anchor="w").pack(side="left", padx=(12, 4))
        ctk.CTkLabel(table_header, text="Khách sạn & Mã", font=(FONT_FAMILY, 11, "bold"), text_color=COLOR_TEXT_MAIN, width=240, anchor="w").pack(side="left", padx=4)
        ctk.CTkLabel(table_header, text="Mã đặt phòng (Reservation)", font=(FONT_FAMILY, 11, "bold"), text_color="#2563eb", width=200, anchor="w").pack(side="left", padx=4)
        ctk.CTkLabel(table_header, text="Trạng thái", font=(FONT_FAMILY, 11, "bold"), text_color=COLOR_TEXT_MAIN, width=120, anchor="center").pack(side="left", padx=4)
        ctk.CTkLabel(table_header, text="Thông báo / Chi tiết", font=(FONT_FAMILY, 11, "bold"), text_color=COLOR_TEXT_MUTED, anchor="w").pack(side="left", fill="x", expand=True, padx=(4, 12))

        self.scroll_table = ctk.CTkScrollableFrame(main_card, fg_color="transparent")
        self.scroll_table.pack(fill="both", expand=True, padx=10, pady=(0, 10))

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
                height=28,
                width=75,
                corner_radius=14,
                fg_color=COLOR_PRIMARY_BLUE if is_active else "#f8fafc",
                hover_color=COLOR_PRIMARY_BLUE_HOVER if is_active else "#e2e8f0",
                text_color="#ffffff" if is_active else COLOR_TEXT_MAIN,
                border_width=0 if is_active else 1,
                border_color="#e2e8f0",
                command=lambda val=f: self._set_filter(val)
            ).pack(side="left", padx=(0, 4))

    def _set_filter(self, val: str):
        self.active_filter = val
        self._render_filter_pills()
        self.refresh_list()

    def refresh_list(self):
        """Vẽ lại toàn bộ danh sách lịch sử đặt phòng."""
        if threading.current_thread() is not threading.main_thread():
            self.after(0, self.refresh_list)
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

        for r in filtered:
            row = ctk.CTkFrame(self.scroll_table, fg_color="#ffffff", height=38, corner_radius=6, border_width=1, border_color="#f1f5f9")
            row.pack(fill="x", pady=2)
            row.pack_propagate(False)

            # 1. Thời gian
            ctk.CTkLabel(row, text=r.timestamp, font=(FONT_MONO, 10), text_color=COLOR_TEXT_MUTED, width=130, anchor="w").pack(side="left", padx=(10, 4))

            # 2. Tên khách sạn
            hname = r.hotel_name
            if len(hname) > 30:
                hname = f"{hname[:28]}..."
            ctk.CTkLabel(row, text=hname, font=(FONT_FAMILY, 11, "bold"), text_color=COLOR_TEXT_MAIN, width=240, anchor="w").pack(side="left", padx=4)

            # 3. Mã đặt phòng (Reservation Number)
            res_box = ctk.CTkFrame(row, fg_color="transparent", width=200)
            res_box.pack(side="left", padx=4)
            res_box.pack_propagate(False)

            if r.reservation_number:
                ctk.CTkLabel(res_box, text=f"🎉 {r.reservation_number}", font=(FONT_MONO, 11, "bold"), text_color="#16a34a").pack(side="left")
                ctk.CTkButton(
                    res_box,
                    text="📋",
                    width=22,
                    height=22,
                    font=("Segoe UI Emoji", 9),
                    fg_color="#f1f5f9",
                    hover_color="#e2e8f0",
                    text_color="#475569",
                    command=lambda code=r.reservation_number: self._copy_code(code)
                ).pack(side="left", padx=(6, 0))
            else:
                ctk.CTkLabel(res_box, text="—", font=(FONT_MONO, 11), text_color=COLOR_TEXT_MUTED).pack(side="left")

            # 4. Pill Trạng thái
            status_box = ctk.CTkFrame(row, fg_color="transparent", width=120)
            status_box.pack(side="left", padx=4)
            status_box.pack_propagate(False)

            if r.is_success:
                ctk.CTkButton(
                    status_box,
                    text="● THÀNH CÔNG",
                    font=(FONT_FAMILY, 9, "bold"),
                    fg_color="#dcfce7",
                    hover=False,
                    text_color="#15803d",
                    height=22,
                    width=95,
                    corner_radius=11
                ).pack(anchor="center")
            else:
                ctk.CTkButton(
                    status_box,
                    text="● THẤT BẠI",
                    font=(FONT_FAMILY, 9, "bold"),
                    fg_color="#fee2e2",
                    hover=False,
                    text_color="#b91c1c",
                    height=22,
                    width=85,
                    corner_radius=11
                ).pack(anchor="center")

            # 5. Tin nhắn / Lý do
            msg_text = r.message or "Đặt phòng thành công qua hệ thống tự động"
            if len(msg_text) > 55:
                msg_text = f"{msg_text[:52]}..."
            ctk.CTkLabel(row, text=msg_text, font=(FONT_FAMILY, 10), text_color=COLOR_TEXT_MUTED, anchor="w").pack(side="left", fill="x", expand=True, padx=(4, 10))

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
