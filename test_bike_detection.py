#!/usr/bin/env python3
"""
Test script specifically for bike number plate detection
"""

import cv2
import sys
import os
from datetime import datetime

# Add backend directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

try:
    from video_detector_improved import ImprovedVideoPlateDetector
    print("✅ Video detector imported successfully")
except ImportError as e:
    print(f"❌ Failed to import video detector: {e}")
    sys.exit(1)

def test_bike_video_detection(video_path):
    """Test bike video detection"""
    print(f"\n🎥 Testing Bike Video Detection: {video_path}")
    print("=" * 60)
    
    # Initialize detector
    try:
        detector = ImprovedVideoPlateDetector()
        print("✅ Video detector initialized successfully")
    except Exception as e:
        print(f"❌ Failed to initialize detector: {e}")
        return False
    
    # Open video
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        print(f"❌ Could not open video: {video_path}")
        return False
    
    print(f"✅ Video opened successfully")
    
    # Get video properties
    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total_frames / fps if fps > 0 else 0
    
    print(f"📊 Video info: {total_frames} frames, {fps:.1f} FPS, {duration:.1f}s duration")
    
    # Test detection on multiple frames
    frame_count = 0
    detections = 0
    vehicles_detected = 0
    plates_detected = 0
    
    # Test first 100 frames or until video ends
    max_frames = min(100, total_frames)
    
    print(f"\n🔍 Testing detection on first {max_frames} frames...")
    
    while frame_count < max_frames:
        ret, frame = cap.read()
        if not ret:
            break
        
        frame_count += 1
        
        # Process every 5th frame to speed up testing
        if frame_count % 5 == 0:
            try:
                frame_with_detections, vehicles, plates = detector.detect_vehicles_and_plates(frame)
                
                if vehicles:
                    vehicles_detected += 1
                    print(f"Frame {frame_count}: Found {len(vehicles)} vehicles")
                    for vehicle in vehicles:
                        print(f"  - {vehicle['type']} (confidence: {vehicle['confidence']:.2f})")
                
                if plates:
                    plates_detected += 1
                    detections += 1
                    print(f"Frame {frame_count}: Found {len(plates)} plates")
                    for plate in plates:
                        print(f"  - Plate: '{plate['text']}' (confidence: {plate['confidence']:.2f})")
                        
            except Exception as e:
                print(f"❌ Error processing frame {frame_count}: {e}")
    
    cap.release()
    
    # Summary
    print(f"\n📈 Detection Summary:")
    print(f"  - Frames processed: {frame_count}")
    print(f"  - Frames with vehicles: {vehicles_detected}")
    print(f"  - Frames with plates: {plates_detected}")
    print(f"  - Total plate detections: {detections}")
    
    if detections == 0:
        print("\n❌ No number plates detected! This indicates the issue.")
        return False
    else:
        print(f"\n✅ Successfully detected {detections} number plates!")
        return True

def test_single_frame_detection(video_path, frame_number=50):
    """Test detection on a specific frame"""
    print(f"\n🖼️ Testing Single Frame Detection (Frame {frame_number})")
    print("=" * 50)
    
    detector = ImprovedVideoPlateDetector()
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        print(f"❌ Could not open video: {video_path}")
        return False
    
    # Jump to specific frame
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
    ret, frame = cap.read()
    
    if not ret:
        print(f"❌ Could not read frame {frame_number}")
        cap.release()
        return False
    
    print(f"✅ Frame {frame_number} captured: {frame.shape}")
    
    # Save frame for inspection
    frame_filename = f"bike_frame_{frame_number}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
    cv2.imwrite(frame_filename, frame)
    print(f"💾 Frame saved as: {frame_filename}")
    
    # Test detection
    try:
        frame_with_detections, vehicles, plates = detector.detect_vehicles_and_plates(frame)
        
        print(f"\n🔍 Detection Results:")
        print(f"  - Vehicles found: {len(vehicles)}")
        print(f"  - Plates found: {len(plates)}")
        
        if vehicles:
            for i, vehicle in enumerate(vehicles):
                print(f"  - Vehicle {i+1}: {vehicle['type']} (confidence: {vehicle['confidence']:.2f})")
        
        if plates:
            for i, plate in enumerate(plates):
                print(f"  - Plate {i+1}: '{plate['text']}' (confidence: {plate['confidence']:.2f})")
                
                # Save plate crop
                plate_filename = f"bike_plate_{i+1}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
                cv2.imwrite(plate_filename, plate['crop'])
                print(f"    💾 Plate crop saved as: {plate_filename}")
        else:
            print("  ❌ No plates detected on this frame")
        
        # Save frame with detections
        detection_filename = f"bike_detection_{frame_number}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        cv2.imwrite(detection_filename, frame_with_detections)
        print(f"💾 Detection frame saved as: {detection_filename}")
        
    except Exception as e:
        print(f"❌ Detection error: {e}")
        cap.release()
        return False
    
    cap.release()
    return len(plates) > 0

def main():
    """Main test function"""
    print("🏍️ Bike Number Plate Detection Test")
    print("=" * 50)
    
    # Test both bike videos
    bike_videos = ['b1.mp4', 'b2.mp4']
    
    for video in bike_videos:
        if os.path.exists(video):
            print(f"\n🎬 Testing video: {video}")
            success = test_bike_video_detection(video)
            
            if not success:
                print(f"\n🔍 Testing specific frame from {video}...")
                test_single_frame_detection(video, 50)
        else:
            print(f"❌ Video file not found: {video}")
    
    print("\n🏁 Test completed!")

if __name__ == "__main__":
    main()
