@echo off
chcp 65001 >nul
title Desinstalador - Aura Asistente Animada

set "INSTALL_DIR=%LOCALAPPDATA%\AsistenteAnimadaAura"

reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v "AsistenteAnimadaAura" /f >nul 2>&1
reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\AsistenteAnimadaAura" /f >nul 2>&1

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$d = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Aura Asistente PC.lnk';" ^
  "if (Test-Path $d) { Remove-Item $d -Force };" ^
  "$sm = Join-Path ([Environment]::GetFolderPath('Programs')) 'Aura Asistente PC';" ^
  "if (Test-Path $sm) { Remove-Item $sm -Recurse -Force };"

echo [OK] Aura Asistente PC ha sido desinstalada.
echo (Tus notas y configuracion en %USERPROFILE%\.asistente_animada_pc se conservan por seguridad).
pause
start "" /b cmd /c "timeout /t 2 /nobreak >nul & rmdir /s /q \"%INSTALL_DIR%\""
exit /b 0
