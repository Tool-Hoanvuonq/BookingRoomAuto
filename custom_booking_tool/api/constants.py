"""Định nghĩa toàn bộ Endpoint URL của hệ thống Vinpearl & CloudHMS."""

# Identity Service (Đăng nhập & Token)
IDENTITY_LOGIN_URL = "https://booking-identity-api.vinpearl.com/api/frontend/externallogin/login"

# CloudHMS Service (Quản lý Villa Owner & Đặt phòng)
BASE_HMS_URL = "https://premium-api.product.cloudhms.io/mobile-vinpearl"

# Endpoint lấy danh sách Villa Owner
VILLA_OWNER_URL = f"{BASE_HMS_URL}/villa-owner"

# Endpoint quét và kiểm tra tình trạng phòng
SEARCH_ROOM_URL = f"{BASE_HMS_URL}/booking/get-multiple-room-availability-with-paging"
SEARCH_ROOM_URL_NEW = f"{BASE_HMS_URL}/booking/get-multiple-room-availability-with-paging-new"

# Endpoint xác thực tính khả dụng của điểm Villa Owner
VERIFY_AVAILABILITY_URL = f"{BASE_HMS_URL}/villa-owner/verify-availability"

# Endpoint lấy chi tiết phòng & gói package
ROOM_DETAIL_AVAILABILITY_NEW_URL = f"{BASE_HMS_URL}/booking/get-multiple-room-detail-availability-new"

# Endpoint thực thi đặt phòng (Create Booking)
CREATE_BOOKING_URL = f"{BASE_HMS_URL}/booking/create"
CREATE_PAYMENT_URL = f"{BASE_HMS_URL}/payment/create"

# Google reCAPTCHA Enterprise Site Key
RECAPTCHA_SITE_KEY = "6LfaQp4rAAAAAAdnqLOPQ5enDJZrAjuWUYQXop1T"
RECAPTCHA_ACTION_BOOKING = "booking"

