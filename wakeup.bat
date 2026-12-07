@echo off
title Wake Up Render Server
color 0A

echo =======================================================
echo   Sending request to Render server...
echo   Please wait (usually 30-50 seconds).
echo =======================================================
echo.

:: Отправляем запрос и сохраняем код ответа в переменную
for /f "tokens=1" %%a in ('curl -s -o nul -w "%%{http_code}" -H "x-api-key: sk_live_kHrflch9EQJBcwnCMb00RuO6zZ8y3bVN" https://diamond-converter.onrender.com/inventory') do set HTTP_CODE=%%a

:: Выводим результат
echo Server response code: %HTTP_CODE%

:: Проверяем: если код 200, закрываем окно. Если другой — ждем нажатия клавиши.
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