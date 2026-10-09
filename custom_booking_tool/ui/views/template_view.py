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
    Giao diện Quản lý & Trực quan hóa Mẫu Template (Template Manager & Inspector)
    Chuẩn Sleek Dark & Slate Pro, tương thích hoàn toàn giao diện tối.
    """

    def __init__(self, master, template_manager: BookingTemplateManager, on_auto_generate=None, on_log=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.template_manager = template_manager
        self.on_auto_generate = on_auto_generate
        self.on_log = on_log

        self.selected_hotel_id: Optional[str] = None
        self._item_frames: Dict[str, ctk.CTkFrame] = {}

        self._build_ui()

    def _build_ui(self):
        # 1. Header Bar của Tab Template
        top_bar = ctk.CTkFrame(
            self,
            fg_color=COLOR_CARD_BG,
            corner_radius=10,
            height=54,
            border_width=1,
            border_color=COLOR_CARD_BORDER
        )
        top_bar.pack(fill="x", padx=12, pady=(12, 8))
        top_bar.pack_propagate(False)

        title_box = ctk.CTkFrame(top_bar, fg_color="transparent")
        title_box.pack(side="left", padx=14)

        ctk.CTkLabel(title_box, text="📁", font=(FONT_FAMILY, 16), text_color="#38bdf8").pack(side="left", padx=(0, 8))
        lbl_col = ctk.CTkFrame(title_box, fg_color="transparent")
        lbl_col.pack(side="left")
        ctk.CTkLabel(lbl_col, text="Quản lý Mẫu Template Đặt Phòng", font=(FONT_FAMILY, 13, "bold"), text_color=COLOR_TEXT_MAIN).pack(anchor="w")
        ctk.CTkLabel(lbl_col, text="Tự động chuẩn bị cấu trúc JSON sẵn sàng bắn lệnh siêu tốc", font=(FONT_FAMILY, 9), text_color=COLOR_TEXT_MUTED).pack(anchor="w")

        # Nút thao tác góc phải
        action_box = ctk.CTkFrame(top_bar, fg_color="transparent")
        action_box.pack(side="right", padx=12)

        ctk.CTkButton(
            action_box,
            text="⚡ Tự động tạo Template",
            font=(FONT_FAMILY, 10, "bold"),
            fg_color="#064e3b",
            hover_color="#065f46",
            text_color="#34d399",
            border_width=1,
            border_color="#059669",
            height=30,
            corner_radius=6,
            command=self._handle_auto_generate
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            action_box,
            text="📥 Xuất JSON",
            font=(FONT_FAMILY, 10),
            fg_color="#1e293b",
            hover_color="#334155",
            text_color="#38bdf8",
            border_width=1,
            border_color="#334155",
            height=30,
            corner_radius=6,
            command=self._export_templates_to_file
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            action_box,
            text="📤 Nạp File",
            font=(FONT_FAMILY, 10),
            fg_color="#1e293b",
            hover_color="#334155",
            text_color=COLOR_TEXT_MAIN,
            border_width=1,
            border_color="#334155",
            height=30,
            corner_radius=6,
            command=self._import_templates_from_file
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

        # 2. Thân chính chia 2 cột: Danh sách Template bên trái, JSON Editor bên phải
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        body.grid_columnconfigure(0, weight=4)
        body.grid_columnconfigure(1, weight=6)
        body.grid_rowconfigure(0, weight=1)

        # --- CỘT TRÁI: Danh sách Template đang lưu trong RAM ---
        left_card = ctk.CTkFrame(body, fg_color=COLOR_CARD_BG, corner_radius=10, border_width=1, border_color=COLOR_CARD_BORDER)
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        l_head = ctk.CTkFrame(left_card, fg_color="transparent", height=36)
        l_head.pack(fill="x", padx=12, pady=(10, 4))

        ctk.CTkLabel(l_head, text="Danh sách Templates", font=(FONT_FAMILY, 12, "bold"), text_color=COLOR_TEXT_MAIN).pack(side="left")
        self.lbl_count = ctk.CTkLabel(l_head, text="0 templates", font=(FONT_FAMILY, 10, "bold"), text_color="#38bdf8")
        self.lbl_count.pack(side="right")

        self.scroll_list = ctk.CTkScrollableFrame(
            left_card,
            fg_color="transparent",
            scrollbar_button_color=("#cbd5e1", "#334155"),
            scrollbar_button_hover_color=("#94a3b8", "#475569"),
            scrollbar_fg_color="transparent"
        )
        self.scroll_list.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # --- CỘT PHẢI: JSON Inspector & Code Viewer ---
        right_card = ctk.CTkFrame(body, fg_color=COLOR_CARD_BG, corner_radius=10, border_width=1, border_color=COLOR_CARD_BORDER)
        right_card.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        r_head = ctk.CTkFrame(right_card, fg_color="transparent", height=36)
        r_head.pack(fill="x", padx=12, pady=(10, 4))

        self.lbl_active_hotel = ctk.CTkLabel(r_head, text="Cấu trúc Payload JSON", font=(FONT_FAMILY, 12, "bold"), text_color=COLOR_TEXT_MAIN)
        self.lbl_active_hotel.pack(side="left")

        ctk.CTkButton(
            r_head,
            text="📋 Sao chép JSON",
            font=(FONT_FAMILY, 10),
            fg_color="#1e293b",
            hover_color="#334155",
            text_color="#38bdf8",
            border_width=1,
            border_color="#334155",
            height=26,
            width=110,
            corner_radius=6,
            command=self._copy_json
        ).pack(side="right")

        # Textbox hiển thị JSON Code
        self.txt_json = ctk.CTkTextbox(
            right_card,
            font=(FONT_MONO, 11),
            fg_color="#070b14",
            text_color="#38bdf8",
            corner_radius=8,
            border_width=1,
            border_color="#1e293b",
            wrap="none",
            activate_scrollbars=True
        )
        self.txt_json.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def _handle_auto_generate(self):
        """Tự động đóng gói lại toàn bộ template từ cấu hình tab Đặt phòng."""
        if callable(self.on_auto_generate):
            count = self.on_auto_generate()
            self.refresh_list()
            if self.on_log:
                self.on_log(f"⚡ Đã tự động tạo sẵn {count} template đặt phòng chuẩn CloudHMS vào bộ nhớ RAM.", "SUCCESS")
        else:
            messagebox.showinfo("Thông báo", "Chức năng tự động tạo template chưa được kích hoạt.")

    def refresh_list(self):
        """Cập nhật lại danh sách template từ TemplateManager."""
        if threading.current_thread() is not threading.main_thread():
            self.after(0, self.refresh_list)
            return

        templates = self.template_manager.cached_templates
        if not templates and callable(self.on_auto_generate):
            self.on_auto_generate()
            templates = self.template_manager.cached_templates

        for w in list(self.scroll_list.winfo_children()):
            try:
                if w.winfo_exists():
                    w.destroy()
            except Exception:
                pass
        self._item_frames.clear()

        self.lbl_count.configure(text=f"{len(templates)} templates")

        if not templates:
            ctk.CTkLabel(
                self.scroll_list,
                text="Chưa có template nào được tạo.\nBấm '⚡ Tự động tạo Template' ở trên\nhoặc chọn khách sạn tại Tab Đặt phòng.",
                font=(FONT_FAMILY, 11),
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

            label_name = self.template_manager.template_labels.get(hid)
            prop_code = payload.get("propertyCode", hid)
            display_title = label_name or prop_code
            arr = payload.get("arrivalDate", "")[:10]
            dep = payload.get("departureDate", "")[:10]

            is_sel = (hid == self.selected_hotel_id or (not self.selected_hotel_id and hid == first_hid))

            item_f = ctk.CTkFrame(
                self.scroll_list,
                fg_color="#1e293b" if is_sel else "#0d1322",
                corner_radius=8,
                border_width=1,
                border_color="#3b82f6" if is_sel else "#1e293b"
            )
            item_f.pack(fill="x", pady=2)
            self._item_frames[hid] = item_f

            btn_select = ctk.CTkButton(
                item_f,
                text=f"🏨 {display_title}\n    📅 {arr} ➔ {dep}",
                font=(FONT_FAMILY, 10, "bold" if is_sel else "normal"),
                fg_color="transparent",
                hover_color="#172338",
                text_color="#f8fafc" if is_sel else "#cbd5e1",
                anchor="w",
                height=44,
                command=lambda h=hid: self._display_template(h)
            )
            btn_select.pack(fill="both", expand=True, padx=4, pady=2)

        if first_hid:
            self._display_template(self.selected_hotel_id or first_hid)

    def _display_template(self, hotel_id: str):
        self.selected_hotel_id = hotel_id

        # Cập nhật style active trong danh sách
        for hid, frame in self._item_frames.items():
            is_active = (hid == hotel_id)
            frame.configure(
                fg_color="#1e293b" if is_active else "#0d1322",
                border_color="#3b82f6" if is_active else "#1e293b"
            )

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
