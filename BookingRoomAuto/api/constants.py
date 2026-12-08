"""Định nghĩa toàn bộ Endpoint URL của hệ thống Vinpearl & CloudHMS."""

# Identity Service (Đăng nhập & Token)
IDENTITY_LOGIN_URL = "https://booking-identity-api.vinpearl.com/api/frontend/externallogin/login"

# CloudHMS Service (Quản lý Villa Owner & Đặt phòng)
BASE_HMS_URL = "https://premium-api.product.cloudhms.io/mobile-vinpearl"

# Endpoint lấy danh sách Villa Owner & Quỹ phòng Allotment theo Property
VILLA_OWNER_URL = f"{BASE_HMS_URL}/villa-owner"
VILLA_OWNER_ALLOTMENTS_URL = f"{BASE_HMS_URL}/villa-owner/property/{{property_id}}/allotments"

# Endpoint quét và kiểm tra tình trạng phòng
SEARCH_ROOM_URL = f"{BASE_HMS_URL}/booking/get-multiple-room-availability-with-paging"
SEARCH_ROOM_URL_NEW = f"{BASE_HMS_URL}/booking/get-multiple-room-availability-with-paging-new"

# Endpoint xác thực tính khả dụng của điểm Villa Owner
VERIFY_AVAILABILITY_URL = f"{BASE_HMS_URL}/villa-owner/verify-availability"

# Endpoint lấy chi tiết phòng & gói package
ROOM_DETAIL_AVAILABILITY_NEW_URL = f"{BASE_HMS_URL}/booking/get-multiple-room-detail-availability-new"

# Endpoint thực thi đặt phòng (Create Booking & VPT Checkout)
CREATE_BOOKING_URL = f"{BASE_HMS_URL}/booking/create"
CREATE_PAYMENT_URL = f"{BASE_HMS_URL}/payment/create"
CHECKOUT_BOOKING_URL = f"{BASE_HMS_URL}/vpt/order/checkout-booking"
CHECKOUT_CART_URL = f"{BASE_HMS_URL}/vpt/cart/checkout-cart"

# Endpoint tra cứu danh sách phòng / đơn hàng đã đặt của tài khoản (Báo cáo)
MY_ORDERS_URL = f"{BASE_HMS_URL}/vpt/order/my-orders-with-details"
MY_ORDERS_FALLBACK_URL = f"{BASE_HMS_URL}/vpt/order/my-orders"

# Google reCAPTCHA Enterprise Site Key (Chuẩn từ App iOS / CloudHMS)
RECAPTCHA_SITE_KEY = "6LcOGp4rAAAAANVQOwJaWJt9CGgKe_gGEg402wrh"
RECAPTCHA_ACTION_BOOKING = "booking"

# Cầu nối Bridge Server Cloud (Vercel) — có thể đổi qua env YUNO_BRIDGE_URL nếu chạy LAN
import os as _os
BRIDGE_SERVER_URL = _os.environ.get("YUNO_BRIDGE_URL", "https://server-my-vinpearl.vercel.app").strip().rstrip("/")
REDFINGER_TOKEN_URL = f"{BRIDGE_SERVER_URL}/get_integrity_token"



