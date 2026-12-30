@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
title Instalador - Aura Asistente Animada para Windows

echo ============================================================
echo      INSTALADOR DE AURA - ASISTENTE ANIMADA DE ESCRITORIO
echo ============================================================
echo.

set "SRC_DIR=%~dp0"
set "INSTALL_DIR=%LOCALAPPDATA%\AsistenteAnimadaAura"

set "PYTHONW_EXE="
for /f "delims=" %%i in ('where pythonw.exe 2^>nul') do (
    if not defined PYTHONW_EXE set "PYTHONW_EXE=%%i"
)

if not defined PYTHONW_EXE (
    py -3 -c "import sys; print(sys.executable)" > "%TEMP%\aura_py.tmp" 2>nul
    if exist "%TEMP%\aura_py.tmp" (
        set /p PY_EXE=<"%TEMP%\aura_py.tmp"
        del "%TEMP%\aura_py.tmp" >nul 2>&1
        if defined PY_EXE set "PYTHONW_EXE=!PY_EXE:python.exe=pythonw.exe!"
    )
)

if not defined PYTHONW_EXE (
    echo [!] No se detecto Python 3 en esta PC.
    where winget >nul 2>&1
    if !errorlevel! EQU 0 (
        set /p INSTALL_PY="Deseas instalar Python 3.12 automaticamente con winget? (S/N): "
        if /i "!INSTALL_PY!"=="S" (
            winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
            echo [OK] Python instalado. Vuelve a ejecutar este instalador para terminar.
            pause
            exit /b 0
        )
    )
    echo Instala Python desde https://www.python.org/downloads/ (marca "Add Python to PATH").
    pause
    exit /b 1
)

echo [1/4] Python detectado: %PYTHONW_EXE%
echo [2/4] Instalando archivos en %INSTALL_DIR% ...
if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"
if not exist "%INSTALL_DIR%\assets" mkdir "%INSTALL_DIR%\assets"
if not exist "%INSTALL_DIR%\assets\sprites" mkdir "%INSTALL_DIR%\assets\sprites"
if not exist "%INSTALL_DIR%\assets\sprites_tk" mkdir "%INSTALL_DIR%\assets\sprites_tk"

for %%f in (main.py config.py movement.py mail_reader.py scheduler.py voice_engine.py assistant_widget.py assistant_panel.py windows_integration.py README.md Desinstalar_de_Windows.bat) do (
    if exist "%SRC_DIR%%%f" copy /Y "%SRC_DIR%%%f" "%INSTALL_DIR%\%%f" >nul
)
if exist "%SRC_DIR%assets\asistente_aura.ico" copy /Y "%SRC_DIR%assets\asistente_aura.ico" "%INSTALL_DIR%\assets\asistente_aura.ico" >nul
if exist "%SRC_DIR%assets\asistente_aura.png" copy /Y "%SRC_DIR%assets\asistente_aura.png" "%INSTALL_DIR%\assets\asistente_aura.png" >nul
if exist "%SRC_DIR%assets\sprites\*.png" copy /Y "%SRC_DIR%assets\sprites\*.png" "%INSTALL_DIR%\assets\sprites\" >nul
if exist "%SRC_DIR%assets\sprites_tk\*.png" copy /Y "%SRC_DIR%assets\sprites_tk\*.png" "%INSTALL_DIR%\assets\sprites_tk\" >nul

echo [3/4] Creando lanzador silencioso y accesos directos...
(
    echo Set WshShell = CreateObject^("WScript.Shell"^)
    echo WshShell.CurrentDirectory = "%INSTALL_DIR%"
    echo WshShell.Run """%PYTHONW_EXE%"" ""%INSTALL_DIR%\main.py""", 0, False
) > "%INSTALL_DIR%\Iniciar_Aura.vbs"

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$installDir = '%INSTALL_DIR%';" ^
  "$ico = Join-Path $installDir 'assets\asistente_aura.ico';" ^
  "$vbs = Join-Path $installDir 'Iniciar_Aura.vbs';" ^
  "$uninst = Join-Path $installDir 'Desinstalar_de_Windows.bat';" ^
  "$ws = New-Object -ComObject WScript.Shell;" ^
  "$desktop = [Environment]::GetFolderPath('Desktop');" ^
  "$lnk1 = $ws.CreateShortcut((Join-Path $desktop 'Aura Asistente PC.lnk'));" ^
  "$lnk1.TargetPath = 'wscript.exe';" ^
  "$lnk1.Arguments = '\"' + $vbs + '\"';" ^
  "$lnk1.WorkingDirectory = $installDir;" ^
  "$lnk1.IconLocation = $ico;" ^
  "$lnk1.Description = 'Asistente animada para recordatorios, notas y lectura de correos';" ^
  "$lnk1.Save();" ^
  "$smDir = Join-Path ([Environment]::GetFolderPath('Programs')) 'Aura Asistente PC';" ^
  "New-Item -ItemType Directory -Force -Path $smDir | Out-Null;" ^
  "$lnk2 = $ws.CreateShortcut((Join-Path $smDir 'Aura Asistente PC.lnk'));" ^
  "$lnk2.TargetPath = 'wscript.exe';" ^
  "$lnk2.Arguments = '\"' + $vbs + '\"';" ^
  "$lnk2.WorkingDirectory = $installDir;" ^
  "$lnk2.IconLocation = $ico;" ^
  "$lnk2.Save();" ^
  "$lnk3 = $ws.CreateShortcut((Join-Path $smDir 'Desinstalar Aura Asistente PC.lnk'));" ^
  "$lnk3.TargetPath = $uninst;" ^
  "$lnk3.WorkingDirectory = $installDir;" ^
  "$lnk3.IconLocation = $ico;" ^
  "$lnk3.Save();" ^
  "$regPath = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\AsistenteAnimadaAura';" ^
  "New-Item -Path $regPath -Force | Out-Null;" ^
  "Set-ItemProperty -Path $regPath -Name 'DisplayName' -Value 'Aura - Asistente Animada de Escritorio';" ^
  "Set-ItemProperty -Path $regPath -Name 'DisplayVersion' -Value '1.0.0';" ^
  "Set-ItemProperty -Path $regPath -Name 'Publisher' -Value 'Aura Asistente PC';" ^
  "Set-ItemProperty -Path $regPath -Name 'DisplayIcon' -Value $ico;" ^
  "Set-ItemProperty -Path $regPath -Name 'InstallLocation' -Value $installDir;" ^
  "Set-ItemProperty -Path $regPath -Name 'UninstallString' -Value ('cmd /c \"' + $uninst + '\"');" ^
  "Set-ItemProperty -Path $regPath -Name 'NoModify' -Value 1 -Type DWord;" ^
  "Set-ItemProperty -Path $regPath -Name 'NoRepair' -Value 1 -Type DWord;"

echo [4/4] Inicio automatico
set /p AUTOSTART="Deseas que Aura inicie automaticamente al encender Windows? (S/N): "
if /i "%AUTOSTART%"=="S" (
    reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v "AsistenteAnimadaAura" /t REG_SZ /d "\"%PYTHONW_EXE%\" \"%INSTALL_DIR%\main.py\"" /f >nul
    echo [OK] Inicio automatico activado.
)

echo.
echo ============================================================
echo   INSTALACION COMPLETADA!
echo   - Acceso directo en Escritorio y Menu Inicio: Aura Asistente PC
echo   - Doble clic o clic derecho en Aura para abrir Correos y Notas.
echo ============================================================
echo.
set /p LAUNCH_NOW="Deseas abrir Aura ahora mismo? (S/N): "
if /i "%LAUNCH_NOW%"=="S" (
    start "" wscript.exe "%INSTALL_DIR%\Iniciar_Aura.vbs"
)
exit /b 0
