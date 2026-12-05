# Vinpearl / CloudHMS Booking API — Tóm Tắt 4 Mục & 3 Đoạn Code Chuẩn

## 1. Ngôn ngữ & Nền tảng chạy
- **Tool chính**: Viết bằng **Python 3.11** (UI PyQt5, HTTP dùng `curl_cffi` impersonate `chrome124` → fallback `cloudscraper` → `requests.Session`), chạy trên **PC Windows**.
- **Hệ sinh thái kèm theo**: Có Bridge Server (`http://127.0.0.1:8765`, Python) + App Android Companion (Kotlin) nếu cần đẩy sang máy Android thật.

## 2. Những API đã chạy được 100% (Live-verified)
- **Đăng nhập (lấy `accessToken` + `vin3sToken`)**:
  `POST https://booking-identity-api.vinpearl.com/api/frontend/externallogin/login`
- **Lấy danh sách chủ Villa & điểm theo năm (`validYear` 2026/2027, `annualPoint - usedPoint`)**:
  `GET https://premium-api.product.cloudhms.io/mobile-vinpearl/villa-owner`
- **Kiểm tra quỹ Allotment theo khách sạn**:
  `GET https://premium-api.product.cloudhms.io/mobile-vinpearl/villa-owner/property/{property_id}/allotments`
- **Xác thực tính khả dụng của điểm Villa Owner**:
  `POST https://premium-api.product.cloudhms.io/mobile-vinpearl/villa-owner/verify-availability`
- **Quét phòng trống & giá/điểm (Search phòng)**:
  `POST https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/get-multiple-room-availability-with-paging-new`
- **Lấy chi tiết phòng & gói package**:
  `POST https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/get-multiple-room-detail-availability-new`

## 3. Chỗ chết (Lỗi khi gọi request đặt phòng)
- **Endpoint bị chặn**: `POST https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create`
- **HTTP Status**: `400 Bad Request` (không phải 403)
- **Body lỗi thực tế server trả về**:
```json
{
  "isSuccess": false,
  "errors": [
    {
      "code": "1012",
      "message": "Android version not support"
    }
  ]
}
```
- **Ghi chú kỹ thuật**: Dù đã truyền đủ `Authorization`, `Vin3S-Authorization`, `SignatureBtb` và `X-Recaptcha-Token` / `CaptchaToken`, server vẫn chặn ngay ở lỗi `1012` trên kênh Android (và lỗi `1013` App Attest trên kênh iOS) do thiếu hoặc không đạt cổng **Google Play Integrity (`X-Integrity-Token`)**. Kênh Web Vinpearl không hỗ trợ thanh toán bằng `villaPoint`.

## 4. Request đặt phòng thật (URL + Headers + Body)
- **URL**:
```http
POST https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create
```
- **Headers** (vị trí các Token được ghi chú rõ):
```http
User-Agent: VinHMS/vinpearl_experience_android-6.2.3 (Build 2011261972; Android 15; SM-S928U1)
X-App-Platform: android
X-App-Version: 6.2.3
X-Distribution-Channel: 402e1fd7-8d21-4383-9e85-6a18a2aa8844
X-Device-Model: SM-S928U1
X-OS-Version: 15
Accept-Language: vi-VN,vi;q=0.9
Accept: application/json
Content-Type: application/json; charset=UTF-8
Accept-Encoding: gzip, deflate, br
X-Request-Id: <uuid4>
Authorization: Bearer <accessToken>                                      # Token 1 (Identity)
Vin3S-Authorization: https://vin3s.au.auth0.com/api/v2 bearer <vin3sToken> # Token 2 (Vin3S Auth0)
SignatureBtb: {"keysign":"...","signature":"..."}                        # Chữ ký RSA từ payload["signature"]
X-Integrity-Token: <google_play_integrity_token>                         # Token 3 (Bắt buộc để qua lỗi 1012)
X-Recaptcha-Token: <recaptcha_enterprise_token>                          # Fallback nếu không có Integrity
```
*(Không dùng Cookie; xác thực hoàn toàn qua Header token.)*

- **Body JSON thật (build từ live search `VPHL` 2027-03-03 → 2027-03-04)**:
```json
{
  "arrivalDate": "2027-03-03T00:00:00Z",
  "departureDate": "2027-03-04T00:00:00Z",
  "benefitTypeString": "None",
  "distributionChannel": "402e1fd7-8d21-4383-9e85-6a18a2aa8844",
  "propertyCode": "VPHL",
  "propertyId": "9f474bc1-62f4-666b-1c63-7e7330412cfd",
  "reservations": [
    {
      "benefitTypeString": "None",
      "isPackagesSpecified": false,
      "isProfilesSpecified": true,
      "isRoomRatesSpecified": true,
      "isSpecialRequestSpecified": true,
      "profiles": [
        {
          "dbId": "",
          "email": "toanprosimex@gmail.com",
          "firstName": "Xuân Toàn",
          "gender": "other",
          "identityID": "00000000-0000-0000-0000-000000000000",
          "lastName": "Bùi",
          "nationality": "VN",
          "phoneNumber": "+84969061972",
          "profileRefID": "00000000-0000-0000-0000-000000000000",
          "profileType": "Booker",
          "referenceIds": [
            {"name": "phone", "value": "969061972"},
            {"name": "phoneCode", "value": "84"}
          ]
        },
        {
          "dbId": "",
          "email": "toanprosimex@gmail.com",
          "firstName": "Xuân Toàn",
          "gender": "other",
          "identityID": "00000000-0000-0000-0000-000000000000",
          "lastName": "Bùi",
          "nationality": "VN",
          "phoneNumber": "+84969061972",
          "profileRefID": "00000000-0000-0000-0000-000000000000",
          "profileType": "Guest",
          "referenceIds": [
            {"name": "phone", "value": "969061972"},
            {"name": "phoneCode", "value": "84"}
          ]
        }
      ],
      "roomOccupancy": {
        "numberOfAdult": 1,
        "numberOfChild": 0,
        "numberOfInfant": 0
      },
      "roomRates": [
        {
          "allotmentId": "04ed8c78-c5e2-423e-80b6-0313e8396685",
          "ratePlanCode": "VCBBCD",
          "ratePlanRefID": "797d1027-993b-4811-bd10-f407d269642b",
          "roomTypeCode": "TDLN",
          "roomTypeName": "Deluxe Twin",
          "roomTypeRefID": "028a5f95-5816-79c0-4dbe-9bb30b6d5293",
          "stayDate": "2027-03-03T00:00:00Z"
        }
      ],
      "specialRequests": [
        {"requestContent": " ", "requestType": "BookerInstruction"}
      ],
      "totalAmount": {
        "amount": 2424500.0,
        "currencyCode": "VND"
      }
    }
  ],
  "specialRequests": [],
  "villaInfo": {
    "point": 20,
    "stayNight": 1,
    "userEmail": "toanprosimex@gmail.com",
    "userId": "08dbb98b-c4ba-4b17-8fb2-b8e4aa6f451a",
    "villaOwnerId": "022284e2-0342-40f1-a353-418d29b11f17"
  },
  "signature": {
    "timestamp": 1796443180843,
    "nonce": "ecbceb4f-708e-468e-b397-7a081fdc579c",
    "keysign": "FWy9zZVK6nio+By/VYQOgWAfZFCEObmp5zmAvvwzRCUqcWWZFuMfHpd7ZiY0w2IG76g4bDEmAs6RdWUD8tuff9v6gmOAZMccbc0VEeLLeMClyoIrXoPstO7I2grr7wUIqezZ0KXWclZCQL850ega+4FWYpXVvfIHcdrFA0eIlicoiDHdtPcJH5RIiKy9MJlLrPPHyztMbrniLucePiWgEOll5+zgPaVMnZWoaHD3BuCo+kBfCxch22hvvy+idZJWoynjfjnveECEC2jYRoT6SGE7JiNtV71EPhQY1Hr7qYC68vaDtMCIsk3IWFTZktox2b8I1sZIO1xo9mLUR12oPg=="
  }
}
```

---

## 3 Đoạn Code Thật Trong Repo

### Đoạn 1: Hàm gửi request đặt phòng (`BookingRoomAuto/api/booking_service.py`)
```python
def execute_booking(self, payload: Dict[str, Any], captcha_token: Optional[str] = None) -> BookingResult:
    import hashlib
    prop_id = str(payload.get("propertyId", ""))
    arr_date = str(payload.get("arrivalDate", ""))
    hash_src = f"{prop_id}_{arr_date}_{str(uuid.uuid4())}"
    request_hash = hashlib.sha256(hash_src.encode("utf-8")).hexdigest()

    # 1. Lấy X-Integrity-Token từ Bridge (nếu có)
    integrity_token = self.get_integrity_token_from_redfinger(request_hash)

    headers = self.http_client.get_auth_headers()
    headers["X-Request-Id"] = str(uuid.uuid4())

    # Gắn chữ ký RSA SignatureBtb vào Header
    sig_data = payload.get("signature")
    if sig_data:
        headers["SignatureBtb"] = json.dumps(sig_data)

    # 2. Gắn Integrity Token hoặc Captcha Token
    if integrity_token:
        headers["X-Integrity-Token"] = integrity_token
        payload.pop("CaptchaToken", None)
    else:
        token = captcha_token or payload.get("CaptchaToken") or self.captcha_service.get_token()
        if token:
            payload["CaptchaToken"] = token
            headers["X-Recaptcha-Token"] = token

    resp = self.http_client.post(
        url=CREATE_BOOKING_URL,  # https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create
        json=payload,
        headers=headers,
        timeout=12
    )
    res_json = resp.json() if resp else {}
    # Kết quả thực tế khi thiếu X-Integrity-Token:
    # HTTP 400 -> {"isSuccess": false, "errors": [{"code": "1012", "message": "Android version not support"}]}
    return res_json
```

### Đoạn 2: Chỗ xử lý & gắn Token (`BookingRoomAuto/api/auth_service.py` & `api/client.py`)
```python
# 1. Login lấy cặp accessToken + vin3sToken (api/auth_service.py)
payload = {
    "channel": 3,
    "username": username,
    "password": password,
    "deviceId": secrets.token_hex(32),
    "gdpr_optin": True,
    "organization_code": "vinpearl",
    "appPlatform": "android",
    "appVersion": "6.2.3"
}
resp = self.http_client.post(
    url="https://booking-identity-api.vinpearl.com/api/frontend/externallogin/login",
    json=payload,
    headers=self.http_client.base_headers,
    timeout=20
)
data = resp.json().get("data")
self.http_client.set_tokens(data.get("accessToken"), data.get("vin3sToken"))

# 2. Format và gắn Token vào Header (api/client.py)
def set_tokens(self, access_token: Optional[str], vin3s_token: Optional[str] = None):
    self.access_token = access_token
    self.vin3s_token = vin3s_token or access_token

def get_auth_headers(self) -> Dict[str, str]:
    headers = self.base_headers.copy()
    if self.access_token:
        clean_acc = self.access_token.strip()
        if clean_acc.lower().startswith("bearer "):
            clean_acc = clean_acc[7:].strip()
        headers["Authorization"] = f"Bearer {clean_acc}"
    if self.vin3s_token:
        clean_vin = self.vin3s_token.strip()
        if "bearer " in clean_vin.lower():
            clean_vin = clean_vin.split("bearer ")[-1].strip()
        headers["Vin3S-Authorization"] = f"https://vin3s.au.auth0.com/api/v2 bearer {clean_vin}"
    return headers
```

### Đoạn 3: Cấu hình HTTP Client & Header mặc định (`BookingRoomAuto/api/client.py` & `core/device.py`)
```python
# Header mặc định (core/device.py) — không dùng Cookie
def get_base_android_headers() -> Dict[str, str]:
    return {
        "User-Agent": "VinHMS/vinpearl_experience_android-6.2.3 (Build 2011261972; Android 15; SM-S928U1)",
        "X-App-Platform": "android",
        "X-App-Version": "6.2.3",
        "X-Distribution-Channel": "402e1fd7-8d21-4383-9e85-6a18a2aa8844",
        "X-Device-Model": "SM-S928U1",
        "X-OS-Version": "15",
        "Accept-Language": "vi-VN,vi;q=0.9",
        "Accept": "application/json",
        "Content-Type": "application/json; charset=UTF-8",
        "Accept-Encoding": "gzip, deflate, br"
    }

# Cấu hình HTTP Session (api/client.py)
class HttpClient:
    def __init__(self):
        self.base_headers = get_base_android_headers()
        self.access_token: Optional[str] = None
        self.vin3s_token: Optional[str] = None
        self.session = self._create_session()

    def _create_session(self):
        if HAS_CURL_CFFI:
            return cfreq.Session(impersonate="chrome124")
        if HAS_CLOUDSCRAPER:
            return cloudscraper.create_scraper(browser={"browser": "chrome", "platform": "android", "mobile": True})
        s = requests.Session()
        adapter = requests.adapters.HTTPAdapter(pool_connections=100, pool_maxsize=200, max_retries=1)
        s.mount("https://", adapter)
        s.mount("http://", adapter)
        return s
```
