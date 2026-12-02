@echo off
chcp 65001 >nul
title Portfolio Django - Setup
cd /d "%~dp0"
echo ============================================
echo   PORTFOLIO DJANGO - INSTALASAUN (dala ida deit)
echo ============================================
py -3.11 --version >nul 2>&1 && (set PY=py -3.11) || (set PY=python)
%PY% --version
if not exist .venv (
    echo [1/4] Kria virtual environment .venv ...
    %PY% -m venv .venv || goto :err
)
call .venv\Scripts\activate.bat
echo [2/4] Instala biblioteka sira ...
python -m pip install --upgrade pip >nul
pip install -r requirements.txt || goto :err
if not exist .env copy .env.example .env >nul
echo [3/4] Prepara database ...
python manage.py migrate || goto :err
echo [4/4] Kolekta static ...
python manage.py collectstatic --noinput >nul
echo.
echo  PRONTU! Agora klik dala rua iha 2_INISIA.bat
echo  Login admin: http://127.0.0.1:8000/admin/   (username: admin)
echo  Se haluha password: .venv\Scripts\python manage.py changepassword admin
pause
exit /b 0
:err
echo.
echo  ERRO! Haree mensajen iha leten.
pause
exit /b 1
