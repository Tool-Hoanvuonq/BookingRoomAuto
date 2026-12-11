from .worker import BookingWorker
from .hunter import HunterEngine
from .template_manager import BookingTemplateManager

try:
    import importlib.util
    from pathlib import Path
    _eng_py = Path(__file__).resolve().parent.parent / "engine.py"
    if _eng_py.exists():
        _spec = importlib.util.spec_from_file_location("engine_module", _eng_py)
        _mod = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        BookingHunterEngine = getattr(_mod, "BookingHunterEngine", None)
except Exception:
    BookingHunterEngine = None

__all__ = ["BookingWorker", "HunterEngine", "BookingTemplateManager", "BookingHunterEngine"]

