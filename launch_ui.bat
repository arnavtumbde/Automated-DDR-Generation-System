@echo off
REM Launch DDR Report Agent Web UI
echo Starting DDR Report Agent Web Interface...
echo.
echo This will open a web browser at http://localhost:8501
echo Close this window to stop the server
echo.

cd /d "%~dp0"
call venv\Scripts\activate
streamlit run app.py

pause