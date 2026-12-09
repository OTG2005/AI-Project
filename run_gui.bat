@echo off
rem Double-click to open the Sports Scheduler GUI in your browser.
rem Needs Python with the packages in requirements.txt (pip install -r requirements.txt).
cd /d "%~dp0"
python -m streamlit run gui/app.py
pause
