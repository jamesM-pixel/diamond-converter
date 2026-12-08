@echo off
title Wake Up Render Server
color 0A

echo =======================================================
echo   Sending request to Render server...
echo   Please wait (usually 30-50 seconds).
echo =======================================================
echo.

:: ВАЖНО: Вставьте сюда ваш реальный ключ, который вы указывали в Render
set API_KEY=sk_live_kHrflch9EQJBcwnCMb00RuO6zZ8y3bVN

:: Отправляем запрос и сохраняем код ответа
for /f "tokens=1" %%a in ('curl -s -o nul -w "%%{http_code}" -H "x-api-key: %API_KEY%" https://diamond-converter.onrender.com/inventory') do set HTTP_CODE=%%a

:: Выводим результат
echo Server response code: %HTTP_CODE%

:: Проверяем: если код 200, закрываем окно.
if "%HTTP_CODE%"=="200" (
    echo.
    echo =======================================================
    echo   Server is awake and ready to work!
    echo =======================================================
    timeout /t 2 > nul
    exit
) else (
    echo.
    echo =======================================================
    echo   ERROR: Server returned code %HTTP_CODE%
    echo   Check your API key or server status.
    echo =======================================================
    pause
)