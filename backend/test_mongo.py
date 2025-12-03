#!/usr/bin/env python3
"""
Test MongoDB connection
"""
from pymongo import MongoClient
import os

def test_mongodb_connection():
    try:
        # Test connection
        client = MongoClient(os.getenv("MONGODB_URI", "mongodb://localhost:27017"))
        db = client.parking_system
        
        # Test connection with ping
        db.command("ping")
        print("✅ MongoDB connection successful!")
        
        # Test basic operations
        test_collection = db.test_collection
        
        # Insert test document
        result = test_collection.insert_one({"test": "data", "timestamp": "now"})
        print(f"✅ Test document inserted with ID: {result.inserted_id}")
        
        # Read test document
        doc = test_collection.find_one({"_id": result.inserted_id})
        print(f"✅ Test document retrieved: {doc}")
        
        # Delete test document
        test_collection.delete_one({"_id": result.inserted_id})
        print("✅ Test document deleted")
        
        # List databases
        databases = client.list_database_names()
        print(f"✅ Available databases: {databases}")
        
        client.close()
        return True
        
    except Exception as e:
        print(f"❌ MongoDB connection failed: {e}")
        return False

if __name__ == "__main__":
    print("🔍 Testing MongoDB Connection...")
    print("=" * 50)
    success = test_mongodb_connection()
    print("=" * 50)
    if success:
        print("🎉 MongoDB is working properly!")
    else:
        print("⚠️  MongoDB connection issues detected")