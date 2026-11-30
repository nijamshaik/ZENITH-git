"""
ZENITH AI — Brain (Main Orchestrator)
Coordinates face authentication access gate, speech/text interaction,
intent classification, memory continuity, and task execution.
"""

import datetime
import json
import logging
import time

logger = logging.getLogger("zenith.brain")

_STRUCTURED_KEYS = {"intent", "confidence", "task_plan", "entities", "raw_response"}


def normalize_response(result) -> str:
    """Convert any executor output into a clean, speakable string."""
    if result is None:
        return "I didn't understand that."

    if isinstance(result, str):
        text = result.strip()
        if not text:
            return "Done."
        if text.startswith("{") and text.endswith("}"):
            try:
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    return _extract_text_from_dict(parsed)
            except (json.JSONDecodeError, ValueError):
                pass
        if text.startswith("[") and text.endswith("]"):
            try:
                parsed = json.loads(text)
                if isinstance(parsed, list):
                    texts = [normalize_response(item) for item in parsed if item]
                    return ". ".join(texts) if texts else "Done."
            except (json.JSONDecodeError, ValueError):
                pass
        return text

    if isinstance(result, dict):
        return _extract_text_from_dict(result)

    if isinstance(result, list):
        texts = [normalize_response(item) for item in result if item]
        return ". ".join(texts) if texts else "Done."

    return str(result)


def _extract_text_from_dict(d: dict) -> str:
    """Extract a human-readable string from a dict."""
    for key in ("text", "answer", "response", "message", "result", "output"):
        value = d.get(key)
        if value and isinstance(value, str) and value.strip():
            return value.strip()

    if set(d.keys()).issubset(_STRUCTURED_KEYS):
        return "I processed your request."

    parts = []
    for k, v in d.items():
        if k in _STRUCTURED_KEYS:
            continue
        if v is not None and str(v).strip():
            parts.append(f"{k}: {v}")

    return ". ".join(parts) if parts else "Done."


class JarvisBrain:
    """
    Main orchestrator for the ZENITH AI assistant.
    Coordinates face auth access gate, speech/text mode, and task execution.
    """

    def __init__(self, text_mode: bool = False):
        from core.ai_router import get_router
        from core.executor import get_executor
        from core.memory import get_memory
        from core.speech import listen, speak
        from modules.face_monitor_module import start_face_monitor, stop_face_monitor
        from security.auth import get_auth

        self.text_mode = text_mode
        self.speak = speak
        self.listen = listen
        self.router = get_router()
        self.executor = get_executor()
        self.executor.set_input_mode("text" if text_mode else "voice")
        self.memory = get_memory()
        self.auth = get_auth()
        self.start_monitor = start_face_monitor
        self.stop_monitor = stop_face_monitor
        self._running = False
        self._pending_clarification = None

        logger.info("ZENITH Brain initialized")

    def _prompt_user(self, prompt: str = "") -> str:
        """Read input via keyboard in text mode or microphone in voice mode."""
        if prompt:
            self.speak(prompt)
        if self.text_mode:
            try:
                return input("You > ").strip()
            except (KeyboardInterrupt, EOFError):
                return ""
        return self.listen()

    # ====================================================
    # FACE AUTHENTICATION (Access Gate)
    # ====================================================

    def authenticate_user(self) -> bool:
        """
        Perform face authentication.
        Returns True if authenticated (or if FACE_AUTH_ENABLED is False).
        """
        import config

        if not config.FACE_AUTH_ENABLED:
            logger.info("Face auth disabled — skipping")
            return True

        if self.auth.is_active:
            logger.info(
                f"Active session for {self.auth.current_user} ({self.auth.session_remaining}s remaining)"
            )
            return True

        from face_recognition_module import is_trained

        if not is_trained():
            self.speak("No face profile is enrolled yet. Let's enroll your face first to unlock ZENITH.")
            choice = self._prompt_user("Would you like to register your face now? (yes/no)")
            if choice and any(w in choice.lower() for w in ("yes", "y", "register", "sure")):
                name = self._prompt_user("What is your name?") or config.USER_NAME or "User"
                from face_recognition_module import live_register_face
                if live_register_face(name):
                    self.speak(f"Face registered for {name}. Proceeding to verification.")
                else:
                    self.speak("Face enrollment did not complete.")
                    return False
            else:
                self.speak("Access blocked. Enroll a face or run with --no-auth if no camera is available.")
                return False

        self.speak("Initiating face authentication. Please look at the camera.")
        self.stop_monitor()
        time.sleep(0.3)

        try:
            from face_recognition_module import authenticate
            result = authenticate()
        except Exception as e:
            logger.error(f"Face auth error: {e}")
            self.speak("Face recognition system error. Access denied.")
            if config.FACE_MONITOR_ENABLED:
                self.start_monitor()
            return False

        if config.FACE_MONITOR_ENABLED:
            self.start_monitor()

        if result.get("authenticated"):
            user = result["user"]
            confidence = result["confidence"]
            self.auth.create_session(user, confidence)
            self.memory.remember_name(user)
            self.speak(f"Welcome, {user}. Authentication successful.")
            logger.info(f"Authenticated: {user} (confidence={confidence})")
            return True

        reason = result.get("reason", "Unknown")
        logger.warning(f"Authentication failed: {reason}")
        self.speak(f"Authentication failed: {reason}.")
        choice = self._prompt_user("Say 'try again' to retry face verification, or 'exit' to quit.")
        if choice and any(w in choice.lower() for w in ("try again", "retry", "re-authenticate", "yes")):
            return self.authenticate_user()

        self.speak("Access denied.")
        return False

    # ====================================================
    # GREETING
    # ====================================================

    def greet(self):
        """Greet the user based on time of day."""
        hour = datetime.datetime.now().hour
        user = self.auth.current_user if self.auth.is_active else "Guest"

        if hour < 12:
            greeting = "Good morning"
        elif hour < 17:
            greeting = "Good afternoon"
        else:
            greeting = "Good evening"

        self.speak(f"{greeting}, {user}. How can I help you today?")

    # ====================================================
    # COMMAND PROCESSING
    # ====================================================

    def process_command(self, command: str) -> bool:
        """
        Process a single command through the AI pipeline.
        Enforces biometric access gate before executing commands.
        Returns False if ZENITH should exit.
        """
        if not command or not command.strip():
            return True

        import config

        self.auth.log_command(command)

        if command.lower().strip() in ("exit", "quit", "bye", "goodbye"):
            self.speak("Goodbye! Shutting down.")
            return False

        # Allow initial face enrollment ONLY when no face model is enrolled yet
        if self._handle_face_commands(command):
            return True

        # Security Safeguard 1: Access Gate
        if config.FACE_AUTH_ENABLED and not self.auth.is_active:
            from face_recognition_module import is_trained
            if not is_trained():
                self.speak("No face profile is enrolled yet. Say 'register my face' to enroll.")
                return True
            self.speak("Biometric session required. Verifying your face...")
            if not self.authenticate_user():
                return True

        if self._pending_clarification:
            return self._handle_clarification_response(command)

        if self._handle_memory_commands(command):
            return True

        result = self.router.process(command)

        if isinstance(result, str) and result.startswith("__CLARIFY__:"):
            question = result[len("__CLARIFY__:"):]
            self._pending_clarification = {
                "original_command": command,
                "question": question,
                "timestamp": time.time(),
            }
            self.speak(question)
            return True

        if result == "__EXIT__":
            self.speak("Goodbye! Shutting down.")
            return False

        if result:
            clean_text = normalize_response(result)
            self.speak(clean_text)

        return True

    def _handle_clarification_response(self, response: str) -> bool:
        """Reconstruct incomplete command with user's clarification."""
        clarification = self._pending_clarification
        self._pending_clarification = None
        original = clarification["original_command"].lower()

        if "send message" in original or "message" in original:
            full_command = f"send whatsapp message to {response}"
            if " saying " in original:
                body = original.split(" saying ", 1)[1]
                full_command += f" saying {body}"
        elif "send email" in original or "email" in original:
            full_command = f"send email to {response}"
        elif original == "open":
            full_command = f"open {response}"
        elif original == "play":
            full_command = f"play {response}"
        elif original in ("search", "search for", "look up"):
            full_command = f"search for {response}"
        else:
            full_command = f"{original} {response}"

        logger.info(f"Clarification resolved: '{original}' + '{response}' -> '{full_command}'")
        result = self.router.process(full_command)

        if result == "__EXIT__":
            self.speak("Goodbye! Shutting down.")
            return False
        if result:
            self.speak(normalize_response(result))
        return True

    def _handle_face_commands(self, command: str) -> bool:
        """Handle face-related commands with anti-overwrite protection."""
        cmd = command.lower().strip()
        import config

        if any(phrase in cmd for phrase in ["who am i", "recognize me", "identify me"]):
            self.speak("Let me take a look.")
            try:
                from face_recognition_module import capture_and_identify
                results = capture_and_identify()
                if results and results[0].get("name") != "Unknown":
                    name = results[0]["name"]
                    conf = int(results[0]["confidence"] * 100)
                    self.speak(f"I see {name} with {conf} percent confidence.")
                else:
                    self.speak("I see someone, but I don't recognize them.")
            except Exception as e:
                self.speak("Face recognition failed.")
                logger.error(f"Face command error: {e}")
            return True

        if "register" in cmd and ("face" in cmd or "my face" in cmd):
            from face_recognition_module import is_trained, live_register_face

            # Security: if a face is already enrolled, require active session before adding/modifying faces
            if is_trained() and config.FACE_AUTH_ENABLED and not self.auth.is_active:
                self.speak("An owner face is already enrolled. Authenticating existing owner first.")
                if not self.authenticate_user():
                    self.speak("Registration denied. Use '--reset-face' locally if you need to reset biometrics.")
                    return True

            name = self._prompt_user("What name should I register?")
            if not name:
                self.speak("No name received.")
                return True

            self.speak(f"Starting registration for {name}. Please look at the camera.")
            try:
                if live_register_face(name):
                    self.speak(f"Success! Face registered for {name}.")
                else:
                    self.speak("Registration failed. Ensure adequate lighting and a working webcam.")
            except Exception as e:
                self.speak("An error occurred during registration.")
                logger.error(f"Registration error: {e}")
            return True

        if "live face" in cmd or "start recognition" in cmd:
            self.speak("Starting live face recognition. Press Q to stop.")
            try:
                from face_recognition_module import recognize_from_webcam
                recognize_from_webcam(show_video=True)
                self.speak("Stopped live recognition.")
            except Exception as e:
                self.speak("Live recognition failed.")
                logger.error(f"Live recognition error: {e}")
            return True

        return False

    def _handle_memory_commands(self, command: str) -> bool:
        """Handle explicit memory & contact commands."""
        cmd = command.lower().strip()

        if "remember that" in cmd or "remember this" in cmd:
            fact = self._prompt_user("What should I remember?")
            if fact:
                self.memory.remember_fact(fact)
                self.speak(f"I'll remember: {fact}")
            else:
                self.speak("I didn't catch that.")
            return True

        if "do you remember" in cmd or "what do you remember" in cmd:
            facts = self.memory.recall_facts()
            if facts:
                self.speak(f"I remember {len(facts)} things.")
                for f in facts[-3:]:
                    self.speak(f["fact"])
            else:
                self.speak("I don't have anything stored in memory yet.")
            return True

        if "save contact" in cmd or "add contact" in cmd:
            name = self._prompt_user("What's the contact name?")
            if not name:
                self.speak("I didn't catch the name.")
                return True
            phone = self._prompt_user("What's their phone number (or leave blank)?")
            email = self._prompt_user("What's their email address (or leave blank)?")
            phone_clean = phone.replace(" ", "").replace("-", "") if phone else None
            email_clean = email.strip() if email and "@" in email else None
            if phone_clean or email_clean:
                self.memory.remember_contact(name, phone=phone_clean, email=email_clean)
                self.speak(f"Contact saved: {name}")
            else:
                self.speak("No phone or email provided.")
            return True

        if "list contacts" in cmd or "show contacts" in cmd or "my contacts" in cmd:
            contacts = self.memory.list_contacts()
            if contacts:
                self.speak(f"You have {len(contacts)} contacts: {', '.join(contacts)}")
            else:
                self.speak("You don't have any saved contacts yet.")
            return True

        return False

    # ====================================================
    # DAEMON MODE
    # ====================================================

    def run_daemon(self):
        """Run ZENITH as a continuous voice daemon with access gate."""
        import config
        self._running = True
        logger.info("ZENITH daemon started")

        if config.FACE_MONITOR_ENABLED:
            logger.info("Starting continuous biometric monitoring...")
            self.start_monitor()

        if config.FACE_AUTH_ENABLED:
            if not self.authenticate_user():
                logger.warning("Access denied at startup authentication gate.")
                self.stop_monitor()
                self._running = False
                return

        self.greet()

        while self._running:
            try:
                command = self.listen()
                if not command:
                    continue

                if config.REQUIRE_WAKE_WORD and config.WAKE_WORD:
                    if config.WAKE_WORD not in command.lower():
                        continue
                    command = command.lower().replace(config.WAKE_WORD, "", 1).strip()
                elif config.WAKE_WORD and config.WAKE_WORD in command.lower():
                    command = command.lower().replace(config.WAKE_WORD, "", 1).strip()

                if not self.process_command(command):
                    self._running = False
                    break

            except KeyboardInterrupt:
                logger.info("Keyboard interrupt received")
                self.speak("Shutting down. Goodbye!")
                self._running = False
                break
            except Exception as e:
                logger.error(f"Daemon loop error: {e}")
                continue

        self.stop_monitor()
        logger.info("ZENITH daemon stopped")

    def stop(self):
        """Stop the daemon."""
        self._running = False
        self.stop_monitor()
        logger.info("Stop signal received")
