"""Widget flotante de la mujer animada (Aura) que camina/flota sobre todo el escritorio."""

from __future__ import annotations

import math
import platform
import threading
import time
import tkinter as tk
from datetime import datetime
from typing import Callable, List, Optional, Tuple

from config import AssistantConfig, STYLES
from mail_reader import MailChecker, MailSummary, format_mail_for_speech
from movement import AssistantWalker
from scheduler import AssistantScheduler, NotificationEvent, build_daily_briefing
from voice_engine import FemaleVoiceEngine
from windows_integration import is_windows, resource_path

TRANSPARENT_KEY = "#010203"
SPRITE_NAMES = ("idle", "blink", "speaking", "mail", "walk_right", "walk_left")


class AnimatedAssistantWidget:
    """Personaje femenino animado (3D Pixar o vector) flotante que notifica, recuerda y lee correos."""

    def __init__(
        self,
        root: tk.Tk,
        config: AssistantConfig,
        scheduler: AssistantScheduler,
        mail_checker: MailChecker,
        voice_engine: FemaleVoiceEngine,
        on_open_panel: Callable[[], None],
        on_config_changed: Callable[[], None],
        on_mails_updated: Optional[Callable[[List[MailSummary], str], None]] = None,
    ) -> None:
        self.root = root
        self.config = config
        self.scheduler = scheduler
        self.mail_checker = mail_checker
        self.voice_engine = voice_engine
        self.on_open_panel = on_open_panel
        self.on_config_changed = on_config_changed
        self.on_mails_updated = on_mails_updated

        self.active_event: Optional[NotificationEvent] = None
        self.unread_count: int = 0
        self.bubble_text: str = ""
        self.bubble_until: float = 0.0
        self.particles: List[dict] = []
        self._sprites: dict[str, tk.PhotoImage] = {}
        self._loaded_scale: float = -1.0

        self._drag_ox = 0
        self._drag_oy = 0
        self._last_frame = time.monotonic()
        self._last_mail_poll = 0.0
        self._checking_mail = False

        self._configure_window()
        self.base_w = 240
        self.base_h = 365
        w, h = self._scaled_size()

        self.walker = AssistantWalker(
            self.root.winfo_screenwidth(),
            self.root.winfo_screenheight(),
            w,
            h,
        )

        self.canvas = tk.Canvas(
            self.root,
            width=w,
            height=h,
            bg=self._bg_color,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.canvas.pack(fill="both", expand=True)

        # Barra de acciones rápidas bajo la asistente cuando notifica
        self.action_bar = tk.Frame(self.root, bg=self._bg_color)
        self.btn_ok = tk.Button(
            self.action_bar,
            text="Entendido",
            command=self.dismiss_notification,
            bg="#0F766E",
            fg="#FFFFFF",
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=9,
            pady=3,
            cursor="hand2",
        )
        self.btn_snooze = tk.Button(
            self.action_bar,
            text="Posponer",
            command=self.snooze_notification,
            bg="#334155",
            fg="#FFFFFF",
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=9,
            pady=3,
            cursor="hand2",
        )
        self.btn_ok.pack(side="left", padx=3)
        self.btn_snooze.pack(side="left", padx=3)

        self._build_menu()
        self._bind_events()
        self.apply_config()

        self._schedule_tick()
        self._schedule_checks()

    def _configure_window(self) -> None:
        self.root.title(f"{self.config.assistant_name} — Asistente de Escritorio")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", self.config.always_on_top)
        sys_name = platform.system()
        if sys_name == "Windows":
            self._bg_color = TRANSPARENT_KEY
            self.root.configure(bg=TRANSPARENT_KEY)
            try:
                self.root.attributes("-transparentcolor", TRANSPARENT_KEY)
            except tk.TclError:
                self._bg_color = "#F8FAFC"
                self.root.configure(bg=self._bg_color)
        elif sys_name == "Darwin":
            self._bg_color = "systemTransparent"
            try:
                self.root.attributes("-transparent", True)
                self.root.configure(bg="systemTransparent")
            except tk.TclError:
                self._bg_color = "#F8FAFC"
                self.root.configure(bg=self._bg_color)
        else:
            self._bg_color = "#0F172A"
            self.root.configure(bg=self._bg_color)
            try:
                self.root.attributes("-alpha", 0.97)
            except tk.TclError:
                pass

    def _scaled_size(self) -> Tuple[int, int]:
        sc = max(0.75, min(1.5, float(self.config.scale)))
        return int(self.base_w * sc), int(self.base_h * sc)

    def _load_pixar_sprites(self, scale: float) -> None:
        """Carga los sprites 3D estilo Pixar (con Pillow si está disponible o PhotoImage nativo)."""
        if abs(scale - self._loaded_scale) < 0.02 and self._sprites:
            return
        folder = "assets/sprites_tk" if is_windows() else "assets/sprites"
        sprites: dict[str, tk.PhotoImage] = {}
        pil_ok = False
        try:
            from PIL import Image, ImageTk  # type: ignore

            pil_ok = True
        except Exception:
            pil_ok = False

        for name in SPRITE_NAMES:
            p = resource_path(f"{folder}/aura_{name}.png")
            if not p.exists():
                p = resource_path(f"assets/sprites/aura_{name}.png")
            if not p.exists():
                continue
            try:
                if pil_ok and abs(scale - 1.0) > 0.03:
                    img = Image.open(p)
                    nw = max(48, int(round(img.width * scale)))
                    nh = max(64, int(round(img.height * scale)))
                    img = img.resize((nw, nh), Image.Resampling.LANCZOS)
                    if is_windows():
                        # Mantiene borde limpio para chroma-key de Windows
                        px = img.load()
                        for yy in range(nh):
                            for xx in range(nw):
                                r, g, b, a = px[xx, yy]
                                px[xx, yy] = (0, 0, 0, 0) if a < 135 else (r, g, b, 255)
                    sprites[name] = ImageTk.PhotoImage(img)
                else:
                    sprites[name] = tk.PhotoImage(file=str(p))
            except Exception:
                pass

        if sprites:
            self._sprites = sprites
            self._loaded_scale = scale

    def apply_config(self) -> None:
        self.root.attributes("-topmost", bool(self.config.always_on_top))
        w, h = self._scaled_size()
        self._load_pixar_sprites(w / float(self.base_w))
        self.canvas.configure(width=w, height=h)
        self.walker.update_widget_size(w, h)
        extra_h = 34 if self.active_event else 0
        self.root.geometry(f"{w}x{h + extra_h}+{int(self.walker.state.x)}+{int(self.walker.state.y)}")

    def _build_menu(self) -> None:
        self.menu = tk.Menu(self.root, tearoff=0)
        self.menu.add_command(label="✨ Abrir Panel (Correos, Notas y Recordatorios)", command=self.on_open_panel)
        self.menu.add_separator()
        self.menu.add_command(label="☀️ Leer resumen del día", command=self.speak_daily_briefing)
        self.menu.add_command(label="📧 Revisar y leer correos", command=lambda: self.check_mail_async(force_read=True))
        self.menu.add_command(label="📝 Leer mis pendientes", command=self.speak_pending_notes)
        self.menu.add_command(label="🔇 Silenciar voz", command=self.dismiss_notification)
        self.menu.add_separator()

        move_m = tk.Menu(self.menu, tearoff=0)
        for key, label in [
            ("caminar", "Caminar por el escritorio"),
            ("flotar", "Flotar suavemente"),
            ("bordes", "Recorrer bordes"),
            ("quieto", "Quedarse quieta"),
        ]:
            move_m.add_command(label=label, command=lambda m=key: self._set_movement(m))
        self.menu.add_cascade(label="🐾 Movimiento", menu=move_m)

        avatar_m = tk.Menu(self.menu, tearoff=0)
        avatar_m.add_command(label="🌟 Aura 3D estilo Pixar", command=lambda: self._set_avatar_mode("pixar_3d"))
        avatar_m.add_command(label="🎨 Aura Vectorial", command=lambda: self._set_avatar_mode("vector"))
        self.menu.add_cascade(label="👤 Avatar", menu=avatar_m)

        style_m = tk.Menu(self.menu, tearoff=0)
        for key, info in STYLES.items():
            style_m.add_command(label=info["name"], command=lambda k=key: self._set_style(k))
        self.menu.add_cascade(label="👗 Estilo (Vector)", menu=style_m)

        self.menu.add_separator()
        self.menu.add_command(label="Salir", command=self.quit_app)

    def _set_avatar_mode(self, mode: str) -> None:
        self.config.avatar_mode = mode
        self.on_config_changed()
        self.show_bubble("¡Modo 3D Pixar activado! ✨" if mode == "pixar_3d" else "Modo vectorial activado.", 2.4)

    def _set_movement(self, mode: str) -> None:
        self.config.movement_mode = mode
        self.on_config_changed()
        self.show_bubble(f"Modo: {mode}", 2.4)

    def _set_style(self, key: str) -> None:
        self.config.style = key
        self.on_config_changed()
        self.show_bubble(f"Estilo: {STYLES[key]['name']}", 2.4)

    def _bind_events(self) -> None:
        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Double-Button-1>", lambda _e: self.on_open_panel())
        self.canvas.bind("<Button-3>", self._on_right_click)
        self.canvas.bind("<Button-2>", self._on_right_click)

    def _on_press(self, event: tk.Event) -> None:
        self._drag_ox = event.x
        self._drag_oy = event.y
        self.walker.start_drag()

    def _on_drag(self, _event: tk.Event) -> None:
        self.walker.drag_to(
            self.root.winfo_pointerx() - self._drag_ox,
            self.root.winfo_pointery() - self._drag_oy,
        )

    def _on_release(self, _event: tk.Event) -> None:
        self.walker.end_drag()

    def _on_right_click(self, event: tk.Event) -> None:
        try:
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()

    def show_bubble(self, text: str, seconds: float = 4.5) -> None:
        self.bubble_text = text
        self.bubble_until = time.monotonic() + seconds

    def present_notification(self, event: NotificationEvent) -> None:
        """Muestra una notificación amable, de correo o urgente y la lee en voz alta."""
        self.active_event = event
        mood = "mail" if event.tone == "mail" else ("urgent" if event.tone == "urgente" else "speaking")
        self.walker.set_mood(mood)
        self.bubble_text = event.message
        self.bubble_until = time.monotonic() + 300.0
        self.btn_snooze.configure(text=f"Posponer ({event.snooze_minutes}m)")
        self.action_bar.pack(pady=(0, 4))
        self.apply_config()

        def _done() -> None:
            self.root.after(0, self._on_speech_done)

        self.voice_engine.speak(
            text=event.message,
            tone=event.tone,
            voice_enabled=self.config.voice_enabled,
            voice_speed=self.config.voice_speed,
            play_chime=True,
            on_finished=_done,
        )

    def _on_speech_done(self) -> None:
        if self.active_event is None:
            self.walker.set_mood("idle")

    def speak_daily_briefing(self) -> None:
        msg = build_daily_briefing(self.config, unread_count=self.unread_count)
        self.present_notification(
            NotificationEvent(source_id="briefing", title="Resumen del día", tone="amable", message=msg, snooze_minutes=15)
        )

    def speak_pending_notes(self) -> None:
        pending = [n.text.strip() for n in self.config.notes if not n.done and n.text.strip()]
        if not pending:
            msg = "No tienes pendientes registrados en tus notas. ¡Vas al día!"
        else:
            msg = "Tus pendientes por recordar son: " + ". ".join(pending[:5]) + "."
        self.present_notification(
            NotificationEvent(source_id="notes", title="Pendientes", tone="amable", message=msg, snooze_minutes=10)
        )

    def read_single_mail(self, mail: MailSummary) -> None:
        speech = format_mail_for_speech(mail)
        self.present_notification(
            NotificationEvent(source_id=f"mail_{mail.uid}", title=f"Correo de {mail.sender}", tone="mail", message=speech)
        )

    def check_mail_async(self, force_read: bool = False) -> None:
        if self._checking_mail:
            return
        if not self.config.email.email_address.strip() or not self.config.email.app_password.strip():
            if force_read:
                self.show_bubble("Configura tu correo IMAP en el panel (doble clic).", 4.5)
            return

        self._checking_mail = True

        def _job() -> None:
            try:
                mails, err = self.mail_checker.fetch_unread(self.config.email, only_new=not force_read)
                all_unread = self.mail_checker.latest_mails
                self.root.after(0, lambda: self._handle_mail_result(mails, all_unread, err, force_read))
            finally:
                self._checking_mail = False

        threading.Thread(target=_job, daemon=True).start()

    def _handle_mail_result(
        self,
        new_or_selected: List[MailSummary],
        all_unread: List[MailSummary],
        err: str,
        force_read: bool,
    ) -> None:
        self.unread_count = len(all_unread)
        if self.on_mails_updated:
            self.on_mails_updated(all_unread, err)

        if err:
            if force_read:
                self.show_bubble(err, 5.0)
            return

        if not new_or_selected:
            if force_read:
                self.present_notification(
                    NotificationEvent(
                        source_id="mail_empty",
                        title="Correos",
                        tone="mail",
                        message="Revisé tu bandeja y no tienes correos nuevos sin leer.",
                    )
                )
            return

        if force_read or self.config.email.auto_read_new:
            count = len(new_or_selected)
            intro = f"Tienes {count} correo{'s' if count != 1 else ''} sin leer. "
            body = " ".join(format_mail_for_speech(m) for m in new_or_selected[:2])
            self.present_notification(
                NotificationEvent(
                    source_id="mail_batch",
                    title="Nuevos correos",
                    tone="mail",
                    message=intro + body,
                    snooze_minutes=10,
                )
            )

    def dismiss_notification(self) -> None:
        self.voice_engine.stop()
        self.active_event = None
        self.walker.set_mood("idle")
        self.action_bar.pack_forget()
        self.show_bubble("Aquí estoy si necesitas algo más.", 2.2)
        self.apply_config()

    def snooze_notification(self) -> None:
        if not self.active_event:
            return
        ev = self.active_event
        self.voice_engine.stop()
        self.scheduler.schedule_snooze(ev)
        self.active_event = None
        self.walker.set_mood("idle")
        self.action_bar.pack_forget()
        self.show_bubble(f"Te lo recuerdo en {ev.snooze_minutes} min ✨", 3.2)
        self.apply_config()

    def quit_app(self) -> None:
        self.voice_engine.stop()
        self.root.destroy()

    def _schedule_checks(self) -> None:
        events = self.scheduler.check(self.config, datetime.now())
        if events:
            self.present_notification(events[-1])

        if self.config.email.enabled:
            interval = max(60, int(self.config.email.check_interval_minutes) * 60)
            if time.monotonic() - self._last_mail_poll >= interval:
                self._last_mail_poll = time.monotonic()
                self.check_mail_async(force_read=False)

        self.root.after(1000, self._schedule_checks)

    def _schedule_tick(self) -> None:
        now = time.monotonic()
        dt = now - self._last_frame
        self._last_frame = now

        state = self.walker.step(dt, self.config.movement_mode, self.config.speed)
        self._update_particles(dt, state.mood)

        w, h = self._scaled_size()
        extra_h = 34 if self.active_event else 0
        self.root.geometry(f"{w}x{h + extra_h}+{int(state.x)}+{int(state.y)}")
        self._draw_character(w, h)
        self.root.after(33, self._schedule_tick)

    def _update_particles(self, dt: float, mood: str) -> None:
        for p in self.particles:
            p["y"] -= p["vy"] * dt
            p["x"] += math.sin(p["age"] * 4.0) * 14.0 * dt
            p["age"] += dt
        self.particles = [p for p in self.particles if p["age"] < p["life"]]

        if mood in ("speaking", "mail", "urgent") and len(self.particles) < 4:
            if int(time.monotonic() * 10) % 5 == 0:
                char = "✉" if mood == "mail" else ("!" if mood == "urgent" else "✨")
                col = "#0EA5E9" if mood == "mail" else ("#EF4444" if mood == "urgent" else "#F59E0B")
                self.particles.append(
                    {
                        "char": char,
                        "x": 120 + ((len(self.particles) % 2) * 2 - 1) * 44,
                        "y": 110,
                        "vy": 28.0,
                        "age": 0.0,
                        "life": 1.35,
                        "color": col,
                    }
                )

    def _select_pixar_sprite(self, moving: bool, speaking: bool) -> Optional[tk.PhotoImage]:
        s = self.walker.state
        if s.mood == "mail":
            key = "mail"
        elif speaking:
            # Alternancia natural al hablar entre boca abierta/gesto y sonrisa
            key = "speaking" if int(s.anim_phase * 0.9) % 2 == 0 else "idle"
        elif moving:
            key = "walk_right" if s.facing >= 0 else "walk_left"
        elif s.is_blinking:
            key = "blink"
        elif self.unread_count > 0:
            key = "mail"
        else:
            key = "idle"
        return self._sprites.get(key) or self._sprites.get("idle")

    def _draw_overlays(self, w: int, h: int, sc: float, cx: float, pill_y: float) -> None:
        c = self.canvas
        st = STYLES.get(self.config.style, STYLES["ejecutiva"])
        s = self.walker.state

        badge_txt = f"{self.config.assistant_name} · ✉ {self.unread_count}" if self.unread_count > 0 else self.config.assistant_name
        c.create_rectangle(
            cx - 50 * sc, pill_y - 11 * sc, cx + 50 * sc, pill_y + 11 * sc,
            fill="#1E293B", outline="#F43F5E" if self.config.avatar_mode == "pixar_3d" else st["glow"],
            width=max(1, int(1.5 * sc)),
        )
        c.create_text(
            cx, pill_y, text=badge_txt, fill="#FFFFFF",
            font=("Segoe UI", max(8, int(9.5 * sc)), "bold"),
        )

        for p in self.particles:
            c.create_text(
                p["x"] * sc, p["y"] * sc, text=p["char"], fill=p["color"],
                font=("Segoe UI", max(11, int(14 * sc)), "bold"),
            )

        if self.bubble_text and time.monotonic() < self.bubble_until:
            bg = "#FEF2F2" if s.mood == "urgent" else ("#EFF6FF" if s.mood == "mail" else "#FFFFFF")
            border = "#EF4444" if s.mood == "urgent" else ("#0EA5E9" if s.mood == "mail" else "#F43F5E")
            c.create_rectangle(
                8 * sc, 6 * sc, w - 8 * sc, 64 * sc,
                fill=bg, outline=border, width=max(1, int(2 * sc)),
            )
            c.create_polygon(
                cx - 7 * sc, 64 * sc, cx + 7 * sc, 64 * sc, cx, 75 * sc,
                fill=bg, outline=border,
            )
            shown = self.bubble_text if len(self.bubble_text) <= 74 else self.bubble_text[:71] + "..."
            c.create_text(
                cx, 35 * sc, text=shown, width=w - 26 * sc,
                fill="#0F172A",
                font=("Segoe UI", max(8, int(9 * sc)), "bold" if s.mood == "urgent" else "normal"),
                justify="center",
            )

    def _draw_character(self, w: int, h: int) -> None:
        c = self.canvas
        c.delete("all")
        sc = w / float(self.base_w)
        st = STYLES.get(self.config.style, STYLES["ejecutiva"])
        s = self.walker.state
        moving = math.hypot(s.vx, s.vy) > 4.0
        speaking = self.voice_engine.is_speaking or s.mood in ("speaking", "mail", "urgent")
        cx = 120.0 * sc

        # Modo principal: Aura 3D estilo Pixar (sprites PNG transparentes)
        if self.config.avatar_mode == "pixar_3d" and self._sprites:
            sprite = self._select_pixar_sprite(moving, speaking)
            if sprite is not None:
                bob = (
                    math.sin(s.anim_phase * 0.9) * 5.0 * sc
                    if self.config.movement_mode == "flotar"
                    else (-abs(math.sin(s.anim_phase)) * 4.0 * sc if moving else math.sin(s.anim_phase * 0.55) * 2.0 * sc)
                )
                c.create_oval(
                    cx - 38 * sc, 336 * sc, cx + 38 * sc, 347 * sc,
                    fill="#1E293B", outline="",
                )
                c.create_image(cx, 206.0 * sc + bob, image=sprite, anchor="center")
                self._draw_overlays(w, h, sc, cx, pill_y=351.0 * sc)
                return

        bob = (
            math.sin(s.anim_phase * 0.9) * 4.5 * sc
            if self.config.movement_mode == "flotar"
            else (-abs(math.sin(s.anim_phase)) * 3.5 * sc if moving else math.sin(s.anim_phase * 0.5) * 1.6 * sc)
        )
        base_y = 132.0 * sc + bob
        sway = s.hair_sway * sc

        # Sombra suave
        c.create_oval(
            cx - 34 * sc, 296 * sc, cx + 34 * sc, 308 * sc,
            fill="#1E293B", outline="",
        )

        # Cabello trasero largo con movimiento suave
        c.create_polygon(
            cx - 34 * sc, base_y + 10 * sc,
            cx - 46 * sc + sway, base_y + 84 * sc,
            cx - 26 * sc + sway * 1.1, base_y + 114 * sc,
            cx + 26 * sc + sway * 1.1, base_y + 114 * sc,
            cx + 46 * sc + sway, base_y + 84 * sc,
            cx + 34 * sc, base_y + 10 * sc,
            smooth=True,
            fill=st["hair"],
            outline=st["hair"],
        )

        # Piernas esbeltas con caminata elegante
        stride = math.sin(s.anim_phase) * (10.0 if moving else 0.0) * sc
        if s.is_dragging:
            stride = math.sin(s.anim_phase * 2.0) * 11.0 * sc
        for side, ox in ((-1, -10.0), (1, 10.0)):
            lx = cx + ox * sc
            top_y = base_y + 110 * sc
            fx = lx + side * stride * 0.65
            fy = base_y + 162 * sc - (abs(stride) * 0.25 if side == 1 else 0)
            c.create_line(lx, top_y, fx, fy, fill=st["skin"], width=max(4, int(7 * sc)), capstyle="round")
            # Zapatos elegantes
            c.create_oval(
                fx - 7 * sc, fy - 3 * sc, fx + 9 * sc, fy + 6 * sc,
                fill=st["shoes"], outline=st["shoes"],
            )

        # Falda / vestido estilizado
        c.create_polygon(
            cx - 20 * sc, base_y + 84 * sc,
            cx + 20 * sc, base_y + 84 * sc,
            cx + 31 * sc + sway * 0.35, base_y + 124 * sc,
            cx - 31 * sc + sway * 0.35, base_y + 124 * sc,
            fill=st["skirt"], outline=st["outfit"], width=max(1, int(1.5 * sc)),
        )

        # Torso / blazer elegante
        c.create_polygon(
            cx - 22 * sc, base_y + 44 * sc,
            cx + 22 * sc, base_y + 44 * sc,
            cx + 18 * sc, base_y + 86 * sc,
            cx - 18 * sc, base_y + 86 * sc,
            fill=st["outfit"], outline=st["outfit"],
        )
        # Blusa en V y detalle de acento
        c.create_polygon(
            cx - 10 * sc, base_y + 44 * sc,
            cx + 10 * sc, base_y + 44 * sc,
            cx, base_y + 72 * sc,
            fill=st["blouse"], outline="",
        )
        c.create_oval(
            cx - 4 * sc, base_y + 52 * sc, cx + 4 * sc, base_y + 60 * sc,
            fill=st["outfit_accent"], outline="",
        )

        # Brazos expresivos
        arm_motion = math.sin(s.anim_phase * 1.1) * 7.0 * sc
        for side in (-1, 1):
            sx = cx + side * 21 * sc
            sy = base_y + 50 * sc
            if side == 1 and (speaking or s.mood == "mail"):
                # Mano derecha levantada saludando / mostrando sobre de correo
                hx = sx + 18 * sc
                hy = sy - 10 * sc + math.sin(s.anim_phase * 1.6) * 5 * sc
            elif s.is_dragging:
                hx = sx + side * 16 * sc
                hy = sy - 14 * sc
            else:
                hx = sx + side * 11 * sc
                hy = sy + 28 * sc + side * arm_motion * 0.45
            c.create_line(sx, sy, hx, hy, fill=st["outfit"], width=max(3, int(6.5 * sc)), capstyle="round")
            c.create_oval(hx - 4.5 * sc, hy - 4.5 * sc, hx + 4.5 * sc, hy + 4.5 * sc, fill=st["skin"], outline="")

            # Sobre brillante en la mano cuando lee correos
            if side == 1 and (s.mood == "mail" or self.unread_count > 0):
                c.create_rectangle(
                    hx - 4 * sc, hy - 14 * sc, hx + 18 * sc, hy + 1 * sc,
                    fill="#FFFFFF", outline="#0EA5E9", width=max(1, int(1.8 * sc)),
                )
                c.create_line(
                    hx - 4 * sc, hy - 14 * sc, hx + 7 * sc, hy - 5 * sc, hx + 18 * sc, hy - 14 * sc,
                    fill="#0EA5E9", width=max(1, int(1.5 * sc)),
                )

        # Cuello
        c.create_rectangle(
            cx - 6 * sc, base_y + 32 * sc, cx + 6 * sc, base_y + 47 * sc,
            fill=st["skin_shadow"], outline="",
        )

        # Rostro ovalado suave
        head_r = 28.0 * sc
        c.create_oval(
            cx - head_r, base_y - head_r + 8 * sc,
            cx + head_r, base_y + head_r + 8 * sc,
            fill=st["skin"], outline=st["skin_shadow"], width=max(1, int(1.4 * sc)),
        )

        # Rubor delicado en mejillas
        for side in (-1, 1):
            c.create_oval(
                cx + side * 14 * sc - 5 * sc, base_y + 13 * sc,
                cx + side * 14 * sc + 5 * sc, base_y + 19 * sc,
                fill="#FBCFE8", outline="",
            )

        # Ojos expresivos con pestañas y brillo
        eye_y = base_y + 5 * sc
        look = s.facing * 1.5 * sc
        for side in (-1, 1):
            ex = cx + side * 10.5 * sc
            if s.is_blinking:
                c.create_arc(
                    ex - 5.5 * sc, eye_y - 2 * sc, ex + 5.5 * sc, eye_y + 5 * sc,
                    start=190, extent=160, style="arc",
                    outline=st["hair"], width=max(1, int(2.2 * sc)),
                )
            else:
                c.create_oval(ex - 5.2 * sc, eye_y - 5.8 * sc, ex + 5.2 * sc, eye_y + 5.8 * sc, fill="#FFFFFF", outline="")
                c.create_oval(
                    ex + look - 3.8 * sc, eye_y - 4.4 * sc,
                    ex + look + 3.8 * sc, eye_y + 4.4 * sc,
                    fill=st["eyes"], outline="",
                )
                c.create_oval(
                    ex + look - 1.9 * sc, eye_y - 2.2 * sc,
                    ex + look + 1.9 * sc, eye_y + 2.2 * sc,
                    fill="#0F172A", outline="",
                )
                # Brillo ocular (catchlight)
                c.create_oval(
                    ex + look - 2.6 * sc, eye_y - 3.6 * sc,
                    ex + look - 0.6 * sc, eye_y - 1.6 * sc,
                    fill="#FFFFFF", outline="",
                )
                # Pestaña superior
                c.create_arc(
                    ex - 6.2 * sc, eye_y - 6.5 * sc, ex + 6.2 * sc, eye_y + 4 * sc,
                    start=15, extent=150, style="arc",
                    outline=st["hair"], width=max(2, int(2.4 * sc)),
                )
            # Ceja delicada
            brow_lift = -2.0 * sc if s.mood == "urgent" else 0.0
            c.create_line(
                ex - 5 * sc, eye_y - 9.5 * sc + brow_lift,
                ex + 5 * sc, eye_y - 10.5 * sc + brow_lift,
                fill=st["hair"], width=max(1, int(1.6 * sc)), capstyle="round",
            )

        # Boca con lip-sync al hablar/leer correos
        my = base_y + 21 * sc
        if speaking:
            open_h = (2.8 + abs(math.sin(s.anim_phase * 2.4)) * 3.8) * sc
            c.create_oval(
                cx - 5.2 * sc, my - open_h * 0.45,
                cx + 5.2 * sc, my + open_h * 0.75,
                fill="#E11D48", outline="#9F1239", width=max(1, int(1.2 * sc)),
            )
        else:
            c.create_arc(
                cx - 6.5 * sc, my - 4 * sc, cx + 6.5 * sc, my + 4.5 * sc,
                start=200, extent=140, style="arc",
                outline="#BE123C", width=max(1, int(2.0 * sc)),
            )

        # Flequillo y mechones frontales con brillo
        c.create_arc(
            cx - 32 * sc, base_y - 28 * sc, cx + 32 * sc, base_y + 22 * sc,
            start=0, extent=180, fill=st["hair"], outline=st["hair"],
        )
        c.create_polygon(
            cx - 28 * sc, base_y - 6 * sc,
            cx - 12 * sc, base_y - 14 * sc,
            cx + 4 * sc, base_y - 4 * sc,
            cx + 22 * sc, base_y - 14 * sc,
            cx + 30 * sc, base_y - 4 * sc,
            cx + 24 * sc, base_y - 24 * sc,
            cx - 24 * sc, base_y - 24 * sc,
            smooth=True, fill=st["hair"], outline="",
        )
        # Mechones laterales que enmarcan el rostro
        for side in (-1, 1):
            c.create_polygon(
                cx + side * 24 * sc, base_y - 8 * sc,
                cx + side * 32 * sc, base_y + 16 * sc,
                cx + side * 25 * sc + sway * 0.4, base_y + 42 * sc,
                cx + side * 19 * sc, base_y + 18 * sc,
                smooth=True, fill=st["hair"], outline="",
            )
        # Brillo sutil en el cabello
        c.create_arc(
            cx - 18 * sc, base_y - 21 * sc, cx + 18 * sc, base_y - 3 * sc,
            start=25, extent=130, style="arc",
            outline=st["hair_hi"], width=max(2, int(2.6 * sc)),
        )

        self._draw_overlays(w, h, sc, cx, pill_y=320.0 * sc)
