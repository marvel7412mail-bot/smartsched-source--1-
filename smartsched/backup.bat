@echo off
REM SmartSched Automated Backup Script (Windows)

setlocal enabledelayedexpansion

set BACKUP_DIR=.\backups
set TIMESTAMP=%date:~-4,4%%date:~-10,2%%date:~-7,2%_%time:~0,2%%time:~3,2%%time:~6,2%
set TIMESTAMP=%TIMESTAMP: =0%
set BACKUP_NAME=smartsched_backup_%TIMESTAMP%

echo 💾 Starting SmartSched Backup: %BACKUP_NAME%

REM Create backup directory if it doesn't exist
if not exist "%BACKUP_DIR%" mkdir "%BACKUP_DIR%"

REM Database backup
echo 📊 Backing up PostgreSQL database...
docker-compose exec -T db pg_dump -U smartsched -d smartsched > "%BACKUP_DIR%\%BACKUP_NAME%_db.sql"

REM Django backup (encrypted user data)
echo 🔐 Backing up encrypted user data...
docker-compose exec -T web python manage.py auto_backup

REM Redis backup (if needed)
echo ⚡ Backing up Redis data...
docker-compose exec -T redis redis-cli --rdb "%BACKUP_DIR%\%BACKUP_NAME%_redis.rdb" 2>nul
if %errorlevel% neq 0 echo Redis RDB backup failed, continuing...

REM Static files backup
echo 📁 Backing up static files...
tar -czf "%BACKUP_DIR%\%BACKUP_NAME%_static.tar.gz" -C . staticfiles/ 2>nul
if %errorlevel% neq 0 echo Static files backup failed, continuing...

REM Compress database backup
echo 🗜️ Compressing database backup...
powershell "Compress-Archive -Path '%BACKUP_DIR%\%BACKUP_NAME%_db.sql' -DestinationPath '%BACKUP_DIR%\%BACKUP_NAME%_db.zip'"
if exist "%BACKUP_DIR%\%BACKUP_NAME%_db.sql" del "%BACKUP_DIR%\%BACKUP_NAME%_db.sql"

REM Calculate backup size
for /f %%A in ('powershell "(Get-ChildItem '%BACKUP_DIR%' -Recurse | Measure-Object -Property Length -Sum).Sum / 1MB"') do set BACKUP_SIZE=%%A
echo 📏 Total backup size: %BACKUP_SIZE% MB

REM Cleanup old backups (keep last 7 days)
echo 🧹 Cleaning up old backups...
forfiles /p "%BACKUP_DIR%" /m "smartsched_backup_*.zip" /d -7 /c "cmd /c del @path" 2>nul
forfiles /p "%BACKUP_DIR%" /m "smartsched_backup_*.rdb" /d -7 /c "cmd /c del @path" 2>nul
forfiles /p "%BACKUP_DIR%" /m "smartsched_backup_*_static.tar.gz" /d -7 /c "cmd /c del @path" 2>nul

echo ✅ Backup completed successfully: %BACKUP_NAME%
echo 📂 Backup location: %BACKUP_DIR%

REM Log backup completion
echo %date% %time%: Backup %BACKUP_NAME% completed successfully >> "%BACKUP_DIR%\backup.log"

pause