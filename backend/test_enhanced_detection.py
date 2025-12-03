#!/usr/bin/env python3
"""
Test script for enhanced bike detection and OCR improvements
"""
import os
import sys
import cv2
import time
from pathlib import Path

# Add the backend directory to the path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

try:
    from video_detector import VideoPlateDetector
    from plate_detector import detect_plate
    from ocr_reader import extract_text_from_image
    print("✅ All modules imported successfully")
except ImportError as e:
    print(f"❌ Import error: {e}")
    sys.exit(1)

def test_vehicle_detection():
    """Test vehicle type detection accuracy"""
    print("\n🚗 Testing Vehicle Type Detection...")
    
    detector = VideoPlateDetector()
    
    # Test with sample image (you can replace with actual test images)
    test_images = [
        # Add paths to your test images here
        # ("path/to/car_image.jpg", "car"),
        # ("path/to/bike_image.jpg", "bike"),
    ]
    
    if not test_images:
        print("⚠️  No test images configured. Add image paths to test_images list.")
        return
    
    for image_path, expected_type in test_images:
        if os.path.exists(image_path):
            print(f"\nTesting: {image_path}")
            
            # Read image
            frame = cv2.imread(image_path)
            if frame is not None:
                # Detect vehicles
                _, vehicles, plates = detector.detect_vehicles_and_plates(frame)
                
                if vehicles:
                    detected_type = vehicles[0]['type']
                    confidence = vehicles[0]['confidence']
                    area = vehicles[0].get('area', 'N/A')
                    aspect_ratio = vehicles[0].get('aspect_ratio', 'N/A')
                    
                    print(f"  Expected: {expected_type}")
                    print(f"  Detected: {detected_type} (conf: {confidence:.2f})")
                    print(f"  Area: {area}, Aspect Ratio: {aspect_ratio}")
                    print(f"  ✅ Correct" if detected_type == expected_type else f"  ❌ Incorrect")
                    
                    if plates:
                        print(f"  Plate Text: {plates[0]['text']}")
                else:
                    print("  ❌ No vehicles detected")
            else:
                print(f"  ❌ Could not read image: {image_path}")
        else:
            print(f"  ⚠️  Image not found: {image_path}")

def test_plate_detection():
    """Test license plate detection for cars vs bikes"""
    print("\n🔤 Testing License Plate Detection...")
    
    test_cases = [
        # Add paths to cropped license plate images
        # ("path/to/car_plate.jpg", "car"),
        # ("path/to/bike_plate.jpg", "bike"),
    ]
    
    if not test_cases:
        print("⚠️  No test plate images configured. Add paths to test_cases list.")
        return
    
    for plate_path, vehicle_type in test_cases:
        if os.path.exists(plate_path):
            print(f"\nTesting {vehicle_type} plate: {plate_path}")
            
            # Test direct OCR
            result1 = extract_text_from_image(plate_path, vehicle_type)
            print(f"  Direct OCR: {result1}")
            
            # Test plate detector
            result2, cropped_path = detect_plate(plate_path, vehicle_type)
            print(f"  Plate Detector: {result2}")
            
            if cropped_path and os.path.exists(os.path.join(os.path.dirname(plate_path), cropped_path)):
                print(f"  Cropped saved: {cropped_path}")
        else:
            print(f"  ⚠️  Plate image not found: {plate_path}")

def test_confidence_thresholds():
    """Test different confidence thresholds"""
    print("\n🎯 Testing Detection Confidence Thresholds...")
    
    detector = VideoPlateDetector()
    
    # Print current thresholds
    print("Current confidence thresholds:")
    for vehicle_type, threshold in detector.vehicle_conf_thresholds.items():
        print(f"  {vehicle_type}: {threshold}")
    
    print("\nVehicle class mapping:")
    for class_id, vehicle_type in detector.vehicle_classes.items():
        print(f"  Class {class_id}: {vehicle_type}")

def run_interactive_test():
    """Run interactive test with webcam"""
    print("\n📹 Interactive Test (Press 'q' to quit, 's' to save detection)")
    
    try:
        detector = VideoPlateDetector()
        
        # Try webcam first, fallback to video file
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            print("⚠️  Webcam not available")
            return
        
        print("📷 Webcam opened successfully")
        print("Controls:")
        print("  'q' - Quit")
        print("  's' - Save current detection")
        print("  'c' - Print detection counts")
        
        detection_counts = {"car": 0, "bike": 0}
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Detect vehicles and plates
            frame_with_detections, vehicles, plates = detector.detect_vehicles_and_plates(frame)
            
            # Count detections
            for vehicle in vehicles:
                vehicle_type = vehicle['type']
                if vehicle_type in detection_counts:
                    detection_counts[vehicle_type] += 1
            
            # Draw additional info
            y_offset = 30
            for vehicle in vehicles:
                info = f"{vehicle['type']}: {vehicle['confidence']:.2f} (Area: {vehicle.get('area', 'N/A')})"
                cv2.putText(frame_with_detections, info, (10, y_offset), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                y_offset += 25
            
            # Show detection counts
            counts_text = f"Cars: {detection_counts['car']}, Bikes: {detection_counts['bike']}"
            cv2.putText(frame_with_detections, counts_text, (10, frame.shape[0] - 10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            
            cv2.imshow('Enhanced Vehicle Detection Test', frame_with_detections)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('s'):
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                filename = f"test_detection_{timestamp}.jpg"
                cv2.imwrite(filename, frame_with_detections)
                print(f"💾 Saved: {filename}")
            elif key == ord('c'):
                print(f"Detection counts: {detection_counts}")
        
        cap.release()
        cv2.destroyAllWindows()
        
        print(f"\nFinal detection counts: {detection_counts}")
        
    except Exception as e:
        print(f"❌ Interactive test failed: {e}")

def main():
    """Main test function"""
    print("🔧 Enhanced Vehicle Detection & OCR Test Suite")
    print("=" * 50)
    
    # Test confidence thresholds
    test_confidence_thresholds()
    
    # Test vehicle detection
    test_vehicle_detection()
    
    # Test plate detection
    test_plate_detection()
    
    # Interactive test
    response = input("\nRun interactive webcam test? (y/n): ").lower().strip()
    if response == 'y':
        run_interactive_test()
    
    print("\n✅ Test suite completed!")

if __name__ == "__main__":
    main()