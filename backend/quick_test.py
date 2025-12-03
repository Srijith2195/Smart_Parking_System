#!/usr/bin/env python3
"""
Simple test script for enhanced license plate detection
"""

import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from video_detector_improved import ImprovedVideoPlateDetector

def main():
    print("🎯 Enhanced License Plate Detection Test")
    print("=" * 50)
    
    # Initialize detector
    detector = ImprovedVideoPlateDetector()
    
    # Find available videos
    test_videos = ['b1.mp4', 'b2.mp4', 'demo.mp4', 'demo2.mp4']
    available_videos = [v for v in test_videos if os.path.exists(v)]
    
    if not available_videos:
        print("❌ No test videos found")
        return
    
    print(f"📹 Found {len(available_videos)} videos to test")
    
    for video in available_videos:
        print(f"\n🎬 Processing: {video}")
        print("-" * 30)
        
        try:
            plates = detector.process_video_file_for_plates(
                video_path=video,
                output_file=f"results_{video.replace('.mp4', '')}.txt",
                max_frames=300  # Limit for faster testing
            )
            
            if plates:
                print(f"✅ SUCCESS: Found {len(plates)} license plates!")
                print("Top detections:")
                for i, plate in enumerate(plates[:3], 1):
                    print(f"  {i}. {plate['text']} (confidence: {plate['confidence']:.3f})")
            else:
                print("❌ No plates detected in this video")
        
        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()