"""
ZENITH AI — Intent Classifier
Uses fast keyword/regex classification first, then LLM intent analysis,
with fuzzy app/website resolution.
"""

import logging
import re
from typing import Optional

logger = logging.getLogger("zenith.intent")


class IntentClassifier:
    """Classifies user commands into structured intents with entities."""

    def __init__(self):
        self._llm = None

    @property
    def llm(self):
        """Lazy-load LLM client."""
        if self._llm is None:
            try:
                from ai.llm_client import get_llm_client
                self._llm = get_llm_client()
            except Exception as e:
                logger.warning(f"LLM client unavailable: {e}")
        return self._llm

    def classify(self, command: str) -> dict:
        """
        Classify a user command.
        Returns: {"intent": str, "entities": dict, "confidence": float, "task_plan": list[str]}
        """
        if not command or not command.strip():
            return {
                "intent": "unknown",
                "entities": {},
                "confidence": 0.0,
                "task_plan": [],
            }

        command_lower = command.lower().strip()

        # First: keyword/pattern classification (fast path)
        keyword_result = self._keyword_classify(command_lower, original=command.strip())
        if keyword_result and keyword_result["confidence"] >= 0.8:
            logger.info(
                f"Keyword match: intent={keyword_result['intent']} "
                f"confidence={keyword_result['confidence']}"
            )
            return keyword_result

        # Second: LLM classification
        if self.llm:
            try:
                llm_result = self.llm.analyze_intent(command)
                if llm_result.get("intent") and llm_result["intent"] != "unknown":
                    llm_result = self._resolve_entities(llm_result)
                    logger.info(
                        f"LLM match: intent={llm_result['intent']} "
                        f"confidence={llm_result.get('confidence', 0)}"
                    )
                    return llm_result
            except Exception as e:
                logger.error(f"LLM classification error: {e}")

        if keyword_result:
            return keyword_result

        return {
            "intent": "chat",
            "entities": {"query": command},
            "confidence": 0.3,
            "task_plan": [f"Respond conversationally to: {command}"],
        }

    def _resolve_entities(self, intent_data: dict) -> dict:
        """Resolve app/website names in entities using app_resolver."""
        entities = intent_data.get("entities", {})
        intent = intent_data.get("intent", "")

        if intent in ("open_app", "open_website") and entities.get("app"):
            from core.app_resolver import resolve_target
            resolved = resolve_target(entities["app"])
            if resolved["type"] == "website":
                intent_data["intent"] = "open_website"
                entities["url"] = resolved["url"]
                entities["app"] = resolved["name"]
            elif resolved["type"] == "app":
                intent_data["intent"] = "open_app"
                entities["app"] = resolved["name"]

        return intent_data

    def _keyword_classify(self, command: str, original: str = "") -> Optional[dict]:
        """Fast keyword-based intent classification with dynamic resolution."""
        orig = original or command

        # === EXIT ===
        if re.search(r"\b(bye|exit|quit|goodbye)\b", command) or command.strip() == "stop":
            return {
                "intent": "exit",
                "entities": {},
                "confidence": 0.95,
                "task_plan": ["Shutdown ZENITH"],
            }

        # === CAPABILITIES ===
        if any(p in command for p in ["list capabilities", "list commands", "what commands"]):
            return {
                "intent": "list_capabilities",
                "entities": {},
                "confidence": 0.9,
                "task_plan": ["List available capabilities"],
            }

        # === GREETINGS ===
        if any(w in command for w in [
            "hello", "hi jarvis", "hey jarvis", "hi zenith", "hey zenith",
            "hi ", "hey ", "good morning", "good night", "good afternoon",
            "good evening", "how are you", "what's up", "sup",
        ]):
            return {
                "intent": "chat",
                "entities": {"query": orig},
                "confidence": 0.85,
                "task_plan": ["Respond with greeting"],
            }

        # === FACE REGISTRATION & BIOMETRICS ===
        if any(w in command for w in [
            "register face", "register my face", "re-register face",
            "re register face", "update face", "enroll face",
        ]):
            return {
                "intent": "register_face",
                "entities": {},
                "confidence": 0.95,
                "task_plan": ["Enroll user face"],
            }
        if any(w in command for w in ["reset face", "delete face", "clear face data", "reset face data"]):
            return {
                "intent": "reset_face",
                "entities": {},
                "confidence": 0.95,
                "task_plan": ["Reset face data"],
            }
        if any(w in command for w in ["open setup", "open settings", "setup wizard", "run setup"]):
            return {
                "intent": "open_setup",
                "entities": {},
                "confidence": 0.95,
                "task_plan": ["Open setup wizard"],
            }

        # === OCR & COMPUTER VISION ===
        m_ocr_file = re.match(r"(?:ocr|read text from|extract text from|scan text from)\s+(?:image\s+|file\s+)?(.+)", orig, re.IGNORECASE)
        if m_ocr_file:
            target = m_ocr_file.group(1).strip().strip('"').strip("'")
            tl = target.lower()
            if tl in ("screen", "the screen", "my screen", "screenshot"):
                return {
                    "intent": "ocr",
                    "entities": {"mode": "screen"},
                    "confidence": 0.92,
                    "task_plan": ["Capture screen and run OCR"],
                }
            if tl in ("camera", "webcam", "the camera"):
                return {
                    "intent": "ocr",
                    "entities": {"mode": "camera"},
                    "confidence": 0.92,
                    "task_plan": ["Capture camera frame and run OCR"],
                }
            return {
                "intent": "ocr",
                "entities": {"mode": "image", "filename": target},
                "confidence": 0.9,
                "task_plan": [f"Extract text from {target}"],
            }

        if any(p in command for p in ["read screen", "scan screen", "ocr screen", "text on screen"]):
            return {
                "intent": "ocr",
                "entities": {"mode": "screen"},
                "confidence": 0.92,
                "task_plan": ["Capture screen and run OCR"],
            }

        if any(p in command for p in ["capture photo", "take photo", "take a photo", "take picture", "take a picture"]):
            return {
                "intent": "capture_photo",
                "entities": {},
                "confidence": 0.92,
                "task_plan": ["Capture photo from webcam"],
            }

        if command == "open camera" or command == "launch camera":
            return {
                "intent": "open_camera",
                "entities": {},
                "confidence": 0.92,
                "task_plan": ["Open camera application"],
            }

        # === SYSTEM CONTROL ===
        for word, action in [
            ("shutdown", "shutdown"), ("shut down", "shutdown"),
            ("restart", "restart"), ("reboot", "restart"),
            ("lock system", "lock"), ("lock screen", "lock"), ("lock workstation", "lock"), ("lock pc", "lock"),
            ("sleep", "sleep"), ("hibernate", "sleep"),
        ]:
            if word in command:
                return {
                    "intent": "system_control",
                    "entities": {"action": action},
                    "confidence": 0.9,
                    "task_plan": [f"System {action}"],
                }
        if command == "lock":
            return {
                "intent": "system_control",
                "entities": {"action": "lock"},
                "confidence": 0.9,
                "task_plan": ["System lock"],
            }

        # === KILL PROCESS ===
        m_kill = re.match(r"(?:kill|terminate|force close)\s+(?:process\s+)?(.+)", command)
        if m_kill:
            return {
                "intent": "kill_process",
                "entities": {"target": m_kill.group(1).strip()},
                "confidence": 0.88,
                "task_plan": [f"Terminate process {m_kill.group(1).strip()}"],
            }

        # === VOLUME ===
        if "volume up" in command or "increase volume" in command or "louder" in command:
            return {
                "intent": "volume_control",
                "entities": {"action": "volume_up"},
                "confidence": 0.9,
                "task_plan": ["Volume up"],
            }
        if "volume down" in command or "decrease volume" in command or "quieter" in command:
            return {
                "intent": "volume_control",
                "entities": {"action": "volume_down"},
                "confidence": 0.9,
                "task_plan": ["Volume down"],
            }
        if "mute" in command or "unmute" in command:
            return {
                "intent": "volume_control",
                "entities": {"action": "mute"},
                "confidence": 0.9,
                "task_plan": ["Toggle mute"],
            }

        # === BRIGHTNESS ===
        m_bright = re.search(r"brightness\s*(?:to\s*)?(\d+)", command)
        if m_bright:
            return {
                "intent": "brightness",
                "entities": {"level": m_bright.group(1)},
                "confidence": 0.9,
                "task_plan": [f"Set brightness to {m_bright.group(1)}%"],
            }

        # === TIMER ===
        m_timer = re.search(r"timer\s+(?:for\s+)?(\d+)\s*(seconds?|secs?|minutes?|mins?|hours?|hrs?)?", command)
        if m_timer:
            val = int(m_timer.group(1))
            unit = (m_timer.group(2) or "seconds").lower()
            if unit.startswith("min"):
                val *= 60
            elif unit.startswith(("hour", "hr")):
                val *= 3600
            return {
                "intent": "set_timer",
                "entities": {"seconds": val},
                "confidence": 0.9,
                "task_plan": [f"Set timer for {val} seconds"],
            }

        # === CLIPBOARD ===
        m_copy = re.match(r"copy\s+(.+?)\s+to clipboard", orig, re.IGNORECASE)
        if m_copy:
            return {
                "intent": "clipboard",
                "entities": {"action": "copy", "text": m_copy.group(1).strip()},
                "confidence": 0.9,
                "task_plan": ["Copy text to clipboard"],
            }
        if any(p in command for p in ["read clipboard", "what is in clipboard", "what is in my clipboard", "show clipboard"]):
            return {
                "intent": "clipboard",
                "entities": {"action": "paste"},
                "confidence": 0.9,
                "task_plan": ["Read clipboard"],
            }

        # === WINDOW CONTROL ===
        m_win = re.match(r"(minimize|maximize|close)\s+window(?:\s+(.+))?", command)
        if m_win:
            return {
                "intent": "window_control",
                "entities": {"action": m_win.group(1), "target": (m_win.group(2) or "").strip()},
                "confidence": 0.88,
                "task_plan": [f"{m_win.group(1).title()} window"],
            }

        # === SCREENSHOT ===
        if "screenshot" in command or "screen capture" in command:
            return {
                "intent": "screenshot",
                "entities": {},
                "confidence": 0.95,
                "task_plan": ["Take screenshot"],
            }

        # === WEATHER ===
        if "weather" in command:
            m = re.search(r"weather (?:in|for|at) (.+)", command)
            city = m.group(1).strip() if m else ""
            return {
                "intent": "weather",
                "entities": {"city": city},
                "confidence": 0.9,
                "task_plan": [f"Get weather{' for ' + city if city else ''}"],
            }

        # === INFO QUERIES ===
        for word, query in [
            ("what time", "time"), ("current time", "time"), ("the time", "time"),
            ("today's date", "date"), ("what date", "date"), ("the date", "date"),
            ("battery", "battery"), ("battery level", "battery"),
            ("system info", "system_info"), ("system information", "system_info"),
            ("check internet", "internet"), ("internet status", "internet"),
            ("tell me a joke", "joke"), ("joke", "joke"),
        ]:
            if word in command:
                return {
                    "intent": "get_info",
                    "entities": {"query": query},
                    "confidence": 0.9,
                    "task_plan": [f"Get {query}"],
                }

        # === SEARCH ===
        m = re.match(r"search (?:google|web|the web) (?:for )?(.+)", command)
        if m:
            return {
                "intent": "search",
                "entities": {"query": m.group(1).strip(), "engine": "google"},
                "confidence": 0.85,
                "task_plan": [f"Search Google for: {m.group(1).strip()}"],
            }

        m = re.match(r"search youtube (?:for )?(.+)", command)
        if m:
            return {
                "intent": "search",
                "entities": {"query": m.group(1).strip(), "engine": "youtube"},
                "confidence": 0.85,
                "task_plan": [f"Search YouTube for: {m.group(1).strip()}"],
            }

        m = re.match(r"(?:google|search for) (.+)", command)
        if m:
            return {
                "intent": "search",
                "entities": {"query": m.group(1).strip(), "engine": "google"},
                "confidence": 0.8,
                "task_plan": [f"Search for: {m.group(1).strip()}"],
            }

        # === PLAY MEDIA ===
        m = re.match(r"play (?:music |song |video )?(.+)", command)
        if m:
            return {
                "intent": "play_media",
                "entities": {"query": m.group(1).strip()},
                "confidence": 0.8,
                "task_plan": [f"Play: {m.group(1).strip()}"],
            }

        # === SEND EMAIL ===
        m = re.match(
            r"send (?:an? )?email to (.+?)\s+(?:saying|with message|body)\s+(.+)",
            orig,
            re.IGNORECASE,
        )
        if m:
            return {
                "intent": "send_email",
                "entities": {
                    "recipient": m.group(1).strip(),
                    "body": m.group(2).strip(),
                },
                "confidence": 0.85,
                "task_plan": [f"Send email to {m.group(1).strip()}"],
            }

        # === SEND WHATSAPP ===
        m = re.match(
            r"(?:send (?:a )?whatsapp (?:message )?to|message|whatsapp)\s+(\S+)\s+(?:saying\s+)?(.+)",
            orig,
            re.IGNORECASE,
        )
        if m:
            return {
                "intent": "send_whatsapp",
                "entities": {
                    "recipient": m.group(1).strip(),
                    "body": m.group(2).strip(),
                },
                "confidence": 0.85,
                "task_plan": [f"Send WhatsApp to {m.group(1).strip()}"],
            }

        # === FILE OPERATIONS ===
        m = re.match(r"create (?:a )?folder (.+)", orig, re.IGNORECASE)
        if m:
            return {
                "intent": "file_operation",
                "entities": {"action": "create_folder", "filename": m.group(1).strip()},
                "confidence": 0.9,
                "task_plan": [f"Create folder: {m.group(1).strip()}"],
            }

        m = re.match(r"create (?:a )?file (.+)", orig, re.IGNORECASE)
        if m:
            return {
                "intent": "file_operation",
                "entities": {"action": "create_file", "filename": m.group(1).strip()},
                "confidence": 0.9,
                "task_plan": [f"Create file: {m.group(1).strip()}"],
            }

        m = re.match(r"delete (?:the )?(?:file|folder)\s+(.+)", orig, re.IGNORECASE)
        if m:
            return {
                "intent": "file_operation",
                "entities": {"action": "delete", "filename": m.group(1).strip()},
                "confidence": 0.9,
                "task_plan": [f"Delete: {m.group(1).strip()}"],
            }

        # === OPEN (dynamic — uses app_resolver) ===
        m = re.match(r"open (.+)", command)
        if m:
            target = m.group(1).strip()
            from core.app_resolver import resolve_target
            resolved = resolve_target(target)

            if resolved["type"] == "website":
                return {
                    "intent": "open_website",
                    "entities": {"url": resolved["url"], "app": resolved["name"]},
                    "confidence": 0.85,
                    "task_plan": [f"Open website: {resolved['name']}"],
                }
            elif resolved["type"] == "app":
                return {
                    "intent": "open_app",
                    "entities": {"app": resolved["name"]},
                    "confidence": 0.85,
                    "task_plan": [f"Open application: {resolved['name']}"],
                }
            else:
                return {
                    "intent": "open_app",
                    "entities": {"app": target},
                    "confidence": 0.6,
                    "task_plan": [f"Try to open: {target}"],
                }

        return None


# ============================================
# SINGLETON
# ============================================
_classifier = None


def get_classifier() -> IntentClassifier:
    """Get or create global intent classifier."""
    global _classifier
    if _classifier is None:
        _classifier = IntentClassifier()
    return _classifier


def reset_classifier() -> None:
    """Reset cached classifier singleton."""
    global _classifier
    _classifier = None
