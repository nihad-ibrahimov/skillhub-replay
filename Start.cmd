@echo off
setlocal
cd /d "%~dp0"
if exist "dist\ReplayPreview\ReplayPreview.exe" (
    start "" "dist\ReplayPreview\ReplayPreview.exe"
    exit /b 0
)
if exist "dist\SkillHubReplay\SkillHubReplay.exe" (
    start "" "dist\SkillHubReplay\SkillHubReplay.exe"
    exit /b 0
)
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv || goto fail
)
".venv\Scripts\python.exe" -c "import yaml, PIL.ImageTk" >nul 2>&1
if errorlevel 1 (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
)
".venv\Scripts\python.exe" -m replay gui || goto fail
exit /b 0
:fail
echo Replay could not start. Check Python 3.12 and see README.md.
pause
exit /b 1
