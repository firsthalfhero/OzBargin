#!/bin/bash
# Restore OzBargin backup in Docker environment
# Usage: ./restore_docker_backup.sh <backup_directory> [project_directory]
# Example: ./restore_docker_backup.sh /mnt/backup/docker_backup_20260525_143022 .

set -e

BACKUP_DIR="${1:-.}"
PROJECT_DIR="${2:-.}"

if [ ! -f "$BACKUP_DIR/BACKUP_MANIFEST.md" ]; then
    echo "Error: Backup manifest not found in $BACKUP_DIR"
    echo "Usage: $0 <backup_directory> [project_directory]"
    exit 1
fi

echo "========================================"
echo "Restoring OzBargin Docker Backup"
echo "========================================"
echo "From backup: $BACKUP_DIR"
echo "To project: $PROJECT_DIR"
echo ""

# Restore .env
if [ -f "$BACKUP_DIR/.env" ]; then
    cp "$BACKUP_DIR/.env" "$PROJECT_DIR/.env"
    chmod 600 "$PROJECT_DIR/.env"  # Restrict permissions on secrets
    echo "✓ Restored .env (permissions: 600)"
else
    echo "⚠ WARNING: .env not found in backup"
fi

# Restore config
mkdir -p "$PROJECT_DIR/config"
if [ -d "$BACKUP_DIR/config" ]; then
    cp -r "$BACKUP_DIR/config/"* "$PROJECT_DIR/config/" 2>/dev/null || true
    echo "✓ Restored config files"
else
    echo "⚠ WARNING: config directory not found in backup"
fi

# Restore logs (optional)
if [ -d "$BACKUP_DIR/logs" ] && [ "$(ls -A $BACKUP_DIR/logs 2>/dev/null)" ]; then
    mkdir -p "$PROJECT_DIR/logs"
    cp -r "$BACKUP_DIR/logs/"* "$PROJECT_DIR/logs/" 2>/dev/null || true
    echo "✓ Restored logs"
fi

# Restore reports (optional)
if [ -d "$BACKUP_DIR/reports" ] && [ "$(ls -A $BACKUP_DIR/reports 2>/dev/null)" ]; then
    mkdir -p "$PROJECT_DIR/reports"
    cp -r "$BACKUP_DIR/reports/"* "$PROJECT_DIR/reports/" 2>/dev/null || true
    echo "✓ Restored reports"
fi

# Restore screenshots (optional)
if [ -d "$BACKUP_DIR/screenshots" ] && [ "$(ls -A $BACKUP_DIR/screenshots 2>/dev/null)" ]; then
    mkdir -p "$PROJECT_DIR/screenshots"
    cp -r "$BACKUP_DIR/screenshots/"* "$PROJECT_DIR/screenshots/" 2>/dev/null || true
    echo "✓ Restored screenshots"
fi

echo ""
echo "========================================"
echo "✓ Backup restore complete!"
echo "========================================"
echo ""
echo "Next steps:"
echo "  1. Edit .env with production values"
echo "  2. Review and update config files for Docker"
echo "  3. Update docker-compose.yml volume mounts"
echo "  4. Start Docker containers: docker-compose up -d"
echo "  5. Check logs: docker-compose logs -f"
echo ""
echo "For detailed instructions, see:"
echo "  docs/DOCKER_BACKUP_GUIDE.md"
echo ""
