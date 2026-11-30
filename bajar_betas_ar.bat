@echo off
cd /d "%~dp0"
echo Instalando dependencias...
pip install yfinance --quiet
echo.
echo Bajando el beta de las acciones argentinas con ADR (menos de un minuto; no cierres la ventana)...
python bajar_betas_ar.py
echo.
pause
