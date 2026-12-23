@echo off
setlocal
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo Python не найден в PATH.
    echo Установите Python 3.10-3.13 с сайта python.org,
    echo при установке отметьте "Add Python to PATH", затем повторите запуск.
    exit /b 1
)

echo Создаю виртуальное окружение .venv ...
python -m venv .venv
if errorlevel 1 exit /b 1

echo Обновляю pip ...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 exit /b 1

echo Устанавливаю библиотеки из requirements.txt ...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 exit /b 1

echo.
echo Окружение готово.
