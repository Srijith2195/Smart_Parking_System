import cv2
import numpy as np
from ultralytics import YOLO
import cv2
import os
from datetime import datetime
import threading
import time
from collections import deque
from ocr_reader import extract_text_from_image

class VideoPlateDetector:
    def __init__(self, plate_model_path=None, vehicle_model_path=None):
        """
        Initialize the video plate detector with YOLO models for vehicle and plate detection
        """
        # Set default paths relative to this file
        if plate_model_path is None:
            plate_model_path = os.path.join(os.path.dirname(__file__), '..', 'models', 'yolov8_plate.pt')
        if vehicle_model_path is None:
            vehicle_model_path = os.path.join(os.path.dirname(__file__), '..', 'yolov8n.pt')
        
        try:
            self.plate_model = YOLO(plate_model_path)
            self.vehicle_model = YOLO(vehicle_model_path)
            print(f"✅ Models loaded successfully:")
            print(f"   - Vehicle model: {vehicle_model_path}")
            print(f"   - Plate model: {plate_model_path}")
        except Exception as e:
            print(f"❌ Error loading YOLO models: {e}")
            print(f"   - Vehicle model path: {vehicle_model_path}")
            print(f"   - Plate model path: {plate_model_path}")
            raise RuntimeError(f"Failed to load YOLO models: {e}")
        
        # Vehicle detection classes (COCO dataset) - Enhanced mapping
        self.vehicle_classes = {
            2: 'car',        # car
            3: 'motorcycle', # motorcycle
            5: 'bus',        # bus
            7: 'truck'       # truck
        }
        
        # Enhanced vehicle classification thresholds
        self.vehicle_conf_thresholds = {
            'car': 0.3,        # Lower threshold for cars (more common)
            'motorcycle': 0.25,  # Lower threshold for bikes (harder to detect)
            'bus': 0.4,
            'truck': 0.4
        }
        
        # Detection tracking
        self.detection_history = deque(maxlen=10)  # Keep last 10 detections
        self.last_detection_time = 0
        self.detection_cooldown = 2.0  # Minimum seconds between detections
        
        # Output directories
        self.output_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), 'static', 'captured_plates'))
        os.makedirs(self.output_dir, exist_ok=True)
        
        self.is_detecting = False
        self.current_frame = None
        
        # Validate models after initialization
        self._validate_models()
        
    def _validate_models(self):
        """Validate that models are properly loaded and functional"""
        try:
            # Test with a small dummy image
            dummy_frame = np.zeros((100, 100, 3), dtype=np.uint8)
            
            # Test vehicle model
            test_vehicle_results = self.vehicle_model(dummy_frame, conf=0.9)  # High conf to avoid detections
            if test_vehicle_results is None or not hasattr(test_vehicle_results, '__len__'):
                raise RuntimeError("Vehicle model validation failed - invalid results")
            
            # Test plate model
            test_plate_results = self.plate_model(dummy_frame, conf=0.9)  # High conf to avoid detections
            if test_plate_results is None or not hasattr(test_plate_results, '__len__'):
                raise RuntimeError("Plate model validation failed - invalid results")
                
            print("✅ Model validation successful")
            
        except Exception as e:
            print(f"❌ Model validation failed: {e}")
            raise RuntimeError(f"Model validation failed: {e}")
        
    def detect_vehicles_and_plates(self, frame):
        """
        Detect vehicles and license plates in a video frame
        Returns: (frame_with_detections, detected_vehicles, detected_plates)
        """
        if frame is None:
            return None, [], []
        
        # Detect vehicles with different confidence thresholds for different vehicle types
        # First try with low confidence to catch bikes
        try:
            vehicle_results = self.vehicle_model(frame, classes=list(self.vehicle_classes.keys()), conf=0.2)
        except Exception as e:
            print(f"Error during vehicle detection: {e}")
            return frame.copy(), [], []
        
        detected_vehicles = []
        detected_plates = []
        
        frame_with_detections = frame.copy()
        
        # Validate results and process vehicle detections with enhanced logic
        if (vehicle_results is not None and 
            hasattr(vehicle_results, '__len__') and 
            len(vehicle_results) > 0 and 
            hasattr(vehicle_results[0], 'boxes') and 
            len(vehicle_results[0].boxes) > 0):
            for box in vehicle_results[0].boxes:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                conf = float(box.conf[0])
                cls = int(box.cls[0])
                
                vehicle_type = self.vehicle_classes.get(cls, 'unknown')
                
                # Apply specific confidence thresholds per vehicle type
                min_conf = self.vehicle_conf_thresholds.get(vehicle_type, 0.5)
                
                if conf >= min_conf and vehicle_type in ['car', 'motorcycle']:
                    # Enhanced vehicle type classification
                    bbox_area = (x2 - x1) * (y2 - y1)
                    aspect_ratio = (x2 - x1) / max((y2 - y1), 1)
                    
                    # Classify based on size and aspect ratio for better accuracy
                    if vehicle_type == 'motorcycle':
                        # Motorcycle detected by YOLO
                        final_type = 'bike'
                    elif vehicle_type == 'car':
                        # Additional checks for misclassified bikes
                        if bbox_area < 15000 and aspect_ratio > 1.5:  # Small and elongated
                            final_type = 'bike'  # Likely a bike misclassified as car
                        else:
                            final_type = 'car'
                    else:
                        final_type = 'car'  # Default for bus/truck
                    
                    # Draw vehicle bounding box
                    color = (0, 255, 0) if final_type == 'car' else (255, 0, 0)
                    cv2.rectangle(frame_with_detections, (x1, y1), (x2, y2), color, 2)
                    cv2.putText(frame_with_detections, f'{final_type}: {conf:.2f}', 
                              (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                    
                    detected_vehicles.append({
                        'bbox': (x1, y1, x2, y2),
                        'type': final_type,
                        'confidence': conf,
                        'area': bbox_area,
                        'aspect_ratio': aspect_ratio
                    })
                    
                    # Detect plates within vehicle region with enhanced padding for bikes
                    padding = 30 if final_type == 'bike' else 20  # More padding for bikes
                    vehicle_roi = frame[max(0, y1-padding):min(frame.shape[0], y2+padding),
                                      max(0, x1-padding):min(frame.shape[1], x2+padding)]
                    
                    if vehicle_roi.size > 0:
                        plate_data = self.detect_plate_in_roi(vehicle_roi, (x1-padding, y1-padding), final_type)
                        if plate_data:
                            detected_plates.extend(plate_data)
        
        return frame_with_detections, detected_vehicles, detected_plates
    
    def detect_plate_in_roi(self, roi, offset=(0, 0), vehicle_type='car'):
        """
        Detect license plates within a region of interest
        """
        if roi.size == 0:
            return []
        
        # Enhanced plate detection for bikes
        try:
            if vehicle_type == 'bike':
                # Use lower confidence threshold for bike plates
                results = self.plate_model(roi, conf=0.15)  # Lower confidence for bike plates
            else:
                results = self.plate_model(roi, conf=0.3)   # Normal confidence for car plates
        except Exception as e:
            print(f"Error during plate detection: {e}")
            return []
        
        plates = []
        
        # Validate results before processing
        if (results is not None and 
            hasattr(results, '__len__') and 
            len(results) > 0 and 
            hasattr(results[0], 'boxes') and 
            len(results[0].boxes) > 0):
            for box in results[0].boxes:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                conf = float(box.conf[0])
                
                # Enhanced filtering for bike plates
                plate_width = x2 - x1
                plate_height = y2 - y1
                plate_area = plate_width * plate_height
                plate_aspect_ratio = plate_width / max(plate_height, 1)
                
                # Accept smaller plates for bikes
                min_area = 500 if vehicle_type == 'bike' else 1000
                min_aspect_ratio = 1.5 if vehicle_type == 'bike' else 2.0
                
                if plate_area >= min_area and plate_aspect_ratio >= min_aspect_ratio:
                    # Adjust coordinates back to full frame
                    abs_x1 = offset[0] + x1
                    abs_y1 = offset[1] + y1
                    abs_x2 = offset[0] + x2
                    abs_y2 = offset[1] + y2
                    
                    # Crop the plate from ROI
                    plate_crop = roi[y1:y2, x1:x2]
                    
                    if plate_crop.size > 0:
                        # Enhanced preprocessing for bike plates before OCR
                        if vehicle_type == 'bike':
                            # Resize small bike plates
                            if plate_height < 40 or plate_width < 100:
                                scale_factor = max(100/plate_width, 40/plate_height, 2.0)
                                new_w = int(plate_width * scale_factor)
                                new_h = int(plate_height * scale_factor)
                                plate_crop = cv2.resize(plate_crop, (new_w, new_h), interpolation=cv2.INTER_CUBIC)
                        
                        # Extract text from plate - pass vehicle type for better OCR
                        plate_text = self.extract_plate_text(plate_crop, vehicle_type)
                        
                        if plate_text and plate_text != "No Plate Detected":
                            plates.append({
                                'bbox': (abs_x1, abs_y1, abs_x2, abs_y2),
                                'text': plate_text,
                                'confidence': conf,
                                'crop': plate_crop,
                                'area': plate_area,
                                'aspect_ratio': plate_aspect_ratio
                            })
        
        return plates
    
    def extract_plate_text(self, plate_crop, vehicle_type='car'):
        """
        Extract text from a license plate crop
        """
        try:
            # Save temporary image for OCR
            temp_path = os.path.join(self.output_dir, f"temp_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.jpg")
            cv2.imwrite(temp_path, plate_crop)
            
            # Extract text with vehicle type context
            plate_text = extract_text_from_image(temp_path, vehicle_type)
            
            # Clean up temp file
            if os.path.exists(temp_path):
                os.remove(temp_path)
            
            return plate_text
        except Exception as e:
            print(f"Error extracting plate text: {e}")
            return "OCR Error"
    
    def process_video_stream(self, video_source=0, display_window=True):
        """
        Process video stream for real-time vehicle and plate detection
        """
        cap = cv2.VideoCapture(video_source)
        
        if not cap.isOpened():
            print(f"Error: Could not open video source {video_source}")
            return
        
        print(f"Starting video detection on source {video_source}")
        print("Press 'q' to quit, 's' to save current frame with detections")
        
        self.is_detecting = True
        
        try:
            while self.is_detecting:
                ret, frame = cap.read()
                if not ret:
                    print("Failed to read frame")
                    break
                
                # Store current frame
                self.current_frame = frame.copy()
                
                # Detect vehicles and plates
                frame_with_detections, vehicles, plates = self.detect_vehicles_and_plates(frame)
                
                # Skip processing if no valid frame
                if frame_with_detections is None:
                    continue
                
                # Draw plate detections
                for plate in plates:
                    x1, y1, x2, y2 = plate['bbox']
                    cv2.rectangle(frame_with_detections, (x1, y1), (x2, y2), (0, 0, 255), 2)
                    cv2.putText(frame_with_detections, f"Plate: {plate['text']}", 
                              (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                
                # Check for new detections
                current_time = time.time()
                if plates and (current_time - self.last_detection_time) > self.detection_cooldown:
                    self.handle_new_detection(vehicles, plates)
                    self.last_detection_time = current_time
                
                # Display frame
                if display_window:
                    cv2.imshow('Vehicle & License Plate Detection', frame_with_detections)
                    
                    key = cv2.waitKey(1) & 0xFF
                    if key == ord('q'):
                        break
                    elif key == ord('s'):
                        self.save_detection_frame(frame_with_detections, vehicles, plates)
                
        except KeyboardInterrupt:
            print("Detection stopped by user")
        finally:
            self.is_detecting = False
            cap.release()
            if display_window:
                cv2.destroyAllWindows()
    
    def handle_new_detection(self, vehicles, plates):
        """
        Handle new vehicle/plate detection
        """
        timestamp = datetime.now()
        
        for vehicle in vehicles:
            for plate in plates:
                detection_data = {
                    'timestamp': timestamp,
                    'vehicle': vehicle,
                    'plate': plate,
                    'frame_saved': False
                }
                
                # Save detection frame and plate crop
                self.save_detection_data(detection_data)
                
                print(f"Detected: {plate['text']} on {vehicle['type']} at {timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
    
    def save_detection_data(self, detection_data):
        """
        Save detection frame and plate crop
        """
        if self.current_frame is None:
            print("Warning: No current frame available for saving detection data")
            return
            
        timestamp_str = detection_data['timestamp'].strftime('%Y%m%d_%H%M%S_%f')
        vehicle = detection_data['vehicle']
        plate = detection_data['plate']
        
        # Save full frame with detections
        frame_filename = f"detection_{timestamp_str}_{vehicle['type']}_{plate['text'].replace(' ', '_')}.jpg"
        frame_path = os.path.join(self.output_dir, frame_filename)
        
        # Draw detections on current frame
        frame_with_detections = self.current_frame.copy()
        
        # Draw vehicle box
        vx1, vy1, vx2, vy2 = vehicle['bbox']
        cv2.rectangle(frame_with_detections, (vx1, vy1), (vx2, vy2), (0, 255, 0), 2)
        cv2.putText(frame_with_detections, f"{vehicle['type']}: {vehicle['confidence']:.2f}", 
                   (vx1, vy1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
        # Draw plate box
        px1, py1, px2, py2 = plate['bbox']
        cv2.rectangle(frame_with_detections, (px1, py1), (px2, py2), (0, 0, 255), 2)
        cv2.putText(frame_with_detections, f"Plate: {plate['text']}", 
                   (px1, py1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        
        # Save frame
        cv2.imwrite(frame_path, frame_with_detections)
        
        # Save plate crop
        plate_filename = f"plate_{timestamp_str}_{plate['text'].replace(' ', '_')}.jpg"
        plate_path = os.path.join(self.output_dir, plate_filename)
        cv2.imwrite(plate_path, plate['crop'])
        
        detection_data['frame_saved'] = True
        detection_data['frame_path'] = frame_path
        detection_data['plate_path'] = plate_path
        
        # Add to history
        self.detection_history.append(detection_data)
    
    def save_detection_frame(self, frame, vehicles, plates):
        """
        Manually save current detection frame
        """
        timestamp = datetime.now()
        timestamp_str = timestamp.strftime('%Y%m%d_%H%M%S')
        
        filename = f"manual_save_{timestamp_str}.jpg"
        filepath = os.path.join(self.output_dir, filename)
        
        cv2.imwrite(filepath, frame)
        print(f"Frame saved: {filepath}")
    
    def generate_frames(self, video_source=0):
        """
        Generate frames for Flask video streaming
        """
        cap = cv2.VideoCapture(video_source)
        
        if not cap.isOpened():
            print(f"Error: Could not open video source {video_source}")
            return
            
        # Set camera properties for better performance
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)
            
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    print("Failed to read frame from camera")
                    break
                    
                # Store current frame
                self.current_frame = frame.copy()
                
                # Only do detection if detection is active
                if self.is_detecting:
                    # Detect vehicles and plates
                    frame_with_detections, vehicles, plates = self.detect_vehicles_and_plates(frame)
                    
                    # Skip processing if no valid frame
                    if frame_with_detections is None:
                        frame_with_detections = frame
                        
                    # Draw plate detections
                    for plate in plates:
                        x1, y1, x2, y2 = plate['bbox']
                        cv2.rectangle(frame_with_detections, (x1, y1), (x2, y2), (0, 0, 255), 2)
                        cv2.putText(frame_with_detections, f"Plate: {plate['text']}", 
                                  (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                else:
                    # Just show the raw frame if detection is not active
                    frame_with_detections = frame
                
                # Add status text
                status_text = "DETECTING" if self.is_detecting else "STANDBY"
                cv2.putText(frame_with_detections, status_text, (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0) if self.is_detecting else (0, 0, 255), 2)
                
                # Encode frame to JPEG
                ret, buffer = cv2.imencode('.jpg', frame_with_detections, [cv2.IMWRITE_JPEG_QUALITY, 80])
                if ret:
                    frame_bytes = buffer.tobytes()
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                           
        except Exception as e:
            print(f"Error in generate_frames: {e}")
        finally:
            cap.release()

    def stop_detection(self):
        """
        Stop video detection
        """
        self.is_detecting = False
    
    def get_recent_detections(self, limit=5):
        """
        Get recent detection data
        """
        return list(self.detection_history)[-limit:]

# Global detector instance
detector = VideoPlateDetector()

def start_video_detection(video_source=0):
    """
    Start video detection in a separate thread
    """
    def detection_thread():
        detector.process_video_stream(video_source, display_window=True)
    
    thread = threading.Thread(target=detection_thread, daemon=True)
    thread.start()
    return thread

def stop_video_detection():
    """
    Stop video detection
    """
    detector.stop_detection()

def get_detector_status():
    """
    Get current detector status
    """
    return {
        'is_detecting': detector.is_detecting,
        'recent_detections': detector.get_recent_detections(),
        'detection_count': len(detector.detection_history)
    }
