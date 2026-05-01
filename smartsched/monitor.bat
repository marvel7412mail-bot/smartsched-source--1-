@echo off
REM SmartSched Monitoring Script (Windows)

echo 📊 SmartSched System Status
echo ==========================

REM Check if services are running
echo 🐳 Docker Services:
docker-compose ps

echo.
echo 🏥 Health Checks:

REM Web service health
curl -f -s http://localhost/health/ >nul 2>&1
if %errorlevel% equ 0 (
    echo ✅ Web Service: Healthy
) else (
    echo ❌ Web Service: Unhealthy
)

REM Database connectivity
docker-compose exec -T db pg_isready -U smartsched -d smartsched >nul 2>&1
if %errorlevel% equ 0 (
    echo ✅ Database: Connected
) else (
    echo ❌ Database: Connection Failed
)

REM Redis connectivity
docker-compose exec -T redis redis-cli ping >nul 2>&1
if %errorlevel% equ 0 (
    echo ✅ Redis: Connected
) else (
    echo ❌ Redis: Connection Failed
)

echo.
echo 💾 Disk Usage:
echo (Note: Disk usage check not available on Windows)

echo.
echo 🧠 Memory Usage:
docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}"

echo.
echo 📝 Recent Logs (last 10 lines):
echo Web Service:
docker-compose logs --tail=5 web 2>nul | findstr /v "^$" | tail -5
echo.
echo Celery Worker:
docker-compose logs --tail=5 celery_worker 2>nul | findstr /v "^$" | tail -5

echo.
echo 🔄 Active Celery Tasks:
docker-compose exec -T celery_worker celery -A smartsched inspect active 2>nul
if %errorlevel% neq 0 echo Unable to check active tasks

echo.
echo 📊 Database Statistics:
docker-compose exec -T db psql -U smartsched -d smartsched -c "SELECT schemaname, tablename, pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size FROM pg_tables WHERE schemaname = 'public' ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC LIMIT 5;" 2>nul
if %errorlevel% neq 0 echo Unable to query database statistics

pause