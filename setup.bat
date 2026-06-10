@echo off
rem One-time setup / repair for VideoGrabber.
rem Installs/updates the yt-dlp engine and fetches ffmpeg if missing.
setlocal
set PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe
if not exist "%PY%" set PY=python

echo Updating yt-dlp engine...
"%PY%" -m pip install --upgrade yt-dlp

if exist "%~dp0ffmpeg" goto :done
echo Downloading ffmpeg (one time, ~90 MB)...
powershell -NoProfile -Command "Invoke-WebRequest -Uri 'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip' -OutFile '%~dp0ffmpeg.zip' -UseBasicParsing; Expand-Archive '%~dp0ffmpeg.zip' '%~dp0ffmpeg' -Force; Remove-Item '%~dp0ffmpeg.zip'"

:done
echo.
echo Setup complete. Start the app with VideoGrabber.bat
pause
