"""Reset face-recognition data stored in the user's ZENITH profile."""

import logging
import shutil
import sys

logger = logging.getLogger("zenith.reset_faces")


def _clear_directory(directory) -> None:
    """Clear contents from a dedicated ZENITH biometric-data directory."""
    directory.mkdir(parents=True, exist_ok=True)
    for item in directory.iterdir():
        if item.is_symlink() or item.is_file():
            item.unlink()
        elif item.is_dir():
            shutil.rmtree(item)


def reset_all_face_data() -> None:
    """Remove enrolled face samples/models while preserving memory and settings."""
    from config import (
        INTRUDERS_DIR,
        REGISTERED_FACES_DIR,
        SAMPLES_DIR,
        TRAINER_DIR,
        TRAINER_PATH,
        USERS_FILE,
    )

    logger.info("Removing ZENITH face enrollment data")
    _clear_directory(SAMPLES_DIR)
    _clear_directory(INTRUDERS_DIR)
    _clear_directory(REGISTERED_FACES_DIR)

    TRAINER_DIR.mkdir(parents=True, exist_ok=True)
    if TRAINER_PATH.exists():
        TRAINER_PATH.unlink()

    USERS_FILE.parent.mkdir(parents=True, exist_ok=True)
    USERS_FILE.write_text("{}", encoding="utf-8")
    logger.info("Face enrollment data reset; memory and settings were preserved")


def _run_cli_reset() -> int:
    """Require owner verification and an explicit typed confirmation."""
    from config import FACE_AUTH_ENABLED
    from face_recognition_module import is_trained
    from security.auth import verify_enrolled_owner

    if (
        FACE_AUTH_ENABLED
        and is_trained()
        and not verify_enrolled_owner()
    ):
        print("Face data reset denied: owner verification failed.")
        return 1

    try:
        confirmation = input(
            "This removes enrolled face data. Type RESET to continue: "
        ).strip()
    except (EOFError, KeyboardInterrupt):
        confirmation = ""

    if confirmation != "RESET":
        print("Face data reset cancelled.")
        return 1

    reset_all_face_data()
    print("Face enrollment data reset. Memory and settings were preserved.")
    return 0


if __name__ == "__main__":
    sys.exit(_run_cli_reset())
