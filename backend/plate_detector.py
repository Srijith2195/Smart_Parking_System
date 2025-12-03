import os
import cv2
from datetime import datetime
from ultralytics import YOLO
from ocr_reader import extract_text_from_image

# Load YOLOv8 custom model with absolute path
# Prefer HF pre-trained license plate model for accuracy
try:
    model = YOLO("keremberke/yolov8s-license-plate")
except Exception:
    _BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
    _PLATE_MODEL_PATH = os.path.join(_BASE_DIR, "models", "yolov8_plate.pt")
    model = YOLO(_PLATE_MODEL_PATH)

def detect_plate(image_path, vehicle_type='car'):
    img = cv2.imread(image_path)
    if img is None:
        return "Image Read Error", None

    # Try different confidence thresholds based on vehicle type
    if vehicle_type.lower() in ['bike', 'motorcycle', 'motorbike']:
        # Lower confidence for bike plates (harder to detect)
        results = model(image_path, conf=0.15)
    else:
        # Normal confidence for car plates
        results = model(image_path, conf=0.25)
    
    boxes = results[0].boxes.xyxy

    if len(boxes) == 0:
        return "No Plate Detected", None

    # Find the best plate detection (largest area)
    best_box = None
    best_area = 0
    best_confidence = 0
    
    for i, box in enumerate(boxes):
        x1, y1, x2, y2 = map(int, box)
        area = (x2 - x1) * (y2 - y1)
        confidence = float(results[0].boxes.conf[i]) if results[0].boxes.conf is not None else 0.0
        
        if confidence > best_confidence:
            best_confidence = confidence
            best_area = area
            best_box = box
    
    if best_box is None:
        return "No Plate Detected", None
    
    x1, y1, x2, y2 = map(int, best_box)
    cropped = img[y1:y2, x1:x2]
    
    # Ensure minimum size for processing
    if cropped.shape[0] < 20 or cropped.shape[1] < 40:
        return "Plate Too Small", None

    plate_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), 'static', 'cropped'))
    os.makedirs(plate_dir, exist_ok=True)

    filename = f"plate_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
    cropped_path = os.path.join(plate_dir, filename)
    cv2.imwrite(cropped_path, cropped)

    # Pass vehicle type to OCR for better processing
    plate_number = extract_text_from_image(cropped_path, vehicle_type)
    rel_cropped_path = os.path.relpath(cropped_path, start=os.path.dirname(__file__))
    return plate_number, rel_cropped_path
