@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%~dp0work\pyserial"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYEXE=%ProgramFiles%\IBM\SPSS Statistics\Python3\python.exe"
if not exist "%PYEXE%" set "PYEXE=python"
"%PYEXE%" -c "import serial; from serial.tools.list_ports import comports" || goto :dependency
echo Feche o MultiECUScan. Conecte USB e OBD. Comece com a chave desligada.
"%PYEXE%" teste_garagem.py --roteiro --baud 38400 %*
set "RESULT=%ERRORLEVEL%"
echo Log garagem_*.log na pasta deste arquivo. Desligue a chave.
pause
exit /b %RESULT%
:dependency
echo Python ou pySerial indisponivel. Consulte Uso no Windows no README.md.
pause
exit /b 1
