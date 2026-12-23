@echo off
setlocal
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -c "import PyQt5" >nul 2>nul
    if errorlevel 1 (
        echo Окружение .venv не подходит для этого компьютера. Пересоздаю...
        rmdir /s /q ".venv"
    )
)

if not exist ".venv\Scripts\python.exe" (
    echo Первый запуск: создаю локальное окружение и устанавливаю библиотеки.
    echo Это займёт несколько минут и потребует подключения к Интернету.
    call "%~dp0setup.bat"
    if errorlevel 1 (
        echo.
        echo Не удалось подготовить окружение. Смотрите сообщения выше.
        pause
        exit /b 1
    )
)

".venv\Scripts\python.exe" run.py
if errorlevel 1 (
    echo.
    echo SciView завершился с ошибкой. Скопируйте текст выше при обращении к разработчику.
    pause
)
