import sys, os
sys.path.insert(0, os.getcwd())
sys.stdout.reconfigure(encoding='utf-8')
import json
import requests
from vinpearl_api_reference import login_vinpearl, get_auth_headers

with open('custom_booking_tool/data/accounts.json', 'r', encoding='utf-8') as f:
    accs = json.load(f)
acc = accs[0]

username = acc['username']
password = acc['password']

print(f"Logging in as {username}...")
tokens = login_vinpearl(username, password)
print("Login successful! User ID:", tokens.get("user_id"), "VG ID:", tokens.get("vg_id"))

headers = get_auth_headers(tokens['access_token'], tokens['vin3s_token'])

print("\n=== 1. GET /mobile-vinpearl/villa-owner?isIncludedNextYear=true ===")
r = requests.get('https://premium-api.product.cloudhms.io/mobile-vinpearl/villa-owner?isIncludedNextYear=true', headers=headers)
print("Status:", r.status_code)
if r.status_code == 200:
    data = r.json()
    with open("villa_owner_res.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(json.dumps(data, indent=2, ensure_ascii=False))

test_endpoints = [
    "https://booking-identity-api.vinpearl.com/api/frontend/userprofile/get-profile",
    "https://booking-identity-api.vinpearl.com/api/frontend/loyalty/get-loyalty-info",
    "https://booking-identity-api.vinpearl.com/api/frontend/member/get-member-info",
]

for url in test_endpoints:
    print(f"\n=== Testing {url} ===")
    res = requests.get(url, headers=headers)
    print(f"Status: {res.status_code}")
    if res.status_code == 200:
        print(json.dumps(res.json(), indent=2, ensure_ascii=False))
    else:
        print(res.text[:200])
