import json
import requests

with open("custom_booking_tool/data/session_tokens.json", "r", encoding="utf-8") as f:
    tokens = json.load(f)

acc = tokens["access_token"]
vin = tokens["vin3s_token"]

url = "https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create"

# Also check other potential create booking URLs
urls = [
    ("Main create", "https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create"),
    ("New create", "https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create-new"),
    ("Booking create v2", "https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create-v2"),
    ("Villa owner booking", "https://premium-api.product.cloudhms.io/mobile-vinpearl/villa-owner/booking/create"),
]

import sys
sys.path.insert(0, ".")
from test_matrix import base_payload

headers_options = [
    (
        "Exact Flows headers",
        {
            "user-agent": "VinHMS/vinpearl_experience_android-6.2.2",
            "x-app-platform": "android",
            "x-device-model": "Redmi 23078RKD5C",
            "accept": "application/json",
            "content-type": "application/json; charset=UTF-8",
            "accept-language": "vi-VN",
            "authorization": f"bearer {acc}",
            "vin3s-authorization": f"https://vin3s.au.auth0.com/api/v2 bearer {vin}"
        }
    ),
    (
        "iOS User-Agent headers",
        {
            "user-agent": "VinHMS/vinpearl_experience_ios-6.2.2",
            "x-app-platform": "ios",
            "x-device-model": "iPhone15,2",
            "accept": "application/json",
            "content-type": "application/json; charset=UTF-8",
            "accept-language": "vi-VN",
            "authorization": f"bearer {acc}",
            "vin3s-authorization": f"https://vin3s.au.auth0.com/api/v2 bearer {vin}"
        }
    ),
    (
        "Web headers",
        {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "accept": "application/json",
            "content-type": "application/json; charset=UTF-8",
            "accept-language": "vi-VN,vi;q=0.9,en-US;q=0.8",
            "authorization": f"bearer {acc}",
            "vin3s-authorization": f"https://vin3s.au.auth0.com/api/v2 bearer {vin}"
        }
    )
]

for url_name, u in urls:
    for h_name, h in headers_options:
        try:
            r = requests.post(u, json=base_payload, headers=h, timeout=10)
            print(f"[{url_name}] [{h_name}] -> HTTP {r.status_code} | {r.text[:200]}")
        except Exception as e:
            print(f"[{url_name}] [{h_name}] -> Err: {e}")
