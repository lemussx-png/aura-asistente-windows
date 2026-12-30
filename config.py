"""Configuración persistente de Aura — Asistente Animada de Escritorio."""

from __future__ import annotations

import json
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import List

DEFAULT_CONFIG_DIR = Path.home() / ".asistente_animada_pc"
DEFAULT_CONFIG_PATH = DEFAULT_CONFIG_DIR / "config.json"

DAYS_OF_WEEK = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]

STYLES = {
    "ejecutiva": {
        "name": "Ejecutiva Chic",
        "hair": "#2B1E23",
        "hair_hi": "#5A3F49",
        "skin": "#FCE1D1",
        "skin_shadow": "#EABFA7",
        "eyes": "#2A6F97",
        "outfit": "#1E293B",
        "outfit_accent": "#F43F5E",
        "blouse": "#FFFFFF",
        "skirt": "#334155",
        "shoes": "#1E293B",
        "glow": "#F43F5E",
    },
    "casual": {
        "name": "Casual Moderna",
        "hair": "#6B2D1F",
        "hair_hi": "#A44A34",
        "skin": "#FDE4D4",
        "skin_shadow": "#E8BEA6",
        "eyes": "#2A9D8F",
        "outfit": "#0F766E",
        "outfit_accent": "#F59E0B",
        "blouse": "#FFFBEB",
        "skirt": "#134E4A",
        "shoes": "#78350F",
        "glow": "#14B8A6",
    },
    "cyber": {
        "name": "Cyber Elegante",
        "hair": "#4C3575",
        "hair_hi": "#8E6CEF",
        "skin": "#FCE7DD",
        "skin_shadow": "#E5C1B2",
        "eyes": "#06B6D4",
        "outfit": "#1E1B4B",
        "outfit_accent": "#00F5D4",
        "blouse": "#312E81",
        "skirt": "#0F172A",
        "shoes": "#06B6D4",
        "glow": "#00F5D4",
    },
    "calida": {
        "name": "Cálida Coral",
        "hair": "#5C3A21",
        "hair_hi": "#9C6644",
        "skin": "#F8D8C4",
        "skin_shadow": "#E0B39A",
        "eyes": "#7C3AED",
        "outfit": "#E07A5F",
        "outfit_accent": "#F2CC8F",
        "blouse": "#FFF8F0",
        "skirt": "#3D405B",
        "shoes": "#3D405B",
        "glow": "#E07A5F",
    },
}


@dataclass
class ReminderItem:
    """Recordatorio programado por hora y días."""

    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    title: str = "Recordatorio"
    time: str = "09:00"
    days: List[str] = field(default_factory=lambda: list(DAYS_OF_WEEK))
    enabled: bool = True
    tone: str = "amable"  # "amable" | "urgente"
    message: str = "Hola, recuerda revisar tus pendientes importantes de hoy."
    snooze_minutes: int = 10


@dataclass
class NoteItem:
    """Nota rápida o pendiente personal."""

    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    text: str = ""
    done: bool = False


@dataclass
class EmailSettings:
    """Configuración IMAP para revisar y leer correos electrónicos."""

    enabled: bool = False
    imap_host: str = "imap.gmail.com"
    imap_port: int = 993
    email_address: str = ""
    app_password: str = ""
    folder: str = "INBOX"
    check_interval_minutes: int = 5
    auto_read_new: bool = True
    max_emails_to_read: int = 3


@dataclass
class AssistantConfig:
    """Configuración global de la asistente animada."""

    assistant_name: str = "Aura"
    user_name: str = ""
    movement_mode: str = "caminar"  # "caminar" | "flotar" | "bordes" | "quieto"
    speed: int = 4
    scale: float = 1.0
    always_on_top: bool = True
    avatar_mode: str = "pixar_3d"  # "pixar_3d" | "vector"
    style: str = "ejecutiva"
    voice_enabled: bool = True
    voice_speed: str = "normal"  # "lento" | "normal" | "rapido"
    wellness_enabled: bool = True
    wellness_interval_minutes: int = 60
    start_with_windows: bool = False
    reminders: List[ReminderItem] = field(default_factory=list)
    notes: List[NoteItem] = field(default_factory=list)
    email: EmailSettings = field(default_factory=EmailSettings)

    @classmethod
    def default(cls) -> "AssistantConfig":
        return cls(
            reminders=[
                ReminderItem(
                    id="rem_morning",
                    title="Resumen de la mañana",
                    time="09:00",
                    days=["Lun", "Mar", "Mié", "Jue", "Vie"],
                    enabled=False,
                    tone="amable",
                    message="¡Buenos días! Es buen momento para revisar tus correos y planear el día.",
                ),
                ReminderItem(
                    id="rem_break",
                    title="Pausa y estiramiento",
                    time="16:00",
                    days=["Lun", "Mar", "Mié", "Jue", "Vie"],
                    enabled=False,
                    tone="amable",
                    message="Tómate cinco minutos para descansar la vista y beber agua.",
                ),
            ],
            notes=[
                NoteItem(id="note_1", text="Revisar correos pendientes del día", done=False),
                NoteItem(id="note_2", text="Hacer respaldo de archivos importantes", done=False),
            ],
        )


def save_config(config: AssistantConfig, path: Path = DEFAULT_CONFIG_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(asdict(config), indent=2, ensure_ascii=False), encoding="utf-8")


def load_config(path: Path = DEFAULT_CONFIG_PATH) -> AssistantConfig:
    if not path.exists():
        cfg = AssistantConfig.default()
        save_config(cfg, path)
        return cfg
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        rem_raw = raw.pop("reminders", [])
        notes_raw = raw.pop("notes", [])
        email_raw = raw.pop("email", {})
        reminders = [ReminderItem(**r) for r in rem_raw if isinstance(r, dict)]
        notes = [NoteItem(**n) for n in notes_raw if isinstance(n, dict)]
        email_fields = {f.name for f in EmailSettings.__dataclass_fields__.values()}
        email_cfg = EmailSettings(**{k: v for k, v in email_raw.items() if k in email_fields})
        valid = {f.name for f in AssistantConfig.__dataclass_fields__.values()}
        filtered = {k: v for k, v in raw.items() if k in valid}
        cfg = AssistantConfig(**filtered, reminders=reminders, notes=notes, email=email_cfg)
        if cfg.style not in STYLES:
            cfg.style = "ejecutiva"
        return cfg
    except Exception:
        return AssistantConfig.default()
