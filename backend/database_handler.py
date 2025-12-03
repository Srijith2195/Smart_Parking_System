# backend/db_handler.py
from pymongo import MongoClient
from bson.objectid import ObjectId
from datetime import datetime, timedelta
import os

# ✅ MongoDB connection (edit URI as needed)
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
DB_NAME = "smart_parking"

client = MongoClient(MONGO_URI)
db = client[DB_NAME]

# Collections
vehicles_col = db["vehicles"]
slots_col = db["slots"]

# ----------------- SLOT MANAGEMENT -----------------

def ensure_slots_seeded(total_slots=10):
    """Initialize slots in DB if not already created."""
    if slots_col.count_documents({}) == 0:
        for i in range(1, total_slots + 1):
            slots_col.insert_one({
                "slot_number": i,
                "is_occupied": False,
                "vehicle_number": None
            })
        print(f"[DB] {total_slots} slots seeded.")

def reset_all_slots():
    """Set all slots to available and clear vehicle numbers."""
    slots_col.update_many({}, {"$set": {"is_occupied": False, "vehicle_number": None}})
    print("[DB] All slots reset to available.")

def list_slots():
    return list(slots_col.find())

def list_available_slots():
    return list(slots_col.find({"is_occupied": False}))

def reserve_specific_slot(vehicle_number, slot_number):
    slot = slots_col.find_one({"slot_number": slot_number, "is_occupied": False})
    if not slot:
        return None
    slots_col.update_one(
        {"slot_number": slot_number},
        {"$set": {"is_occupied": True, "vehicle_number": vehicle_number}}
    )
    return slot_number

def release_slot(slot_number):
    slots_col.update_one(
        {"slot_number": slot_number},
        {"$set": {"is_occupied": False, "vehicle_number": None}}
    )

def get_parking_status():
    total = slots_col.count_documents({})
    occupied = slots_col.count_documents({"is_occupied": True})
    available = total - occupied
    return {"total": total, "occupied": occupied, "available": available}

# ----------------- VEHICLE MANAGEMENT -----------------

def vehicle_entry(vehicle_number, slot_number=None):
    """Register vehicle entry with assigned slot."""
    if slot_number:
        reserved = reserve_specific_slot(vehicle_number, slot_number)
        if not reserved:
            return None
    else:
        free_slot = slots_col.find_one({"is_occupied": False})
        if not free_slot:
            return None
        slot_number = free_slot["slot_number"]
        reserve_specific_slot(vehicle_number, slot_number)

    entry_time = datetime.now()
    record = {
        "vehicle_number": vehicle_number,
        "slot_number": slot_number,
        "entry_time": entry_time,
        "exit_time": None,
        "duration": None,
        "bill": None,
        "status": "active"
    }
    vehicles_col.insert_one(record)
    return slot_number

def vehicle_exit(vehicle_number):
    """Mark vehicle exit, calculate bill, and free slot."""
    active_record = vehicles_col.find_one({
        "vehicle_number": vehicle_number,
        "status": "active"
    })
    if not active_record:
        return None

    exit_time = datetime.now()
    duration = (exit_time - active_record["entry_time"]).total_seconds() / 3600
    bill = round(duration * 50, 2)  # ₹50/hour rate

    vehicles_col.update_one(
        {"_id": active_record["_id"]},
        {"$set": {
            "exit_time": exit_time,
            "duration": duration,
            "bill": bill,
            "status": "completed"
        }}
    )
    release_slot(active_record["slot_number"])

    return {"duration": duration, "bill": bill}

def get_active():
    return list(vehicles_col.find({"status": "active"}))

def get_history():
    return list(vehicles_col.find({"status": "completed"}))
