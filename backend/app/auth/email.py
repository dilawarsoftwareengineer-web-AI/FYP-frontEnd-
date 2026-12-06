"""Email adapter: SMTP when configured, otherwise console fallback (dev only).

The console fallback logs that a message was sent but never logs reset tokens
in production; in development it prints the link so the flow can be tested.
"""
from __future__ import annotations

import logging
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage

from app.core.config import settings

logger = logging.getLogger("venturebridge.email")


@dataclass
class OutgoingEmail:
    to: str
    subject: str
    body: str


# In-memory outbox used by the console adapter (tests read it).
OUTBOX: list[OutgoingEmail] = []


def send_email(to: str, subject: str, body: str) -> bool:
    msg = OutgoingEmail(to, subject, body)
    if settings.smtp_host:
        try:
            em = EmailMessage()
            em["From"], em["To"], em["Subject"] = settings.smtp_from, to, subject
            em.set_content(body)
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as s:
                if settings.smtp_starttls:
                    s.starttls()
                if settings.smtp_user:
                    s.login(settings.smtp_user, settings.smtp_password or "")
                s.send_message(em)
            logger.info("email sent subject=%r", subject)
            return True
        except Exception:  # noqa: BLE001
            logger.exception("SMTP send failed subject=%r", subject)
            return False
    OUTBOX.append(msg)
    if settings.environment != "production":
        logger.info("[console email] to=%s subject=%s\n%s", to, subject, body)
    else:
        logger.error("SMTP not configured in production; email to recipient not delivered")
    return True
