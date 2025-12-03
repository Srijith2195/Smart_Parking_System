# backend/yolo_detector.py
import cv2
from ultralytics import YOLO

# Load YOLOv8 model once
_model = None

def load_yolo_detector(model_path="yolov8n.pt"):
    global _model
    if _model is None:
        _model = YOLO(model_path)
    return _model

def detect_objects(frame):
    """Run YOLO detection on a frame, return detections list"""
    global _model
    if _model is None:
        load_yolo_detector()

    results = _model.predict(source=frame, save=False, verbose=False)
    detections = []
    for result in results:
        for box in result.boxes:
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            conf = float(box.conf[0])
            cls = int(box.cls[0])
            label = _model.names[cls]
            detections.append({
                "bbox": [x1, y1, x2, y2],
                "confidence": conf,
                "class": label
            })
    return detections
