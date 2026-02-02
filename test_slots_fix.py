import sys
import os

# Add backend to path
sys.path.append(os.path.join(os.getcwd(), 'backend'))

import mongodb_handler as db

def verify_list_available_slots():
    print("Testing list_available_slots()...")
    
    # Test for "car" (standard)
    print("\n1. Testing vehicle_type='car' (expect 'standard' slots):")
    try:
        slots = db.list_available_slots("car")
        print(f"Found {len(slots)} available slots for 'car'.")
        if len(slots) > 0:
            print(f"Sample slot: {slots[0]}")
            if slots[0]['slot_type'] == 'STANDARD':
                print("✅ Correctly returned STANDARD slots for 'car'.")
            else:
                print(f"❌ Returned {slots[0]['slot_type']} slots instead of STANDARD.")
        else:
            print("⚠️ No slots found. Ensure DB is seeded and slots are not full.")
            # Check what slots ARE there
            all_slots = db.list_slots()
            available = [s for s in all_slots if s['is_available']]
            print(f"Total available slots in DB: {len(available)}")
            
    except Exception as e:
        print(f"❌ Error testing 'car': {e}")
        import traceback
        traceback.print_exc()

    # Test for "motorcycle" (compact)
    print("\n2. Testing vehicle_type='motorcycle' (expect 'compact' slots):")
    try:
        slots = db.list_available_slots("motorcycle")
        print(f"Found {len(slots)} available slots for 'motorcycle'.")
        if len(slots) > 0:
            if slots[0]['slot_type'] == 'COMPACT':
                print("✅ Correctly returned COMPACT slots for 'motorcycle'.")
            else:
                 print(f"❌ Returned {slots[0]['slot_type']} slots instead of COMPACT.")
    except Exception as e:
        print(f"❌ Error testing 'motorcycle': {e}")

if __name__ == "__main__":
    # Ensure DB is connected/seeded first
    try:
        print("Ensuring slots seeded...")
        db.ensure_slots_seeded()
    except Exception as e:
        print(f"DB Init Warning: {e}")
        
    verify_list_available_slots()
