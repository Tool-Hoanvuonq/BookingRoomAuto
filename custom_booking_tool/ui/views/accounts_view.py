import threading
import tkinter as tk
from tkinter import messagebox, filedialog, simpledialog
import customtkinter as ctk
from typing import Optional, Callable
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
from models.account import UserAccount
from core.account_manager import AccountManager
from api.auth_service import AuthService
from api.owner_service import VillaOwnerService


class AccountsView(ctk.CTkFrame):
    """
    Giao diện Quản lý Đa Tài Khoản (Multi-Account Manager).
    Hỗ trợ thêm nhiều tài khoản, ghi chú (Note), lưu trữ cache token riêng, đăng nhập hàng loạt và chọn tài khoản chính.
    """

    def __init__(
        self,
        master,
        account_manager: AccountManager,
        auth_service: AuthService,
        owner_service: VillaOwnerService,
        on_active_account_changed: Optional[Callable[[UserAccount], None]] = None,
        on_log=None,
        **kwargs
    ):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.account_manager = account_manager
        self.auth_service = auth_service
        self.owner_service = owner_service
        self.on_active_account_changed = on_active_account_changed
        self.on_log = on_log

        self._build_ui()

    def _build_ui(self):
        # 1. Header Bar của Tab Tài khoản
        top_bar = ctk.CTkFrame(self, fg_color=COLOR_CARD_BG, corner_radius=12, height=60, border_width=1, border_color=COLOR_CARD_BORDER)
        top_bar.pack(fill="x", padx=16, pady=(16, 10))
        top_bar.pack_propagate(False)

        title_box = ctk.CTkFrame(top_bar, fg_color="transparent")
        title_box.pack(side="left", padx=16)

        ctk.CTkLabel(title_box, text="👤", font=(FONT_FAMILY, 20), text_color=COLOR_PRIMARY_BLUE).pack(side="left", padx=(0, 8))
        lbl_col = ctk.CTkFrame(title_box, fg_color="transparent")
        lbl_col.pack(side="left")
        ctk.CTkLabel(lbl_col, text="Quản Lý Đa Tài Khoản (Multi-Account)", font=(FONT_FAMILY, 15, "bold"), text_color=COLOR_TEXT_MAIN).pack(anchor="w")
        ctk.CTkLabel(lbl_col, text="Thêm, ghi chú và quản lý phiên đăng nhập cho nhiều tài khoản đặt phòng", font=(FONT_FAMILY, 11), text_color=COLOR_TEXT_MUTED).pack(anchor="w")

        # Nút thao tác bên phải
        action_box = ctk.CTkFrame(top_bar, fg_color="transparent")
        action_box.pack(side="right", padx=16)

        ctk.CTkButton(
            action_box,
            text="➕ Thêm tài khoản",
            font=(FONT_FAMILY, 10, "bold"),
            fg_color=COLOR_PRIMARY_BLUE,
            hover_color=COLOR_PRIMARY_BLUE_HOVER,
            height=30,
            corner_radius=6,
            command=self._show_add_account_dialog
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            action_box,
            text="📁 Nạp từ File TXT",
            font=(FONT_FAMILY, 10),
            fg_color="#1e293b",
            hover_color="#334155",
            text_color="#38bdf8",
            border_width=1,
            border_color="#334155",
            height=30,
            corner_radius=6,
            command=self._import_from_txt
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            action_box,
            text="⚡ Đăng nhập tất cả",
            font=(FONT_FAMILY, 10, "bold"),
            fg_color="#064e3b",
            hover_color="#065f46",
            text_color="#34d399",
            border_width=1,
            border_color="#059669",
            height=30,
            corner_radius=6,
            command=self._login_all_accounts
        ).pack(side="left", padx=3)

        # 2. Thống kê nhanh (Stats Cards)
        stats_bar = ctk.CTkFrame(self, fg_color="transparent")
        stats_bar.pack(fill="x", padx=16, pady=(0, 10))

        self.card_total = self._create_stat_card(stats_bar, "👥 Tổng tài khoản", "0", "#3b82f6")
        self.card_logged = self._create_stat_card(stats_bar, "🟢 Đã đăng nhập", "0", "#10b981")
        self.card_active = self._create_stat_card(stats_bar, "⭐ Tài khoản đang dùng", "Chưa chọn", "#8b5cf6")

        # 3. Bảng danh sách tài khoản chuẩn Table Container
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

        # Tiêu đề bảng (Header Bar)
        table_header = ctk.CTkFrame(self.table_box, fg_color=("#f8fafc", "#1e293b"), height=38, corner_radius=0)
        table_header.pack(fill="x")
        table_header.pack_propagate(False)

        # Cấu hình cột Header
        self._configure_grid_columns(table_header, is_header=True)

        ctk.CTkLabel(table_header, text="Kích hoạt", font=(FONT_FAMILY, 10, "bold"), text_color=COLOR_TEXT_MAIN, anchor="center").grid(row=0, column=0, padx=6, sticky="ew")
        ctk.CTkLabel(table_header, text="Tài khoản / Email", font=(FONT_FAMILY, 10, "bold"), text_color=COLOR_TEXT_MAIN, anchor="w").grid(row=0, column=1, padx=12, sticky="ew")
        ctk.CTkLabel(table_header, text="📝 Ghi chú / Note", font=(FONT_FAMILY, 10, "bold"), text_color=COLOR_TEXT_MAIN, anchor="w").grid(row=0, column=2, padx=10, sticky="ew")
        ctk.CTkLabel(table_header, text="Trạng thái", font=(FONT_FAMILY, 10, "bold"), text_color=COLOR_TEXT_MAIN, anchor="center").grid(row=0, column=3, padx=6, sticky="ew")
        ctk.CTkLabel(table_header, text="VillaOwnerId", font=(FONT_FAMILY, 10, "bold"), text_color=COLOR_TEXT_MUTED, anchor="w").grid(row=0, column=4, padx=10, sticky="ew")
        ctk.CTkLabel(table_header, text="Hành động", font=(FONT_FAMILY, 10, "bold"), text_color=COLOR_TEXT_MAIN, anchor="center").grid(row=0, column=5, padx=6, sticky="ew")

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
        container.grid_columnconfigure(0, weight=0, minsize=110)  # Kích hoạt
        container.grid_columnconfigure(1, weight=3, minsize=200)  # Username
        container.grid_columnconfigure(2, weight=2, minsize=130)  # Ghi chú
        container.grid_columnconfigure(3, weight=0, minsize=130)  # Trạng thái
        container.grid_columnconfigure(4, weight=2, minsize=130)  # VillaOwnerId
        container.grid_columnconfigure(5, weight=0, minsize=140)  # Hành động
        if is_header:
            container.grid_columnconfigure(6, weight=0, minsize=14)  # Bù trừ Scrollbar

    def _create_stat_card(self, parent, title: str, val: str, color: str) -> ctk.CTkLabel:
        card = ctk.CTkFrame(parent, fg_color=COLOR_CARD_BG, corner_radius=10, height=54, border_width=1, border_color=COLOR_CARD_BORDER)
        card.pack(side="left", fill="x", expand=True, padx=4)
        card.pack_propagate(False)

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=12, pady=6)

        ctk.CTkLabel(inner, text=title, font=(FONT_FAMILY, 10), text_color=COLOR_TEXT_MUTED).pack(anchor="w")
        val_lbl = ctk.CTkLabel(inner, text=val, font=(FONT_FAMILY, 13, "bold"), text_color=color)
        val_lbl.pack(anchor="w")
        return val_lbl

    def refresh_list(self):
        """Làm mới danh sách hiển thị tài khoản trên Main UI Thread an toàn."""
        if threading.current_thread() is not threading.main_thread():
            self.after(0, self.refresh_list)
            return

        # Dọn dẹp an toàn các widget cũ
        for w in list(self.scroll_table.winfo_children()):
            try:
                if w.winfo_exists():
                    w.destroy()
            except Exception:
                pass

        accounts = self.account_manager.accounts

        total_cnt = len(accounts)
        logged_cnt = sum(1 for a in accounts if a.status == "Đã đăng nhập")
        active_acc = self.account_manager.get_active_account()

        self.card_total.configure(text=str(total_cnt))
        self.card_logged.configure(text=f"{logged_cnt}/{total_cnt}")
        
        active_name = "Chưa chọn"
        if active_acc:
            active_name = active_acc.note or active_acc.display_name or active_acc.username
        self.card_active.configure(text=active_name)

        if not accounts:
            ctk.CTkLabel(
                self.scroll_table,
                text="Chưa có tài khoản nào được thêm.\nBấm nút '➕ Thêm tài khoản' hoặc '📁 Nạp từ File TXT' để bắt đầu quản lý.",
                font=(FONT_FAMILY, 12),
                text_color=COLOR_TEXT_MUTED,
                justify="center"
            ).pack(expand=True, pady=40)
            return

        for idx, acc in enumerate(accounts):
            row_bg = ("#eff6ff", "#1e293b") if acc.is_active else (("#ffffff", "#0f172a") if idx % 2 == 0 else ("#f8fafc", "#131d31"))

            row = ctk.CTkFrame(
                self.scroll_table,
                fg_color=row_bg,
                height=44,
                corner_radius=0
            )
            row.pack(fill="x")
            row.pack_propagate(False)

            self._configure_grid_columns(row, is_header=False)

            # 1. Kích hoạt
            f_act = ctk.CTkFrame(row, fg_color="transparent")
            f_act.grid(row=0, column=0, padx=6, sticky="nsew")

            if acc.is_active:
                ctk.CTkButton(
                    f_act,
                    text="★ Đang dùng",
                    font=(FONT_FAMILY, 10, "bold"),
                    fg_color=COLOR_PRIMARY_BLUE,
                    hover=False,
                    text_color="#ffffff",
                    height=26,
                    width=88,
                    corner_radius=13
                ).pack(expand=True)
            else:
                ctk.CTkButton(
                    f_act,
                    text="Chọn dùng",
                    font=(FONT_FAMILY, 10),
                    fg_color=("#ffffff", "#1e293b"),
                    hover_color=("#eff6ff", "#334155"),
                    text_color=COLOR_TEXT_MAIN,
                    border_width=1,
                    border_color=("#e2e8f0", "#475569"),
                    height=26,
                    width=80,
                    corner_radius=13,
                    command=lambda u=acc.username: self._set_active_account(u)
                ).pack(expand=True)

            # 2. Username
            ctk.CTkLabel(
                row,
                text=acc.username,
                font=(FONT_FAMILY, 11, "bold" if acc.is_active else "normal"),
                text_color=COLOR_PRIMARY_BLUE if acc.is_active else COLOR_TEXT_MAIN,
                anchor="w"
            ).grid(row=0, column=1, padx=12, sticky="ew")

            # 3. Ghi chú / Note (hiển thị note nếu có, hoặc display_name)
            note_text = acc.note or (acc.display_name if acc.display_name != acc.username else "—")
            ctk.CTkLabel(
                row,
                text=note_text,
                font=(FONT_FAMILY, 10),
                text_color=COLOR_PRIMARY_BLUE if acc.note else COLOR_TEXT_MUTED,
                anchor="w"
            ).grid(row=0, column=2, padx=10, sticky="ew")

            # 4. Trạng thái
            f_st = ctk.CTkFrame(row, fg_color="transparent")
            f_st.grid(row=0, column=3, padx=6, sticky="nsew")

            if acc.status == "Đã đăng nhập":
                ctk.CTkButton(f_st, text="● ĐÃ ĐĂNG NHẬP", font=(FONT_FAMILY, 8, "bold"), fg_color=("#dcfce7", "#064e3b"), hover=False, text_color=("#15803d", "#4ade80"), border_width=1, border_color=("#bbf7d0", "#059669"), height=22, width=115, corner_radius=11).pack(expand=True)
            elif "Lỗi" in acc.status:
                ctk.CTkButton(f_st, text="● LỖI", font=(FONT_FAMILY, 8, "bold"), fg_color=("#fee2e2", "#450a0a"), hover=False, text_color=("#b91c1c", "#f87171"), border_width=1, border_color=("#fecaca", "#991b1b"), height=22, width=75, corner_radius=11).pack(expand=True)
            elif "Đang đăng nhập" in acc.status:
                ctk.CTkButton(f_st, text="⌛ ĐANG ĐĂNG NHẬP", font=(FONT_FAMILY, 8, "bold"), fg_color=("#fef9c3", "#713f12"), hover=False, text_color=("#a16207", "#facc15"), border_width=1, border_color=("#fde047", "#854d0e"), height=22, width=120, corner_radius=11).pack(expand=True)
            else:
                ctk.CTkButton(f_st, text="○ CHƯA ĐĂNG NHẬP", font=(FONT_FAMILY, 8), fg_color=("#f1f5f9", "#1e293b"), hover=False, text_color=COLOR_TEXT_MUTED, border_width=1, border_color=("#e2e8f0", "#334155"), height=22, width=120, corner_radius=11).pack(expand=True)

            # 5. VillaOwnerId
            owner_text = acc.villa_owner_id or "Chưa nhận diện"
            if len(owner_text) > 18:
                owner_text = f"{owner_text[:14]}..."
            ctk.CTkLabel(
                row,
                text=owner_text,
                font=(FONT_MONO, 10),
                text_color=COLOR_TEXT_MUTED,
                anchor="w"
            ).grid(row=0, column=4, padx=10, sticky="ew")

            # 6. Nút Thao tác (Đăng nhập / Sửa / Xóa)
            f_actions = ctk.CTkFrame(row, fg_color="transparent")
            f_actions.grid(row=0, column=5, padx=6, sticky="nsew")

            act_inner = ctk.CTkFrame(f_actions, fg_color="transparent")
            act_inner.pack(expand=True)

            ctk.CTkButton(
                act_inner,
                text="🔑 Login",
                font=(FONT_FAMILY, 10, "bold"),
                fg_color=("#eff6ff", "#1e3a8a"),
                hover_color=("#dbeafe", "#1e40af"),
                text_color=("#2563eb", "#60a5fa"),
                border_width=1,
                border_color=("#bfdbfe", "#2563eb"),
                height=26,
                width=58,
                corner_radius=6,
                command=lambda a=acc: self._login_single_account(a)
            ).pack(side="left", padx=2)

            ctk.CTkButton(
                act_inner,
                text="✏",
                font=("Segoe UI Emoji", 10),
                fg_color=("#f8fafc", "#1e293b"),
                hover_color=("#e2e8f0", "#334155"),
                text_color=COLOR_TEXT_MAIN,
                border_width=1,
                border_color=COLOR_INPUT_BORDER,
                height=26,
                width=26,
                corner_radius=6,
                command=lambda a=acc: self._show_edit_account_dialog(a)
            ).pack(side="left", padx=2)

            ctk.CTkButton(
                act_inner,
                text="🗑",
                font=("Segoe UI Emoji", 10),
                fg_color=("#fef2f2", "#450a0a"),
                hover_color=("#fee2e2", "#7f1d1d"),
                text_color=("#dc2626", "#fca5a5"),
                border_width=1,
                border_color=("#fecaca", "#991b1b"),
                height=26,
                width=26,
                corner_radius=6,
                command=lambda u=acc.username: self._remove_account(u)
            ).pack(side="left", padx=2)

            # Đường kẻ mờ ngăn cách từng dòng chuẩn Data Table
            divider = ctk.CTkFrame(self.scroll_table, fg_color=("#f1f5f9", "#1e293b"), height=1)
            divider.pack(fill="x")

    def _set_active_account(self, username: str):
        target = self.account_manager.set_active_account(username)
        self.refresh_list()
        if target and self.on_active_account_changed:
            self.on_active_account_changed(target)

    def _login_single_account(self, acc: UserAccount):
        acc.status = "Đang đăng nhập..."
        self.refresh_list()

        def _th():
            if self.on_log:
                self.on_log(f"[AccountManager] Đang đăng nhập tài khoản {acc.username}...", "INFO")
            ok = self.account_manager.login_account(acc, self.auth_service, self.owner_service)
            
            def _on_finish():
                self.refresh_list()
                if ok:
                    if self.on_log:
                        self.on_log(f"[AccountManager] Tài khoản {acc.username} đăng nhập thành công!", "SUCCESS")
                    if acc.is_active and self.on_active_account_changed:
                        self.on_active_account_changed(acc)
                    messagebox.showinfo("Thành công", f"Đăng nhập tài khoản '{acc.username}' thành công!")
                else:
                    if self.on_log:
                        self.on_log(f"[AccountManager] Đăng nhập '{acc.username}' thất bại: {acc.status}", "ERROR")
                    messagebox.showerror("Thất bại", f"Đăng nhập tài khoản '{acc.username}' thất bại:\n{acc.status}")

            self.after(0, _on_finish)

        threading.Thread(target=_th, daemon=True).start()

    def _login_all_accounts(self):
        accounts = self.account_manager.accounts
        if not accounts:
            messagebox.showwarning("Cảnh báo", "Chưa có tài khoản nào trong danh sách!")
            return

        def _th():
            success_cnt = 0
            for a in accounts:
                if a.username and a.password:
                    if self.on_log:
                        self.on_log(f"[MultiAccount] Đang đăng nhập {a.username}...", "INFO")
                    ok = self.account_manager.login_account(a, self.auth_service, self.owner_service)
                    if ok:
                        success_cnt += 1
            
            def _on_finish():
                self.refresh_list()
                active_acc = self.account_manager.get_active_account()
                if active_acc and self.on_active_account_changed:
                    self.on_active_account_changed(active_acc)
                messagebox.showinfo("Hoàn tất", f"Đã đăng nhập thành công {success_cnt}/{len(accounts)} tài khoản!")

            self.after(0, _on_finish)

        threading.Thread(target=_th, daemon=True).start()

    def _show_add_account_dialog(self):
        d = ctk.CTkToplevel(self)
        d.title("Thêm tài khoản mới")
        d.geometry("420x420")
        d.resizable(False, False)
        d.grab_set()

        ctk.CTkLabel(d, text="👤 Thêm tài khoản mới", font=(FONT_FAMILY, 14, "bold"), text_color=COLOR_TEXT_MAIN).pack(pady=(16, 8))

        f_u = ctk.CTkFrame(d, fg_color="transparent")
        f_u.pack(fill="x", padx=24, pady=3)
        ctk.CTkLabel(f_u, text="Tên đăng nhập / Email:", font=(FONT_FAMILY, 11, "bold")).pack(anchor="w")
        in_u = ctk.CTkEntry(f_u, height=32, corner_radius=6)
        in_u.pack(fill="x")

        f_p = ctk.CTkFrame(d, fg_color="transparent")
        f_p.pack(fill="x", padx=24, pady=3)
        ctk.CTkLabel(f_p, text="Mật khẩu:", font=(FONT_FAMILY, 11, "bold")).pack(anchor="w")
        in_p = ctk.CTkEntry(f_p, height=32, show="•", corner_radius=6)
        in_p.pack(fill="x")

        f_note = ctk.CTkFrame(d, fg_color="transparent")
        f_note.pack(fill="x", padx=24, pady=3)
        ctk.CTkLabel(f_note, text="📝 Ghi chú / Note (Ví dụ: Nick chính, VIP 1, SĐT...):", font=(FONT_FAMILY, 11)).pack(anchor="w")
        in_note = ctk.CTkEntry(f_note, height=32, corner_radius=6)
        in_note.pack(fill="x")

        f_d = ctk.CTkFrame(d, fg_color="transparent")
        f_d.pack(fill="x", padx=24, pady=3)
        ctk.CTkLabel(f_d, text="Tên hiển thị (Tùy chọn):", font=(FONT_FAMILY, 11)).pack(anchor="w")
        in_d = ctk.CTkEntry(f_d, height=32, corner_radius=6)
        in_d.pack(fill="x")

        def _save():
            u = in_u.get().strip()
            p = in_p.get().strip()
            note = in_note.get().strip()
            disp = in_d.get().strip()
            if not u or not p:
                messagebox.showwarning("Cảnh báo", "Vui lòng nhập đầy đủ Username và Mật khẩu!")
                return
            self.account_manager.add_account(username=u, password=p, display_name=disp, note=note)
            self.refresh_list()
            d.destroy()
            messagebox.showinfo("Thành công", f"Đã lưu tài khoản '{u}' thành công!")

        ctk.CTkButton(
            d,
            text="✔ Lưu tài khoản",
            font=(FONT_FAMILY, 12, "bold"),
            fg_color=COLOR_PRIMARY_BLUE,
            hover_color=COLOR_PRIMARY_BLUE_HOVER,
            height=36,
            corner_radius=8,
            command=_save
        ).pack(fill="x", padx=24, pady=(16, 0))

    def _show_edit_account_dialog(self, acc: UserAccount):
        d = ctk.CTkToplevel(self)
        d.title(f"Sửa tài khoản: {acc.username}")
        d.geometry("420x460")
        d.resizable(False, False)
        d.grab_set()

        ctk.CTkLabel(d, text=f"✏ Cập nhật thông tin tài khoản", font=(FONT_FAMILY, 14, "bold"), text_color=COLOR_TEXT_MAIN).pack(pady=(16, 8))

        f_u = ctk.CTkFrame(d, fg_color="transparent")
        f_u.pack(fill="x", padx=24, pady=3)
        ctk.CTkLabel(f_u, text="Tên đăng nhập / Email:", font=(FONT_FAMILY, 11, "bold")).pack(anchor="w")
        in_u = ctk.CTkEntry(f_u, height=32, corner_radius=6)
        in_u.insert(0, acc.username)
        in_u.configure(state="readonly")
        in_u.pack(fill="x")

        f_p = ctk.CTkFrame(d, fg_color="transparent")
        f_p.pack(fill="x", padx=24, pady=3)
        ctk.CTkLabel(f_p, text="Mật khẩu:", font=(FONT_FAMILY, 11, "bold")).pack(anchor="w")
        in_p = ctk.CTkEntry(f_p, height=32, show="•", corner_radius=6)
        in_p.insert(0, acc.password)
        in_p.pack(fill="x")

        f_note = ctk.CTkFrame(d, fg_color="transparent")
        f_note.pack(fill="x", padx=24, pady=3)
        ctk.CTkLabel(f_note, text="📝 Ghi chú / Note:", font=(FONT_FAMILY, 11, "bold")).pack(anchor="w")
        in_note = ctk.CTkEntry(f_note, height=32, corner_radius=6)
        in_note.insert(0, acc.note)
        in_note.pack(fill="x")

        f_d = ctk.CTkFrame(d, fg_color="transparent")
        f_d.pack(fill="x", padx=24, pady=3)
        ctk.CTkLabel(f_d, text="Tên hiển thị:", font=(FONT_FAMILY, 11)).pack(anchor="w")
        in_d = ctk.CTkEntry(f_d, height=32, corner_radius=6)
        in_d.insert(0, acc.display_name or "")
        in_d.pack(fill="x")

        f_v = ctk.CTkFrame(d, fg_color="transparent")
        f_v.pack(fill="x", padx=24, pady=3)
        ctk.CTkLabel(f_v, text="VillaOwnerId (Tùy chọn):", font=(FONT_FAMILY, 11)).pack(anchor="w")
        in_v = ctk.CTkEntry(f_v, height=32, corner_radius=6)
        in_v.insert(0, acc.villa_owner_id or "")
        in_v.pack(fill="x")

        def _save():
            p = in_p.get().strip()
            note = in_note.get().strip()
            disp = in_d.get().strip()
            v_id = in_v.get().strip()
            if not p:
                messagebox.showwarning("Cảnh báo", "Mật khẩu không được để trống!")
                return
            acc.password = p
            acc.note = note
            acc.display_name = disp or acc.username
            acc.villa_owner_id = v_id
            self.account_manager.save_accounts()
            self.refresh_list()
            d.destroy()
            messagebox.showinfo("Thành công", f"Đã cập nhật thông tin tài khoản '{acc.username}' thành công!")

        ctk.CTkButton(
            d,
            text="✔ Lưu thay đổi",
            font=(FONT_FAMILY, 12, "bold"),
            fg_color=COLOR_PRIMARY_BLUE,
            hover_color=COLOR_PRIMARY_BLUE_HOVER,
            height=36,
            corner_radius=8,
            command=_save
        ).pack(fill="x", padx=24, pady=(16, 0))

    def _import_from_txt(self):
        file_path = filedialog.askopenfilename(filetypes=[("Text Files", "*.txt")])
        if file_path:
            try:
                count = 0
                with open(file_path, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line and "|" in line:
                            parts = line.split("|")
                            u = parts[0].strip()
                            p = parts[1].strip() if len(parts) > 1 else ""
                            note = parts[2].strip() if len(parts) > 2 else ""
                            disp = parts[3].strip() if len(parts) > 3 else (note or u)
                            v_id = parts[4].strip() if len(parts) > 4 else ""
                            if u:
                                self.account_manager.add_account(username=u, password=p, display_name=disp, note=note, villa_owner_id=v_id)
                                count += 1
                self.refresh_list()
                messagebox.showinfo("Thành công", f"Đã nạp {count} tài khoản từ file '{file_path}' thành công!")
            except Exception as e:
                messagebox.showerror("Lỗi", f"Không thể đọc file: {e}")

    def _remove_account(self, username: str):
        if messagebox.askyesno("Xác nhận", f"Bạn có chắc chắn muốn xóa tài khoản '{username}' khỏi danh sách?"):
            self.account_manager.remove_account(username)
            self.refresh_list()
