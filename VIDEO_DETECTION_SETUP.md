# Video-Based Vehicle and License Plate Detection Setup

## Overview
Your parking system now supports real-time video detection of vehicles and license plates! This enhancement allows you to:

- **Detect vehicles** (cars and bikes) in real-time video streams
- **Extract license plates** automatically from detected vehicles
- **Process parking entries** directly from video detections
- **Stream live video** with detection overlays

## Features Added

### 🎥 Video Detection Features
- Real-time vehicle detection using YOLO models
- Automatic license plate detection and OCR
- Live video streaming with detection overlays
- Automatic parking entry processing
- Detection history and logging

### 🚗 Vehicle Detection
- Detects cars, motorcycles, buses, and trucks
- Confidence-based filtering
- Bounding box visualization
- Vehicle type classification (car/bike)

### 🔍 License Plate Processing
- Plate detection within vehicle regions
- OCR text extraction
- Automatic cropping and saving
- Detection cooldown to prevent duplicates

## Installation

### 1. Install Dependencies
```bash
cd backend
pip install -r requirements.txt
```

### 2. Required Models
Ensure you have these model files:
- `models/yolov8_plate.pt` - License plate detection model
- `yolov8n.pt` - Vehicle detection model (YOLOv8n from Ultralytics)

### 3. Camera Setup
- Connect a USB webcam or use built-in camera
- Default camera index is 0
- For different cameras, modify the `video_source` parameter

## Usage

### 1. Start the Application
```bash
cd backend
python app.py
```

### 2. Access Video Detection
- Navigate to `http://localhost:5000`
- Click "🎥 Live Video Detection" button
- Or go directly to `http://localhost:5000/video_detection`

### 3. Using Video Detection
1. **Start Detection**: Click "▶ Start Detection" button
2. **Position Vehicles**: Place cars/bikes with visible license plates in camera view
3. **Automatic Detection**: System will detect vehicles and plates automatically
4. **Process Detection**: Click "🚗 Process Last Detection" to register for parking
5. **Stop Detection**: Click "⏹ Stop Detection" when done

## API Endpoints

### Video Detection Endpoints
- `GET /video_detection` - Video detection page
- `GET /video_feed` - Live video stream
- `POST /start_detection` - Start video detection
- `POST /stop_detection` - Stop video detection
- `GET /detection_status` - Get detection status
- `POST /process_detection` - Process detected vehicle for parking

### Example API Usage
```javascript
// Start detection
fetch('/start_detection', {
  method: 'POST',
  headers: {'Content-Type': 'application/x-www-form-urlencoded'},
  body: 'video_source=0'
});

// Process detection
fetch('/process_detection', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({
    plate_number: 'ABC123',
    vehicle_type: 'car'
  })
});
```

## Configuration

### Detection Settings
```python
# In video_detector.py
detection_cooldown = 2.0  # Minimum seconds between detections
confidence_threshold = 0.5  # Vehicle detection confidence
plate_confidence_threshold = 0.5  # Plate detection confidence
```

### Video Sources
- `0` - Default camera
- `1` - Second camera
- `"path/to/video.mp4"` - Video file
- `"rtsp://..."` - RTSP stream

## File Structure
```
backend/
├── video_detector.py          # Main video detection class
├── app.py                     # Flask app with video endpoints
├── templates/
│   ├── video_detection.html   # Video detection interface
│   └── index.html            # Updated main page
├── static/
│   └── captured_plates/      # Saved detection images
└── models/
    ├── yolov8_plate.pt       # Plate detection model
    └── yolov8n.pt           # Vehicle detection model
```

## Troubleshooting

### Common Issues

1. **Camera Not Found**
   - Check camera connection
   - Try different camera indices (0, 1, 2)
   - Verify camera permissions

2. **Poor Detection Accuracy**
   - Ensure good lighting
   - Position license plates clearly in view
   - Check model file paths
   - Adjust confidence thresholds

3. **Performance Issues**
   - Reduce video resolution
   - Lower detection frequency
   - Use GPU acceleration if available

4. **Import Errors**
   - Install all requirements: `pip install -r requirements.txt`
   - Check Python version compatibility
   - Verify OpenCV installation

### Debug Mode
Enable debug logging by setting:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Performance Tips

1. **Optimize Detection**
   - Use appropriate confidence thresholds
   - Implement detection cooldowns
   - Process frames at reduced frequency

2. **Memory Management**
   - Clear detection history periodically
   - Optimize image processing
   - Use efficient data structures

3. **Network Streaming**
   - Compress video frames
   - Use efficient encoding
   - Implement proper error handling

## Integration with Existing System

The video detection system integrates seamlessly with your existing parking system:

- **Database**: Uses existing MongoDB/MySQL database
- **Authentication**: Works with current authorization system
- **Slot Management**: Integrates with slot reservation system
- **Billing**: Uses existing billing calculations

## Future Enhancements

Potential improvements you can add:

1. **Multiple Camera Support**
2. **Advanced Vehicle Tracking**
3. **Real-time Analytics Dashboard**
4. **Mobile App Integration**
5. **Cloud-based Processing**
6. **AI-powered Vehicle Classification**

## Support

For issues or questions:
1. Check the troubleshooting section
2. Review error logs in the console
3. Verify all dependencies are installed
4. Test with sample images first

Happy detecting! 🚗🎥
