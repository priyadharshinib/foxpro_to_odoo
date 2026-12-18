@echo off
rem Writes pending Odoo import files to the exports folder (used by Task Scheduler)
cd /d "%~dp0"
call venv\Scripts\activate
python fox2odoo.py
