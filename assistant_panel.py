"""Panel de control de Aura: Correos (IMAP), Notas, Recordatorios y Apariencia."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable, List, Optional

from config import AssistantConfig, DAYS_OF_WEEK, NoteItem, ReminderItem, STYLES
from mail_reader import MailSummary
from scheduler import AssistantScheduler
from windows_integration import apply_window_icon


class AssistantPanelWindow:
    """Interfaz completa de la asistente personal de escritorio."""

    def __init__(
        self,
        parent: tk.Tk,
        config: AssistantConfig,
        scheduler: AssistantScheduler,
        on_save: Callable[[], None],
        on_check_mail: Callable[[bool], None],
        on_read_mail: Callable[[MailSummary], None],
        on_briefing: Callable[[], None],
        on_read_notes: Callable[[], None],
        on_stop_voice: Callable[[], None],
    ) -> None:
        self.parent = parent
        self.config = config
        self.scheduler = scheduler
        self.on_save = on_save
        self.on_check_mail = on_check_mail
        self.on_read_mail = on_read_mail
        self.on_briefing = on_briefing
        self.on_read_notes = on_read_notes
        self.on_stop_voice = on_stop_voice

        self.win: Optional[tk.Toplevel] = None
        self._mails_cache: List[MailSummary] = []

    def show(self) -> None:
        if self.win is not None and self.win.winfo_exists():
            self.win.lift()
            self.win.focus_force()
            return

        self.win = tk.Toplevel(self.parent)
        self.win.title(f"Panel de {self.config.assistant_name} — Asistente de Escritorio")
        self.win.geometry("760x590")
        self.win.minsize(680, 520)
        apply_window_icon(self.win)

        notebook = ttk.Notebook(self.win)
        notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self._build_mail_tab(notebook)
        self._build_notes_tab(notebook)
        self._build_reminders_tab(notebook)
        self._build_appearance_tab(notebook)

        footer = ttk.Frame(self.win)
        footer.pack(fill="x", padx=12, pady=(0, 10))
        ttk.Button(footer, text="☀️ Resumen del día", command=self.on_briefing).pack(side="left", padx=(0, 6))
        ttk.Button(footer, text="📝 Leer pendientes", command=self.on_read_notes).pack(side="left", padx=(0, 6))
        ttk.Button(footer, text="🔇 Silenciar voz", command=self.on_stop_voice).pack(side="left")
        ttk.Button(footer, text="Guardar y Cerrar", command=self._save_and_close).pack(side="right")

    def update_mail_list(self, mails: List[MailSummary], error_msg: str = "") -> None:
        self._mails_cache = list(mails)
        if not self.win or not self.win.winfo_exists():
            return
        self.var_mail_status.set(
            error_msg if error_msg else f"Correos sin leer encontrados: {len(mails)}"
        )
        for item in self.mail_tree.get_children():
            self.mail_tree.delete(item)
        for idx, m in enumerate(mails):
            self.mail_tree.insert("", "end", iid=str(idx), values=(m.sender, m.subject, m.snippet[:65]))

    # ---------------- Pestaña 1: Correos ----------------
    def _build_mail_tab(self, nb: ttk.Notebook) -> None:
        tab = ttk.Frame(nb, padding=10)
        nb.add(tab, text="📧 Leer Correos (IMAP)")

        cfg_box = ttk.LabelFrame(tab, text="Conexión a tu correo (Gmail, Outlook, Yahoo o IMAP)", padding=8)
        cfg_box.pack(fill="x", pady=(0, 8))

        self.var_mail_en = tk.BooleanVar(value=self.config.email.enabled)
        self.var_mail_host = tk.StringVar(value=self.config.email.imap_host)
        self.var_mail_port = tk.IntVar(value=self.config.email.imap_port)
        self.var_mail_addr = tk.StringVar(value=self.config.email.email_address)
        self.var_mail_pass = tk.StringVar(value=self.config.email.app_password)
        self.var_mail_int = tk.IntVar(value=self.config.email.check_interval_minutes)
        self.var_mail_auto = tk.BooleanVar(value=self.config.email.auto_read_new)

        preset_row = ttk.Frame(cfg_box)
        preset_row.pack(fill="x", pady=(0, 6))
        ttk.Checkbutton(preset_row, text="Revisar correos automáticamente", variable=self.var_mail_en).pack(side="left")
        ttk.Button(preset_row, text="Gmail", command=lambda: self._set_imap("imap.gmail.com", 993)).pack(side="right", padx=2)
        ttk.Button(preset_row, text="Outlook/Hotmail", command=lambda: self._set_imap("outlook.office365.com", 993)).pack(side="right", padx=2)
        ttk.Button(preset_row, text="Yahoo", command=lambda: self._set_imap("imap.mail.yahoo.com", 993)).pack(side="right", padx=2)
        ttk.Label(preset_row, text="Preajustes:").pack(side="right", padx=4)

        g = ttk.Frame(cfg_box)
        g.pack(fill="x")
        ttk.Label(g, text="Servidor IMAP:").grid(row=0, column=0, sticky="w", pady=3)
        ttk.Entry(g, textvariable=self.var_mail_host, width=26).grid(row=0, column=1, sticky="w", padx=6)
        ttk.Label(g, text="Puerto:").grid(row=0, column=2, sticky="w", padx=(10, 0))
        ttk.Entry(g, textvariable=self.var_mail_port, width=7).grid(row=0, column=3, sticky="w", padx=6)

        ttk.Label(g, text="Tu correo:").grid(row=1, column=0, sticky="w", pady=3)
        ttk.Entry(g, textvariable=self.var_mail_addr, width=26).grid(row=1, column=1, sticky="w", padx=6)
        ttk.Label(g, text="Clave de app:").grid(row=1, column=2, sticky="w", padx=(10, 0))
        ttk.Entry(g, textvariable=self.var_mail_pass, show="*", width=22).grid(row=1, column=3, sticky="w", padx=6)

        ttk.Label(g, text="Revisar cada (min):").grid(row=2, column=0, sticky="w", pady=3)
        ttk.Spinbox(g, from_=1, to=120, textvariable=self.var_mail_int, width=6).grid(row=2, column=1, sticky="w", padx=6)
        ttk.Checkbutton(g, text="Leer automáticamente al llegar correos nuevos", variable=self.var_mail_auto).grid(
            row=2, column=2, columnspan=2, sticky="w", padx=6
        )

        ttk.Label(
            cfg_box,
            text="Nota: En Gmail/Outlook usa una 'Contraseña de aplicación' desde la seguridad de tu cuenta.",
            foreground="#64748B",
        ).pack(anchor="w", pady=(4, 0))

        bar = ttk.Frame(tab)
        bar.pack(fill="x", pady=4)
        ttk.Button(bar, text="🔄 Revisar y leer ahora", command=self._save_and_check_mail).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="🔊 Leer correo seleccionado", command=self._read_selected_mail).pack(side="left")
        self.var_mail_status = tk.StringVar(value="Listo para revisar tu bandeja de entrada.")
        ttk.Label(bar, textvariable=self.var_mail_status).pack(side="right")

        self.mail_tree = ttk.Treeview(tab, columns=("de", "asunto", "resumen"), show="headings", height=9)
        for col, title, w in [("de", "De", 160), ("asunto", "Asunto", 220), ("resumen", "Extracto", 300)]:
            self.mail_tree.heading(col, text=title)
            self.mail_tree.column(col, width=w, anchor="w")
        self.mail_tree.pack(fill="both", expand=True)
        self.update_mail_list(self._mails_cache)

    def _set_imap(self, host: str, port: int) -> None:
        self.var_mail_host.set(host)
        self.var_mail_port.set(port)

    def _save_and_check_mail(self) -> None:
        self._apply_form_to_config()
        self.on_save()
        self.var_mail_status.set("Conectando a tu bandeja de entrada...")
        self.on_check_mail(True)

    def _read_selected_mail(self) -> None:
        sel = self.mail_tree.selection()
        if not sel:
            messagebox.showinfo("Selecciona un correo", "Elige un correo de la lista para que Aura lo lea en voz alta.")
            return
        idx = int(sel[0])
        if 0 <= idx < len(self._mails_cache):
            self.on_read_mail(self._mails_cache[idx])

    # ---------------- Pestaña 2: Notas y Pendientes ----------------
    def _build_notes_tab(self, nb: ttk.Notebook) -> None:
        tab = ttk.Frame(nb, padding=10)
        nb.add(tab, text="📝 Cosas por Recordar")

        add_row = ttk.Frame(tab)
        add_row.pack(fill="x", pady=(0, 8))
        self.var_new_note = tk.StringVar()
        ttk.Entry(add_row, textvariable=self.var_new_note).pack(side="left", fill="x", expand=True, padx=(0, 6))
        ttk.Button(add_row, text="+ Agregar nota", command=self._add_note).pack(side="left")

        self.notes_list = tk.Listbox(tab, height=13, font=("Segoe UI", 10))
        self.notes_list.pack(fill="both", expand=True, pady=(0, 8))

        btns = ttk.Frame(tab)
        btns.pack(fill="x")
        ttk.Button(btns, text="✓ Marcar lista / pendiente", command=self._toggle_note).pack(side="left", padx=(0, 6))
        ttk.Button(btns, text="🗑 Eliminar nota", command=self._delete_note).pack(side="left", padx=(0, 6))
        ttk.Button(btns, text="🔊 Que Aura lea mis pendientes", command=self.on_read_notes).pack(side="right")

        self._refresh_notes()

    def _refresh_notes(self) -> None:
        self.notes_list.delete(0, tk.END)
        for n in self.config.notes:
            prefix = "☑ " if n.done else "☐ "
            self.notes_list.insert(tk.END, prefix + n.text)

    def _add_note(self) -> None:
        txt = self.var_new_note.get().strip()
        if not txt:
            return
        self.config.notes.append(NoteItem(text=txt, done=False))
        self.var_new_note.set("")
        self.on_save()
        self._refresh_notes()

    def _toggle_note(self) -> None:
        sel = self.notes_list.curselection()
        if not sel:
            return
        idx = sel[0]
        self.config.notes[idx].done = not self.config.notes[idx].done
        self.on_save()
        self._refresh_notes()

    def _delete_note(self) -> None:
        sel = self.notes_list.curselection()
        if not sel:
            return
        self.config.notes.pop(sel[0])
        self.on_save()
        self._refresh_notes()

    # ---------------- Pestaña 3: Recordatorios ----------------
    def _build_reminders_tab(self, nb: ttk.Notebook) -> None:
        tab = ttk.Frame(nb, padding=10)
        nb.add(tab, text="🔔 Recordatorios y Avisos")

        # Recordatorio rápido en minutos
        quick = ttk.LabelFrame(tab, text="Recordatorio rápido (cuenta regresiva)", padding=8)
        quick.pack(fill="x", pady=(0, 8))
        self.var_q_min = tk.IntVar(value=10)
        self.var_q_text = tk.StringVar(value="Revisar pendiente importante")
        self.var_q_tone = tk.StringVar(value="amable")
        ttk.Label(quick, text="En (min):").pack(side="left")
        ttk.Spinbox(quick, from_=1, to=360, textvariable=self.var_q_min, width=5).pack(side="left", padx=6)
        ttk.Label(quick, text="Recordar:").pack(side="left")
        ttk.Entry(quick, textvariable=self.var_q_text, width=32).pack(side="left", padx=6, fill="x", expand=True)
        ttk.Combobox(quick, textvariable=self.var_q_tone, values=["amable", "urgente"], state="readonly", width=9).pack(side="left", padx=4)
        ttk.Button(quick, text="▶ Avisarme", command=self._add_quick_reminder).pack(side="left", padx=4)

        # Tabla de recordatorios programados
        self.rem_tree = ttk.Treeview(tab, columns=("hora", "titulo", "tono", "dias", "estado"), show="headings", height=6)
        for col, title, w in [("hora", "Hora", 65), ("titulo", "Título", 185), ("tono", "Tono", 85), ("dias", "Días", 185), ("estado", "Estado", 75)]:
            self.rem_tree.heading(col, text=title)
            self.rem_tree.column(col, width=w, anchor="center" if col != "titulo" else "w")
        self.rem_tree.pack(fill="x", pady=(0, 6))

        act_row = ttk.Frame(tab)
        act_row.pack(fill="x", pady=(0, 8))
        ttk.Button(act_row, text="Activar / Pausar", command=self._toggle_rem).pack(side="left", padx=(0, 6))
        ttk.Button(act_row, text="Eliminar", command=self._delete_rem).pack(side="left")

        form = ttk.LabelFrame(tab, text="Nuevo recordatorio diario/semanal", padding=8)
        form.pack(fill="both", expand=True)
        r1 = ttk.Frame(form)
        r1.pack(fill="x", pady=2)
        self.var_r_time = tk.StringVar(value="10:00")
        self.var_r_title = tk.StringVar(value="Junta / Llamada")
        self.var_r_tone = tk.StringVar(value="amable")
        ttk.Label(r1, text="Hora (HH:MM):").pack(side="left")
        ttk.Entry(r1, textvariable=self.var_r_time, width=7).pack(side="left", padx=(6, 12))
        ttk.Label(r1, text="Título:").pack(side="left")
        ttk.Entry(r1, textvariable=self.var_r_title, width=26).pack(side="left", padx=(6, 12))
        ttk.Label(r1, text="Tono:").pack(side="left")
        ttk.Combobox(r1, textvariable=self.var_r_tone, values=["amable", "urgente"], state="readonly", width=10).pack(side="left", padx=6)

        r2 = ttk.Frame(form)
        r2.pack(fill="x", pady=2)
        self.var_r_msg = tk.StringVar(value="Hola, te recuerdo que ya es hora de tu pendiente.")
        ttk.Label(r2, text="Mensaje que dice:").pack(side="left")
        ttk.Entry(r2, textvariable=self.var_r_msg).pack(side="left", padx=6, fill="x", expand=True)

        r3 = ttk.Frame(form)
        r3.pack(fill="x", pady=4)
        self.day_vars = {}
        for d in DAYS_OF_WEEK:
            v = tk.BooleanVar(value=True)
            self.day_vars[d] = v
            ttk.Checkbutton(r3, text=d, variable=v).pack(side="left", padx=2)
        ttk.Button(r3, text="+ Guardar recordatorio", command=self._add_rem).pack(side="right")

        self._refresh_reminders()

    def _add_quick_reminder(self) -> None:
        mins = max(1, int(self.var_q_min.get()))
        txt = self.var_q_text.get().strip() or "Tu recordatorio"
        self.scheduler.add_quick_reminder(mins * 60, txt, f"Hola, recuerda: {txt}.", self.var_q_tone.get())
        messagebox.showinfo("Listo", f"{self.config.assistant_name} te avisará en {mins} minuto(s).")

    def _refresh_reminders(self) -> None:
        for item in self.rem_tree.get_children():
            self.rem_tree.delete(item)
        for r in self.config.reminders:
            days = "Todos" if len(r.days) == 7 else ",".join(r.days)
            self.rem_tree.insert("", "end", iid=r.id, values=(r.time, r.title, r.tone, days, "Activo" if r.enabled else "Pausado"))

    def _add_rem(self) -> None:
        parts = self.var_r_time.get().strip().split(":")
        if len(parts) != 2 or not all(p.isdigit() for p in parts):
            messagebox.showerror("Hora inválida", "Usa formato 24h HH:MM (ej. 09:30 o 17:00).")
            return
        hh, mm = int(parts[0]), int(parts[1])
        if not (0 <= hh <= 23 and 0 <= mm <= 59):
            messagebox.showerror("Hora inválida", "La hora debe estar entre 00:00 y 23:59.")
            return
        days = [d for d, v in self.day_vars.items() if v.get()] or list(DAYS_OF_WEEK)
        self.config.reminders.append(
            ReminderItem(
                title=self.var_r_title.get().strip() or "Recordatorio",
                time=f"{hh:02d}:{mm:02d}",
                days=days,
                enabled=True,
                tone=self.var_r_tone.get(),
                message=self.var_r_msg.get().strip() or "Tienes un recordatorio pendiente.",
            )
        )
        self.on_save()
        self._refresh_reminders()

    def _toggle_rem(self) -> None:
        sel = self.rem_tree.selection()
        if not sel:
            return
        for r in self.config.reminders:
            if r.id == sel[0]:
                r.enabled = not r.enabled
        self.on_save()
        self._refresh_reminders()

    def _delete_rem(self) -> None:
        sel = self.rem_tree.selection()
        if not sel:
            return
        self.config.reminders = [r for r in self.config.reminders if r.id != sel[0]]
        self.on_save()
        self._refresh_reminders()

    # ---------------- Pestaña 4: Apariencia y Windows ----------------
    def _build_appearance_tab(self, nb: ttk.Notebook) -> None:
        tab = ttk.Frame(nb, padding=12)
        nb.add(tab, text="✨ Apariencia, Voz y Windows")

        self.var_aname = tk.StringVar(value=self.config.assistant_name)
        self.var_uname = tk.StringVar(value=self.config.user_name)
        self.var_avatar = tk.StringVar(value=self.config.avatar_mode)
        self.var_style = tk.StringVar(value=self.config.style)
        self.var_move = tk.StringVar(value=self.config.movement_mode)
        self.var_speed = tk.IntVar(value=self.config.speed)
        self.var_scale = tk.DoubleVar(value=self.config.scale)
        self.var_topmost = tk.BooleanVar(value=self.config.always_on_top)
        self.var_voice = tk.BooleanVar(value=self.config.voice_enabled)
        self.var_vspeed = tk.StringVar(value=self.config.voice_speed)
        self.var_well = tk.BooleanVar(value=self.config.wellness_enabled)
        self.var_wint = tk.IntVar(value=self.config.wellness_interval_minutes)
        self.var_autostart = tk.BooleanVar(value=self.config.start_with_windows)

        f = ttk.Frame(tab)
        f.pack(fill="both", expand=True)

        ttk.Label(f, text="Nombre de la asistente:").grid(row=0, column=0, sticky="w", pady=4)
        ttk.Entry(f, textvariable=self.var_aname, width=22).grid(row=0, column=1, sticky="w", padx=10)

        ttk.Label(f, text="Tu nombre (para saludarte):").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Entry(f, textvariable=self.var_uname, width=22).grid(row=1, column=1, sticky="w", padx=10)

        ttk.Label(f, text="Avatar:").grid(row=2, column=0, sticky="w", pady=4)
        ttk.Combobox(f, textvariable=self.var_avatar, values=["pixar_3d", "vector"], state="readonly", width=20).grid(row=2, column=1, sticky="w", padx=10)

        ttk.Label(f, text="Estilo (modo vector):").grid(row=3, column=0, sticky="w", pady=4)
        ttk.Combobox(f, textvariable=self.var_style, values=list(STYLES.keys()), state="readonly", width=20).grid(row=3, column=1, sticky="w", padx=10)

        ttk.Label(f, text="Movimiento en escritorio:").grid(row=4, column=0, sticky="w", pady=4)
        ttk.Combobox(f, textvariable=self.var_move, values=["caminar", "flotar", "bordes", "quieto"], state="readonly", width=20).grid(row=4, column=1, sticky="w", padx=10)

        ttk.Label(f, text="Velocidad (1-10):").grid(row=5, column=0, sticky="w", pady=4)
        ttk.Scale(f, from_=1, to=10, variable=self.var_speed, length=180).grid(row=5, column=1, sticky="w", padx=10)

        ttk.Label(f, text="Tamaño (0.75x - 1.5x):").grid(row=6, column=0, sticky="w", pady=4)
        ttk.Scale(f, from_=0.75, to=1.5, variable=self.var_scale, length=180).grid(row=6, column=1, sticky="w", padx=10)

        ttk.Checkbutton(f, text="Mantener siempre visible encima de tus ventanas", variable=self.var_topmost).grid(row=7, column=0, columnspan=2, sticky="w", pady=3)
        ttk.Checkbutton(f, text="Activar voz femenina en español para leer correos y avisos", variable=self.var_voice).grid(row=8, column=0, columnspan=2, sticky="w", pady=3)

        ttk.Label(f, text="Velocidad de voz:").grid(row=9, column=0, sticky="w", pady=4)
        ttk.Combobox(f, textvariable=self.var_vspeed, values=["lento", "normal", "rapido"], state="readonly", width=15).grid(row=9, column=1, sticky="w", padx=10)

        ttk.Checkbutton(f, text="Recordatorios saludables (agua / pausas) cada (min):", variable=self.var_well).grid(row=10, column=0, sticky="w", pady=4)
        ttk.Spinbox(f, from_=15, to=240, textvariable=self.var_wint, width=7).grid(row=10, column=1, sticky="w", padx=10)

        ttk.Checkbutton(f, text="Iniciar automáticamente al encender Windows", variable=self.var_autostart).grid(row=11, column=0, columnspan=2, sticky="w", pady=6)

    def _apply_form_to_config(self) -> None:
        self.config.email.enabled = bool(self.var_mail_en.get())
        self.config.email.imap_host = self.var_mail_host.get().strip()
        try:
            self.config.email.imap_port = int(self.var_mail_port.get())
        except Exception:
            self.config.email.imap_port = 993
        self.config.email.email_address = self.var_mail_addr.get().strip()
        self.config.email.app_password = self.var_mail_pass.get().strip()
        self.config.email.check_interval_minutes = max(1, int(self.var_mail_int.get()))
        self.config.email.auto_read_new = bool(self.var_mail_auto.get())

        self.config.assistant_name = self.var_aname.get().strip() or "Aura"
        self.config.user_name = self.var_uname.get().strip()
        self.config.avatar_mode = self.var_avatar.get()
        self.config.style = self.var_style.get()
        self.config.movement_mode = self.var_move.get()
        self.config.speed = int(round(self.var_speed.get()))
        self.config.scale = round(float(self.var_scale.get()), 2)
        self.config.always_on_top = bool(self.var_topmost.get())
        self.config.voice_enabled = bool(self.var_voice.get())
        self.config.voice_speed = self.var_vspeed.get()
        self.config.wellness_enabled = bool(self.var_well.get())
        self.config.wellness_interval_minutes = max(5, int(self.var_wint.get()))
        self.config.start_with_windows = bool(self.var_autostart.get())

    def _save_and_close(self) -> None:
        self._apply_form_to_config()
        self.on_save()
        if self.win:
            self.win.destroy()
            self.win = None
