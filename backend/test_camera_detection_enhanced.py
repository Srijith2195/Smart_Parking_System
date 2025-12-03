#!/usr/bin/env python3
"""
Enhanced Camera Detection Test with OCR Results Display
This script tests the camera-based detection system and shows detailed OCR results.
"""

import cv2
import sys
import os
import time
from collections import Counter

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from video_detector import VideoPlateDetector

def main():
    """Enhanced camera detection test with OCR analysis"""
    print("🎯 Enhanced Vehicle & License Plate Detection with OCR")
    print("=" * 60)
    
    # Initialize detector
    print("📋 Initializing detection models...")
    try:
        detector = VideoPlateDetector()
        print("✅ Detection models loaded successfully!")
    except Exception as e:
        print(f"❌ Error loading models: {e}")
        return
    
    # Test camera access
    print("\n📹 Testing camera access...")
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("❌ Error: Could not access camera. Please check:")
        print("   - Camera is connected and not being used by another app")
        print("   - Camera permissions are granted")
        return
    
    print("✅ Camera access successful!")
    
    # Get camera resolution
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = int(cap.get(cv2.CAP_PROP_FPS))
    print(f"📐 Camera resolution: {width}x{height} @ {fps}fps")
    
    print("\n🚀 Starting enhanced detection with OCR analysis...")
    print("Instructions:")
    print("  - Hold a vehicle image or license plate in front of the camera")
    print("  - Make sure license plates are clearly visible")
    print("  - Press 'q' to quit and see detailed OCR analysis")
    print("  - Press 's' to save current detection")
    print("  - Press SPACE to pause/resume")
    
    detection_count = 0
    ocr_results = []
    paused = False
    frame_with_detections = None
    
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
                detection_time = (time.time() - start_time) * 1000
                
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
                        
                        # Process OCR results
                        for i, plate in enumerate(plates):
                            plate_text = plate.get('text', 'No Text')
                            confidence = plate.get('confidence', 0.0)
                            bbox = plate.get('bbox', (0, 0, 0, 0))
                            
                            print(f"🔍 Plate {i+1}: '{plate_text}' (detection conf: {confidence:.2f})\"")
                            
                            # Store OCR result for analysis
                            ocr_results.append({
                                'text': plate_text,
                                'confidence': confidence,
                                'bbox': bbox,
                                'timestamp': time.time()
                            })
                            
                            # Show OCR result on frame
                            x1, y1, x2, y2 = bbox
                            text_y = max(y1 - 30, 20)
                            cv2.putText(frame_with_detections, f"OCR: {plate_text}", 
                                      (x1, text_y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
                        
                        detection_count += len(plates)
                    
                    # Add pause indicator
                    if paused:
                        cv2.putText(frame_with_detections, "PAUSED - Press SPACE to resume", 
                                  (10, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                    
                    cv2.imshow('Enhanced Vehicle & License Plate Detection', frame_with_detections)
            
            # Handle keyboard input
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q'):
                print("\n🛑 Detection stopped by user")
                break
            elif key == ord('s'):
                if not paused and frame_with_detections is not None:
                    filename = f"enhanced_detection_{int(time.time())}.jpg"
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
        
        # Detailed OCR Analysis
        print(f"\n📊 Enhanced Detection Summary:")
        print("=" * 50)
        print(f"   Total plates detected: {detection_count}")
        print(f"   Unique OCR results: {len(ocr_results)}")
        print(f"   Saved images location: {detector.output_dir}")
        
        if ocr_results:
            print(f"\n📋 Detailed OCR Analysis:")
            print("-" * 40)
            
            # Group similar results
            text_groups = {}
            for result in ocr_results:
                text = result['text']
                if text not in text_groups:
                    text_groups[text] = []
                text_groups[text].append(result)
            
            # Display grouped results
            for i, (text, detections) in enumerate(text_groups.items(), 1):
                print(f"\n{i}. OCR Text: '{text}'")
                print(f"   Detected {len(detections)} times")
                avg_conf = sum(d['confidence'] for d in detections) / len(detections)
                print(f"   Average confidence: {avg_conf:.2f}")
                
                # Analyze text quality
                if text and text != 'No Text':
                    print(f"   Text analysis:")
                    print(f"     - Length: {len(text)} characters")
                    print(f"     - Alphanumeric: {'Yes' if text.isalnum() else 'No'}")
                    letters = ''.join([c for c in text if c.isalpha()])
                    numbers = ''.join([c for c in text if c.isdigit()])
                    print(f"     - Letters: '{letters}' ({len(letters)})")
                    print(f"     - Numbers: '{numbers}' ({len(numbers)})")
                    
                    # Suggest improvements
                    if len(text) < 4:
                        print(f"     ⚠️  Warning: Text too short, may be incomplete")
                    if not text.isalnum():
                        print(f"     ⚠️  Warning: Contains non-alphanumeric characters")
                else:
                    print(f"     ❌ No text extracted - OCR failed")
        
        print(f"\n🎯 OCR Success Rate:")
        successful_ocr = len([r for r in ocr_results if r['text'] and r['text'] != 'No Text'])
        if ocr_results:
            success_rate = (successful_ocr / len(ocr_results)) * 100
            print(f"   {successful_ocr}/{len(ocr_results)} successful ({success_rate:.1f}%)")
        else:
            print("   No OCR attempts made")
        
        print(f"\n📝 Recommendations:")
        if successful_ocr < len(ocr_results) * 0.8:  # Less than 80% success
            print("   - Try better lighting conditions")
            print("   - Hold license plates closer to camera")
            print("   - Ensure plates are not blurry or at angles")
            print("   - Clean camera lens")
        else:
            print("   - OCR performance is good!")
            print("   - Ready for integration with web interface")
        
        print(f"\n✅ Enhanced test completed!")

if __name__ == "__main__":
    main()