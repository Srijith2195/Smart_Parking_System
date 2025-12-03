@echo off
title MongoDB Server for Vehicle Access Control
echo ========================================
echo Starting MongoDB Server
echo ========================================
echo Data Directory: %~dp0..\mongodb_data
echo Log File: %~dp0..\mongodb_data\mongod.log
echo Port: 27017
echo ========================================
echo Press Ctrl+C to stop the server
echo ========================================
echo.

REM Start MongoDB with the custom data directory
"C:\Program Files\MongoDB\Server\7.0\bin\mongod.exe" --dbpath "%~dp0..\mongodb_data" --logpath "%~dp0..\mongodb_data\mongod.log" --port 27017 --logappend

pause