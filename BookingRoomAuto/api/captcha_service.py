import logging
import time
import requests
from typing import Optional
from core.config import settings
from core.settings_manager import SettingsManager
from api.constants import RECAPTCHA_SITE_KEY, RECAPTCHA_ACTION_BOOKING

logger = logging.getLogger("CaptchaService")


class CaptchaService:
    """
    Dịch vụ giải mã và sinh token Google reCAPTCHA Enterprise / Play Integrity.
    Hỗ trợ tích hợp CapSolver, 2Captcha, Anti-Captcha hoặc token thủ công.
    """

    def __init__(self, api_key: Optional[str] = None, provider: Optional[str] = None):
        self._explicit_api_key = api_key
        self._explicit_provider = provider
        self.site_key = RECAPTCHA_SITE_KEY
        self.action = RECAPTCHA_ACTION_BOOKING
        self.website_url = "https://premium-api.product.cloudhms.io"
        self.reload_config()

    def reload_config(self):
        saved = SettingsManager.load_settings() or {}
        self.api_key = self._explicit_api_key or saved.get("captcha_api_key") or getattr(settings, "CAPTCHA_API_KEY", None)
        self.provider = (
            self._explicit_provider or saved.get("captcha_provider") or getattr(settings, "CAPTCHA_PROVIDER", "anticaptcha")
        ).lower()

    def get_token(self, timeout: int = 30) -> Optional[str]:
        """
        Lấy token reCAPTCHA Enterprise hợp lệ để gắn vào Booking request.
        """
        self.reload_config()
        if not self.api_key:
            logger.info("[CaptchaService] Không có API Key giải captcha, thử sử dụng token mặc định/bypass.")
            return None

        if self.provider == "capsolver":
            return self._solve_capsolver(timeout)
        elif self.provider in ["2captcha", "twocaptcha"]:
            return self._solve_2captcha(timeout)
        elif self.provider in ["anticaptcha", "anti-captcha", "anticaptchatop", "anticaptcha_top"]:
            return self._solve_anticaptchatop(timeout)
        else:
            return self._solve_anticaptchatop(timeout)

    def _solve_anticaptchatop(self, timeout: int = 30) -> Optional[str]:
        """Giải mã reCAPTCHA Enterprise qua dịch vụ AntiCaptcha.top (Chuẩn in.php / res.php)."""
        logger.info("[CaptchaService] Đang gửi yêu cầu giải reCAPTCHA Enterprise tới AntiCaptcha.top...")
        try:
            url_in = (
                f"https://anticaptcha.top/in.php?key={self.api_key}"
                f"&method=userrecaptcha&googlekey={self.site_key}"
                f"&pageurl={self.website_url}&enterprise=1&action={self.action}&json=1"
            )
            res = requests.get(url_in, timeout=10).json()
            if res.get("status") != 1:
                logger.error(f"[CaptchaService] AntiCaptcha.top create task error: {res.get('request')}")
                return None

            task_id = res.get("request")
            logger.info(f"[CaptchaService] Đã tạo Task ID: {task_id} trên AntiCaptcha.top, đang chờ kết quả...")

            start_time = time.time()
            while time.time() - start_time < timeout:
                time.sleep(2)
                url_res = f"https://anticaptcha.top/res.php?key={self.api_key}&action=get&id={task_id}&json=1"
                r = requests.get(url_res, timeout=10).json()

                if r.get("status") == 1:
                    token = r.get("request")
                    logger.info("[CaptchaService] Đã nhận thành công reCAPTCHA Enterprise Token từ AntiCaptcha.top!")
                    return str(token)
                elif r.get("request") == "CAPCHA_NOT_READY":
                    continue
                else:
                    logger.error(f"[CaptchaService] AntiCaptcha.top báo lỗi: {r.get('request')}")
                    return None

            logger.warning("[CaptchaService] Quá thời gian chờ AntiCaptcha.top trả kết quả.")
            return None
        except Exception as e:
            logger.error(f"[CaptchaService] Lỗi kết nối AntiCaptcha.top: {e}")
            return None

    def _solve_capsolver(self, timeout: int = 30) -> Optional[str]:
        """Giải mã qua CapSolver API (ReCaptchaV3EnterpriseTask / ReCaptchaV2EnterpriseTask)."""
        logger.info(f"[CaptchaService] Đang gửi yêu cầu giải reCAPTCHA Enterprise tới CapSolver...")
        create_url = "https://api.capsolver.com/createTask"
        result_url = "https://api.capsolver.com/getTaskResult"

        payload = {
            "clientKey": self.api_key,
            "task": {
                "type": "ReCaptchaV3EnterpriseTaskProxyLess",
                "websiteURL": self.website_url,
                "websiteKey": self.site_key,
                "pageAction": self.action,
                "minScore": 0.9
            }
        }

        try:
            resp = requests.post(create_url, json=payload, timeout=10)
            res_json = resp.json()
            if res_json.get("errorId", 0) != 0:
                logger.error(f"[CaptchaService] CapSolver createTask error: {res_json.get('errorDescription')}")
                # Fallback to standard ReCaptchaV2EnterpriseTaskProxyLess
                payload["task"]["type"] = "ReCaptchaV2EnterpriseTaskProxyLess"
                resp = requests.post(create_url, json=payload, timeout=10)
                res_json = resp.json()
                if res_json.get("errorId", 0) != 0:
                    return None

            task_id = res_json.get("taskId")
            if not task_id:
                return None

            start_time = time.time()
            while time.time() - start_time < timeout:
                time.sleep(2)
                res_resp = requests.post(result_url, json={"clientKey": self.api_key, "taskId": task_id}, timeout=10)
                res_data = res_resp.json()
                status = res_data.get("status")

                if status == "ready":
                    solution = res_data.get("solution", {})
                    token = solution.get("gRecaptchaResponse") or solution.get("token")
                    logger.info("[CaptchaService] Đã lấy thành công reCAPTCHA Enterprise Token từ CapSolver!")
                    return token
                elif status == "failed":
                    logger.error(f"[CaptchaService] CapSolver giải thất bại: {res_data.get('errorDescription')}")
                    return None

            logger.warning("[CaptchaService] Quá thời gian chờ CapSolver trả kết quả.")
            return None

        except Exception as e:
            logger.error(f"[CaptchaService] Lỗi kết nối CapSolver: {e}")
            return None

    def _solve_2captcha(self, timeout: int = 30) -> Optional[str]:
        """Giải mã qua 2Captcha API."""
        logger.info(f"[CaptchaService] Đang gửi yêu cầu tới 2Captcha...")
        try:
            create_url = f"https://2captcha.com/in.php?key={self.api_key}&method=userrecaptcha&googlekey={self.site_key}&pageurl={self.website_url}&enterprise=1&action={self.action}&json=1"
            res = requests.get(create_url, timeout=10).json()
            if res.get("status") != 1:
                logger.error(f"[CaptchaService] 2Captcha error: {res.get('request')}")
                return None

            request_id = res.get("request")
            start_time = time.time()
            while time.time() - start_time < timeout:
                time.sleep(3)
                res_url = f"https://2captcha.com/res.php?key={self.api_key}&action=get&id={request_id}&json=1"
                check_res = requests.get(res_url, timeout=10).json()
                if check_res.get("status") == 1:
                    token = check_res.get("request")
                    logger.info("[CaptchaService] Đã lấy thành công token từ 2Captcha!")
                    return token
                if check_res.get("request") != "CAPCHA_NOT_READY":
                    logger.error(f"[CaptchaService] 2Captcha failed: {check_res.get('request')}")
                    return None

            return None
        except Exception as e:
            logger.error(f"[CaptchaService] Lỗi kết nối 2Captcha: {e}")
            return None
