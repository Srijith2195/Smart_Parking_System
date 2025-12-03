#!/usr/bin/env python3
"""
Test script to verify the exit route functionality
"""

import os
import sys
from dotenv import load_dotenv

# Add the backend directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

# Load environment variables
backend_env_path = os.path.join(os.path.dirname(__file__), 'backend', '.env')
if os.path.exists(backend_env_path):
    load_dotenv(backend_env_path)

def test_exit_route():
    """Test the exit route functionality"""
    print("Testing exit route functionality...")
    
    try:
        # Import required modules
        from backend.app import app
        from backend.mongodb_handler import get_db
        
        # Create a test client
        with app.test_client() as client:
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
                
                # Import the vehicle_exit function
                from backend.mongodb_handler import vehicle_exit_mongo
                
                token_id, bill, slot_id, warning = vehicle_exit_mongo(plate_number)
                print(f"Exit result:")
                print(f"  token_id: {token_id}")
                print(f"  bill: {bill}")
                print(f"  slot_id: {slot_id}")
                print(f"  warning: {warning}")
                
                # Check the condition
                condition_met = token_id is not None and bill is not None and slot_id is not None and not warning
                print(f"Payment page condition met: {condition_met}")
                
                if condition_met:
                    print("✅ Exit route should redirect to payment page!")
                    return True
                else:
                    print("❌ Exit route would NOT redirect to payment page")
                    return False
            else:
                print("No parked vehicles found in database")
                return False
                
    except Exception as e:
        print(f"Error testing exit route: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("Smart Parking System - Exit Route Test")
    print("=" * 50)
    
    if test_exit_route():
        print("\n" + "=" * 50)
        print("✅ Exit route test passed!")
        print("The exit functionality should redirect to the payment page.")
    else:
        print("\n" + "=" * 50)
        print("❌ Exit route test failed!")
        print("There may be an issue with the exit functionality.")