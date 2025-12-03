@echo off
echo 🗄️ MongoDB Installation for Windows
echo ===================================
echo.

REM Check if running as Administrator
net session >nul 2>&1
if %errorLevel% == 0 (
    echo ✅ Running as Administrator
    echo.
) else (
    echo ❌ This script requires Administrator privileges!
    echo Please right-click and select "Run as administrator"
    echo.
    pause
    exit /b 1
)

echo 📥 Starting MongoDB installation...
echo.

REM Run PowerShell script
powershell -ExecutionPolicy Bypass -File "install_mongodb.ps1"

echo.
echo 🎉 Installation process completed!
echo.
pause
