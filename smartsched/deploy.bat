@echo off
REM SmartSched Production Deployment Script (Windows)

echo 🚀 Starting SmartSched Production Deployment

REM Check if .env file exists
if not exist .env (
    echo ❌ Error: .env file not found!
    echo 📝 Please copy .env.example to .env and configure your production settings
    pause
    exit /b 1
)

echo 📦 Building and starting services...

REM Build and start all services
docker-compose up -d --build

echo ⏳ Waiting for services to be healthy...

REM Wait for database
echo Waiting for PostgreSQL...
timeout /t 10 /nobreak > nul

REM Wait for Redis
echo Waiting for Redis...
timeout /t 5 /nobreak > nul

REM Wait for web service
echo Waiting for web service...
timeout /t 10 /nobreak > nul

echo 🔄 Running database migrations...
docker-compose exec -T web python manage.py migrate

echo 📊 Collecting static files...
docker-compose exec -T web python manage.py collectstatic --noinput

echo 🌱 Seeding demo data...
docker-compose exec -T web python manage.py seed_demo

echo 🔄 Restarting services with updated static files...
docker-compose restart web nginx

echo ✅ Deployment completed successfully!
echo.
echo 🌐 Your application is now running at:
echo    HTTP:  http://localhost
echo    HTTPS: https://localhost (if SSL configured)
echo.
echo 📊 Monitoring:
echo    Health Check: http://localhost/health/
echo    Admin Panel:  http://localhost/admin/
echo.
echo 🔧 Useful commands:
echo    View logs:        docker-compose logs -f
echo    Stop services:    docker-compose down
echo    Restart services: docker-compose restart
echo    Run backup:       docker-compose exec web python manage.py auto_backup

pause