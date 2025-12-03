z# Local MongoDB Installation

## Prerequisites
- Administrator privileges on Windows
- Internet connection

## Step 1: Download MongoDB

1. **Go to**: https://www.mongodb.com/try/download/community
2. **Select**: Windows x64
3. **Download**: MongoDB Community Server MSI

## Step 2: Install MongoDB

1. **Run the MSI installer as Administrator**
2. **Choose "Complete" installation**
3. **Check "Install MongoDB as a Service"**
4. **Set service name**: `MongoDB`
5. **Set data directory**: `C:\data\db`
6. **Set log directory**: `C:\data\log`
7. **Click "Install"**

## Step 3: Start MongoDB Service

### Method 1: Command Line (Run as Administrator)
```bash
# Start MongoDB service
net start MongoDB

# Check service status
sc query MongoDB
```

### Method 2: Services Manager
1. **Press Win + R**
2. **Type**: `services.msc`
3. **Find**: MongoDB
4. **Right-click** → **Start**

## Step 4: Verify Installation

```bash
# Test MongoDB connection
mongo

# Or use mongosh (newer version)
mongosh
```

## Step 5: Configure Application

Create `.env` file in `backend` directory:
```env
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB=parking_system
```

## Step 6: Test Setup

```bash
python setup_mongodb.py
```

## Troubleshooting

### Service Won't Start
```bash
# Check if port 27017 is in use
netstat -an | findstr 27017

# Check MongoDB logs
type C:\data\log\mongod.log
```

### Permission Issues
- Run Command Prompt as Administrator
- Check Windows Firewall settings
- Ensure antivirus isn't blocking MongoDB

### Data Directory Issues
```bash
# Create data directory manually
mkdir C:\data\db
mkdir C:\data\log
```

## Uninstall MongoDB
1. **Stop service**: `net stop MongoDB`
2. **Remove service**: `sc delete MongoDB`
3. **Delete folders**: `C:\data\db` and `C:\data\log`
4. **Uninstall via Control Panel**
