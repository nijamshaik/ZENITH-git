"""
ZENITH AI — Central Configuration & Path Management
Handles per-user AppData storage, PyInstaller resource resolution,
and environment/settings precedence.
"""

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Union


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
def _resolve_user_data_dir() -> Path:
    override = os.environ.get("ZENITH_DATA_DIR")
    if override:
        return Path(override).expanduser().resolve()
    appdata_env = os.environ.get("APPDATA")
    if appdata_env:
        return Path(appdata_env) / "ZENITH"
    if sys.platform == "win32":
        return Path.home() / "AppData" / "Roaming" / "ZENITH"
    return Path.home() / ".config" / "zenith"


USER_DATA_DIR = _resolve_user_data_dir()

# Subdirectories for writable user state
REGISTERED_FACES_DIR = USER_DATA_DIR / "registered_faces"
INTRUDERS_DIR = USER_DATA_DIR / "intruders"
MEMORY_DIR = USER_DATA_DIR / "memory"
SAMPLES_DIR = USER_DATA_DIR / "samples"
TRAINER_DIR = USER_DATA_DIR / "trainer"
LOGS_DIR = USER_DATA_DIR / "logs"
SCREENSHOTS_DIR = USER_DATA_DIR / "screenshots"
CAPTURES_DIR = USER_DATA_DIR / "captures"

# Writable state files
TRAINER_PATH = TRAINER_DIR / "trainer.yml"
USERS_FILE = USER_DATA_DIR / "users.json"
CONTACTS_FILE = USER_DATA_DIR / "contacts.json"
SETTINGS_FILE = USER_DATA_DIR / "settings.json"
LOG_FILE = LOGS_DIR / "zenith.log"

# Ensure all writable directories exist on startup
for _d in [
    USER_DATA_DIR,
    REGISTERED_FACES_DIR,
    INTRUDERS_DIR,
    MEMORY_DIR,
    SAMPLES_DIR,
    TRAINER_DIR,
    LOGS_DIR,
    SCREENSHOTS_DIR,
    CAPTURES_DIR,
]:
    _d.mkdir(parents=True, exist_ok=True)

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
APP_ICON_PATH = resource_path("assets/zenith.ico")


# ============================================
# SETTINGS LOADER & PERSISTENCE
# Priority: settings.json > .env > sensible defaults
# ============================================
def load_settings() -> Dict[str, Any]:
    """Load settings from %APPDATA%\\ZENITH\\settings.json if present."""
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
    """Save settings dictionary to %APPDATA%\\ZENITH\\settings.json."""
    try:
        current = load_settings()
        current.update(new_settings)
        SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(current, f, indent=4)
        return True
    except Exception as e:
        sys.stderr.write(f"Error saving settings to {SETTINGS_FILE}: {e}\n")
        return False


def _load_env_and_settings() -> None:
    """Load .env files and overlay user settings.json."""
    try:
        from dotenv import load_dotenv
        load_dotenv(dotenv_path=PROJECT_ROOT / ".env", override=False)
        load_dotenv(dotenv_path=USER_DATA_DIR / ".env", override=True)
    except ImportError:
        for env_candidate in [PROJECT_ROOT / ".env", USER_DATA_DIR / ".env"]:
            if env_candidate.exists():
                try:
                    with open(env_candidate, "r", encoding="utf-8") as f:
                        for line in f:
                            line = line.strip()
                            if line and not line.startswith("#") and "=" in line:
                                key, val = line.split("=", 1)
                                os.environ.setdefault(key.strip(), val.strip())
                except Exception:
                    pass

    user_settings = load_settings()
    for k, v in user_settings.items():
        if v is not None:
            os.environ[k] = str(v)


def _clean_secret(value: str) -> str:
    """Return empty string if value is a template placeholder."""
    val = (value or "").strip()
    lower = val.lower()
    if not val or lower.startswith("your_") or "placeholder" in lower:
        return ""
    return val


def reload_config() -> None:
    """Refresh runtime configuration constants from environment and settings.json."""
    global LLM_PROVIDER, GROQ_API_KEY, GROQ_MODEL
    global GEMINI_API_KEY, GEMINI_MODEL
    global OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL
    global FACE_CONFIDENCE_THRESHOLD, FACE_SESSION_DURATION_MINUTES
    global FACE_AUTH_ENABLED, FACE_MONITOR_ENABLED
    global USER_NAME, USER_CITY, DEFAULT_COUNTRY_CODE
    global SMTP_SERVER, SMTP_PORT, SMTP_EMAIL, SMTP_PASSWORD
    global TTS_RATE, TTS_VOLUME, LISTEN_TIMEOUT, LISTEN_PHRASE_LIMIT, TTS_ENGINE
    global WAKE_WORD, REQUIRE_WAKE_WORD
    global REQUIRE_CONFIRMATION_FOR_DANGEROUS, LOG_ALL_COMMANDS

    _load_env_and_settings()

    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq").strip().lower()
    GROQ_API_KEY = _clean_secret(os.getenv("GROQ_API_KEY", ""))
    GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip()

    GEMINI_API_KEY = _clean_secret(os.getenv("GEMINI_API_KEY", ""))
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip()

    OPENAI_API_KEY = _clean_secret(os.getenv("OPENAI_API_KEY", ""))
    OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip().rstrip("/")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()

    FACE_CONFIDENCE_THRESHOLD = int(os.getenv("FACE_CONFIDENCE_THRESHOLD", "65"))
    FACE_SESSION_DURATION_MINUTES = int(os.getenv("FACE_SESSION_DURATION_MINUTES", "5"))
    FACE_AUTH_ENABLED = os.getenv("FACE_AUTH_ENABLED", "true").lower() == "true"
    FACE_MONITOR_ENABLED = os.getenv("FACE_MONITOR_ENABLED", "false").lower() == "true"

    USER_NAME = os.getenv("USER_NAME", "User").strip() or "User"
    USER_CITY = os.getenv("USER_CITY", "New York").strip() or "New York"
    DEFAULT_COUNTRY_CODE = os.getenv("DEFAULT_COUNTRY_CODE", "+91").strip()

    SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com").strip()
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_EMAIL = _clean_secret(os.getenv("SMTP_EMAIL", ""))
    SMTP_PASSWORD = _clean_secret(os.getenv("SMTP_PASSWORD", ""))

    TTS_RATE = int(os.getenv("TTS_RATE", "170"))
    TTS_VOLUME = float(os.getenv("TTS_VOLUME", "1.0"))
    LISTEN_TIMEOUT = int(os.getenv("LISTEN_TIMEOUT", "5"))
    LISTEN_PHRASE_LIMIT = int(os.getenv("LISTEN_PHRASE_LIMIT", "15"))
    TTS_ENGINE = os.getenv("TTS_ENGINE", "auto").lower()

    WAKE_WORD = os.getenv("WAKE_WORD", "zenith").lower()
    REQUIRE_WAKE_WORD = os.getenv("REQUIRE_WAKE_WORD", "false").lower() == "true"

    # Security safeguards: confirmation enabled by default per ZENITH proposal
    REQUIRE_CONFIRMATION_FOR_DANGEROUS = (
        os.getenv("REQUIRE_CONFIRMATION_FOR_DANGEROUS", "true").lower() == "true"
    )
    LOG_ALL_COMMANDS = os.getenv("LOG_ALL_COMMANDS", "true").lower() == "true"


DANGEROUS_KEYWORDS = [
    "delete", "remove", "format", "shutdown", "restart",
    "kill", "erase", "destroy", "wipe", "uninstall",
    "send email", "send whatsapp", "reset face",
]

# Initialize config on import
reload_config()
