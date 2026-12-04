# -*- coding: utf-8 -*-
"""
ui_qt.icons - Vector SVG Icons & Chevron Arrow Generator
Ported 1:1 from Yuno OrderFast Pro PyQt5 UI system.
"""

import os
from PyQt5.QtGui import QIcon, QPixmap, QPainter, QColor, QPen
from PyQt5.QtCore import QByteArray, Qt
from PyQt5.QtSvg import QSvgRenderer

SIDEBAR_SVGS = {
    "order": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="COLOR" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"></path><polyline points="9 22 9 12 15 12 15 22"></polyline></svg>""",
    "tasks": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="COLOR" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"></polygon><polyline points="2 17 12 22 22 17"></polyline><polyline points="2 12 12 17 22 12"></polyline></svg>""",
    "account": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="COLOR" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg>""",
    "report": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="COLOR" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3v18h18"></path><rect x="7" y="10" width="3" height="7" rx="1"></rect><rect x="13" y="6" width="3" height="11" rx="1"></rect><rect x="19" y="13" width="3" height="4" rx="1"></rect></svg>""",
    "tools": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="COLOR" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1.5"></rect><rect x="14" y="3" width="7" height="7" rx="1.5"></rect><rect x="14" y="14" width="7" height="7" rx="1.5"></rect><rect x="3" y="14" width="7" height="7" rx="1.5"></rect></svg>""",
    "settings": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="COLOR" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"></circle><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"></path></svg>""",
    "database": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="COLOR" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="12" cy="5" rx="9" ry="3"></ellipse><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"></path><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"></path></svg>""",
    "hotel": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="COLOR" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 21h18"></path><path d="M5 21V7l8-4v18"></path><path d="M19 21V11l-6-4"></path><path d="M9 9h1"></path><path d="M9 13h1"></path><path d="M9 17h1"></path></svg>""",
    "device": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="COLOR" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="2" width="14" height="20" rx="2" ry="2"></rect><line x1="12" y1="18" x2="12.01" y2="18"></line></svg>""",
    "clock": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="COLOR" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15.5 14"/></svg>""",
}

MENU_SVGS = {
    "play": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="COLOR" stroke="none"><polygon points="6 3 20 12 6 21 6 3"></polygon></svg>""",
    "stop": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="COLOR" stroke="none"><rect x="5" y="5" width="14" height="14" rx="2"></rect></svg>""",
    "edit": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="COLOR" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"></path><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"></path></svg>""",
    "copy": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="COLOR" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path></svg>""",
    "trash": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="COLOR" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path></svg>""",
    "plus": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="COLOR" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="5" x2="12" y2="19"></line><line x1="5" y1="12" x2="19" y2="12"></line></svg>""",
    "calendar": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="COLOR" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"></rect><line x1="16" y1="2" x2="16" y2="6"></line><line x1="8" y1="2" x2="8" y2="6"></line><line x1="3" y1="10" x2="21" y2="10"></line></svg>""",
    "refresh": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="COLOR" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="23 4 23 10 17 10"></polyline><polyline points="1 20 1 14 7 14"></polyline><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"></path></svg>""",
    "check": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="COLOR" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>""",
    "shield_check": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="COLOR" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path><polyline points="9 12 11 14 15 10"></polyline></svg>""",
    "columns": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="COLOR" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path><circle cx="12" cy="12" r="3"></circle></svg>""",
    "download": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="COLOR" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="7 10 12 15 17 10"></polyline><line x1="12" y1="15" x2="12" y2="3"></line></svg>""",
    "zap": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="COLOR" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"></polygon></svg>""",
    "pin": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="COLOR" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"></path><circle cx="12" cy="10" r="3"></circle></svg>""",
}

# Full-color badge SVGs theo phân hạng / thương hiệu khách sạn Vinpearl
HOTEL_BADGE_SVGS = {
    "luxury": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
      <rect x="2" y="2" width="28" height="28" rx="8" fill="#F59E0B" fill-opacity="0.18" stroke="#F59E0B" stroke-width="1.6"/>
      <path d="M8 21h16l1.5-8.5-4.5 3.2L16 9l-5 6.7-4.5-3.2L8 21z" fill="#FBBF24"/>
      <rect x="8" y="22.5" width="16" height="2" rx="1" fill="#F59E0B"/>
    </svg>""",
    "beach": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
      <rect x="2" y="2" width="28" height="28" rx="8" fill="#0EA5E9" fill-opacity="0.18" stroke="#38BDF8" stroke-width="1.6"/>
      <circle cx="11.5" cy="11" r="2.6" fill="#FDE047"/>
      <path d="M7 20c2-1.8 4-1.8 6 0s4 1.8 6 0 4-1.8 6 0" fill="none" stroke="#38BDF8" stroke-width="2.2" stroke-linecap="round"/>
      <path d="M7 24c2-1.6 4-1.6 6 0s4 1.6 6 0 4-1.6 6 0" fill="none" stroke="#7DD3FC" stroke-width="1.8" stroke-linecap="round"/>
    </svg>""",
    "golf": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
      <rect x="2" y="2" width="28" height="28" rx="8" fill="#10B981" fill-opacity="0.18" stroke="#10B981" stroke-width="1.6"/>
      <line x1="12" y1="8" x2="12" y2="23" stroke="#34D399" stroke-width="2.2" stroke-linecap="round"/>
      <polygon points="12,8 23,12 12,16" fill="#10B981"/>
      <ellipse cx="16" cy="23.5" rx="7.5" ry="2.2" fill="#34D399" fill-opacity="0.45"/>
    </svg>""",
    "onsen": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
      <rect x="2" y="2" width="28" height="28" rx="8" fill="#F43F5E" fill-opacity="0.18" stroke="#FB7185" stroke-width="1.6"/>
      <path d="M11 16c0-2 1.5-2.5 1.5-4.5S11 9.5 11 8M16 16c0-2 1.5-2.5 1.5-4.5S16 9.5 16 8M21 16c0-2 1.5-2.5 1.5-4.5S21 9.5 21 8" fill="none" stroke="#FDA4AF" stroke-width="1.8" stroke-linecap="round"/>
      <path d="M8 20c0 2.5 3.6 4.2 8 4.2s8-1.7 8-4.2H8z" fill="#FB7185"/>
    </svg>""",
    "hotel": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
      <rect x="2" y="2" width="28" height="28" rx="8" fill="#6366F1" fill-opacity="0.2" stroke="#818CF8" stroke-width="1.6"/>
      <path d="M9 24V10.5c0-.8.7-1.5 1.5-1.5h11c.8 0 1.5.7 1.5 1.5V24" fill="#6366F1" fill-opacity="0.55" stroke="#A5B4FC" stroke-width="1.6"/>
      <rect x="12" y="12" width="2.2" height="2.2" rx="0.5" fill="#E0E7FF"/>
      <rect x="17.8" y="12" width="2.2" height="2.2" rx="0.5" fill="#E0E7FF"/>
      <rect x="12" y="16.2" width="2.2" height="2.2" rx="0.5" fill="#E0E7FF"/>
      <rect x="17.8" y="16.2" width="2.2" height="2.2" rx="0.5" fill="#E0E7FF"/>
      <rect x="14.6" y="20" width="2.8" height="4" rx="0.6" fill="#FFFFFF"/>
    </svg>""",
}

_SVG_ICON_CACHE = {}


def get_hotel_icon(hotel_name: str = "", hotel_code: str = "", size: int = 20) -> QIcon:
    """Trả về icon vector màu phân loại theo dòng khách sạn Vinpearl (cached)."""
    text = f"{hotel_name} {hotel_code}".lower()
    if "onsen" in text:
        kind = "onsen"
    elif "golf" in text:
        kind = "golf"
    elif "luxury" in text or "wonderworld" in text or "hòn tằm" in text or "hon tam" in text:
        kind = "luxury"
    elif any(k in text for k in ("beach", "bay", "hạ long", "ha long", "cửa sót", "cửa hội", "phú quốc", "resort")):
        kind = "beach"
    else:
        kind = "hotel"

    cache_key = ("hotel_badge", kind, size)
    if cache_key in _SVG_ICON_CACHE:
        return _SVG_ICON_CACHE[cache_key]

    svg = HOTEL_BADGE_SVGS[kind]
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    pm = QPixmap(size, size)
    pm.fill(QColor(0, 0, 0, 0))
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    renderer.render(p)
    p.end()
    icon = QIcon(pm)
    _SVG_ICON_CACHE[cache_key] = icon
    return icon


def render_svg_icon(svg_str: str, color: str = "#94A3B8", size: int = 20) -> QIcon:
    """Render outline SVG with specified stroke color into QIcon (cached)."""
    cache_key = (svg_str, color, size)
    if cache_key in _SVG_ICON_CACHE:
        return _SVG_ICON_CACHE[cache_key]

    xml = svg_str.replace("COLOR", color)
    renderer = QSvgRenderer(QByteArray(xml.encode("utf-8")))
    pm = QPixmap(size, size)
    pm.fill(QColor(0, 0, 0, 0))
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    renderer.render(p)
    p.end()
    icon = QIcon(pm)
    _SVG_ICON_CACHE[cache_key] = icon
    return icon


def ensure_combo_arrow_icons():
    """Tạo file icon mũi tên chevron lên/xuống cho QComboBox & QSpinBox nếu chưa có."""
    try:
        from PyQt5.QtWidgets import QApplication
        if not QApplication.instance():
            return
        assets_dir = os.path.join(os.path.dirname(__file__), "assets")
        os.makedirs(assets_dir, exist_ok=True)
        specs = [
            ("arrow_down.png", "#94A3B8", True),
            ("arrow_down_hover.png", "#38BDF8", True),
            ("arrow_up.png", "#94A3B8", False),
            ("arrow_up_hover.png", "#38BDF8", False),
        ]
        for fname, color, is_down in specs:
            fpath = os.path.join(assets_dir, fname)
            if os.path.exists(fpath):
                continue
            pix = QPixmap(16, 16)
            pix.fill(QColor(0, 0, 0, 0))
            painter = QPainter(pix)
            painter.setRenderHint(QPainter.Antialiasing)
            pen = QPen(QColor(color), 2.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            painter.setPen(pen)
            if is_down:
                painter.drawLine(3, 6, 8, 11)
                painter.drawLine(8, 11, 13, 6)
            else:
                painter.drawLine(3, 10, 8, 5)
                painter.drawLine(8, 5, 13, 10)
            painter.end()
            pix.save(fpath)
    except Exception:
        pass

