import logging
import requests
from typing import Dict, Optional, Any
from core.device import get_base_android_headers

logger = logging.getLogger("ApiClient")

try:
    import cloudscraper
    HAS_CLOUDSCRAPER = True
except ImportError:
    HAS_CLOUDSCRAPER = False


class HttpClient:
    """Quản lý HTTP Session, Connection Pool và Headers xác thực."""

    def __init__(self):
        self.session = self._create_session()
        self.base_headers = get_base_android_headers()
        self.access_token: Optional[str] = None
        self.vin3s_token: Optional[str] = None

    def _create_session(self) -> requests.Session:
        """Tạo session tối ưu tốc độ với Connection Pool lớn."""
        if HAS_CLOUDSCRAPER:
            try:
                s = cloudscraper.create_scraper(
                    browser={'browser': 'chrome', 'platform': 'android', 'desktop': False}
                )
            except Exception:
                s = requests.Session()
        else:
            s = requests.Session()

        # Cấu hình Connection Pool cho đa luồng
        adapter = requests.adapters.HTTPAdapter(pool_connections=50, pool_maxsize=100, max_retries=1)
        s.mount("https://", adapter)
        s.mount("http://", adapter)
        return s

    def set_tokens(self, access_token: Optional[str], vin3s_token: Optional[str]):
        """Cập nhật Access Token và Vin3S Token."""
        self.access_token = access_token
        self.vin3s_token = vin3s_token

    def get_auth_headers(self) -> Dict[str, str]:
        """Tạo Headers đã gắn Token xác thực."""
        headers = self.base_headers.copy()
        if self.access_token:
            headers["Authorization"] = f"bearer {self.access_token}"
        if self.vin3s_token:
            headers["Vin3S-Authorization"] = f"https://vin3s.au.auth0.com/api/v2 bearer {self.vin3s_token}"
        return headers

    def post(self, url: str, json: Optional[Dict[str, Any]] = None, headers: Optional[Dict[str, str]] = None, timeout: float = 15) -> requests.Response:
        """Gửi request POST an toàn."""
        req_headers = headers if headers is not None else self.get_auth_headers()
        resp = self.session.post(url, json=json, headers=req_headers, timeout=timeout)
        if resp.status_code == 403:
            # Fallback sang User-Agent okhttp nếu gặp WAF
            alt_headers = req_headers.copy()
            alt_headers["User-Agent"] = "okhttp/4.9.3"
            resp = self.session.post(url, json=json, headers=alt_headers, timeout=timeout)
        return resp

    def get(self, url: str, params: Optional[Dict[str, Any]] = None, headers: Optional[Dict[str, str]] = None, timeout: float = 15) -> requests.Response:
        """Gửi request GET an toàn."""
        req_headers = headers if headers is not None else self.get_auth_headers()
        resp = self.session.get(url, params=params, headers=req_headers, timeout=timeout)
        if resp.status_code == 403:
            alt_headers = req_headers.copy()
            alt_headers["User-Agent"] = "okhttp/4.9.3"
            resp = self.session.get(url, params=params, headers=alt_headers, timeout=timeout)
        return resp
