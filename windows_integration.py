"""Integración nativa con Windows: inicio automático, íconos, DPI e instancia única."""

from __future__ import annotations

import ctypes
import os
import platform
import sys
import tempfile
from pathlib import Path
from typing import Optional

APP_NAME = "AsistenteAnimadaAura"
REG_RUN_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"


def is_windows() -> bool:
    return platform.system() == "Windows"


def resource_path(relative_path: str) -> Path:
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return Path(base) / relative_path
    return Path(__file__).resolve().parent / relative_path


def enable_windows_dpi_awareness() -> None:
    if not is_windows():
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def apply_window_icon(window) -> None:
    ico = resource_path("assets/asistente_aura.ico")
    if is_windows() and ico.exists():
        try:
            window.iconbitmap(default=str(ico))
            return
        except Exception:
            pass
    png = resource_path("assets/asistente_aura.png")
    if png.exists():
        try:
            import tkinter as tk

            img = tk.PhotoImage(file=str(png))
            window.iconphoto(False, img)
            window._icon_ref = img
        except Exception:
            pass


def _build_autostart_command() -> str:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    exe = Path(sys.executable)
    pythonw = exe.with_name("pythonw.exe")
    launcher = pythonw if pythonw.exists() else exe
    main_script = Path(__file__).resolve().parent / "main.py"
    return f'"{launcher}" "{main_script}"'


def is_windows_autostart_enabled() -> bool:
    if not is_windows():
        return False
    try:
        import winreg  # type: ignore

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_RUN_PATH, 0, winreg.KEY_READ) as key:
            val, _ = winreg.QueryValueEx(key, APP_NAME)
            return bool(val)
    except Exception:
        return False


def set_windows_autostart(enabled: bool) -> bool:
    if not is_windows():
        return False
    try:
        import winreg  # type: ignore

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_RUN_PATH, 0, winreg.KEY_SET_VALUE) as key:
            if enabled:
                winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, _build_autostart_command())
            else:
                try:
                    winreg.DeleteValue(key, APP_NAME)
                except FileNotFoundError:
                    pass
        return True
    except Exception:
        return False


class SingleInstanceGuard:
    """Evita instancias duplicadas de la asistente en el escritorio."""

    def __init__(self, name: str = "AsistenteAnimadaAura_SingleInstance") -> None:
        self.name = name
        self._mutex_handle: Optional[int] = None
        self._lock_file: Optional[Path] = None

    def acquire(self) -> bool:
        if is_windows():
            try:
                kernel32 = ctypes.windll.kernel32
                handle = kernel32.CreateMutexW(None, False, f"Local\\{self.name}")
                if kernel32.GetLastError() == 183:
                    if handle:
                        kernel32.CloseHandle(handle)
                    return False
                self._mutex_handle = handle
                return True
            except Exception:
                return True

        lock_path = Path(tempfile.gettempdir()) / f"{self.name}.lock"
        if lock_path.exists():
            try:
                pid = int(lock_path.read_text(encoding="utf-8").strip())
                os.kill(pid, 0)
                return False
            except Exception:
                pass
        try:
            lock_path.write_text(str(os.getpid()), encoding="utf-8")
            self._lock_file = lock_path
        except Exception:
            pass
        return True

    def release(self) -> None:
        if self._mutex_handle and is_windows():
            try:
                ctypes.windll.kernel32.CloseHandle(self._mutex_handle)
            except Exception:
                pass
            self._mutex_handle = None
        if self._lock_file and self._lock_file.exists():
            try:
                self._lock_file.unlink()
            except Exception:
                pass
            self._lock_file = None
