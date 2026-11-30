"""
ZENITH AI — Media Module
Handles screenshots, playing media, and camera operations.
Saves captures into %APPDATA%\\ZENITH so installed Program Files dirs stay read-only.
"""

import logging
import subprocess
import sys
import time
import webbrowser

logger = logging.getLogger("zenith.modules.media")


def take_screenshot() -> str:
    """Capture a screenshot and save it in %APPDATA%\\ZENITH\\screenshots."""
    try:
        import pyautogui
        from config import SCREENSHOTS_DIR

        SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
        timestamp = int(time.time())
        out_path = SCREENSHOTS_DIR / f"screenshot_{timestamp}.png"
        img = pyautogui.screenshot()
        img.save(str(out_path))
        logger.info(f"Screenshot saved: {out_path}")

        try:
            from core.memory import get_memory
            get_memory().set_context("last_file", str(out_path))
        except Exception:
            pass

        return f"Screenshot saved to {out_path}"
    except ImportError:
        return "pyautogui not installed for screenshots."
    except Exception as e:
        logger.error(f"Screenshot error: {e}")
        return f"Failed to take screenshot: {e}"


def play_media(query: str) -> str:
    """Play music/video on YouTube."""
    if not query or not str(query).strip():
        return "Please specify what you would like to play."
    clean_query = str(query).strip()
    try:
        import pywhatkit
        pywhatkit.playonyt(clean_query)
        logger.info(f"Playing on YouTube: {clean_query}")
        return f"Playing {clean_query}"
    except ImportError:
        import urllib.parse
        url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(clean_query)}"
        webbrowser.open(url)
        return f"Searching YouTube for: {clean_query}"
    except Exception as e:
        logger.error(f"Play media error: {e}")
        return f"Failed to play {clean_query}: {e}"


def open_camera() -> str:
    """Open the Windows system camera app."""
    try:
        if sys.platform == "win32":
            import os
            os.startfile("microsoft.windows.camera:")
            return "Opening camera"
        return "Camera app launch is only supported on Windows."
    except Exception as e:
        logger.error(f"Open camera error: {e}")
        return f"Failed to open camera: {e}"


def capture_photo() -> str:
    """Capture a photo from webcam into %APPDATA%\\ZENITH\\captures."""
    try:
        import cv2
        from config import CAPTURES_DIR

        CAPTURES_DIR.mkdir(parents=True, exist_ok=True)
        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW) if sys.platform == "win32" else cv2.VideoCapture(0)
        if not cap.isOpened():
            cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            return "Camera not accessible"
        try:
            ret, frame = cap.read()
        finally:
            cap.release()
        if ret and frame is not None:
            timestamp = int(time.time())
            out_path = CAPTURES_DIR / f"photo_{timestamp}.jpg"
            cv2.imwrite(str(out_path), frame)
            logger.info(f"Photo saved: {out_path}")
            return f"Photo saved to {out_path}"
        return "Failed to capture photo"
    except ImportError:
        return "OpenCV not installed for camera"
    except Exception as e:
        return f"Camera error: {e}"


# Module capabilities for auto-registration
CAPABILITIES = {
    "screenshot": {
        "handler": lambda entities: take_screenshot(),
        "description": "Take a screenshot",
        "dangerous": False,
    },
    "play_media": {
        "handler": lambda entities: play_media(entities.get("query", "")),
        "description": "Play music or video",
        "dangerous": False,
    },
    "open_camera": {
        "handler": lambda entities: open_camera(),
        "description": "Open system camera application",
        "dangerous": False,
    },
    "capture_photo": {
        "handler": lambda entities: capture_photo(),
        "description": "Capture a photo using webcam",
        "dangerous": False,
    },
}
