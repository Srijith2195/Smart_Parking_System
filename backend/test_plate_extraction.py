#!/usr/bin/env python3
"""
Enhanced License Plate Detection and Extraction Test Script
This script demonstrates how to extract number plates from videos
"""

import os
import sys

# Add backend directory to path
backend_path = os.path.join(os.path.dirname(__file__), 'backend')
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

try:
    import video_detector_improved
    from video_detector_improved import ImprovedVideoPlateDetector, detect_plates_from_video
    print("✅ Enhanced video detector imported successfully")
except ImportError as e:
    print(f"❌ Failed to import video detector: {e}")
    print("Make sure you're in the correct directory and all dependencies are installed")
    sys.exit(1)

def test_video_plate_extraction():
    """Test license plate extraction from available video files"""
    
    print("\n🚗 Enhanced License Plate Detection Test")
    print("=" * 60)
    
    # List of video files to test
    test_videos = [
        'b1.mp4',           # Bike video 1
        'b2.mp4',           # Bike video 2
        'demo.mp4',         # Demo video
        'demo2.mp4',        # Demo video 2
        'demo3.mp4',        # Demo video 3
        'demo4.mp4'         # Demo video 4
    ]
    
    found_videos = []
    for video in test_videos:
        if os.path.exists(video):
            found_videos.append(video)
    
    if not found_videos:
        print("❌ No test videos found in current directory")
        print("Available video files should be: b1.mp4, b2.mp4, demo.mp4, etc.")
        return False
    
    print(f"📹 Found {len(found_videos)} video files to test")
    
    # Test each video
    all_results = {}
    
    for i, video_path in enumerate(found_videos, 1):
        print(f"\n📺 Testing video {i}/{len(found_videos)}: {video_path}")
        print("-" * 50)
        
        try:
            # Process video with output file
            output_file = f"plates_{os.path.splitext(video_path)[0]}.txt"
            
            # Detect plates from video
            detected_plates = detect_plates_from_video(
                video_path=video_path,
                output_file=output_file,
                max_frames=500  # Limit frames for faster testing
            )
            
            all_results[video_path] = detected_plates
            
            if detected_plates:
                print(f"✅ Successfully detected {len(detected_plates)} unique license plates")
                print("Top 3 detections:")
                for j, plate in enumerate(detected_plates[:3], 1):
                    print(f"  {j}. {plate['text']} (confidence: {plate['confidence']:.3f})")
            else:
                print("❌ No license plates detected")
        
        except Exception as e:
            print(f"❌ Error processing {video_path}: {e}")
            all_results[video_path] = []
    
    # Print overall summary
    print("\n" + "=" * 70)
    print("OVERALL TEST RESULTS")
    print("=" * 70)
    
    total_unique_plates = set()
    for video, plates in all_results.items():
        plate_texts = [p['text'] for p in plates]
        total_unique_plates.update(plate_texts)
        print(f"{video:<20} | {len(plates):2d} plates detected")
    
    print("-" * 70)
    print(f"Total unique plates across all videos: {len(total_unique_plates)}")
    
    if total_unique_plates:
        print("\nAll detected license plates:")
        for plate in sorted(total_unique_plates):
            print(f"  • {plate}")
    
    print("=" * 70)
    
    return len(total_unique_plates) > 0

def test_live_camera_detection():
    """Test live camera detection"""
    print("\n📷 Testing Live Camera Detection")
    print("=" * 50)
    print("This will start live camera detection for 30 seconds")
    print("Make sure you have a camera connected and license plates visible")
    
    try:
        input("Press Enter to start live detection (or Ctrl+C to skip)...")
        
        from video_detector_improved import detect_plates_from_camera
        
        print("🎥 Starting live detection for 30 seconds...")
        print("Show license plates to the camera!")
        
        detected_plates = detect_plates_from_camera(
            camera_index=0,
            duration_seconds=30
        )
        
        print(f"\n✅ Live detection completed!")
        print(f"Detected {len(detected_plates)} license plates:")
        
        for i, plate in enumerate(detected_plates, 1):
            print(f"  {i}. {plate['text']} (confidence: {plate['confidence']:.3f})")
    
    except KeyboardInterrupt:
        print("⏭️ Skipping live camera test")
    except Exception as e:
        print(f"❌ Live camera test failed: {e}")

def test_enhanced_preprocessing():
    """Test the enhanced image preprocessing"""
    print("\n🖼️ Testing Enhanced Image Preprocessing")
    print("=" * 50)
    
    try:
        detector = ImprovedVideoPlateDetector()
        
        # Find a video to test preprocessing on
        test_video = None
        for video in ['b1.mp4', 'demo.mp4', 'b2.mp4']:
            if os.path.exists(video):
                test_video = video
                break
        
        if not test_video:
            print("❌ No test video available for preprocessing test")
            return
        
        print(f"📹 Testing preprocessing on: {test_video}")
        
        import cv2
        cap = cv2.VideoCapture(test_video)
        
        if cap.isOpened():
            # Read first frame
            ret, frame = cap.read()
            if ret:
                # Detect plates
                _, _, plates = detector.detect_vehicles_and_plates(frame)
                
                if plates:
                    plate = plates[0]  # Take first plate
                    print(f"✅ Found plate for preprocessing test: {plate['text']}")
                    
                    # Test preprocessing
                    original_crop = plate['crop']
                    enhanced_crop = detector.preprocess_plate_image(original_crop)
                    
                    # Save both versions for comparison
                    cv2.imwrite('original_plate_crop.jpg', original_crop)
                    cv2.imwrite('enhanced_plate_crop.jpg', enhanced_crop)
                    
                    print("💾 Saved comparison images:")
                    print("  • original_plate_crop.jpg")
                    print("  • enhanced_plate_crop.jpg")
                    
                else:
                    print("❌ No plates found in first frame for preprocessing test")
            
            cap.release()
        
    except Exception as e:
        print(f"❌ Preprocessing test failed: {e}")

def main():
    """Main test function"""
    print("🎯 Enhanced License Plate Detection System Test")
    print("=" * 60)
    print("This script tests the enhanced number plate detection capabilities")
    print("=" * 60)
    
    # Test 1: Video file processing
    success = test_video_plate_extraction()
    
    # Test 2: Enhanced preprocessing
    test_enhanced_preprocessing()
    
    # Test 3: Live camera (optional)
    try:
        response = input("\n❓ Would you like to test live camera detection? (y/n): ").lower()
        if response.startswith('y'):
            test_live_camera_detection()
    except KeyboardInterrupt:
        print("\n⏭️ Skipping live camera test")
    
    print(f"\n🏁 Testing completed!")
    if success:
        print("✅ System is working correctly - license plates detected successfully!")
    else:
        print("❌ No license plates were detected - check video files and models")

if __name__ == "__main__":
    main()