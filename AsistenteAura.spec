# -*- mode: python ; coding: utf-8 -*-
"""Especificación PyInstaller para compilar AuraAsistente.exe en Windows."""

from pathlib import Path

block_cipher = None
project_root = Path(SPECPATH)

a = Analysis(
    ["main.py"],
    pathex=[str(project_root)],
    binaries=[],
    datas=[
        ("assets/asistente_aura.ico", "assets"),
        ("assets/asistente_aura.png", "assets"),
        ("assets/sprites/*.png", "assets/sprites"),
        ("assets/sprites_tk/*.png", "assets/sprites_tk"),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="AuraAsistente",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    icon="assets/asistente_aura.ico",
)
