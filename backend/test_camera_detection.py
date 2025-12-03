#!/usr/bin/env python3
"""
Test Camera Detection for Vehicle and License Plate Recognition
This script tests the camera-based detection system for vehicles and license plates.
"""

import cv2
import sys
import os

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from video_detector import VideoPlateDetector
import time

def test_camera_detection():
    """Test camera detection with laptop camera
    
    Returns:
        tuple: (success: bool, detector: VideoPlateDetector or None)
    """
    print("🎥 Testing Camera-Based Vehicle & License Plate Detection")
    print("=" * 60)
    
    # Initialize detector
    print("📋 Initializing detection models...")
    try:
        detector = VideoPlateDetector()
        print("✅ Detection models loaded successfully!")
    except Exception as e:
        print(f"❌ Error loading models: {e}")
        print("\n🔧 Troubleshooting tips:")
        print("   1. Ensure YOLO model files exist:")
        print("      - ../models/yolov8_plate.pt (for license plate detection)")
        print("      - ../yolov8n.pt (for vehicle detection)")
        print("   2. Install/update required dependencies:")
        print("      pip install ultralytics torch torchvision")
        print("   3. Check model file permissions and paths")
        return False, None
    
    # Test camera access
    print("\n📹 Testing camera access...")
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("❌ Error: Could not access camera. Please check:")
        print("   - Camera is connected and not being used by another app")
        print("   - Camera permissions are granted")
        return False, None
    
    print("✅ Camera access successful!")
    
    # Get camera resolution
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = int(cap.get(cv2.CAP_PROP_FPS))
    print(f"📐 Camera resolution: {width}x{height} @ {fps}fps")
    
    print("\n🚀 Starting real-time detection...")
    print("Instructions:")
    print("  - Hold a vehicle image or toy car in front of the camera")
    print("  - Make sure license plates are clearly visible")
    print("  - Press 'q' to quit")
    print("  - Press 's' to save current detection")
    print("  - Press SPACE to pause/resume")
    
    detection_count = 0
    paused = False
    frame_with_detections = None  # Initialize variable
    
    try:
        while True:
            if not paused:
                ret, frame = cap.read()
                if not ret:
                    print("❌ Failed to read frame from camera")
                    break
                
                # Perform detection
                start_time = time.time()
                frame_with_detections, vehicles, plates = detector.detect_vehicles_and_plates(frame)
                detection_time = (time.time() - start_time) * 1000  # Convert to milliseconds
                
                # Display results
                if frame_with_detections is not None:
                    # Add detection info overlay
                    cv2.putText(frame_with_detections, f"Detections: {detection_count}", 
                              (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    cv2.putText(frame_with_detections, f"Processing: {detection_time:.1f}ms", 
                              (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    
                    if vehicles:
                        cv2.putText(frame_with_detections, f"Vehicles: {len(vehicles)}", 
                                  (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
                    
                    if plates:
                        cv2.putText(frame_with_detections, f"Plates: {len(plates)}", 
                                  (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                        
                        # Print detected plates to console with OCR results
                        for i, plate in enumerate(plates):
                            plate_text = plate.get('text', 'No Text')
                            confidence = plate.get('confidence', 0.0)
                            bbox = plate.get('bbox', (0, 0, 0, 0))
                            
                            print(f"🔍 Plate {i+1}: '{plate_text}' (detection conf: {confidence:.2f}, bbox: {bbox})")
                            
                            # Show OCR result on frame
                            x1, y1, x2, y2 = bbox
                            text_y = max(y1 - 30, 20)  # Position text above the plate box
                            cv2.putText(frame_with_detections, f"OCR: {plate_text}", 
                                      (x1, text_y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
                        
                        detection_count += len(plates)
                    
                    # Add pause indicator
                    if paused:
                        cv2.putText(frame_with_detections, "PAUSED - Press SPACE to resume", 
                                  (10, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                    
                    cv2.imshow('Vehicle & License Plate Detection - Test', frame_with_detections)
            
            # Handle keyboard input
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q'):
                print("\n🛑 Detection stopped by user")
                break
            elif key == ord('s'):
                if not paused and 'frame_with_detections' in locals() and frame_with_detections is not None:
                    filename = f"test_detection_{int(time.time())}.jpg"
                    filepath = os.path.join(detector.output_dir, filename)
                    cv2.imwrite(filepath, frame_with_detections)
                    print(f"💾 Saved detection frame: {filename}")
            elif key == ord(' '):  # Space bar
                paused = not paused
                print(f"⏸️  Detection {'paused' if paused else 'resumed'}")
    
    except KeyboardInterrupt:
        print("\n🛑 Detection interrupted by user")
    except Exception as e:
        print(f"\n❌ Error during detection: {e}")
    finally:
        cap.release()
        cv2.destroyAllWindows()
        
        print(f"\n📊 Detection Summary:")
        print(f"   Total plates detected: {detection_count}")
        print(f"   Saved images location: {detector.output_dir}")
        
    return True, detector

def analyze_detection_results(detector):
    """Analyze the detection results from saved images"""
    print("\n📊 Analyzing Detection Results...")
    print("=" * 50)
    
    recent_detections = detector.get_recent_detections()
    
    if not recent_detections:
        print("📜 No recent detections to analyze")
        return
    
    print(f"📁 Found {len(recent_detections)} recent detections:")
    print()
    
    for i, detection in enumerate(recent_detections):
        print(f"Detection {i+1}:")
        print(f"  🕰️ Timestamp: {detection['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Vehicle info
        vehicle = detection['vehicle']
        print(f"  🚗 Vehicle: {vehicle['type'].upper()} (confidence: {vehicle['confidence']:.2f})")
        print(f"      Bounding box: {vehicle['bbox']}")
        print(f"      Area: {vehicle.get('area', 'N/A')} pixels")
        
        # Plate info with OCR results
        plate = detection['plate']
        plate_text = plate.get('text', 'No Text Extracted')
        print(f"  🔲 License Plate: '{plate_text}'")
        print(f"      Detection confidence: {plate['confidence']:.2f}")
        print(f"      Bounding box: {plate['bbox']}")
        print(f"      Area: {plate.get('area', 'N/A')} pixels")
        print(f"      Aspect ratio: {plate.get('aspect_ratio', 'N/A'):.2f}")
        
        # OCR Analysis
        if plate_text and plate_text != 'No Text Extracted':
            print(f"  📝 OCR Analysis:")
            print(f"      Raw text: '{plate_text}'")
            print(f"      Length: {len(plate_text)} characters")
            print(f"      Alphanumeric: {'Yes' if plate_text.isalnum() else 'No'}")
            
            # Character breakdown
            letters = ''.join([c for c in plate_text if c.isalpha()])
            numbers = ''.join([c for c in plate_text if c.isdigit()])
            if letters or numbers:
                print(f"      Letters: '{letters}' ({len(letters)})")
                print(f"      Numbers: '{numbers}' ({len(numbers)})")
        else:
            print(f"  ⚠️ OCR Warning: No text extracted from plate")
        
        # File paths
        if detection.get('frame_saved'):
            print(f"  📁 Saved files:")
            if 'frame_path' in detection:
                print(f"      Frame: {os.path.basename(detection['frame_path'])}")
            if 'plate_path' in detection:
                print(f"      Plate crop: {os.path.basename(detection['plate_path'])}")
        
        print("-" * 40)
    
    # Summary statistics
    successful_ocr = sum(1 for d in recent_detections 
                        if d['plate'].get('text') and d['plate']['text'] != 'No Text Extracted')
    
    print(f"\n📊 Summary Statistics:")
    print(f"  Total detections: {len(recent_detections)}")
    print(f"  Successful OCR: {successful_ocr}/{len(recent_detections)} ({successful_ocr/len(recent_detections)*100:.1f}%)")
    
    vehicle_types = [d['vehicle']['type'] for d in recent_detections]
    from collections import Counter
    type_counts = Counter(vehicle_types)
    print(f"  Vehicle types detected:")
    for vtype, count in type_counts.items():
        print(f"    {vtype}: {count}")

def test_image_detection():
    """Test detection on a static image"""
    print("\n🖼️  Testing static image detection...")
    
    # You can add a test image here
    test_image_path = input("Enter path to test image (or press Enter to skip): ").strip()
    
    if not test_image_path or not os.path.exists(test_image_path):
        print("📝 Skipping static image test")
        return
    
    try:
        detector = VideoPlateDetector()
        
        # Read and process image
        frame = cv2.imread(test_image_path)
        if frame is None:
            print("❌ Could not read image")
            return
        
        print(f"📐 Image size: {frame.shape[1]}x{frame.shape[0]}")
        
        # Detect vehicles and plates
        start_time = time.time()
        frame_with_detections, vehicles, plates = detector.detect_vehicles_and_plates(frame)
        detection_time = (time.time() - start_time) * 1000
        
        print(f"⏱️  Processing time: {detection_time:.1f}ms")
        print(f"🚗 Vehicles found: {len(vehicles)}")
        print(f"🔍 Plates found: {len(plates)}")
        
        # Display results with OCR text
        for i, vehicle in enumerate(vehicles):
            print(f"   Vehicle {i+1}: {vehicle['type']} (confidence: {vehicle['confidence']:.2f})")
        
        for i, plate in enumerate(plates):
            plate_text = plate.get('text', 'No Text')
            confidence = plate.get('confidence', 0.0)
            print(f"   Plate {i+1}: '{plate_text}' (confidence: {confidence:.2f})")
        
        # Show result
        if frame_with_detections is not None:
            cv2.imshow('Static Image Detection Result', frame_with_detections)
            print("Press any key to close the result window...")
            cv2.waitKey(0)
            cv2.destroyAllWindows()
        
    except Exception as e:
        print(f"❌ Error in static image detection: {e}")

def main():
    """Main test function"""
    print("🎯 Vehicle & License Plate Detection Test Suite")
    print("=" * 60)
    
    # Test camera detection
    camera_success, detector = test_camera_detection()
    
    if camera_success and detector:
        # Analyze detection results
        analyze_detection_results(detector)
        
        # Test static image detection
        test_image_detection()
    
    print("\n✅ Test completed!")
    print("\nNext steps:")
    print("  1. If detection works well, integrate with Flask app")
    print("  2. Test with different vehicle types (cars, bikes)")
    print("  3. Test with various lighting conditions")
    print("  4. Fine-tune detection parameters if needed")

if __name__ == "__main__":
    main()