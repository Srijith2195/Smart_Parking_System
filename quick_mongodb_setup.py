#!/usr/bin/env python3
"""
Quick MongoDB Setup Helper
Helps you choose the best MongoDB setup option for your system
"""

import os
import sys
import subprocess
import platform

def check_docker():
    """Check if Docker is available"""
    try:
        result = subprocess.run(['docker', '--version'], capture_output=True, text=True)
        return result.returncode == 0
    except FileNotFoundError:
        return False

def check_admin_privileges():
    """Check if running with administrator privileges"""
    try:
        # Try to create a file in a system directory
        test_file = os.path.join(os.environ.get('PROGRAMFILES', ''), 'test_admin.txt')
        with open(test_file, 'w') as f:
            f.write('test')
        os.remove(test_file)
        return True
    except:
        return False

def check_internet():
    """Check if internet connection is available"""
    try:
        import urllib.request
        urllib.request.urlopen('https://www.google.com', timeout=5)
        return True
    except:
        return False

def main():
    """Main setup helper"""
    print("🗄️ MongoDB Setup Helper")
    print("=" * 40)
    print("Let me check your system and recommend the best option...\n")
    
    # Check system capabilities
    docker_available = check_docker()
    admin_available = check_admin_privileges()
    internet_available = check_internet()
    
    print("📊 System Analysis:")
    print(f"   Docker available: {'✅' if docker_available else '❌'}")
    print(f"   Admin privileges: {'✅' if admin_available else '❌'}")
    print(f"   Internet connection: {'✅' if internet_available else '❌'}")
    print()
    
    # Recommend best option
    if internet_available:
        print("🎯 RECOMMENDED: MongoDB Atlas (Cloud)")
        print("=" * 40)
        print("✅ No installation required")
        print("✅ No admin privileges needed")
        print("✅ Free tier available")
        print("✅ Works immediately")
        print()
        print("📋 Next Steps:")
        print("1. Go to: https://www.mongodb.com/cloud/atlas")
        print("2. Sign up for free account")
        print("3. Create free cluster (M0 Sandbox)")
        print("4. Get connection string")
        print("5. Update .env file with connection string")
        print("6. Run: python setup_mongodb.py")
        print()
        print("📖 Detailed guide: MONGODB_ATLAS_SETUP.md")
        
    elif docker_available:
        print("🎯 ALTERNATIVE: Docker MongoDB")
        print("=" * 40)
        print("✅ No installation required")
        print("✅ No admin privileges needed")
        print("✅ Local database")
        print()
        print("📋 Next Steps:")
        print("1. Run: docker run -d --name mongodb -p 27017:27017 mongo:latest")
        print("2. Wait for container to start")
        print("3. Run: python setup_mongodb.py")
        print()
        print("📖 Detailed guide: docker_mongodb_setup.md")
        
    elif admin_available:
        print("🎯 OPTION: Local MongoDB Installation")
        print("=" * 40)
        print("⚠️ Requires admin privileges")
        print("✅ Local database")
        print("✅ No internet required after setup")
        print()
        print("📋 Next Steps:")
        print("1. Download MongoDB Community Server")
        print("2. Install as Administrator")
        print("3. Start MongoDB service")
        print("4. Run: python setup_mongodb.py")
        print()
        print("📖 Detailed guide: LOCAL_MONGODB_SETUP.md")
        
    else:
        print("❌ No suitable options found")
        print("=" * 40)
        print("You need either:")
        print("- Internet connection (for MongoDB Atlas)")
        print("- Docker installed (for Docker MongoDB)")
        print("- Administrator privileges (for local installation)")
        return False
    
    print("\n" + "=" * 50)
    print("🚀 Quick Start Commands:")
    print("=" * 50)
    
    if internet_available:
        print("# For MongoDB Atlas:")
        print("1. Create .env file in backend/ directory")
        print("2. Add: MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/")
        print("3. Run: python setup_mongodb.py")
        
    elif docker_available:
        print("# For Docker MongoDB:")
        print("docker run -d --name mongodb -p 27017:27017 mongo:latest")
        print("python setup_mongodb.py")
        
    elif admin_available:
        print("# For Local MongoDB:")
        print("# Download and install MongoDB Community Server")
        print("net start MongoDB")
        print("python setup_mongodb.py")
    
    print("\n💡 Need help? Check the detailed setup guides!")
    return True

if __name__ == "__main__":
    try:
        success = main()
        if not success:
            sys.exit(1)
    except KeyboardInterrupt:
        print("\n\nSetup interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)
