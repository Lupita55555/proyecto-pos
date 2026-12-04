@echo off
rem construir_instalador.bat - Genera el instalador (Instalar_CopyTec_POS_X.exe) con Inno Setup.
rem Antes hay que haber construido el programa con construir_exe.bat (CONSOLA = False en POS.spec).
chcp 65001 >nul
cd /d "%~dp0"

if not exist "dist\CopyTec POS\CopyTec POS.exe" (
    echo *** No existe dist\CopyTec POS\CopyTec POS.exe. Primero ejecuta construir_exe.bat ***
    pause
    exit /b 1
)

set "ISCC="
for %%P in (
    "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
    "%ProgramFiles%\Inno Setup 6\ISCC.exe"
    "%LocalAppData%\Programs\Inno Setup 6\ISCC.exe"
) do if exist %%P set "ISCC=%%~P"

if not defined ISCC (
    echo *** No encontre Inno Setup. Instalalo desde https://jrsoftware.org/isdl.php
    echo     o abre instalador.iss con Inno Setup y pulsa Build ^> Compile.
    pause
    exit /b 1
)

"%ISCC%" instalador.iss
if errorlevel 1 (
    echo.
    echo *** HUBO UN ERROR. Copia el mensaje de arriba y mandalo para revisarlo. ***
    pause
    exit /b 1
)

echo.
echo ============================================================
echo  LISTO.  Instalador en la carpeta  instalador\
echo  Ese unico archivo .exe es lo que se le entrega al cliente.
echo ============================================================
pause