import tkinter.font as tkfont

APPEARANCE_MODE = "Light"

# =========================================================================
# COLOR PALETTE (Chủ đề Slate & Sapphire Blue cao cấp)
# =========================================================================
COLOR_APP_BG = ("#f8fafc", "#090d16")
COLOR_SIDEBAR_BG = ("#ffffff", "#0f172a")
COLOR_SIDEBAR_BORDER = ("#e2e8f0", "#1e293b")

COLOR_NAVBAR_BG = ("#ffffff", "#0f172a")
COLOR_NAVBAR_BORDER = ("#e2e8f0", "#1e293b")

COLOR_CARD_BG = ("#ffffff", "#111827")
COLOR_CARD_BORDER = ("#e2e8f0", "#1f2937")

COLOR_INPUT_BG = ("#ffffff", "#090d16")
COLOR_INPUT_BORDER = ("#cbd5e1", "#334155")
COLOR_INPUT_FOCUS = ("#2563eb", "#3b82f6")

COLOR_TEXT_MAIN = ("#0f172a", "#f8fafc")
COLOR_TEXT_MUTED = ("#475569", "#94a3b8")
COLOR_TEXT_LIGHT = ("#64748b", "#64748b")

# Accent Colors
COLOR_PRIMARY_BLUE = ("#2563eb", "#3b82f6")
COLOR_PRIMARY_BLUE_HOVER = ("#1d4ed8", "#2563eb")

COLOR_SOFT_BLUE = ("#eff6ff", "#1e293b")
COLOR_SOFT_BLUE_BORDER = ("#bfdbfe", "#3b82f6")
COLOR_SOFT_BLUE_TEXT = ("#1d4ed8", "#60a5fa")

COLOR_GREEN_START = ("#16a34a", "#22c55e")
COLOR_GREEN_HOVER = ("#15803d", "#16a34a")

COLOR_RED_STOP = ("#dc2626", "#ef4444")
COLOR_RED_HOVER = ("#b91c1c", "#dc2626")
COLOR_PURPLE = ("#7c3aed", "#a855f7")

# Terminal Console Colors
COLOR_TERMINAL_BG = ("#090d16", "#090d16")
COLOR_TERMINAL_TEXT = ("#f8fafc", "#f8fafc")

COLOR_TAG_INFO = "#0284c7"
COLOR_TAG_WARN = "#d97706"
COLOR_TAG_ERROR = "#dc2626"
COLOR_TAG_SUCCESS = "#16a34a"


def _detect_best_fonts():
    """Tự động phát hiện bộ font Segoe UI và Consolas chuẩn sắc nét nhất trên Windows."""
    try:
        available = set(tkfont.families())
        font_family = "Segoe UI" if "Segoe UI" in available else "Arial"
        font_display = "Segoe UI" if "Segoe UI" in available else font_family
        font_mono = "Consolas" if "Consolas" in available else "Courier New"
        return font_family, font_display, font_mono
    except Exception:
        return "Segoe UI", "Segoe UI", "Consolas"


FONT_FAMILY, FONT_DISPLAY, FONT_MONO = _detect_best_fonts()

# =========================================================================
# TYPOGRAPHY SCALING TOKENS (Quy chuẩn kích thước và độ đậm font đồng nhất)
# =========================================================================
FONT_HERO = (FONT_FAMILY, 15, "bold")
FONT_TITLE = (FONT_FAMILY, 13, "bold")
FONT_CARD_HEAD = (FONT_FAMILY, 12, "bold")
FONT_SECTION = (FONT_FAMILY, 11, "bold")
FONT_BODY = (FONT_FAMILY, 10, "normal")
FONT_BODY_BOLD = (FONT_FAMILY, 10, "bold")
FONT_SMALL = (FONT_FAMILY, 9, "normal")
FONT_SMALL_BOLD = (FONT_FAMILY, 9, "bold")
FONT_BADGE = (FONT_FAMILY, 9, "bold")
FONT_CODE = (FONT_MONO, 10, "normal")
FONT_CODE_BOLD = (FONT_MONO, 10, "bold")
