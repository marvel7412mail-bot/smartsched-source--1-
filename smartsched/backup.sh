#!/bin/bash
# SmartSched Automated Backup Script

set -e

BACKUP_DIR="./backups"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_NAME="smartsched_backup_${TIMESTAMP}"

echo "💾 Starting SmartSched Backup: ${BACKUP_NAME}"

# Create backup directory if it doesn't exist
mkdir -p "$BACKUP_DIR"

# Database backup
echo "📊 Backing up PostgreSQL database..."
docker-compose exec -T db pg_dump -U smartsched -d smartsched > "${BACKUP_DIR}/${BACKUP_NAME}_db.sql"

# Django backup (encrypted user data)
echo "🔐 Backing up encrypted user data..."
docker-compose exec -T web python manage.py auto_backup

# Redis backup (if needed)
echo "⚡ Backing up Redis data..."
docker-compose exec -T redis redis-cli --rdb "${BACKUP_DIR}/${BACKUP_NAME}_redis.rdb" || echo "Redis RDB backup failed, continuing..."

# Static files backup
echo "📁 Backing up static files..."
tar -czf "${BACKUP_DIR}/${BACKUP_NAME}_static.tar.gz" -C . staticfiles/ 2>/dev/null || echo "Static files backup failed, continuing..."

# Compress database backup
echo "🗜️ Compressing database backup..."
gzip "${BACKUP_DIR}/${BACKUP_NAME}_db.sql"

# Calculate backup size
BACKUP_SIZE=$(du -sh "$BACKUP_DIR" | cut -f1)
echo "📏 Total backup size: $BACKUP_SIZE"

# Cleanup old backups (keep last 7 days)
echo "🧹 Cleaning up old backups..."
find "$BACKUP_DIR" -name "smartsched_backup_*.sql.gz" -mtime +7 -delete
find "$BACKUP_DIR" -name "smartsched_backup_*.rdb" -mtime +7 -delete
find "$BACKUP_DIR" -name "smartsched_backup_*_static.tar.gz" -mtime +7 -delete

echo "✅ Backup completed successfully: ${BACKUP_NAME}"
echo "📂 Backup location: $BACKUP_DIR"

# Log backup completion
echo "$(date): Backup ${BACKUP_NAME} completed successfully" >> "${BACKUP_DIR}/backup.log"