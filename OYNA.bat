@echo off
setlocal
cd /d "%~dp0"
title VelanyaCraft
call :bul
if defined PY goto oyna
echo Python bulunamadi. PythonSetup aciliyor, acilan soruda Evet'e bas.
echo Kurulum bitince oyun kendiliginden baslar.
if exist PythonSetup.exe start "" /wait PythonSetup.exe
call :bul
if defined PY goto oyna
echo.
echo Python hala yok. PythonSetup.exe'yi ac, kurulum bitince OYNA.bat'i yeniden ac.
pause
exit /b 1

:oyna
%PY% -c "import pygame, OpenGL" >nul 2>nul
if errorlevel 1 (
    echo Oyunun paketleri kuruluyor, biraz bekle...
    %PY% -m pip install pygame-ce PyOpenGL
)
%PY% main.py
if errorlevel 1 pause
exit /b

:bul
set "PY="
set "P313=%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
if exist "%P313%" (
    set PY="%P313%"
    exit /b
)
py -3 -c "import sys" >nul 2>nul
if not errorlevel 1 (
    set "PY=py -3"
    exit /b
)
python -c "import sys" >nul 2>nul
if not errorlevel 1 set "PY=python"
exit /b
