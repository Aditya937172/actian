@echo off
setlocal

cd /d "%~dp0"

set "APP_URL=http://127.0.0.1:8000"
set "MAX_WAIT=120"

echo Building and starting ActianExchange...
docker compose up --build -d
if errorlevel 1 (
    echo Docker startup failed.
    exit /b 1
)

echo Waiting for ActianExchange at %APP_URL% ...
set /a ELAPSED=0

:wait_loop
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "try { $r = Invoke-WebRequest -UseBasicParsing -Uri '%APP_URL%/api/health' -TimeoutSec 3; if ($r.StatusCode -ge 200 -and $r.StatusCode -lt 500) { exit 0 } else { exit 1 } } catch { exit 1 }"

if not errorlevel 1 goto open_browser

if %ELAPSED% GEQ %MAX_WAIT% goto timeout

timeout /t 2 /nobreak >nul
set /a ELAPSED+=2
goto wait_loop

:open_browser
echo ActianExchange is ready. Opening %APP_URL%
start "" "%APP_URL%"
echo.
echo Useful commands:
echo   docker compose logs -f
echo   docker compose down
exit /b 0

:timeout
echo ActianExchange did not become ready within %MAX_WAIT% seconds.
echo Check logs with: docker compose logs -f
exit /b 1
