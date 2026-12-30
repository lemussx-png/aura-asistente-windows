"""Punto de entrada de Aura — Asistente Animada de Escritorio."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox

from assistant_panel import AssistantPanelWindow
from assistant_widget import AnimatedAssistantWidget
from config import load_config, save_config
from mail_reader import MailChecker
from scheduler import AssistantScheduler
from voice_engine import FemaleVoiceEngine
from windows_integration import (
    SingleInstanceGuard,
    apply_window_icon,
    enable_windows_dpi_awareness,
    is_windows,
    is_windows_autostart_enabled,
    set_windows_autostart,
)


def main() -> None:
    enable_windows_dpi_awareness()

    guard = SingleInstanceGuard()
    if not guard.acquire():
        tmp = tk.Tk()
        tmp.withdraw()
        messagebox.showinfo(
            "Aura — Asistente de Escritorio",
            "Tu asistente animada ya está abierta en el escritorio.",
        )
        tmp.destroy()
        return

    try:
        config = load_config()
        if is_windows():
            config.start_with_windows = is_windows_autostart_enabled()

        scheduler = AssistantScheduler()
        scheduler.reset_wellness(config)
        mail_checker = MailChecker()
        voice_engine = FemaleVoiceEngine()

        root = tk.Tk()
        apply_window_icon(root)
        panel_ref: list[AssistantPanelWindow] = []

        def open_panel() -> None:
            if panel_ref:
                panel_ref[0].show()

        def on_config_changed() -> None:
            if is_windows():
                set_windows_autostart(config.start_with_windows)
            scheduler.reset_wellness(config)
            save_config(config)
            widget.apply_config()

        def on_mails_updated(mails, err) -> None:
            if panel_ref:
                panel_ref[0].update_mail_list(mails, err)

        widget = AnimatedAssistantWidget(
            root=root,
            config=config,
            scheduler=scheduler,
            mail_checker=mail_checker,
            voice_engine=voice_engine,
            on_open_panel=open_panel,
            on_config_changed=on_config_changed,
            on_mails_updated=on_mails_updated,
        )

        panel = AssistantPanelWindow(
            parent=root,
            config=config,
            scheduler=scheduler,
            on_save=on_config_changed,
            on_check_mail=widget.check_mail_async,
            on_read_mail=widget.read_single_mail,
            on_briefing=widget.speak_daily_briefing,
            on_read_notes=widget.speak_pending_notes,
            on_stop_voice=widget.dismiss_notification,
        )
        panel_ref.append(panel)

        saludo = f"¡Hola{', ' + config.user_name if config.user_name else ''}! Soy {config.assistant_name}. Doble clic para ver tus correos y notas."
        widget.show_bubble(saludo, 5.5)
        root.mainloop()
    finally:
        guard.release()


if __name__ == "__main__":
    main()
