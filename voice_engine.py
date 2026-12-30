"""Motor de tonos elegantes y voz femenina en español multiplataforma."""

from __future__ import annotations

import math
import platform
import shutil
import struct
import subprocess
import tempfile
import threading
import time
import wave
from pathlib import Path
from typing import Callable, List, Optional

SAMPLE_RATE = 22050


def synthesize_chime_wav(path: Path, tone: str = "amable") -> Path:
    """Genera un timbre agradable (notificación amable, correo nuevo o alerta urgente)."""
    if tone == "urgente":
        notes = [(880.0, 0.14), (1174.66, 0.14), (880.0, 0.14), (1318.51, 0.24)]
        vol = 0.85
    elif tone == "mail":
        notes = [(587.33, 0.16), (880.0, 0.18), (1174.66, 0.30)]
        vol = 0.72
    else:
        notes = [(523.25, 0.18), (659.25, 0.18), (783.99, 0.32)]
        vol = 0.68

    samples: List[int] = []
    for freq, dur in notes:
        n = int(SAMPLE_RATE * dur)
        for i in range(n):
            t = i / SAMPLE_RATE
            attack = min(1.0, i / max(1, int(SAMPLE_RATE * 0.02)))
            release = min(1.0, (n - i) / max(1, int(SAMPLE_RATE * 0.09)))
            env = attack * release
            val = (
                0.70 * math.sin(2.0 * math.pi * freq * t)
                + 0.22 * math.sin(2.0 * math.pi * 2.0 * freq * t)
                + 0.08 * math.sin(2.0 * math.pi * 3.0 * freq * t)
            ) * env * vol
            samples.append(int(max(-1.0, min(1.0, val)) * 32767))

    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    return path


class FemaleVoiceEngine:
    """Reproduce tonos suaves y voz femenina en español sin bloquear la interfaz."""

    def __init__(self) -> None:
        self._cache_dir = Path(tempfile.gettempdir()) / "asistente_animada_pc_audio"
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        self._stop_event = threading.Event()
        self._procs: List[subprocess.Popen] = []
        self._lock = threading.Lock()
        self.is_speaking: bool = False

    def stop(self) -> None:
        self._stop_event.set()
        self.is_speaking = False
        with self._lock:
            for p in self._procs:
                try:
                    p.terminate()
                except Exception:
                    pass
            self._procs.clear()
        if platform.system() == "Windows":
            try:
                import winsound

                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass

    def speak(
        self,
        text: str,
        tone: str = "amable",
        voice_enabled: bool = True,
        voice_speed: str = "normal",
        play_chime: bool = True,
        on_finished: Optional[Callable[[], None]] = None,
    ) -> None:
        self.stop()
        self._stop_event.clear()
        wav = self._cache_dir / f"chime_{tone}.wav"
        if play_chime and not wav.exists():
            synthesize_chime_wav(wav, tone=tone)

        def _worker() -> None:
            self.is_speaking = True
            try:
                if play_chime and not self._stop_event.is_set():
                    self._play_wav(wav)
                if voice_enabled and text.strip() and not self._stop_event.is_set():
                    self._speak_spanish_female(text, tone=tone, speed=voice_speed)
            finally:
                self.is_speaking = False
                if on_finished:
                    try:
                        on_finished()
                    except Exception:
                        pass

        threading.Thread(target=_worker, daemon=True).start()

    def _run_cmd(self, cmd: List[str]) -> None:
        try:
            flags = 0x08000000 if platform.system() == "Windows" else 0
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags)
            with self._lock:
                self._procs.append(proc)
            while proc.poll() is None:
                if self._stop_event.is_set():
                    proc.terminate()
                    break
                time.sleep(0.05)
            with self._lock:
                if proc in self._procs:
                    self._procs.remove(proc)
        except Exception:
            pass

    def _play_wav(self, wav_path: Path) -> None:
        sys_name = platform.system()
        if sys_name == "Windows":
            try:
                import winsound

                winsound.PlaySound(str(wav_path), winsound.SND_FILENAME | winsound.SND_ASYNC)
                with wave.open(str(wav_path), "rb") as wf:
                    dur = wf.getnframes() / float(wf.getframerate() or SAMPLE_RATE)
                for _ in range(max(1, int(dur * 20))):
                    if self._stop_event.is_set():
                        winsound.PlaySound(None, winsound.SND_PURGE)
                        return
                    time.sleep(0.05)
                return
            except Exception:
                pass
        elif sys_name == "Darwin" and shutil.which("afplay"):
            self._run_cmd(["afplay", str(wav_path)])
        else:
            for player in ("paplay", "aplay"):
                if shutil.which(player):
                    self._run_cmd([player, str(wav_path)])
                    return

    def _speak_spanish_female(self, text: str, tone: str, speed: str) -> None:
        clean = text.replace("'", " ").replace('"', " ").replace("\n", " ").strip()
        if not clean:
            return
        sys_name = platform.system()
        if sys_name == "Windows":
            # Selecciona preferentemente voz femenina en español (Sabina, Helena, Laura, Paloma)
            rate_map = {"lento": -2, "normal": 0, "rapido": 2}
            rate = rate_map.get(speed, 0) + (1 if tone == "urgente" else 0)
            ps = (
                "Add-Type -AssemblyName System.Speech; "
                "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                "$voices = $s.GetInstalledVoices() | Where-Object { $_.Enabled }; "
                "$fem = $voices | Where-Object { $_.VoiceInfo.Culture.Name -like 'es*' -and $_.VoiceInfo.Gender -eq 'Female' } | Select-Object -First 1; "
                "if (-not $fem) { $fem = $voices | Where-Object { $_.VoiceInfo.Culture.Name -like 'es*' } | Select-Object -First 1 }; "
                "if ($fem) { $s.SelectVoice($fem.VoiceInfo.Name) }; "
                f"$s.Rate = {rate}; $s.Volume = 95; "
                f"$s.Speak('{clean}');"
            )
            self._run_cmd(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps])
            return

        if sys_name == "Darwin" and shutil.which("say"):
            self._run_cmd(["say", "-v", "Paulina", clean])
            return

        if shutil.which("espeak-ng") or shutil.which("espeak"):
            exe = "espeak-ng" if shutil.which("espeak-ng") else "espeak"
            self._run_cmd([exe, "-v", "es+f3", "-p", "68", "-s", "155", clean])
            return

        if shutil.which("spd-say"):
            self._run_cmd(["spd-say", "-l", "es", "-t", "female1", "-w", clean])
