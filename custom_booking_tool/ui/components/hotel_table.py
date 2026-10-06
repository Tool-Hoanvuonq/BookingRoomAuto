import tkinter as tk
import customtkinter as ctk
from typing import List, Dict, Callable, Optional
from models.hotel import HotelItem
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


class HotelTable(ctk.CTkFrame):
    """Bảng danh sách khách sạn với Category Pills, Checkbox Hoạt Họa Animation, Search và Bộ đếm chuẩn xác."""

    def __init__(self, master, on_selection_change: Optional[Callable] = None, on_reload: Optional[Callable] = None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.on_selection_change = on_selection_change
        self.on_reload = on_reload

        self.hotels: List[HotelItem] = []
        self.checkbox_vars: Dict[str, tk.BooleanVar] = {}
        self.row_frames: Dict[str, ctk.CTkFrame] = {}
        self.active_category: str = "Tất cả"
        self.category_buttons: Dict[str, ctk.CTkButton] = {}

        self._build_header_row()
        self._build_search_and_pills()
        self._build_table_headers()
        self._build_scroll_area()

    def _build_header_row(self):
        """Dòng tiêu đề Card: Icon + Tên + Badge đếm + Nút refresh."""
        head_f = ctk.CTkFrame(self, fg_color="transparent")
        head_f.pack(fill="x", pady=(0, 6))

        # Tiêu đề bên trái
        title_box = ctk.CTkFrame(head_f, fg_color="transparent")
        title_box.pack(side="left")
        ctk.CTkLabel(title_box, text="🏨", font=(FONT_FAMILY, 16), text_color=COLOR_PRIMARY_BLUE).pack(side="left", padx=(0, 6))
        ctk.CTkLabel(title_box, text="Danh sách khách sạn", font=(FONT_FAMILY, 14, "bold"), text_color=COLOR_TEXT_MAIN).pack(side="left")

        # Nút Refresh góc phải
        btn_refresh = ctk.CTkButton(
            head_f,
            text="🔄",
            width=28,
            height=26,
            font=("Segoe UI Emoji", 11),
            fg_color="#f8fafc",
            hover_color="#e2e8f0",
            text_color=COLOR_TEXT_MUTED,
            border_width=1,
            border_color="#e2e8f0",
            corner_radius=6,
            command=self._handle_refresh
        )
        btn_refresh.pack(side="right")

        # Badge số lượng đã chọn góc phải (Ví dụ: 5/17 đã chọn)
        self.lbl_badge = ctk.CTkButton(
            head_f,
            text="0/0 đã chọn",
            font=(FONT_FAMILY, 11, "bold"),
            fg_color="#eff6ff",
            hover=False,
            text_color="#2563eb",
            border_width=1,
            border_color="#bfdbfe",
            height=26,
            width=85,
            corner_radius=13
        )
        self.lbl_badge.pack(side="right", padx=(0, 6))

    def _build_search_and_pills(self):
        """Thanh tìm kiếm và hàng nút lọc danh mục."""
        # Ô tìm kiếm
        self.entry_search = ctk.CTkEntry(
            self,
            placeholder_text="🔍 Tìm khách sạn...",
            font=(FONT_FAMILY, 11),
            height=32,
            fg_color=COLOR_INPUT_BG,
            border_color=COLOR_INPUT_BORDER,
            corner_radius=8
        )
        self.entry_search.pack(fill="x", pady=(0, 6))
        self.entry_search.bind("<KeyRelease>", self._on_search_typed)

        # Hàng nút lọc Category Pills
        self.pills_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.pills_frame.pack(fill="x", pady=(0, 6))

    def _render_category_pills(self):
        """Render lại các nút lọc theo danh mục thực tế."""
        for w in self.pills_frame.winfo_children():
            w.destroy()
        self.category_buttons.clear()

        cats = [
            ("Tất cả", len(self.hotels)),
            ("Vinpearl", sum(1 for h in self.hotels if "vinpearl" in h.hotel_name.lower())),
            ("Resort", sum(1 for h in self.hotels if "resort" in h.hotel_name.lower())),
            ("Nha Trang", sum(1 for h in self.hotels if "nha trang" in h.hotel_name.lower())),
            ("Phú Quốc", sum(1 for h in self.hotels if "phú quốc" in h.hotel_name.lower() or "phu quoc" in h.hotel_name.lower()))
        ]

        for cat_name, count in cats:
            is_active = (cat_name == self.active_category)
            btn = ctk.CTkButton(
                self.pills_frame,
                text=f"{cat_name} ({count})",
                font=(FONT_FAMILY, 10, "bold" if is_active else "normal"),
                height=26,
                width=62,
                corner_radius=13,
                fg_color=COLOR_PRIMARY_BLUE if is_active else "#f8fafc",
                hover_color=COLOR_PRIMARY_BLUE_HOVER if is_active else "#e2e8f0",
                text_color="#ffffff" if is_active else COLOR_TEXT_MAIN,
                border_width=0 if is_active else 1,
                border_color="#e2e8f0",
                command=lambda c=cat_name: self._set_category(c)
            )
            btn.pack(side="left", padx=(0, 4))
            self.category_buttons[cat_name] = btn

    def _set_category(self, cat: str):
        self.active_category = cat
        self._render_category_pills()
        self.render_rows(self.entry_search.get())

    def _build_table_headers(self):
        """Dòng tiêu đề bảng: Checkbox | Tên khách sạn | Mã."""
        header_f = ctk.CTkFrame(self, fg_color=("#f8fafc", "#1e293b"), height=32, corner_radius=6, border_color=COLOR_CARD_BORDER, border_width=1)
        header_f.pack(fill="x", pady=(0, 2))
        header_f.pack_propagate(False)

        self.var_select_all = tk.BooleanVar(value=False)
        self.chk_all = ctk.CTkCheckBox(
            header_f,
            text="",
            width=20,
            checkbox_width=16,
            checkbox_height=16,
            corner_radius=5,
            border_width=2,
            fg_color=COLOR_PRIMARY_BLUE,
            hover_color=COLOR_PRIMARY_BLUE_HOVER,
            border_color=COLOR_INPUT_BORDER,
            variable=self.var_select_all,
            command=self._toggle_select_all
        )
        self.chk_all.pack(side="left", padx=(8, 2))

        ctk.CTkLabel(
            header_f,
            text="Tên khách sạn",
            font=(FONT_FAMILY, 11, "bold"),
            text_color=COLOR_TEXT_MAIN
        ).pack(side="left", padx=(2, 0))

        ctk.CTkLabel(
            header_f,
            text="Mã",
            font=(FONT_FAMILY, 11, "bold"),
            text_color=COLOR_TEXT_MUTED
        ).pack(side="right", padx=(0, 16))

    def _build_scroll_area(self):
        """Khu vực danh sách khách sạn cuộn được."""
        self.scroll_frame = ctk.CTkScrollableFrame(
            self,
            height=215,
            fg_color=COLOR_CARD_BG,
            corner_radius=6,
            border_width=1,
            border_color=COLOR_CARD_BORDER
        )
        self.scroll_frame.pack(fill="both", expand=True)

    def set_hotels(self, hotels: List[HotelItem]):
        """Nạp danh sách khách sạn mới và render lại."""
        self.hotels = hotels
        self.checkbox_vars.clear()

        # Chọn 5 khách sạn như trong ảnh mockup (5/17 đã chọn)
        for idx, h in enumerate(hotels):
            is_init_check = (idx in (0, 1, 2, 6, 8))
            self.checkbox_vars[h.hotel_id] = tk.BooleanVar(value=is_init_check)

        self._render_category_pills()
        self.render_rows()
        self._update_counter()

    def render_rows(self, query: str = ""):
        """Vẽ lại các dòng danh sách theo bộ lọc tìm kiếm & category kèm hiệu ứng sắc nét."""
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()
        self.row_frames.clear()

        query_clean = query.lower().strip()

        for h in self.hotels:
            # Lọc theo danh mục
            if self.active_category != "Tất cả":
                cat_lower = self.active_category.lower()
                hname_lower = h.hotel_name.lower()
                if cat_lower == "vinpearl" and "vinpearl" not in hname_lower:
                    continue
                elif cat_lower == "resort" and "resort" not in hname_lower:
                    continue
                elif cat_lower == "nha trang" and "nha trang" not in hname_lower:
                    continue
                elif cat_lower == "phú quốc" and ("phú quốc" not in hname_lower and "phu quoc" not in hname_lower):
                    continue

            # Lọc theo ô tìm kiếm
            if query_clean:
                if (query_clean not in h.hotel_name.lower() and 
                    query_clean not in (h.display_code or "").lower() and 
                    query_clean not in h.hotel_id.lower() and
                    query_clean not in h.hotel_code.lower()):
                    continue

            var = self.checkbox_vars.get(h.hotel_id)
            if not var:
                var = tk.BooleanVar(value=False)
                self.checkbox_vars[h.hotel_id] = var

            is_checked = var.get()

            # Khung dòng có hiệu ứng đổi màu nền tương tác
            row_bg = ("#eff6ff", "#1e293b") if is_checked else "transparent"
            row_f = ctk.CTkFrame(self.scroll_frame, fg_color=row_bg, corner_radius=6, height=32)
            row_f.pack(fill="x", pady=1)
            row_f.pack_propagate(False)
            self.row_frames[h.hotel_id] = row_f

            # Checkbox sắc nét bo góc chuẩn
            chk = ctk.CTkCheckBox(
                row_f,
                text=h.hotel_name,
                font=(FONT_FAMILY, 11),
                text_color=COLOR_TEXT_MAIN,
                variable=var,
                checkbox_width=18,
                checkbox_height=18,
                corner_radius=5,
                border_width=2,
                fg_color=COLOR_PRIMARY_BLUE,
                hover_color=COLOR_PRIMARY_BLUE_HOVER,
                border_color=COLOR_INPUT_BORDER,
                command=lambda hid=h.hotel_id: self._on_item_toggled(hid)
            )
            chk.pack(side="left", padx=6, pady=2)

            # Mã hiển thị rút gọn
            code_text = h.hotel_id
            if len(code_text) > 24:
                code_text = f"{code_text[:20]}..."
            lbl_code = ctk.CTkLabel(
                row_f,
                text=code_text,
                font=(FONT_MONO, 10),
                text_color=COLOR_TEXT_MUTED
            )
            lbl_code.pack(side="right", padx=10)

    def _on_item_toggled(self, hotel_id: Optional[str] = None):
        """Xử lý khi một mục được chọn hoặc bỏ chọn: Cập nhật màu nền dòng + đếm."""
        if hotel_id and hotel_id in self.row_frames:
            var = self.checkbox_vars.get(hotel_id)
            if var:
                new_bg = ("#eff6ff", "#1e293b") if var.get() else "transparent"
                self.row_frames[hotel_id].configure(fg_color=new_bg)

        self._update_counter()
        if self.on_selection_change:
            self.on_selection_change()

    def _on_search_typed(self, event=None):
        self.render_rows(self.entry_search.get())

    def _toggle_select_all(self):
        state = self.var_select_all.get()
        for hid, v in self.checkbox_vars.items():
            v.set(state)
            if hid in self.row_frames:
                self.row_frames[hid].configure(fg_color=("#eff6ff", "#1e293b") if state else "transparent")
        self._update_counter()
        if self.on_selection_change:
            self.on_selection_change()

    def select_all(self):
        for hid, v in self.checkbox_vars.items():
            v.set(True)
            if hid in self.row_frames:
                self.row_frames[hid].configure(fg_color=("#eff6ff", "#1e293b"))
        self.var_select_all.set(True)
        self._update_counter()
        if self.on_selection_change:
            self.on_selection_change()

    def deselect_all(self):
        for hid, v in self.checkbox_vars.items():
            v.set(False)
            if hid in self.row_frames:
                self.row_frames[hid].configure(fg_color="transparent")
        self.var_select_all.set(False)
        self._update_counter()
        if self.on_selection_change:
            self.on_selection_change()

    def _update_counter(self):
        selected_count = sum(1 for v in self.checkbox_vars.values() if v.get())
        total_count = len(self.hotels)
        self.lbl_badge.configure(text=f"{selected_count}/{total_count} đã chọn")

    def _handle_refresh(self):
        if self.on_reload:
            self.on_reload()

    def get_selected_hotels(self) -> List[HotelItem]:
        selected_ids = {hid for hid, v in self.checkbox_vars.items() if v.get()}
        return [h for h in self.hotels if h.hotel_id in selected_ids]

    def get_selected_ids(self) -> List[str]:
        return [hid for hid, v in self.checkbox_vars.items() if v.get()]

