import sys
import io
import json
import requests

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

subdomains = [
    "booking-hotel-api",
    "booking-cart-api",
    "booking-order-api",
    "booking-payment-api",
    "booking-promotion-api",
    "booking-voucher-api",
    "booking-identity-api",
    "booking-vpt-api",
    "vpt-hotel-api",
    "vpt-order-api",
    "vpt-cart-api",
    "vpt-payment-api"
]

endpoints = [
    "/booking/create",
    "/order/create",
    "/orders/create",
    "/cart/create",
    "/booking",
    "/order",
    "/orders",
    "/cart",
    "/vpt/booking/create",
    "/vpt/order/create",
    "/availability/rooms",
    "/hotels/get-hotel-full-infos",
    "/swagger",
    "/swagger/v1/swagger.json",
    "/api-docs"
]

print("Probing Vinpearl Web API subdomains & endpoints...")

for sub in subdomains:
    base_url = f"https://{sub}.vinpearl.com"
    try:
        r = requests.get(base_url, timeout=3)
        print(f"\n[Domain: {base_url}] -> HTTP {r.status_code}")
    except Exception as e:
        # Domain might not exist or connection failed
        continue

    for ep in endpoints:
        u = base_url + ep
        try:
            r_ep = requests.options(u, timeout=2)
            if r_ep.status_code in [200, 204, 400, 401, 405]:
                print(f"  -> Found endpoint (OPTIONS {r_ep.status_code}): {u}")
        except Exception:
            pass
