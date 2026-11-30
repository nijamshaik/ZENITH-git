"""
ZENITH AI — Optical Character Recognition (OCR) Module
Extracts text from screen captures, image files, or webcam frames
using Tesseract-OCR with graceful degradation if Tesseract is absent.
"""

import logging
import os
import time
from pathlib import Path

logger = logging.getLogger("zenith.modules.ocr")


def _tesseract_missing_message() -> str:
    return (
        "Tesseract-OCR is not installed on this computer. "
        "Install Tesseract-OCR (e.g. from UB-Mannheim/tesseract on Windows) "
        "to enable text extraction from images and screenshots."
    )


def ocr_image(image_path: str) -> str:
    """Extract text from an existing image file."""
    if not image_path or not str(image_path).strip():
        return "Please specify an image file path for OCR."

    from security.auth import validate_safe_path
    ok, resolved = validate_safe_path(image_path)
    if not ok:
        return resolved

    if not os.path.isfile(resolved):
        return f"Image file not found: {resolved}"

    from OCR import init_tesseract
    if not init_tesseract():
        return _tesseract_missing_message()

    try:
        import pytesseract
        from PIL import Image

        with Image.open(resolved) as img:
            text = pytesseract.image_to_string(img, lang="eng").replace("\n\x0c", "").strip()

        if not text:
            return f"No readable text was detected in {Path(resolved).name}."
        logger.info(f"OCR extracted {len(text)} chars from {resolved}")
        return f"Extracted text: {text}"
    except Exception as exc:
        logger.error(f"OCR image error: {exc}")
        return f"Failed to extract text from image: {exc}"


def ocr_screen() -> str:
    """Capture the current screen into %APPDATA%\\ZENITH\\screenshots and extract text."""
    from OCR import init_tesseract
    if not init_tesseract():
        return _tesseract_missing_message()

    try:
        import pyautogui
        import pytesseract
        from config import SCREENSHOTS_DIR

        SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
        out_path = SCREENSHOTS_DIR / f"ocr_screen_{int(time.time())}.png"
        img = pyautogui.screenshot()
        img.save(str(out_path))

        text = pytesseract.image_to_string(img, lang="eng").replace("\n\x0c", "").strip()
        if not text:
            return f"Screenshot saved to {out_path}, but no readable text was detected."
        logger.info(f"Screen OCR extracted {len(text)} chars")
        return f"Screen text: {text}"
    except ImportError as exc:
        return f"Screen OCR dependency missing: {exc}"
    except Exception as exc:
        logger.error(f"Screen OCR error: {exc}")
        return f"Failed to read text from screen: {exc}"


def ocr_camera() -> str:
    """Capture a single webcam frame and extract text from it."""
    from OCR import init_tesseract
    if not init_tesseract():
        return _tesseract_missing_message()

    try:
        import cv2
        import pytesseract
        from config import CAPTURES_DIR

        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            return "Camera not accessible for OCR."

        try:
            ret, frame = cap.read()
        finally:
            cap.release()

        if not ret or frame is None:
            return "Failed to capture frame from camera."

        CAPTURES_DIR.mkdir(parents=True, exist_ok=True)
        out_path = CAPTURES_DIR / f"ocr_cam_{int(time.time())}.jpg"
        cv2.imwrite(str(out_path), frame)

        text = pytesseract.image_to_string(frame, lang="eng").replace("\n\x0c", "").strip()
        if not text:
            return "Captured a camera image, but no readable text was detected."
        return f"Camera OCR text: {text}"
    except ImportError as exc:
        return f"Camera OCR dependency missing: {exc}"
    except Exception as exc:
        logger.error(f"Camera OCR error: {exc}")
        return f"Camera OCR failed: {exc}"


def handle_ocr(mode: str = "screen", filename: str = "") -> str:
    """Route OCR request to image, camera, or screen mode."""
    if filename:
        return ocr_image(filename)
    mode_clean = (mode or "screen").lower().strip()
    if mode_clean == "camera":
        return ocr_camera()
    if mode_clean == "image":
        return "Please specify the image file path to scan."
    return ocr_screen()


CAPABILITIES = {
    "ocr": {
        "handler": lambda entities: handle_ocr(
            mode=entities.get("mode", "screen"),
            filename=entities.get("filename", entities.get("target", "")),
        ),
        "description": "Extract text from screen, image file, or camera using OCR",
        "dangerous": False,
    },
}
