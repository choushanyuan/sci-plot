@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Starting sci-plot Studio...
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 start_studio.py
) else (
    python start_studio.py
)
pause
