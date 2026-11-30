"""
ZENITH AI — AI Router
Routes user commands through:
  Command -> Context Resolution -> Agent Decomposition -> Task Execution -> Memory
"""

import logging
from typing import Optional

logger = logging.getLogger("zenith.router")


class AIRouter:
    """Central routing engine with context resolution and multi-task decomposition."""

    def __init__(self):
        from core.agent import decompose_command
        from core.executor import get_executor
        from core.intent_classifier import get_classifier
        from core.memory import get_memory
        from core.task_runner import get_task_runner

        self.classifier = get_classifier()
        self.executor = get_executor()
        self.memory = get_memory()
        self.decompose = decompose_command
        self.task_runner = get_task_runner()
        self._llm = None

    @property
    def llm(self):
        """Lazy-load LLM client."""
        if self._llm is None:
            try:
                from ai.llm_client import get_llm_client
                self._llm = get_llm_client()
            except Exception:
                pass
        return self._llm

    def process(self, command: str) -> str:
        """
        Process a user command through the full autonomous pipeline.
        Returns response string or '__EXIT__' on shutdown.
        """
        if not command or not command.strip():
            return ""

        logger.info(f"Processing: '{command}'")

        resolved_command = self._resolve_context(command)
        if resolved_command != command:
            logger.info(f"Context resolved: '{command}' -> '{resolved_command}'")

        clarification = self._check_clarification(resolved_command)
        if clarification:
            return clarification

        tasks = self.decompose(resolved_command, llm=self.llm)

        if tasks and len(tasks) > 1:
            logger.info(f"Multi-task pipeline: {len(tasks)} tasks")
            result = self.task_runner.run(tasks)
            self.memory.remember_command(
                command=command,
                intent="multi_task",
                result=result,
            )
            self._update_context(tasks)
            return result

        intent_data = self.classifier.classify(resolved_command)
        intent = intent_data.get("intent", "unknown")

        logger.info(
            f"Classified: intent={intent}, confidence={intent_data.get('confidence', 0)}"
        )

        result = self.executor.execute(intent_data)

        self.memory.remember_command(
            command=command,
            intent=intent,
            result=result if result != "__EXIT__" else "Goodbye",
        )
        self._update_single_context(intent, intent_data.get("entities", {}))
        return result

    def _resolve_context(self, command: str) -> str:
        """Resolve follow-up pronouns and references using conversation context."""
        cmd_lower = command.lower().strip()

        if any(p in cmd_lower for p in ["send again", "send it again", "resend"]):
            last_contact = self.memory.get_last_context("contact")
            last_message = self.memory.get_last_context("message")
            if last_contact and last_message:
                return f"send whatsapp message to {last_contact} saying {last_message}"
            if last_contact:
                return f"send whatsapp message to {last_contact}"

        if any(p in cmd_lower for p in ["reply him", "reply her", "reply them", "reply to"]):
            last_contact = self.memory.get_last_context("contact")
            if last_contact:
                msg = cmd_lower
                for prefix in ["reply him ", "reply her ", "reply them ", "reply to him ", "reply to her "]:
                    if msg.startswith(prefix):
                        msg = msg[len(prefix):]
                        break
                if msg and msg != cmd_lower:
                    return f"send whatsapp message to {last_contact} saying {msg}"
                return f"message {last_contact}"

        if any(p in cmd_lower for p in ["read it", "read that screenshot", "ocr it", "scan it"]):
            last_file = self.memory.get_last_context("last_file")
            if last_file:
                return f"ocr {last_file}"
            return "ocr screen"

        if any(p in cmd_lower for p in ["open that app", "open it again", "open that"]):
            last_app = self.memory.get_last_context("app")
            if last_app:
                return f"open {last_app}"

        if cmd_lower in ("do it again", "repeat", "again", "do that again"):
            last_cmd = self.memory.get_last_context("last_command")
            if last_cmd:
                return last_cmd

        return command

    def _check_clarification(self, command: str) -> Optional[str]:
        """Detect incomplete commands that need clarification."""
        cmd_lower = command.lower().strip()

        if cmd_lower in ("send message", "send a message", "send msg", "message"):
            return "__CLARIFY__:To whom should I send the message?"
        if cmd_lower in ("send email", "send an email", "send mail"):
            return "__CLARIFY__:Who should I send the email to?"
        if cmd_lower == "open":
            return "__CLARIFY__:What would you like me to open?"
        if cmd_lower == "play":
            return "__CLARIFY__:What would you like me to play?"
        if cmd_lower in ("search", "search for", "look up"):
            return "__CLARIFY__:What should I search for?"
        if cmd_lower in ("call", "make a call"):
            return "__CLARIFY__:Who should I call?"
        if cmd_lower in ("set timer", "set a timer", "timer"):
            return "__CLARIFY__:How long should I set the timer for?"
        if cmd_lower in ("remind me", "set reminder", "reminder"):
            return "__CLARIFY__:What should I remind you about?"

        return None

    def _update_context(self, tasks):
        """Update conversation context after multi-task execution."""
        for task in tasks:
            if task.action in ("open_app", "open_website"):
                self.memory.set_context("app", task.target)
            elif task.action == "send_message":
                contact = task.params.get("contact", "")
                message = task.params.get("message", "")
                if contact:
                    self.memory.set_context("contact", contact)
                if message:
                    self.memory.set_context("message", message)

    def _update_single_context(self, intent: str, entities: dict):
        """Update conversation context after single-task execution."""
        if intent in ("open_app", "open_website"):
            app = entities.get("app", entities.get("url", ""))
            if app:
                self.memory.set_context("app", app)
        elif intent in ("send_whatsapp", "send_email"):
            contact = entities.get("recipient", "")
            message = entities.get("body", "")
            if contact:
                self.memory.set_context("contact", contact)
            if message:
                self.memory.set_context("message", message)
        elif intent == "play_media":
            query = entities.get("query", "")
            if query:
                self.memory.set_context("media", query)


# ============================================
# SINGLETON
# ============================================
_router = None


def get_router() -> AIRouter:
    """Get or create global AI router."""
    global _router
    if _router is None:
        _router = AIRouter()
    return _router


def reset_router() -> None:
    """Reset cached router singleton."""
    global _router
    _router = None
