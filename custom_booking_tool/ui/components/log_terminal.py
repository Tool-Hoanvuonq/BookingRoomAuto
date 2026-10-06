import queue
from datetime import datetime
import customtkinter as ctk
import tkinter as tk
from ui.theme import (
    COLOR_TERMINAL_BG,
    COLOR_TERMINAL_TEXT,
    FONT_MONO
)


class LogTerminal(ctk.CTkFrame):
    """
    Terminal hiển thị nhật ký hoạt động thời gian thực.
    Tag status phân loại rõ ràng (Badge Style: INFO xanh, WARN cam, ERROR đỏ, SUCCESS xanh lá).
    """

    def __init__(self, master, height: int = 180, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)

        self.log_queue: queue.Queue = queue.Queue()
        self.auto_scroll: bool = True

        # Hộp chứa Textbox
        self.textbox = ctk.CTkTextbox(
            self,
            height=height,
            font=(FONT_MONO, 11),
            fg_color=COLOR_TERMINAL_BG,
            text_color=COLOR_TERMINAL_TEXT,
            corner_radius=8,
            activate_scrollbars=True
        )
        self.textbox.pack(fill="both", expand=True)

        # Cấu hình màu sắc thẻ định dạng (Tkinter text tags)
        self._setup_tags()

        # Bắt đầu vòng lặp xử lý hàng đợi
        self.after(50, self._process_log_queue)

    def _setup_tags(self):
        """Định nghĩa style màu cho từng loại tag rõ ràng và nổi bật theo đúng chuẩn ảnh mẫu."""
        txt_widget: tk.Text = self.textbox._textbox
        txt_widget.tag_config("time", foreground="#64748b")
        
        # Tag badges vuông vắn rõ ràng với nền màu đặc trưng (Solid Badges)
        txt_widget.tag_config("INFO", foreground="#ffffff", background="#16a34a", font=(FONT_MONO, 9, "bold"))
        txt_widget.tag_config("WARN", foreground="#ffffff", background="#d97706", font=(FONT_MONO, 9, "bold"))
        txt_widget.tag_config("ERROR", foreground="#ffffff", background="#dc2626", font=(FONT_MONO, 9, "bold"))
        txt_widget.tag_config("SUCCESS", foreground="#ffffff", background="#16a34a", font=(FONT_MONO, 9, "bold"))
        
        # Màu chữ tin nhắn theo mức độ
        txt_widget.tag_config("info_msg", foreground="#1e293b")
        txt_widget.tag_config("warn_msg", foreground="#b45309")
        txt_widget.tag_config("error_msg", foreground="#dc2626")
        txt_widget.tag_config("success_msg", foreground="#15803d", font=(FONT_MONO, 10, "bold"))

    def append_log(self, message: str, level: str = "INFO"):
        """Đưa log vào hàng đợi an toàn từ bất kỳ luồng nào."""
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_queue.put((ts, level.upper(), message))

    def _process_log_queue(self):
        """Đọc và vẽ log ra giao diện."""
        txt_widget: tk.Text = self.textbox._textbox

        while not self.log_queue.empty():
            ts, level, msg = self.log_queue.get()

            # 1. Dấu thời gian: [12:29:08]
            txt_widget.insert("end", f"[{ts}]  ", "time")

            # 2. Tag status badge: INFO / WARN / ERROR / SUCCESS
            lvl_tag = level if level in ("INFO", "WARN", "ERROR", "SUCCESS") else "INFO"
            txt_widget.insert("end", f" {lvl_tag:<7} ", lvl_tag)

            # 3. Nội dung thông báo
            if lvl_tag == "ERROR" or "lỗi" in msg.lower() or "fail" in msg.lower():
                msg_tag = "error_msg"
            elif lvl_tag == "WARN" or "không tìm thấy" in msg.lower():
                msg_tag = "warn_msg"
            elif lvl_tag == "SUCCESS" or "thành công" in msg.lower():
                msg_tag = "success_msg"
            else:
                msg_tag = "info_msg"

            txt_widget.insert("end", f"  {msg}\n", msg_tag)

            if self.auto_scroll:
                txt_widget.see("end")

        self.after(50, self._process_log_queue)

    def clear(self):
        """Xóa toàn bộ nội dung nhật ký."""
        txt_widget: tk.Text = self.textbox._textbox
        txt_widget.delete("1.0", "end")
