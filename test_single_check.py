import sys
import os
import io
import json

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.abspath("custom_booking_tool"))

# pyrefly: ignore [missing-import]
from api.client import HttpClient
# pyrefly: ignore [missing-import]
from api.auth_service import AuthService
# pyrefly: ignore [missing-import]
from api.search_service import SearchService

def test():
    client = HttpClient()
    auth = AuthService(client)
    success, msg, _ = auth.login("s01nguyenth1968@gmail.com", "Vin2026@")
    print(f"Login: {success} ({msg})")

    search_service = SearchService(client)

    print("\n--- Test Single Check (Valid Hotel & Dates) ---")
    ok, message, candidates = search_service.check_single_room_availability(
        property_code="VPHLCR",
        property_id="9f474bc1-62f4-666b-1c63-7e7330412cfd",
        hotel_name="Vinpearl Resort & Spa Hạ Long",
        arrival_date="2026-12-09",
        departure_date="2026-12-10",
        villa_owner_id="2edde450-63f0-4805-be5b-d4104e6e720f",
        adults=1,
        children=0,
        rooms=1
    )
    print(f"Result OK: {ok}")
    print(f"Message: {message}")
    print(f"Available Rooms Found: {len(candidates)}")
    for c in candidates:
        print(f"  * {c.room_type_name} ({c.room_type_code}) | Rate: {c.rate_plan_code} | Điểm: {c.points_required} | Còn trống: {c.available_quantity} phòng")

if __name__ == "__main__":
    test()
