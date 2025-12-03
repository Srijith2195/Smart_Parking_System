from twilio.rest import Client
import os
import base64
from threading import Lock
from datetime import datetime
import cv2  # type: ignore
import numpy as np
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, Response, session, make_response
from werkzeug.utils import secure_filename
import qrcode
from io import BytesIO
from dotenv import load_dotenv
# Add this right after the imports
import re  # For plate validation

# Then add this function after the imports but before the Twilio config
def is_valid_plate(plate_text: str) -> bool:
    """Check if the detected text looks like a valid license plate."""
    if not plate_text or not isinstance(plate_text, str):
        return False
    # Remove all non-alphanumeric characters and check length
    clean_plate = re.sub(r'[^A-Z0-9]', '', plate_text.upper())
    return 6 <= len(clean_plate) <= 12

# Twilio Configuration
# ... rest of your code ...

# Load environment variables from .env file
# Try to load from backend directory first, then from parent directory
backend_env_path = os.path.join(os.path.dirname(__file__), '.env')
parent_env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')

if os.path.exists(backend_env_path):
    load_dotenv(backend_env_path)
elif os.path.exists(parent_env_path):
    load_dotenv(parent_env_path)
# Load environment variables
load_dotenv()

# Add this right after the imports
import re  # For plate validation

# Then add this function after the imports but before the Twilio config
def is_valid_plate(plate_text: str) -> bool:
    """Check if the detected text looks like a valid license plate."""
    if not plate_text or not isinstance(plate_text, str):
        return False
    # Remove all non-alphanumeric characters and check length
    clean_plate = re.sub(r'[^A-Z0-9]', '', plate_text.upper())
    return 6 <= len(clean_plate) <= 12

# Twilio Configuration
# ... rest of your code ...

# Initialize Twilio client
# Twilio Configuration
TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID')
TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
TWILIO_PHONE_NUMBER = os.getenv('TWILIO_PHONE_NUMBER')  # Your Twilio number
ADMIN_PHONE_NUMBER = os.getenv('ADMIN_PHONE_NUMBER')    # Your admin's number

# Initialize Twilio client if credentials are available
if TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN:
    twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
else:
    twilio_client = None
    print("⚠️ Twilio credentials not found. SMS notifications will be disabled.")

TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID')
TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
TWILIO_PHONE_NUMBER = os.getenv('TWILIO_PHONE_NUMBER')
ADMIN_PHONE_NUMBER = os.getenv('ADMIN_PHONE_NUMBER')  # Add your admin's phone number in .env



# Admin UPI/QR settings - set your UPI ID here or via environment variable
ADMIN_UPI = os.getenv('ADMIN_UPI', 'srisaikumarssk21@oksbi')
ADMIN_QR_IMAGE = os.getenv('ADMIN_QR_IMAGE', '')  # optional path to custom QR image in static/qr

print(f"ADMIN_UPI variable: {ADMIN_UPI}")
print(f"ADMIN_QR_IMAGE variable: {ADMIN_QR_IMAGE}")

# Create a lock for autonomous processing
autonomous_lock = Lock()

def send_admin_sms(message):
    """Send SMS to admin using Twilio"""
    if not all([TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_PHONE_NUMBER, ADMIN_PHONE_NUMBER]):
        print("SMS not sent. Missing Twilio configuration or admin phone number.")
        return False
    
    try:
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        message = client.messages.create(
            body=message,
            from_=TWILIO_PHONE_NUMBER,
            to=ADMIN_PHONE_NUMBER
        )
        print(f"Admin SMS sent: {message.body}")
        return True
    except Exception as e:
        print(f"Failed to send admin SMS: {e}")
        return False

def send_user_sms(to_number, body):
    if not (TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and TWILIO_FROM_NUMBER and to_number):
        print("Twilio SMS not configured or user number missing.")
        return False
    try:
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        client.messages.create(
            body=body,
            from_=TWILIO_FROM_NUMBER,
            to=to_number
        )
        print(f"User SMS sent to {to_number}: {body}")
        return True
    except Exception as e:
        print(f"Failed to send user SMS: {e}")
        return False

def map_vehicle_to_db_type(vehicle_type):
    """Map vehicle type to database type"""
    vehicle_type_lower = vehicle_type.lower()
    if vehicle_type_lower in ['motorcycle', 'scooter', 'bike']:
        return 'bike'
    elif vehicle_type_lower in ['car', 'suv', 'sedan', 'hatchback']:
        return 'car'
    elif vehicle_type_lower in ['truck', 'van', 'bus']:
        return 'truck'
    else:
        return 'car'  # default to car

# --- MongoDB handler imports ---
from mongodb_handler import (
    vehicle_entry_mongo,
    vehicle_exit_mongo,
    vehicle_forcible_exit_mongo,
    get_currently_parked_vehicles,
    get_slots,
    set_capacity,
    get_active,
    get_history,
    list_available_slots,
    reserve_specific_slot,
    list_slots,
    get_parking_status,
    ensure_slots_seeded,
    initialize_slot_configuration,
    get_slot_status,
    update_slot_count,
    get_parking_rate,
    store_vehicle_image,
    store_plate_image,
    get_event_by_id
)

# --- Plate & video detector imports ---
from plate_detector import detect_plate
from video_detector import detector, start_video_detection, stop_video_detection, get_detector_status

# --- Admin notification settings ---
ADMIN_EMAIL = os.getenv('ADMIN_EMAIL', 'admin@example.com')
SMTP_SERVER = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
SMTP_PORT = int(os.getenv('SMTP_PORT', 587))
SMTP_USER = os.getenv('SMTP_USER', 'your_email@gmail.com')
SMTP_PASS = os.getenv('SMTP_PASS', 'your_password')

def send_admin_notification(subject, body):
    msg = MIMEMultipart()
    msg['From'] = SMTP_USER
    msg['To'] = ADMIN_EMAIL
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'plain'))
    try:
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(SMTP_USER, SMTP_PASS)
        server.sendmail(SMTP_USER, ADMIN_EMAIL, msg.as_string())
        server.quit()
        print(f"Admin notification sent: {subject}")
    except Exception as e:
        print(f"Failed to send admin notification: {e}")
# ------------------ Flask Setup ------------------
app = Flask(__name__)
app.secret_key = "supersecretkey"
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['CROPPED_FOLDER'] = 'static/cropped'
app.config['QR_FOLDER'] = 'static/qr'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['CROPPED_FOLDER'], exist_ok=True)
os.makedirs(app.config['QR_FOLDER'], exist_ok=True)

# Initialize parking slot configuration
initialize_slot_configuration()

# ------------------ Live Webcam Detection ------------------
def gen_webcam_frames():
    cap = cv2.VideoCapture(0)  # type: ignore
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        # --- Vehicle detection and plate extraction ---
        # You can call your detection functions here, e.g.:
        # vehicle_type, plate_number = detect_vehicle_and_plate(frame)
        # For demo, just show raw frame
        _, buffer = cv2.imencode('.jpg', frame)  # type: ignore
        frame_bytes = buffer.tobytes()
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
    cap.release()

@app.route('/live')
def live():
    return Response(gen_webcam_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/dashboard')
def dashboard():
    # Get parking slot status for all vehicle sizes
    slot_status = get_slot_status()
    
    # Check if slot_status is None and handle appropriately
    if slot_status is None:
        slot_status = {
            "compact": {"total": 0, "occupied": 0, "rate": 0},
            "standard": {"total": 0, "occupied": 0, "rate": 0},
            "large": {"total": 0, "occupied": 0, "rate": 0}
        }
    
    parked_vehicles = get_currently_parked_vehicles()
    
    # Calculate occupancy percentages
    status = {
        "compact": {
            "total": slot_status["compact"]["total"],
            "occupied": slot_status["compact"]["occupied"],
            "available": slot_status["compact"]["total"] - slot_status["compact"]["occupied"],
            "rate": slot_status["compact"]["rate"]
        },
        "standard": {
            "total": slot_status["standard"]["total"],
            "occupied": slot_status["standard"]["occupied"],
            "available": slot_status["standard"]["total"] - slot_status["standard"]["occupied"],
            "rate": slot_status["standard"]["rate"]
        },
        "large": {
            "total": slot_status["large"]["total"],
            "occupied": slot_status["large"]["occupied"],
            "available": slot_status["large"]["total"] - slot_status["large"]["occupied"],
            "rate": slot_status["large"]["rate"]
        }
    }
    
    return render_template('dashboard.html', status=status, parked_vehicles=parked_vehicles)


# ------------------ DB Helpers ------------------
def vehicle_entry(plate_number, vehicle_type, vehicle_size=None):
    # Use the simplified DB type ('car' or 'bike') for transaction logic
    db_type = map_vehicle_to_db_type(vehicle_type)
    
    # Determine vehicle size for proper slot assignment if not provided
    if vehicle_size is None:
        if vehicle_type.lower() in ['motorcycle', 'scooter', 'bike']:
            vehicle_size = 'compact'
        elif vehicle_type.lower() in ['car', 'suv', 'sedan', 'hatchback']:
            vehicle_size = 'standard'
        elif vehicle_type.lower() in ['truck', 'van', 'bus']:
            vehicle_size = 'large'
    
    token_id, slot_id, warning = vehicle_entry_mongo(plate_number, vehicle_type, vehicle_size)
    if token_id and slot_id:
        subject = f"Vehicle Parked: {plate_number} ({db_type})"
        body = f"Vehicle {plate_number} ({db_type}) assigned slot {slot_id} at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        send_admin_notification(subject, body)
        send_admin_sms(body)
    return token_id, slot_id, warning


def vehicle_exit(plate_number):
    token_id, bill, slot_id, warning = vehicle_exit_mongo(plate_number)
    if token_id and slot_id:
        subject = f"Vehicle Exited: {plate_number}"
        body = f"Vehicle {plate_number} exited from slot {slot_id} at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}. Bill: ₹{bill:.2f}"
        send_admin_notification(subject, body)
        send_admin_sms(body)
    return token_id, bill, slot_id, warning


# ------------------ Plate Detection Helpers ------------------
def detect_plate_and_vehicle_type(file_path: str):
    """
    Detect both license plate and vehicle type from an image or video file.
    Returns (plate_text, cropped_filename or None, vehicle_type or None).
    """
    try:
        ext = os.path.splitext(file_path)[1].lower()
        image_exts = {'.jpg', '.jpeg', '.png', '.bmp', '.webp'}
        video_exts = {'.mp4', '.mov', '.avi', '.mkv', '.mpeg', '.mpg'}

        try:
            ext = os.path.splitext(file_path)[1].lower()
            image_exts = {'.jpg', '.jpeg', '.png', '.bmp', '.webp'}
            video_exts = {'.mp4', '.mov', '.avi', '.mkv', '.mpeg', '.mpg'}

            # --- Image ---
            if ext in image_exts:
                vehicle_type = detect_vehicle_type_from_image(file_path)
                plate_text, cropped_file = detect_plate(file_path, vehicle_type or 'car')
                try:
                    from mongodb_handler import store_vehicle_image, store_plate_image
                    from uuid import uuid4
                    detection_id = str(uuid4())[:8]
                    with open(file_path, 'rb') as f:
                        vehicle_image_data = f.read()
                    store_vehicle_image(vehicle_image_data, detection_id, plate_text or "UNKNOWN", vehicle_type or "car")
                    if cropped_file:
                        cropped_path = os.path.join(app.config['CROPPED_FOLDER'], cropped_file)
                        if os.path.exists(cropped_path):
                            with open(cropped_path, 'rb') as f:
                                plate_image_data = f.read()
                            store_plate_image(plate_image_data, detection_id, plate_text or "UNKNOWN")
                    print(f"Stored images for detection {detection_id}, plate: {plate_text}, vehicle: {vehicle_type}")
                except Exception as store_error:
                    print(f"Error storing images: {store_error}")
                return plate_text, cropped_file, vehicle_type
            # --- Video ---
            if ext in video_exts:
                plate_text, cropped_file = detect_plate_from_any(file_path)
                vehicle_type = detect_vehicle_type_from_video(file_path)
                return plate_text, cropped_file, vehicle_type
            return "Unsupported File Type", None, None
        except Exception as e:
            return f"Processing Error: {e}", None, None
                
            return plate_text, cropped_file, vehicle_type

        # --- Video ---
        if ext in video_exts:
            # Use existing video detection logic but return vehicle type
            plate_text, cropped_file = detect_plate_from_any(file_path)
            # For videos, we'll use the video detector to get vehicle type
            vehicle_type = detect_vehicle_type_from_video(file_path)
            return plate_text, cropped_file, vehicle_type

        return "Unsupported File Type", None, None
    except Exception as e:
        return f"Processing Error: {e}", None, None


def detect_vehicle_type_from_image(image_path: str):
    """
    Detect vehicle type from a single image using YOLO.
    Returns 'car', 'bike', or None if no vehicle detected.
    """
    try:
        # Create a video detector instance for vehicle classification
        temp_detector = detector  # Use the global detector instance
        
        # Read the image
        image = cv2.imread(image_path)
        if image is None:
            return None
            
        # Use the video detector's vehicle detection method
        frame_with_detections, detected_vehicles, detected_plates = temp_detector.detect_vehicles_and_plates(image)
        
        # Return the type of the first detected vehicle
        if detected_vehicles:
            vehicle_type = detected_vehicles[0]['type']  # 'car' or 'bike'
            print(f"Detected vehicle type: {vehicle_type}")
            return vehicle_type
            
        return None
    except Exception as e:
        print(f"Error detecting vehicle type: {e}")
        return None


def detect_vehicle_type_from_video(video_path: str):
    """
    Detect vehicle type from video by analyzing multiple frames.
    Returns 'car', 'bike', or None if no vehicle detected.
    """
    try:
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return None

        vehicle_type_votes = {'car': 0, 'bike': 0}
        frame_count = 0
        max_frames_to_check = 10
        
        temp_detector = detector  # Use the global detector instance
        
        while frame_count < max_frames_to_check:
            ret, frame = cap.read()
            if not ret:
                break
                
            frame_count += 1
            
            # Skip some frames for efficiency
            if frame_count % 3 != 0:
                continue
                
            # Detect vehicles in this frame
            try:
                frame_with_detections, detected_vehicles, detected_plates = temp_detector.detect_vehicles_and_plates(frame)
                
                # Vote for vehicle types
                for vehicle in detected_vehicles:
                    vehicle_type = vehicle['type']
                    if vehicle_type in vehicle_type_votes:
                        vehicle_type_votes[vehicle_type] += 1
            except Exception as frame_error:
                print(f"Error processing frame {frame_count}: {frame_error}")
                continue
        
        cap.release()
        
        # Return the most voted vehicle type
        if vehicle_type_votes['car'] > 0 or vehicle_type_votes['bike'] > 0:
            return 'car' if vehicle_type_votes['car'] >= vehicle_type_votes['bike'] else 'bike'
            
        return None
    except Exception as e:
        print(f"Error detecting vehicle type from video: {e}")
        return None


def detect_plate_from_any(file_path: str):
    """
    Detect plate from an image or video file.
    Returns (plate_text, cropped_filename or None).
    """
    try:
        ext = os.path.splitext(file_path)[1].lower()
        image_exts = {'.jpg', '.jpeg', '.png', '.bmp', '.webp'}
        video_exts = {'.mp4', '.mov', '.avi', '.mkv', '.mpeg', '.mpg'}

        # --- Image ---
        if ext in image_exts:
            # Use the plate_detector module for image processing
            plate_text, cropped_file = detect_plate(file_path)
            
            # Store images in MongoDB
            try:
                from mongodb_handler import store_vehicle_image, store_plate_image
                from uuid import uuid4
                detection_id = str(uuid4())[:8]
                
                # Store original vehicle image
                with open(file_path, 'rb') as f:
                    vehicle_image_data = f.read()
                store_vehicle_image(vehicle_image_data, detection_id, plate_text or "UNKNOWN", "car")
                
                # Store plate crop if available
                if cropped_file:
                    cropped_path = os.path.join(app.config['CROPPED_FOLDER'], cropped_file)
                    if os.path.exists(cropped_path):
                        with open(cropped_path, 'rb') as f:
                            plate_image_data = f.read()
                        store_plate_image(plate_image_data, detection_id, plate_text or "UNKNOWN")
                        
                print(f"Stored images for detection {detection_id}, plate: {plate_text}")
            except Exception as store_error:
                print(f"Error storing images: {store_error}")
                
            return plate_text, cropped_file

        # --- Video ---
        if ext in video_exts:
            cap = cv2.VideoCapture(file_path)
            if not cap.isOpened():
                return "Video Read Error", None

            frame_index = 0
            stride = 3
            best = None
            best_conf = -1.0
            frame = None  # Initialize frame variable

            while True and frame_index < 2000:
                ret = cap.grab()
                if not ret:
                    break
                frame_index += 1
                if frame_index % stride != 0:
                    continue
                ok, frame = cap.retrieve()
                if not ok or frame is None:
                    continue

                h, w = frame.shape[:2]
                if w > 1280:
                    scale = 1280.0 / float(w)
                    frame = cv2.resize(frame, (int(w*scale), int(h*scale)))

                _, _, plates = detector.detect_vehicles_and_plates(frame)
                for p in plates:
                    txt = (p.get('text') or '').upper()
                    conf = float(p.get('confidence') or 0.0)
                    if txt and txt != 'NO PLATE DETECTED' and conf > best_conf:
                        best = p
                        best_conf = conf
                if best_conf >= 0.45:
                    break

            cap.release()

            if not best or frame is None:
                return "No Plate Detected", None

            x1, y1, x2, y2 = best['bbox']
            x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
            crop = frame[y1:y2, x1:x2]
            if crop is None or crop.size == 0:
                return best.get('text') or 'No Plate Detected', None

            os.makedirs(app.config['CROPPED_FOLDER'], exist_ok=True)
            filename = f"plate_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
            abs_out = os.path.join(app.config['CROPPED_FOLDER'], filename)
            cv2.imwrite(abs_out, crop)
            return best.get('text') or 'No Plate Detected', filename

        return "Unsupported File Type", None
    except Exception as e:
        return f"Processing Error: {e}", None

def is_valid_plate(plate_text: str) -> bool:
    """Check if the detected text looks like a valid license plate."""
    if not plate_text or not isinstance(plate_text, str):
        return False
    # Remove all non-alphanumeric characters and check length
    clean_plate = re.sub(r'[^A-Z0-9]', '', plate_text.upper())
    return 6 <= len(clean_plate) <= 12

# ------------------ Routes ------------------
@app.route('/')
def index():
    """Main parking page with live slot status"""
    try:
        # Get current slots status
        slots_data = get_slots()
        current_vehicles = get_active(10)
        
        # Format slots for display with new size categories
        slots = []
        if slots_data.get('capacity'):
            for size, total in slots_data['capacity'].items():
                available = slots_data.get('available', {}).get(size, 0)
                slots.append((size.title(), total, available))
        
        # Get all slots with their status for live display
        all_slots = list_slots()
        
        return render_template("index.html", 
                               slots=slots,
                               current_vehicles=len(current_vehicles),
                               all_slots=all_slots)
    except Exception as e:
        print(f"Error in index route: {e}")
        return render_template("index.html", 
                               slots=[],
                               current_vehicles=0,
                               all_slots=[])

@app.route('/admin')
def admin():
    """Admin panel route"""
    return render_template("admin.html")

@app.route('/video_detection')
def video_detection():
    """Video detection page route"""
    return render_template("video_detection.html")

@app.route('/live_status')
def live_status():
    """Live slot status page"""
    slots_data = get_slots()
    return render_template("admin.html", slots=slots_data)

@app.route('/book_slot', methods=['POST'])
def book_slot():
    """Book a parking slot with automatic detection"""
    try:
        if 'image' not in request.files:
            flash('No image file provided')
            return redirect(request.url)
        
        image = request.files['image']
        if image.filename == '':
            flash('No image selected')
            return redirect(request.url)
        
        filename = secure_filename(image.filename or 'uploaded_image.jpg')
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        image.save(filepath)

        # Detect plate and vehicle type using advanced detection
        plate_number, cropped_file, detected_vehicle_type = detect_plate_and_vehicle_type(filepath)
        
        # Use detected vehicle type or default to car if detection fails
        vehicle_type = detected_vehicle_type if detected_vehicle_type else 'car'
        
        # Map vehicle type to slot size categories
        def map_vehicle_to_slot_size(vehicle_type):
            """Map detected vehicle type to slot size category"""
            if vehicle_type.lower() in ['bike', 'motorcycle', 'scooter']:
                return 'compact'
            elif vehicle_type.lower() in ['car', 'suv', 'sedan', 'hatchback']:
                return 'standard'
            elif vehicle_type.lower() in ['truck', 'van', 'bus']:
                return 'large'
            else:
                return 'standard'  # Default to standard for unknown types
        
        # Get available slots for the detected vehicle type
        available_slots = []
        try:
            # Get all available slots and filter by compatible slot size
            all_slots = list_slots()
            target_slot_size = map_vehicle_to_slot_size(vehicle_type)
            
            # For bikes, also check if standard slots are available as fallback
            compatible_sizes = [target_slot_size]
            if target_slot_size == 'compact':
                compatible_sizes.append('standard')  # Bikes can use standard slots too
            
            available_slots = [slot for slot in all_slots 
                              if slot['slot_type'].lower() in [size.lower() for size in compatible_sizes]
                              and slot['is_available']]
            
            print(f"Found {len(available_slots)} available slots for {vehicle_type} (sizes: {compatible_sizes})")
        except Exception as slot_error:
            print(f"Error getting available slots: {slot_error}")
            available_slots = []
        
        return render_template("index.html",
                               plate_detected=True,
                               plate_number=plate_number,
                               vehicle_type=vehicle_type,
                               available_slots=available_slots,
                               plate_image=cropped_file)
    except Exception as e:
        print(f"Error in book_slot route: {e}")
        flash(f"Error processing booking: {str(e)}")
        return redirect(url_for('index'))

@app.route('/confirm_booking', methods=['POST'])
def confirm_booking():
    """Confirm parking slot booking"""
    try:
        plate_number = request.form.get('plate_number')
        vehicle_type = request.form.get('vehicle_type')
        slot_id = request.form.get('slot_id')
        
        if not all([plate_number, vehicle_type, slot_id]):
            flash('Missing booking information')
            return redirect(url_for('index'))
        
        # Reserve the specific slot
        try:
            token_id, assigned_slot, warning = reserve_specific_slot(str(plate_number), str(vehicle_type), str(slot_id))
            if warning:
                flash(warning)
                return redirect(url_for('index'))
            
            return render_template("index.html",
                                   booking_success=True,
                                   token_id=token_id,
                                   slot_number=assigned_slot,
                                   plate_number=plate_number,
                                   vehicle_type=str(vehicle_type).upper(),
                                   entry_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        except Exception as db_error:
            print(f"Database error in confirm_booking: {db_error}")
            flash(f"Booking failed: {str(db_error)}")
            return redirect(url_for('index'))
            
    except Exception as e:
        print(f"Error in confirm_booking route: {e}")
        flash(f"Error confirming booking: {str(e)}")
        return redirect(url_for('index'))


@app.route('/entry', methods=['POST'])
def entry():
    try:
        if 'image' not in request.files:
            flash('No image file provided')
            return redirect(request.url)
        
        image = request.files['image']
        if image.filename == '':
            flash('No image selected')
            return redirect(request.url)
        
        filename = secure_filename(image.filename or 'uploaded_image.jpg')
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        image.save(filepath)

        plate_number, cropped_file = detect_plate_from_any(filepath)
        
        # Get vehicle type and size from form
        vehicle_type = request.form.get('vehicle_type', 'car').lower()
        vehicle_size = request.form.get('vehicle_size')  # New size parameter
        
        if vehicle_type not in ['motorcycle', 'scooter', 'car', 'suv', 'truck', 'van']:
            vehicle_type = 'car'
            
        # Try automatic detection if requested
        if request.form.get('auto_detect') == 'true':
            detected_type = detect_vehicle_type_from_image(filepath)
            if detected_type:
                vehicle_type = detected_type
        
        try:
            token_id, slot_id, warning = vehicle_entry(plate_number, vehicle_type, vehicle_size)
        except Exception as db_error:
            print(f"Database error in vehicle_entry: {db_error}")
            warning = f"Database error: {str(db_error)}"
            token_id, slot_id = None, None

        # Determine pricing information
        pricing_info = ""
        if vehicle_type in ['motorcycle', 'scooter']:
            pricing_info = "Compact slot (₹10/hour)"
        elif vehicle_type in ['car', 'suv']:
            pricing_info = "Standard slot (₹30/hour)"
        elif vehicle_type in ['truck', 'van']:
            pricing_info = "Large slot (₹50/hour)"
        else:
            pricing_info = "Standard slot (₹30/hour)"

        return render_template("index.html",
                               action="entry",
                               plate_number=plate_number,
                               token_id=token_id,
                               slot_id=slot_id,
                               warning=warning,
                               plate_image=cropped_file,
                               pricing_info=pricing_info)
        
    except Exception as e:
        print(f"Error in entry route: {e}")
        flash(f"Error processing entry: {str(e)}")
        return redirect(url_for('index'))
    


@app.route('/exit', methods=['GET', 'POST'])
def exit():
    if request.method == 'POST':
        try:
            # Expect image upload from index.html form
            if 'image' not in request.files:
                flash('No image file provided', 'danger')
                return redirect(url_for('index'))

            image = request.files['image']
            if image.filename == '':
                flash('No image selected', 'danger')
                return redirect(url_for('index'))

            # Save uploaded image
            filename = secure_filename(image.filename or 'uploaded_image.jpg')
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            image.save(filepath)

            # Detect plate from image / video
            plate_number, cropped_file = detect_plate_from_any(filepath)

            # Run exit logic (Mongo + admin notifications)
            try:
                token_id, bill, slot_id, warning = vehicle_exit(plate_number)
            except Exception as db_error:
                print(f"Database error in vehicle_exit: {db_error}")
                warning = f"Database error: {str(db_error)}"
                token_id, bill, slot_id = None, None, None

            # Successful exit → show payment page
            if token_id is not None and bill is not None and slot_id is not None and not warning:
                from mongodb_handler import get_event_by_id
                event_details = get_event_by_id(token_id) or {}

                entry_time = event_details.get('entry_time', 'N/A')
                exit_time = event_details.get('exit_time', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
                duration_hours = event_details.get('duration_hours', 0) or 0
                duration_minutes = round(duration_hours * 60)

                # Build payment_details for template + session
                payment_details = {
                    'token_id': token_id,
                    'plate_number': plate_number,
                    'vehicle_type': event_details.get('vehicle_type', 'car'),
                    'entry_time': entry_time,
                    'exit_time': exit_time,
                    'duration': duration_minutes,
                    'amount': bill,
                    'status': 'pending',
                }
                session['payment_details'] = payment_details

                return render_template(
                    "payment.html",
                    payment_details=payment_details,
                    token_id=token_id,
                    plate_number=plate_number,
                    bill_amount=bill,
                    slot_id=slot_id,
                    entry_time=entry_time,
                    exit_time=exit_time,
                    duration=duration_minutes,
                    upi_id=ADMIN_UPI,
                )
            else:
                # Show error back on main page with detected plate + image
                return render_template(
                    "index.html",
                    action="exit",
                    plate_number=plate_number,
                    token_id=token_id,
                    bill=bill,
                    slot_id=slot_id,
                    warning=warning,
                    plate_image=cropped_file,
                )
        except Exception as e:
            print(f"Error in exit route: {e}")
            flash(f"Error processing exit: {str(e)}", 'danger')
            return redirect(url_for('index'))

    # GET: no dedicated exit page → go back to main page
    return redirect(url_for('index'))

    # GET: show exit form
    return render_template('exit.html')

@app.route('/verify_payment', methods=['POST'])
def verify_payment():
    payment_details = session.get('payment_details')
    if not payment_details:
        return jsonify({'status': 'error', 'message': 'No payment pending'})
    
    # In a real implementation, you would verify the payment with a payment gateway
    # For now, we'll simulate a successful payment
    payment_successful = True  # Replace with actual payment verification
    
    if payment_successful:
        # Record the payment
        record_payment_mongo(
            token_id=payment_details['token_id'],
            transaction_id=f"TXN{int(datetime.now().timestamp())}",
            amount=payment_details['amount'],
            payment_method="UPI"
        )
        
        # Update payment status
        payment_details['status'] = 'paid'
        payment_details['payment_time'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        session['payment_details'] = payment_details
        
        return jsonify({
            'status': 'success',
            'redirect': url_for('receipt')
        })
    else:
        return jsonify({
            'status': 'pending',
            'message': 'Payment not yet received'
        })
@app.route('/receipt')
def receipt():
    payment_details = session.get('payment_details')
    if not payment_details or payment_details.get('status') != 'paid':
        flash('No valid payment found', 'warning')
        return redirect(url_for('index'))
    
    return render_template('receipt.html', payment_details=payment_details)

@app.route('/download_receipt')
def download_receipt():
    payment_details = session.get('payment_details')
    if not payment_details or payment_details.get('status') != 'paid':
        flash('No valid payment found', 'warning')
        return redirect(url_for('index'))
    
    # Generate PDF receipt (simplified version)
    # In a real implementation, use a proper PDF generation library
    receipt_text = f"""
    PARKING RECEIPT
    ==============
    Token ID: {payment_details['token_id']}
    License Plate: {payment_details['plate_number']}
    Vehicle Type: {payment_details['vehicle_type'].title()}
    Entry Time: {payment_details['entry_time']}
    Exit Time: {payment_details['exit_time']}
    Duration: {payment_details['duration']} minutes
    Amount Paid: ₹{payment_details['amount']:.2f}
    Payment Time: {payment_details.get('payment_time', 'N/A')}
    Payment Method: UPI
    Status: PAID
    
    Thank you for using our parking service!
    """
    
    response = make_response(receipt_text)
    response.headers['Content-Type'] = 'text/plain'
    response.headers['Content-Disposition'] = f'attachment; filename=receipt_{payment_details["token_id"]}.txt'
    return response


@app.route('/forcible_exit', methods=['POST'])
def forcible_exit():
    """Admin forcible exit route"""
    try:
        plate_number = request.form.get('plate_number')
        if not plate_number:
            return jsonify({
                'status': 'error',
                'message': 'Plate number is required'
            })
        
        # Use the forcible exit function
        token_id, bill, slot_id, warning = vehicle_forcible_exit_mongo(plate_number)
        
        if warning:
            return jsonify({
                'status': 'error',
                'message': warning
            })
        
        return jsonify({
            'status': 'success',
            'message': f'Vehicle {plate_number} forcibly exited from slot {slot_id}',
            'plate_number': plate_number,
            'token_id': token_id,
            'bill_amount': bill,
            'slot_id': slot_id
        })
        
    except Exception as e:
        print(f"Error in forcible_exit route: {e}")
        return jsonify({
            'status': 'error',
            'message': f'Error processing forcible exit: {str(e)}'
        })


@app.route('/api/live_slots', methods=['GET'])
def api_live_slots():
    """API endpoint for live slot status"""
    try:
        all_slots = list_slots()
        return jsonify({
            'status': 'success',
            'slots': all_slots
        })
    except Exception as e:
        print(f"Error in api_live_slots: {e}")
        return jsonify({
            'status': 'error',
            'message': str(e),
            'slots': []
        })

@app.route('/api/slots', methods=['GET'])
def api_slots():
    """API endpoint for slot status (alternative endpoint)"""
    try:
        all_slots = list_slots()
        return jsonify(all_slots)
    except Exception as e:
        print(f"Error in api_slots: {e}")
        return jsonify([])


@app.route('/api/recent_activity', methods=['GET'])
def api_recent_activity():
    """API endpoint for recent parking activity (entries and exits)"""
    try:
        limit = int(request.args.get('limit', 20))
        
        # Get recent entries (active vehicles)
        recent_entries = get_active(limit)
        
        # Get recent exits (completed vehicles)
        recent_exits = get_history(limit)
        
        # Combine and format the activities
        activities = []
        
        # Add entries
        for entry in recent_entries:
            try:
                entry_time = entry.get('entry_time')
                if isinstance(entry_time, str):
                    entry_dt = datetime.fromisoformat(entry_time.replace('Z', '+00:00'))
                else:
                    entry_dt = entry_time
                
                activities.append({
                    'type': 'entry',
                    'plate_number': entry.get('plate_number', 'Unknown'),
                    'vehicle_type': entry.get('vehicle_type', 'car').upper(),
                    'slot_id': entry.get('slot_id', 'Unknown'),
                    'timestamp': entry_dt.isoformat() if entry_dt else datetime.now().isoformat(),
                    'time_ago': calculate_time_ago(entry_dt) if entry_dt else 'Just now'
                })
            except Exception as e:
                print(f"Error processing entry: {e}")
                continue
        
        # Add exits
        for exit_record in recent_exits:
            try:
                exit_time = exit_record.get('exit_time')
                if isinstance(exit_time, str):
                    exit_dt = datetime.fromisoformat(exit_time.replace('Z', '+00:00'))
                else:
                    exit_dt = exit_time
                
                activities.append({
                    'type': 'exit',
                    'plate_number': exit_record.get('plate_number', 'Unknown'),
                    'vehicle_type': exit_record.get('vehicle_type', 'car').upper(),
                    'slot_id': exit_record.get('slot_id', 'Unknown'),
                    'timestamp': exit_dt.isoformat() if exit_dt else datetime.now().isoformat(),
                    'time_ago': calculate_time_ago(exit_dt) if exit_dt else 'Just now',
                    'bill_amount': exit_record.get('bill_amount', 0.0)
                })
            except Exception as e:
                print(f"Error processing exit: {e}")
                continue
        
        # Sort activities by timestamp (most recent first)
        activities.sort(key=lambda x: x['timestamp'], reverse=True)
        
        # Limit the results
        activities = activities[:limit]
        
        return jsonify({
            'status': 'success',
            'activities': activities
        })
        
    except Exception as e:
        print(f"Error in api_recent_activity: {e}")
        return jsonify({
            'status': 'error',
            'message': str(e),
            'activities': []
        })


@app.route('/api/parked_vehicles', methods=['GET'])
def api_parked_vehicles():
    """API endpoint for getting currently parked vehicles for forcible exit"""
    try:
        vehicles = get_currently_parked_vehicles()
        return jsonify({
            'status': 'success',
            'vehicles': vehicles
        })
    except Exception as e:
        print(f"Error in api_parked_vehicles: {e}")
        return jsonify({
            'status': 'error',
            'message': str(e),
            'vehicles': []
        })


def calculate_time_ago(timestamp):
    """Calculate human-readable time difference"""
    try:
        from datetime import datetime, timezone
        
        if isinstance(timestamp, str):
            timestamp = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
        
        # Make timestamp timezone-aware if it isn't already
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
            
        now = datetime.now(timezone.utc)
        diff = now - timestamp
        
        seconds = int(diff.total_seconds())
        
        if seconds < 60:
            return f"{seconds} sec ago"
        elif seconds < 3600:
            minutes = seconds // 60
            return f"{minutes} min ago"
        elif seconds < 86400:
            hours = seconds // 3600
            return f"{hours} hr ago"
        else:
            days = seconds // 86400
            return f"{days} day{'s' if days > 1 else ''} ago"
            
    except Exception as e:
        print(f"Error calculating time ago: {e}")
        return "Recently"

@app.route('/slots', methods=['GET'])
def slots():
    return jsonify(get_slots())


@app.route('/config', methods=['POST'])
def config():
    data = request.get_json(silent=True) or {}
    car_cap = data.get('car_capacity')
    bike_cap = data.get('bike_capacity')
    cfg = set_capacity(car_cap, bike_cap)
    return jsonify(cfg)


@app.route('/active', methods=['GET'])
def active():
    limit = int(request.args.get('limit', 100))
    return jsonify(get_active(limit))


@app.route('/history', methods=['GET'])
def history():
    limit = int(request.args.get('limit', 100))
    from mongodb_handler import get_detection_images
    events = get_history(limit)
    # Attach image URLs if available
    for event in events:
        detection_id = event.get('token_id')
        images = get_detection_images(detection_id) if detection_id else {}
        # You need to implement /image/<file_id> route to serve images from GridFS
        event['vehicle_image_url'] = f"/image/{images.get('vehicle_image_id')}" if images.get('vehicle_image_id') else None
        event['plate_image_url'] = f"/image/{images.get('plate_image_id')}" if images.get('plate_image_id') else None
    return jsonify(events)


# ------------------ Video Detection ------------------
@app.route('/video_feed')
def video_feed():
    """Video streaming route for live camera feed"""
    try:
        return Response(detector.generate_frames(video_source=0),
                        mimetype='multipart/x-mixed-replace; boundary=frame')
    except Exception as e:
        print(f"Error in video_feed: {e}")
        return Response("Video feed error", status=500)


@app.route('/video_feed_live_entry')
def video_feed_live_entry():
    """Video streaming route for live entry page"""
    try:
        video_source = int(request.args.get('source', 0))
        return Response(detector.generate_frames(video_source=video_source),
                        mimetype='multipart/x-mixed-replace; boundary=frame')
    except Exception as e:
        print(f"Error in video_feed_live_entry: {e}")
        return Response("Video feed error", status=500)


@app.route('/start_detection', methods=['POST'])
def start_detection():
    """Start video detection with camera source"""
    try:
        video_source = int(request.form.get('video_source', 0))  # Default to laptop camera
        detector.is_detecting = True
        
        return jsonify({"status": "success", "message": "Video detection started"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})


@app.route('/stop_detection', methods=['POST'])
def stop_detection():
    """Stop video detection"""
    try:
        detector.stop_detection()
        return jsonify({"status": "success", "message": "Video detection stopped"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})


@app.route('/detection_status', methods=['GET'])
def detection_status():
    """Get current detection status and recent detections"""
    try:
        status = get_detector_status()
        return jsonify(status)
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})


@app.route('/process_detection', methods=['POST'])
def process_detection():
    """Process a detected vehicle for parking registration"""
    try:
        data = request.get_json()
        plate_number = data.get('plate_number')
        vehicle_type = data.get('vehicle_type', 'car')
        
        if not plate_number:
            return jsonify({"status": "error", "message": "No plate number provided"})
        
        # Register vehicle entry
        token_id, slot_id, warning = vehicle_entry(plate_number, vehicle_type)
        
        if warning:
            return jsonify({"status": "error", "message": warning})
        
        return jsonify({
            "status": "success",
            "plate_number": plate_number,
            "vehicle_type": vehicle_type,
            "token_id": token_id,
            "slot_id": slot_id
        })
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})


@app.route('/api/recent_detections', methods=['GET'])
def api_recent_detections():
    """Get recent detection images from MongoDB"""
    try:
        # Return empty list for now - we'll implement this when MongoDB image storage is ready
        return jsonify([])
    except Exception as e:
        print(f"Error fetching recent detections: {e}")
        return jsonify([])


@app.route('/api/vehicle_image/<image_id>')
def get_vehicle_image(image_id):
    """Serve vehicle images from MongoDB"""
    try:
        # Return 404 for now - we'll implement this when MongoDB image storage is ready
        return "Image not found", 404
    except Exception as e:
        print(f"Error serving vehicle image: {e}")
        return "Error loading image", 500


@app.route('/api/plate_image/<image_id>')
def get_plate_image(image_id):
    """Serve plate images from MongoDB"""
    try:
        # Return 404 for now - we'll implement this when MongoDB image storage is ready
        return "Image not found", 404
    except Exception as e:
        print(f"Error serving plate image: {e}")
        return "Error loading image", 500


@app.route('/api/process_autonomy_with_slot', methods=['POST'])
def process_autonomy_with_slot():
    """
    API endpoint to process vehicle detection with specific slot selection
    """
    if autonomous_lock.locked():
        return jsonify({"status": "error", "message": "Transaction locked."}), 200

    autonomous_lock.acquire() # Lock the process to prevent duplicate entries
    
    try:
        data = request.get_json()
        plate_number = data.get('plate_number', 'UNKNOWN_PLATE')
        vehicle_type = data.get('vehicle_type', 'car')
        vehicle_image_b64 = data.get('vehicle_image_data')
        plate_image_b64 = data.get('plate_image_data')
        selected_slot = data.get('selected_slot')  # New parameter for slot selection

        if not plate_number or plate_number == "NO PLATE DETECTED":
            raise ValueError("No valid plate detected.")

        # 1. Store Images
        from uuid import uuid4
        detection_id = str(uuid4())[:8]
        
        if vehicle_image_b64:
            vehicle_image_data = base64.b64decode(vehicle_image_b64.encode('latin-1'))
            store_vehicle_image(vehicle_image_data, detection_id, plate_number, vehicle_type)
        
        if plate_image_b64:
            plate_image_data = base64.b64decode(plate_image_b64.encode('latin-1'))
            store_plate_image(plate_image_data, detection_id, plate_number)

        # 2. Perform Entry Transaction
        if selected_slot:
            # Reserve specific slot if selected
            token_id, slot_id, warning = reserve_specific_slot(plate_number, vehicle_type, selected_slot)
        else:
            # Use automatic slot assignment
            token_id, slot_id, warning = vehicle_entry(plate_number, vehicle_type)

        if warning:
            print(f"[AUTONOMY FAIL] {plate_number}: {warning}")
            return jsonify({"status": "warning", "message": warning})

        # 3. Success: Return details for client-side redirection
        return jsonify({
            "status": "success",
            "plate": plate_number,
            "slot": slot_id
        })

    except Exception as e:
        print(f"[AUTONOMY CRITICAL FAIL] {e}")
        return jsonify({"status": "error", "message": f"Critical Error: {str(e)}"}), 500
        
    finally:
        # IMPORTANT: Release the lock after successful or failed processing
        autonomous_lock.release()


@app.route('/api/enhanced_ocr', methods=['POST'])
def enhanced_ocr():
    """Enhanced OCR processing for uploaded images"""
    try:
        if 'image' not in request.files:
            return jsonify({"status": "error", "message": "No image file provided"})
        
        image = request.files['image']
        if image.filename == '':
            return jsonify({"status": "error", "message": "No image selected"})
        
        # Save uploaded image
        filename = secure_filename(image.filename or 'uploaded_image.jpg')
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        image.save(filepath)
        
        # Detect plate with enhanced processing
        plate_number, cropped_file = detect_plate_from_any(filepath)
        
        # If initial detection failed, try alternative methods
        if plate_number in ["No Plate Detected", "Image Read Error", "Plate Too Small"]:
            # Try with different preprocessing
            try:
                from plate_detector import detect_plate
                plate_number, cropped_file = detect_plate(filepath, 'car')
                
                # If still no success, try with bike preprocessing
                if plate_number in ["No Plate Detected", "Image Read Error", "Plate Too Small"]:
                    plate_number, cropped_file = detect_plate(filepath, 'bike')
            except Exception as e:
                print(f"Enhanced OCR attempt failed: {e}")
        
        # Return results
        return jsonify({
            "status": "success",
            "plate_number": plate_number,
            "cropped_file": cropped_file,
            "image_path": filepath
        })
        
    except Exception as e:
        print(f"Error in enhanced OCR: {e}")
        return jsonify({"status": "error", "message": f"OCR processing failed: {str(e)}"})

@app.route('/api/detect_vehicle_type', methods=['POST'])
def detect_vehicle_type_api():
    """API endpoint to detect vehicle type from image"""
    try:
        if 'image' not in request.files:
            return jsonify({"status": "error", "message": "No image file provided"})
        
        image = request.files['image']
        if image.filename == '':
            return jsonify({"status": "error", "message": "No image selected"})
        
        # Save uploaded image
        filename = secure_filename(image.filename or 'uploaded_image.jpg')
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        image.save(filepath)
        
        # Detect vehicle type
        vehicle_type = detect_vehicle_type_from_image(filepath)
        
        # If detection failed, return default
        if not vehicle_type:
            vehicle_type = 'car'
        
        return jsonify({
            "status": "success",
            "vehicle_type": vehicle_type
        })
        
    except Exception as e:
        print(f"Error in vehicle type detection: {e}")
        return jsonify({"status": "error", "message": f"Vehicle type detection failed: {str(e)}"})

@app.route('/initiate_upi_payment', methods=['POST'])
def initiate_upi_payment():
    """Initiate a UPI payment - in a real implementation, this would connect to a UPI payment gateway"""
    try:
        data = request.get_json()
        token_id = data.get('token_id')
        amount = data.get('amount')
        plate_number = data.get('plate_number')
        
        # In a real implementation, you would integrate with a UPI payment gateway like:
        # - Razorpay UPI
        # - Paytm UPI
        # - PhonePe UPI
        # - Google Pay API
        # - Any NPCI approved UPI gateway
        
        # For now, we'll generate a transaction ID and simulate the process
        transaction_id = "TXN" + datetime.now().strftime('%Y%m%d%H%M%S') + token_id[:4]
        
        # In a real implementation, you would:
        # 1. Call the UPI gateway API to create a payment request
        # 2. Get a payment URL or QR code
        # 3. Return that to the frontend
        
        return jsonify({
            "status": "success",
            "transaction_id": transaction_id,
            "message": "Payment initiated successfully",
            "upi_id": ADMIN_UPI,
            "amount": amount,
            "note": f"Parking fee for {plate_number}"
        })
    except Exception as e:
        print(f"Error initiating UPI payment: {e}")
        return jsonify({
            "status": "error",
            "message": "Error initiating payment"
        }), 500

@app.route('/payment_status')
def payment_status():
    """Check payment status - in a real implementation, this would connect to a UPI payment gateway"""
    try:
        token_id = request.args.get('token_id')
        
        # In a real implementation, you would check with your payment gateway API
        # For now, we'll check our database for payment status
        from mongodb_handler import get_db
        db = get_db()
        
        # Check if payment record exists for this token
        payment_record = db.payments.find_one({"token_id": token_id})
        parking_record = db.parking_records.find_one({"token_id": token_id})
        
        if payment_record or (parking_record and parking_record.get("payment_status") == "completed"):
            return jsonify({
                "status": "success",
                "message": "Payment successful",
                "transaction_id": payment_record.get("transaction_id") if payment_record else parking_record.get("transaction_id", "TXN" + datetime.now().strftime('%Y%m%d%H%M%S'))
            })
        else:
            # Simulate payment processing delay for demo
            import time
            import random
            
            # Simulate payment processing delay
            time.sleep(1)
            
            # 80% chance of success after check
            if random.random() < 0.8:
                # Simulate successful payment
                transaction_id = "TXN" + datetime.now().strftime('%Y%m%d%H%M%S')
                return jsonify({
                    "status": "success",
                    "message": "Payment successful",
                    "transaction_id": transaction_id
                })
            else:
                return jsonify({
                    "status": "pending",
                    "message": "Payment pending. Please complete the payment in your UPI app."
                })
    except Exception as e:
        print(f"Error checking payment status: {e}")
        return jsonify({
            "status": "error",
            "message": "Error checking payment status"
        })


@app.route('/generate_qr')
def generate_qr():
    """Generate QR code for UPI payment"""
    try:
        upi_id = request.args.get('upi_id', ADMIN_UPI)
        amount = request.args.get('amount', '0.00')
        note = request.args.get('note', 'Parking Payment')
        
        # Create UPI payment URL
        upi_url = f"upi://pay?pa={upi_id}&am={amount}&tn={note}"
        
        # Generate QR code
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(upi_url)
        qr.make(fit=True)
        
        # Create image
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Save to BytesIO object
        img_io = BytesIO()
        img.save(img_io, 'PNG')
        img_io.seek(0)
        
        return Response(img_io.getvalue(), mimetype='image/png')
    except Exception as e:
        print(f"Error generating QR code: {e}")
        # Return a default image or error response
        return Response("Error generating QR code", status=500)


@app.route('/generate_upi_qr')
def generate_upi_qr():
    """Generate and save QR code for UPI payment"""
    try:
        # Get parameters
        amount = request.args.get('amount', '0')
        note = request.args.get('note', 'Parking Payment')
        token_id = request.args.get('token_id', 'UNKNOWN')
        
        # Create UPI payment URL
        upi_url = f"upi://pay?pa={ADMIN_UPI}&am={amount}&tn={note}"
        
        # Generate QR code
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(upi_url)
        qr.make(fit=True)
        
        # Create image
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Save QR code to file
        qr_filename = f"upi_payment_{token_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        qr_filepath = os.path.join(app.config['QR_FOLDER'], qr_filename)
        img.save(qr_filepath)
        
        return jsonify({
            "status": "success",
            "qr_filename": qr_filename,
            "qr_url": url_for('static', filename=f'qr/{qr_filename}'),
            "upi_url": upi_url
        })
    except Exception as e:
        print(f"Error generating UPI QR code: {e}")
        return jsonify({
            "status": "error",
            "message": "Error generating QR code"
        }), 500


@app.route('/payment_success')
def payment_success():
    """Show payment receipt after successful payment"""
    user_phone = request.args.get('user_phone')
    try:
        # Get parameters from URL
        token_id = request.args.get('token_id')
        transaction_id = request.args.get('transaction_id', 'TXN' + datetime.now().strftime('%Y%m%d%H%M%S'))
        
        # Get parking record details
        if token_id:
            event_details = get_event_by_id(token_id)

            # If DB lookup failed, fall back to request args (useful for demo or when DB is down)
            if not event_details:
                print(f"Warning: No event found for token_id={token_id}. Falling back to request args for receipt.")
                plate_number = request.args.get('plate_number', 'N/A')
                slot_id = request.args.get('slot_id', 'N/A')
                entry_time = request.args.get('entry_time', 'N/A')
                exit_time = request.args.get('exit_time', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
                try:
                    duration = float(request.args.get('duration', 0))
                except Exception:
                    duration = 0
                try:
                    bill_amount = float(request.args.get('bill_amount', 0))
                except Exception:
                    bill_amount = 0
                try:
                    rate = float(request.args.get('rate', 30))
                except Exception:
                    rate = 30
            else:
                plate_number = event_details.get('plate_number', 'N/A')
                slot_id = event_details.get('slot_id', 'N/A')
                entry_time = event_details.get('entry_time', 'N/A')
                exit_time = event_details.get('exit_time', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
                duration = event_details.get('duration_hours', 0)
                bill_amount = event_details.get('bill_amount', 0)
                rate = event_details.get('hourly_rate', 30)
            
            try:
                amount_val = float(bill_amount)
            except Exception:
                amount_val = 0.0

            if user_phone:
                sms_text = (
                    f"Payment received for vehicle {plate_number} (Token {token_id}). "
                    f"Amount: ₹{amount_val:.2f}. Vehicle exited at {exit_time}. "
                    f"Thank you for using Smart Parking."
                )
                send_user_sms(user_phone, sms_text)
            
            # Calculate duration in minutes
            try:
                duration_minutes = round(float(duration) * 60) if isinstance(duration, (int, float)) else duration
            except Exception:
                duration_minutes = duration

            # Store payment details in session
            payment_details = {
                'token_id': token_id,
                'plate_number': plate_number,
                'vehicle_type': event_details.get('vehicle_type', 'car') if event_details else 'car',
                'entry_time': entry_time,
                'exit_time': exit_time,
                'duration': duration_minutes,
                'amount': float(bill_amount) if bill_amount is not None else 0.0,
                'status': 'paid',
                'payment_time': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
            
            session['payment_details'] = payment_details

            # Render receipt template with payment_details object
            return render_template("receipt.html", payment_details=payment_details)
        else:
            # Fallback if no token_id provided
            payment_details = {
                'token_id': 'N/A',
                'plate_number': request.args.get('plate_number', 'N/A'),
                'vehicle_type': 'car',
                'entry_time': request.args.get('entry_time', 'N/A'),
                'exit_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'duration': request.args.get('duration', 0),
                'amount': request.args.get('bill_amount', 0),
                'status': 'paid',
                'payment_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            }
            
            session['payment_details'] = payment_details
            return render_template("receipt.html", payment_details=payment_details)
    except Exception as e:
        print(f"Error in payment_success route: {e}")
        return "Error generating receipt", 500

def record_payment(token_id, transaction_id, amount, payment_method="UPI"):
    """Record payment in the database"""
    try:
        from mongodb_handler import record_payment_mongo
        return record_payment_mongo(token_id, transaction_id, amount, payment_method)
    except Exception as e:
        print(f"Error recording payment: {e}")
        return False

# ------------------ Startup ------------------
if __name__ == "__main__":
    try:
        # Initialize database
        ensure_slots_seeded()
        print("✅ MongoDB initialized successfully!")
        
        # Test SMS functionality
        if twilio_client:
            test_sms = send_admin_sms("🔔 Smart Parking System is now online!")
            if test_sms:
                print("✅ SMS test message sent successfully")
            else:
                print("⚠️ SMS test failed. Check Twilio configuration.")
        
        print("\n🚀 Starting Flask application...")
        print("📍 Server will be available at: http://127.0.0.1:5000")
        print("📍 Admin Panel: http://127.0.0.1:5000/admin")
        print("📍 Video Detection: http://127.0.0.1:5000/video_detection")
        
        app.run(debug=True, host='127.0.0.1', port=5000)
        
    except Exception as e:
        print(f"⚠️ Application startup failed: {e}")
        raise
