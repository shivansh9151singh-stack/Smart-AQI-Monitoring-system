#!/bin/bash
cd "$(dirname "$0")"
echo "Setting up Smart AQI Monitoring System..."
if [ ! -d .venv ]; then python3 -m venv .venv; fi
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python pipeline.py
python -m streamlit run app.py
