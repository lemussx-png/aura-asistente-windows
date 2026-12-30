@echo off
chcp 65001 >nul
title Compilador de AuraAsistente.exe para Windows

python -m pip install --upgrade pip pyinstaller
if errorlevel 1 (
    echo [!] Error instalando PyInstaller.
    pause
    exit /b 1
)

python -m PyInstaller --clean --noconfirm AsistenteAura.spec
if errorlevel 1 (
    echo [!] Error al compilar AuraAsistente.exe.
    pause
    exit /b 1
)

echo.
echo [OK] Ejecutable generado en: dist\AuraAsistente.exe
echo Tambien puedes compilar installer\AsistenteAura_Setup.iss con Inno Setup.
pause
