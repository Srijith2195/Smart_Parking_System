# MongoDB Installation Script for Windows
# Run this script as Administrator

Write-Host "🗄️ MongoDB Installation Script" -ForegroundColor Cyan
Write-Host "=================================" -ForegroundColor Cyan

# Check if running as Administrator
if (-NOT ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")) {
    Write-Host "❌ This script requires Administrator privileges!" -ForegroundColor Red
    Write-Host "Please run PowerShell as Administrator and try again." -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "✅ Running as Administrator" -ForegroundColor Green

# Check if MongoDB is already installed
$mongodbService = Get-Service -Name "MongoDB" -ErrorAction SilentlyContinue
if ($mongodbService) {
    Write-Host "⚠️ MongoDB service already exists!" -ForegroundColor Yellow
    Write-Host "Status: $($mongodbService.Status)" -ForegroundColor Yellow
    
    if ($mongodbService.Status -eq "Running") {
        Write-Host "✅ MongoDB is already running!" -ForegroundColor Green
        Write-Host "Skipping installation..." -ForegroundColor Yellow
        exit 0
    }
}

# Download MongoDB
Write-Host "📥 Downloading MongoDB Community Server..." -ForegroundColor Yellow
$downloadUrl = "https://fastdl.mongodb.org/windows/mongodb-windows-x86_64-7.0.4-signed.msi"
$installerPath = "$env:TEMP\mongodb-installer.msi"

try {
    Invoke-WebRequest -Uri $downloadUrl -OutFile $installerPath -UseBasicParsing
    Write-Host "✅ Download completed" -ForegroundColor Green
} catch {
    Write-Host "❌ Download failed: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Please download manually from: https://www.mongodb.com/try/download/community" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

# Install MongoDB
Write-Host "🔧 Installing MongoDB..." -ForegroundColor Yellow
try {
    $installArgs = @(
        "/i", $installerPath,
        "/quiet",
        "/norestart",
        "INSTALLLOCATION=`"C:\Program Files\MongoDB\Server\7.0`"",
        "SERVICENAME=MongoDB",
        "SERVICEDISPLAYNAME=MongoDB",
        "SERVICEDESCRIPTION=MongoDB Database Server",
        "SERVICESTARTUP=auto"
    )
    
    Start-Process -FilePath "msiexec.exe" -ArgumentList $installArgs -Wait
    Write-Host "✅ Installation completed" -ForegroundColor Green
} catch {
    Write-Host "❌ Installation failed: $($_.Exception.Message)" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

# Clean up installer
Remove-Item $installerPath -Force

# Start MongoDB service
Write-Host "🚀 Starting MongoDB service..." -ForegroundColor Yellow
try {
    Start-Service -Name "MongoDB"
    Write-Host "✅ MongoDB service started" -ForegroundColor Green
} catch {
    Write-Host "❌ Failed to start MongoDB service: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Please start manually: net start MongoDB" -ForegroundColor Yellow
}

# Configure Windows Firewall
Write-Host "🔥 Configuring Windows Firewall..." -ForegroundColor Yellow
try {
    New-NetFirewallRule -DisplayName "MongoDB" -Direction Inbound -Protocol TCP -LocalPort 27017 -Action Allow -ErrorAction SilentlyContinue
    Write-Host "✅ Firewall rule added" -ForegroundColor Green
} catch {
    Write-Host "⚠️ Could not configure firewall automatically" -ForegroundColor Yellow
    Write-Host "Please allow MongoDB through Windows Firewall manually" -ForegroundColor Yellow
}

# Verify installation
Write-Host "🔍 Verifying installation..." -ForegroundColor Yellow
$service = Get-Service -Name "MongoDB" -ErrorAction SilentlyContinue
if ($service -and $service.Status -eq "Running") {
    Write-Host "✅ MongoDB is running successfully!" -ForegroundColor Green
    Write-Host "   Service Status: $($service.Status)" -ForegroundColor Green
    Write-Host "   Service Name: $($service.Name)" -ForegroundColor Green
} else {
    Write-Host "❌ MongoDB service is not running" -ForegroundColor Red
    Write-Host "Please check the service status manually" -ForegroundColor Yellow
}

# Test connection
Write-Host "🧪 Testing MongoDB connection..." -ForegroundColor Yellow
try {
    $mongoPath = "C:\Program Files\MongoDB\Server\7.0\bin\mongo.exe"
    if (Test-Path $mongoPath) {
        $result = & $mongoPath --eval "db.adminCommand('ping')" --quiet
        if ($result -match "ok") {
            Write-Host "✅ MongoDB connection test successful!" -ForegroundColor Green
        } else {
            Write-Host "⚠️ MongoDB connection test failed" -ForegroundColor Yellow
        }
    } else {
        Write-Host "⚠️ MongoDB executable not found at expected location" -ForegroundColor Yellow
    }
} catch {
    Write-Host "⚠️ Could not test MongoDB connection: $($_.Exception.Message)" -ForegroundColor Yellow
}

# Create environment file
Write-Host "📝 Creating environment file..." -ForegroundColor Yellow
$envContent = @"
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB=parking_system
FLASK_ENV=development
FLASK_DEBUG=true
SECRET_KEY=supersecretkey
"@

$envPath = "backend\.env"
if (Test-Path "backend") {
    $envContent | Out-File -FilePath $envPath -Encoding UTF8
    Write-Host "✅ Environment file created: $envPath" -ForegroundColor Green
} else {
    Write-Host "⚠️ Backend directory not found. Please create .env file manually." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "🎉 MongoDB installation completed!" -ForegroundColor Green
Write-Host "=================================" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Test connection: python setup_mongodb.py" -ForegroundColor White
Write-Host "2. Start application: cd backend && python app.py" -ForegroundColor White
Write-Host "3. Open browser: http://localhost:5000" -ForegroundColor White
Write-Host ""
Write-Host "MongoDB Management:" -ForegroundColor Yellow
Write-Host "- Start: net start MongoDB" -ForegroundColor White
Write-Host "- Stop: net stop MongoDB" -ForegroundColor White
Write-Host "- Connect: mongo" -ForegroundColor White
Write-Host ""

Read-Host "Press Enter to exit"
