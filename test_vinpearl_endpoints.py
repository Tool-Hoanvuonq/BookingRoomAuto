import requests

endpoints = [
    "https://booking.vinpearl.com/api/booking/create",
    "https://booking.vinpearl.com/api/v1/booking/create",
    "https://booking.vinpearl.com/api/v2/booking/create",
    "https://booking-identity-api.vinpearl.com/api/frontend/booking/create",
    "https://booking-api.vinpearl.com/api/booking/create",
    "https://api-booking.vinpearl.com/api/booking/create",
    "https://api.vinpearl.com/booking/create",
    "https://api.vinpearl.com/vpt/booking/create"
]

for u in endpoints:
    try:
        r = requests.options(u, timeout=5)
        print(f"OPTIONS {u} -> Status: {r.status_code}")
    except Exception as e:
        print(f"OPTIONS {u} -> Err: {e}")
