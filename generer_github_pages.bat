@echo off
cd /d "%~dp0"
echo Generation du site statique pour GitHub Pages (dossier docs/)...
"%USERPROFILE%\.local\bin\uv.exe" run python -c "from app.static_export import build_static_site; print(build_static_site())"
echo.
echo Termine ! Le dossier docs/ est pret pour GitHub Pages.
pause
