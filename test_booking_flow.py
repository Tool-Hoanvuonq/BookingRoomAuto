import sys
import os
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Add custom_booking_tool to path
sys.path.insert(0, os.path.abspath("custom_booking_tool"))

# pyrefly: ignore [missing-import]
from api.client import HttpClient
# pyrefly: ignore [missing-import]
from api.owner_service import VillaOwnerService
# pyrefly: ignore [missing-import]
from api.booking_service import BookingService
# pyrefly: ignore [missing-import]
from models.hotel import RoomCandidate
# pyrefly: ignore [missing-import]
from models.booking import BookerProfile
import json

# pyrefly: ignore [missing-import]
from api.auth_service import AuthService

def test_flow():
    client = HttpClient()
    auth_service = AuthService(client)
    success, msg, tokens = auth_service.login("s01nguyenth1968@gmail.com", "Vin2026@")
    print(f"Login result: {success} | {msg}")
    owner_service = VillaOwnerService(client)
    booking_service = BookingService(client)

    print("--- 1. Testing Villa Owner Listing ---")
    resp = client.get("https://premium-api.product.cloudhms.io/mobile-vinpearl/villa-owner", params={"isIncludedNextYear": "true"})
    print(f"Status: {resp.status_code}")
    print(f"Raw body: {resp.text[:300]}")
    owners = owner_service.fetch_owners()
    print(f"Fetched {len(owners)} Villa Owners:")
    for o in owners:
        print(f"  Owner: {o.get('fullName') or o.get('email')} | ID: {o.get('id') or o.get('villaOwnerId')}")

    if not owners:
        print("No owners returned.")
        return

    target_owner_id = owners[0].get("id") or owners[0].get("villaOwnerId")

    print("\n--- 2. Testing Verify Availability ---")
    is_valid = booking_service.verify_point_availability(
        arrival_iso="2026-12-09T07:00:00Z",
        villa_owner_id=target_owner_id,
        user_email="s01nguyenth1968@gmail.com",
        point=20,
        stay_night=1
    )
    print(f"Point verification result: {is_valid}")

    print("\n--- 3. Testing Payload Construction ---")
    candidate = RoomCandidate(
        property_id="9f474bc1-62f4-666b-1c63-7e7330412cfd",
        property_code="VPHLCR",
        hotel_name="Vinpearl Resort & Spa Hạ Long",
        room_type_code="DXOV",
        room_type_name="Deluxe Ocean View",
        room_type_ref_id="591765a2-536c-a02b-3ff0-8c2baf514f2e",
        rate_plan_code="VCBBCD",
        rate_plan_ref_id="797d1027-993b-4811-bd10-f407d269642b",
        points_required=20,
        total_amount=2379000.0,
        allotment_id="",
        available_quantity=1,
        stay_dates=["2026-12-09T00:00:00Z"]
    )

    booker = BookerProfile(
        first_name="Van",
        last_name="Le",
        phone="0901234567",
        email="s01nguyenth1968@gmail.com"
    )

    payload = booking_service.build_payload(
        candidate=candidate,
        booker=booker,
        arrival_iso="2026-12-09T00:00:00Z",
        departure_iso="2026-12-10T00:00:00Z",
        user_id="2ab015ad-cb23-43da-a1c3-ba92dc0a93c6",
        villa_owner_id=target_owner_id,
        adults=1,
        children=0,
        rooms=1
    )
    print("Constructed Payload:")
    print(json.dumps(payload, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    test_flow()
