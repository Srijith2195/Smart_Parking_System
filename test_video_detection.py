#!/usr/bin/env python3
"""
Test script for video-based vehicle and license plate detection
Run this script to test the video detection functionality
"""

import sys
import os
import cv2
import numpy as np
from datetime import datetime

# Add backend directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

try:
    from video_detector import VideoPlateDetector
    print("✅ Video detector imported successfully")
except ImportError as e:
    print(f"❌ Failed to import video detector: {e}")
    print("Make sure you're in the correct directory and all dependencies are installed")
    sys.exit(1)

def test_video_detection():
    """Test video detection with webcam or sample video"""
    print("\n🎥 Testing Video Detection System")
    print("=" * 50)
    
    # Initialize detector
    try:
        detector = VideoPlateDetector()
        print("✅ Video detector initialized successfully")
    except Exception as e:
        print(f"❌ Failed to initialize detector: {e}")
        return False
    
    # Test camera access
    print("\n📹 Testing camera access...")
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("❌ Cannot access camera (index 0)")
        print("Trying camera index 1...")
        cap = cv2.VideoCapture(1)
        
        if not cap.isOpened():
            print("❌ Cannot access any camera")
            print("Make sure a camera is connected and not being used by another application")
            return False
    
    print("✅ Camera accessed successfully")
    
    # Test frame capture
    print("\n📸 Testing frame capture...")
    ret, frame = cap.read()
    
    if not ret or frame is None:
        print("❌ Failed to capture frame")
        cap.release()
        return False
    
    print(f"✅ Frame captured: {frame.shape}")
    
    # Test vehicle detection
    print("\n🚗 Testing vehicle detection...")
    try:
        frame_with_detections, vehicles, plates = detector.detect_vehicles_and_plates(frame)
        
        print(f"✅ Detection completed:")
        print(f"   - Vehicles detected: {len(vehicles)}")
        print(f"   - Plates detected: {len(plates)}")
        
        if vehicles:
            for i, vehicle in enumerate(vehicles):
                print(f"   - Vehicle {i+1}: {vehicle['type']} (confidence: {vehicle['confidence']:.2f})")
        
        if plates:
            for i, plate in enumerate(plates):
                print(f"   - Plate {i+1}: {plate['text']} (confidence: {plate['confidence']:.2f})")
        
    except Exception as e:
        print(f"❌ Detection failed: {e}")
        cap.release()
        return False
    
    # Test video stream (optional)
    print("\n🎬 Would you like to test live video detection? (y/n)")
    choice = input().lower().strip()
    
    if choice == 'y':
        print("Starting live detection...")
        print("Press 'q' to quit, 's' to save frame")
        
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Detect vehicles and plates
                frame_with_detections, vehicles, plates = detector.detect_vehicles_and_plates(frame)
                
                # Draw detection info
                cv2.putText(frame_with_detections, f"Vehicles: {len(vehicles)}", 
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                cv2.putText(frame_with_detections, f"Plates: {len(plates)}", 
                           (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                
                cv2.imshow('Video Detection Test', frame_with_detections)
                
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                elif key == ord('s'):
                    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                    filename = f"test_frame_{timestamp}.jpg"
                    cv2.imwrite(filename, frame_with_detections)
                    print(f"Frame saved: {filename}")
        
        except KeyboardInterrupt:
            print("\nDetection stopped by user")
        finally:
            cv2.destroyAllWindows()
    
    cap.release()
    print("\n✅ Video detection test completed successfully!")
    return True

def test_model_files():
    """Test if required model files exist"""
    print("\n🔍 Checking Model Files")
    print("=" * 30)
    
    models = [
        "models/yolov8_plate.pt",
        "yolov8n.pt"
    ]
    
    all_found = True
    
    for model_path in models:
        full_path = os.path.join(os.path.dirname(__file__), model_path)
        if os.path.exists(full_path):
            size = os.path.getsize(full_path) / (1024 * 1024)  # MB
            print(f"✅ {model_path} - {size:.1f} MB")
        else:
            print(f"❌ {model_path} - Not found")
            all_found = False
    
    return all_found

def test_dependencies():
    """Test if all required dependencies are installed"""
    print("\n📦 Checking Dependencies")
    print("=" * 30)
    
    dependencies = [
        "cv2",
        "numpy", 
        "ultralytics",
        "PIL",
        "torch",
        "torchvision"
    ]
    
    all_installed = True
    
    for dep in dependencies:
        try:
            if dep == "cv2":
                import cv2
            elif dep == "PIL":
                from PIL import Image
            else:
                __import__(dep)
            print(f"✅ {dep}")
        except ImportError:
            print(f"❌ {dep} - Not installed")
            all_installed = False
    
    return all_installed

def main():
    """Main test function"""
    print("🚗 Video Detection System Test")
    print("=" * 40)
    
    # Test dependencies
    deps_ok = test_dependencies()
    if not deps_ok:
        print("\n❌ Some dependencies are missing. Please install them:")
        print("pip install -r requirements.txt")
        return False
    
    # Test model files
    models_ok = test_model_files()
    if not models_ok:
        print("\n❌ Some model files are missing. Please check the model paths.")
        return False
    
    # Test video detection
    detection_ok = test_video_detection()
    
    if detection_ok:
        print("\n🎉 All tests passed! Your video detection system is ready to use.")
        print("\nNext steps:")
        print("1. Run: python backend/app.py")
        print("2. Open: http://localhost:5000")
        print("3. Click: 'Live Video Detection'")
    else:
        print("\n❌ Some tests failed. Please check the errors above.")
    
    return detection_ok

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)
