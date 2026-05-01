#!/bin/bash
# SmartSched Production Deployment Script

set -e

echo "🚀 Starting SmartSched Production Deployment"

# Check if .env file exists
if [ ! -f .env ]; then
    echo "❌ Error: .env file not found!"
    echo "📝 Please copy .env.example to .env and configure your production settings"
    exit 1
fi

# Load environment variables
set -a
source .env
set +a

echo "📦 Building and starting services..."

# Build and start all services
docker-compose up -d --build

echo "⏳ Waiting for services to be healthy..."

# Wait for database
echo "Waiting for PostgreSQL..."
docker-compose exec -T db sh -c 'while ! pg_isready -U $POSTGRES_USER -d $POSTGRES_DB; do sleep 1; done'

# Wait for Redis
echo "Waiting for Redis..."
docker-compose exec -T redis sh -c 'while ! redis-cli ping; do sleep 1; done'

# Wait for web service
echo "Waiting for web service..."
sleep 10

echo "🔄 Running database migrations..."
docker-compose exec -T web python manage.py migrate

echo "📊 Collecting static files..."
docker-compose exec -T web python manage.py collectstatic --noinput

echo "🌱 Seeding demo data..."
docker-compose exec -T web python manage.py seed_demo

echo "🔄 Restarting services with updated static files..."
docker-compose restart web nginx

echo "✅ Deployment completed successfully!"
echo ""
echo "🌐 Your application is now running at:"
echo "   HTTP:  http://localhost"
echo "   HTTPS: https://localhost (if SSL configured)"
echo ""
echo "📊 Monitoring:"
echo "   Health Check: http://localhost/health/"
echo "   Admin Panel:  http://localhost/admin/"
echo ""
echo "🔧 Useful commands:"
echo "   View logs:        docker-compose logs -f"
echo "   Stop services:    docker-compose down"
echo "   Restart services: docker-compose restart"
echo "   Run backup:       docker-compose exec web python manage.py auto_backup"