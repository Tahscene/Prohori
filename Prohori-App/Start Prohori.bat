@echo off
title Prohori
cd /d "%~dp0"
echo.
echo   PROHORI - starting on this computer...
echo.
set PY=
where python >nul 2>nul && set PY=python
if not defined PY ( where py >nul 2>nul && set PY=py )
if not defined PY goto nopython
start "" "http://localhost:8000/#home"
echo   Prohori is running at:  http://localhost:8000
echo   Keep this window open while you use the app. Close it to stop.
echo.
%PY% "%~dp0..\backend\server.py" --port 8000
goto end
:nopython
echo   Python was not found, so Prohori will open directly from the file.
echo   (Everything works; only "Install app" needs Python.)
start "" "%~dp0index.html"
timeout /t 4 >nul
:end
