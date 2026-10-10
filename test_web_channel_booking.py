import requests
import json

login_url = "https://booking-identity-api.vinpearl.com/api/frontend/externallogin/login"
username = "Yen64dhhp@yahoo.com.vn"
password = "Chiyen64@"

# Thử với Channel 1 (VPT) và Channel 2 (VP)
for ch in ["2", "1"]:
    resp = requests.post(login_url, headers={
        "Content-Type": "application/json",
        "Origin": "https://vinpearl.com",
        "Referer": "https://vinpearl.com/"
    }, json={"channel": ch, "username": username, "password": password}, timeout=10)
    data = resp.json().get("data", {})
    acc = data.get("accessToken")
    vin3s = data.get("vin3sToken")

    print(f"\n==================== TESTING WITH CHANNEL {ch} ====================")
    endpoints = [
        "https://premium-api.product.cloudhms.io/vinpearl/booking/create",
        "https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create",
        "https://premium-api.product.cloudhms.io/web-vinpearl/booking/create"
    ]

    h = {
        "Accept": "application/json",
        "Content-Type": "application/json; charset=UTF-8",
        "Authorization": f"bearer {acc}",
        "Origin": "https://vinpearl.com",
        "Referer": "https://vinpearl.com/",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    if vin3s:
        h["Vin3S-Authorization"] = f"https://vin3s.au.auth0.com/api/v2 bearer {vin3s}"

    for ep in endpoints:
        r = requests.post(ep, headers=h, json={}, timeout=5)
        print(f"[{ep}] -> {r.status_code} | {r.text[:120]}")
