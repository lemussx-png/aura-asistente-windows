"""Motor de movimiento suave sobre el escritorio para la asistente animada."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Tuple


@dataclass
class AssistantMotionState:
    x: float
    y: float
    vx: float = 0.0
    vy: float = 0.0
    target_x: float = 0.0
    target_y: float = 0.0
    facing: int = 1
    pause_timer: float = 0.0
    anim_phase: float = 0.0
    hair_sway: float = 0.0
    blink_timer: float = 2.8
    is_blinking: bool = False
    patrol_edge: int = 0
    is_dragging: bool = False
    mood: str = "idle"  # "idle" | "speaking" | "mail" | "urgent" | "happy"


class AssistantWalker:
    """Controla cómo camina, flota o patrulla la asistente por el escritorio."""

    def __init__(
        self,
        screen_width: int,
        screen_height: int,
        widget_width: int,
        widget_height: int,
        margin: int = 12,
        taskbar_margin: int = 56,
        rng: random.Random | None = None,
    ) -> None:
        self.screen_width = max(320, screen_width)
        self.screen_height = max(240, screen_height)
        self.widget_width = widget_width
        self.widget_height = widget_height
        self.margin = margin
        self.taskbar_margin = taskbar_margin
        self.rng = rng or random.Random()

        sx = max(margin, (self.screen_width - widget_width) * 0.78)
        sy = max(margin, (self.screen_height - widget_height - taskbar_margin) * 0.68)
        self.state = AssistantMotionState(x=sx, y=sy, target_x=sx, target_y=sy)
        self._pick_waypoint()

    @property
    def bounds(self) -> Tuple[float, float, float, float]:
        min_x = float(self.margin)
        min_y = float(self.margin)
        max_x = max(min_x, float(self.screen_width - self.widget_width - self.margin))
        max_y = max(min_y, float(self.screen_height - self.widget_height - self.taskbar_margin))
        return min_x, min_y, max_x, max_y

    def update_widget_size(self, width: int, height: int) -> None:
        self.widget_width = width
        self.widget_height = height
        self._clamp()

    def _clamp(self) -> None:
        min_x, min_y, max_x, max_y = self.bounds
        self.state.x = min(max(self.state.x, min_x), max_x)
        self.state.y = min(max(self.state.y, min_y), max_y)

    def _pick_waypoint(self) -> None:
        min_x, min_y, max_x, max_y = self.bounds
        self.state.target_x = self.rng.uniform(min_x, max_x)
        self.state.target_y = self.rng.uniform(min_y, max_y)

    def start_drag(self) -> None:
        self.state.is_dragging = True
        self.state.vx = 0.0
        self.state.vy = 0.0

    def drag_to(self, x: float, y: float) -> None:
        self.state.x = x
        self.state.y = y
        self._clamp()
        self.state.target_x = self.state.x
        self.state.target_y = self.state.y

    def end_drag(self) -> None:
        self.state.is_dragging = False
        self.state.pause_timer = 1.0
        self._pick_waypoint()

    def set_mood(self, mood: str) -> None:
        self.state.mood = mood

    def step(self, dt: float, movement_mode: str, speed_level: int) -> AssistantMotionState:
        dt = max(0.001, min(dt, 0.1))
        px_per_sec = 32.0 + max(1, min(10, speed_level)) * 18.0
        s = self.state

        s.anim_phase += dt * (11.0 if s.mood == "urgent" else 5.0 + speed_level * 0.45)

        # Parpadeo suave
        s.blink_timer -= dt
        if s.is_blinking and s.blink_timer <= 0:
            s.is_blinking = False
            s.blink_timer = self.rng.uniform(2.5, 5.5)
        elif not s.is_blinking and s.blink_timer <= 0:
            s.is_blinking = True
            s.blink_timer = 0.13

        # Movimiento natural del cabello con inercia
        target_sway = -s.vx * 0.07 + math.sin(s.anim_phase * 0.7) * 3.2
        s.hair_sway += (target_sway - s.hair_sway) * min(1.0, dt * 8.0)

        if s.is_dragging:
            return s

        # Al hablar, leer correo o dar alerta se detiene elegante frente al usuario
        if s.mood in ("speaking", "mail", "urgent"):
            s.vx = 0.0
            s.vy = 0.0
            return s

        min_x, min_y, max_x, max_y = self.bounds

        if movement_mode == "quieto":
            s.vx = 0.0
            s.vy = 0.0
            return s

        if movement_mode == "flotar":
            if math.hypot(s.vx, s.vy) < 1.0:
                ang = self.rng.choice([0.55, 2.55, 3.75, 5.65])
                s.vx = math.cos(ang) * px_per_sec * 0.85
                s.vy = math.sin(ang) * px_per_sec * 0.85
            else:
                mag = math.hypot(s.vx, s.vy) or 1.0
                s.vx = (s.vx / mag) * px_per_sec * 0.85
                s.vy = (s.vy / mag) * px_per_sec * 0.85
            s.x += s.vx * dt
            s.y += s.vy * dt
            if s.x <= min_x:
                s.x = min_x
                s.vx = abs(s.vx)
            elif s.x >= max_x:
                s.x = max_x
                s.vx = -abs(s.vx)
            if s.y <= min_y:
                s.y = min_y
                s.vy = abs(s.vy)
            elif s.y >= max_y:
                s.y = max_y
                s.vy = -abs(s.vy)
            s.facing = 1 if s.vx >= 0 else -1
            return s

        if movement_mode == "bordes":
            edge_targets = [(max_x, max_y), (max_x, min_y), (min_x, min_y), (min_x, max_y)]
            tx, ty = edge_targets[s.patrol_edge % 4]
            dx, dy = tx - s.x, ty - s.y
            dist = math.hypot(dx, dy)
            if dist <= max(6.0, px_per_sec * dt):
                s.x, s.y = tx, ty
                s.patrol_edge = (s.patrol_edge + 1) % 4
            else:
                s.vx = (dx / dist) * px_per_sec
                s.vy = (dy / dist) * px_per_sec
                s.x += s.vx * dt
                s.y += s.vy * dt
                if abs(s.vx) > 2:
                    s.facing = 1 if s.vx > 0 else -1
            self._clamp()
            return s

        # Modo caminar tranquilo por todo el escritorio
        if s.pause_timer > 0:
            s.pause_timer -= dt
            s.vx = 0.0
            s.vy = 0.0
            return s

        dx = s.target_x - s.x
        dy = s.target_y - s.y
        dist = math.hypot(dx, dy)
        if dist <= max(8.0, px_per_sec * dt):
            s.x, s.y = s.target_x, s.target_y
            s.vx = 0.0
            s.vy = 0.0
            s.pause_timer = self.rng.uniform(2.0, 4.5)
            self._pick_waypoint()
        else:
            s.vx = (dx / dist) * px_per_sec
            s.vy = (dy / dist) * px_per_sec
            s.x += s.vx * dt
            s.y += s.vy * dt
            if abs(s.vx) > 2:
                s.facing = 1 if s.vx > 0 else -1

        self._clamp()
        return s
