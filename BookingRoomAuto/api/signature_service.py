import base64
import time
import uuid
import logging
from pathlib import Path
from typing import Dict, Any, Optional

try:
    from Crypto.PublicKey import RSA
    from Crypto.Signature import pkcs1_15
    from Crypto.Hash import SHA256
except ImportError:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives.serialization import load_pem_private_key
    RSA = None

logger = logging.getLogger("SignatureService")

KEY_PATH = Path(__file__).resolve().parent / "vinpearl_private_key.pem"


class SignatureService:
    """
    Dịch vụ Ký số Bảo mật RSA-2048 chính thức của MyVinpearl (Được trích xuất từ NativeLoader / libnative-lib.so).
    Tạo cấu trúc chữ ký số SignatureBtb hợp lệ để xác thực giao dịch đặt phòng.
    """

    _instance = None
    _rsa_key = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(SignatureService, cls).__new__(cls)
            cls._instance._load_key()
        return cls._instance

    def _load_key(self):
        try:
            if KEY_PATH.exists():
                with open(KEY_PATH, "r", encoding="utf-8") as f:
                    pem_data = f.read()
                if RSA:
                    self._rsa_key = RSA.import_key(pem_data)
                else:
                    self._rsa_key = load_pem_private_key(pem_data.encode(), password=None)
                logger.info(f"[SignatureService] Đã tải thành công Khóa bảo mật RSA 2048-bit từ {KEY_PATH.name}")
            else:
                logger.error(f"[SignatureService] Không tìm thấy file khóa RSA tại {KEY_PATH}")
        except Exception as e:
            logger.error(f"[SignatureService] Lỗi khi nạp khóa RSA: {e}")

    def sign_data(self, data: str) -> str:
        """
        Ký số chuỗi dữ liệu bằng thuật toán SHA256withRSA chuẩn FunctionUtil.signData của app MyVinpearl.
        Trả về chuỗi Base64 NO_WRAP.
        """
        if not self._rsa_key:
            self._load_key()

        if not self._rsa_key:
            raise RuntimeError("Khóa bảo mật RSA chưa được tải!")

        data_bytes = data.encode("utf-8")

        if RSA:
            h = SHA256.new(data_bytes)
            signature = pkcs1_15.new(self._rsa_key).sign(h)
            return base64.b64encode(signature).decode("ascii")
        else:
            signature = self._rsa_key.sign(
                data_bytes,
                padding.PKCS1v15(),
                hashes.SHA256()
            )
            return base64.b64encode(signature).decode("ascii")

    def build_signature_btb(self, data_to_sign: str, timestamp: Optional[int] = None, nonce: Optional[str] = None) -> Dict[str, Any]:
        """
        Tạo đối tượng SignatureBtb(timestamp, nonce, keysign) chuẩn Mobile Vinpearl.
        """
        ts = int(timestamp if timestamp is not None else (time.time() * 1000))
        n = nonce or str(uuid.uuid4())
        keysign = self.sign_data(data_to_sign)

        return {
            "timestamp": ts,
            "nonce": n,
            "keysign": keysign
        }


# Singleton instance để tái sử dụng
signature_service = SignatureService()
