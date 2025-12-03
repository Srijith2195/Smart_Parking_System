#!/usr/bin/env python3
"""
Test script for duplicate parking prevention and proper warning messages
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from mongodb_handler import (
    vehicle_entry_mongo,
    vehicle_exit_mongo,
    get_active,
    ensure_slots_seeded
)

def test_duplicate_prevention():
    """Test duplicate parking prevention functionality"""
    print("🧪 Testing Duplicate Parking Prevention System...")
    print("=" * 60)
    
    # Initialize database
    try:
        ensure_slots_seeded()
        print("✅ Database initialized successfully")
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        return
    
    # Test vehicle details
    test_plate_1 = "ABC123"
    test_plate_2 = "XYZ789"
    vehicle_type = "car"
    
    print(f"\n📝 Test Case 1: Normal entry for vehicle {test_plate_1}")
    token_id, slot_id, warning = vehicle_entry_mongo(test_plate_1, vehicle_type)
    if warning:
        print(f"❌ Unexpected warning: {warning}")
    else:
        print(f"✅ Vehicle {test_plate_1} successfully parked in slot {slot_id} with token {token_id}")
    
    print(f"\n📝 Test Case 2: Attempt duplicate entry for same vehicle {test_plate_1}")
    token_id_2, slot_id_2, warning_2 = vehicle_entry_mongo(test_plate_1, vehicle_type)
    if warning_2:
        print(f"✅ Correctly prevented duplicate parking: {warning_2}")
    else:
        print(f"❌ Duplicate parking was allowed! Token: {token_id_2}, Slot: {slot_id_2}")
    
    print(f"\n📝 Test Case 3: Normal entry for different vehicle {test_plate_2}")
    token_id_3, slot_id_3, warning_3 = vehicle_entry_mongo(test_plate_2, vehicle_type)
    if warning_3:
        print(f"❌ Unexpected warning for different vehicle: {warning_3}")
    else:
        print(f"✅ Vehicle {test_plate_2} successfully parked in slot {slot_id_3} with token {token_id_3}")
    
    print(f"\n📝 Test Case 4: Attempt exit for non-parked vehicle")
    non_existent_plate = "FAKE999"
    exit_token, bill, exit_slot, exit_warning = vehicle_exit_mongo(non_existent_plate)
    if exit_warning:
        print(f"✅ Correctly warned about non-parked vehicle: {exit_warning}")
    else:
        print(f"❌ Exit was allowed for non-parked vehicle! Token: {exit_token}, Bill: {bill}")
    
    print(f"\n📝 Test Case 5: Normal exit for parked vehicle {test_plate_1}")
    exit_token_1, bill_1, exit_slot_1, exit_warning_1 = vehicle_exit_mongo(test_plate_1)
    if exit_warning_1:
        print(f"❌ Unexpected warning for valid exit: {exit_warning_1}")
    else:
        print(f"✅ Vehicle {test_plate_1} successfully exited from slot {exit_slot_1}. Bill: ${bill_1:.2f}")
    
    print(f"\n📝 Test Case 6: Attempt second exit for same vehicle {test_plate_1}")
    exit_token_2, bill_2, exit_slot_2, exit_warning_2 = vehicle_exit_mongo(test_plate_1)
    if exit_warning_2:
        print(f"✅ Correctly prevented duplicate exit: {exit_warning_2}")
    else:
        print(f"❌ Duplicate exit was allowed! Token: {exit_token_2}, Bill: {bill_2}")
    
    print(f"\n📝 Test Case 7: Re-entry after exit should work for {test_plate_1}")
    reentry_token, reentry_slot, reentry_warning = vehicle_entry_mongo(test_plate_1, vehicle_type)
    if reentry_warning:
        print(f"❌ Re-entry prevented unexpectedly: {reentry_warning}")
    else:
        print(f"✅ Vehicle {test_plate_1} successfully re-entered in slot {reentry_slot} with token {reentry_token}")
    
    # Show current active vehicles
    print(f"\n📊 Current Active Vehicles:")
    active_vehicles = get_active()
    if active_vehicles:
        for vehicle in active_vehicles:
            print(f"   🚗 {vehicle['plate_number']} ({vehicle['vehicle_type']}) - Slot: {vehicle['slot_id']} - Token: {vehicle['token_id']}")
    else:
        print("   No active vehicles")
    
    print("\n" + "=" * 60)
    print("🎯 Duplicate Prevention Test Complete!")
    print("Expected results:")
    print("  ✅ Normal entries should succeed")
    print("  ✅ Duplicate entries should be prevented with warning")
    print("  ✅ Exits for non-parked vehicles should show warning")
    print("  ✅ Normal exits should succeed")
    print("  ✅ Duplicate exits should be prevented with warning")
    print("  ✅ Re-entry after exit should work")

if __name__ == "__main__":
    test_duplicate_prevention()