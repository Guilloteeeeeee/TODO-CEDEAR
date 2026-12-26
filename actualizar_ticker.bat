@echo off
cd /d "%~dp0"
echo Instalando dependencias...
pip install yfinance pandas numpy requests beautifulsoup4 --quiet
echo.
set T=%*
if "%T%"=="" set /p T=Ticker a actualizar (por ejemplo KO; si son varios, separados por un espacio): 
echo Actualizando %T% en el cache...
python actualizar_ticker.py %T%
echo.
pause
