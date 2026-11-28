@echo off
cd /d "%~dp0"

python manage.py migrate --noinput
if errorlevel 1 (
    echo Khong the cap nhat co so du lieu.
    pause
    exit /b 1
)

python manage.py runserver 127.0.0.1:8000
if errorlevel 1 pause
