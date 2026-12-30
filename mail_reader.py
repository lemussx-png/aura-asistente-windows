"""Lector de correos IMAP (Gmail, Outlook, Yahoo, etc.) para leer mensajes en voz alta."""

from __future__ import annotations

import email
import imaplib
import re
from dataclasses import dataclass
from email.header import decode_header
from typing import List, Set, Tuple

from config import EmailSettings


@dataclass
class MailSummary:
    """Resumen limpio de un correo electrónico listo para mostrar y leer."""

    uid: str
    sender: str
    subject: str
    snippet: str


def decode_mime_header_text(raw_value: str) -> str:
    """Decodifica encabezados MIME (=?UTF-8?...) a texto legible."""
    if not raw_value:
        return ""
    parts = decode_header(raw_value)
    decoded_chunks: List[str] = []
    for chunk, charset in parts:
        if isinstance(chunk, bytes):
            enc = charset or "utf-8"
            try:
                decoded_chunks.append(chunk.decode(enc, errors="replace"))
            except LookupError:
                decoded_chunks.append(chunk.decode("utf-8", errors="replace"))
        else:
            decoded_chunks.append(str(chunk))
    return "".join(decoded_chunks).strip()


def clean_email_sender(raw_from: str) -> str:
    """Extrae el nombre amigable del remitente sin símbolos molestos."""
    decoded = decode_mime_header_text(raw_from)
    if "<" in decoded:
        name = decoded.split("<", 1)[0].strip().strip('"').strip("'")
        if name:
            return name
        return decoded.split("<", 1)[1].split(">", 1)[0].strip()
    return decoded or "Remitente desconocido"


def extract_plain_snippet(msg: email.message.Message, max_chars: int = 220) -> str:
    """Obtiene un extracto corto de texto plano del cuerpo del correo."""
    text = ""
    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            disp = str(part.get("Content-Disposition") or "")
            if ctype == "text/plain" and "attachment" not in disp.lower():
                payload = part.get_payload(decode=True)
                if payload:
                    charset = part.get_content_charset() or "utf-8"
                    text = payload.decode(charset, errors="replace")
                    break
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            charset = msg.get_content_charset() or "utf-8"
            text = payload.decode(charset, errors="replace")

    # Limpia etiquetas HTML y espacios repetidos
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"https?://\S+", "un enlace", text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > max_chars:
        return text[: max_chars - 3].rstrip() + "..."
    return text


def format_mail_for_speech(mail: MailSummary) -> str:
    """Formatea un correo para que la asistente lo lea con naturalidad en español."""
    parts = [f"Correo de {mail.sender}.", f"Asunto: {mail.subject or 'sin asunto'}."]
    if mail.snippet:
        parts.append(f"Dice: {mail.snippet}")
    return " ".join(parts)


class MailChecker:
    """Consulta correos no leídos vía IMAP SSL sin marcarlos como leídos (BODY.PEEK)."""

    def __init__(self) -> None:
        self._seen_uids: Set[str] = set()
        self.latest_mails: List[MailSummary] = []

    def fetch_unread(self, settings: EmailSettings, only_new: bool = False) -> Tuple[List[MailSummary], str]:
        """Devuelve (lista_de_correos, mensaje_error_o_vacio)."""
        if not settings.email_address.strip() or not settings.app_password.strip():
            return [], "Falta configurar tu correo y contraseña de aplicación."

        imap = None
        try:
            imap = imaplib.IMAP4_SSL(settings.imap_host.strip(), int(settings.imap_port), timeout=12)
            imap.login(settings.email_address.strip(), settings.app_password.strip())
            status, _ = imap.select(settings.folder or "INBOX", readonly=True)
            if status != "OK":
                return [], "No se pudo abrir la bandeja de entrada."

            status, data = imap.uid("search", None, "UNSEEN")
            if status != "OK" or not data or not data[0]:
                self.latest_mails = []
                return [], ""

            uids = data[0].decode("ascii", errors="ignore").split()
            limit = max(1, min(10, int(settings.max_emails_to_read)))
            recent_uids = list(reversed(uids[-limit:]))

            results: List[MailSummary] = []
            new_results: List[MailSummary] = []

            for uid in recent_uids:
                st, msg_data = imap.uid("fetch", uid, "(BODY.PEEK[])")
                if st != "OK" or not msg_data or not isinstance(msg_data[0], tuple):
                    continue
                raw_bytes = msg_data[0][1]
                msg = email.message_from_bytes(raw_bytes)
                summary = MailSummary(
                    uid=uid,
                    sender=clean_email_sender(msg.get("From", "")),
                    subject=decode_mime_header_text(msg.get("Subject", "(Sin asunto)")),
                    snippet=extract_plain_snippet(msg),
                )
                results.append(summary)
                if uid not in self._seen_uids:
                    self._seen_uids.add(uid)
                    new_results.append(summary)

            self.latest_mails = results
            return (new_results if only_new else results), ""
        except imaplib.IMAP4.error as exc:
            return [], f"Error de acceso IMAP: {exc}"
        except Exception as exc:
            return [], f"No se pudo conectar al correo: {exc}"
        finally:
            if imap is not None:
                try:
                    imap.logout()
                except Exception:
                    pass
