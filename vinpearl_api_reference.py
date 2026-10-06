"""
VINPEARL BOOKING API - TỔNG HỢP LOGIC & API TỪ MÃ NGUỒN TOOL
Đã được trích xuất và chuẩn hóa để bạn có thể đọc và viết tiếp tính năng.
"""

import json
import time
import requests
from typing import Dict, Any, Optional

# ==========================================
# 1. CẤU HÌNH HEADERS CHUẨN GIẢ LẬP ANDROID APP
# ==========================================
BASE_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Mobile Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8",
    "Content-Type": "application/json; charset=UTF-8",
    "Origin": "https://vinpearl.com",
    "Referer": "https://vinpearl.com/",
    "X-App-Platform": "android",
    "X-Distribution-Channel": "VE_ANDROID"
}

def get_auth_headers(access_token: str, vin3s_token: str) -> Dict[str, str]:
    """Tạo Headers đã kèm Token xác thực cho các API đặt phòng."""
    headers = BASE_HEADERS.copy()
    headers.update({
        "Authorization": f"bearer {access_token}",
        "Vin3S-Authorization": f"https://vin3s.au.auth0.com/api/v2 bearer {vin3s_token}"
    })
    return headers


# ==========================================
# 2. HÀM ĐĂNG NHẬP LẤY TOKEN
# ==========================================
def login_vinpearl(username: str, password: str) -> Dict[str, Any]:
    """
    Đăng nhập vào hệ thống Identity của Vinpearl để lấy token.
    API: POST https://booking-identity-api.vinpearl.com/api/frontend/externallogin/login
    """
    url = "https://booking-identity-api.vinpearl.com/api/frontend/externallogin/login"
    payload = {
        "channel": "3",
        "username": username,
        "password": password
    }
    
    session = requests.Session()
    response = session.post(url, headers=BASE_HEADERS, json=payload, timeout=30)
    
    if response.status_code == 403:
        # Fallback User-Agent nếu bị chặn WAF
        fallback_headers = BASE_HEADERS.copy()
        fallback_headers["User-Agent"] = "okhttp/4.9.3"
        response = session.post(url, headers=fallback_headers, json=payload, timeout=30)
        
    response.raise_for_status()
    res_data = response.json().get("data", {})
    
    tokens = {
        "access_token": res_data.get("accessToken"),
        "refresh_token": res_data.get("refreshToken"),
        "vin3s_token": res_data.get("vin3sToken"),
        "vin3s_refresh_token": res_data.get("vin3sRefreshToken"),
        "user_id": res_data.get("userId") or res_data.get("userID"),
        "vg_id": res_data.get("vgId") or res_data.get("vgID"),
        "villa_owner_id": res_data.get("villaOwnerId") or res_data.get("ownerId")
    }
    return tokens


# ==========================================
# 3. HÀM LẤY DANH SÁCH CHỦ BIỆT THỰ (VILLA OWNER 2026)
# ==========================================
def get_villa_owner_2026(access_token: str, vin3s_token: str) -> Optional[str]:
    """
    Lấy ID chủ biệt thự / chính sách nghỉ dưỡng năm 2026.
    API: GET https://premium-api.product.cloudhms.io/mobile-vinpearl/villa-owner?isIncludedNextYear=true
    """
    url = "https://premium-api.product.cloudhms.io/mobile-vinpearl/villa-owner"
    headers = get_auth_headers(access_token, vin3s_token)
    params = {"isIncludedNextYear": "true"}
    
    resp = requests.get(url, headers=headers, params=params, timeout=30)
    resp.raise_for_status()
    
    data = resp.json().get("data", [])
    if not data:
        return None
        
    # Logic của tool: Lấy owner ở index giữa (dành cho gói 2026)
    target_index = len(data) // 2
    selected_owner = data[target_index]
    return selected_owner.get("id") or selected_owner.get("villaOwnerId")


# ==========================================
# 4. HÀM QUÉT VÀ KIỂM TRA PHÒNG TRỐNG
# ==========================================
def check_room_availability(
    access_token: str,
    vin3s_token: str,
    property_code: str,
    property_id: str,
    arrival_date: str,      # Format: 'YYYY-MM-DD'
    departure_date: str,    # Format: 'YYYY-MM-DD'
    user_id: str,
    villa_owner_id: str,
    adults: int = 2,
    children: int = 0
) -> Dict[str, Any]:
    """
    Kiểm tra tình trạng phòng trống và giá tại khách sạn chỉ định.
    API: POST https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/get-multiple-room-availability-with-paging-new
    """
    url = "https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/get-multiple-room-availability-with-paging-new"
    headers = get_auth_headers(access_token, vin3s_token)
    
    payload = {
        "pageIndex": 0,
        "pageSize": 1000,
        "propertyCode": property_code,
        "request": {
            "arrivalDate": arrival_date,
            "departureDate": departure_date,
            "benefitTypeString": "",
            "includePoint": True,
            "isSkPromotion": True,
            "propertyID": property_id,
            "requestorId": user_id,
            "villaOwnerId": villa_owner_id,
            "roomOccupancies": [
                {
                    "roomIndex": 0,
                    "indexOf": 0,
                    "numberOfAdult": adults,
                    "numberOfChild": children,
                    "numberOfInfant": 0,
                    "totalOccupancy": adults + children,
                    "totalQuantity": 1
                }
            ]
        }
    }
    
    resp = requests.post(url, headers=headers, json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()


# ==========================================
# 5. HÀM ĐẶT PHÒNG SIÊU TỐC (CREATE BOOKING)
# ==========================================
def create_booking(
    access_token: str,
    vin3s_token: str,
    booking_payload: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Gửi request đặt phòng trực tiếp.
    API: POST https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create
    """
    url = "https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create"
    headers = get_auth_headers(access_token, vin3s_token)
    
    resp = requests.post(url, headers=headers, json=booking_payload, timeout=10)
    return resp.json()
