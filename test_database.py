#!/usr/bin/env python3
"""
Database connection test script
Tests both MongoDB and SQLite connections
"""

import sys
import os
from datetime import datetime

# Add backend directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

def test_database_connection():
    """Test database connection and functionality"""
    print("🗄️ Testing Database Connection")
    print("=" * 40)
    
    try:
        from database_config import get_database_info, get_or_create_config, ensure_slots_seeded
        print("✅ Database configuration imported successfully")
    except ImportError as e:
        print(f"❌ Failed to import database configuration: {e}")
        return False
    
    # Get database info
    db_info = get_database_info()
    print(f"\n📊 Database Information:")
    print(f"   Type: {db_info['type'].upper()}")
    print(f"   MongoDB Available: {db_info['mongodb_available']}")
    print(f"   SQLite Available: {db_info['sqlite_available']}")
    print(f"   Force SQLite: {db_info['use_sqlite']}")
    
    if db_info['type'] == 'mongodb':
        print(f"   MongoDB URI: {db_info['mongodb_uri']}")
        print(f"   MongoDB DB: {db_info['mongodb_db']}")
    
    # Test configuration
    print(f"\n⚙️ Testing Configuration...")
    try:
        config = get_or_create_config()
        print(f"✅ Configuration loaded successfully")
        print(f"   Car Capacity: {config.get('capacity', {}).get('car', 'N/A')}")
        print(f"   Bike Capacity: {config.get('capacity', {}).get('bike', 'N/A')}")
        print(f"   Cars Occupied: {config.get('occupied', {}).get('car', 'N/A')}")
        print(f"   Bikes Occupied: {config.get('occupied', {}).get('bike', 'N/A')}")
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        return False
    
    # Test slots seeding
    print(f"\n🏗️ Testing Slots Seeding...")
    try:
        ensure_slots_seeded()
        print(f"✅ Slots seeded successfully")
    except Exception as e:
        print(f"❌ Slots seeding failed: {e}")
        return False
    
    # Test vehicle operations
    print(f"\n🚗 Testing Vehicle Operations...")
    try:
        from database_config import vehicle_entry_mongo, list_available_slots, get_active
        
        # Test available slots
        car_slots = list_available_slots('car')
        bike_slots = list_available_slots('bike')
        print(f"   Available Car Slots: {len(car_slots)}")
        print(f"   Available Bike Slots: {len(bike_slots)}")
        
        # Test vehicle entry (test with dummy data)
        print(f"   Testing vehicle entry...")
        token_id, slot_id, warning = vehicle_entry_mongo("TEST123", "car")
        
        if warning:
            print(f"   ⚠️ Warning: {warning}")
        else:
            print(f"   ✅ Test vehicle entry successful")
            print(f"      Token ID: {token_id}")
            print(f"      Slot ID: {slot_id}")
        
        # Test active records
        active_records = get_active(5)
        print(f"   Active Records: {len(active_records)}")
        
    except Exception as e:
        print(f"❌ Vehicle operations test failed: {e}")
        return False
    
    print(f"\n🎉 Database test completed successfully!")
    print(f"✅ Your system is ready to use with {db_info['type'].upper()} database")
    
    return True

def test_mongodb_directly():
    """Test MongoDB connection directly"""
    print("\n🔍 Testing MongoDB Connection Directly")
    print("-" * 40)
    
    try:
        from pymongo import MongoClient
        
        # Test connection
        client = MongoClient("mongodb://localhost:27017", serverSelectionTimeoutMS=2000)
        client.admin.command('ping')
        print("✅ MongoDB connection successful")
        
        # Test database access
        db = client.parking_system
        collections = db.list_collection_names()
        print(f"✅ Database access successful")
        print(f"   Collections: {collections}")
        
        client.close()
        return True
        
    except Exception as e:
        print(f"❌ MongoDB connection failed: {e}")
        print("   This is expected if MongoDB is not installed/running")
        return False

def test_sqlite_directly():
    """Test SQLite connection directly"""
    print("\n🔍 Testing SQLite Connection Directly")
    print("-" * 40)
    
    try:
        import sqlite3
        
        # Test database creation
        conn = sqlite3.connect("test_parking.db")
        cursor = conn.cursor()
        
        # Test table creation
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS test_table (
                id INTEGER PRIMARY KEY,
                name TEXT
            )
        ''')
        
        # Test insert
        cursor.execute('INSERT INTO test_table (name) VALUES (?)', ("test",))
        
        # Test select
        cursor.execute('SELECT * FROM test_table')
        results = cursor.fetchall()
        
        print(f"✅ SQLite connection successful")
        print(f"   Test records: {len(results)}")
        
        conn.close()
        
        # Clean up test database
        os.remove("test_parking.db")
        
        return True
        
    except Exception as e:
        print(f"❌ SQLite connection failed: {e}")
        return False

def main():
    """Main test function"""
    print("🗄️ Database Connection Test Suite")
    print("=" * 50)
    
    # Test individual database connections
    mongodb_ok = test_mongodb_directly()
    sqlite_ok = test_sqlite_directly()
    
    # Test integrated database system
    integrated_ok = test_database_connection()
    
    # Summary
    print("\n📋 Test Summary")
    print("=" * 20)
    print(f"MongoDB Direct: {'✅' if mongodb_ok else '❌'}")
    print(f"SQLite Direct: {'✅' if sqlite_ok else '❌'}")
    print(f"Integrated System: {'✅' if integrated_ok else '❌'}")
    
    if integrated_ok:
        print("\n🎉 All tests passed! Your database system is working correctly.")
        print("\nNext steps:")
        print("1. Run: python backend/app.py")
        print("2. Open: http://localhost:5000")
        print("3. Check database info at: http://localhost:5000/api/database_info")
    else:
        print("\n❌ Some tests failed. Please check the errors above.")
        print("\nTroubleshooting:")
        if not mongodb_ok and not sqlite_ok:
            print("- Install MongoDB or ensure SQLite is available")
        elif not mongodb_ok:
            print("- MongoDB is not available, but SQLite fallback should work")
        elif not sqlite_ok:
            print("- SQLite is not available, install Python with SQLite support")
    
    return integrated_ok

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)
