import tkinter as tk
import customtkinter as ctk
from typing import Optional, Callable
from ui.theme import (
    COLOR_INPUT_BG,
    COLOR_INPUT_BORDER,
    COLOR_TEXT_MAIN,
    COLOR_TEXT_MUTED,
    COLOR_INPUT_FOCUS,
    FONT_FAMILY
)


class IconInput(ctk.CTkFrame):
    """Khung ô nhập liệu Sleek Dark & Slate Pro có icon đại diện phía trước và viền chuẩn hiện đại."""

    def __init__(
        self,
        master,
        icon: str = "",
        placeholder: str = "",
        default_value: str = "",
        is_password: bool = False,
        width: int = 10,
        height: int = 34,
        suffix_btn_text: Optional[str] = None,
        suffix_btn_cmd: Optional[Callable] = None,
        on_change: Optional[Callable[[str], None]] = None,
        **kwargs
    ):
        super().__init__(
            master,
            fg_color=COLOR_INPUT_BG,
            border_color=COLOR_INPUT_BORDER,
            border_width=1,
            corner_radius=8,
            width=width,
            height=height,
            **kwargs
        )
        self.pack_propagate(False)

        self.placeholder = placeholder
        self.is_password = is_password
        self.is_hidden = is_password
        self.has_placeholder = False

        # 1. Icon phía trước
        if icon:
            self.lbl_icon = ctk.CTkLabel(
                self,
                text=icon,
                font=(FONT_FAMILY, 11),
                text_color=COLOR_TEXT_MUTED,
                width=20,
                height=24
            )
            self.lbl_icon.pack(side="left", padx=(8, 2), pady=2)

        # 2. Nút đuôi (Mật khẩu / Copy / Browse) - Pack side right trước
        if is_password:
            self.btn_eye = ctk.CTkButton(
                self,
                text="👁",
                width=26,
                height=24,
                fg_color="transparent",
                hover_color="#1e293b",
                text_color=COLOR_TEXT_MUTED,
                font=(FONT_FAMILY, 11),
                command=self._toggle_password
            )
            self.btn_eye.pack(side="right", padx=(0, 4), pady=2)
        elif suffix_btn_text and suffix_btn_cmd:
            self.btn_suffix = ctk.CTkButton(
                self,
                text=suffix_btn_text,
                width=26,
                height=24,
                fg_color="transparent",
                hover_color="#1e293b",
                text_color="#38bdf8",
                font=(FONT_FAMILY, 10, "bold"),
                command=suffix_btn_cmd
            )
            self.btn_suffix.pack(side="right", padx=(0, 4), pady=2)

        # 3. Ô nhập liệu chính (tk.Entry nằm gọn trong frame, căn giữa chuẩn)
        entry_bg = self._apply_appearance_mode(COLOR_INPUT_BG)
        entry_fg = self._apply_appearance_mode(COLOR_TEXT_MAIN)
        self.entry = tk.Entry(
            self,
            font=(FONT_FAMILY, 10),
            bg=entry_bg,
            fg=entry_fg,
            relief="flat",
            bd=0,
            highlightthickness=0,
            insertbackground=entry_fg
        )
        if is_password:
            self.entry.configure(show="•")

        self.entry.pack(side="left", fill="x", expand=True, padx=(4, 6), pady=(5, 5))

        if default_value:
            self.entry.insert(0, default_value)
        elif placeholder:
            self._show_placeholder()

        self.on_change = on_change

        self.entry.bind("<FocusIn>", self._on_focus_in)
        self.entry.bind("<FocusOut>", self._on_focus_out)
        if on_change:
            self.entry.bind("<KeyRelease>", lambda e: self.on_change(self.get()))

    def _show_placeholder(self):
        if not self.entry.get() and self.placeholder:
            self.has_placeholder = True
            if self.is_password:
                self.entry.configure(show="")
            self.entry.insert(0, self.placeholder)
            fg_color = self._apply_appearance_mode(COLOR_TEXT_MUTED)
            self.entry.configure(fg=fg_color)

    def _on_focus_in(self, event=None):
        self.configure(border_color=COLOR_INPUT_FOCUS)
        if self.has_placeholder:
            self.has_placeholder = False
            self.entry.delete(0, "end")
            fg_color = self._apply_appearance_mode(COLOR_TEXT_MAIN)
            self.entry.configure(fg=fg_color)
            if self.is_password and self.is_hidden:
                self.entry.configure(show="•")

    def _on_focus_out(self, event=None):
        self.configure(border_color=COLOR_INPUT_BORDER)
        if not self.entry.get():
            self._show_placeholder()
        if hasattr(self, 'on_change') and self.on_change:
            self.on_change(self.get())

    def _toggle_password(self):
        if self.has_placeholder:
            return
        if self.is_hidden:
            self.entry.configure(show="")
            self.is_hidden = False
        else:
            self.entry.configure(show="•")
            self.is_hidden = True

    def get(self) -> str:
        if self.has_placeholder:
            return ""
        return self.entry.get().strip()

    def set(self, text: str, text_color: Optional[str] = None):
        orig_state = self.entry.cget("state")
        if orig_state != "normal":
            self.entry.configure(state="normal")
        self.has_placeholder = False
        self.entry.delete(0, "end")
        self.entry.insert(0, text)
        fg_col = text_color if text_color else self._apply_appearance_mode(COLOR_TEXT_MAIN)
        self.entry.configure(fg=fg_col)
        if self.is_password and self.is_hidden:
            self.entry.configure(show="•")
        if orig_state != "normal":
            self.entry.configure(state=orig_state)

    def insert(self, index, string: str):
        self.entry.insert(index, string)

    def delete(self, first, last=None):
        self.entry.delete(first, last)

    def bind(self, sequence=None, func=None, add=None):
        return self.entry.bind(sequence, func, add)


class NumberStepper(ctk.CTkFrame):
    """Bộ điều khiển tăng giảm số lượng (Spinbox / Stepper) có icon, viền sắc nét 100%."""

    def __init__(
        self,
        master,
        icon: str = "",
        min_val: int = 0,
        max_val: int = 99,
        default_val: int = 1,
        width: int = 86,
        height: int = 34,
        on_change: Optional[Callable[[int], None]] = None,
        **kwargs
    ):
        super().__init__(
            master,
            fg_color=COLOR_INPUT_BG,
            border_color=COLOR_INPUT_BORDER,
            border_width=1,
            corner_radius=8,
            width=width,
            height=height,
            **kwargs
        )
        self.pack_propagate(False)

        self.min_val = min_val
        self.max_val = max_val
        self.val = default_val
        self.on_change = on_change

        # Icon phía trước
        if icon:
            ctk.CTkLabel(
                self,
                text=icon,
                font=(FONT_FAMILY, 11),
                text_color=COLOR_TEXT_MUTED,
                width=16,
                height=22
            ).pack(side="left", padx=(6, 1), pady=(4, 4))

        # Nút mũi tên tăng giảm bên phải
        btn_box = ctk.CTkFrame(self, fg_color="transparent", width=18, height=24)
        btn_box.pack(side="right", padx=(0, 4), pady=(3, 3))
        btn_box.pack_propagate(False)

        ctk.CTkButton(
            btn_box,
            text="▲",
            width=16,
            height=10,
            font=("Arial", 6),
            fg_color="transparent",
            hover_color="#1e293b",
            text_color=COLOR_TEXT_MUTED,
            command=self._inc
        ).pack(side="top")

        ctk.CTkButton(
            btn_box,
            text="▼",
            width=16,
            height=10,
            font=("Arial", 6),
            fg_color="transparent",
            hover_color="#1e293b",
            text_color=COLOR_TEXT_MUTED,
            command=self._dec
        ).pack(side="bottom")

        # Nhãn hiển thị số lượng ở giữa
        self.lbl_value = ctk.CTkLabel(
            self,
            text=str(self.val),
            font=(FONT_FAMILY, 11, "bold"),
            text_color=COLOR_TEXT_MAIN,
            height=22
        )
        self.lbl_value.pack(side="left", fill="x", expand=True, pady=(4, 4))

    def _inc(self):
        if self.val < self.max_val:
            self.val += 1
            self.lbl_value.configure(text=str(self.val))
            if self.on_change:
                self.on_change(self.val)

    def _dec(self):
        if self.val > self.min_val:
            self.val -= 1
            self.lbl_value.configure(text=str(self.val))
            if self.on_change:
                self.on_change(self.val)

    def get(self) -> int:
        return self.val

    def set(self, val: int):
        self.val = max(self.min_val, min(self.max_val, val))
        self.lbl_value.configure(text=str(self.val))
        if self.on_change:
            self.on_change(self.val)
