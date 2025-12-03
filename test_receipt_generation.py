#!/usr/bin/env python3
"""
Test script to verify receipt generation functionality
"""

import os
import sys
from datetime import datetime
from flask import Flask, session

# Add the backend directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

def test_receipt_generation():
    """Test the receipt generation functionality"""
    print("Testing receipt generation functionality...")
    
    try:
        # Import required modules
        from backend.app import app
        from backend.mongodb_handler import get_db
        
        # Create a test client
        with app.test_client() as client:
            # Create test payment details
            test_payment_details = {
                'token_id': 'test123',
                'plate_number': 'TEST123',
                'vehicle_type': 'car',
                'entry_time': '2023-01-01 10:00:00',
                'exit_time': '2023-01-01 12:00:00',
                'duration': 120,
                'amount': 60.0,
                'status': 'paid',
                'payment_time': '2023-01-01 12:05:00',
            }
            
            # Set up session with test payment details
            with client.session_transaction() as sess:
                sess['payment_details'] = test_payment_details
            
            # Test accessing the receipt page
            response = client.get('/receipt')
            print(f"Receipt page response status: {response.status_code}")
            
            if response.status_code == 200:
                print("✅ Receipt page accessed successfully!")
                # Check if the response contains expected content
                response_text = response.get_data(as_text=True)
                if 'TEST123' in response_text and '₹60.00' in response_text:
                    print("✅ Receipt content is correct!")
                    return True
                else:
                    print("❌ Receipt content is incorrect")
                    return False
            else:
                print("❌ Failed to access receipt page")
                return False
                
    except Exception as e:
        print(f"Error testing receipt generation: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_download_receipt():
    """Test the receipt download functionality"""
    print("\nTesting receipt download functionality...")
    
    try:
        # Import required modules
        from backend.app import app
        
        # Create a test client
        with app.test_client() as client:
            # Create test payment details
            test_payment_details = {
                'token_id': 'test123',
                'plate_number': 'TEST123',
                'vehicle_type': 'car',
                'entry_time': '2023-01-01 10:00:00',
                'exit_time': '2023-01-01 12:00:00',
                'duration': 120,
                'amount': 60.0,
                'status': 'paid',
                'payment_time': '2023-01-01 12:05:00',
            }
            
            # Set up session with test payment details
            with client.session_transaction() as sess:
                sess['payment_details'] = test_payment_details
            
            # Test downloading the receipt
            response = client.get('/download_receipt')
            print(f"Download receipt response status: {response.status_code}")
            
            if response.status_code == 200:
                print("✅ Receipt downloaded successfully!")
                # Check if the response contains expected content
                response_text = response.get_data(as_text=True)
                if 'TEST123' in response_text and '₹60.00' in response_text:
                    print("✅ Downloaded receipt content is correct!")
                    return True
                else:
                    print("❌ Downloaded receipt content is incorrect")
                    return False
            else:
                print("❌ Failed to download receipt")
                return False
                
    except Exception as e:
        print(f"Error testing receipt download: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("Smart Parking System - Receipt Generation Test")
    print("=" * 50)
    
    success1 = test_receipt_generation()
    success2 = test_download_receipt()
    
    if success1 and success2:
        print("\n" + "=" * 50)
        print("✅ All receipt generation tests passed!")
        print("The receipt generation functionality is working correctly.")
    else:
        print("\n" + "=" * 50)
        print("❌ Some receipt generation tests failed!")
        print("There may be issues with the receipt generation functionality.")