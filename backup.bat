@echo off
rem Daily Excel backup of invoices. Run by Windows Task Scheduler (see README).
cd /d "%~dp0"
if not exist backups mkdir backups
uv run python -m app.crons.excel_backup >> backups\backup.log 2>&1
