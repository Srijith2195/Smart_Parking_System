@echo off
echo Starting MongoDB with custom data directory...
echo Data directory: %~dp0..\mongodb_data

REM Start MongoDB with the custom data directory
"C:\Program Files\MongoDB\Server\7.0\bin\mongod.exe" --dbpath "%~dp0..\mongodb_data" --port 27017

pause