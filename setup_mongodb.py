#!/usr/bin/env python3
"""
MongoDB setup script for vehicle access control system
This script sets up MongoDB connection and initializes the database
"""

import sys
import os
from datetime import datetime

# Add backend directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

def test_mongodb_connection():
    """Test MongoDB connection"""
    print("🔍 Testing MongoDB Connection")
    print("=" * 40)
    
    try:
        from pymongo import MongoClient
        
        # Test connection
        client = MongoClient("mongodb://localhost:27017", serverSelectionTimeoutMS=5000)
        client.admin.command('ping')
        print("✅ MongoDB connection successful")
        
        # Test database access
        db = client.parking_system
        collections = db.list_collection_names()
        print(f"✅ Database access successful")
        print(f"   Database: parking_system")
        print(f"   Collections: {collections}")
        
        client.close()
        return True
        
    except Exception as e:
        print(f"❌ MongoDB connection failed: {e}")
        print("\n💡 Solutions:")
        print("1. Install MongoDB Community Server")
        print("2. Start MongoDB service: net start MongoDB")
        print("3. Or use MongoDB Atlas (cloud)")
        return False

def setup_database():
    """Setup database with required collections and indexes"""
    print("\n🏗️ Setting up Database")
    print("=" * 30)
    
    try:
        from mongodb_handler import ensure_indexes, ensure_slots_seeded, get_or_create_config
        
        # Ensure indexes
        ensure_indexes()
        print("✅ Database indexes created")
        
        # Seed slots
        ensure_slots_seeded()
        print("✅ Parking slots seeded")
        
        # Get configuration
        config = get_or_create_config()
        print(f"✅ Configuration loaded")
        print(f"   Car capacity: {config['capacity']['car']}")
        print(f"   Bike capacity: {config['capacity']['bike']}")
        
        return True
        
    except Exception as e:
        print(f"❌ Database setup failed: {e}")
        return False

def test_image_storage():
    """Test image storage functionality"""
    print("\n📸 Testing Image Storage")
    print("=" * 30)
    
    try:
        from mongodb_handler import store_vehicle_image, store_plate_image, get_vehicle_image, get_plate_image
        import cv2
        import numpy as np
        
        # Create test images
        test_vehicle = np.zeros((100, 200, 3), dtype=np.uint8)
        test_plate = np.zeros((50, 150, 3), dtype=np.uint8)
        
        # Encode as JPEG
        _, vehicle_buffer = cv2.imencode('.jpg', test_vehicle)
        _, plate_buffer = cv2.imencode('.jpg', test_plate)
        
        # Store test images
        detection_id = f"test_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        vehicle_file_id = store_vehicle_image(
            vehicle_buffer.tobytes(),
            detection_id,
            "TEST123",
            "car"
        )
        print(f"✅ Vehicle image stored: {vehicle_file_id}")
        
        plate_file_id = store_plate_image(
            plate_buffer.tobytes(),
            detection_id,
            "TEST123"
        )
        print(f"✅ Plate image stored: {plate_file_id}")
        
        # Test retrieval
        retrieved_vehicle = get_vehicle_image(vehicle_file_id)
        retrieved_plate = get_plate_image(plate_file_id)
        
        print(f"✅ Image retrieval successful")
        print(f"   Vehicle image size: {len(retrieved_vehicle)} bytes")
        print(f"   Plate image size: {len(retrieved_plate)} bytes")
        
        return True
        
    except Exception as e:
        print(f"❌ Image storage test failed: {e}")
        return False

def main():
    """Main setup function"""
    print("🗄️ MongoDB Setup for Vehicle Access Control")
    print("=" * 50)
    
    # Test MongoDB connection
    mongodb_ok = test_mongodb_connection()
    if not mongodb_ok:
        print("\n❌ MongoDB setup failed. Please install and start MongoDB first.")
        print("\nQuick setup:")
        print("1. Download MongoDB Community Server")
        print("2. Install and start service")
        print("3. Run this script again")
        return False
    
    # Setup database
    db_ok = setup_database()
    if not db_ok:
        print("\n❌ Database setup failed")
        return False
    
    # Test image storage
    storage_ok = test_image_storage()
    if not storage_ok:
        print("\n⚠️ Image storage test failed, but basic functionality should work")
    
    print("\n🎉 MongoDB setup completed successfully!")
    print("\nNext steps:")
    print("1. Run: python backend/app.py")
    print("2. Open: http://localhost:5000")
    print("3. Click: 'Live Video Detection'")
    print("4. Test vehicle detection with your camera")
    
    return True

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nSetup interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)
