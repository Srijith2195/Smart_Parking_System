import cv2
import numpy as np
import os
from typing import Optional
from paddleocr import PaddleOCR

_ocr = PaddleOCR(use_angle_cls=True, lang='en', rec=True, det=True, show_log=False)

def _preprocess_for_ocr(image_path: str, enhance_for_bikes: bool = False):
    img = cv2.imread(image_path)
    if img is None:
        return None
    if len(img.shape) == 3 and img.shape[2] == 4:
        img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
    
    # Enhanced preprocessing for bike plates (which are usually smaller)
    if enhance_for_bikes:
        # Resize image if too small (bike plates are often small)
        h, w = img.shape[:2]
        if h < 100 or w < 200:
            scale_factor = max(200/w, 100/h, 3.0)  # Increased scale factor
            new_w, new_h = int(w * scale_factor), int(h * scale_factor)
            img = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_CUBIC)
        
        # Additional enhancement for very small plates
        if h < 60 or w < 120:
            # Apply sharpening kernel
            kernel = np.array([[-1,-1,-1], [-1,9,-1], [-1,-1,-1]])
            img = cv2.filter2D(img, -1, kernel)
    
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # Apply different preprocessing based on image type
    if enhance_for_bikes:
        # More aggressive preprocessing for bike plates
        gray = cv2.medianBlur(gray, 3)
        
        # Enhance contrast using CLAHE
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8,8))
        gray = clahe.apply(gray)
        
        # Apply bilateral filter for noise reduction while preserving edges
        gray = cv2.bilateralFilter(gray, 11, 80, 80)
        
        # Use Otsu's thresholding combined with Gaussian adaptive threshold
        _, otsu_thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        adaptive_thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                              cv2.THRESH_BINARY, 19, 8)
        
        # Combine both thresholding methods
        thr = cv2.bitwise_and(otsu_thresh, adaptive_thresh)
        
        # Apply morphological operations to clean up the text
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 1))
        thr = cv2.morphologyEx(thr, cv2.MORPH_CLOSE, kernel)
        thr = cv2.morphologyEx(thr, cv2.MORPH_OPEN, kernel)
    else:
        # Enhanced preprocessing for car plates
        # Apply CLAHE for better contrast
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        gray = clahe.apply(gray)
        
        gray = cv2.bilateralFilter(gray, 9, 75, 75)
        
        # Use adaptive thresholding with better parameters
        thr = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                    cv2.THRESH_BINARY, 31, 10)
        
        # Minor morphological operations for car plates
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 1))
        thr = cv2.morphologyEx(thr, cv2.MORPH_CLOSE, kernel)
    
    return thr

def extract_text_from_image(image_path: str, vehicle_type: str = 'car') -> Optional[str]:
    try:
        # Determine if we should enhance preprocessing for bikes
        enhance_for_bikes = (vehicle_type.lower() in ['bike', 'motorcycle', 'motorbike'])
        
        # Try multiple preprocessing approaches
        attempts = []
        
        # First attempt: Enhanced preprocessing
        pre = _preprocess_for_ocr(image_path, enhance_for_bikes)
        if pre is not None:
            attempts.append(('enhanced', pre))
        
        # Second attempt: Direct image without preprocessing (for clear plates)
        if not enhance_for_bikes:
            attempts.append(('direct', image_path))
        
        best_result = None
        best_confidence = 0
        
        for attempt_name, image_input in attempts:
            try:
                # PaddleOCR with different settings
                if attempt_name == 'enhanced':
                    result = _ocr.ocr(image_input, cls=True)
                else:
                    result = _ocr.ocr(image_input, cls=False)  # Try without angle classification
                
                if not result or not result[0]:
                    continue

                # Get all detected text lines with confidence
                for line in result[0]:
                    text_info = line[1]
                    text = text_info[0]
                    confidence = text_info[1]
                    
                    if text and confidence > best_confidence:
                        best_result = text
                        best_confidence = confidence
                        
            except Exception as e:
                print(f"OCR attempt {attempt_name} failed: {e}")
                continue
        
        if not best_result:
            return "No Plate Detected"
            
        # Enhanced text cleaning and validation
        text = best_result.upper().replace(' ', '').replace('-', '').replace('.', '')
        
        # Enhanced cleaning for bike plates
        if enhance_for_bikes:
            # More aggressive character correction for bike plates
            replacements = {
                'O': '0', 'I': '1', 'S': '5', 'Z': '2', 'G': '6', 
                'B': '8', 'D': '0', 'T': '1', 'L': '1', 'Q': '0'
            }
            for old, new in replacements.items():
                text = text.replace(old, new)
            
            # Validate bike plate length and pattern
            if len(text) < 4 or len(text) > 12:
                # Try alternative OCR settings for bikes
                try:
                    result_alt = _ocr.ocr(image_path, cls=False, det=False)  # Recognition only
                    if result_alt and result_alt[0] and result_alt[0][0]:
                        text_alt = result_alt[0][0][0].upper().replace(' ', '').replace('-', '')
                        if 4 <= len(text_alt) <= 12 and text_alt.isalnum():
                            text = text_alt
                except:
                    pass
        else:
            # Character correction for car plates
            replacements = {'O': '0', 'I': '1', 'S': '5'}
            for old, new in replacements.items():
                # Only replace if it looks like a number context
                if text.count(old) <= 2:  # Don't replace too many characters
                    text = text.replace(old, new)
        
        # Final validation
        if len(text) < 4:
            return "No Plate Detected"
        
        # Remove non-alphanumeric characters
        text = ''.join(c for c in text if c.isalnum())
        
        return text if text else "No Plate Detected"
        
    except Exception as e:
        print(f"OCR extraction error: {e}")
        return "No Plate Detected"
