@echo off
cd /d "%~dp0"
echo Setting up Smart AQI Monitoring System...
if not exist .venv python -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python pipeline.py
python -m streamlit run app.py
pause
