#!/usr/bin/env python3
"""
Test script to verify plate detection functionality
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

def test_plate_detection():
    """Test the plate detection functionality"""
    print("Testing plate detection functionality...")
    
    try:
        # Import required modules
        from backend.plate_detector import detect_plate
        from backend.app import detect_plate_from_any
        
        # Look for test images in the uploads directory
        uploads_dir = os.path.join(os.path.dirname(__file__), 'backend', 'static', 'uploads')
        if not os.path.exists(uploads_dir):
            print("Uploads directory not found")
            return False
            
        # Get list of image files
        image_files = [f for f in os.listdir(uploads_dir) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
        
        if not image_files:
            print("No test images found in uploads directory")
            # Create a simple test image
            import numpy as np
            import cv2
            
            # Create a simple test image with text
            test_img = np.ones((200, 400, 3), dtype=np.uint8) * 255
            cv2.putText(test_img, "TEST123", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 0, 0), 3)
            
            test_img_path = os.path.join(uploads_dir, "test_plate.jpg")
            cv2.imwrite(test_img_path, test_img)
            image_files = ["test_plate.jpg"]
            print("Created test image for testing")
        
        print(f"Found {len(image_files)} test images")
        
        # Test each image
        for image_file in image_files[:3]:  # Test first 3 images
            image_path = os.path.join(uploads_dir, image_file)
            print(f"\nTesting image: {image_file}")
            
            # Test detect_plate function
            plate_text, cropped_file = detect_plate(image_path)
            print(f"  detect_plate result: {plate_text}, cropped_file: {cropped_file}")
            
            # Test detect_plate_from_any function
            plate_text2, cropped_file2 = detect_plate_from_any(image_path)
            print(f"  detect_plate_from_any result: {plate_text2}, cropped_file: {cropped_file2}")
            
        return True
        
    except Exception as e:
        print(f"Error testing plate detection: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("Smart Parking System - Plate Detection Test")
    print("=" * 50)
    
    if test_plate_detection():
        print("\n" + "=" * 50)
        print("✅ Plate detection test completed!")
    else:
        print("\n" + "=" * 50)
        print("❌ Plate detection test failed!")