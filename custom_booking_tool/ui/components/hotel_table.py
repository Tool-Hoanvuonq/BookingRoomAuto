import tkinter as tk
import customtkinter as ctk
from typing import List, Dict, Callable, Optional, Tuple, Any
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
    FONT_DISPLAY,
    FONT_MONO
)

LOCATION_CONFIGS = [
    {
        "key": "nha_trang",
        "name": "Nha Trang",
        "province": "Khánh Hoà",
        "icon": "🏖",
        "loc_ids": ["e1cf54ad-e188-4816-b179-3f7cd7adc137"],
        "keywords": ["nha trang", "hòn tằm", "hon tam", "khanh hoa", "khánh hoà"]
    },
    {
        "key": "phu_quoc",
        "name": "Phú Quốc",
        "province": "Kiên Giang",
        "icon": "🌴",
        "loc_ids": ["ac531632-2898-433b-9916-5406140e1b1d"],
        "keywords": ["phú quốc", "phu quoc", "kien giang", "kiên giang"]
    },
    {
        "key": "nam_hoi_an",
        "name": "Nam Hội An",
        "province": "Quảng Nam",
        "icon": "🏰",
        "loc_ids": ["bbf55302-794b-4ea1-92db-627edb768d33"],
        "keywords": ["hội an", "hoi an", "nam hội an", "quang nam", "quảng nam"]
    },
    {
        "key": "ha_long",
        "name": "Hạ Long",
        "province": "Quảng Ninh",
        "icon": "🌊",
        "loc_ids": ["e9476995-601d-4970-b984-9aa2a1b032d1"],
        "keywords": ["hạ long", "ha long", "quang ninh", "quảng ninh"]
    },
    {
        "key": "ha_tinh",
        "name": "Hà Tĩnh",
        "province": "Cửa Sót",
        "icon": "🏖",
        "loc_ids": ["ba009b96-9315-4ed9-a9ca-79efe8a889b1"],
        "keywords": ["hà tĩnh", "ha tinh", "cửa sót", "cua sot"]
    },
    {
        "key": "nghe_an",
        "name": "Nghệ An",
        "province": "Cửa Hội",
        "icon": "🌊",
        "loc_ids": ["3e81fb7e-ead5-432a-8abc-bb14c63431e9"],
        "keywords": ["nghệ an", "nghe an", "cửa hội", "cua hoi"]
    },
    {
        "key": "bac_ninh",
        "name": "Bắc Ninh",
        "province": "Bắc Ninh",
        "icon": "🏢",
        "loc_ids": ["4f7329a5-e701-4528-b295-1153e4e1ddf2"],
        "keywords": ["bắc ninh", "bac ninh"]
    },
    {
        "key": "tuyen_quang",
        "name": "Tuyên Quang",
        "province": "Onsen Mỹ Lâm",
        "icon": "♨️",
        "loc_ids": ["b9cc1fc4-8d9f-f111-9c76-0a8dbd14f2bf"],
        "keywords": ["tuyên quang", "tuyen quang", "my lam", "mỹ lâm", "onsen"]
    }
]


class HotelTable(ctk.CTkFrame):
    """
    Bảng danh sách khách sạn dạng Milestone / Phân nhóm địa điểm chuẩn UX:
    - Gom nhóm từng khu vực (Nha Trang, Phú Quốc, Nam Hội An, Hạ Long, Hà Tĩnh, Nghệ An, Bắc Ninh, Tuyên Quang).
    - Header mốc khu vực nổi bật với Checkbox chọn nhanh toàn bộ khu vực.
    - Dòng khách sạn hiển thị rõ ràng, checkbox mượt mà, mã Code badge Monospace tinh tế.
    - Bộ lọc danh mục (Pills) và ô tìm kiếm Search lọc tức thì.
    """

    def __init__(
        self,
        master,
        on_selection_change: Optional[Callable] = None,
        on_reload: Optional[Callable] = None,
        show_title_bar: bool = False,
        **kwargs
    ):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.on_selection_change = on_selection_change
        self.on_reload = on_reload
        self.show_title_bar = show_title_bar

        self.hotels: List[HotelItem] = []
        self.checkbox_vars: Dict[str, tk.BooleanVar] = {}
        self.group_vars: Dict[str, tk.BooleanVar] = {}
        self.row_frames: Dict[str, ctk.CTkFrame] = {}
        self.active_category: str = "Tất cả"
        self.current_query: str = ""
        self.category_buttons: Dict[str, ctk.CTkButton] = {}

        if self.show_title_bar:
            self._build_header_row()
        self._build_pills_bar()
        self._build_table_headers()
        self._build_scroll_area()

    def _build_header_row(self):
        """Dòng tiêu đề Card: Icon + Tên + Badge đếm + Nút refresh."""
        head_f = ctk.CTkFrame(self, fg_color="transparent")
        head_f.pack(fill="x", pady=(0, 4))

        title_box = ctk.CTkFrame(head_f, fg_color="transparent")
        title_box.pack(side="left")
        ctk.CTkLabel(title_box, text="🏨", font=(FONT_FAMILY, 14), text_color=COLOR_PRIMARY_BLUE).pack(side="left", padx=(0, 4))
        ctk.CTkLabel(title_box, text="Danh sách khách sạn", font=(FONT_DISPLAY, 11, "bold"), text_color=COLOR_TEXT_MAIN).pack(side="left")

        btn_refresh = ctk.CTkButton(
            head_f,
            text="🔄",
            width=24,
            height=22,
            font=("Segoe UI Emoji", 10),
            fg_color=("#f8fafc", "#1e293b"),
            hover_color=("#e2e8f0", "#334155"),
            text_color=COLOR_TEXT_MUTED,
            border_width=1,
            border_color=COLOR_CARD_BORDER,
            corner_radius=4,
            command=self._handle_refresh
        )
        btn_refresh.pack(side="right")

        self.lbl_badge = ctk.CTkButton(
            head_f,
            text="0/0 đã chọn",
            font=(FONT_FAMILY, 10, "bold"),
            fg_color=("#eff6ff", "#1e293b"),
            hover=False,
            text_color="#2563eb",
            border_width=1,
            border_color=("#bfdbfe", "#2563eb"),
            height=22,
            width=80,
            corner_radius=11
        )
        self.lbl_badge.pack(side="right", padx=(0, 4))

    def _build_pills_bar(self):
        """Hàng nút lọc Category Pills cuộn ngang mượt mà với thanh cuộn siêu mỏng 3px hiện đại."""
        self.pills_container = ctk.CTkScrollableFrame(
            self,
            height=38,
            orientation="horizontal",
            fg_color="transparent",
            scrollbar_button_color=("#cbd5e1", "#334155"),
            scrollbar_button_hover_color=("#94a3b8", "#475569"),
            scrollbar_fg_color="transparent"
        )
        self.pills_container.pack(fill="x", pady=(0, 4))

        # Tinh chỉnh thanh cuộn siêu mỏng 3px chuẩn hiện đại
        try:
            if hasattr(self.pills_container, "_scrollbar"):
                self.pills_container._scrollbar.configure(
                    height=3,
                    corner_radius=2
                )
        except Exception:
            pass

        # Hỗ trợ lăn chuột cuộn ngang mượt mà trên toàn bộ thanh tab
        self._bind_mousewheel_recursive(self.pills_container)
        try:
            if hasattr(self.pills_container, "_parent_canvas"):
                self._bind_mousewheel_recursive(self.pills_container._parent_canvas)
        except Exception:
            pass

    def _on_horizontal_wheel(self, event):
        """Lăn chuột cuộn ngang mượt mà."""
        try:
            delta = event.delta
            if delta:
                self.pills_container._parent_canvas.xview_scroll(int(-1 * (delta / 120)), "units")
            elif event.num == 4:
                self.pills_container._parent_canvas.xview_scroll(-2, "units")
            elif event.num == 5:
                self.pills_container._parent_canvas.xview_scroll(2, "units")
        except Exception:
            pass

    def _bind_mousewheel_recursive(self, widget):
        """Gắn sự kiện cuộn chuột ngang vào widget và tất cả thành phần con."""
        try:
            widget.bind("<MouseWheel>", self._on_horizontal_wheel, add="+")
            widget.bind("<Shift-MouseWheel>", self._on_horizontal_wheel, add="+")
            widget.bind("<Button-4>", self._on_horizontal_wheel, add="+")
            widget.bind("<Button-5>", self._on_horizontal_wheel, add="+")
        except Exception:
            pass

    def _get_hotel_group_key(self, h: HotelItem) -> str:
        """Xác định mốc địa điểm chuẩn xác của khách sạn."""
        hname = h.hotel_name.lower()
        loc_id = (h.location_id or "").lower()
        loc_name = (h.location_name or "").lower()

        for grp in LOCATION_CONFIGS:
            if loc_id in grp["loc_ids"]:
                return grp["key"]
            if any(kw in hname or kw in loc_name for kw in grp["keywords"]):
                return grp["key"]

        return "other"

    def _get_group_info(self, key: str) -> Dict[str, Any]:
        """Lấy thông tin cấu hình của group."""
        for grp in LOCATION_CONFIGS:
            if grp["key"] == key:
                return grp
        return {
            "key": "other",
            "name": "Địa điểm khác",
            "province": "",
            "icon": "🏨",
            "loc_ids": [],
            "keywords": []
        }

    def _render_category_pills(self):
        """Render lại các nút lọc theo danh mục dạng Pill Tabs mỏng mượt, cuộn ngang linh hoạt."""
        for w in list(self.pills_container.winfo_children()):
            try:
                if w.winfo_exists():
                    w.destroy()
            except Exception:
                pass
        self.category_buttons.clear()

        # Tạo danh sách categories dựa trên số khách sạn thực tế
        cats: List[Tuple[str, str, int]] = [("Tất cả", "Tất cả", len(self.hotels))]

        for grp in LOCATION_CONFIGS:
            count = sum(1 for h in self.hotels if self._get_hotel_group_key(h) == grp["key"])
            if count > 0:
                cats.append((grp["key"], grp["name"], count))

        other_count = sum(1 for h in self.hotels if self._get_hotel_group_key(h) == "other")
        if other_count > 0:
            cats.append(("other", "Khác", other_count))

        for cat_key, name, count in cats:
            is_active = (cat_key == self.active_category)
            btn_text = f"{name} ({count})"

            btn = ctk.CTkButton(
                self.pills_container,
                text=btn_text,
                font=(FONT_FAMILY, 9, "bold" if is_active else "normal"),
                height=26,
                corner_radius=13,
                fg_color=COLOR_PRIMARY_BLUE if is_active else ("#ffffff", "#1e293b"),
                hover_color=COLOR_PRIMARY_BLUE_HOVER if is_active else ("#f1f5f9", "#334155"),
                text_color="#ffffff" if is_active else ("#334155", "#e2e8f0"),
                border_width=0 if is_active else 1,
                border_color=("#e2e8f0", "#334155"),
                command=lambda k=cat_key: self._set_category(k)
            )
            btn.pack(side="left", padx=(0, 6), pady=2)
            self._bind_mousewheel_recursive(btn)
            self.category_buttons[cat_key] = btn

    def _set_category(self, cat: str):
        """Đặt danh mục lọc và vẽ lại danh sách ngay lập tức."""
        self.active_category = cat
        self._render_category_pills()
        self.render_rows()

    def _build_table_headers(self):
        """Dòng tiêu đề bảng tổng thể: Checkbox Chọn tất cả | Tên khách sạn & Phân nhóm | Mã Code."""
        header_f = ctk.CTkFrame(self, fg_color=("#f8fafc", "#1e293b"), height=28, corner_radius=6, border_color=COLOR_CARD_BORDER, border_width=1)
        header_f.pack(fill="x", pady=(0, 4))
        header_f.pack_propagate(False)

        self.var_select_all = tk.BooleanVar(value=False)
        self.chk_all = ctk.CTkCheckBox(
            header_f,
            text="",
            width=18,
            checkbox_width=15,
            checkbox_height=15,
            corner_radius=4,
            border_width=2,
            fg_color=COLOR_PRIMARY_BLUE,
            hover_color=COLOR_PRIMARY_BLUE_HOVER,
            border_color=COLOR_INPUT_BORDER,
            variable=self.var_select_all,
            command=self._toggle_select_all
        )
        self.chk_all.pack(side="left", padx=(8, 4))

        ctk.CTkLabel(
            header_f,
            text="Danh sách khách sạn (Phân nhóm theo địa điểm)",
            font=(FONT_FAMILY, 10, "bold"),
            text_color=COLOR_TEXT_MAIN
        ).pack(side="left", padx=(2, 0))

        ctk.CTkLabel(
            header_f,
            text="Mã Code",
            font=(FONT_FAMILY, 10, "bold"),
            text_color=COLOR_TEXT_MUTED
        ).pack(side="right", padx=(0, 14))

    def _build_scroll_area(self):
        """Khu vực danh sách khách sạn cuộn được."""
        self.scroll_frame = ctk.CTkScrollableFrame(
            self,
            height=250,
            fg_color=COLOR_CARD_BG,
            corner_radius=8,
            border_width=1,
            border_color=COLOR_CARD_BORDER,
            scrollbar_button_color=("#cbd5e1", "#334155"),
            scrollbar_button_hover_color=("#94a3b8", "#475569"),
            scrollbar_fg_color="transparent"
        )
        self.scroll_frame.pack(fill="both", expand=True)

        try:
            if hasattr(self.scroll_frame, "_scrollbar"):
                self.scroll_frame._scrollbar.configure(
                    width=4,
                    corner_radius=2
                )
        except Exception:
            pass

    def set_hotels(self, hotels: List[HotelItem]):
        """Nạp danh sách khách sạn mới và render lại."""
        self.hotels = hotels
        self.checkbox_vars.clear()

        # Mặc định KHÔNG tick chọn sẵn - Người dùng tự chọn khách sạn cần quét
        for h in hotels:
            self.checkbox_vars[h.hotel_id] = tk.BooleanVar(value=False)

        self._render_category_pills()
        self.render_rows()
        self._update_counter()

    def get_grouped_hotels(self) -> Dict[str, List[HotelItem]]:
        """Lấy danh sách khách sạn được phân nhóm theo mốc địa điểm sau khi áp dụng filter."""
        query_clean = self.current_query.lower().strip()
        grouped: Dict[str, List[HotelItem]] = {}

        # Khởi tạo thứ tự các group
        for grp in LOCATION_CONFIGS:
            grouped[grp["key"]] = []
        grouped["other"] = []

        for h in self.hotels:
            grp_key = self._get_hotel_group_key(h)

            # 1. Lọc theo Category Pill đang active
            if self.active_category != "Tất cả" and self.active_category != grp_key:
                continue

            # 2. Lọc theo Search Query
            if query_clean:
                h_name_clean = h.hotel_name.lower()
                h_code_clean = (h.hotel_code or "").lower()
                h_disp_clean = (h.display_code or "").lower()
                h_id_clean = h.hotel_id.lower()
                grp_info = self._get_group_info(grp_key)
                grp_name_clean = grp_info["name"].lower()
                grp_prov_clean = grp_info["province"].lower()

                if (query_clean not in h_name_clean and 
                    query_clean not in h_code_clean and 
                    query_clean not in h_disp_clean and
                    query_clean not in h_id_clean and
                    query_clean not in grp_name_clean and
                    query_clean not in grp_prov_clean):
                    continue

            if grp_key not in grouped:
                grouped[grp_key] = []
            grouped[grp_key].append(h)

        # Loại bỏ các nhóm rỗng
        return {k: v for k, v in grouped.items() if len(v) > 0}

    def get_filtered_hotels(self) -> List[HotelItem]:
        """Lấy toàn bộ khách sạn phẳng đang hiển thị theo bộ lọc."""
        grouped = self.get_grouped_hotels()
        result = []
        for h_list in grouped.values():
            result.extend(h_list)
        return result

    def render_rows(self, query: Optional[str] = None):
        """Vẽ lại bảng khách sạn theo các MỐC ĐỊA ĐIỂM (Location Milestone Headers)."""
        if query is not None:
            self.current_query = query

        for widget in list(self.scroll_frame.winfo_children()):
            try:
                if widget.winfo_exists():
                    widget.destroy()
            except Exception:
                pass
        self.row_frames.clear()
        self.group_vars.clear()

        grouped_hotels = self.get_grouped_hotels()

        if not grouped_hotels:
            ctk.CTkLabel(
                self.scroll_frame,
                text="Không tìm thấy khách sạn nào phù hợp với bộ lọc hiện tại.",
                font=(FONT_FAMILY, 11),
                text_color=COLOR_TEXT_MUTED,
                justify="center"
            ).pack(expand=True, pady=30)
            self._update_counter()
            return

        for grp_key, h_list in grouped_hotels.items():
            grp_info = self._get_group_info(grp_key)
            self._render_milestone_section(grp_key, grp_info, h_list)

        self._update_counter()

    def _render_milestone_section(self, grp_key: str, grp_info: Dict[str, Any], h_list: List[HotelItem]):
        """Vẽ 1 mốc khu vực gồm Header thanh ngang và danh sách các dòng khách sạn bên dưới."""
        # Khung chứa toàn bộ Section của 1 mốc
        section_frame = ctk.CTkFrame(self.scroll_frame, fg_color="transparent")
        section_frame.pack(fill="x", pady=(4, 6))

        # --- 1. Milestone Header Bar ---
        header_bar = ctk.CTkFrame(
            section_frame,
            fg_color=("#f1f5f9", "#1e293b"),
            corner_radius=6,
            height=30,
            border_width=1,
            border_color=("#e2e8f0", "#334155")
        )
        header_bar.pack(fill="x", pady=(0, 2))
        header_bar.pack_propagate(False)

        # Trạng thái checkbox của nhóm
        all_checked = all(self.checkbox_vars.get(h.hotel_id, tk.BooleanVar(value=False)).get() for h in h_list)
        grp_var = tk.BooleanVar(value=all_checked)
        self.group_vars[grp_key] = grp_var

        # Checkbox chọn toàn bộ nhóm
        grp_chk = ctk.CTkCheckBox(
            header_bar,
            text="",
            width=18,
            checkbox_width=14,
            checkbox_height=14,
            corner_radius=3,
            border_width=2,
            fg_color=COLOR_PRIMARY_BLUE,
            hover_color=COLOR_PRIMARY_BLUE_HOVER,
            border_color=COLOR_INPUT_BORDER,
            variable=grp_var,
            command=lambda k=grp_key, items=h_list: self._toggle_group(k, items)
        )
        grp_chk.pack(side="left", padx=(8, 4))

        # Tiêu đề địa điểm sắc nét (VD: ● Nha Trang - Khánh Hoà)
        disp_title = f"● {grp_info['name']}"
        if grp_info.get("province"):
            disp_title += f" — {grp_info['province']}"

        ctk.CTkLabel(
            header_bar,
            text=disp_title,
            font=(FONT_FAMILY, 10, "bold"),
            text_color=COLOR_PRIMARY_BLUE
        ).pack(side="left", padx=(2, 6))

        # Badge số lượng khách sạn trong nhóm
        ctk.CTkLabel(
            header_bar,
            text=f"{len(h_list)} KS",
            font=(FONT_FAMILY, 9, "bold"),
            text_color=COLOR_TEXT_MUTED,
            fg_color=("#e2e8f0", "#334155"),
            corner_radius=4,
            padx=6,
            height=18
        ).pack(side="left")

        # Nút text "Chọn vùng" hỗ trợ người dùng click nhanh
        btn_quick_grp = ctk.CTkButton(
            header_bar,
            text="Chọn cả vùng",
            font=(FONT_FAMILY, 9, "bold"),
            height=20,
            width=70,
            fg_color="transparent",
            hover_color=("#e2e8f0", "#334155"),
            text_color=COLOR_PRIMARY_BLUE,
            command=lambda k=grp_key, items=h_list: self._quick_toggle_group(k, items)
        )
        btn_quick_grp.pack(side="right", padx=(0, 6))

        # --- 2. Danh sách từng khách sạn trong mốc ---
        for h in h_list:
            var = self.checkbox_vars.get(h.hotel_id)
            if not var:
                var = tk.BooleanVar(value=False)
                self.checkbox_vars[h.hotel_id] = var

            is_checked = var.get()

            row_bg = ("#eff6ff", "#1e293b") if is_checked else ("#ffffff", "#0f172a")
            border_c = ("#bfdbfe", "#2563eb") if is_checked else ("#f1f5f9", "#1e293b")

            row_f = ctk.CTkFrame(
                section_frame,
                fg_color=row_bg,
                corner_radius=6,
                height=30,
                border_width=1,
                border_color=border_c
            )
            row_f.pack(fill="x", padx=(8, 0), pady=1)
            row_f.pack_propagate(False)
            self.row_frames[h.hotel_id] = row_f

            # Mã Code Monospace bên phải
            code_badge = h.hotel_code or h.display_code or h.hotel_id[:6].upper()
            lbl_code = ctk.CTkLabel(
                row_f,
                text=f"[{code_badge}]",
                font=(FONT_MONO, 9, "bold"),
                text_color="#2563eb" if is_checked else COLOR_TEXT_MUTED
            )
            lbl_code.pack(side="right", padx=(4, 10))

            # Checkbox từng khách sạn
            chk = ctk.CTkCheckBox(
                row_f,
                text=h.hotel_name,
                font=(FONT_FAMILY, 10, "bold" if is_checked else "normal"),
                text_color=COLOR_TEXT_MAIN,
                variable=var,
                checkbox_width=15,
                checkbox_height=15,
                corner_radius=3,
                border_width=2,
                fg_color=COLOR_PRIMARY_BLUE,
                hover_color=COLOR_PRIMARY_BLUE_HOVER,
                border_color=COLOR_INPUT_BORDER,
                command=lambda hid=h.hotel_id, gk=grp_key: self._on_item_toggled(hid, gk)
            )
            chk.pack(side="left", fill="x", expand=True, padx=(8, 4), pady=2)

    def _toggle_group(self, grp_key: str, items: List[HotelItem]):
        """Bật/tắt tất cả khách sạn trong 1 mốc khu vực."""
        grp_var = self.group_vars.get(grp_key)
        if not grp_var:
            return
        state = grp_var.get()
        for h in items:
            var = self.checkbox_vars.get(h.hotel_id)
            if var:
                var.set(state)
            if h.hotel_id in self.row_frames:
                self.row_frames[h.hotel_id].configure(
                    fg_color=("#eff6ff", "#1e293b") if state else ("#ffffff", "#0f172a"),
                    border_color=("#bfdbfe", "#2563eb") if state else ("#f1f5f9", "#1e293b")
                )
        self._update_counter()
        if self.on_selection_change:
            self.on_selection_change()

    def _quick_toggle_group(self, grp_key: str, items: List[HotelItem]):
        """Bấm nút text Chọn cả vùng."""
        grp_var = self.group_vars.get(grp_key)
        if not grp_var:
            return
        new_state = not grp_var.get()
        grp_var.set(new_state)
        self._toggle_group(grp_key, items)

    def _on_item_toggled(self, hotel_id: Optional[str] = None, grp_key: Optional[str] = None):
        """Xử lý khi 1 khách sạn được bật/tắt."""
        if hotel_id and hotel_id in self.row_frames:
            var = self.checkbox_vars.get(hotel_id)
            if var:
                is_chk = var.get()
                self.row_frames[hotel_id].configure(
                    fg_color=("#eff6ff", "#1e293b") if is_chk else ("#ffffff", "#0f172a"),
                    border_color=("#bfdbfe", "#2563eb") if is_chk else ("#f1f5f9", "#1e293b")
                )

        # Đồng bộ lại trạng thái checkbox của group
        if grp_key and grp_key in self.group_vars:
            grouped = self.get_grouped_hotels()
            items = grouped.get(grp_key, [])
            if items:
                all_checked = all(self.checkbox_vars.get(h.hotel_id, tk.BooleanVar(value=False)).get() for h in items)
                self.group_vars[grp_key].set(all_checked)

        self._update_counter()
        if self.on_selection_change:
            self.on_selection_change()

    def filter_by_query(self, query: str = ""):
        """Lọc danh sách theo query từ bên ngoài."""
        self.render_rows(query)

    def _toggle_select_all(self):
        """Bật/tắt chọn tất cả khách sạn đang hiển thị."""
        state = self.var_select_all.get()
        filtered = self.get_filtered_hotels()

        for h in filtered:
            var = self.checkbox_vars.get(h.hotel_id)
            if var:
                var.set(state)
            if h.hotel_id in self.row_frames:
                self.row_frames[h.hotel_id].configure(
                    fg_color=("#eff6ff", "#1e293b") if state else ("#ffffff", "#0f172a"),
                    border_color=("#bfdbfe", "#2563eb") if state else ("#f1f5f9", "#1e293b")
                )

        for gvar in self.group_vars.values():
            gvar.set(state)

        self._update_counter()
        if self.on_selection_change:
            self.on_selection_change()

    def select_all(self):
        """Chọn tất cả khách sạn theo bộ lọc."""
        self.var_select_all.set(True)
        self._toggle_select_all()

    def deselect_all(self):
        """Bỏ chọn tất cả khách sạn trong toàn bộ hệ thống."""
        for hid, var in self.checkbox_vars.items():
            var.set(False)
            if hid in self.row_frames:
                self.row_frames[hid].configure(
                    fg_color=("#ffffff", "#0f172a"),
                    border_color=("#f1f5f9", "#1e293b")
                )
        for gvar in self.group_vars.values():
            gvar.set(False)
        self.var_select_all.set(False)
        self._update_counter()
        if self.on_selection_change:
            self.on_selection_change()

    def _update_counter(self):
        """Cập nhật bộ đếm hiển thị số lượng khách sạn đã chọn / hiển thị."""
        selected_count = sum(1 for v in self.checkbox_vars.values() if v.get())
        total_count = len(self.hotels)
        filtered = self.get_filtered_hotels()

        # Cập nhật checkbox Select All trên header
        if filtered:
            all_filtered_checked = all(self.checkbox_vars.get(h.hotel_id, tk.BooleanVar(value=False)).get() for h in filtered)
            self.var_select_all.set(all_filtered_checked)

        if hasattr(self, 'lbl_badge') and self.lbl_badge:
            self.lbl_badge.configure(text=f"{selected_count}/{total_count} đã chọn")

    def get_count_text(self) -> str:
        selected_count = sum(1 for v in self.checkbox_vars.values() if v.get())
        return f"{selected_count}/{len(self.hotels)} đã chọn"

    def _handle_refresh(self):
        if self.on_reload:
            self.on_reload()

    def get_selected_hotels(self) -> List[HotelItem]:
        selected_ids = {hid for hid, v in self.checkbox_vars.items() if v.get()}
        return [h for h in self.hotels if h.hotel_id in selected_ids]

    def get_selected_ids(self) -> List[str]:
        return [hid for hid, v in self.checkbox_vars.items() if v.get()]
