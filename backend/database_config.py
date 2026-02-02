"""
Database configuration - MongoDB ONLY
Exclusively uses MongoDB without any fallback options
"""

import os
from typing import Optional, Tuple, Dict, Any, List

# MongoDB Configuration - No fallback options
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB = os.getenv("MONGODB_DB", "parking_system")

# Import MongoDB requirements
try:
    from pymongo import MongoClient
    from pymongo.errors import PyMongoError
    MONGODB_AVAILABLE = True
    print("✅ MongoDB client imported successfully")
except ImportError as e:
    raise ImportError(f"❌ MongoDB is required but PyMongo is not available: {e}. Please install: pip install pymongo")

def get_database_type():
    """Verify MongoDB connection - MongoDB ONLY"""
    try:
        client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
        client.admin.command('ping')
        client.close()
        print("✅ MongoDB connection verified")
        return "mongodb"
    except Exception as e:
        raise RuntimeError(f"❌ MongoDB connection failed: {e}. Please ensure MongoDB is running at {MONGODB_URI}")

# Database type for this session
DB_TYPE = get_database_type()
print(f"🗄️ Using database: {DB_TYPE.upper()} (MongoDB ONLY)")

# Import MongoDB functions - Required
try:
    from mongodb_handler import (
        get_or_create_config as get_or_create_config_mongo,
        set_capacity as set_capacity_mongo,
        vehicle_entry_mongo as vehicle_entry_mongo_func,
        vehicle_exit_mongo as vehicle_exit_mongo_func,
        list_available_slots as list_available_slots_mongo,
        get_parking_status as get_parking_status_mongo,
        get_active as get_active_mongo,
        get_history as get_history_mongo,
        ensure_slots_seeded as ensure_slots_seeded_mongo,
        list_slots as list_slots_mongo,
        reserve_specific_slot as reserve_specific_slot_mongo,
        get_event_by_id as get_event_by_id_mongo,
        mark_payment_as_paid as mark_payment_as_paid_mongo
    )
    print("✅ MongoDB handler functions imported successfully")
except ImportError as e:
    raise ImportError(f"❌ MongoDB handler functions are required but not available: {e}")

# Wrapper functions - MongoDB ONLY
def get_or_create_config() -> Dict[str, Any]:
    """Get or create configuration - MongoDB ONLY"""
    try:
        return get_or_create_config_mongo()
    except Exception as e:
        raise RuntimeError(f"❌ MongoDB operation failed: {e}")

def set_capacity(car_capacity: Optional[int] = None, bike_capacity: Optional[int] = None) -> Dict[str, Any]:
    """Set capacity - MongoDB ONLY"""
    try:
        return set_capacity_mongo(car_capacity, bike_capacity)
    except Exception as e:
        raise RuntimeError(f"❌ MongoDB operation failed: {e}")

def vehicle_entry_mongo(plate_number: str, vehicle_type: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """Vehicle entry - MongoDB ONLY"""
    try:
        return vehicle_entry_mongo_func(plate_number, vehicle_type)
    except Exception as e:
        raise RuntimeError(f"❌ MongoDB vehicle entry failed: {e}")

def vehicle_exit_mongo(plate_number: str) -> Tuple[Optional[str], Optional[float], Optional[str], Optional[str]]:
    """Vehicle exit - MongoDB ONLY"""
    try:
        return vehicle_exit_mongo_func(plate_number)
    except Exception as e:
        raise RuntimeError(f"❌ MongoDB vehicle exit failed: {e}")

def list_available_slots(vehicle_type: str):
    """List available slots - MongoDB ONLY"""
    try:
        return list_available_slots_mongo(vehicle_type)
    except Exception as e:
        raise RuntimeError(f"❌ MongoDB list slots failed: {e}")

def get_parking_status():
    """Get parking status - MongoDB ONLY"""
    try:
        return get_parking_status_mongo()
    except Exception as e:
        raise RuntimeError(f"❌ MongoDB parking status failed: {e}")

def get_active(limit: int = 100):
    """Get active records - MongoDB ONLY"""
    try:
        return get_active_mongo(limit)
    except Exception as e:
        raise RuntimeError(f"❌ MongoDB get active failed: {e}")

def get_history(limit: int = 100):
    """Get history records - MongoDB ONLY"""
    try:
        return get_history_mongo(limit)
    except Exception as e:
        raise RuntimeError(f"❌ MongoDB get history failed: {e}")

def ensure_slots_seeded():
    """Ensure slots are seeded - MongoDB ONLY"""
    try:
        return ensure_slots_seeded_mongo()
    except Exception as e:
        raise RuntimeError(f"❌ MongoDB slots seeding failed: {e}")

def list_slots():
    """List all slots - MongoDB ONLY"""
    try:
        return list_slots_mongo()
    except Exception as e:
        raise RuntimeError(f"❌ MongoDB list all slots failed: {e}")

def reserve_specific_slot(plate_number: str, vehicle_type: str, slot_number: str):
    """Reserve specific slot - MongoDB ONLY"""
    try:
        return reserve_specific_slot_mongo(plate_number, vehicle_type, slot_number)
    except Exception as e:
        raise RuntimeError(f"❌ MongoDB slot reservation failed: {e}")

def get_event_by_id(event_id: str):
    """Get specific parking event - MongoDB ONLY"""
    try:
        return get_event_by_id_mongo(event_id)
    except Exception as e:
        raise RuntimeError(f"❌ MongoDB get event failed: {e}")

def mark_payment_as_paid(token_id: str):
    """Mark payment as paid - MongoDB ONLY"""
    try:
        return mark_payment_as_paid_mongo(token_id)
    except Exception as e:
        raise RuntimeError(f"❌ MongoDB update payment failed: {e}")

# Additional helper functions
def get_slots() -> Dict[str, Any]:
    """Get slots information - MongoDB ONLY"""
    try:
        cfg = get_or_create_config()
        capacity = cfg.get("capacity", {})
        occupied = cfg.get("occupied", {})
        return {
            "capacity": capacity,
            "occupied": occupied,
            "available": {
                "car": max(0, int(capacity.get("car", 0)) - int(occupied.get("car", 0))),
                "bike": max(0, int(capacity.get("bike", 0)) - int(occupied.get("bike", 0))),
            }
        }
    except Exception as e:
        raise RuntimeError(f"❌ MongoDB get slots failed: {e}")

def get_database_info():
    """Get information about current database - MongoDB ONLY"""
    return {
        "type": "mongodb",
        "mongodb_available": True,
        "sqlite_available": False,
        "use_sqlite": False,
        "mongodb_uri": MONGODB_URI,
        "mongodb_db": MONGODB_DB
    }

# Verify MongoDB setup on import
print("🔍 Verifying MongoDB setup...")
try:
    test_config = get_or_create_config()
    print(f"✅ MongoDB setup verified - Config loaded successfully")
except Exception as e:
    print(f"❌ MongoDB setup verification failed: {e}")
    raise