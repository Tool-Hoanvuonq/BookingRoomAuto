import json
import requests
import sys

# Ensure UTF-8 output on Windows
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

def check_bookings():
    print("="*60)
    print("      KIỂM TRA TÌNH TRẠNG ĐƠN ĐẶT PHÒNG & ĐIỂM VILLA OWNER")
    print("="*60)
    
    with open('custom_booking_tool/data/session_tokens.json', 'r', encoding='utf-8') as f:
        tk = json.load(f)

    headers = {
        'Accept': 'application/json',
        'Authorization': f'bearer {tk["access_token"]}',
        'Vin3S-Authorization': f'https://vin3s.au.auth0.com/api/v2 bearer {tk["vin3s_token"]}',
        'User-Agent': 'VinHMS/vinpearl_experience_android-6.2.2',
        'X-App-Platform': 'android'
    }

    # 1. Kiểm tra danh sách đơn đặt phòng
    print("\n[1] Kiểm tra danh sách đơn hàng (My Orders & Reservations)...")
    r_orders = requests.get('https://premium-api.product.cloudhms.io/mobile-vinpearl/vpt/order/my-orders-with-details', headers=headers)
    
    if r_orders.status_code == 200:
        orders = r_orders.json().get('data', [])
        total_orders = r_orders.json().get('total', 0)
        print(f"[+] Tổng số đơn hàng tìm thấy: {total_orders}")
        
        if orders:
            for idx, o in enumerate(orders, 1):
                itin = o.get('itineraryNumber') or o.get('orderId')
                status = o.get('status')
                hotel = o.get('hotelName')
                arr = o.get('arrivalDate')
                print(f"  -> Đơn {idx}: Mã đơn: {itin} | Trạng thái: {status} | Khách sạn: {hotel} | Ngày đến: {arr}")
        else:
            print("  -> Hiện chưa có đơn đặt phòng nào hoàn tất.")
    else:
        print(f"[-] Lỗi kiểm tra đơn hàng: HTTP {r_orders.status_code}")

    # 2. Kiểm tra số dư điểm Villa Owner
    print("\n[2] Kiểm tra quỹ điểm Villa Owner còn lại...")
    r_villa = requests.get('https://premium-api.product.cloudhms.io/mobile-vinpearl/villa-owner?isIncludedNextYear=true', headers=headers)
    
    if r_villa.status_code == 200:
        villas = r_villa.json().get('data', [])
        for v in villas:
            year = v.get('validYear')
            used_pts = v.get('usedPoint', 0)
            total_pts = v.get('annualPoint', 0)
            rem_pts = total_pts - used_pts
            used_nights = v.get('usedStayNight', 0)
            total_nights = v.get('annualStayNight', 0)
            rem_nights = total_nights - used_nights
            print(f"  -> Quỹ năm {year}: Còn {rem_pts}/{total_pts} điểm (Còn {rem_nights}/{total_nights} đêm)")
    else:
        print(f"[-] Lỗi kiểm tra điểm: HTTP {r_villa.status_code}")

    print("\n" + "="*60)

if __name__ == "__main__":
    check_bookings()
