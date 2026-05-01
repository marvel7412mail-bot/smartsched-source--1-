#!/bin/bash
# SmartSched Monitoring Script

echo "📊 SmartSched System Status"
echo "=========================="

# Check if services are running
echo "🐳 Docker Services:"
docker-compose ps

echo ""
echo "🏥 Health Checks:"

# Web service health
if curl -f -s http://localhost/health/ > /dev/null; then
    echo "✅ Web Service: Healthy"
else
    echo "❌ Web Service: Unhealthy"
fi

# Database connectivity
if docker-compose exec -T db pg_isready -U smartsched -d smartsched > /dev/null 2>&1; then
    echo "✅ Database: Connected"
else
    echo "❌ Database: Connection Failed"
fi

# Redis connectivity
if docker-compose exec -T redis redis-cli ping > /dev/null 2>&1; then
    echo "✅ Redis: Connected"
else
    echo "❌ Redis: Connection Failed"
fi

echo ""
echo "💾 Disk Usage:"
df -h | grep -E "(Filesystem|/$)"

echo ""
echo "🧠 Memory Usage:"
docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}"

echo ""
echo "📝 Recent Logs (last 10 lines):"
echo "Web Service:"
docker-compose logs --tail=5 web 2>/dev/null | tail -5
echo ""
echo "Celery Worker:"
docker-compose logs --tail=5 celery_worker 2>/dev/null | tail -5

echo ""
echo "🔄 Active Celery Tasks:"
docker-compose exec -T celery_worker celery -A smartsched inspect active 2>/dev/null || echo "Unable to check active tasks"

echo ""
echo "📊 Database Statistics:"
docker-compose exec -T db psql -U smartsched -d smartsched -c "
SELECT
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC
LIMIT 5;" 2>/dev/null || echo "Unable to query database statistics"