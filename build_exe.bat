@echo off
cd /d "%~dp0"
python --version || (echo ERROR: Install Python 3.12 and add it to PATH. & exit /b 1)
if not exist venv\Scripts\python.exe python -m venv venv || (echo ERROR: venv failed. & exit /b 1)
venv\Scripts\python -m pip install -r requirements.txt pyinstaller || (echo ERROR: install failed. & exit /b 1)
venv\Scripts\python -m PyInstaller --noconfirm --clean StudentAssistance.spec || (echo ERROR: build failed. & exit /b 1)
if not exist dist\StudentAssistance\StudentAssistance.exe (echo ERROR: EXE missing. & exit /b 1)
echo EXE built successfully.
