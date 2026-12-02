@echo off
cd /d "%~dp0"
echo Demarrage du portfolio sur http://127.0.0.1:8000 ...
start "" "http://127.0.0.1:8000/admin"
"%USERPROFILE%\.local\bin\uv.exe" run uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
pause
