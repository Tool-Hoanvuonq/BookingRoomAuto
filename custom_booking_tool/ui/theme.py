import tkinter.font as tkfont

APPEARANCE_MODE = "Dark"

# =========================================================================
# COLOR PALETTE (Chủ đề Dashboard Sleek Dark & Slate Pro Cao Cấp)
# =========================================================================
# Backgrounds & Containers
COLOR_APP_BG = ("#f8fafc", "#0a0f1d")
COLOR_SIDEBAR_BG = ("#ffffff", "#0c1322")
COLOR_SIDEBAR_BORDER = ("#e2e8f0", "#1e293b")

COLOR_NAVBAR_BG = ("#ffffff", "#0e172a")
COLOR_NAVBAR_BORDER = ("#e2e8f0", "#1e293b")

COLOR_CARD_BG = ("#ffffff", "#111827")
COLOR_CARD_BORDER = ("#e2e8f0", "#1f293d")
COLOR_CARD_HOVER = ("#f1f5f9", "#172338")

# Inputs & Form Controls
COLOR_INPUT_BG = ("#ffffff", "#0d1322")
COLOR_INPUT_BORDER = ("#cbd5e1", "#2b384e")
COLOR_INPUT_FOCUS = ("#2563eb", "#3b82f6")

# Typography Colors
COLOR_TEXT_MAIN = ("#0f172a", "#f8fafc")
COLOR_TEXT_MUTED = ("#475569", "#94a3b8")
COLOR_TEXT_LIGHT = ("#64748b", "#64748b")
COLOR_TEXT_DIM = ("#94a3b8", "#475569")

# Accent Colors
COLOR_PRIMARY_BLUE = ("#2563eb", "#3b82f6")
COLOR_PRIMARY_BLUE_HOVER = ("#1d4ed8", "#2563eb")

COLOR_SOFT_BLUE = ("#eff6ff", "#13233e")
COLOR_SOFT_BLUE_BORDER = ("#bfdbfe", "#1e3a8a")
COLOR_SOFT_BLUE_TEXT = ("#1d4ed8", "#60a5fa")

COLOR_GREEN_START = ("#16a34a", "#10b981")
COLOR_GREEN_HOVER = ("#15803d", "#059669")
COLOR_GREEN_SOFT = ("#f0fdf4", "#064e3b")
COLOR_GREEN_TEXT = ("#15803d", "#34d399")

COLOR_RED_STOP = ("#dc2626", "#f43f5e")
COLOR_RED_HOVER = ("#b91c1c", "#e11d48")
COLOR_RED_SOFT = ("#fef2f2", "#4c0519")
COLOR_RED_TEXT = ("#b91c1c", "#fb7185")

COLOR_AMBER = ("#d97706", "#f59e0b")
COLOR_AMBER_SOFT = ("#fffbeb", "#451a03")
COLOR_AMBER_TEXT = ("#b45309", "#fbbf24")

COLOR_PURPLE = ("#7c3aed", "#a855f7")
COLOR_PURPLE_SOFT = ("#f5f3ff", "#3b0764")
COLOR_PURPLE_TEXT = ("#6d28d9", "#c084fc")

COLOR_CYAN = ("#0891b2", "#06b6d4")
COLOR_CYAN_SOFT = ("#ecfeff", "#083344")
COLOR_CYAN_TEXT = ("#0e7490", "#22d3ee")

# Terminal & Monitor Console Colors
COLOR_TERMINAL_BG = ("#090d16", "#070b14")
COLOR_TERMINAL_BORDER = ("#1e293b", "#182234")
COLOR_TERMINAL_TEXT = ("#f8fafc", "#f8fafc")

COLOR_TAG_INFO = "#0284c7"
COLOR_TAG_WARN = "#f59e0b"
COLOR_TAG_ERROR = "#f43f5e"
COLOR_TAG_SUCCESS = "#10b981"
COLOR_TAG_BOOKING = "#8b5cf6"
COLOR_TAG_SYSTEM = "#06b6d4"

# Stats Card Backgrounds
COLOR_STAT_BG = ("#f8fafc", "#131d31")
COLOR_STAT_BORDER = ("#e2e8f0", "#1e293b")


def _detect_best_fonts():
    """Tự động phát hiện bộ font Segoe UI và Consolas chuẩn sắc nét nhất trên Windows."""
    try:
        available = set(tkfont.families())
        font_family = "Segoe UI" if "Segoe UI" in available else "Arial"
        font_display = "Segoe UI Semibold" if "Segoe UI Semibold" in available else font_family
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
