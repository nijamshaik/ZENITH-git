"""
ZENITH AI — WhatsApp Module
Handles WhatsApp messaging via pywhatkit with unified contact lookup
and mandatory confirmation protection.
"""

import json
import logging
import os
import time

logger = logging.getLogger("zenith.modules.whatsapp")


def _load_contacts() -> dict:
    """Load contact mapping from %APPDATA%\\ZENITH\\contacts.json."""
    try:
        from config import CONTACTS_FILE
        contacts_file = str(CONTACTS_FILE)
    except ImportError:
        contacts_file = os.path.join(os.path.dirname(__file__), "contacts.json")

    if os.path.exists(contacts_file):
        try:
            with open(contacts_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except Exception:
            pass
    return {}


def _resolve_contact(name: str) -> str:
    """Resolve contact name to phone number from memory and contacts.json."""
    if not name:
        return ""
    cleaned = name.strip()

    # 1. Check unified memory contacts first
    try:
        from core.memory import get_memory
        contact = get_memory().get_contact(cleaned)
        if contact and contact.get("phone"):
            return str(contact["phone"])
    except Exception:
        pass

    # 2. Check contacts.json
    contacts = _load_contacts()
    entry = contacts.get(cleaned.lower())
    if isinstance(entry, dict) and entry.get("phone"):
        return str(entry["phone"])
    if isinstance(entry, str):
        return entry

    return cleaned


def send_whatsapp(recipient: str, body: str = "", **kwargs) -> str:
    """Send a WhatsApp message via pywhatkit."""
    if not recipient:
        return "No recipient specified."

    phone = _resolve_contact(recipient).replace(" ", "").replace("-", "")

    if not phone.startswith("+") and not phone.isdigit():
        return f"I don't have a phone number saved for '{recipient}'."

    if not phone.startswith("+"):
        from config import DEFAULT_COUNTRY_CODE
        prefix = DEFAULT_COUNTRY_CODE or "+91"
        if not prefix.startswith("+"):
            prefix = f"+{prefix}"
        phone = f"{prefix}{phone}"

    try:
        import pywhatkit
        import pyautogui

        pywhatkit.sendwhatmsg_instantly(phone, body or "", wait_time=8, tab_close=True)
        time.sleep(2)
        pyautogui.press("enter")

        logger.info(f"WhatsApp sent to {phone}")
        return f"WhatsApp message sent to {recipient}"
    except Exception as e:
        logger.error(f"WhatsApp error: {e}")
        return f"Failed to send WhatsApp message: {e}"


# Module capabilities (sensitive — confirmation required per ZENITH security policy)
CAPABILITIES = {
    "send_whatsapp": {
        "handler": lambda entities: send_whatsapp(
            recipient=entities.get("recipient", entities.get("contact", "")),
            body=entities.get("body", entities.get("message", "")),
        ),
        "description": "Send a WhatsApp message",
        "dangerous": True,
    },
}
