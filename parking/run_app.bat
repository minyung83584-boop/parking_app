@echo off
setlocal

cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [INFO] Creating virtual environment...
    py -m venv .venv
)

echo [INFO] Activating virtual environment...
call ".venv\Scripts\activate.bat"

echo [INFO] Installing/updating dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt

echo [INFO] Starting Streamlit app...
streamlit run app.py

endlocal
