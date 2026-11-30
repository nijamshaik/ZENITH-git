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
    python jarvis.py --check          # Run system & dependency diagnostics
"""

import argparse
import logging
import os
import re
import sys
from logging.handlers import RotatingFileHandler

# Load configuration and environment variables early
import config
from config import LOG_FILE, LOGS_DIR


# ============================================
# LOG SANITIZER & LOGGING SETUP
# ============================================
class SensitiveDataFilter(logging.Filter):
    """
    Ensures sensitive credentials like API keys and tokens
    are never leaked into log files or console output.
    """

    _PATTERNS = [
        re.compile(r"gsk_[a-zA-Z0-9]{20,}", re.IGNORECASE),
        re.compile(r"AIzaSy[a-zA-Z0-9_\-]{30,}", re.IGNORECASE),
        re.compile(r"sk-[a-zA-Z0-9_\-]{20,}", re.IGNORECASE),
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

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(
        logging.Formatter("%(asctime)s [%(name)s] %(levelname)s: %(message)s")
    )
    console_handler.addFilter(sanitizer)
    root_logger.addHandler(console_handler)

    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)
    logging.getLogger("PIL").setLevel(logging.WARNING)


def configure_console_output() -> None:
    """Keep Unicode status messages from crashing on legacy Windows consoles."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(errors="replace")


# ============================================
# TEXT MODE
# ============================================
def run_text_mode(skip_auth: bool = False):
    """Run ZENITH in interactive text-input mode."""
    from core.brain import JarvisBrain

    logger = logging.getLogger("zenith")
    logger.info("Starting ZENITH in TEXT mode")

    brain = JarvisBrain(text_mode=True)

    if not skip_auth and config.FACE_AUTH_ENABLED:
        if not brain.authenticate_user():
            print("[ZENITH] Face authentication failed. Access denied.")
            return
    elif skip_auth:
        print("[ZENITH] Face authentication skipped (--no-auth).")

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
    if sys.version_info < (3, 11):
        raise SystemExit("ZENITH requires Python 3.11 or newer.")

    parser = argparse.ArgumentParser(
        description="ZENITH AI — Autonomous Face-Authenticated Desktop Assistant"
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
    parser.add_argument(
        "--check",
        action="store_true",
        help="Run dependency and configuration readiness check",
    )
    parser.add_argument(
        "--check-hardware",
        action="store_true",
        help="Run readiness check including live camera and microphone probing",
    )
    args = parser.parse_args()

    configure_console_output()
    setup_logging()
    logger = logging.getLogger("zenith")

    print()
    print("╔══════════════════════════════════════════════════╗")
    print("║           Z.E.N.I.T.H  AI  SYSTEM               ║")
    print("║     Autonomous Windows AI Desktop Assistant     ║")
    print("╚══════════════════════════════════════════════════╝")
    print()

    if args.check or args.check_hardware:
        from core.diagnostics import format_diagnostics_report, run_diagnostics
        report = run_diagnostics(probe_hardware=args.check_hardware)
        print(format_diagnostics_report(report))
        return

    if args.no_auth:
        os.environ["FACE_AUTH_ENABLED"] = "false"
        config.reload_config()
        logger.warning("Face authentication bypass enabled for this run")

    if args.reset_face:
        from face_recognition_module import is_trained
        from security.auth import verify_enrolled_owner

        if (
            config.FACE_AUTH_ENABLED
            and is_trained()
            and not verify_enrolled_owner()
        ):
            print("Face data reset denied: owner verification failed.")
            return

        try:
            confirmation = input(
                "This removes the enrolled face profile and biometric files. "
                "Type RESET to continue: "
            ).strip()
        except (EOFError, KeyboardInterrupt):
            confirmation = ""
        if confirmation != "RESET":
            print("Face data reset cancelled.")
            return
        from reset_face_data import reset_all_face_data
        reset_all_face_data()
        print("All biometric face data has been cleared.")
        return

    if args.register_face:
        from face_recognition_module import is_trained, live_register_face
        from security.auth import verify_enrolled_owner

        if config.FACE_AUTH_ENABLED and is_trained() and not verify_enrolled_owner():
            print("Face registration denied: owner verification failed.")
            return
        name = config.USER_NAME or os.getenv("USERNAME", "User")
        print(f"Starting camera face registration for {name}...")
        ok = live_register_face(name)
        if ok:
            print(f"✓ Face successfully registered for {name}!")
        else:
            print("✗ Face registration failed or cancelled.")
        return

    from setup_wizard import is_setup_completed, run_cli_setup, run_setup_wizard

    setup_required = args.setup or not is_setup_completed()
    if setup_required:
        logger.info("Running First-Run Setup Wizard...")
        if args.no_gui:
            setup_saved = run_cli_setup()
        else:
            try:
                setup_saved = run_setup_wizard()
            except Exception as e:
                logger.warning(f"GUI Setup failed ({e}). Falling back to CLI setup.")
                setup_saved = run_cli_setup()

        if not setup_saved:
            logger.warning("Setup was cancelled or not saved; exiting.")
            return

        config.reload_config()
        try:
            from ai.llm_client import reset_llm_client
            reset_llm_client()
        except Exception:
            pass

    # Check internet connectivity gracefully
    try:
        import requests
        requests.get("https://google.com", timeout=3)
    except Exception:
        logger.warning("No internet connection detected. Running in offline mode.")
        print("[ZENITH] Note: Internet connection offline. Local tools and offline chat active.")

    if args.text:
        run_text_mode(skip_auth=args.no_auth)
    else:
        from core.brain import JarvisBrain
        try:
            brain = JarvisBrain(text_mode=False)
            brain.run_daemon()
        except KeyboardInterrupt:
            logger.info("Daemon interrupted by user.")
        except Exception as e:
            logger.error(f"Fatal daemon error: {e}", exc_info=True)
            print(f"[ZENITH] Voice daemon error ({e}). Falling back to text mode.")
            run_text_mode(skip_auth=args.no_auth)


if __name__ == "__main__":
    main()
