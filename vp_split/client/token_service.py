# -*- coding: utf-8 -*-
"""Client cho dịch vụ token của nhà cung cấp ngoài (device token service).

Dịch vụ chạy riêng trên máy vận hành, mặc định http://127.0.0.1:8765.
Module này KHÔNG tạo token — nó chỉ gọi service và trả về chuỗi token đục.

QUY ƯỚC:
  - Đây là module do nhà cung cấp phát hành (vendored). Không sửa, không "đơn giản hoá",
    không viết lại, không thêm phụ thuộc, không tự sinh token ở chỗ khác.
  - Token sống rất ngắn (≈60 giây). Không cache, không lưu xuống DB,
    không dùng lại cho đơn thứ hai. Mỗi đơn gọi lại `bundle()`.
  - Service không chạy → ném ServiceUnavailable. Hiển thị đúng thông báo đó cho
    người dùng, KHÔNG viết code thay thế.
"""

import json
import urllib.error
import urllib.request


class ServiceError(RuntimeError):
    pass


class ServiceUnavailable(ServiceError):
    """Không kết nối được tới dịch vụ token (chưa bật / sai cổng / sai key)."""


class TokenService(object):
    def __init__(self, url="http://127.0.0.1:8765", key=None, timeout=180):
        self.url = url.rstrip("/")
        self.key = key or ""
        self.timeout = timeout

    # ------------------------------------------------------------------
    def _call(self, path, payload=None, method=None):
        url = self.url + path
        data = None
        headers = {"Accept": "application/json"}
        if self.key:
            headers["X-Service-Key"] = self.key
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json; charset=utf-8"
        req = urllib.request.Request(url, data=data, headers=headers,
                                     method=method or ("POST" if data else "GET"))
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                return json.loads(r.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as e:
            body = ""
            try:
                body = e.read().decode("utf-8")[:500]
            except Exception:
                pass
            raise ServiceError("dịch vụ token trả lỗi %s: %s" % (e.code, body))
        except (urllib.error.URLError, OSError) as e:
            raise ServiceUnavailable(
                "không kết nối được dịch vụ token tại %s (%s). "
                "Bật lại dịch vụ trên máy vận hành rồi thử tiếp." % (self.url, e))

    # ------------------------------------------------------------------
    def health(self):
        """Trạng thái service + thiết bị. Dùng cho nút 'Kiểm tra kết nối'."""
        return self._call("/health")

    def status(self):
        return self._call("/v1/status")

    # ------------------------------------------------------------------
    def token(self, kind="device"):
        """Lấy một token đục. kind: 'device' (mặc định) hoặc 'gateway'."""
        r = self._call("/v1/token", {"kind": kind})
        key = "device_token" if kind in ("device", "k1") else "gateway_token"
        tok = r.get(key) or ""
        if not tok:
            raise ServiceError(r.get("hint") or "service không trả token")
        return tok

    def bundle(self):
        """Lấy cả bộ cho một đơn: {'device': str, 'gateway': str}."""
        r = self._call("/v1/token", {"kind": "both"})
        if not r.get("device_token"):
            raise ServiceError(r.get("hint") or "service không trả token thiết bị")
        return {"device": r.get("device_token", ""),
                "gateway": r.get("gateway_token", ""),
                "action": r.get("request_hash", "")}

    # ------------------------------------------------------------------
    def recon(self, **q):
        """Đọc số điểm, propertyId, quỹ phòng. Không gửi đơn."""
        return self._call("/v1/recon", {"overrides": q})

    def prepare(self, **q):
        """Dựng body đơn hoàn chỉnh nhưng chưa gửi. Trả body + rate đã chọn."""
        return self._call("/v1/prepare", {"overrides": q})

    def submit(self, **q):
        """Gửi đơn thật. Trả {'ok', 'http', 'response'}."""
        return self._call("/v1/submit", {"overrides": q})

    def set_session(self, access_token, vin3s_token=None, relogin=False):
        """Nạp tay phiên đăng nhập khi mạng chặn login tự động."""
        return self._call("/v1/session", {"access_token": access_token,
                                          "vin3s_token": vin3s_token,
                                          "relogin": relogin})


_default = None


def default(timeout=180):
    """Client dùng chung. Đổi địa chỉ bằng biến môi trường VP_TOKEN_SERVICE_URL."""
    global _default
    import os
    if _default is None:
        _default = TokenService(os.environ.get("VP_TOKEN_SERVICE_URL",
                                               "http://127.0.0.1:8765"),
                                os.environ.get("VP_TOKEN_SERVICE_KEY") or "",
                                timeout)
    return _default
