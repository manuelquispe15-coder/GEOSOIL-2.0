@echo off
cd /d "%~dp0"
title GEOSOIL - Instalacion y ejecucion

echo =============================================
echo      GEOSOIL - INSTALACION Y EJECUCION
echo =============================================
echo.

where py >nul 2>nul
if errorlevel 1 (
  echo ERROR: No se encontro Python.
  echo Instala Python 3.12 y marca Add Python to PATH.
  pause
  exit /b 1
)

py -3.12 --version >nul 2>nul
if not errorlevel 1 (
  set PYTHON=py -3.12
) else (
  set PYTHON=py
)

%PYTHON% -m pip install --upgrade pip
%PYTHON% -m pip install -r requirements.txt
if errorlevel 1 (
  echo.
  echo ERROR: No se pudieron instalar las dependencias.
  echo Se recomienda Python 3.12 de 64 bits.
  pause
  exit /b 1
)

echo.
echo Iniciando GEOSOIL en http://localhost:8501
%PYTHON% -m streamlit run App.py
pause
