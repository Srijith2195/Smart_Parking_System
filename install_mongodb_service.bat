@echo off
echo Installing MongoDB as a service with proper permissions...
echo Data directory: %~dp0..\mongodb_data

REM Install MongoDB as a service with the custom data directory
"C:\Program Files\MongoDB\Server\7.0\bin\mongod.exe" --install --serviceName "MongoDB" --serviceDisplayName "MongoDB Server" --dbpath "%~dp0..\mongodb_data" --logpath "%~dp0..\mongodb_data\mongod.log" --port 27017

REM Start the MongoDB service
net start MongoDB

echo MongoDB service installation completed.
pause