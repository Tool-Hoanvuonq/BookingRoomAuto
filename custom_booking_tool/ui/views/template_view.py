import threading
import json
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
from typing import Dict, Any, Optional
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
from engine.template_manager import BookingTemplateManager


class TemplateView(ctk.CTkFrame):
    """
    Giao diện Quản lý & Trực quan hóa Mẫu Template (Template Manager & Inspector).
    Cho phép xem chi tiết cấu trúc JSON, chỉnh sửa, lưu ra file và nạp lại.
    """

    def __init__(self, master, template_manager: BookingTemplateManager, on_log=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.template_manager = template_manager
        self.on_log = on_log

        self.selected_hotel_id: Optional[str] = None

        self._build_ui()

    def _build_ui(self):
        # 1. Header Bar của Tab Template
        top_bar = ctk.CTkFrame(self, fg_color=COLOR_CARD_BG, corner_radius=12, height=60, border_width=1, border_color=COLOR_CARD_BORDER)
        top_bar.pack(fill="x", padx=16, pady=(16, 10))
        top_bar.pack_propagate(False)

        title_box = ctk.CTkFrame(top_bar, fg_color="transparent")
        title_box.pack(side="left", padx=16)

        ctk.CTkLabel(title_box, text="📁", font=(FONT_FAMILY, 20), text_color=COLOR_PRIMARY_BLUE).pack(side="left", padx=(0, 8))
        lbl_col = ctk.CTkFrame(title_box, fg_color="transparent")
        lbl_col.pack(side="left")
        ctk.CTkLabel(lbl_col, text="Quản lý Mẫu Template Đặt Phòng", font=(FONT_FAMILY, 15, "bold"), text_color=COLOR_TEXT_MAIN).pack(anchor="w")
        ctk.CTkLabel(lbl_col, text="Xem trước và cấu hình các gói dữ liệu JSON sẵn sàng bắn lệnh", font=(FONT_FAMILY, 11), text_color=COLOR_TEXT_MUTED).pack(anchor="w")

        # Nút thao tác góc phải
        action_box = ctk.CTkFrame(top_bar, fg_color="transparent")
        action_box.pack(side="right", padx=16)

        ctk.CTkButton(
            action_box,
            text="📥 Xuất File JSON",
            font=(FONT_FAMILY, 11, "bold"),
            fg_color="#eff6ff",
            hover_color="#dbeafe",
            text_color="#2563eb",
            border_width=1,
            border_color="#bfdbfe",
            height=32,
            corner_radius=8,
            command=self._export_templates_to_file
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            action_box,
            text="📤 Nạp File Template",
            font=(FONT_FAMILY, 11, "bold"),
            fg_color="#f8fafc",
            hover_color="#e2e8f0",
            text_color=COLOR_TEXT_MAIN,
            border_width=1,
            border_color=COLOR_CARD_BORDER,
            height=32,
            corner_radius=8,
            command=self._import_templates_from_file
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            action_box,
            text="🔄 Làm mới RAM",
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

        # 2. Thân chính chia 2 cột: Danh sách Template bên trái, JSON Editor bên phải
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        body.grid_columnconfigure(0, weight=4)
        body.grid_columnconfigure(1, weight=6)
        body.grid_rowconfigure(0, weight=1)

        # --- CỘT TRÁI: Danh sách Template đang lưu trong RAM ---
        left_card = ctk.CTkFrame(body, fg_color=COLOR_CARD_BG, corner_radius=12, border_width=1, border_color=COLOR_CARD_BORDER)
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        l_head = ctk.CTkFrame(left_card, fg_color="transparent", height=40)
        l_head.pack(fill="x", padx=14, pady=(12, 6))
        ctk.CTkLabel(l_head, text="Danh sách Templates", font=(FONT_FAMILY, 13, "bold"), text_color=COLOR_TEXT_MAIN).pack(side="left")
        self.lbl_count = ctk.CTkLabel(l_head, text="0 templates", font=(FONT_FAMILY, 11), text_color=COLOR_TEXT_MUTED)
        self.lbl_count.pack(side="right")

        self.scroll_list = ctk.CTkScrollableFrame(left_card, fg_color="transparent")
        self.scroll_list.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # --- CỘT PHẢI: JSON Inspector & Code Viewer ---
        right_card = ctk.CTkFrame(body, fg_color=COLOR_CARD_BG, corner_radius=12, border_width=1, border_color=COLOR_CARD_BORDER)
        right_card.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        r_head = ctk.CTkFrame(right_card, fg_color="transparent", height=40)
        r_head.pack(fill="x", padx=14, pady=(12, 6))

        self.lbl_active_hotel = ctk.CTkLabel(r_head, text="Cấu trúc Payload JSON", font=(FONT_FAMILY, 13, "bold"), text_color=COLOR_TEXT_MAIN)
        self.lbl_active_hotel.pack(side="left")

        ctk.CTkButton(
            r_head,
            text="📋 Sao chép JSON",
            font=(FONT_FAMILY, 11),
            fg_color="#eff6ff",
            hover_color="#dbeafe",
            text_color="#2563eb",
            height=28,
            width=110,
            corner_radius=6,
            command=self._copy_json
        ).pack(side="right", padx=(4, 0))

        # Textbox hiển thị JSON Code
        self.txt_json = ctk.CTkTextbox(
            right_card,
            font=(FONT_MONO, 12),
            fg_color="#0b0f19",
            text_color="#38bdf8",
            corner_radius=8,
            border_width=1,
            border_color="#1e293b",
            wrap="none"
        )
        self.txt_json.pack(fill="both", expand=True, padx=12, pady=(0, 12))

    def refresh_list(self):
        """Cập nhật lại danh sách template từ TemplateManager."""
        if threading.current_thread() is not threading.main_thread():
            self.after(0, self.refresh_list)
            return

        for w in list(self.scroll_list.winfo_children()):
            try:
                if w.winfo_exists():
                    w.destroy()
            except Exception:
                pass

        templates = self.template_manager.cached_templates
        self.lbl_count.configure(text=f"{len(templates)} templates")

        if not templates:
            ctk.CTkLabel(
                self.scroll_list,
                text="Chưa có template nào được tạo.\nHãy vào tab 'Đặt phòng' và bấm nút\n'📄 Chuẩn bị template' để khởi tạo.",
                font=(FONT_FAMILY, 12),
                text_color=COLOR_TEXT_MUTED,
                justify="center"
            ).pack(expand=True, pady=40)
            self.txt_json.delete("1.0", "end")
            self.txt_json.insert("1.0", "// Chưa có dữ liệu template được chọn.")
            return

        first_hid = None
        for hid, payload in templates.items():
            if not first_hid:
                first_hid = hid

            prop_code = payload.get("propertyCode", hid)
            arr = payload.get("arrivalDate", "")[:10]
            dep = payload.get("departureDate", "")[:10]

            item_f = ctk.CTkFrame(self.scroll_list, fg_color="#f8fafc", corner_radius=8, border_width=1, border_color="#e2e8f0")
            item_f.pack(fill="x", pady=3)

            btn_select = ctk.CTkButton(
                item_f,
                text=f"🏨  {prop_code}\n    📅 {arr} ➔ {dep}",
                font=(FONT_FAMILY, 11),
                fg_color="transparent",
                hover_color="#eff6ff",
                text_color=COLOR_TEXT_MAIN,
                anchor="w",
                height=46,
                command=lambda h=hid: self._display_template(h)
            )
            btn_select.pack(fill="both", expand=True, padx=4, pady=2)

        if first_hid:
            self._display_template(first_hid)

    def _display_template(self, hotel_id: str):
        self.selected_hotel_id = hotel_id
        payload = self.template_manager.get_template(hotel_id)
        if payload:
            prop_code = payload.get("propertyCode", hotel_id)
            self.lbl_active_hotel.configure(text=f"Payload JSON: {prop_code}")
            json_str = json.dumps(payload, indent=2, ensure_ascii=False)
            self.txt_json.delete("1.0", "end")
            self.txt_json.insert("1.0", json_str)

    def _copy_json(self):
        text = self.txt_json.get("1.0", "end-1c")
        if text:
            self.clipboard_clear()
            self.clipboard_append(text)
            messagebox.showinfo("Thành công", "Đã sao chép cấu trúc Template JSON vào Clipboard!")

    def _export_templates_to_file(self):
        if not self.template_manager.cached_templates:
            messagebox.showwarning("Cảnh báo", "Hiện chưa có template nào trong bộ nhớ để xuất file!")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON Files", "*.json")],
            initialfile="booking_templates.json"
        )
        if file_path:
            try:
                with open(file_path, "w", encoding="utf-8") as f:
                    json.dump(self.template_manager.cached_templates, f, indent=2, ensure_ascii=False)
                messagebox.showinfo("Thành công", f"Đã xuất {len(self.template_manager.cached_templates)} templates ra file thành công:\n{file_path}")
            except Exception as e:
                messagebox.showerror("Lỗi", f"Không thể lưu file: {e}")

    def _import_templates_from_file(self):
        file_path = filedialog.askopenfilename(filetypes=[("JSON Files", "*.json")])
        if file_path:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)

                if isinstance(data, dict):
                    self.template_manager.cached_templates = data
                    self.refresh_list()
                    messagebox.showinfo("Thành công", f"Đã nạp thành công {len(data)} templates từ file!")
                else:
                    messagebox.showerror("Lỗi định dạng", "File template JSON không đúng định dạng từ điển mẫu.")
            except Exception as e:
                messagebox.showerror("Lỗi", f"Không thể nạp file: {e}")
