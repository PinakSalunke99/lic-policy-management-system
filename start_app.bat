@echo off
echo Starting LIC Records Application...
echo Please wait for the browser to open.

REM Activate the virtual environment
call venv\Scripts\activate.bat

REM Run the Flask application
python app.py

REM Keep the window open after closing the app to see any errors
pause