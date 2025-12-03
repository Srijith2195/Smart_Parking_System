#!/usr/bin/env python3
"""
Vehicle Detection System Requirements Checker
This script checks if all required packages and models are available.
"""

import sys
import importlib
import os

def check_package(package_name, import_name=None):
    """Check if a package is installed"""
    if import_name is None:
        import_name = package_name
    
    try:
        importlib.import_module(import_name)
        print(f"✅ {package_name}: Installed")
        return True
    except ImportError:
        print(f"❌ {package_name}: Not installed")
        return False

def check_camera_access():
    """Check if camera is accessible"""
    try:
        import cv2
        cap = cv2.VideoCapture(0)
        if cap.isOpened():
            ret, frame = cap.read()
            cap.release()
            if ret and frame is not None:
                print("✅ Camera: Accessible")
                return True
            else:
                print("❌ Camera: Can open but cannot read frames")
                return False
        else:
            print("❌ Camera: Cannot access (check permissions/usage)")
            return False
    except Exception as e:
        print(f"❌ Camera: Error - {e}")
        return False

def check_model_files():
    """Check if YOLO model files exist"""
    models_to_check = [
        ("YOLOv8 General Model", "yolov8n.pt"),
        ("License Plate Model", "models/yolov8_plate.pt")
    ]
    
    all_found = True
    for model_name, path in models_to_check:
        if os.path.exists(path):
            print(f"✅ {model_name}: Found")
        else:
            print(f"❌ {model_name}: Not found at {path}")
            all_found = False
    
    return all_found

def main():
    """Main requirements check"""
    print("🔍 Vehicle Detection System Requirements Check")
    print("=" * 50)
    
    # Check required packages
    required_packages = [
        ("OpenCV", "cv2"),
        ("NumPy", "numpy"),
        ("Ultralytics YOLO", "ultralytics"),
        ("PaddleOCR", "paddleocr"),
        ("Flask", "flask"),
        ("PyMongo", "pymongo"),
    ]
    
    print("\n📦 Checking Python Packages:")
    package_status = []
    for package_name, import_name in required_packages:
        status = check_package(package_name, import_name)
        package_status.append(status)
    
    print("\n📹 Checking Camera Access:")
    camera_ok = check_camera_access()
    
    print("\n🤖 Checking Model Files:")
    models_ok = check_model_files()
    
    print("\n" + "=" * 50)
    print("📋 Summary:")
    
    if all(package_status):
        print("✅ All required packages are installed")
    else:
        print("❌ Some packages are missing")
        print("\nTo install missing packages, run:")
        print("pip install opencv-python ultralytics paddleocr flask pymongo numpy")
    
    if camera_ok:
        print("✅ Camera is accessible")
    else:
        print("❌ Camera access issue - check permissions or if another app is using it")
    
    if models_ok:
        print("✅ Model files are available")
    else:
        print("❌ Some model files are missing")
        print("Note: YOLOv8 models will be downloaded automatically on first use")
    
    if all(package_status) and camera_ok:
        print("\n🚀 System is ready for vehicle detection!")
        print("\nNext steps:")
        print("1. Run: python test_camera_detection.py")
        print("2. Or start the Flask app: python app.py")
    else:
        print("\n⚠️  System is not ready. Please resolve the issues above.")
    
    return all(package_status) and camera_ok

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)