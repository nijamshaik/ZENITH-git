"""
ZENITH AI — Universal Task Executor
Dynamic task dispatch engine with strict allow-listing and confirmation gates.
"""

import importlib
import logging
from typing import Callable, Optional

from security.auth import SENSITIVE_INTENTS, is_intent_allowed

logger = logging.getLogger("zenith.executor")


class TaskExecutor:
    """
    Dynamic task execution engine.
    Modules register capabilities as {intent: config} dictionaries.
    Enforces allow-listing and explicit user confirmation for sensitive actions.
    """

    def __init__(self):
        self._handlers = {}  # intent -> {"handler": callable, "description": str, "dangerous": bool}
        self._loaded = False
        self._input_mode = "voice"  # "voice" or "text"
        self._confirm_callback: Optional[Callable[[str], bool]] = None

    def set_input_mode(self, mode: str) -> None:
        """Set confirmation input mode ('voice' or 'text')."""
        self._input_mode = "text" if mode == "text" else "voice"

    def set_confirm_callback(self, callback: Optional[Callable[[str], bool]]) -> None:
        """Set custom confirmation callback (primarily for UI or automated testing)."""
        self._confirm_callback = callback

    def _load_modules(self):
        """Auto-discover and load all modules with CAPABILITIES."""
        if self._loaded:
            return

        module_names = [
            "modules.browser",
            "modules.system_module",
            "modules.media_module",
            "modules.email_module",
            "modules.whatsapp_module",
            "modules.automation_module",
            "modules.ocr_module",
        ]

        for mod_name in module_names:
            try:
                mod = importlib.import_module(mod_name)
                capabilities = getattr(mod, "CAPABILITIES", {})
                for intent, cfg in capabilities.items():
                    self.register(intent, cfg)
                logger.debug(f"Loaded module: {mod_name} ({len(capabilities)} capabilities)")
            except ImportError as e:
                logger.warning(f"Could not load module {mod_name}: {e}")
            except Exception as e:
                logger.error(f"Error loading module {mod_name}: {e}")

        # Built-in system & setup handlers
        self.register("register_face", {
            "handler": self._handle_register_face,
            "description": "Enroll user face",
            "dangerous": False,
        })
        self.register("reset_face", {
            "handler": self._handle_reset_face,
            "description": "Reset biometric face data",
            "dangerous": True,
        })
        self.register("open_setup", {
            "handler": self._handle_open_setup,
            "description": "Open settings setup wizard",
            "dangerous": False,
        })
        self.register("list_capabilities", {
            "handler": self._handle_list_capabilities,
            "description": "List supported ZENITH capabilities",
            "dangerous": False,
        })

        self._loaded = True
        logger.info(f"Executor ready: {len(self._handlers)} intents registered")

    def register(self, intent: str, cfg: dict):
        """Register a handler for an intent."""
        self._handlers[intent] = cfg
        logger.debug(f"Registered: {intent} -> {cfg.get('description', 'N/A')}")

    def execute(self, intent_data: dict) -> str:
        """
        Execute a task based on classified intent data.
        Enforces restricted action allow-listing and confirmation for sensitive actions.
        """
        self._load_modules()

        intent = intent_data.get("intent", "unknown")
        entities = dict(intent_data.get("entities", {}) or {})
        confidence = intent_data.get("confidence", 0)

        logger.info(f"Executing: intent={intent}, confidence={confidence}")
        logger.debug(f"Entities: {entities}")

        # Security Safeguard 3: Restricted Actions allow-list
        if not is_intent_allowed(intent):
            logger.warning(f"Blocked non-allow-listed intent: {intent}")
            return f"Action '{intent}' is not permitted by ZENITH's security policy."

        if intent == "open_app":
            entities = self._resolve_app_entity(entities)

        if intent in self._handlers:
            handler_config = self._handlers[intent]
            handler = handler_config["handler"]

            # Security Safeguard 2: Explicit confirmation for sensitive actions
            is_sensitive = bool(handler_config.get("dangerous", False)) or (intent in SENSITIVE_INTENTS)
            if is_sensitive:
                import config
                if config.REQUIRE_CONFIRMATION_FOR_DANGEROUS:
                    return self._request_confirmation(intent, entities, handler)

            try:
                result = handler(entities)
                return self._ensure_string(result)
            except Exception as e:
                logger.error(f"Handler error for {intent}: {e}")
                return f"Sorry, I encountered an error: {e}"

        if intent == "chat":
            return self._handle_chat(entities)

        if intent == "exit":
            return "__EXIT__"

        logger.warning(f"No handler for intent: {intent}")
        return self._handle_unknown(intent, entities)

    def _resolve_app_entity(self, entities: dict) -> dict:
        """Resolve app names through app_resolver for better matching."""
        app_name = entities.get("app", "")
        if not app_name:
            return entities

        from core.app_resolver import resolve_app
        resolved = resolve_app(app_name)
        if resolved:
            entities["app"] = resolved["name"]
            entities["_command"] = resolved["command"]

        return entities

    def _ensure_string(self, result) -> str:
        """Ensure any result is a clean, speakable string (never raw JSON/dict)."""
        if result is None:
            return "Done."

        if isinstance(result, str):
            text = result.strip()
            if not text:
                return "Done."
            if text.startswith("{") and text.endswith("}"):
                try:
                    import json
                    parsed = json.loads(text)
                    if isinstance(parsed, dict):
                        return self._extract_from_dict(parsed)
                except (ValueError, TypeError):
                    pass
            return text

        if isinstance(result, dict):
            return self._extract_from_dict(result)

        if isinstance(result, list):
            texts = [self._ensure_string(item) for item in result if item]
            return ". ".join(texts) if texts else "Done."

        return str(result)

    def _extract_from_dict(self, d: dict) -> str:
        """Extract human-readable text from a dict result."""
        for key in ("text", "answer", "response", "message", "result", "output"):
            value = d.get(key)
            if value and isinstance(value, str) and value.strip():
                return value.strip()
        internal = {"intent", "confidence", "task_plan", "entities", "raw_response"}
        parts = []
        for k, v in d.items():
            if k in internal:
                continue
            if v is not None and str(v).strip():
                parts.append(f"{k}: {v}")
        return ". ".join(parts) if parts else "Done."

    def _format_confirmation_prompt(self, intent: str, entities: dict) -> str:
        """Build a descriptive confirmation prompt for a sensitive action."""
        if intent == "send_email":
            to = entities.get("recipient", "unspecified recipient")
            subj = entities.get("subject")
            detail = f"send email to {to}" + (f" (subject: {subj})" if subj else "")
        elif intent == "send_whatsapp":
            to = entities.get("recipient", entities.get("contact", "unspecified contact"))
            msg = entities.get("body", entities.get("message", ""))
            preview = (msg[:40] + "...") if len(msg) > 40 else msg
            detail = f"send WhatsApp message to {to}: '{preview}'"
        elif intent == "system_control":
            detail = f"perform system action '{entities.get('action', 'unknown')}'"
        elif intent == "kill_process":
            detail = f"terminate process '{entities.get('target', entities.get('app', 'unknown'))}'"
        elif intent == "file_operation":
            act = entities.get("action", "modify")
            fn = entities.get("filename", "unknown")
            detail = f"{act.replace('_', ' ')} '{fn}'"
        else:
            desc = self._handlers[intent].get("description", intent)
            detail = desc.lower()
        return f"Confirmation required to {detail}. Please confirm with yes or no."

    def _request_confirmation(self, intent: str, entities: dict, handler) -> str:
        """Ask for explicit confirmation before executing sensitive commands."""
        prompt_text = self._format_confirmation_prompt(intent, entities)

        confirmed = False
        if self._confirm_callback is not None:
            confirmed = bool(self._confirm_callback(prompt_text))
        else:
            from core.speech import listen, speak
            speak(prompt_text)
            if self._input_mode == "text":
                try:
                    response = input("Confirm [yes/no] > ").strip().lower()
                except (EOFError, KeyboardInterrupt):
                    response = ""
            else:
                response = (listen() or "").strip().lower()
            confirmed = any(w in response.split() or w == response for w in ("yes", "y", "yeah", "sure", "confirm", "ok", "okay")) or "do it" in response

        if confirmed:
            try:
                result = handler(entities)
                return self._ensure_string(result)
            except Exception as e:
                return f"Error: {e}"
        return "Action cancelled."

    def _handle_chat(self, entities: dict) -> str:
        """Handle conversational chat via LLM (with memory window) or offline fallback."""
        query = entities.get("query", entities.get("raw_response", ""))
        if not query:
            return "I'm here. How can I help?"

        history = None
        try:
            from core.memory import get_memory
            history = get_memory().get_conversation_window(10)
        except Exception:
            pass

        try:
            from ai.llm_client import get_llm_client
            client = get_llm_client()
            response = client.chat_response(query, history=history)
            return self._ensure_string(response)
        except Exception as e:
            logger.error(f"Chat error: {e}")
            return self._basic_offline_response(query)

    def _handle_unknown(self, intent: str, entities: dict) -> str:
        """Handle unknown intents — try LLM, then offline fallback."""
        query = entities.get("query", "")
        if not query:
            return "I didn't understand that. Could you rephrase?"

        try:
            from ai.llm_client import get_llm_client
            client = get_llm_client()
            response = client.chat_response(
                f"The user said: '{query}'. Respond helpfully."
            )
            return self._ensure_string(response)
        except Exception:
            return self._basic_offline_response(query)

    def _basic_offline_response(self, query: str) -> str:
        """Ultra-basic offline response when everything else fails."""
        query_lower = query.lower()
        if any(w in query_lower for w in ["hello", "hi", "hey"]):
            return "Hello! How can I help you?"
        if "time" in query_lower:
            import datetime
            return f"The time is {datetime.datetime.now().strftime('%I:%M %p')}"
        if "date" in query_lower:
            import datetime
            return f"Today is {datetime.datetime.now().strftime('%B %d, %Y')}"
        if "how are you" in query_lower:
            return "I'm doing great, thank you for asking!"
        if "thank" in query_lower:
            return "You're welcome! Let me know if you need anything else."
        return (
            "I'm not sure about that right now. "
            "Try asking me to open apps, play music, take a screenshot, or search the web."
        )

    def _handle_register_face(self, entities: dict) -> str:
        """Register a new face into %APPDATA%\\ZENITH."""
        from config import USER_NAME
        from face_recognition_module import live_register_face
        name = entities.get("name") or USER_NAME or "User"
        success = live_register_face(name)
        if success:
            return f"Face registration successful for {name}."
        return "Face registration was not completed."

    def _handle_reset_face(self, entities: dict) -> str:
        """Reset face data."""
        from reset_face_data import reset_all_face_data
        reset_all_face_data()
        return "All biometric and face data has been cleared."

    def _handle_open_setup(self, entities: dict) -> str:
        """Open settings setup wizard."""
        import os
        import subprocess
        import sys
        setup_script = os.path.join(os.path.dirname(os.path.dirname(__file__)), "setup_wizard.py")
        if os.path.exists(setup_script):
            subprocess.Popen([sys.executable, setup_script])
            return "Opening setup wizard."
        return "Setup wizard not found."

    def _handle_list_capabilities(self, entities: dict) -> str:
        """Return a concise summary of supported capabilities."""
        caps = self.list_capabilities()
        names = [c["intent"].replace("_", " ") for c in caps]
        return f"I currently support {len(names)} capabilities including: {', '.join(names[:12])}."

    def list_capabilities(self) -> list:
        """List all registered capabilities."""
        self._load_modules()
        return [
            {"intent": intent, "description": cfg.get("description", "N/A"), "dangerous": bool(cfg.get("dangerous", False))}
            for intent, cfg in self._handlers.items()
        ]


# ============================================
# SINGLETON
# ============================================
_executor = None


def get_executor() -> TaskExecutor:
    """Get or create global task executor."""
    global _executor
    if _executor is None:
        _executor = TaskExecutor()
    return _executor


def reset_executor() -> None:
    """Reset cached executor singleton."""
    global _executor
    _executor = None
