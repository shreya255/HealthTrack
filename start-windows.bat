@echo off
rem Double-click this file to set up and start HealthTrack with demo data.
cd /d "%~dp0"
where python >nul 2>nul
if %errorlevel%==0 (
    python run.py --seed
) else (
    py -3 run.py --seed
)
pause
