"""
ZENITH AI — Email Module
Handles sending emails via SMTP with contact resolution and confirmation protection.
"""

import json
import logging
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

logger = logging.getLogger("zenith.modules.email")


def _resolve_email_recipient(recipient: str) -> str:
    """Resolve a contact name to an email address if not already an email."""
    if not recipient:
        return ""
    cleaned = recipient.strip()
    if "@" in cleaned:
        return cleaned

    # 1. Check unified memory contacts
    try:
        from core.memory import get_memory
        contact = get_memory().get_contact(cleaned)
        if contact and contact.get("email"):
            return contact["email"]
    except Exception:
        pass

    # 2. Check contacts.json fallback
    try:
        from config import CONTACTS_FILE
        if os.path.exists(CONTACTS_FILE):
            with open(CONTACTS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                entry = data.get(cleaned.lower())
                if isinstance(entry, dict) and entry.get("email"):
                    return entry["email"]
                if isinstance(entry, str) and "@" in entry:
                    return entry
    except Exception:
        pass

    return cleaned


def send_email(
    recipient: str,
    subject: str = None,
    body: str = "",
    **kwargs,
) -> str:
    """Send an email via SMTP."""
    from config import SMTP_EMAIL, SMTP_PASSWORD, SMTP_PORT, SMTP_SERVER

    if not SMTP_EMAIL or not SMTP_PASSWORD:
        return (
            "Email is not configured. "
            "Set SMTP_EMAIL and SMTP_PASSWORD in your .env file or Setup Wizard."
        )

    if not recipient:
        return "No recipient specified."

    resolved_recipient = _resolve_email_recipient(recipient)
    if "@" not in resolved_recipient:
        return f"I don't have an email address saved for '{recipient}'."

    if not subject:
        subject = f"Message from ZENITH - {body[:50]}" if body else "Message from ZENITH"

    try:
        msg = MIMEMultipart()
        msg["From"] = SMTP_EMAIL
        msg["To"] = resolved_recipient
        msg["Subject"] = subject
        msg.attach(MIMEText(body or "", "plain"))

        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(SMTP_EMAIL, SMTP_PASSWORD)
            server.sendmail(SMTP_EMAIL, resolved_recipient, msg.as_string())

        logger.info(f"Email sent to {resolved_recipient}")
        return f"Email sent successfully to {resolved_recipient}"

    except smtplib.SMTPAuthenticationError:
        return (
            "Email authentication failed. "
            "Make sure you're using an App Password, not your regular password."
        )
    except Exception as e:
        logger.error(f"Email error: {e}")
        return f"Failed to send email: {e}"


# Module capabilities (sensitive — confirmation required per ZENITH security policy)
CAPABILITIES = {
    "send_email": {
        "handler": lambda entities: send_email(
            recipient=entities.get("recipient", ""),
            subject=entities.get("subject"),
            body=entities.get("body", ""),
        ),
        "description": "Send an email via SMTP",
        "dangerous": True,
    },
}
