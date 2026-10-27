"""
ZENITH AI — Optical Character Recognition (OCR)
Dynamically discovers Tesseract-OCR installation without hardcoded paths.
Provides graceful fallbacks if Tesseract is not installed.
"""

import os
import shutil
import logging
from typing import Optional

logger = logging.getLogger("zenith.ocr")


def find_tesseract_binary() -> Optional[str]:
    """
    Search for tesseract.exe dynamically across:
    1. System PATH
    2. Standard Program Files locations
    3. Windows Registry
    """
    # 1. Check system PATH
    which_path = shutil.which("tesseract") or shutil.which("tesseract.exe")
    if which_path and os.path.isfile(which_path):
        return which_path

    # 2. Check standard Windows installation directories
    candidate_dirs = [
        os.path.expandvars(r"%ProgramFiles%\Tesseract-OCR\tesseract.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\Tesseract-OCR\tesseract.exe"),
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe"),
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ]
    for path in candidate_dirs:
        if os.path.isfile(path):
            return path

    # 3. Check Windows Registry (if on Windows)
    try:
        import winreg
        reg_keys = [
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\tesseract.exe"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Tesseract-OCR"),
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Tesseract-OCR"),
        ]
        for root_key, subkey in reg_keys:
            try:
                with winreg.OpenKey(root_key, subkey) as key:
                    val, _ = winreg.QueryValueEx(key, "")
                    if val and os.path.isfile(val):
                        return val
                    elif val and os.path.isdir(val):
                        t_exe = os.path.join(val, "tesseract.exe")
                        if os.path.isfile(t_exe):
                            return t_exe
            except Exception:
                continue
    except Exception:
        pass

    return None


def init_tesseract() -> bool:
    """Initialize pytesseract with the discovered binary."""
    try:
        import pytesseract
        bin_path = find_tesseract_binary()
        if bin_path:
            pytesseract.pytesseract.tesseract_cmd = bin_path
            logger.info(f"Tesseract-OCR found: {bin_path}")
            return True
        else:
            logger.warning("Tesseract-OCR executable not found on this system.")
            return False
    except ImportError:
        logger.warning("pytesseract package not installed.")
        return False


def OCR():
    """Live OCR video stream test."""
    if not init_tesseract():
        print("[OCR] Tesseract is not installed on this computer. OCR features are disabled.")
        return

    import cv2
    import pytesseract

    frameWidth = 640
    frameHeight = 480
    brightness = 180

    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cap.isOpened():
        cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("[OCR] Unable to open camera for OCR.")
        return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, frameWidth)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, frameHeight)
    cap.set(cv2.CAP_PROP_BRIGHTNESS, brightness)

    print("[OCR] Starting live OCR window. Press 'q' to quit.")
    try:
        while True:
            success, img = cap.read()
            if not success or img is None:
                break

            imgT = img.copy()
            try:
                text = pytesseract.image_to_string(img, lang="eng").replace("\n\x0c", "").strip()
                if text:
                    print(f"[OCR] {text}")
                    cv2.putText(
                        imgT, text[:40], (20, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2, cv2.LINE_AA
                    )
            except Exception as e:
                logger.error(f"OCR frame error: {e}")

            cv2.imshow("ZENITH OCR Scanner", imgT)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    OCR()