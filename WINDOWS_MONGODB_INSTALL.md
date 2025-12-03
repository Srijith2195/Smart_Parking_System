# Windows MongoDB Installation Guide

## Prerequisites
- Windows 10/11
- Administrator privileges
- Internet connection for download

## Step 1: Download MongoDB Community Server

### Method 1: Direct Download
1. **Go to**: https://www.mongodb.com/try/download/community
2. **Select**:
   - Version: Latest (7.0.x)
   - Platform: Windows
   - Package: MSI
3. **Click "Download"**

### Method 2: Command Line Download
```powershell
# Open PowerShell as Administrator
# Download MongoDB (replace with latest version)
Invoke-WebRequest -Uri "https://fastdl.mongodb.org/windows/mongodb-windows-x86_64-7.0.4-signed.msi" -OutFile "mongodb-installer.msi"
```

## Step 2: Install MongoDB

### Run the Installer
1. **Right-click** on the downloaded MSI file
2. **Select "Run as administrator"**
3. **Follow the installation wizard**:

### Installation Settings
- **Setup Type**: Choose "Complete"
- **Service Configuration**:
  - ✅ Install MongoDB as a Service
  - Service Name: `MongoDB`
  - ✅ Run service as Network Service user
  - ✅ Start the service at system startup
- **Install MongoDB Compass** (optional but recommended):
  - ✅ Install MongoDB Compass (GUI tool)
- **Data Directory**: `C:\Program Files\MongoDB\Server\7.0\data\`
- **Log Directory**: `C:\Program Files\MongoDB\Server\7.0\log\`

### Important Notes
- **Do NOT** change the default data directory path
- **Do NOT** uncheck "Install MongoDB as a Service"
- **Do NOT** uncheck "Start the service at system startup"

## Step 3: Verify Installation

### Check Service Status
```powershell
# Open Command Prompt as Administrator
# Check if MongoDB service is running
sc query MongoDB

# Expected output: SERVICE_NAME: MongoDB, STATE: 4 RUNNING
```

### Test MongoDB Connection
```powershell
# Test MongoDB connection
mongo --version

# Or use the newer mongosh
mongosh --version
```

### Access MongoDB Shell
```powershell
# Connect to MongoDB
mongo

# Or use mongosh (newer version)
mongosh
```

## Step 4: Configure Windows Firewall

### Allow MongoDB Through Firewall
1. **Open Windows Defender Firewall**
2. **Click "Allow an app or feature through Windows Defender Firewall"**
3. **Click "Change settings"**
4. **Find "MongoDB"** in the list
5. **Check both "Private" and "Public"** checkboxes
6. **Click "OK"**

### Manual Firewall Rule (if needed)
```powershell
# Run as Administrator
netsh advfirewall firewall add rule name="MongoDB" dir=in action=allow protocol=TCP localport=27017
```

## Step 5: Test Your Application

### Create Environment File
Create `backend\.env` file:
```env
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB=parking_system
FLASK_ENV=development
FLASK_DEBUG=true
```

### Test Connection
```powershell
# Navigate to your project directory
cd C:\Users\LENOVO\OneDrive\Documents\DL,NLP_project\DL\vehicle_access_control

# Test MongoDB connection
python setup_mongodb.py
```

### Expected Output
```
🗄️ MongoDB Setup for Vehicle Access Control
==================================================
🔍 Testing MongoDB Connection
========================================
✅ MongoDB connection successful
✅ Database access successful
   Database: parking_system
   Collections: []

🏗️ Setting up Database
==============================
✅ Database indexes created
✅ Parking slots seeded
✅ Configuration loaded
   Car capacity: 15
   Bike capacity: 20

📸 Testing Image Storage
==============================
✅ Vehicle image stored: 507f1f77bcf86cd799439011
✅ Plate image stored: 507f1f77bcf86cd799439012
✅ Image retrieval successful
   Vehicle image size: 1234 bytes
   Plate image size: 567 bytes

🎉 MongoDB setup completed successfully!
```

## Step 6: Start Your Application

```powershell
# Start the Flask application
cd backend
python app.py
```

### Expected Output
```
🗄️ Using database: MONGODB
 * Running on http://127.0.0.1:5000
 * Debug mode: on
```

## Troubleshooting

### Service Won't Start
```powershell
# Check service status
sc query MongoDB

# Start service manually
net start MongoDB

# Check error logs
type "C:\Program Files\MongoDB\Server\7.0\log\mongod.log"
```

### Port Already in Use
```powershell
# Check what's using port 27017
netstat -an | findstr 27017

# Kill process using port 27017
netstat -ano | findstr 27017
taskkill /PID <PID_NUMBER> /F
```

### Permission Issues
```powershell
# Run Command Prompt as Administrator
# Grant full control to MongoDB data directory
icacls "C:\Program Files\MongoDB\Server\7.0\data" /grant Everyone:F /T
```

### Connection Refused
1. **Check if MongoDB service is running**
2. **Verify firewall settings**
3. **Check if port 27017 is available**
4. **Restart MongoDB service**

## MongoDB Management

### Start/Stop Service
```powershell
# Start MongoDB
net start MongoDB

# Stop MongoDB
net stop MongoDB

# Restart MongoDB
net stop MongoDB
net start MongoDB
```

### Access MongoDB
```powershell
# Connect to MongoDB shell
mongo

# Or use mongosh
mongosh

# Show databases
show dbs

# Use your database
use parking_system

# Show collections
show collections
```

### Uninstall MongoDB
1. **Stop service**: `net stop MongoDB`
2. **Remove service**: `sc delete MongoDB`
3. **Uninstall via Control Panel**
4. **Delete data directory** (optional)

## Success Indicators

Your installation is successful when:
- ✅ `sc query MongoDB` shows "RUNNING"
- ✅ `mongo --version` shows version number
- ✅ `python setup_mongodb.py` completes without errors
- ✅ `python app.py` starts without database errors

## Next Steps

1. **Test the installation**: `python setup_mongodb.py`
2. **Start your application**: `cd backend && python app.py`
3. **Open browser**: `http://localhost:5000`
4. **Test video detection**: Click "Live Video Detection"

## Need Help?

If you encounter issues:
1. **Check the troubleshooting section above**
2. **Verify all prerequisites are met**
3. **Run commands as Administrator**
4. **Check MongoDB logs for errors**

Good luck with your MongoDB installation! 🚀
