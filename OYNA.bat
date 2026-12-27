@echo off
cd /d "%~dp0"
title VelanyaCraft
set PY=py
where py >nul 2>nul || set PY=python
%PY% -c "import pygame, OpenGL" 2>nul || %PY% -m pip install pygame-ce PyOpenGL
%PY% main.py
if errorlevel 1 pause
