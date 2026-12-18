@echo off
title Fox to Odoo
cd /d "%~dp0"
if exist venv\ready goto run

echo Setting up Fox to Odoo. This happens only once and may take a few minutes. Please keep this window open.
set "PY="
py -c "import sys" >nul 2>&1 && set "PY=py"
if not defined PY python -c "import sys" >nul 2>&1 && set "PY=python"
if defined PY goto install

echo Python is not installed. Downloading it now...
powershell -NoProfile -Command "Invoke-WebRequest https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe -OutFile $env:TEMP\py_setup.exe"
"%TEMP%\py_setup.exe" /quiet InstallAllUsers=0 PrependPath=1 Include_launcher=0
set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"

:install
"%PY%" -m venv venv || goto fail
venv\Scripts\python -m pip install -q -r requirements.txt || goto fail
echo ok> venv\ready

:run
if not exist config.json powershell -NoProfile -ExecutionPolicy Bypass -File pick_folder.ps1
echo Opening the app in your browser. Keep this window open while you use it. Close it to stop the app.
start "" cmd /c "timeout /t 5 >nul & start http://localhost:8501"
venv\Scripts\python -m streamlit run app.py --server.headless true --browser.gatherUsageStats false
goto :eof

:fail
echo.
echo Setup failed. Please check the internet connection and open this file again.
pause
