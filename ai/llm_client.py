"""
ZENITH AI — LLM Client
Provides unified access to Groq, Google Gemini, and OpenAI-compatible APIs.
Includes non-recursive provider fallback and offline fallback.
"""

import json
import logging
from typing import Dict, List, Optional

import requests

logger = logging.getLogger("zenith.ai")


class LLMClient:
    """
    Unified LLM interface.
    Supports Groq REST API, Google Gemini (SDK + REST), and OpenAI-compatible APIs.
    """

    def __init__(self):
        import config

        self.provider = config.LLM_PROVIDER
        self.groq_key = config.GROQ_API_KEY
        self.groq_model = config.GROQ_MODEL
        self.gemini_key = config.GEMINI_API_KEY
        self.gemini_model = config.GEMINI_MODEL
        self.openai_key = config.OPENAI_API_KEY
        self.openai_base_url = config.OPENAI_BASE_URL
        self.openai_model = config.OPENAI_MODEL
        self._gemini_genai = None

        if not (self.groq_key or self.gemini_key or self.openai_key):
            logger.warning(
                "No LLM API key configured. Set GROQ_API_KEY, GEMINI_API_KEY, or OPENAI_API_KEY."
            )

    # ====================================================
    # PUBLIC API
    # ====================================================

    def _provider_order(self) -> List[str]:
        """Return ordered list of configured providers to try (at most once each)."""
        configured: List[str] = []
        available = {
            "groq": bool(self.groq_key),
            "gemini": bool(self.gemini_key),
            "openai": bool(self.openai_key),
        }
        if available.get(self.provider):
            configured.append(self.provider)
        for name in ("groq", "gemini", "openai"):
            if available[name] and name not in configured:
                configured.append(name)
        return configured

    def _dispatch_chat(
        self,
        prompt: str,
        system: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> Optional[str]:
        """Try each configured provider at most once (prevents recursive fallback loops)."""
        for prov in self._provider_order():
            try:
                if prov == "groq":
                    res = self._groq_chat(prompt, system=system, history=history)
                elif prov == "gemini":
                    res = self._gemini_chat(prompt, system=system, history=history)
                elif prov == "openai":
                    res = self._openai_chat(prompt, system=system, history=history)
                else:
                    res = None
                if res:
                    return res
            except Exception as exc:
                logger.warning(f"Provider '{prov}' failed: {exc}")
                continue
        return None

    def chat(
        self,
        prompt: str,
        system: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> str:
        """Send a chat prompt and return the response text."""
        result = self._dispatch_chat(prompt, system=system, history=history)
        if result is not None:
            return result

        if system and "intent" in system.lower() and "json" in system.lower():
            return self._offline_intent_fallback(prompt)
        return self._offline_chat_response(prompt)

    def analyze_intent(self, command: str) -> dict:
        """
        Analyze user command and return structured intent.
        Returns: {"intent": str, "entities": dict, "confidence": float, "task_plan": list}
        """
        system_prompt = """You are ZENITH, an AI desktop assistant intent analyzer.
Analyze the user's command and return ONLY valid JSON with these fields:
{
    "intent": "<one of: open_app, open_website, search, send_email, send_whatsapp, play_media, screenshot, open_camera, capture_photo, ocr, system_control, volume_control, brightness, kill_process, set_timer, get_info, weather, file_operation, clipboard, window_control, list_capabilities, chat, unknown>",
    "entities": {
        "app": "<application name if applicable>",
        "url": "<url if applicable>",
        "query": "<search query or question>",
        "recipient": "<email/phone/contact name>",
        "subject": "<email subject>",
        "body": "<message body>",
        "action": "<specific action like shutdown, restart, lock, sleep, mute, volume_up, volume_down, minimize, maximize, close, copy, paste, create_file, create_folder, delete, move>",
        "filename": "<file/folder/image path>",
        "destination": "<destination path for move>",
        "target": "<target of action or process name>",
        "mode": "<screen, image, or camera for ocr>",
        "seconds": "<duration in seconds for timer>",
        "level": "<0-100 for brightness>",
        "text": "<text to copy to clipboard>"
    },
    "confidence": <0.0-1.0>,
    "task_plan": ["<step 1>", "<step 2>", "..."]
}
Only include entity fields that are relevant. Remove null/empty fields."""

        response = self.chat(command, system=system_prompt)
        return self._parse_json_response(response)

    def extract_entities(self, command: str) -> dict:
        """Extract named entities from a command string."""
        result = self.analyze_intent(command)
        return result.get("entities", {})

    def generate_task_plan(self, command: str) -> list:
        """Generate a step-by-step task plan for a command."""
        result = self.analyze_intent(command)
        return result.get("task_plan", [command])

    def chat_response(
        self,
        command: str,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> str:
        """Generate a conversational response (ALWAYS returns plain text, NEVER JSON)."""
        system = (
            "You are ZENITH, a helpful AI desktop assistant. "
            "Be concise, friendly, and direct. Keep responses under 3 sentences. "
            "IMPORTANT: Respond in plain natural language only. "
            "Do NOT return JSON, code blocks, or structured data."
        )
        result = self._dispatch_chat(command, system=system, history=history)
        if result is not None:
            return result
        return self._offline_chat_response(command)

    # ====================================================
    # GROQ (REST API)
    # ====================================================

    def _get_working_groq_model(self) -> str:
        """Fetch available models from Groq or return fallback."""
        try:
            url = "https://api.groq.com/openai/v1/models"
            headers = {"Authorization": f"Bearer {self.groq_key}"}
            r = requests.get(url, headers=headers, timeout=5)
            if r.status_code == 200:
                data = r.json().get("data", [])
                chat_models = [
                    m["id"]
                    for m in data
                    if not m["id"].startswith("whisper") and "guard" not in m["id"]
                ]
                if chat_models:
                    if "llama-3.3-70b-versatile" in chat_models:
                        return "llama-3.3-70b-versatile"
                    return chat_models[0]
        except Exception:
            pass
        return "llama-3.3-70b-versatile"

    def _build_messages(
        self,
        prompt: str,
        system: Optional[str],
        history: Optional[List[Dict[str, str]]],
    ) -> List[Dict[str, str]]:
        messages: List[Dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        if history:
            for item in history[-10:]:
                role = item.get("role")
                content = item.get("content")
                if role in ("user", "assistant") and content:
                    messages.append({"role": role, "content": str(content)})
        messages.append({"role": "user", "content": prompt})
        return messages

    def _groq_chat(
        self,
        prompt: str,
        system: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> Optional[str]:
        """Call Groq API via REST with model 404 auto-recovery."""
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.groq_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.groq_model,
            "messages": self._build_messages(prompt, system, history),
            "temperature": 0.3,
            "max_tokens": 1024,
        }

        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=30)
            if resp.status_code == 404:
                working_model = self._get_working_groq_model()
                if working_model != self.groq_model:
                    logger.warning(
                        f"Groq model {self.groq_model} returned 404. Switching to {working_model}"
                    )
                    self.groq_model = working_model
                    payload["model"] = working_model
                    resp = requests.post(url, headers=headers, json=payload, timeout=30)

            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"].strip()
        except requests.exceptions.RequestException as e:
            logger.error(f"Groq API error: {e}")
            return None

    # ====================================================
    # OPENAI-COMPATIBLE (REST API)
    # ====================================================

    def _openai_chat(
        self,
        prompt: str,
        system: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> Optional[str]:
        """Call any OpenAI-compatible /chat/completions endpoint."""
        url = f"{self.openai_base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.openai_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.openai_model,
            "messages": self._build_messages(prompt, system, history),
            "temperature": 0.3,
            "max_tokens": 1024,
        }
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=30)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"].strip()
        except requests.exceptions.RequestException as e:
            logger.error(f"OpenAI-compatible API error: {e}")
            return None

    # ====================================================
    # GEMINI (google-generativeai SDK + REST fallback)
    # ====================================================

    def _gemini_chat(
        self,
        prompt: str,
        system: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> Optional[str]:
        """Call Google Gemini API."""
        context_prompt = prompt
        if history:
            hist_lines = [
                f"{m['role'].title()}: {m['content']}"
                for m in history[-6:]
                if m.get("content")
            ]
            if hist_lines:
                context_prompt = "Recent conversation:\n" + "\n".join(hist_lines) + f"\n\nUser: {prompt}"

        try:
            import google.generativeai as genai

            if self._gemini_genai is None:
                genai.configure(api_key=self.gemini_key)
                self._gemini_genai = genai

            model = self._gemini_genai.GenerativeModel(
                self.gemini_model,
                system_instruction=system if system else None,
            )
            response = model.generate_content(context_prompt)
            return response.text.strip()

        except ImportError:
            logger.warning("google-generativeai not installed, using REST fallback")
            return self._gemini_rest(context_prompt, system)
        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            return None

    def _gemini_rest(self, prompt: str, system: Optional[str] = None) -> Optional[str]:
        """Gemini REST fallback (no SDK needed)."""
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.gemini_model}:generateContent"
        )
        headers = {"x-goog-api-key": self.gemini_key}
        full_prompt = f"{system}\n\n{prompt}" if system else prompt
        payload = {
            "contents": [{"parts": [{"text": full_prompt}]}],
            "generationConfig": {"temperature": 0.3, "maxOutputTokens": 1024},
        }
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=30)
            resp.raise_for_status()
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
        except Exception as e:
            logger.error(f"Gemini REST error: {e}")
            return None

    # ====================================================
    # OFFLINE FALLBACK — INTENT MODE (returns JSON string)
    # ====================================================

    def _offline_intent_fallback(self, prompt: str) -> str:
        """
        Offline fallback for intent analysis only.
        Returns JSON string suitable for analyze_intent parsing.
        """
        logger.warning("LLM unavailable — using offline fallback (intent mode)")
        prompt_lower = prompt.lower()

        intent_map = {
            "open": "open_app",
            "search": "search",
            "email": "send_email",
            "whatsapp": "send_whatsapp",
            "play": "play_media",
            "screenshot": "screenshot",
            "ocr": "ocr",
            "read screen": "ocr",
            "weather": "weather",
            "volume": "volume_control",
            "brightness": "brightness",
            "timer": "set_timer",
            "shutdown": "system_control",
            "restart": "system_control",
            "time": "get_info",
            "date": "get_info",
            "battery": "get_info",
        }

        detected_intent = "chat"
        for keyword, intent in intent_map.items():
            if keyword in prompt_lower:
                detected_intent = intent
                break

        result = {
            "intent": detected_intent,
            "entities": {"query": prompt},
            "confidence": 0.4,
            "task_plan": [prompt],
        }
        return json.dumps(result)

    # ====================================================
    # OFFLINE CHAT RESPONSES (natural language — NEVER JSON)
    # ====================================================

    OFFLINE_QA = {
        # General knowledge
        "who is the ceo of google": "The CEO of Google is Sundar Pichai.",
        "who is the ceo of microsoft": "The CEO of Microsoft is Satya Nadella.",
        "who is the ceo of apple": "The CEO of Apple is Tim Cook.",
        "who is the ceo of amazon": "The CEO of Amazon is Andy Jassy.",
        "who is the ceo of tesla": "The CEO of Tesla is Elon Musk.",
        "who is the ceo of meta": "The CEO of Meta is Mark Zuckerberg.",
        "who is the president of india": "The President of India is Droupadi Murmu.",
        "who is the prime minister of india": "The Prime Minister of India is Narendra Modi.",

        # Science
        "what is chandra grahan": "Chandra Grahan, or Lunar Eclipse, occurs when the Earth comes between the Sun and the Moon, blocking sunlight from reaching the Moon.",
        "what is solar eclipse": "A solar eclipse occurs when the Moon passes between the Sun and the Earth, blocking the Sun's light.",
        "what is gravity": "Gravity is a fundamental force that attracts objects with mass toward each other.",
        "what is black hole": "A black hole is a region of spacetime where gravity is so strong that nothing, not even light, can escape from it.",
        "what is dna": "DNA, or deoxyribonucleic acid, is the molecule that carries the genetic instructions for all living organisms.",

        # Technology
        "what is python": "Python is a popular, versatile programming language widely used in web development, AI, data science, and automation.",
        "what is ai": "AI, or Artificial Intelligence, refers to computer systems designed to perform tasks that typically require human intelligence.",
        "what is machine learning": "Machine Learning is a subset of AI where systems learn patterns from data to improve performance.",
        "what is blockchain": "Blockchain is a decentralized digital ledger technology that records transactions across multiple computers.",
        "what is cloud computing": "Cloud computing is the on-demand delivery of compute, storage, and software services over the internet.",
        "what is iot": "IoT, or Internet of Things, refers to physical devices connected to the internet that collect and exchange data.",

        # Geography
        "andhra": "Andhra Pradesh is a state in southeastern India with its capital at Amaravati.",
        "andhra pradesh": "Andhra Pradesh is a state in southeastern India with its capital at Amaravati.",
        "telangana": "Telangana is a state in southern India with Hyderabad as its capital.",
        "hyderabad": "Hyderabad is the capital city of Telangana, India.",
        "india": "India is the largest country in South Asia, with New Delhi as its capital.",

        # Greetings & Identity
        "hello": "Hello! How can I help you today?",
        "hi": "Hi there! What can I do for you?",
        "hey": "Hey! How can I assist you?",
        "good morning": "Good morning! How can I help you today?",
        "good afternoon": "Good afternoon! What can I do for you?",
        "good evening": "Good evening! How can I assist you?",
        "good night": "Good night! Have a restful sleep.",
        "how are you": "I'm running smoothly and ready to help. What would you like to do?",
        "what is your name": "I am ZENITH, your face-authenticated intelligent desktop assistant.",
        "who are you": "I am ZENITH, an AI-powered, face-authenticated desktop assistant.",
        "thank you": "You're welcome! Let me know if you need anything else.",
        "thanks": "You're welcome! Let me know if you need anything else.",

        # General
        "what can you do": "I can open apps, search the web, send confirmed emails and WhatsApp messages, read text via OCR, play media, manage files, and report system status.",
        "help": "I can open apps, search the web, take screenshots, extract text with OCR, manage files, and check system status.",
        "who made you": "I am ZENITH, built as an intelligent face-authenticated desktop automation assistant.",
        "what is the meaning of life": "Finding purpose, learning continuously, and making a positive impact on others.",
    }

    def _offline_chat_response(self, prompt: str) -> str:
        """Return a natural language response using the offline Q/A dictionary."""
        logger.info("Using offline chat response")
        prompt_lower = prompt.lower().strip()
        clean_prompt = prompt_lower.rstrip("?!. ")

        if clean_prompt in self.OFFLINE_QA:
            return self.OFFLINE_QA[clean_prompt]

        for prefix in ["tell me ", "what is ", "who is ", "what are ", "explain "]:
            if prompt_lower.startswith(prefix):
                query = prompt_lower[len(prefix):].strip().rstrip("?!. ")
                if query in self.OFFLINE_QA:
                    return self.OFFLINE_QA[query]
                for key, answer in self.OFFLINE_QA.items():
                    if query in key and len(query) > 5:
                        return answer

        best_match = None
        best_length = 0
        for key, answer in self.OFFLINE_QA.items():
            if key in clean_prompt and len(key) > best_length:
                best_match = answer
                best_length = len(key)

        if best_match and best_length > len(clean_prompt) * 0.7:
            return best_match

        prompt_words = set(clean_prompt.split())
        if not prompt_words:
            return "I'm listening."

        best_overlap_pct = 0.0
        best_answer = None
        for key, answer in self.OFFLINE_QA.items():
            key_words = set(key.split())
            overlap = len(prompt_words & key_words)
            overlap_pct = overlap / len(key_words)
            if overlap >= 2 and overlap_pct > best_overlap_pct and overlap_pct >= 0.6:
                best_overlap_pct = overlap_pct
                best_answer = answer

        if best_answer:
            return best_answer

        if "time" in clean_prompt:
            import datetime
            return f"The current time is {datetime.datetime.now().strftime('%I:%M %p')}."
        if "date" in clean_prompt:
            import datetime
            return f"Today is {datetime.datetime.now().strftime('%B %d, %Y')}."
        if any(w in clean_prompt for w in ["hello", "hi", "hey"]):
            return "Hello! How can I help you today?"

        return (
            "I don't have an active LLM connection for that right now, "
            "but I can open apps, run system commands, or search the web. "
            "Just say 'search' followed by your question."
        )

    # ====================================================
    # HELPERS
    # ====================================================

    def _parse_json_response(self, response: str) -> dict:
        """Safely parse JSON from LLM response."""
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            pass

        if "```json" in response:
            start = response.index("```json") + 7
            end = response.index("```", start)
            try:
                return json.loads(response[start:end].strip())
            except (json.JSONDecodeError, ValueError):
                pass

        if "```" in response:
            start = response.index("```") + 3
            end = response.index("```", start)
            try:
                return json.loads(response[start:end].strip())
            except (json.JSONDecodeError, ValueError):
                pass

        brace_start = response.find("{")
        brace_end = response.rfind("}") + 1
        if brace_start != -1 and brace_end > brace_start:
            try:
                return json.loads(response[brace_start:brace_end])
            except json.JSONDecodeError:
                pass

        logger.warning(f"Failed to parse LLM JSON response: {response[:200]}")
        return {
            "intent": "chat",
            "entities": {"query": response},
            "confidence": 0.3,
            "task_plan": [],
        }


# ============================================
# SINGLETON
# ============================================
_client = None


def get_llm_client() -> LLMClient:
    """Get or create the global LLM client singleton."""
    global _client
    if _client is None:
        _client = LLMClient()
    return _client


def reset_llm_client() -> None:
    """Reset cached LLM client singleton (e.g., after setup wizard updates keys)."""
    global _client
    _client = None
