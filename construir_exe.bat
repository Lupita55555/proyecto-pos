@echo off
rem construir_exe.bat - Genera el programa para Windows (CopyTec POS). Doble clic o ejecútalo en la terminal.
chcp 65001 >nul
cd /d "%~dp0"

echo.
echo === 1/3  Entorno de construccion (carpeta .venv_build) ===
if not exist ".venv_build\Scripts\python.exe" (
    python -m venv .venv_build
    if errorlevel 1 goto :error
)
call ".venv_build\Scripts\activate.bat"

echo.
echo === 2/3  Instalando dependencias ===
python -m pip install --upgrade pip
python -m pip install --upgrade -r requirements.txt pyinstaller
if errorlevel 1 goto :error

echo.
echo === 3/3  Construyendo ===
python -m PyInstaller POS.spec --clean --noconfirm
if errorlevel 1 goto :error

echo.
echo ============================================================
echo  LISTO.  Programa:  dist\CopyTec POS\CopyTec POS.exe
echo  Para entregarlo se copia la CARPETA COMPLETA  dist\CopyTec POS
echo ============================================================
pause
exit /b 0

:error
echo.
echo *** HUBO UN ERROR. Copia el mensaje de arriba y mandalo para revisarlo. ***
pause
exit /b 1