# Create backup of non-repo files needed for Docker migration
# Run this before moving to Docker on another server

param(
    [string]$BackupPath = "$PSScriptRoot\..\docker_backup_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
)

Write-Host "Creating Docker migration backup..." -ForegroundColor Cyan
Write-Host "Backup destination: $BackupPath" -ForegroundColor Yellow

# Create backup directory structure
$backupDirs = @(
    $BackupPath,
    "$BackupPath\config",
    "$BackupPath\config\backups",
    "$BackupPath\logs",
    "$BackupPath\reports",
    "$BackupPath\screenshots",
    "$BackupPath\docs"
)

foreach ($dir in $backupDirs) {
    if (!(Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
        Write-Host "Created: $dir" -ForegroundColor Green
    }
}

$projectRoot = Split-Path $PSScriptRoot
$backupLog = @()

# 1. Backup .env file (CRITICAL - contains secrets)
if (Test-Path "$projectRoot\.env") {
    Copy-Item "$projectRoot\.env" "$BackupPath\.env"
    $backupLog += "[CRITICAL] .env - Environment variables with secrets"
    Write-Host "✓ Backed up .env" -ForegroundColor Green
} else {
    Write-Host "⚠ .env file not found" -ForegroundColor Yellow
    $backupLog += "[WARNING] .env - File not found"
}

# 2. Backup all config files
$configFiles = @(
    "config.yaml",
    "config.yaml.backup_*",
    "config.example.yaml",
    "dynamic_feeds.yaml"
)

foreach ($pattern in $configFiles) {
    $files = Get-ChildItem "$projectRoot\config\$pattern" -Force -ErrorAction SilentlyContinue
    foreach ($file in $files) {
        Copy-Item $file.FullName "$BackupPath\config\"
        $backupLog += "[CONFIG] $($file.Name)"
        Write-Host "✓ Backed up $($file.Name)" -ForegroundColor Green
    }
}

# 3. Backup config backups directory
$backupItems = Get-ChildItem "$projectRoot\config\backups\" -Force -ErrorAction SilentlyContinue
foreach ($item in $backupItems) {
    if ($item.Name -ne ".gitkeep") {
        Copy-Item $item.FullName "$BackupPath\config\backups\"
    }
}
$backupLog += "[HISTORICAL] config/backups/* - Historical configuration snapshots"
Write-Host "✓ Backed up config/backups/" -ForegroundColor Green

# 4. Backup current logs for troubleshooting
$logFiles = Get-ChildItem "$projectRoot\logs\" -Force -ErrorAction SilentlyContinue | Where-Object { $_.Extension -eq ".log" -or $_.Name -eq "seen_deals.json" }
foreach ($file in $logFiles) {
    Copy-Item $file.FullName "$BackupPath\logs\"
    $backupLog += "[LOGS] $($file.Name) - Size: $([Math]::Round($file.Length/1MB, 2))MB"
}
Write-Host "✓ Backed up log files" -ForegroundColor Green

# 5. Backup reports if they exist
$reportItems = Get-ChildItem "$projectRoot\reports\" -Force -ErrorAction SilentlyContinue
if ($reportItems) {
    foreach ($item in $reportItems) {
        Copy-Item $item.FullName "$BackupPath\reports\" -Recurse
    }
    $backupLog += "[DATA] reports/* - Application reports"
    Write-Host "✓ Backed up reports/" -ForegroundColor Green
}

# 6. Backup screenshots if they exist
$screenshotItems = Get-ChildItem "$projectRoot\screenshots\" -Force -ErrorAction SilentlyContinue
if ($screenshotItems) {
    foreach ($item in $screenshotItems) {
        Copy-Item $item.FullName "$BackupPath\screenshots\" -Recurse
    }
    $backupLog += "[DATA] screenshots/* - Screenshots/data"
    Write-Host "✓ Backed up screenshots/" -ForegroundColor Green
}

# 7. Create backup manifest
$manifestContent = @"
# OzBargin Docker Migration Backup Manifest
Created: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')
Source: $projectRoot

## Backup Contents

$($backupLog -join "`n")

## How to Use This Backup

### On the Docker Host (New Server):

1. **Extract the backup to your project directory:**
   ``````
   # Assuming docker_backup_YYYYMMDD_HHMMSS folder exists
   cp docker_backup_*/config/* ./config/
   cp docker_backup_*/.env ./
   ``````

2. **Set up environment on Docker:**
   - Edit the `.env` file to use production secrets
   - Update any paths in config files for the Docker environment
   - Ensure all API keys are valid for the new environment

3. **Restore configuration:**
   - The config files should be mounted into the Docker container
   - Update docker-compose.yml to mount config volumes

4. **Database/State Restoration:**
   - If using databases, restore from separate backups
   - State files like seen_deals.json can be restored from logs backup

## Files by Category

### CRITICAL (Must have for Docker):
- .env - Environment secrets and configuration

### CONFIG (Application settings):
- config/config.yaml - Main application config
- config/dynamic_feeds.yaml - Feed configuration
- config/config.example.yaml - Reference template

### HISTORICAL (For reference):
- config/backups/* - Previous configurations
- logs/* - Application logs for debugging

### DATA (Application data):
- reports/* - Generated reports
- screenshots/* - Captured screenshots

## Security Notes
- The .env file contains sensitive credentials. Keep it secure!
- Do not commit .env to version control
- Rotate secrets after deployment
- Use Docker secrets/environment variables in production, not .env file

## Restoration Checklist for Docker
- [ ] Extract backup files to correct locations
- [ ] Update .env with production values
- [ ] Verify all paths in config files are Docker-compatible
- [ ] Mount config volumes in docker-compose.yml
- [ ] Test connectivity to external services (Telegram, APIs)
- [ ] Verify application starts without errors
- [ ] Check logs for any configuration issues

## For detailed restoration instructions, see:
- docs/DOCKER_BACKUP_GUIDE.md

"@

$manifestContent | Out-File "$BackupPath\BACKUP_MANIFEST.md" -Encoding UTF8
$backupLog += "[INFO] BACKUP_MANIFEST.md - This backup manifest"
Write-Host "✓ Created BACKUP_MANIFEST.md" -ForegroundColor Green

# 8. Create summary
$backupSize = (Get-ChildItem $BackupPath -Recurse | Measure-Object -Property Length -Sum).Sum
$backupSizeMB = [Math]::Round($backupSize / 1MB, 2)

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Backup Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Location: $BackupPath" -ForegroundColor Yellow
Write-Host "Size: $backupSizeMB MB" -ForegroundColor Yellow
Write-Host ""
Write-Host "Files backed up:" -ForegroundColor Cyan
$backupLog | ForEach-Object { Write-Host "  $_" }
Write-Host ""
Write-Host "Next Steps:" -ForegroundColor Cyan
Write-Host "  1. Review BACKUP_MANIFEST.md for details"
Write-Host "  2. Transfer backup to Docker host (scp, rsync, or USB)"
Write-Host "  3. Use restore_backup.sh to restore in Docker environment"
Write-Host "  4. Update .env and config files for production"
Write-Host ""
