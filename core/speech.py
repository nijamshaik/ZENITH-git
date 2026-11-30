"""
ZENITH AI — Speech Engine (Multi-Backend)
Handles Text-to-Speech (TTS) and Speech-to-Text (STT) with graceful
fallback to console/text mode when audio devices or packages are absent.
"""

import logging
import os
import subprocess
import sys
import threading
import time

logger = logging.getLogger("zenith.speech")

_tts_lock = threading.Lock()
_pyttsx3_engine = None
_pyttsx3_broken = False
_engine_call_count = 0


def _get_tts_engine_setting() -> str:
    try:
        import config
        return getattr(config, "TTS_ENGINE", "auto").lower()
    except Exception:
        return os.getenv("TTS_ENGINE", "auto").lower()


def _pyttsx3_speak(text: str) -> bool:
    """Try speaking with pyttsx3. Returns True on success."""
    global _pyttsx3_engine, _pyttsx3_broken, _engine_call_count

    if _pyttsx3_broken:
        return False

    try:
        import pyttsx3
    except ImportError:
        logger.warning("pyttsx3 not installed")
        _pyttsx3_broken = True
        return False

    for attempt in range(2):
        try:
            if _pyttsx3_engine is None or _engine_call_count >= 15:
                if _pyttsx3_engine is not None:
                    try:
                        _pyttsx3_engine.stop()
                    except Exception:
                        pass
                _pyttsx3_engine = pyttsx3.init()
                from config import TTS_RATE, TTS_VOLUME
                _pyttsx3_engine.setProperty("rate", TTS_RATE)
                _pyttsx3_engine.setProperty("volume", TTS_VOLUME)
                voices = _pyttsx3_engine.getProperty("voices")
                if voices:
                    _pyttsx3_engine.setProperty("voice", voices[0].id)
                _engine_call_count = 0

            _pyttsx3_engine.say(text)
            _pyttsx3_engine.runAndWait()
            _engine_call_count += 1
            return True

        except RuntimeError as e:
            logger.warning(f"pyttsx3 RuntimeError (attempt {attempt + 1}): {e}")
            _pyttsx3_engine = None
        except Exception as e:
            logger.warning(f"pyttsx3 error (attempt {attempt + 1}): {type(e).__name__}: {e}")
            _pyttsx3_engine = None
            time.sleep(0.2)

    logger.error("pyttsx3 failed — switching to SAPI fallback")
    _pyttsx3_broken = True
    return False


def _sapi_speak(text: str) -> bool:
    """Speak using Windows SAPI via win32com."""
    if sys.platform != "win32":
        return False
    try:
        import win32com.client
        from config import TTS_RATE

        speaker = win32com.client.Dispatch("SAPI.SpVoice")
        sapi_rate = max(-10, min(10, (TTS_RATE - 170) // 10))
        speaker.Rate = sapi_rate
        speaker.Volume = 100
        speaker.Speak(text)
        return True
    except Exception as e:
        logger.error(f"win32com SAPI error: {e}")
        return _powershell_speak(text)


def _powershell_speak(text: str) -> bool:
    """Fallback: Speak using Windows SAPI via PowerShell script."""
    if sys.platform != "win32":
        return False
    script_path = None
    try:
        import tempfile
        from config import TTS_RATE

        sapi_rate = max(-10, min(10, (TTS_RATE - 150) // 20))
        safe_text = text.replace("'", "''").replace("\n", " ").replace("\r", " ")

        script_path = os.path.join(tempfile.gettempdir(), "_zenith_speak.ps1")
        with open(script_path, "w", encoding="utf-8") as f:
            f.write("Add-Type -AssemblyName System.Speech\n")
            f.write("$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer\n")
            f.write(f"$synth.Rate = {sapi_rate}\n")
            f.write("$synth.Volume = 100\n")
            f.write(f"$synth.Speak('{safe_text}')\n")

        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script_path],
            capture_output=True,
            text=True,
            timeout=30,
        )
        return True
    except Exception:
        return False
    finally:
        if script_path and os.path.exists(script_path):
            try:
                os.remove(script_path)
            except Exception:
                pass


def speak(text: str) -> None:
    """
    Speak text aloud using the best available TTS engine.
    Text is ALWAYS printed to console, and raw JSON/dict is blocked from TTS.
    """
    text = str(text).strip()

    if text.startswith("{") and text.endswith("}"):
        try:
            import json
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                for key in ("text", "answer", "response", "message", "result"):
                    if key in parsed and parsed[key]:
                        text = str(parsed[key]).strip()
                        break
                else:
                    text = "Done."
        except (json.JSONDecodeError, ValueError):
            pass

    if not text:
        return

    logger.info(f"[SPEAK] {text}")
    print(f"[ZENITH] {text}")

    engine_choice = _get_tts_engine_setting()
    if engine_choice == "none":
        return

    with _tts_lock:
        if engine_choice == "sapi":
            if not _sapi_speak(text):
                logger.debug(f"SAPI unavailable for: {text[:80]}")
        elif engine_choice == "pyttsx3":
            if not _pyttsx3_speak(text):
                logger.debug(f"pyttsx3 unavailable for: {text[:80]}")
        else:
            if not _pyttsx3_speak(text):
                if not _sapi_speak(text):
                    logger.debug(f"No audio TTS backend active for: {text[:80]}")


def listen(prompt: str = None) -> str:
    """
    Listen for voice input via microphone.
    Falls back to keyboard text input if SpeechRecognition or microphone is unavailable.
    """
    if prompt:
        speak(prompt)

    try:
        import speech_recognition as sr
        from config import LISTEN_PHRASE_LIMIT, LISTEN_TIMEOUT
    except ImportError as e:
        logger.warning(f"SpeechRecognition unavailable ({e}). Falling back to text input.")
        try:
            return input("You > ").lower().strip()
        except (KeyboardInterrupt, EOFError):
            return ""

    recognizer = sr.Recognizer()

    try:
        with sr.Microphone() as source:
            logger.debug("Listening...")
            print("[ZENITH] Listening...")
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.listen(
                source,
                timeout=LISTEN_TIMEOUT,
                phrase_time_limit=LISTEN_PHRASE_LIMIT,
            )
            command = recognizer.recognize_google(audio).lower().strip()
            logger.info(f"[HEARD] {command}")
            print(f"[ZENITH] Heard: {command}")
            return command

    except sr.WaitTimeoutError:
        logger.debug("Listen timeout")
        return ""
    except sr.UnknownValueError:
        logger.debug("Could not understand audio")
        return ""
    except sr.RequestError as e:
        logger.warning(f"Speech recognition network error: {e}")
        return ""
    except Exception as e:
        logger.warning(f"Microphone unavailable ({type(e).__name__}: {e}). Falling back to text input.")
        print("\n[ZENITH] (Microphone unavailable) Type command below:")
        try:
            return input("> ").lower().strip()
        except (KeyboardInterrupt, EOFError):
            return ""
