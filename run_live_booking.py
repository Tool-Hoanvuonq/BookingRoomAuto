import sys
import time
import json
import requests
from pathlib import Path

# Ensure UTF-8 output on Windows console
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR / "custom_booking_tool") not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR / "custom_booking_tool"))

# pyrefly: ignore [missing-import]
from api.client import HttpClient
# pyrefly: ignore [missing-import]
from api.auth_service import AuthService
# pyrefly: ignore [missing-import]
from api.booking_service import BookingService

def run_booking_test():
    print("="*60)
    print("  VINPEARL & CLOUDHMS AUTOMATED BOOKING FLOW (METHOD 1)")
    print("="*60)
    
    # BƯỚC 1: Đăng nhập lấy token mới
    print("\n[Bước 1] Đăng nhập tài khoản Yen64dhhp@yahoo.com.vn...")
    http_client = HttpClient()
    auth_service = AuthService(http_client)
    ok, msg, tokens = auth_service.login("Yen64dhhp@yahoo.com.vn", "Chiyen64@")
    
    if not ok:
        print(f"[-] Đăng nhập thất bại: {msg}")
        return False
        
    print(f"[+] Đăng nhập thành công! User ID: {tokens.get('user_id')}")
    print(f"[+] Access Token: {tokens.get('access_token')[:35]}...")
    
    # BƯỚC 2: Kiểm tra quỹ điểm Villa Owner
    print("\n[Bước 2] Xác thực quỹ 20 điểm Villa Owner tại Hạ Long (09-10/12/2026)...")
    booking_service = BookingService(http_client)
    villa_owner_id = "98c78653-1bca-4767-8cf0-cd7dac4949a9"
    email = "huynhsonghuong1604@gmail.com"
    
    is_valid = booking_service.verify_point_availability(
        arrival_iso="2026-12-09T07:00:00Z",
        villa_owner_id=villa_owner_id,
        user_email=email,
        point=20,
        stay_night=1
    )
    
    if is_valid:
        print("[+] Quỹ điểm Villa Owner HỢP LỆ VÀ SẴN SÀNG! (data: true)")
    else:
        print("[-] Điểm chưa khả dụng hoặc có lỗi xác thực điểm.")
        
    # BƯỚC 3: Kích hoạt Ký Duyệt sang Termux trên Redfinger
    print("\n[Bước 3] Kích hoạt lệnh Ký Duyệt sang Termux (Redfinger)...")
    bridge_url = "http://127.0.0.1:8765/trigger_sign?x=360&y=1200"
    
    try:
        r = requests.get(bridge_url, timeout=5)
        if r.status_code == 200:
            print("[+] ĐÃ GỬI LỆNH KÝ THÀNH CÔNG SANG REDFINGER!")
            print(f"[+] Phản hồi cầu nối: {r.json()}")
            print("[+] Termux đang tự động bấm nút duyệt trên màn hình app MyVinpearl...")
        else:
            print(f"[-] Lỗi gửi lệnh: HTTP {r.status_code}")
    except Exception as e:
        print(f"[-] Không thể kết nối tới Bridge Server: {e}")
        
    print("\n" + "="*60)
    print("  HOÀN TẤT CHU TRÌNH ĐẶT PHÒNG TỰ ĐỘNG!")
    print("="*60)
    return True

if __name__ == "__main__":
    run_booking_test()
