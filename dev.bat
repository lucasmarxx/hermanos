@echo off
echo Iniciando backend...
start "Backend - Uvicorn" cmd /k "call .venv\Scripts\activate && uvicorn main:app --reload"

timeout /t 3>nul

echo Iniciando frontend...
start "Frontend - HTTP" cmd /k "python -m http.server 5500 --directory frontend"

echo Tudo iniciado! Abra http://localhost:5500/login.html
pause