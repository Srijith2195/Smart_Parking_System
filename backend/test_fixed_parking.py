#!/usr/bin/env python3
"""
Test the fixed reserve_specific_slot function
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

print("🧪 Testing Fixed Vehicle Parking Process...")
print("=" * 50)

try:
    from database_config import list_slots, reserve_specific_slot
    
    # Get available slots
    all_slots = list_slots()
    available_compact = [s for s in all_slots if s.get('is_available') and s.get('slot_type') == 'COMPACT']
    available_standard = [s for s in all_slots if s.get('is_available') and s.get('slot_type') == 'STANDARD']
    
    print(f"✅ Available COMPACT slots: {len(available_compact)}")
    print(f"✅ Available STANDARD slots: {len(available_standard)}")
    
    if len(available_compact) > 0:
        # Test bike parking with compact slot
        test_slot = available_compact[0]['slot_number']
        test_plate = "TESTFIX123"
        test_vehicle_type = "bike"
        
        print(f"\\n🏍️ Testing bike reservation for slot {test_slot}")
        token_id, assigned_slot, warning = reserve_specific_slot(test_plate, test_vehicle_type, test_slot)
        
        if warning:
            print(f"⚠️ Warning: {warning}")
        elif token_id and assigned_slot:
            print(f"✅ SUCCESS! Bike parking fixed!")
            print(f"   Token ID: {token_id}")
            print(f"   Assigned Slot: {assigned_slot}")
        else:
            print(f"❌ Still failing - no token or slot assigned")
    else:
        print("⚠️ No compact slots available for testing")
    
    if len(available_standard) > 0:
        # Test car parking with standard slot
        test_slot_car = available_standard[0]['slot_number']
        test_plate_car = "TESTCAR456"
        test_vehicle_type_car = "car"
        
        print(f"\\n🚗 Testing car reservation for slot {test_slot_car}")
        token_id_car, assigned_slot_car, warning_car = reserve_specific_slot(test_plate_car, test_vehicle_type_car, test_slot_car)
        
        if warning_car:
            print(f"⚠️ Warning: {warning_car}")
        elif token_id_car and assigned_slot_car:
            print(f"✅ SUCCESS! Car parking working!")
            print(f"   Token ID: {token_id_car}")
            print(f"   Assigned Slot: {assigned_slot_car}")
        else:
            print(f"❌ Car parking failed - no token or slot assigned")
    else:
        print("⚠️ No standard slots available for car testing")

except Exception as e:
    print(f"❌ Error during testing: {e}")
    import traceback
    traceback.print_exc()