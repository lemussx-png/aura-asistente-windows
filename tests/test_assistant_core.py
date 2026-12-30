"""Pruebas unitarias para Aura — Asistente Animada de Escritorio."""

from __future__ import annotations

import email
import random
import sys
import tempfile
import unittest
import wave
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import AssistantConfig, NoteItem, ReminderItem, load_config, save_config
from mail_reader import MailSummary, clean_email_sender, extract_plain_snippet, format_mail_for_speech
from movement import AssistantWalker
from scheduler import AssistantScheduler, build_daily_briefing
from voice_engine import synthesize_chime_wav
from windows_integration import SingleInstanceGuard, resource_path


class TestAssistantConfig(unittest.TestCase):
    def test_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "cfg.json"
            cfg = AssistantConfig(
                assistant_name="Aura",
                user_name="Carlos",
                style="cyber",
                notes=[NoteItem(id="n1", text="Enviar propuesta", done=False)],
                reminders=[ReminderItem(id="r1", title="Junta", time="11:00", days=["Lun"])],
            )
            save_config(cfg, p)
            loaded = load_config(p)
            self.assertEqual(loaded.user_name, "Carlos")
            self.assertEqual(loaded.style, "cyber")
            self.assertEqual(loaded.notes[0].text, "Enviar propuesta")
            self.assertEqual(loaded.reminders[0].title, "Junta")


class TestMailReader(unittest.TestCase):
    def test_clean_sender_snippet_and_speech(self) -> None:
        raw_msg = (
            "From: =?utf-8?B?TWFyw61hIEzDs3Bleg==?= <maria@example.com>\r\n"
            "Subject: Confirmación de cita\r\n"
            "Content-Type: text/plain; charset=utf-8\r\n\r\n"
            "Hola, te confirmo nuestra reunión mañana a las 10 AM. Visita https://ejemplo.com"
        )
        msg = email.message_from_bytes(raw_msg.encode("utf-8"))
        sender = clean_email_sender(msg.get("From", ""))
        self.assertEqual(sender, "María López")
        snippet = extract_plain_snippet(msg)
        self.assertIn("reunión mañana", snippet)
        self.assertNotIn("https://", snippet)

        summary = MailSummary(uid="1", sender=sender, subject="Confirmación de cita", snippet=snippet)
        speech = format_mail_for_speech(summary)
        self.assertIn("Correo de María López", speech)
        self.assertIn("Confirmación de cita", speech)


class TestAssistantMovementAndScheduler(unittest.TestCase):
    def test_walker_bounds(self) -> None:
        w = AssistantWalker(1920, 1080, 240, 310, rng=random.Random(7))
        min_x, min_y, max_x, max_y = w.bounds
        for mode in ("caminar", "flotar", "bordes", "quieto"):
            for _ in range(80):
                s = w.step(0.05, mode, 6)
                self.assertGreaterEqual(s.x, min_x - 1e-6)
                self.assertLessEqual(s.x, max_x + 1e-6)
                self.assertGreaterEqual(s.y, min_y - 1e-6)
                self.assertLessEqual(s.y, max_y + 1e-6)

    def test_reminders_wellness_and_briefing(self) -> None:
        sched = AssistantScheduler()
        cfg = AssistantConfig(
            user_name="Alex",
            wellness_enabled=True,
            wellness_interval_minutes=30,
            reminders=[ReminderItem(id="r1", title="Llamada", time="14:00", days=["Lun"], enabled=True)],
            notes=[NoteItem(id="n1", text="Pagar internet", done=False)],
        )
        t0 = datetime(2026, 12, 28, 13, 30, 0)
        sched.reset_wellness(cfg, now=t0)
        events = sched.check(cfg, now=datetime(2026, 12, 28, 14, 0, 5))
        # Dispara recordatorio de las 14:00 + pausa saludable a los 30 min
        self.assertEqual(len(events), 2)

        briefing = build_daily_briefing(cfg, unread_count=2, now=t0)
        self.assertIn("Alex", briefing)
        self.assertIn("2 correos", briefing)
        self.assertIn("Pagar internet", briefing)


class TestVoiceAndWindows(unittest.TestCase):
    def test_chimes_and_windows_assets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for tone in ("amable", "mail", "urgente"):
                wav = synthesize_chime_wav(Path(tmp) / f"{tone}.wav", tone=tone)
                self.assertTrue(wav.exists())
                with wave.open(str(wav), "rb") as wf:
                    self.assertGreater(wf.getnframes(), 8000)

        self.assertTrue(resource_path("assets/asistente_aura.ico").is_file())
        self.assertTrue(resource_path("assets/asistente_aura.png").is_file())
        for folder in ("assets/sprites", "assets/sprites_tk"):
            for name in ("idle", "blink", "speaking", "mail", "walk_right", "walk_left"):
                self.assertTrue(resource_path(f"{folder}/aura_{name}.png").is_file())

        g1 = SingleInstanceGuard(name=f"AuraTest_{random.randint(1000, 99999)}")
        g2 = SingleInstanceGuard(name=g1.name)
        self.assertTrue(g1.acquire())
        self.assertFalse(g2.acquire())
        g1.release()


if __name__ == "__main__":
    unittest.main()
