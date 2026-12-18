@echo off
rem Creates a virtual environment on first run, installs packages and opens the screen
cd /d "%~dp0"
if not exist venv python -m venv venv
call venv\Scripts\activate
pip install -q -r requirements.txt
streamlit run app.py
pause
