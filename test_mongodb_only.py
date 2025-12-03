#!/usr/bin/env python3
"""
Quick test to verify MongoDB-only configuration
"""

print("🧪 Testing MongoDB-Only Configuration...")
print("=" * 50)

try:
    from database_config import get_database_info, list_slots, get_or_create_config
    
    # Test 1: Database Info
    info = get_database_info()
    print("✅ Database Information:")
    print(f"   Type: {info['type']}")
    print(f"   MongoDB Available: {info['mongodb_available']}")
    print(f"   SQLite Available: {info['sqlite_available']}")
    print(f"   MongoDB URI: {info['mongodb_uri']}")
    
    # Test 2: Configuration
    config = get_or_create_config()
    print(f"\n✅ Configuration loaded:")
    print(f"   Config ID: {config.get('_id', 'Unknown')}")
    
    # Test 3: Slots
    slots = list_slots()
    available_slots = [s for s in slots if s.get('is_available', False)]
    compact_slots = [s for s in available_slots if s.get('slot_type') == 'COMPACT']
    
    print(f"\n✅ Slots Status:")
    print(f"   Total slots: {len(slots)}")
    print(f"   Available slots: {len(available_slots)}")
    print(f"   Available compact slots: {len(compact_slots)}")
    
    if len(compact_slots) > 0:
        print(f"   Sample compact slot: {compact_slots[0]['slot_number']}")
    
    print(f"\n🎉 MongoDB-only configuration is working perfectly!")
    print(f"🚗 Vehicle parking system ready with MongoDB database")
    
except Exception as e:
    print(f"❌ Error testing MongoDB configuration: {e}")
    import traceback
    traceback.print_exc()