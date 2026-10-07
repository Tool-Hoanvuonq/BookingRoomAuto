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
    Terminal hiển thị nhật ký hoạt động thời gian thực chuẩn phong cách Màn hình máy tính / Developer Console.
    Tag status phân loại màu rực rỡ (INFO, WARN, ERROR, SUCCESS, EVENT, BOOKING).
    """

    def __init__(self, master, height: int = 340, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)

        self.log_queue: queue.Queue = queue.Queue()
        self.auto_scroll: bool = True

        # Hộp chứa Textbox phong cách màn hình máy tính Console
        self.textbox = ctk.CTkTextbox(
            self,
            height=height,
            font=(FONT_MONO, 11),
            fg_color="#090d16",
            text_color="#f8fafc",
            corner_radius=8,
            activate_scrollbars=True,
            scrollbar_button_color="#334155",
            scrollbar_button_hover_color="#475569"
        )
        self.textbox.pack(fill="both", expand=True)

        try:
            if hasattr(self.textbox, "_y_scrollbar"):
                self.textbox._y_scrollbar.configure(width=4, corner_radius=2)
        except Exception:
            pass

        # Cấu hình màu sắc thẻ định dạng (Tkinter text tags)
        self._setup_tags()

        # Bắt đầu vòng lặp xử lý hàng đợi
        self.after(50, self._process_log_queue)

    def _setup_tags(self):
        """Định nghĩa style màu cho từng loại tag rõ ràng và nổi bật theo phong cách Terminal hiện đại."""
        txt_widget: tk.Text = self.textbox._textbox
        
        # Thêm khoảng cách đệm (line-height) giữa các dòng log để không bị dính vào nhau
        txt_widget.configure(
            spacing1=4,  # Khoảng cách trên mỗi dòng (pixel)
            spacing2=3,  # Khoảng cách giữa các dòng khi text bị ngắt dòng
            spacing3=4,  # Khoảng cách dưới mỗi dòng (pixel)
            padx=14,     # Đệm lề trong trái/phải
            pady=10      # Đệm lề trong trên/dưới
        )

        txt_widget.tag_config("prompt", foreground="#38bdf8", font=(FONT_MONO, 10, "bold"))
        txt_widget.tag_config("time", foreground="#94a3b8", font=(FONT_MONO, 9))
        
        # Tag badges vuông vắn rõ ràng với nền màu chuẩn và font cân đối
        txt_widget.tag_config("INFO", foreground="#ffffff", background="#0369a1", font=(FONT_MONO, 8, "bold"))
        txt_widget.tag_config("WARN", foreground="#ffffff", background="#b45309", font=(FONT_MONO, 8, "bold"))
        txt_widget.tag_config("ERROR", foreground="#ffffff", background="#b91c1c", font=(FONT_MONO, 8, "bold"))
        txt_widget.tag_config("SUCCESS", foreground="#ffffff", background="#15803d", font=(FONT_MONO, 8, "bold"))
        txt_widget.tag_config("EVENT", foreground="#ffffff", background="#6d28d9", font=(FONT_MONO, 8, "bold"))
        txt_widget.tag_config("BOOKING", foreground="#ffffff", background="#047857", font=(FONT_MONO, 8, "bold"))
        
        # Màu chữ tin nhắn theo mức độ và thụt lề khi chữ quá dài bị xuống dòng
        txt_widget.tag_config("info_msg", foreground="#e2e8f0", font=(FONT_MONO, 10), lmargin1=0, lmargin2=38)
        txt_widget.tag_config("warn_msg", foreground="#fde047", font=(FONT_MONO, 10), lmargin1=0, lmargin2=38)
        txt_widget.tag_config("error_msg", foreground="#fca5a5", font=(FONT_MONO, 10, "bold"), lmargin1=0, lmargin2=38)
        txt_widget.tag_config("success_msg", foreground="#86efac", font=(FONT_MONO, 10, "bold"), lmargin1=0, lmargin2=38)
        txt_widget.tag_config("event_msg", foreground="#d8b4fe", font=(FONT_MONO, 10), lmargin1=0, lmargin2=38)

    def append_log(self, message: str, level: str = "INFO"):
        """Đưa log vào hàng đợi an toàn từ bất kỳ luồng nào."""
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_queue.put((ts, level.upper(), message))

    def _process_log_queue(self):
        """Đọc và vẽ log ra giao diện."""
        txt_widget: tk.Text = self.textbox._textbox

        while not self.log_queue.empty():
            ts, level, msg = self.log_queue.get()

            # 1. Prompt icon & Dấu thời gian: ❯ [12:29:08]
            txt_widget.insert("end", " ❯ ", "prompt")
            txt_widget.insert("end", f"[{ts}] ", "time")

            # 2. Tag status badge (Chuẩn hóa độ rộng 7 ký tự để thẳng hàng tuyệt đối)
            lvl_tag = level if level in ("INFO", "WARN", "ERROR", "SUCCESS", "EVENT", "BOOKING") else "INFO"
            padded_lvl = f" {lvl_tag.center(7)} "
            txt_widget.insert("end", padded_lvl, lvl_tag)

            # 3. Nội dung thông báo
            if lvl_tag == "ERROR" or "lỗi" in msg.lower() or "fail" in msg.lower():
                msg_tag = "error_msg"
            elif lvl_tag == "WARN" or "không tìm thấy" in msg.lower() or "timeout" in msg.lower():
                msg_tag = "warn_msg"
            elif lvl_tag in ("SUCCESS", "BOOKING") or "thành công" in msg.lower():
                msg_tag = "success_msg"
            elif lvl_tag == "EVENT" or "sự kiện" in msg.lower():
                msg_tag = "event_msg"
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
