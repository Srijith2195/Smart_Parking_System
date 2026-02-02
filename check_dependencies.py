
import sys
try:
    import cv2
    print("OpenCV imported successfully")
except ImportError as e:
    print(f"OpenCV Import Failed: {e}")

try:
    from paddleocr import PaddleOCR, draw_ocr
    print("PaddleOCR imported successfully")
except ImportError as e:
    print(f"PaddleOCR Import Failed: {e}")
