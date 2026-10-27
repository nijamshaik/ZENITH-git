"""
ZENITH AI — Face & State Reset Utility
Cleans user biometric data, training models, and temporary samples in %APPDATA%\ZENITH.
"""

import shutil
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger("reset_faces")


def reset_all_face_data():
    """
    Cleans all biometric and face data stored in %APPDATA%\\ZENITH.
    """
    logger.info("Starting fresh: Cleaning all face registration data...")

    from config import (
        SAMPLES_DIR, TRAINER_PATH, TRAINER_DIR,
        USERS_FILE, INTRUDERS_DIR, REGISTERED_FACES_DIR,
        MEMORY_DIR
    )

    # 1. Clear memory
    if MEMORY_DIR.exists():
        logger.info(f"Clearing memory files in {MEMORY_DIR}...")
        for file in MEMORY_DIR.glob("*.json"):
            try: file.unlink()
            except Exception: pass
    else:
        MEMORY_DIR.mkdir(parents=True, exist_ok=True)

    # 2. Clear samples
    if SAMPLES_DIR.exists():
        logger.info(f"Clearing samples in {SAMPLES_DIR}...")
        for file in SAMPLES_DIR.glob("*.jpg"):
            try: file.unlink()
            except Exception: pass
    else:
        SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

    # 3. Delete trainer file
    if TRAINER_PATH.exists():
        logger.info(f"Deleting trainer model: {TRAINER_PATH}")
        try: TRAINER_PATH.unlink()
        except Exception: pass

    TRAINER_DIR.mkdir(parents=True, exist_ok=True)

    # 4. Reset users.json
    if USERS_FILE.exists():
        try: USERS_FILE.unlink()
        except Exception: pass

    with open(USERS_FILE, "w", encoding="utf-8") as f:
        f.write("{}")

    # 5. Clear intruders
    if INTRUDERS_DIR.exists():
        logger.info(f"Clearing intruder logs in {INTRUDERS_DIR}...")
        for file in INTRUDERS_DIR.glob("*.jpg"):
            try: file.unlink()
            except Exception: pass
    else:
        INTRUDERS_DIR.mkdir(parents=True, exist_ok=True)

    # 6. Clear registered faces
    if REGISTERED_FACES_DIR.exists():
        logger.info(f"Clearing registered faces in {REGISTERED_FACES_DIR}...")
        for item in REGISTERED_FACES_DIR.glob("*"):
            try:
                if item.is_file():
                    item.unlink()
                elif item.is_dir():
                    shutil.rmtree(item)
            except Exception: pass
    else:
        REGISTERED_FACES_DIR.mkdir(parents=True, exist_ok=True)

    logger.info("Face data successfully reset.")


if __name__ == "__main__":
    reset_all_face_data()
