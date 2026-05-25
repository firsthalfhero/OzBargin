# Docker Migration Backup Guide

This guide explains how to create and restore a complete backup of all non-repository files and data needed to migrate OzBargin to Docker on another server.

## Overview

When moving the OzBargin application to Docker on a different server, you need to back up:
- **Secrets & Configuration**: `.env` file with API keys and credentials
- **Application Configuration**: All YAML config files
- **State & Data**: Historical logs, reports, and application data
- **Backups**: Previous configuration snapshots for recovery

## What Gets Backed Up

### 1. **CRITICAL - Must Have** ⚠️
- **`.env`** - Contains all secrets:
  - `TELEGRAM_BOT_TOKEN`
  - `TELEGRAM_CHAT_ID`
  - `OPENAI_API_KEY`
  - `ANTHROPIC_API_KEY`
  - Any other environment variables

### 2. **CONFIG - Application Settings**
- **`config/config.yaml`** - Main application configuration
- **`config/dynamic_feeds.yaml`** - Dynamic feed definitions
- **`config/config.example.yaml`** - Reference template
- **`config/backups/`** - Historical configuration snapshots

### 3. **DATA - Application State**
- **`logs/`** - Application logs for troubleshooting:
  - `ozb_deal_filter.log*` - Main application logs
  - `orchestrator.log*` - Orchestrator component logs
  - `errors.log` - Error logs
  - `seen_deals.json` - Application state (deals already processed)
- **`reports/`** - Generated reports and analysis
- **`screenshots/`** - Captured screenshots and data

## Step 1: Create the Backup

### On Your Development Machine:

```powershell
# Run the backup script
.\scripts\create_docker_backup.ps1

# Or specify a custom backup location
.\scripts\create_docker_backup.ps1 -BackupPath "C:\Backups\OzBargin_Docker"
```

This creates a timestamped directory like `docker_backup_20260525_143022` with:
```
docker_backup_20260525_143022/
├── .env                              # Secrets
├── BACKUP_MANIFEST.md               # Backup documentation
├── restore_backup.sh                # Restoration script for Linux/Docker
├── config/
│   ├── config.yaml
│   ├── dynamic_feeds.yaml
│   ├── config.example.yaml
│   └── backups/
│       └── config_backup_*.yaml     # Historical backups
├── logs/
│   ├── ozb_deal_filter.log*
│   ├── orchestrator.log*
│   ├── errors.log
│   └── seen_deals.json
├── reports/                          # Generated reports (if any)
└── screenshots/                      # Captured screenshots (if any)
```

## Step 2: Transfer Backup to Docker Host

Choose one of these methods:

### Option A: Using SCP (SSH)
```bash
# From your machine to Docker host
scp -r docker_backup_20260525_143022/ user@dockerhost:/home/user/backups/

# Then on Docker host
cd /home/user/backups/
```

### Option B: Using Rsync (Faster for large backups)
```bash
rsync -avz docker_backup_20260525_143022/ user@dockerhost:/home/user/backups/
```

### Option C: Using USB Drive
```bash
# Copy backup to USB
# Physically transfer USB to Docker host
# Copy from USB to Docker host
sudo cp -r /mnt/usb/docker_backup_20260525_143022 /home/user/backups/
```

### Option D: Using Cloud Storage
```bash
# Upload to temporary cloud storage (AWS S3, Google Drive, etc.)
# Download on Docker host
aws s3 cp docker_backup_20260525_143022 s3://your-bucket/ --recursive
# Then download on Docker host
aws s3 cp s3://your-bucket/docker_backup_20260525_143022 . --recursive
```

## Step 3: Restore on Docker Host

### Quick Restore (Using the Provided Script)

```bash
# On Docker host, navigate to your project directory
cd /path/to/ozbargin

# Run the restore script
bash ../docker_backup_20260525_143022/restore_backup.sh \
    ../docker_backup_20260525_143022 \
    .

# Or use the PowerShell version if on Windows
pwsh restore_docker_backup.ps1 -BackupPath ..\docker_backup_20260525_143022
```

### Manual Restore (Step-by-Step)

```bash
BACKUP_DIR="../docker_backup_20260525_143022"

# 1. Restore .env
cp $BACKUP_DIR/.env .env

# 2. Restore config files
cp -r $BACKUP_DIR/config/* ./config/

# 3. Restore logs (optional but recommended)
cp -r $BACKUP_DIR/logs/* ./logs/

# 4. Restore reports (optional)
cp -r $BACKUP_DIR/reports/* ./reports/

# 5. Restore screenshots (optional)
cp -r $BACKUP_DIR/screenshots/* ./screenshots/
```

## Step 4: Update for Docker Environment

### Update `.env` for Production

Edit `.env` and update values for production environment:

```bash
# Use environment-specific secrets
TELEGRAM_BOT_TOKEN=<production-token>
TELEGRAM_CHAT_ID=<production-chat-id>
OPENAI_API_KEY=<production-api-key>
ANTHROPIC_API_KEY=<production-api-key>
```

**DO NOT commit `.env` to version control!**

### Update Configuration Files

Review and update config files for Docker:

```bash
# Edit config/config.yaml
# Check paths - they should be Docker-compatible
# Example: /app/data instead of C:\Users\George\data

# Edit config/dynamic_feeds.yaml if needed
```

### Mount Configuration in Docker

Update `docker-compose.yml` to mount the restored files:

```yaml
services:
  ozbargin:
    build: .
    environment:
      - TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN}
      - TELEGRAM_CHAT_ID=${TELEGRAM_CHAT_ID}
    volumes:
      - ./config:/app/config      # Mount config directory
      - ./logs:/app/logs          # Mount logs directory
      - ./.env:/app/.env          # Mount .env file
```

Or for Docker Swarm/Kubernetes, use Docker secrets:

```yaml
services:
  ozbargin:
    environment:
      - TELEGRAM_BOT_TOKEN_FILE=/run/secrets/telegram_token
    secrets:
      - telegram_token

secrets:
  telegram_token:
    file: .env
```

## Step 5: Start Docker Container

```bash
# Build and start containers
docker-compose up -d

# Check logs
docker-compose logs -f ozbargin

# Verify application is running
docker ps
```

## Backup Verification Checklist

Before transferring the backup, verify it's complete:

```bash
# On development machine (Windows PowerShell)
$backup = Get-ChildItem docker_backup_* | Select-Object -Last 1

# Check critical files exist
if (Test-Path "$backup\.env") { Write-Host "✓ .env found" } else { Write-Host "✗ .env missing!" }
if (Test-Path "$backup\config\config.yaml") { Write-Host "✓ config.yaml found" } else { Write-Host "✗ config.yaml missing!" }
if (Test-Path "$backup\BACKUP_MANIFEST.md") { Write-Host "✓ Manifest found" } else { Write-Host "✗ Manifest missing!" }
if (Test-Path "$backup\restore_backup.sh") { Write-Host "✓ Restore script found" } else { Write-Host "✗ Restore script missing!" }

# Check file sizes are reasonable
Get-ChildItem $backup -Recurse | Measure-Object -Property Length -Sum
```

## Restoration Verification Checklist

After restoring on Docker host:

```bash
# Verify files were restored
[ -f .env ] && echo "✓ .env restored" || echo "✗ .env missing!"
[ -f config/config.yaml ] && echo "✓ config.yaml restored" || echo "✗ config.yaml missing!"
[ -d logs ] && echo "✓ logs restored" || echo "✗ logs missing!"
[ -d config/backups ] && echo "✓ config backups restored" || echo "✗ config backups missing!"

# Check .env is readable (but don't display secrets)
wc -l .env
echo "Environment variables configured:"
grep -c "^[A-Z]" .env

# Verify config files are valid YAML
python -c "import yaml; yaml.safe_load(open('config/config.yaml'))" && echo "✓ config.yaml is valid"
python -c "import yaml; yaml.safe_load(open('config/dynamic_feeds.yaml'))" && echo "✓ dynamic_feeds.yaml is valid"
```

## Security Considerations

### ⚠️ Important Security Notes

1. **Never commit `.env` to version control** - Use `.env.example` instead
2. **Restrict backup file permissions** - Contain sensitive secrets:
   ```bash
   chmod 600 docker_backup_*//.env
   chmod 700 docker_backup_*
   ```
3. **Rotate secrets after deployment** - Don't reuse development secrets in production
4. **Use Docker secrets/ConfigMaps in production** - Not `.env` files
5. **Secure backup transfer** - Use encrypted channels (SSH, VPN, TLS)
6. **Delete old backups** - Once verified on Docker host
7. **Encrypt backups at rest** - If storing on external drives/cloud

### Password-Protect Backup (Optional)

```bash
# Create encrypted backup archive
tar czf - docker_backup_20260525_143022 | gpg --symmetric --cipher-algo AES256 > backup.tar.gz.gpg

# Restore with password
gpg --output backup.tar.gz --decrypt backup.tar.gz.gpg
tar xzf backup.tar.gz
```

## Troubleshooting

### Issue: `.env` file not found in backup
**Solution**: Ensure `.env` exists on development machine before running backup script
```powershell
ls .env  # Check if file exists
```

### Issue: Configuration files are invalid
**Solution**: Validate YAML syntax before using
```bash
python -c "import yaml; yaml.safe_load(open('config/config.yaml'))"
```

### Issue: Docker container won't start after restore
**Troubleshooting**:
```bash
# Check logs for specific errors
docker-compose logs ozbargin

# Verify .env is loaded
docker inspect <container-id> | grep -A 20 "Env"

# Check config file permissions
ls -la config/
```

### Issue: Application can't find config files
**Solution**: Verify volume mounts in docker-compose.yml
```bash
docker volume inspect <project>_config
docker exec <container> ls -la /app/config
```

## Disaster Recovery

### Complete System Failure
1. Restore from backup on new server
2. Update `.env` with new environment values
3. Restore any database backups separately
4. Run application startup checks
5. Monitor logs for errors

### Partial Data Loss
1. Stop application
2. Restore affected files from backup
3. Restart application
4. Verify data integrity

### Configuration Corruption
1. Use historical backup: `config/backups/config_backup_*.yaml`
2. Copy desired backup version to `config/config.yaml`
3. Restart application

## FAQ

**Q: Do I need to back up the entire `.git` repository?**
A: No, the repository is version controlled. Only back up non-repo files (config, secrets, data).

**Q: Can I use this backup for database restoration?**
A: No, this backup only covers application files. Database backups must be created separately.

**Q: How often should I create backups?**
A: Create a fresh backup before each deployment/migration. Create regular backups of config changes.

**Q: How long should I keep backups?**
A: Keep at least 3-5 backups for disaster recovery. Older backups can be deleted after 3-6 months.

**Q: What if I accidentally deleted something after restoring?**
A: Use config/backups/ directory to restore historical versions of configuration files.

## Related Documentation

- [DOCKER_DEPLOYMENT.md](./DOCKER_DEPLOYMENT.md) - Complete Docker deployment guide
- [MIGRATION_GUIDE.md](./MIGRATION_GUIDE.md) - Step-by-step migration guide
- [DEVELOPMENT.md](./DEVELOPMENT.md) - Development environment setup
