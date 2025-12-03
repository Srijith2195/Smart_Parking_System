import os
import sqlite3
from datetime import datetime
from typing import Optional, Tuple, Dict, Any, List
import json

# SQLite fallback for when MongoDB is not available
class SQLiteDB:
    def __init__(self, db_path="parking_system_sqlite.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize SQLite database with required tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create parking_records table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS parking_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plate_number TEXT NOT NULL,
                token_id TEXT UNIQUE NOT NULL,
                vehicle_type TEXT NOT NULL,
                slot_id TEXT,
                entry_time DATETIME,
                exit_time DATETIME,
                status TEXT DEFAULT 'active',
                bill_amount REAL DEFAULT 0.0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create slots table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS slots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slot_id TEXT UNIQUE NOT NULL,
                vehicle_type TEXT NOT NULL,
                occupied BOOLEAN DEFAULT FALSE,
                current_vehicle TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create config table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS config (
                id INTEGER PRIMARY KEY,
                capacity_car INTEGER DEFAULT 15,
                capacity_bike INTEGER DEFAULT 20,
                occupied_car INTEGER DEFAULT 0,
                occupied_bike INTEGER DEFAULT 0,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def get_connection(self):
        return sqlite3.connect(self.db_path)

# Global SQLite instance
sqlite_db = SQLiteDB()

def get_or_create_config_sqlite() -> Dict[str, Any]:
    """Get or create configuration using SQLite"""
    conn = sqlite_db.get_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM config WHERE id = 1')
    config = cursor.fetchone()
    
    if not config:
        # Create default config
        cursor.execute('''
            INSERT INTO config (id, capacity_car, capacity_bike, occupied_car, occupied_bike)
            VALUES (1, 15, 20, 0, 0)
        ''')
        conn.commit()
        return {
            "_id": "parking_config",
            "capacity": {"car": 15, "bike": 20},
            "occupied": {"car": 0, "bike": 0}
        }
    else:
        return {
            "_id": "parking_config",
            "capacity": {"car": config[1], "bike": config[2]},
            "occupied": {"car": config[3], "bike": config[4]}
        }
    
    conn.close()

def set_capacity_sqlite(car_capacity: Optional[int] = None, bike_capacity: Optional[int] = None) -> Dict[str, Any]:
    """Set capacity using SQLite"""
    conn = sqlite_db.get_connection()
    cursor = conn.cursor()
    
    updates = []
    if car_capacity is not None:
        updates.append(('capacity_car', max(0, int(car_capacity))))
    if bike_capacity is not None:
        updates.append(('capacity_bike', max(0, int(bike_capacity))))
    
    for field, value in updates:
        cursor.execute(f'UPDATE config SET {field} = ?, updated_at = CURRENT_TIMESTAMP WHERE id = 1', (value,))
    
    conn.commit()
    conn.close()
    return get_or_create_config_sqlite()

def vehicle_entry_sqlite(plate_number: str, vehicle_type: str) -> Tuple[str, str, Optional[str]]:
    """Vehicle entry using SQLite"""
    conn = sqlite_db.get_connection()
    cursor = conn.cursor()
    
    # Check if vehicle is already parked
    cursor.execute('SELECT * FROM parking_records WHERE plate_number = ? AND status = "active"', (plate_number,))
    existing = cursor.fetchone()
    
    if existing:
        conn.close()
        return "", "", f"Vehicle {plate_number} is already parked"
    
    # Get available slot
    slot_id = get_available_slot_sqlite(vehicle_type)
    if not slot_id:
        conn.close()
        return "", "", f"No available {vehicle_type} slots"
    
    # Create token and entry record
    token_id = f"T{datetime.now().strftime('%Y%m%d%H%M%S')}{plate_number[:3]}"
    
    cursor.execute('''
        INSERT INTO parking_records (plate_number, token_id, vehicle_type, slot_id, entry_time, status)
        VALUES (?, ?, ?, ?, ?, 'active')
    ''', (plate_number, token_id, vehicle_type, slot_id, datetime.now()))
    
    # Update slot as occupied
    cursor.execute('UPDATE slots SET occupied = TRUE, current_vehicle = ? WHERE slot_id = ?', (plate_number, slot_id))
    
    # Update occupied count
    cursor.execute(f'UPDATE config SET occupied_{vehicle_type} = occupied_{vehicle_type} + 1 WHERE id = 1')
    
    conn.commit()
    conn.close()
    
    return token_id, slot_id, None

def vehicle_exit_sqlite(plate_number: str) -> Tuple[str, float, str, Optional[str]]:
    """Vehicle exit using SQLite"""
    conn = sqlite_db.get_connection()
    cursor = conn.cursor()
    
    # Find active parking record
    cursor.execute('SELECT * FROM parking_records WHERE plate_number = ? AND status = "active"', (plate_number,))
    record = cursor.fetchone()
    
    if not record:
        conn.close()
        return "", 0.0, "", f"Vehicle {plate_number} not found in parking"
    
    # Calculate bill
    entry_time = datetime.fromisoformat(record[5])  # entry_time
    exit_time = datetime.now()
    duration = (exit_time - entry_time).total_seconds() / 3600  # hours
    
    # Billing rates
    rate = 30 if record[3] == 'car' else 15  # per hour
    bill = max(rate, rate * duration)  # minimum 1 hour charge
    
    # Update record
    cursor.execute('''
        UPDATE parking_records 
        SET exit_time = ?, status = 'completed', bill_amount = ?
        WHERE token_id = ?
    ''', (exit_time, bill, record[2]))
    
    # Free up slot
    cursor.execute('UPDATE slots SET occupied = FALSE, current_vehicle = NULL WHERE slot_id = ?', (record[4],))
    
    # Update occupied count
    cursor.execute(f'UPDATE config SET occupied_{record[3]} = occupied_{record[3]} - 1 WHERE id = 1')
    
    conn.commit()
    conn.close()
    
    return record[2], bill, record[4], None  # token_id, bill, slot_id, warning

def get_available_slot_sqlite(vehicle_type: str) -> Optional[str]:
    """Get available slot using SQLite"""
    conn = sqlite_db.get_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT slot_id FROM slots WHERE vehicle_type = ? AND occupied = FALSE LIMIT 1', (vehicle_type,))
    result = cursor.fetchone()
    conn.close()
    
    return result[0] if result else None

def list_available_slots_sqlite(vehicle_type: str) -> List[Dict[str, Any]]:
    """List available slots using SQLite"""
    conn = sqlite_db.get_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT slot_id FROM slots WHERE vehicle_type = ? AND occupied = FALSE', (vehicle_type,))
    results = cursor.fetchall()
    conn.close()
    
    return [{"slot_number": row[0], "slot_type": vehicle_type.upper()} for row in results]

def get_parking_status_sqlite() -> Tuple[List[Tuple], int]:
    """Get parking status using SQLite"""
    conn = sqlite_db.get_connection()
    cursor = conn.cursor()
    
    # Get slots status
    cursor.execute('''
        SELECT vehicle_type, 
               COUNT(*) as total,
               SUM(CASE WHEN occupied = TRUE THEN 1 ELSE 0 END) as occupied
        FROM slots 
        GROUP BY vehicle_type
    ''')
    slots = cursor.fetchall()
    
    # Get total vehicles
    cursor.execute('SELECT COUNT(*) FROM parking_records WHERE status = "active"')
    total_vehicles = cursor.fetchone()[0]
    
    conn.close()
    
    return slots, total_vehicles

def get_active_sqlite(limit: int = 100) -> List[Dict[str, Any]]:
    """Get active parking records using SQLite"""
    conn = sqlite_db.get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT plate_number, vehicle_type, slot_id, entry_time, token_id
        FROM parking_records 
        WHERE status = "active"
        ORDER BY entry_time DESC
        LIMIT ?
    ''', (limit,))
    
    results = cursor.fetchall()
    conn.close()
    
    return [
        {
            "plate_number": row[0],
            "vehicle_type": row[1],
            "slot_id": row[2],
            "entry_time": row[3],
            "token_id": row[4]
        }
        for row in results
    ]

def get_history_sqlite(limit: int = 100) -> List[Dict[str, Any]]:
    """Get parking history using SQLite"""
    conn = sqlite_db.get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT plate_number, vehicle_type, slot_id, entry_time, exit_time, bill_amount
        FROM parking_records 
        WHERE status = "completed"
        ORDER BY exit_time DESC
        LIMIT ?
    ''', (limit,))
    
    results = cursor.fetchall()
    conn.close()
    
    return [
        {
            "plate_number": row[0],
            "vehicle_type": row[1],
            "slot_id": row[2],
            "entry_time": row[3],
            "exit_time": row[4],
            "bill_amount": row[5]
        }
        for row in results
    ]

def ensure_slots_seeded_sqlite():
    """Ensure slots are seeded using SQLite"""
    conn = sqlite_db.get_connection()
    cursor = conn.cursor()
    
    # Check if slots exist
    cursor.execute('SELECT COUNT(*) FROM slots')
    count = cursor.fetchone()[0]
    
    if count == 0:
        # Seed car slots
        for i in range(1, 16):  # 15 car slots
            cursor.execute('INSERT INTO slots (slot_id, vehicle_type) VALUES (?, ?)', (f"C{i:02d}", "car"))
        
        # Seed bike slots
        for i in range(1, 21):  # 20 bike slots
            cursor.execute('INSERT INTO slots (slot_id, vehicle_type) VALUES (?, ?)', (f"B{i:02d}", "bike"))
        
        conn.commit()
    
    conn.close()

def list_slots_sqlite() -> List[Dict[str, Any]]:
    """List all slots using SQLite"""
    conn = sqlite_db.get_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT slot_id, vehicle_type, occupied, current_vehicle FROM slots ORDER BY slot_id')
    results = cursor.fetchall()
    conn.close()
    
    return [
        {
            "slot_number": row[0],
            "slot_type": row[1].upper(),
            "is_available": not row[2],
            "current_vehicle": row[3] if row[3] else None
        }
        for row in results
    ]

def reserve_specific_slot_sqlite(plate_number: str, vehicle_type: str, slot_number: str) -> Tuple[str, str, Optional[str]]:
    """Reserve specific slot using SQLite"""
    conn = sqlite_db.get_connection()
    cursor = conn.cursor()
    
    # Check if slot exists and is available
    cursor.execute('SELECT occupied FROM slots WHERE slot_id = ? AND vehicle_type = ?', (slot_number, vehicle_type))
    slot = cursor.fetchone()
    
    if not slot:
        conn.close()
        return "", "", f"Slot {slot_number} not found for {vehicle_type}"
    
    if slot[0]:  # occupied
        conn.close()
        return "", "", f"Slot {slot_number} is already occupied"
    
    # Check if vehicle is already parked
    cursor.execute('SELECT * FROM parking_records WHERE plate_number = ? AND status = "active"', (plate_number,))
    existing = cursor.fetchone()
    
    if existing:
        conn.close()
        return "", "", f"Vehicle {plate_number} is already parked"
    
    # Create token and entry record
    token_id = f"T{datetime.now().strftime('%Y%m%d%H%M%S')}{plate_number[:3]}"
    
    cursor.execute('''
        INSERT INTO parking_records (plate_number, token_id, vehicle_type, slot_id, entry_time, status)
        VALUES (?, ?, ?, ?, ?, 'active')
    ''', (plate_number, token_id, vehicle_type, slot_number, datetime.now()))
    
    # Update slot as occupied
    cursor.execute('UPDATE slots SET occupied = TRUE, current_vehicle = ? WHERE slot_id = ?', (plate_number, slot_number))
    
    # Update occupied count
    cursor.execute(f'UPDATE config SET occupied_{vehicle_type} = occupied_{vehicle_type} + 1 WHERE id = 1')
    
    conn.commit()
    conn.close()
    
    return token_id, slot_number, None
