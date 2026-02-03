import sys
import os

# Add backend to path
sys.path.append(os.path.join(os.getcwd(), 'backend'))

import mongodb_handler as db
from app import generate_payment_qr

def verify_parking_status():
    print("Testing get_parking_status()...")
    try:
        slots, total = db.get_parking_status()
        print(f"Total vehicles: {total}")
        if not slots:
            print("No slots returned (might need seeding or empty DB).")
        else:
            first_slot = slots[0]
            print(f"Slot structure: {first_slot}")
            if 'available' in first_slot:
                print("✅ 'available' field found in slot status!")
            else:
                print("❌ 'available' field MISSING in slot status!")
    except Exception as e:
        print(f"❌ Error in get_parking_status: {e}")

def verify_qr_generation():
    print("\nTesting generate_payment_qr()...")
    try:
        filename = generate_payment_qr(100.0, "TEST-CAR-123", "TOKEN-001")
        print(f"Generated QR filename: {filename}")
        filepath = os.path.join("backend", "static", "uploads", filename)
        if os.path.exists(filepath):
             print(f"✅ QR code file created at {filepath}")
        else:
             print(f"❌ QR code file NOT found at {filepath}")
    except Exception as e:
        print(f"❌ Error in generate_payment_qr: {e}")

if __name__ == "__main__":
    verify_parking_status()
    verify_qr_generation()

    print("\nTesting get_event_by_id()...")
    # This might fail if the token doesn't exist, but verifies the function is callable
    try:
        from database_config import get_event_by_id
        res = get_event_by_id("non_existent_token")
        print(f"✅ get_event_by_id called successfully (Result: {res})")
    except Exception as e:
        print(f"❌ Error calling get_event_by_id: {e}")
