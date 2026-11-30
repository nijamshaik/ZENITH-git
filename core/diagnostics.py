"""
ZENITH AI — System, Hardware & Dependency Readiness Diagnostics
Checks webcam, microphone/PyAudio, OpenCV LBPH, Tesseract-OCR,
TTS engine, AppData write permissions, and LLM API key configuration.
"""

import logging
import os
import sys
from typing import Any, Dict, List

logger = logging.getLogger("zenith.diagnostics")


def check_appdata_writable() -> Dict[str, Any]:
    """Verify %APPDATA%\\ZENITH is writable."""
    from config import USER_DATA_DIR
    probe = USER_DATA_DIR / ".write_probe"
    try:
        USER_DATA_DIR.mkdir(parents=True, exist_ok=True)
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return {"name": "AppData Storage", "ok": True, "detail": str(USER_DATA_DIR)}
    except Exception as exc:
        return {"name": "AppData Storage", "ok": False, "detail": f"Cannot write to {USER_DATA_DIR}: {exc}"}


def check_opencv_face() -> Dict[str, Any]:
    """Verify OpenCV and cv2.face (opencv-contrib-python) + Haar cascade exist."""
    from config import CASCADE_PATH
    try:
        import cv2
        has_face = hasattr(cv2, "face") and hasattr(cv2.face, "LBPHFaceRecognizer_create")
        cascade_ok = CASCADE_PATH.exists() or os.path.exists(
            os.path.join(getattr(cv2, "data", type("", (), {"haarcascades": ""})).haarcascades, "haarcascade_frontalface_default.xml")
        )
        if has_face and cascade_ok:
            return {"name": "Face Biometrics (OpenCV LBPH)", "ok": True, "detail": f"OpenCV {cv2.__version__}"}
        if not has_face:
            return {
                "name": "Face Biometrics (OpenCV LBPH)",
                "ok": False,
                "detail": "cv2.face missing. Install 'opencv-contrib-python'.",
            }
        return {"name": "Face Biometrics (OpenCV LBPH)", "ok": False, "detail": "Haar cascade XML not found."}
    except ImportError as exc:
        return {"name": "Face Biometrics (OpenCV LBPH)", "ok": False, "detail": f"OpenCV missing: {exc}"}


def check_camera(probe_device: bool = False) -> Dict[str, Any]:
    """Check if a webcam is accessible (optional live probe)."""
    if not probe_device:
        return {"name": "Camera Hardware", "ok": True, "detail": "Skipped live probe (use --check-hardware to probe)"}
    try:
        import cv2
        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW) if sys.platform == "win32" else cv2.VideoCapture(0)
        if not cap.isOpened():
            cap = cv2.VideoCapture(0)
        opened = cap.isOpened()
        cap.release()
        if opened:
            return {"name": "Camera Hardware", "ok": True, "detail": "Webcam accessible at index 0"}
        return {"name": "Camera Hardware", "ok": False, "detail": "No webcam accessible (use --no-auth or text mode)"}
    except Exception as exc:
        return {"name": "Camera Hardware", "ok": False, "detail": f"Camera check failed: {exc}"}


def check_microphone(probe_device: bool = False) -> Dict[str, Any]:
    """Check SpeechRecognition and PyAudio availability."""
    try:
        import speech_recognition as sr  # noqa: F401
    except ImportError:
        return {
            "name": "Voice Input (STT)",
            "ok": False,
            "detail": "SpeechRecognition not installed (text mode --text still works).",
        }

    try:
        import pyaudio  # noqa: F401
    except ImportError:
        return {
            "name": "Voice Input (STT)",
            "ok": False,
            "detail": "PyAudio not installed (text mode --text still works).",
        }

    if not probe_device:
        return {"name": "Voice Input (STT)", "ok": True, "detail": "SpeechRecognition + PyAudio installed"}

    try:
        names = sr.Microphone.list_microphone_names()
        if names:
            return {"name": "Voice Input (STT)", "ok": True, "detail": f"{len(names)} microphone(s) detected"}
        return {"name": "Voice Input (STT)", "ok": False, "detail": "No microphone devices found (falling back to text mode)"}
    except Exception as exc:
        return {"name": "Voice Input (STT)", "ok": False, "detail": f"Microphone unavailable: {exc}"}


def check_tts() -> Dict[str, Any]:
    """Check TTS engine availability."""
    has_pyttsx3 = False
    try:
        import pyttsx3  # noqa: F401
        has_pyttsx3 = True
    except ImportError:
        pass

    has_sapi = False
    if sys.platform == "win32":
        try:
            import win32com.client  # noqa: F401
            has_sapi = True
        except ImportError:
            pass

    if has_pyttsx3 or has_sapi:
        engines = []
        if has_pyttsx3:
            engines.append("pyttsx3")
        if has_sapi:
            engines.append("Windows SAPI")
        return {"name": "Voice Output (TTS)", "ok": True, "detail": ", ".join(engines)}
    return {"name": "Voice Output (TTS)", "ok": False, "detail": "No TTS backend found (console text output active)"}


def check_tesseract() -> Dict[str, Any]:
    """Check Tesseract-OCR binary availability."""
    try:
        from OCR import find_tesseract_binary
        import pytesseract  # noqa: F401
        bin_path = find_tesseract_binary()
        if bin_path:
            return {"name": "OCR (Tesseract)", "ok": True, "detail": bin_path}
        return {
            "name": "OCR (Tesseract)",
            "ok": False,
            "detail": "Tesseract binary not found (optional: install Tesseract-OCR for screen/image OCR).",
        }
    except ImportError:
        return {
            "name": "OCR (Tesseract)",
            "ok": False,
            "detail": "pytesseract package not installed (optional).",
        }


def check_llm_keys() -> Dict[str, Any]:
    """Check whether at least one LLM API key is configured."""
    import config
    config.reload_config()
    configured = []
    if config.GROQ_API_KEY:
        configured.append("Groq")
    if config.GEMINI_API_KEY:
        configured.append("Gemini")
    if config.OPENAI_API_KEY:
        configured.append("OpenAI-compatible")
    if configured:
        return {
            "name": "LLM API Keys",
            "ok": True,
            "detail": f"Configured: {', '.join(configured)} (active: {config.LLM_PROVIDER})",
        }
    return {
        "name": "LLM API Keys",
        "ok": False,
        "detail": "No API key configured — offline fallback active. Run '--setup' to configure.",
    }


def run_diagnostics(probe_hardware: bool = False) -> List[Dict[str, Any]]:
    """Run all readiness checks and return structured status items."""
    return [
        check_appdata_writable(),
        check_llm_keys(),
        check_opencv_face(),
        check_camera(probe_device=probe_hardware),
        check_microphone(probe_device=probe_hardware),
        check_tts(),
        check_tesseract(),
    ]


def format_diagnostics_report(results: List[Dict[str, Any]]) -> str:
    """Format diagnostic checks into a readable report."""
    lines = ["ZENITH System Readiness Check:"]
    for item in results:
        mark = "OK  " if item["ok"] else "WARN"
        lines.append(f"  [{mark}] {item['name']}: {item['detail']}")
    return "\n".join(lines)
