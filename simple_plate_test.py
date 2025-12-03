#!/usr/bin/env python3
"""
Simple test for plate detection functionality
"""

import os
import sys
import cv2
import numpy as np

# Add the backend directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

def create_test_image():
    """Create a simple test image with text for plate detection"""
    # Create a simple test image with text
    test_img = np.ones((200, 400, 3), dtype=np.uint8) * 255
    cv2.putText(test_img, "TN12AB1234", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    
    # Create uploads directory if it doesn't exist
    uploads_dir = os.path.join(os.path.dirname(__file__), 'backend', 'static', 'uploads')
    os.makedirs(uploads_dir, exist_ok=True)
    
    test_img_path = os.path.join(uploads_dir, "test_plate.jpg")
    cv2.imwrite(test_img_path, test_img)
    print(f"Created test image at: {test_img_path}")
    return test_img_path

def test_plate_detection():
    """Test the plate detection functionality"""
    print("Testing plate detection functionality...")
    
    try:
        # Import required modules
        from backend.plate_detector import detect_plate
        from backend.app import detect_plate_from_any
        
        # Create a test image
        test_image_path = create_test_image()
        
        print(f"\nTesting plate detection on: {os.path.basename(test_image_path)}")
        
        # Test detect_plate function
        plate_text, cropped_file = detect_plate(test_image_path)
        print(f"  detect_plate result: {plate_text}")
        print(f"  Cropped file: {cropped_file}")
        
        # Test detect_plate_from_any function
        plate_text2, cropped_file2 = detect_plate_from_any(test_image_path)
        print(f"  detect_plate_from_any result: {plate_text2}")
        print(f"  Cropped file: {cropped_file2}")
        
        return True
        
    except Exception as e:
        print(f"Error testing plate detection: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("Smart Parking System - Simple Plate Detection Test")
    print("=" * 50)
    
    if test_plate_detection():
        print("\n" + "=" * 50)
        print("✅ Plate detection test completed!")
    else:
        print("\n" + "=" * 50)
        print("❌ Plate detection test failed!")