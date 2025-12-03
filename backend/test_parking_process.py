#!/usr/bin/env python3
"""
Test vehicle parking process to identify issues
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

print("🧪 Testing Vehicle Parking Process...")
print("=" * 50)

try:
    # Import necessary modules
    from database_config import list_slots, vehicle_entry_mongo
    
    print("✅ Step 1: Database modules imported successfully")
    
    # Check available slots
    all_slots = list_slots()
    available_slots = [s for s in all_slots if s.get('is_available', False)]
    compact_slots = [s for s in available_slots if s.get('slot_type') == 'COMPACT']
    standard_slots = [s for s in available_slots if s.get('slot_type') == 'STANDARD']
    
    print(f"✅ Step 2: Slot Status Check")
    print(f"   Total slots: {len(all_slots)}")
    print(f"   Available slots: {len(available_slots)}")
    print(f"   Available COMPACT slots: {len(compact_slots)}")
    print(f"   Available STANDARD slots: {len(standard_slots)}")
    
    if len(compact_slots) > 0:
        print(f"   Sample COMPACT slot: {compact_slots[0]['slot_number']}")
    
    # Test bike parking (should use compact slots)
    test_plate = "TEST123BIKE"
    test_vehicle_type = "bike"
    
    print(f"\n🏍️ Step 3: Testing bike parking ({test_plate})")
    try:
        token_id, slot_id, warning = vehicle_entry_mongo(test_plate, test_vehicle_type)
        
        if warning:
            print(f"⚠️ Warning during parking: {warning}")
        elif token_id and slot_id:
            print(f"✅ Bike parking successful!")
            print(f"   Token ID: {token_id}")
            print(f"   Assigned Slot: {slot_id}")
        else:
            print(f"❌ Bike parking failed - no token or slot assigned")
            
    except Exception as e:
        print(f"❌ Error during bike parking: {e}")
        import traceback
        traceback.print_exc()
    
    # Test car parking (should use standard slots)
    test_plate_car = "TEST456CAR"
    test_vehicle_type_car = "car"
    
    print(f"\n🚗 Step 4: Testing car parking ({test_plate_car})")
    try:
        token_id_car, slot_id_car, warning_car = vehicle_entry_mongo(test_plate_car, test_vehicle_type_car)
        
        if warning_car:
            print(f"⚠️ Warning during car parking: {warning_car}")
        elif token_id_car and slot_id_car:
            print(f"✅ Car parking successful!")
            print(f"   Token ID: {token_id_car}")
            print(f"   Assigned Slot: {slot_id_car}")
        else:
            print(f"❌ Car parking failed - no token or slot assigned")
            
    except Exception as e:
        print(f"❌ Error during car parking: {e}")
        import traceback
        traceback.print_exc()
    
    print(f"\n🎯 Test Summary:")
    print(f"   Compact slots available: {len(compact_slots) > 0}")
    print(f"   Standard slots available: {len(standard_slots) > 0}")
    print(f"   Database connection: Working")
    
except Exception as e:
    print(f"❌ Critical error during testing: {e}")
    import traceback
    traceback.print_exc()