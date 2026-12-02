@echo off
chcp 65001 >nul
title Portfolio Django - Servidor
cd /d "%~dp0"
if not exist .venv ( echo Halo uluk 1_SETUP.bat & pause & exit /b 1 )
call .venv\Scripts\activate.bat
python manage.py migrate --noinput >nul
start "" http://127.0.0.1:8000/
echo Portfolio : http://127.0.0.1:8000/
echo Admin     : http://127.0.0.1:8000/admin/
echo (Taka janela ne'e atu para servidor)
python manage.py runserver 127.0.0.1:8000
pause
