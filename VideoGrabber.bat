@echo off
rem Launches VideoGrabber without a console window
set PYW=%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe
if not exist "%PYW%" set PYW=pythonw.exe
start "" "%PYW%" "%~dp0video_grabber.py"
