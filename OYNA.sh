#!/bin/sh
# Mac ve Linux: Python yoksa kurar, oyunu açar.  Çalıştır: sh OYNA.sh
cd "$(dirname "$0")" || exit 1
if ! python3 -c "import venv, ensurepip" 2>/dev/null; then
  if command -v apt-get >/dev/null; then echo "Python kuruluyor, şifreni isteyebilir..."; sudo apt-get update; sudo apt-get install -y python3 python3-venv || exit 1
  elif [ "$(uname)" = Darwin ]; then echo "Önce Python'u kur, sonra bunu tekrar aç."; open https://www.python.org/downloads/; exit 1
  else echo "Python 3 ve venv paketini kur, sonra tekrar aç."; exit 1; fi
fi
[ -x .ortam/bin/python ] || python3 -m venv .ortam || exit 1
.ortam/bin/python -c "import pygame, OpenGL" 2>/dev/null || .ortam/bin/python -m pip install -r requirements.txt || exit 1
exec .ortam/bin/python main.py
