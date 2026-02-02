from flask import Flask, render_template, Response, jsonify, request, redirect, url_for, send_file
import cv2
import threading
import time
import os
import io
import numpy as np
from datetime import datetime
from dotenv import load_dotenv
import qrcode

# Import backend modules
import database_config as db
# Import specific functions that might not be in database_config wrapper
from mongodb_handler import get_recent_detections, get_vehicle_image, get_plate_image, get_currently_parked_vehicles, get_recent_activity, vehicle_forcible_exit_mongo

from video_detector import detector, start_video_detection, stop_video_detection, get_detector_status

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "supersecretkey")

# Ensure upload directories exist
os.makedirs(os.path.join("static", "uploads"), exist_ok=True)
os.makedirs(os.path.join("static", "captured_plates"), exist_ok=True)
os.makedirs(os.path.join("static", "cropped"), exist_ok=True)

# Initialize database
try:
    db.ensure_slots_seeded()
    print("✅ Database initialized")
except Exception as e:
    print(f"⚠️ Database initialization warning: {e}")

# Global variables
video_thread = None

def generate_payment_qr(amount, vehicle_info, token_id):
    """Generate UPI QR code for payment"""
    # UPI URL format: upi://pay?pa=<payee_vpa>&pn=<payee_name>&am=<amount>&tn=<note>
    # Using a dummy UPI ID for demonstration
    upi_id = "srisaikumarssk21@oksbi" 
    note = f"Parking {vehicle_info} {token_id}"
    
    upi_url = f"upi://pay?pa={upi_id}&pn=SmartPark&am={amount}&tn={note}"
    
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(upi_url)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Save to file
    filename = f"qr_{token_id}_{int(time.time())}.png"
    filepath = os.path.join("static", "uploads", filename)
    img.save(filepath)
    
    return filename

# --- Web Routes ---

@app.route('/')
def index():
    """Main dashboard page"""
    try:
        slots, total_vehicles = db.get_parking_status()
        # For the slots grid in index.html
        all_slots = db.list_slots()
        
        recent_detections = db.get_active(limit=5)
        return render_template('index.html', 
                             slots=slots, 
                             all_slots=all_slots,
                             current_vehicles=total_vehicles,
                             recent_detections=recent_detections)
    except Exception as e:
        print(f"Error rendering index: {e}")
        return render_template('index.html', error=str(e))

@app.route('/admin')
def admin():
    """Admin dashboard"""
    return render_template('admin.html')

@app.route('/dashboard')
def dashboard():
    """Alternative dashboard view"""
    return render_template('dashboard.html')

@app.route('/live_entry')
def live_entry():
    """Live vehicle entry page"""
    return render_template('live_entry.html')

@app.route('/video_detection')
def video_detection_page():
    """Video detection control page"""
    return render_template('video_detection.html')

@app.route('/history')
def history():
    """Parking history page"""
    history_data = db.get_history(limit=50)
    return render_template('history.html', history=history_data)

@app.route('/exit')
def exit_page():
    """Vehicle exit page (GET) or manual exit processing (POST is handled differently below if needed)"""
    return render_template('vehicle_exit.html')

@app.route('/payment')
def payment_page():
    """Payment page"""
    token = request.args.get('token')
    amount = request.args.get('amount')
    return render_template('payment.html', token=token, amount=amount)

# --- Form Actions (for index.html) ---

@app.route('/book_slot', methods=['POST'])
def book_slot():
    """Handle Manual Entry - Process uploaded image"""
    try:
        if 'image' not in request.files:
            return redirect(url_for('index'))
            
        file = request.files['image']
        if file.filename == '':
            return redirect(url_for('index'))

        # Save uploaded file
        filename = f"upload_{int(time.time())}.jpg"
        filepath = os.path.join("static", "uploads", filename)
        file.save(filepath)

        # Process image
        img = cv2.imread(filepath)
        if img is None:
             return render_template('index.html', warning="Could not read uploaded image.", slots=db.get_parking_status()[0], all_slots=db.list_slots())

        # Use detector
        frame_with_det, vehicles, plates = detector.detect_vehicles_and_plates(img)

        plate_number = None
        plate_image_filename = None
        vehicle_type = "car" # Default

        if plates and len(plates) > 0:
            # Sort by confidence
            plates.sort(key=lambda x: x['confidence'], reverse=True)
            best_plate = plates[0]
            plate_number = best_plate['text']
            
            # Save cropped plate for display
            x1, y1, x2, y2 = best_plate['bbox']
            crop = img[y1:y2, x1:x2]
            if crop.size > 0:
                plate_image_filename = f"plate_{int(time.time())}.jpg"
                cv2.imwrite(os.path.join("static", "cropped", plate_image_filename), crop)

        if vehicles and len(vehicles) > 0:
            # Find vehicle matching plate location or largest/most confident
            vehicles.sort(key=lambda x: x['confidence'], reverse=True)
            vehicle_type = vehicles[0]['type']

        if not plate_number:
            return render_template('index.html', warning="No license plate detected. Please try again or ensure the plate is visible.", slots=db.get_parking_status()[0], all_slots=db.list_slots())

        # Get available slots
        available_slots = db.list_available_slots(vehicle_type)

        return render_template('index.html',
                             plate_detected=True,
                             plate_number=plate_number,
                             vehicle_type=vehicle_type,
                             plate_image=plate_image_filename,
                             available_slots=available_slots,
                             slots=db.get_parking_status()[0],
                             all_slots=db.list_slots())

    except Exception as e:
        print(f"Error in book_slot: {e}")
        return render_template('index.html', warning=f"Processing error: {str(e)}", slots=db.get_parking_status()[0], all_slots=db.list_slots())

@app.route('/confirm_booking', methods=['POST'])
def confirm_booking():
    """Finalize booking after slot selection"""
    try:
        plate_number = request.form.get('plate_number')
        vehicle_type = request.form.get('vehicle_type')
        slot_id = request.form.get('slot_id')

        if not all([plate_number, vehicle_type, slot_id]):
            return redirect(url_for('index'))

        token_id, reserved_slot, error = db.reserve_specific_slot(plate_number, vehicle_type, slot_id)

        slots_status = db.get_parking_status()[0]
        all_slots = db.list_slots()

        if error:
            return render_template('index.html', booking_error=error, slots=slots_status, all_slots=all_slots)

        # Get pricing info
        slot_data = next((s for s in all_slots if s['slot_number'] == reserved_slot), None)
        pricing = f"₹{slot_data['hourly_rate']}/hour" if slot_data else "Standard Rate"

        return render_template('index.html', 
                             booking_success=True,
                             action="entry",
                             token_id=token_id,
                             slot_id=reserved_slot,
                             plate_number=plate_number,
                             vehicle_type=vehicle_type,
                             entry_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                             pricing_info=pricing,
                             slots=slots_status,
                             all_slots=all_slots)

    except Exception as e:
        return render_template('index.html', booking_error=str(e), slots=db.get_parking_status()[0], all_slots=db.list_slots())

@app.route('/exit', methods=['POST']) # Handle the POST form from index.html
def handle_exit_form():
    """Handle Manual Exit - Process uploaded image"""
    try:
        if 'image' not in request.files:
            return redirect(url_for('index'))
            
        file = request.files['image']
        if file.filename == '':
            return redirect(url_for('index'))

        filename = f"exit_upload_{int(time.time())}.jpg"
        filepath = os.path.join("static", "uploads", filename)
        file.save(filepath)

        img = cv2.imread(filepath)
        frame_with_det, vehicles, plates = detector.detect_vehicles_and_plates(img)

        plate_number = None
        plate_image_filename = None

        if plates and len(plates) > 0:
            plates.sort(key=lambda x: x['confidence'], reverse=True)
            plate_number = plates[0]['text']
            
            x1, y1, x2, y2 = plates[0]['bbox']
            crop = img[y1:y2, x1:x2]
            if crop.size > 0:
                plate_image_filename = f"exit_plate_{int(time.time())}.jpg"
                cv2.imwrite(os.path.join("static", "cropped", plate_image_filename), crop)
        
        slots_status = db.get_parking_status()[0]
        all_slots = db.list_slots()

        if not plate_number:
             return render_template('index.html', warning="No license plate detected for exit.", slots=slots_status, all_slots=all_slots)

        # Process Exit
        token_id, bill_amount, slot_id, error = db.vehicle_exit_mongo(plate_number)

        if error:
            return render_template('index.html', warning=error, slots=slots_status, all_slots=all_slots, plate_number=plate_number)

        # Generate QR Code
        qr_filename = generate_payment_qr(bill_amount, plate_number, token_id)

        return render_template('index.html',
                             action="exit",
                             plate_number=plate_number,
                             token_id=token_id,
                             slot_id=slot_id,
                             bill=bill_amount,
                             plate_image=plate_image_filename,
                             qr_code=qr_filename,
                             slots=slots_status,
                             all_slots=all_slots)

    except Exception as e:
        return render_template('index.html', warning=f"Error processing exit: {str(e)}", slots=db.get_parking_status()[0], all_slots=db.list_slots())

# --- Video Streaming Routes ---

@app.route('/video_feed')
def video_feed():
    """Video streaming route"""
    return Response(detector.generate_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/start_detection', methods=['POST'])
@app.route('/start_detection', methods=['POST']) # Alias for convenient JS access
def start_detection():
    """Start video detection"""
    global video_thread
    try:
        if not detector.is_detecting:
            video_thread = start_video_detection()
            return jsonify({"status": "success", "message": "Detection started"})
        return jsonify({"status": "warning", "message": "Detection already running"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/stop_detection', methods=['POST'])
@app.route('/stop_detection', methods=['POST']) # Alias
def stop_detection():
    """Stop video detection"""
    try:
        stop_video_detection()
        return jsonify({"status": "success", "message": "Detection stopped"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/detector_status')
@app.route('/detection_status') # Alias
def detector_status_api():
    """Get detector status"""
    status = get_detector_status()
    # Enriched status with recent detections for the frontend polling
    try:
        recent = get_recent_detections(limit=5)
        # Transform detections to match frontend expectation if needed, 
        # or just pass them if they match.
        # Frontend expects: recent_detections array
        # Backend get_recent_detections returns dict with 'plate_number', 'vehicle_type', 'timestamp' etc.
        # Frontend JS (video_detection.html line 270) passes data.recent_detections to updateDetectionLog
        # updateDetectionLog expects: { plate: {text}, vehicle: {type, confidence}, timestamp }
        # BUT get_recent_detections returns db records. 
        # The detector.recent_detections_deque holds the live objects.
        
        # We should merge live info from detector
        live_detections = detector.get_recent_detections(limit=5)
        status['recent_detections'] = live_detections
    except Exception as e:
        print(f"Status update error: {e}")
    
    return jsonify(status)

@app.route('/process_detection', methods=['POST'])
def process_detection_api():
    """Process a detection from the video feed (Manual trigger from UI)"""
    try:
        data = request.json
        plate_number = data.get('plate_number')
        vehicle_type = data.get('vehicle_type', 'car')
        
        if not plate_number:
            return jsonify({"status": "error", "message": "Plate number required"}), 400
            
        token_id, slot_id, error = db.vehicle_entry_mongo(plate_number, vehicle_type)
        
        if error:
            return jsonify({"status": "error", "message": error}), 400
            
        return jsonify({
            "status": "success",
            "message": f"Vehicle parked in slot {slot_id}",
            "token_id": token_id,
            "slot_id": slot_id,
            "plate_number": plate_number,
            "vehicle_type": vehicle_type
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# --- API Routes ---

@app.route('/api/entry', methods=['POST'])
def vehicle_entry():
    """Handle vehicle entry"""
    try:
        data = request.json
        plate_number = data.get('plate_number')
        vehicle_type = data.get('vehicle_type', 'car')
        
        if not plate_number:
            return jsonify({"status": "error", "message": "Plate number required"}), 400
            
        token_id, slot_id, error = db.vehicle_entry_mongo(plate_number, vehicle_type)
        
        if error:
            return jsonify({"status": "error", "message": error}), 400
            
        return jsonify({
            "status": "success",
            "message": f"Vehicle parked in slot {slot_id}",
            "token_id": token_id,
            "slot_id": slot_id
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/exit', methods=['POST'])
def vehicle_exit():
    """Handle vehicle exit"""
    try:
        data = request.json
        plate_number = data.get('plate_number')
        
        if not plate_number:
            return jsonify({"status": "error", "message": "Plate number required"}), 400
            
        token_id, bill_amount, slot_id, error = db.vehicle_exit_mongo(plate_number)
        
        if error:
            return jsonify({"status": "error", "message": error}), 400
            
        return jsonify({
            "status": "success",
            "message": f"Vehicle exited from slot {slot_id}",
            "bill_amount": bill_amount,
            "token_id": token_id
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/slots')
@app.route('/api/live_slots') # Alias for index.html
def get_slots():
    """Get all slots status"""
    try:
        slots = db.list_slots()
        return jsonify({"status": "success", "slots": slots})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/reserve', methods=['POST'])
def reserve_slot():
    """Reserve a specific slot"""
    try:
        data = request.json
        plate_number = data.get('plate_number')
        vehicle_type = data.get('vehicle_type')
        slot_id = data.get('slot_id')
        
        if not all([plate_number, vehicle_type, slot_id]):
            return jsonify({"status": "error", "message": "Missing required fields"}), 400
            
        token_id, reserved_slot, error = db.reserve_specific_slot(plate_number, vehicle_type, slot_id)
        
        if error:
            return jsonify({"status": "error", "message": error}), 400
            
        return jsonify({
            "status": "success",
            "message": f"Slot {reserved_slot} reserved successfully",
            "token_id": token_id
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/stats')
def get_stats():
    """Get dashboard statistics"""
    try:
        slots, total_vehicles = db.get_parking_status()
        return jsonify({
            "slots": slots,
            "total_vehicles": total_vehicles
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# --- Image Serving Routes ---

@app.route('/api/recent_detections')
def recent_detections_api_db():
    """Get recent detections from DB (with image IDs)"""
    try:
        detections = get_recent_detections(limit=10)
        return jsonify(detections)
    except Exception as e:
        print(f"Error getting recent detections: {e}")
        return jsonify([])

@app.route('/api/parked_vehicles')
def parked_vehicles_api():
    """Get currently parked vehicles for admin panel"""
    try:
        vehicles = get_currently_parked_vehicles()
        return jsonify({"status": "success", "vehicles": vehicles})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/recent_activity')
def recent_activity_api():
    """Get recent activity for admin panel"""
    try:
        limit = int(request.args.get('limit', 20))
        activities = get_recent_activity(limit=limit)
        return jsonify({"status": "success", "activities": activities})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/forcible_exit', methods=['POST'])
def forcible_exit_api():
    """Forcible exit for admin panel"""
    try:
        plate_number = request.form.get('plate_number')
        if not plate_number:
             return jsonify({"status": "error", "message": "Plate number required"}), 400
             
        token_id, bill_amount, slot_id, error = vehicle_forcible_exit_mongo(plate_number)
        
        if error:
            return jsonify({"status": "error", "message": error}), 400
            
        return jsonify({
            "status": "success",
            "message": "Forcible exit successful",
            "plate_number": plate_number,
            "slot_id": slot_id,
            "bill_amount": bill_amount,
            "token_id": token_id
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/vehicle_image/<file_id>')
def serve_vehicle_image(file_id):
    """Serve vehicle image from GridFS"""
    try:
        image_data = get_vehicle_image(file_id)
        return Response(image_data, mimetype='image/jpeg')
    except Exception as e:
        return jsonify({"error": str(e)}), 404

@app.route('/api/plate_image/<file_id>')
def serve_plate_image(file_id):
    """Serve plate image from GridFS"""
    try:
        image_data = get_plate_image(file_id)
        return Response(image_data, mimetype='image/jpeg')
    except Exception as e:
        return jsonify({"error": str(e)}), 404

@app.route('/receipt/<token_id>')
def receipt_page(token_id):
    """Serve receipt page"""
    try:
        record = db.get_event_by_id(token_id)
        if not record:
             return render_template('index.html', warning="Receipt not found")
        
        return render_template('receipt.html', record=record, now=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    except Exception as e:
        return render_template('index.html', warning=f"Error loading receipt: {e}")


PAYMENT_STATUS = {}

@app.route('/check_payment/<token_id>')
def check_payment_status(token_id):
    """
    Check real payment status.
    Returns False until the payment is marked as received.
    """
    try:
        # 1. Check in-memory store
        is_paid = PAYMENT_STATUS.get(token_id, False)
        
        # 2. If not in memory, check DB (for resilience)
        if not is_paid:
            record = db.get_event_by_id(token_id)
            if record and record.get("payment_status") == "PAID":
                is_paid = True
                PAYMENT_STATUS[token_id] = True # Cache it
                
        return jsonify({"paid": is_paid})
    except Exception as e:
        return jsonify({"error": str(e), "paid": False})

@app.route('/simulate_payment/<token_id>', methods=['POST'])
def simulate_payment(token_id):
    """
    Simulate a Webhook callback from a payment gateway.
    """
    try:
        PAYMENT_STATUS[token_id] = True
        
        # Also update DB
        db.mark_payment_as_paid(token_id)
        
        return jsonify({"success": True, "message": "Payment Simulated"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
