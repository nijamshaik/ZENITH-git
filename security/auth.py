"""
ZENITH AI — Security: Face Auth Session Manager & Action Policy
Enforces ZENITH's three security safeguards:
  1. Access Gate: Face authentication session management with expiry.
  2. Confirmation: Sensitive actions (email, WhatsApp, system changes, deletions)
     require explicit confirmation.
  3. Restricted Actions: AI-generated actions are restricted to an allow-list
     of registered capabilities and validated against unsafe shell/path patterns.
"""

import logging
import os
import re
import time
import uuid
from pathlib import Path
from typing import FrozenSet, Tuple

logger = logging.getLogger("zenith.security")

# ============================================
# RESTRICTED ACTION ALLOW-LIST
# Only these intents can be dispatched by AI/NLP routing.
# ============================================
ALLOWED_INTENTS: FrozenSet[str] = frozenset({
    "open_app",
    "open_website",
    "search",
    "send_email",
    "send_whatsapp",
    "play_media",
    "screenshot",
    "open_camera",
    "capture_photo",
    "ocr",
    "system_control",
    "volume_control",
    "brightness",
    "kill_process",
    "set_timer",
    "get_info",
    "weather",
    "file_operation",
    "automation",
    "clipboard",
    "window_control",
    "face_monitor",
    "register_face",
    "reset_face",
    "open_setup",
    "list_capabilities",
    "chat",
    "exit",
    "unknown",
})

# Intents that require explicit user confirmation when REQUIRE_CONFIRMATION_FOR_DANGEROUS=True
SENSITIVE_INTENTS: FrozenSet[str] = frozenset({
    "send_email",
    "send_whatsapp",
    "system_control",
    "file_operation",
    "automation",
    "kill_process",
    "reset_face",
})

# Shell metacharacters never permitted in AI-supplied arguments
_SHELL_METACHAR_RE = re.compile(r"[&|;><`\$\r\n]")

# System directories protected against destructive file operations
_PROTECTED_PREFIXES = (
    "c:\\windows",
    "c:\\program files",
    "c:\\program files (x86)",
    "c:\\programdata",
    "/etc",
    "/usr",
    "/bin",
    "/sbin",
    "/system",
)


def is_intent_allowed(intent: str) -> bool:
    """Return True if intent is within ZENITH's controlled allow-list."""
    return bool(intent and intent in ALLOWED_INTENTS)


def contains_shell_metacharacters(value: str) -> bool:
    """Detect shell command chaining or redirection metacharacters."""
    if not value:
        return False
    return bool(_SHELL_METACHAR_RE.search(str(value)))


def validate_safe_path(raw_path: str) -> Tuple[bool, str]:
    """
    Validate that a file/folder path is safe for user file operations.
    Blocks empty paths, null bytes, and protected OS directories.
    Returns (is_safe, normalized_path_or_error).
    """
    if not raw_path or not str(raw_path).strip():
        return False, "No path specified."

    cleaned = str(raw_path).strip()
    if "\x00" in cleaned:
        return False, "Invalid null byte in path."

    try:
        resolved = Path(cleaned).expanduser().resolve()
    except Exception as exc:
        return False, f"Invalid path '{cleaned}': {exc}"

    resolved_str = str(resolved).lower()

    # Block root drives (e.g. C:\ or /)
    if len(resolved.parts) <= 1:
        return False, f"Refusing operation on root path '{resolved}'."

    for prefix in _PROTECTED_PREFIXES:
        if resolved_str == prefix or resolved_str.startswith(prefix + os.sep) or resolved_str.startswith(prefix + "/"):
            return False, f"Refusing operation inside protected system directory '{resolved}'."

    return True, str(resolved)


def verify_enrolled_owner() -> bool:
    """Verify the current user before changing an enrolled face profile or settings."""
    from config import FACE_AUTH_ENABLED

    if not FACE_AUTH_ENABLED:
        return True

    from face_recognition_module import authenticate, is_trained

    if not is_trained():
        return True

    try:
        result = authenticate()
    except Exception as exc:
        logger.error("Owner face verification failed: %s", exc)
        return False

    if not result.get("authenticated"):
        logger.warning("Owner face verification was denied: %s", result.get("reason", "unknown"))
        return False
    return True


class AuthSession:
    """
    Manages face authentication sessions.
    Once authenticated, creates a session token valid for N minutes.
    """

    def __init__(self):
        from config import FACE_SESSION_DURATION_MINUTES
        self.session_duration = FACE_SESSION_DURATION_MINUTES * 60  # seconds
        self._session_token = None
        self._session_user = None
        self._session_start = 0
        self._command_history = []  # All commands logged

    @property
    def is_active(self) -> bool:
        """Check if current session is still valid."""
        if self._session_token is None:
            return False
        elapsed = time.time() - self._session_start
        if elapsed > self.session_duration:
            logger.info("Session expired")
            self._session_token = None
            self._session_user = None
            return False
        return True

    @property
    def current_user(self) -> str:
        """Get the currently authenticated user."""
        return self._session_user if self.is_active else None

    @property
    def session_remaining(self) -> int:
        """Seconds remaining in current session."""
        if not self.is_active:
            return 0
        return max(0, int(self.session_duration - (time.time() - self._session_start)))

    def create_session(self, user: str, confidence: float) -> dict:
        """
        Create a new auth session after successful face recognition.

        Returns session info dict.
        """
        self._session_token = str(uuid.uuid4())
        self._session_user = user
        self._session_start = time.time()

        session_info = {
            "token": self._session_token,
            "user": user,
            "confidence": confidence,
            "expires_in": self.session_duration,
            "created_at": self._session_start,
        }

        logger.info(
            f"Session created for {user} "
            f"(confidence={confidence:.1f}, expires={self.session_duration}s)"
        )

        return session_info

    def invalidate(self):
        """Invalidate the current session."""
        if self._session_user:
            logger.info(f"Session invalidated for {self._session_user}")
        self._session_token = None
        self._session_user = None
        self._session_start = 0

    def log_command(self, command: str, intent: str = None):
        """Log a command to history."""
        entry = {
            "command": command,
            "intent": intent,
            "user": self._session_user,
            "timestamp": time.time(),
        }
        self._command_history.append(entry)

        from config import LOG_ALL_COMMANDS
        if LOG_ALL_COMMANDS:
            logger.info(f"CMD [{self._session_user}]: {command}")

    def get_command_history(self, n: int = 20) -> list:
        """Get the last N commands."""
        return self._command_history[-n:]

    def is_dangerous_command(self, command: str) -> bool:
        """Check if a command contains dangerous keywords."""
        from config import DANGEROUS_KEYWORDS
        command_lower = command.lower()
        return any(kw in command_lower for kw in DANGEROUS_KEYWORDS)


# ============================================
# SINGLETON
# ============================================
_auth = None


def get_auth() -> AuthSession:
    """Get or create global auth session."""
    global _auth
    if _auth is None:
        _auth = AuthSession()
    return _auth
