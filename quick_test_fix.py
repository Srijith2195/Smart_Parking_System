#!/usr/bin/env python3
"""
Quick test to verify the fix for vehicle exit detection
"""

import os
import sys

# Add the backend directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

def test_exit_function():
    """Test that the exit function works correctly"""
    print("Testing vehicle exit function...")
    
    try:
        # Import required modules
        from backend.mongodb_handler import get_db, vehicle_exit_mongo
        
        # Check if we have any parked vehicles
        db = get_db()
        parked_vehicles = list(db.parking_records.find({"status": "IN"}))
        
        print(f"Found {len(parked_vehicles)} parked vehicles in database:")
        for i, vehicle in enumerate(parked_vehicles[:3]):  # Show first 3
            print(f"  {i+1}. Plate: {vehicle.get('plate_number')}, Slot: {vehicle.get('slot_id')}")
        
        if parked_vehicles:
            # Test the exit function directly with a real plate number
            plate_number = parked_vehicles[0].get('plate_number')
            print(f"\nTesting exit for plate: {plate_number}")
            
            token_id, bill, slot_id, warning = vehicle_exit_mongo(plate_number)
            print(f"Exit result:")
            print(f"  token_id: {token_id}")
            print(f"  bill: {bill}")
            print(f"  slot_id: {slot_id}")
            print(f"  warning: {warning}")
            
            # Check the condition for payment page
            condition_met = token_id is not None and bill is not None and slot_id is not None and not warning
            print(f"Payment page condition met: {condition_met}")
            
            if condition_met:
                print("✅ Exit function works correctly and should redirect to payment page!")
                return True
            else:
                print("❌ Exit function has issues")
                return False
        else:
            print("No parked vehicles found in database")
            return False
            
    except Exception as e:
        print(f"Error testing exit function: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("Smart Parking System - Quick Exit Function Test")
    print("=" * 50)
    
    if test_exit_function():
        print("\n" + "=" * 50)
        print("✅ Exit function test passed!")
        print("The exit functionality should redirect to the payment page.")
    else:
        print("\n" + "=" * 50)
        print("❌ Exit function test failed!")
        print("There may be an issue with the exit functionality.")