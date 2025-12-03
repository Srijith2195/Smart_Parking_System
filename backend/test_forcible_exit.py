#!/usr/bin/env python3
"""
Test forcible exit functionality to identify the issue
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

print("🧪 Testing Forcible Exit Functionality...")
print("=" * 50)

try:
    from database_config import list_slots, get_active
    from mongodb_handler import vehicle_forcible_exit_mongo
    
    # Check for currently parked vehicles
    active_vehicles = get_active(10)
    print(f"✅ Found {len(active_vehicles)} currently parked vehicles")
    
    if len(active_vehicles) == 0:
        print("⚠️ No vehicles currently parked to test forcible exit")
        print("Let's first park a test vehicle...")
        
        # Park a test vehicle first
        from mongodb_handler import vehicle_entry_mongo
        test_plate = "FORCETEST123"
        test_vehicle_type = "bike"
        
        token_id, slot_id, warning = vehicle_entry_mongo(test_plate, test_vehicle_type)
        if warning:
            print(f"❌ Failed to park test vehicle: {warning}")
        else:
            print(f"✅ Test vehicle {test_plate} parked in slot {slot_id}")
            # Update active vehicles
            active_vehicles = get_active(1)
    
    if len(active_vehicles) > 0:
        # Test forcible exit with first active vehicle
        test_vehicle = active_vehicles[0]
        test_plate = test_vehicle['plate_number']
        
        print(f"\\n🚗 Testing forcible exit for vehicle: {test_plate}")
        
        try:
            token_id, bill, slot_id, warning = vehicle_forcible_exit_mongo(test_plate)
            
            if warning:
                print(f"⚠️ Warning during forcible exit: {warning}")
            elif token_id and slot_id:
                print(f"✅ Forcible exit successful!")
                print(f"   Token ID: {token_id}")
                print(f"   Slot ID: {slot_id}")
                print(f"   Bill Amount: ₹{bill:.2f}")
            else:
                print(f"❌ Forcible exit failed - no response data")
                
        except Exception as exit_error:
            print(f"❌ Error during forcible exit: {exit_error}")
            import traceback
            traceback.print_exc()
    
    else:
        print("❌ No vehicles available for forcible exit testing")

except Exception as e:
    print(f"❌ Critical error during testing: {e}")
    import traceback
    traceback.print_exc()