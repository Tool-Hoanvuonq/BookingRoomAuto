import requests
import json
import base64

login_url = "https://booking-identity-api.vinpearl.com/api/frontend/externallogin/login"
username = "Yen64dhhp@yahoo.com.vn"
password = "Chiyen64@"

base_headers = {
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8",
    "Content-Type": "application/json; charset=UTF-8",
    "Origin": "https://vinpearl.com",
    "Referer": "https://vinpearl.com/",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

for ch in ["1", "2", "3"]:
    payload = {
        "channel": ch,
        "username": username,
        "password": password
    }
    resp = requests.post(login_url, headers=base_headers, json=payload, timeout=10)
    print(f"\n--- Channel {ch} -> Status: {resp.status_code} ---")
    data = resp.json().get("data", {})
    acc = data.get("accessToken", "")
    if acc:
        parts = acc.split(".")
        if len(parts) >= 2:
            body = base64.b64decode(parts[1] + "==").decode('utf-8', errors='ignore')
            print(f"JWT Claims: {body}")
    else:
        print(f"Errors: {resp.json().get('errors')}")
