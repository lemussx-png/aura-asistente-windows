"""Programador de recordatorios, cuentas regresivas, pausas saludables y snooze."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from config import AssistantConfig, DAYS_OF_WEEK

WELLNESS_TIPS = [
    "Recuerda tomar un vaso de agua y relajar los hombros.",
    "Llevas un rato frente a la pantalla, descansa la vista mirando a lo lejos 20 segundos.",
    "Es buen momento para estirarte un poco y respirar profundo.",
    "No olvides revisar tu postura y cuidar tu espalda.",
]


@dataclass
class QuickReminder:
    id: str
    title: str
    trigger_at: datetime
    tone: str = "amable"  # "amable" | "urgente"
    message: str = "¡Hola! Aquí tienes tu recordatorio."


@dataclass
class NotificationEvent:
    source_id: str
    title: str
    tone: str  # "amable" | "urgente" | "mail"
    message: str
    snooze_minutes: int = 10


class AssistantScheduler:
    """Gestiona recordatorios por hora, temporizadores rápidos, pausas y pospuestos."""

    def __init__(self) -> None:
        self._last_triggered: Dict[str, str] = {}
        self.quick_reminders: List[QuickReminder] = []
        self.snoozed: List[QuickReminder] = []
        self._next_wellness_at: Optional[datetime] = None
        self._wellness_index: int = 0

    def add_quick_reminder(
        self,
        seconds: int,
        title: str,
        message: str = "",
        tone: str = "amable",
        now: Optional[datetime] = None,
    ) -> QuickReminder:
        now = now or datetime.now()
        clean_title = title.strip() or "Recordatorio"
        clean_msg = message.strip() or f"Oye, no olvides: {clean_title}."
        item = QuickReminder(
            id=f"qr_{uuid.uuid4().hex[:6]}",
            title=clean_title,
            trigger_at=now + timedelta(seconds=max(1, int(seconds))),
            tone=tone,
            message=clean_msg,
        )
        self.quick_reminders.append(item)
        return item

    def schedule_snooze(
        self,
        event: NotificationEvent,
        minutes: Optional[int] = None,
        now: Optional[datetime] = None,
    ) -> QuickReminder:
        now = now or datetime.now()
        delay = max(1, minutes if minutes is not None else event.snooze_minutes)
        item = QuickReminder(
            id=f"snz_{uuid.uuid4().hex[:6]}",
            title=f"{event.title} (Pospuesto)",
            trigger_at=now + timedelta(minutes=delay),
            tone=event.tone,
            message=event.message,
        )
        self.snoozed.append(item)
        return item

    def reset_wellness(self, config: AssistantConfig, now: Optional[datetime] = None) -> None:
        now = now or datetime.now()
        if config.wellness_enabled:
            self._next_wellness_at = now + timedelta(minutes=max(5, int(config.wellness_interval_minutes)))
        else:
            self._next_wellness_at = None

    def check(self, config: AssistantConfig, now: Optional[datetime] = None) -> List[NotificationEvent]:
        now = now or datetime.now()
        events: List[NotificationEvent] = []
        minute_key = now.strftime("%Y-%m-%d %H:%M")
        hhmm = now.strftime("%H:%M")
        today = DAYS_OF_WEEK[now.weekday()]

        # 1. Recordatorios programados
        for rem in config.reminders:
            if not rem.enabled or rem.time != hhmm:
                continue
            if rem.days and today not in rem.days:
                continue
            if self._last_triggered.get(rem.id) == minute_key:
                continue
            self._last_triggered[rem.id] = minute_key
            events.append(
                NotificationEvent(
                    source_id=rem.id,
                    title=rem.title,
                    tone=rem.tone,
                    message=rem.message,
                    snooze_minutes=rem.snooze_minutes,
                )
            )

        # 2. Recordatorios rápidos
        pending_quick: List[QuickReminder] = []
        for qr in self.quick_reminders:
            if now >= qr.trigger_at:
                events.append(
                    NotificationEvent(
                        source_id=qr.id,
                        title=qr.title,
                        tone=qr.tone,
                        message=qr.message,
                    )
                )
            else:
                pending_quick.append(qr)
        self.quick_reminders = pending_quick

        # 3. Pospuestos
        pending_snz: List[QuickReminder] = []
        for snz in self.snoozed:
            if now >= snz.trigger_at:
                events.append(
                    NotificationEvent(
                        source_id=snz.id,
                        title=snz.title,
                        tone=snz.tone,
                        message=snz.message,
                    )
                )
            else:
                pending_snz.append(snz)
        self.snoozed = pending_snz

        # 4. Pausa saludable / bienestar
        if config.wellness_enabled:
            if self._next_wellness_at is None:
                self.reset_wellness(config, now)
            elif now >= self._next_wellness_at:
                tip = WELLNESS_TIPS[self._wellness_index % len(WELLNESS_TIPS)]
                self._wellness_index += 1
                self.reset_wellness(config, now)
                events.append(
                    NotificationEvent(
                        source_id=f"well_{minute_key}",
                        title="Pausa saludable",
                        tone="amable",
                        message=tip,
                        snooze_minutes=15,
                    )
                )
        else:
            self._next_wellness_at = None

        return events


def build_daily_briefing(config: AssistantConfig, unread_count: int = 0, now: Optional[datetime] = None) -> str:
    """Genera un saludo natural y resumen de pendientes y correos."""
    now = now or datetime.now()
    hour = now.hour
    saludo = "Buenos días" if hour < 12 else "Buenas tardes" if hour < 19 else "Buenas noches"
    name = f", {config.user_name.strip()}" if config.user_name.strip() else ""
    pending_notes = [n.text for n in config.notes if not n.done and n.text.strip()]
    active_rems = [r for r in config.reminders if r.enabled]

    parts = [f"¡{saludo}{name}! Son las {now.strftime('%H:%M')}."]
    if unread_count > 0:
        parts.append(f"Tienes {unread_count} correo{'s' if unread_count != 1 else ''} sin leer.")
    if pending_notes:
        parts.append(
            f"Tienes {len(pending_notes)} pendiente{'s' if len(pending_notes) != 1 else ''}: "
            + "; ".join(pending_notes[:3])
            + "."
        )
    else:
        parts.append("No tienes notas pendientes por ahora.")
    if active_rems:
        parts.append(f"Y hay {len(active_rems)} recordatorio{'s' if len(active_rems) != 1 else ''} programado{'s' if len(active_rems) != 1 else ''}.")
    return " ".join(parts)
