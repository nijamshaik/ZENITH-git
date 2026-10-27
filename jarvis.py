"""
╔══════════════════════════════════════════════════════╗
║              Z.E.N.I.T.H  AI  DAEMON                ║
║    Autonomous AI Desktop Assistant                   ║
║    Face-Authenticated | LLM-Powered | Modular        ║
╚══════════════════════════════════════════════════════╝

Entry point for the ZENITH AI assistant.
Initializes logging to %APPDATA%\\ZENITH\\logs, manages first-run setup,
loads user configuration, and starts the brain daemon.

Usage:
    python jarvis.py                  # Normal mode (face auth + voice)
    python jarvis.py --setup          # Open setup wizard GUI
    python jarvis.py --register-face  # Enroll / re-enroll face
    python jarvis.py --reset-face     # Clear all face data
    python jarvis.py --no-auth        # Skip face authentication
    python jarvis.py --text           # Text input mode (no microphone)
    python jarvis.py --no-gui         # Text-based CLI setup fallback
"""

import argparse
import logging
import os
import sys
import re
from logging.handlers import RotatingFileHandler

# Load configuration and environment variables early
import config
from config import LOG_FILE, LOGS_DIR


# ============================================
# LOG SANITIZER & LOGGING SETUP
# ============================================
class SensitiveDataFilter(logging.Filter):
    """
    Ensures sensitive credentials like API keys and passwords
    are never leaked into log files or console output.
    """
    # Patterns for Groq / Gemini keys and common tokens
    _PATTERNS = [
        re.compile(r"gsk_[a-zA-Z0-9]{20,}", re.IGNORECASE),
        re.compile(r"AIzaSy[a-zA-Z0-9_\-]{30,}", re.IGNORECASE),
        re.compile(r"Bearer\s+[a-zA-Z0-9_\-\.]{20,}", re.IGNORECASE),
    ]

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            for pat in self._PATTERNS:
                record.msg = pat.sub("[REDACTED_API_KEY]", record.msg)
        return True


def setup_logging():
    """Configure centralized rotating logging in %APPDATA%\\ZENITH\\logs."""
    os.makedirs(LOGS_DIR, exist_ok=True)

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.handlers.clear()

    sanitizer = SensitiveDataFilter()

    # Rotating file handler: 5MB per file, 3 backups, UTF-8
    file_handler = RotatingFileHandler(
        str(LOG_FILE),
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(
        logging.Formatter(
            "%(asctime)s [%(name)s] %(levelname)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )
    file_handler.addFilter(sanitizer)
    root_logger.addHandler(file_handler)

    # Console stream handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(
        logging.Formatter("%(asctime)s [%(name)s] %(levelname)s: %(message)s")
    )
    console_handler.addFilter(sanitizer)
    root_logger.addHandler(console_handler)

    # Reduce noisy third-party libraries
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)
    logging.getLogger("PIL").setLevel(logging.WARNING)


# ============================================
# TEXT MODE (for testing without microphone)
# ============================================
def run_text_mode(skip_auth: bool = False):
    """Run ZENITH in interactive text-input mode."""
    from core.brain import JarvisBrain

    logger = logging.getLogger("zenith")
    logger.info("Starting ZENITH in TEXT mode")

    brain = JarvisBrain()

    # Authentication
    if not skip_auth:
        if not brain.authenticate_user():
            print("[Zenith] Authentication failed. Running in limited guest mode.")
    else:
        print("[Zenith] Face auth skipped.")

    brain.greet()

    print("\n" + "=" * 52)
    print("  ZENITH TEXT MODE — Type commands below")
    print("  Type 'exit', 'quit', or 'bye' to quit")
    print("=" * 52 + "\n")

    while True:
        try:
            command = input("You > ").strip()
            if not command:
                continue

            should_continue = brain.process_command(command)
            if not should_continue:
                break

        except (KeyboardInterrupt, EOFError):
            brain.speak("Goodbye!")
            break


# ============================================
# MAIN
# ============================================
def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="ZENITH AI — Autonomous Desktop Assistant"
    )
    parser.add_argument(
        "--setup",
        action="store_true",
        help="Launch the First-Run Setup Wizard GUI",
    )
    parser.add_argument(
        "--register-face",
        action="store_true",
        help="Register or re-register user face from webcam",
    )
    parser.add_argument(
        "--reset-face",
        action="store_true",
        help="Reset and remove all registered face data",
    )
    parser.add_argument(
        "--no-auth",
        action="store_true",
        help="Skip biometric face authentication",
    )
    parser.add_argument(
        "--text",
        action="store_true",
        help="Use keyboard text input instead of microphone",
    )
    parser.add_argument(
        "--no-gui",
        action="store_true",
        help="Use command-line setup wizard instead of Tkinter GUI",
    )
    args = parser.parse_args()

    setup_logging()
    logger = logging.getLogger("zenith")

    print()
    print("╔══════════════════════════════════════════════════╗")
    print("║           Z.E.N.I.T.H  AI  SYSTEM               ║")
    print("║     Autonomous Windows AI Desktop Assistant     ║")
    print("╚══════════════════════════════════════════════════╝")
    print()

    # Handle explicit face reset
    if args.reset_face:
        from reset_face_data import reset_all_face_data
        reset_all_face_data()
        print("✓ All biometric face data has been cleared.")
        return

    # Handle explicit face registration
    if args.register_face:
        from face_recognition_module import live_register_face
        from config import USER_NAME
        name = USER_NAME or os.getenv("USERNAME", "User")
        print(f"Starting camera face registration for {name}...")
        ok = live_register_face(name)
        if ok:
            print(f"✓ Face successfully registered for {name}!")
        else:
            print("✗ Face registration failed or cancelled.")
        return

    # Check if first-run setup is required
    from setup_wizard import is_setup_completed, run_setup_wizard, run_cli_setup

    if args.setup or not is_setup_completed():
        logger.info("Running First-Run Setup Wizard...")
        if args.no_gui:
            run_cli_setup()
        else:
            try:
                run_setup_wizard()
            except Exception as e:
                logger.warning(f"GUI Setup failed ({e}). Falling back to CLI setup.")
                run_cli_setup()

        # Reload configuration after setup wizard saves settings
        import importlib
        importlib.reload(config)

    # Check internet connectivity gracefully
    try:
        import requests
        requests.get("https://google.com", timeout=3)
    except Exception:
        logger.warning("No internet connection detected. Running in offline mode.")
        print("[Zenith] Note: Internet connection offline. Local tools and offline chat active.")

    # Override face auth if requested
    if args.no_auth:
        os.environ["FACE_AUTH_ENABLED"] = "false"
        logger.info("Face authentication disabled via CLI flag")

    if args.text:
        run_text_mode(skip_auth=args.no_auth)
    else:
        # Voice daemon mode
        from core.brain import JarvisBrain
        try:
            brain = JarvisBrain()
            brain.run_daemon()
        except KeyboardInterrupt:
            logger.info("Daemon interrupted by user.")
        except Exception as e:
            logger.error(f"Fatal daemon error: {e}", exc_info=True)
            print(f"[Zenith] Error encountered: {e}. Falling back to text mode.")
            run_text_mode(skip_auth=True)


if __name__ == "__main__":
    main()