"""
ZENITH AI — Central Configuration & Path Management
Handles per-user AppData storage, PyInstaller resource resolution,
and environment/settings precedence.
"""

import os
import sys
import json
import logging
from pathlib import Path
from typing import Any, Dict, Optional, Union

# ============================================
# RESOURCE PATH HELPER (PyInstaller + Dev mode)
# ============================================
def resource_path(relative_path: Union[str, Path]) -> Path:
    """
    Get absolute path to bundled resource.
    Works for development and PyInstaller one-dir/one-file bundles (sys._MEIPASS).
    """
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base_path = Path(sys._MEIPASS)
    else:
        base_path = Path(__file__).resolve().parent

    return (base_path / relative_path).resolve()


# Project root (read-only in frozen binary)
PROJECT_ROOT = Path(__file__).resolve().parent

# ============================================
# PER-USER WRITABLE DATA FOLDER (%APPDATA%\ZENITH)
# ============================================
# On Windows, os.getenv("APPDATA") points to C:\Users\<User>\AppData\Roaming
_appdata_env = os.environ.get("APPDATA")
if _appdata_env:
    USER_DATA_DIR = Path(_appdata_env) / "ZENITH"
else:
    USER_DATA_DIR = Path.home() / "AppData" / "Roaming" / "ZENITH"

# Subdirectories for writable user state
REGISTERED_FACES_DIR = USER_DATA_DIR / "registered_faces"
INTRUDERS_DIR = USER_DATA_DIR / "intruders"
MEMORY_DIR = USER_DATA_DIR / "memory"
SAMPLES_DIR = USER_DATA_DIR / "samples"
TRAINER_DIR = USER_DATA_DIR / "trainer"
LOGS_DIR = USER_DATA_DIR / "logs"

# Writable state files
TRAINER_PATH = TRAINER_DIR / "trainer.yml"
USERS_FILE = USER_DATA_DIR / "users.json"
CONTACTS_FILE = USER_DATA_DIR / "contacts.json"
SETTINGS_FILE = USER_DATA_DIR / "settings.json"
LOG_FILE = LOGS_DIR / "zenith.log"

# Ensure all writable directories exist on startup
for d in [
    USER_DATA_DIR,
    REGISTERED_FACES_DIR,
    INTRUDERS_DIR,
    MEMORY_DIR,
    SAMPLES_DIR,
    TRAINER_DIR,
    LOGS_DIR,
]:
    d.mkdir(parents=True, exist_ok=True)

# Ensure default users.json exists
if not USERS_FILE.exists():
    try:
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            f.write("{}")
    except Exception:
        pass

# Ensure default contacts.json exists
if not CONTACTS_FILE.exists():
    try:
        with open(CONTACTS_FILE, "w", encoding="utf-8") as f:
            f.write("{}")
    except Exception:
        pass

# ============================================
# READ-ONLY ASSETS (Bundled with Application)
# ============================================
CASCADE_PATH = resource_path("Face Recognition/haarcascade_frontalface_default.xml")
IMAGES_DIR = resource_path("images")
APP_ICON_PATH = resource_path("images/youtube-ios-app.ico")

# ============================================
# SETTINGS LOADER & PERSISTENCE
# Priority: settings.json > .env > sensible defaults
# ============================================
def load_settings() -> Dict[str, Any]:
    """Load settings from %APPDATA%\ZENITH\settings.json if present."""
    if SETTINGS_FILE.exists():
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except Exception as e:
            sys.stderr.write(f"Warning: Failed to parse {SETTINGS_FILE}: {e}\n")
    return {}


def save_settings(new_settings: Dict[str, Any]) -> bool:
    """Save settings dictionary to %APPDATA%\ZENITH\settings.json."""
    try:
        current = load_settings()
        current.update(new_settings)
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(current, f, indent=4)
        return True
    except Exception as e:
        sys.stderr.write(f"Error saving settings to {SETTINGS_FILE}: {e}\n")
        return False


# 1. Load from .env if present
try:
    from dotenv import load_dotenv
    # First try project root .env, then appdata .env
    load_dotenv(dotenv_path=PROJECT_ROOT / ".env")
    load_dotenv(dotenv_path=USER_DATA_DIR / ".env")
except ImportError:
    for env_candidate in [PROJECT_ROOT / ".env", USER_DATA_DIR / ".env"]:
        if env_candidate.exists():
            try:
                with open(env_candidate, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#") and "=" in line:
                            key, val = line.split("=", 1)
                            os.environ[key.strip()] = val.strip()
            except Exception:
                pass

# 2. Overlay settings from %APPDATA%\ZENITH\settings.json
_user_settings = load_settings()
for k, v in _user_settings.items():
    if v is not None:
        os.environ[k] = str(v)

# ============================================
# LLM CONFIGURATION
# ============================================
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

# ============================================
# FACE AUTHENTICATION
# ============================================
FACE_CONFIDENCE_THRESHOLD = int(os.getenv("FACE_CONFIDENCE_THRESHOLD", "65"))
FACE_SESSION_DURATION_MINUTES = int(os.getenv("FACE_SESSION_DURATION_MINUTES", "5"))
FACE_AUTH_ENABLED = os.getenv("FACE_AUTH_ENABLED", "true").lower() == "true"

# ============================================
# USER INFO
# ============================================
USER_NAME = os.getenv("USER_NAME", "User")
USER_CITY = os.getenv("USER_CITY", "New York")

# ============================================
# EMAIL
# ============================================
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_EMAIL = os.getenv("SMTP_EMAIL", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")

# ============================================
# SPEECH
# ============================================
TTS_RATE = int(os.getenv("TTS_RATE", "170"))
TTS_VOLUME = float(os.getenv("TTS_VOLUME", "1.0"))
LISTEN_TIMEOUT = int(os.getenv("LISTEN_TIMEOUT", "5"))
LISTEN_PHRASE_LIMIT = int(os.getenv("LISTEN_PHRASE_LIMIT", "15"))
# TTS_ENGINE: "auto" (pyttsx3 → SAPI fallback), "sapi", "pyttsx3"
TTS_ENGINE = os.getenv("TTS_ENGINE", "auto")

# ============================================
# WAKE WORD
# ============================================
WAKE_WORD = os.getenv("WAKE_WORD", "jarvis").lower()

# ============================================
# SECURITY & POLICIES
# ============================================
REQUIRE_CONFIRMATION_FOR_DANGEROUS = os.getenv(
    "REQUIRE_CONFIRMATION_FOR_DANGEROUS", "false"
).lower() == "true"
LOG_ALL_COMMANDS = os.getenv("LOG_ALL_COMMANDS", "true").lower() == "true"

DANGEROUS_KEYWORDS = [
    "delete", "remove", "format", "shutdown", "restart",
    "kill", "erase", "destroy", "wipe", "uninstall"
]
