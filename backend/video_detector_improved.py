import cv2
import numpy as np
import easyocr
import re
import os
import queue
import threading
from datetime import datetime
from mongodb_handler import store_vehicle_image, store_plate_image
from yolo_detector import load_yolo_detector, detect_objects

# ---------------- CONFIG ---------------- #
CONFIG = {
    "vehicle_classes": ["car", "motorbike", "bus", "truck"],
    "plate_class": ["license-plate"],
    "vehicle_conf": 0.3,
    "plate_conf": 0.3,
    "cooldown_time": 5,   # seconds
    "ocr_min_chars": 6,
    "ocr_max_chars": 10,
}
# --------------------------------------- #

# Load YOLO models
vehicle_detector = load_yolo_detector("models/yolov8n.pt")
plate_detector = load_yolo_detector("models/license_plate_detector.pt")

# EasyOCR reader
reader = easyocr.Reader(['en'])

# Background MongoDB writer
db_queue = queue.Queue()

def db_worker():
    while True:
        task = db_queue.get()
        if task is None:
            break
        func, args = task
        try:
            func(*args)
        except Exception as e:
            print(f"[DB ERROR] {e}")
        db_queue.task_done()

db_thread = threading.Thread(target=db_worker, daemon=True)
db_thread.start()

# ---------------- UTILITIES ---------------- #
def clean_plate_text(text):
    """Cleans OCR output to fit plate format."""
    cleaned = re.sub(r'[^A-Z0-9]', '', text.upper())
    if CONFIG["ocr_min_chars"] <= len(cleaned) <= CONFIG["ocr_max_chars"]:
        return cleaned
    return None

def compute_iou(box1, box2):
    """Computes IoU between two bounding boxes."""
    x1, y1, w1, h1 = box1
    x2, y2, w2, h2 = box2
    xi1, yi1 = max(x1, x2), max(y1, y2)
    xi2, yi2 = min(x1 + w1, x2 + w2), min(y1 + h1, y2 + h2)
    inter_area = max(0, xi2 - xi1) * max(0, yi2 - yi1)
    box1_area = w1 * h1
    box2_area = w2 * h2
    return inter_area / float(box1_area + box2_area - inter_area + 1e-6)

def extract_plate_text(img):
    """Run EasyOCR directly on cropped plate image."""
    results = reader.readtext(img, detail=0)
    for res in results:
        plate = clean_plate_text(res)
        if plate:
            return plate
    return None

# ---------------- DETECTION ---------------- #
def detect_vehicles_and_plates(frame, last_detected):
    vehicle_results = detect_objects(vehicle_detector, frame, classes=CONFIG["vehicle_classes"], conf=CONFIG["vehicle_conf"])
    plate_results = detect_objects(plate_detector, frame, classes=CONFIG["plate_class"], conf=CONFIG["plate_conf"])

    detections = []
    current_time = datetime.now()

    for (vx, vy, vw, vh, vconf, vcls) in vehicle_results:
        vehicle_crop = frame[vy:vy+vh, vx:vx+vw].copy()
        vehicle_id = f"{vx}_{vy}_{vw}_{vh}_{vcls}"

        # Plate association
        for (px, py, pw, ph, pconf, pcls) in plate_results:
            plate_crop = frame[py:py+ph, px:px+pw].copy()
            iou = compute_iou((vx, vy, vw, vh), (px, py, pw, ph))

            if iou > 0.3:  # plate lies inside or overlaps with vehicle
                plate_text = extract_plate_text(plate_crop)
                if plate_text and (plate_text not in last_detected or 
                    (current_time - last_detected[plate_text]).total_seconds() > CONFIG["cooldown_time"]):

                    last_detected[plate_text] = current_time

                    # Queue MongoDB writes
                    db_queue.put((store_vehicle_image, (vehicle_id, vehicle_crop)))
                    db_queue.put((store_plate_image, (plate_text, plate_crop)))

                    detections.append((plate_text, vehicle_id, vcls))
                    print(f"[INFO] Vehicle={vcls}, Plate={plate_text}")

    return detections, last_detected

# ---------------- VIDEO PROCESSING ---------------- #
def start_video_detection(video_source=0):
    cap = cv2.VideoCapture(video_source)
    last_detected = {}

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        detect_vehicles_and_plates(frame, last_detected)

        cv2.imshow("Vehicle & Plate Detection", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    db_queue.join()

def process_video_file_for_plates(video_path, output_path="plate_results.txt"):
    cap = cv2.VideoCapture(video_path)
    last_detected = {}
    results = []

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    frame_stride = max(1, total_frames // 1000)

    while cap.isOpened():
        frame_id = int(cap.get(cv2.CAP_PROP_POS_FRAMES))
        ret, frame = cap.read()
        if not ret:
            break

        if frame_id % frame_stride == 0:
            detections, last_detected = detect_vehicles_and_plates(frame, last_detected)
            results.extend(detections)

    cap.release()
    db_queue.join()

    with open(output_path, "w") as f:
        for plate, vid, vcls in results:
            f.write(f"Plate: {plate}, Vehicle ID: {vid}, Type: {vcls}\n")

    print(f"[INFO] Results saved to {output_path}")
