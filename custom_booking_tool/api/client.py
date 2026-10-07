import logging
import requests
from typing import Dict, Optional, Any
from core.device import get_base_android_headers

logger = logging.getLogger("ApiClient")

try:
    # pyrefly: ignore [missing-import]
    from curl_cffi import requests as cfreq
    HAS_CURL_CFFI = True
except ImportError:
    HAS_CURL_CFFI = False

try:
    # pyrefly: ignore [missing-import]
    import cloudscraper
    HAS_CLOUDSCRAPER = True
except ImportError:
    HAS_CLOUDSCRAPER = False


class HttpClient:
    """Quản lý HTTP Session, TLS Fingerprint Bypass (curl_cffi / cloudscraper) và Token xác thực."""

    def __init__(self):
        self.base_headers = get_base_android_headers()
        self.access_token: Optional[str] = None
        self.vin3s_token: Optional[str] = None
        self.session = self._create_session()

    def _create_session(self):
        """Tạo session với độ tương thích và khả năng vượt WAF cao nhất."""
        # 1. Ưu tiên hàng đầu: curl_cffi impersonate Chrome 120 (vượt hoàn toàn Cloudflare WAF & JA3/JA4)
        if HAS_CURL_CFFI:
            try:
                return cfreq.Session(impersonate="chrome120")
            except Exception as e:
                logger.warning(f"[HttpClient] Không thể khởi tạo curl_cffi: {e}")

        # 2. Dự phòng: cloudscraper
        if HAS_CLOUDSCRAPER:
            try:
                return cloudscraper.create_scraper(
                    browser={'browser': 'chrome', 'platform': 'android', 'mobile': True}
                )
            except Exception:
                pass

        # 3. Fallback: requests Session với Connection Pooling lớn
        s = requests.Session()
        adapter = requests.adapters.HTTPAdapter(pool_connections=50, pool_maxsize=100, max_retries=1)
        s.mount("https://", adapter)
        s.mount("http://", adapter)
        return s

    def set_tokens(self, access_token: Optional[str], vin3s_token: Optional[str] = None):
        """Cập nhật Access Token và Vin3S Token."""
        self.access_token = access_token
        self.vin3s_token = vin3s_token or access_token

    def set_auth_token(self, token: Optional[str], vin3s_token: Optional[str] = None):
        """Alias tương thích cho việc gán Auth Token."""
        self.set_tokens(token, vin3s_token or token)

    def get_auth_headers(self) -> Dict[str, str]:
        """Tạo Headers đã gắn Token xác thực."""
        headers = self.base_headers.copy()
        if self.access_token:
            clean_acc = self.access_token.strip()
            if clean_acc.lower().startswith("bearer "):
                clean_acc = clean_acc[7:].strip()
            headers["Authorization"] = f"bearer {clean_acc}"
        if self.vin3s_token:
            clean_vin = self.vin3s_token.strip()
            if "bearer " in clean_vin.lower():
                clean_vin = clean_vin.split("bearer ")[-1].strip()
            headers["Vin3S-Authorization"] = f"https://vin3s.au.auth0.com/api/v2 bearer {clean_vin}"
        return headers

    def post(self, url: str, json: Optional[Dict[str, Any]] = None, headers: Optional[Dict[str, str]] = None, timeout: float = 15) -> Any:
        """Gửi request POST an toàn."""
        req_headers = headers if headers is not None else self.get_auth_headers()
        try:
            resp = self.session.post(url, json=json, headers=req_headers, timeout=timeout)
            return resp
        except Exception as e:
            # Nếu session lỗi, thử khởi tạo lại và gửi lại
            logger.debug(f"[HttpClient] POST error {url}: {e}")
            try:
                self.session = self._create_session()
                return self.session.post(url, json=json, headers=req_headers, timeout=timeout)
            except Exception as retry_e:
                logger.error(f"[HttpClient] Retry POST failed: {retry_e}")
                raise

    def get(self, url: str, params: Optional[Dict[str, Any]] = None, headers: Optional[Dict[str, str]] = None, timeout: float = 15) -> Any:
        """Gửi request GET an toàn."""
        req_headers = headers if headers is not None else self.get_auth_headers()
        try:
            resp = self.session.get(url, params=params, headers=req_headers, timeout=timeout)
            return resp
        except Exception as e:
            logger.debug(f"[HttpClient] GET error {url}: {e}")
            try:
                self.session = self._create_session()
                return self.session.get(url, params=params, headers=req_headers, timeout=timeout)
            except Exception as retry_e:
                logger.error(f"[HttpClient] Retry GET failed: {retry_e}")
                raise
