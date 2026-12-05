@echo off
cd /d "%~dp0daemon"
python attestd.py
pause
