"""
ZENITH AI — First-Run Setup Wizard
Dark-theme Tkinter GUI & CLI setup wizard for initial configuration:
- AI Provider & API Key setup + live validation (Groq / Gemini / OpenAI-compatible)
- User profile, security confirmation preference, & wake word
- System hardware & dependency readiness check (Camera / Mic / Tesseract)
- Webcam face enrollment & LBPH model training
- Saves configuration to %APPDATA%\\ZENITH\\settings.json
"""

import logging
import os
import sys
import threading
import tkinter as tk
import webbrowser
from tkinter import messagebox, ttk

import config
from config import SETTINGS_FILE, TRAINER_PATH, load_settings, save_settings

logger = logging.getLogger("zenith.setup")


def _is_valid_configured_key(val: str) -> bool:
    cleaned = (val or "").strip()
    lower = cleaned.lower()
    return bool(cleaned and not lower.startswith("your_") and "placeholder" not in lower)


def is_setup_completed() -> bool:
    """Check if the initial setup has already been completed."""
    settings = load_settings()
    if settings.get("SETUP_COMPLETED") is True:
        return True

    # Accept settings saved by earlier versions, including explicit offline setup.
    if settings and any(
        key in settings
        for key in ("USER_NAME", "LLM_PROVIDER", "FACE_AUTH_ENABLED")
    ):
        return True

    candidates = [
        settings.get("GROQ_API_KEY") or os.getenv("GROQ_API_KEY", ""),
        settings.get("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY", ""),
        settings.get("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY", ""),
    ]
    has_api_key = any(_is_valid_configured_key(v) for v in candidates)
    return has_api_key and SETTINGS_FILE.exists()


def validate_groq_key(api_key: str) -> tuple:
    """Validate a Groq API key via a test HTTP call."""
    import requests
    if not api_key or not api_key.strip():
        return False, "API key cannot be empty."

    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key.strip()}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [{"role": "user", "content": "ping"}],
        "max_tokens": 5,
    }
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=10)
        if resp.status_code == 200:
            return True, "Key verified successfully!"
        if resp.status_code == 401:
            return False, "Invalid API key (401 Unauthorized)."
        return False, f"API error ({resp.status_code}): {resp.text[:100]}"
    except Exception as e:
        return False, f"Connection failed: {e}"


def validate_gemini_key(api_key: str) -> tuple:
    """Validate a Google Gemini API key via a test HTTP call."""
    import requests
    if not api_key or not api_key.strip():
        return False, "API key cannot be empty."

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        "gemini-2.0-flash:generateContent"
    )
    headers = {"x-goog-api-key": api_key.strip()}
    payload = {
        "contents": [{"parts": [{"text": "ping"}]}],
        "generationConfig": {"maxOutputTokens": 5},
    }
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=10)
        if resp.status_code == 200:
            return True, "Key verified successfully!"
        if resp.status_code in (400, 403):
            return False, "Invalid API key or API not enabled."
        return False, f"API error ({resp.status_code}): {resp.text[:100]}"
    except Exception as e:
        return False, f"Connection failed: {e}"


def validate_openai_key(
    api_key: str,
    base_url: str = "https://api.openai.com/v1",
    model: str = "gpt-4o-mini",
) -> tuple:
    """Validate an OpenAI-compatible API key via a test HTTP call."""
    import requests
    if not api_key or not api_key.strip():
        return False, "API key cannot be empty."

    endpoint = f"{(base_url or 'https://api.openai.com/v1').strip().rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key.strip()}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model or "gpt-4o-mini",
        "messages": [{"role": "user", "content": "ping"}],
        "max_tokens": 5,
    }
    try:
        resp = requests.post(endpoint, headers=headers, json=payload, timeout=10)
        if resp.status_code == 200:
            return True, "Key verified successfully!"
        if resp.status_code == 401:
            return False, "Invalid API key (401 Unauthorized)."
        return False, f"API error ({resp.status_code}): {resp.text[:100]}"
    except Exception as e:
        return False, f"Connection failed: {e}"


class ZenithSetupWizard:
    """Modern Dark-Theme First-Run Setup Wizard for ZENITH."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("ZENITH AI — Setup Wizard")
        self.root.geometry("700x760")
        self.root.minsize(640, 680)
        self.root.configure(bg="#0f172a")

        self.BG_DARK = "#0f172a"
        self.CARD_BG = "#1e293b"
        self.ACCENT = "#38bdf8"
        self.ACCENT_HOVER = "#0284c7"
        self.TEXT_WHITE = "#f8fafc"
        self.TEXT_MUTED = "#94a3b8"
        self.SUCCESS_COLOR = "#22c55e"
        self.ERROR_COLOR = "#ef4444"
        self.INPUT_BG = "#0f172a"

        self.setup_successful = False
        self.face_registered = TRAINER_PATH.exists()

        self._build_ui()
        self._load_existing_values()

    def _build_ui(self):
        header = tk.Frame(self.root, bg=self.BG_DARK, pady=14)
        header.pack(fill="x", padx=24)

        tk.Label(
            header,
            text="ZENITH AI ASSISTANT",
            font=("Segoe UI", 18, "bold"),
            fg=self.ACCENT,
            bg=self.BG_DARK,
        ).pack(anchor="w")

        tk.Label(
            header,
            text="First-Run Setup, Security & Hardware Readiness",
            font=("Segoe UI", 10),
            fg=self.TEXT_MUTED,
            bg=self.BG_DARK,
        ).pack(anchor="w")

        container = tk.Frame(self.root, bg=self.BG_DARK)
        container.pack(fill="both", expand=True, padx=24, pady=4)

        canvas = tk.Canvas(container, bg=self.BG_DARK, highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        self.scrollable_frame = tk.Frame(canvas, bg=self.BG_DARK)

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")),
        )

        canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw", width=630)
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self._build_profile_section(self.scrollable_frame)
        self._build_ai_section(self.scrollable_frame)
        self._build_face_section(self.scrollable_frame)
        self._build_security_section(self.scrollable_frame)
        self._build_email_section(self.scrollable_frame)
        self._build_diagnostics_section(self.scrollable_frame)

        bottom_bar = tk.Frame(self.root, bg=self.BG_DARK, pady=14)
        bottom_bar.pack(fill="x", padx=24)

        self.btn_finish = tk.Button(
            bottom_bar,
            text="Save & Launch ZENITH",
            font=("Segoe UI", 11, "bold"),
            bg=self.ACCENT,
            fg="#0f172a",
            activebackground=self.ACCENT_HOVER,
            activeforeground="#ffffff",
            bd=0,
            padx=24,
            pady=10,
            cursor="hand2",
            command=self._on_finish,
        )
        self.btn_finish.pack(side="right")

    def _build_profile_section(self, parent):
        card = tk.LabelFrame(
            parent,
            text=" 1. User Profile ",
            font=("Segoe UI", 10, "bold"),
            fg=self.ACCENT,
            bg=self.CARD_BG,
            bd=1,
            relief="solid",
            padx=16,
            pady=12,
        )
        card.pack(fill="x", pady=6)

        tk.Label(card, text="Your Name:", font=("Segoe UI", 9), fg=self.TEXT_WHITE, bg=self.CARD_BG).grid(row=0, column=0, sticky="w", pady=4)
        self.entry_name = tk.Entry(card, font=("Segoe UI", 10), bg=self.INPUT_BG, fg=self.TEXT_WHITE, insertbackground=self.ACCENT, bd=1)
        self.entry_name.insert(0, os.getenv("USERNAME", "User"))
        self.entry_name.grid(row=0, column=1, sticky="ew", padx=8, pady=4)

        tk.Label(card, text="City (Weather):", font=("Segoe UI", 9), fg=self.TEXT_WHITE, bg=self.CARD_BG).grid(row=1, column=0, sticky="w", pady=4)
        self.entry_city = tk.Entry(card, font=("Segoe UI", 10), bg=self.INPUT_BG, fg=self.TEXT_WHITE, insertbackground=self.ACCENT, bd=1)
        self.entry_city.insert(0, "New York")
        self.entry_city.grid(row=1, column=1, sticky="ew", padx=8, pady=4)

        tk.Label(card, text="Wake Word:", font=("Segoe UI", 9), fg=self.TEXT_WHITE, bg=self.CARD_BG).grid(row=2, column=0, sticky="w", pady=4)
        self.entry_wake = tk.Entry(card, font=("Segoe UI", 10), bg=self.INPUT_BG, fg=self.TEXT_WHITE, insertbackground=self.ACCENT, bd=1)
        self.entry_wake.insert(0, "zenith")
        self.entry_wake.grid(row=2, column=1, sticky="ew", padx=8, pady=4)

        card.columnconfigure(1, weight=1)

    def _build_ai_section(self, parent):
        card = tk.LabelFrame(
            parent,
            text=" 2. AI Intelligence Engine ",
            font=("Segoe UI", 10, "bold"),
            fg=self.ACCENT,
            bg=self.CARD_BG,
            bd=1,
            relief="solid",
            padx=16,
            pady=12,
        )
        card.pack(fill="x", pady=6)

        self.provider_var = tk.StringVar(value="groq")

        rb_frame = tk.Frame(card, bg=self.CARD_BG)
        rb_frame.pack(fill="x", pady=4)

        for val, label in [
            ("groq", "Groq (Recommended — Fast & Free Tier)"),
            ("gemini", "Google Gemini (Free API Key)"),
            ("openai", "OpenAI-Compatible (OpenAI / OpenRouter / Ollama)"),
        ]:
            tk.Radiobutton(
                rb_frame,
                text=label,
                variable=self.provider_var,
                value=val,
                font=("Segoe UI", 9, "bold"),
                fg=self.TEXT_WHITE,
                bg=self.CARD_BG,
                selectcolor="#0f172a",
                activebackground=self.CARD_BG,
                activeforeground=self.ACCENT,
                command=self._on_provider_change,
            ).pack(anchor="w")

        key_frame = tk.Frame(card, bg=self.CARD_BG)
        key_frame.pack(fill="x", pady=6)

        tk.Label(key_frame, text="API Key:", font=("Segoe UI", 9), fg=self.TEXT_WHITE, bg=self.CARD_BG).pack(anchor="w")

        input_row = tk.Frame(key_frame, bg=self.CARD_BG)
        input_row.pack(fill="x", pady=2)

        self.entry_api_key = tk.Entry(input_row, font=("Segoe UI", 10), bg=self.INPUT_BG, fg=self.TEXT_WHITE, show="•", insertbackground=self.ACCENT, bd=1)
        self.entry_api_key.pack(side="left", fill="x", expand=True)

        self.show_key_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            input_row,
            text="Show",
            variable=self.show_key_var,
            font=("Segoe UI", 8),
            fg=self.TEXT_MUTED,
            bg=self.CARD_BG,
            selectcolor="#0f172a",
            activebackground=self.CARD_BG,
            command=self._toggle_show_key,
        ).pack(side="right", padx=6)

        # Optional OpenAI-compatible base URL
        self.openai_extra_frame = tk.Frame(card, bg=self.CARD_BG)
        tk.Label(self.openai_extra_frame, text="Base URL:", font=("Segoe UI", 8), fg=self.TEXT_MUTED, bg=self.CARD_BG).pack(side="left")
        self.entry_base_url = tk.Entry(self.openai_extra_frame, font=("Segoe UI", 9), bg=self.INPUT_BG, fg=self.TEXT_WHITE, bd=1)
        self.entry_base_url.insert(0, "https://api.openai.com/v1")
        self.entry_base_url.pack(side="left", fill="x", expand=True, padx=6)

        link_row = tk.Frame(card, bg=self.CARD_BG)
        link_row.pack(fill="x", pady=6)

        self.lbl_key_link = tk.Label(
            link_row,
            text="Get free Groq API key at console.groq.com",
            font=("Segoe UI", 9, "underline"),
            fg=self.ACCENT,
            bg=self.CARD_BG,
            cursor="hand2",
        )
        self.lbl_key_link.pack(side="left")
        self.lbl_key_link.bind("<Button-1>", lambda e: self._open_provider_link())

        self.btn_validate = tk.Button(
            link_row,
            text="Validate Key",
            font=("Segoe UI", 9),
            bg="#334155",
            fg=self.TEXT_WHITE,
            activebackground="#475569",
            bd=0,
            padx=12,
            pady=4,
            cursor="hand2",
            command=self._test_api_key_async,
        )
        self.btn_validate.pack(side="right")

        self.lbl_val_status = tk.Label(card, text="", font=("Segoe UI", 9), fg=self.TEXT_MUTED, bg=self.CARD_BG)
        self.lbl_val_status.pack(anchor="w", pady=2)

    def _build_face_section(self, parent):
        card = tk.LabelFrame(
            parent,
            text=" 3. Face Login & Biometrics ",
            font=("Segoe UI", 10, "bold"),
            fg=self.ACCENT,
            bg=self.CARD_BG,
            bd=1,
            relief="solid",
            padx=16,
            pady=12,
        )
        card.pack(fill="x", pady=6)

        self.face_auth_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            card,
            text="Enable biometric Face Authentication gate on startup",
            variable=self.face_auth_var,
            font=("Segoe UI", 9),
            fg=self.TEXT_WHITE,
            bg=self.CARD_BG,
            selectcolor="#0f172a",
            activebackground=self.CARD_BG,
            activeforeground=self.ACCENT,
        ).pack(anchor="w", pady=4)

        tk.Label(
            card,
            text="Enroll your face using your webcam. ZENITH uses local offline LBPH recognition with anti-spoofing liveness verification.",
            font=("Segoe UI", 8),
            fg=self.TEXT_MUTED,
            bg=self.CARD_BG,
            wraplength=560,
            justify="left",
        ).pack(anchor="w", pady=2)

        reg_row = tk.Frame(card, bg=self.CARD_BG)
        reg_row.pack(fill="x", pady=8)

        self.btn_register_face = tk.Button(
            reg_row,
            text="Register Face from Webcam",
            font=("Segoe UI", 9, "bold"),
            bg="#0284c7",
            fg=self.TEXT_WHITE,
            activebackground="#0369a1",
            bd=0,
            padx=16,
            pady=6,
            cursor="hand2",
            command=self._register_face_async,
        )
        self.btn_register_face.pack(side="left")

        self.btn_reset_face = tk.Button(
            reg_row,
            text="Reset Face",
            font=("Segoe UI", 9),
            bg="#475569",
            fg=self.TEXT_WHITE,
            activebackground="#64748b",
            bd=0,
            padx=12,
            pady=6,
            cursor="hand2",
            command=self._reset_face_data,
        )
        self.btn_reset_face.pack(side="left", padx=8)

        status_text = "✓ Face model enrolled" if self.face_registered else "No face enrolled yet"
        status_color = self.SUCCESS_COLOR if self.face_registered else self.TEXT_MUTED
        self.lbl_face_status = tk.Label(reg_row, text=status_text, font=("Segoe UI", 9), fg=status_color, bg=self.CARD_BG)
        self.lbl_face_status.pack(side="left", padx=12)

    def _build_security_section(self, parent):
        card = tk.LabelFrame(
            parent,
            text=" 4. Security Safeguards ",
            font=("Segoe UI", 10, "bold"),
            fg=self.ACCENT,
            bg=self.CARD_BG,
            bd=1,
            relief="solid",
            padx=16,
            pady=10,
        )
        card.pack(fill="x", pady=6)

        self.confirm_dangerous_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            card,
            text="Require explicit confirmation before Email, WhatsApp, System Control, and File Deletion",
            variable=self.confirm_dangerous_var,
            font=("Segoe UI", 9),
            fg=self.TEXT_WHITE,
            bg=self.CARD_BG,
            selectcolor="#0f172a",
            activebackground=self.CARD_BG,
            activeforeground=self.ACCENT,
        ).pack(anchor="w")

    def _build_email_section(self, parent):
        card = tk.LabelFrame(
            parent,
            text=" 5. Email Automation (Optional) ",
            font=("Segoe UI", 10, "bold"),
            fg=self.ACCENT,
            bg=self.CARD_BG,
            bd=1,
            relief="solid",
            padx=16,
            pady=10,
        )
        card.pack(fill="x", pady=6)

        tk.Label(
            card,
            text="Optional: Configure Gmail / SMTP to send confirmed emails via voice or text command. Use an App Password.",
            font=("Segoe UI", 8),
            fg=self.TEXT_MUTED,
            bg=self.CARD_BG,
            wraplength=560,
            justify="left",
        ).pack(anchor="w", pady=2)

        email_row = tk.Frame(card, bg=self.CARD_BG)
        email_row.pack(fill="x", pady=4)
        tk.Label(email_row, text="Email Address:", font=("Segoe UI", 9), fg=self.TEXT_WHITE, bg=self.CARD_BG, width=14, anchor="w").pack(side="left")
        self.entry_email = tk.Entry(email_row, font=("Segoe UI", 10), bg=self.INPUT_BG, fg=self.TEXT_WHITE, insertbackground=self.ACCENT, bd=1)
        self.entry_email.pack(side="left", fill="x", expand=True)

        pass_row = tk.Frame(card, bg=self.CARD_BG)
        pass_row.pack(fill="x", pady=4)
        tk.Label(pass_row, text="App Password:", font=("Segoe UI", 9), fg=self.TEXT_WHITE, bg=self.CARD_BG, width=14, anchor="w").pack(side="left")
        self.entry_app_pass = tk.Entry(pass_row, font=("Segoe UI", 10), bg=self.INPUT_BG, fg=self.TEXT_WHITE, show="•", insertbackground=self.ACCENT, bd=1)
        self.entry_app_pass.pack(side="left", fill="x", expand=True)

        self.show_pass_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            pass_row,
            text="Show",
            variable=self.show_pass_var,
            font=("Segoe UI", 8),
            fg=self.TEXT_MUTED,
            bg=self.CARD_BG,
            selectcolor="#0f172a",
            activebackground=self.CARD_BG,
            command=self._toggle_show_pass,
        ).pack(side="right", padx=6)

    def _build_diagnostics_section(self, parent):
        card = tk.LabelFrame(
            parent,
            text=" 6. Hardware & Dependency Check ",
            font=("Segoe UI", 10, "bold"),
            fg=self.ACCENT,
            bg=self.CARD_BG,
            bd=1,
            relief="solid",
            padx=16,
            pady=10,
        )
        card.pack(fill="x", pady=6)

        row = tk.Frame(card, bg=self.CARD_BG)
        row.pack(fill="x")
        self.btn_check_hw = tk.Button(
            row,
            text="Run System Readiness Check",
            font=("Segoe UI", 9),
            bg="#334155",
            fg=self.TEXT_WHITE,
            activebackground="#475569",
            bd=0,
            padx=12,
            pady=5,
            cursor="hand2",
            command=self._run_diagnostics_async,
        )
        self.btn_check_hw.pack(side="left")

        self.lbl_diag = tk.Label(
            card,
            text="Checks Camera, Microphone, OpenCV LBPH, TTS, and Tesseract-OCR.",
            font=("Segoe UI", 8),
            fg=self.TEXT_MUTED,
            bg=self.CARD_BG,
            justify="left",
            wraplength=560,
        )
        self.lbl_diag.pack(anchor="w", pady=6)

    def _run_diagnostics_async(self):
        self.btn_check_hw.config(state="disabled")
        self.lbl_diag.config(text="Checking hardware and dependencies...", fg=self.TEXT_MUTED)

        def worker():
            from core.diagnostics import format_diagnostics_report, run_diagnostics
            res = run_diagnostics(probe_hardware=True)
            report = format_diagnostics_report(res)
            self.root.after(0, lambda: (
                self.btn_check_hw.config(state="normal"),
                self.lbl_diag.config(text=report, fg=self.TEXT_WHITE),
            ))

        threading.Thread(target=worker, daemon=True).start()

    def _toggle_show_pass(self):
        self.entry_app_pass.config(show="" if self.show_pass_var.get() else "•")

    def _reset_face_data(self):
        if messagebox.askyesno("Confirm Face Reset", "Are you sure you want to delete all enrolled face data?"):
            from face_recognition_module import is_trained
            from security.auth import verify_enrolled_owner

            if (
                config.FACE_AUTH_ENABLED
                and is_trained()
                and not verify_enrolled_owner()
            ):
                messagebox.showerror(
                    "Face Reset Denied",
                    "Verify the enrolled owner before removing the face profile.",
                )
                return

            from reset_face_data import reset_all_face_data
            reset_all_face_data()
            self.face_registered = False
            self.lbl_face_status.config(text="No face enrolled yet", fg=self.TEXT_MUTED)
            self.btn_register_face.config(text="Register Face from Webcam")
            messagebox.showinfo("Reset Complete", "Biometric face data cleared successfully.")

    def _on_provider_change(self):
        provider = self.provider_var.get()
        if provider == "groq":
            self.lbl_key_link.config(text="Get free Groq API key at console.groq.com")
            self.openai_extra_frame.pack_forget()
        elif provider == "gemini":
            self.lbl_key_link.config(text="Get free Gemini API key at aistudio.google.com")
            self.openai_extra_frame.pack_forget()
        else:
            self.lbl_key_link.config(text="Get OpenAI API key at platform.openai.com")
            self.openai_extra_frame.pack(fill="x", pady=4)
        self.lbl_val_status.config(text="")

    def _open_provider_link(self):
        provider = self.provider_var.get()
        if provider == "groq":
            webbrowser.open_new_tab("https://console.groq.com/keys")
        elif provider == "gemini":
            webbrowser.open_new_tab("https://aistudio.google.com/apikey")
        else:
            webbrowser.open_new_tab("https://platform.openai.com/api-keys")

    def _toggle_show_key(self):
        self.entry_api_key.config(show="" if self.show_key_var.get() else "•")

    def _test_api_key_async(self):
        api_key = self.entry_api_key.get().strip()
        provider = self.provider_var.get()
        base_url = self.entry_base_url.get().strip()

        if not api_key:
            self.lbl_val_status.config(text="Please enter an API key first.", fg=self.ERROR_COLOR)
            return

        self.lbl_val_status.config(text="Validating key with API...", fg=self.TEXT_MUTED)
        self.btn_validate.config(state="disabled")

        def run_check():
            if provider == "groq":
                ok, msg = validate_groq_key(api_key)
            elif provider == "gemini":
                ok, msg = validate_gemini_key(api_key)
            else:
                ok, msg = validate_openai_key(api_key, base_url=base_url)

            def update_ui():
                self.btn_validate.config(state="normal")
                self.lbl_val_status.config(
                    text=f"{'✓' if ok else '✗'} {msg}",
                    fg=self.SUCCESS_COLOR if ok else self.ERROR_COLOR,
                )

            self.root.after(0, update_ui)

        threading.Thread(target=run_check, daemon=True).start()

    def _register_face_async(self):
        name = self.entry_name.get().strip() or "User"
        self.btn_register_face.config(state="disabled", text="Enrolling...")
        self.lbl_face_status.config(text="Starting webcam...", fg=self.TEXT_MUTED)

        def worker():
            from face_recognition_module import is_trained, live_register_face
            from security.auth import verify_enrolled_owner

            if (
                config.FACE_AUTH_ENABLED
                and is_trained()
                and not verify_enrolled_owner()
            ):
                def report_denied():
                    self.btn_register_face.config(
                        state="normal", text="Re-Register Face"
                    )
                    self.lbl_face_status.config(
                        text="✗ Owner verification failed",
                        fg=self.ERROR_COLOR,
                    )
                    messagebox.showerror(
                        "Face Registration Denied",
                        "Verify the enrolled owner before replacing the face profile.",
                    )

                self.root.after(0, report_denied)
                return

            success = live_register_face(name)

            def update_ui():
                self.btn_register_face.config(state="normal", text="Re-Register Face")
                if success:
                    self.face_registered = True
                    self.lbl_face_status.config(text=f"✓ Face registered for {name}", fg=self.SUCCESS_COLOR)
                    messagebox.showinfo("Success", f"Face registration completed for {name}!")
                else:
                    self.lbl_face_status.config(text="✗ Face registration failed", fg=self.ERROR_COLOR)
                    messagebox.showwarning("Warning", "Could not complete face registration. Check your camera.")

            self.root.after(0, update_ui)

        threading.Thread(target=worker, daemon=True).start()

    def _load_existing_values(self):
        settings = load_settings()
        if settings.get("USER_NAME"):
            self.entry_name.delete(0, tk.END)
            self.entry_name.insert(0, settings["USER_NAME"])
        if settings.get("USER_CITY"):
            self.entry_city.delete(0, tk.END)
            self.entry_city.insert(0, settings["USER_CITY"])
        if settings.get("WAKE_WORD"):
            self.entry_wake.delete(0, tk.END)
            self.entry_wake.insert(0, settings["WAKE_WORD"])

        provider = settings.get("LLM_PROVIDER") or os.getenv("LLM_PROVIDER", "groq")
        if provider not in ("groq", "gemini", "openai"):
            provider = "groq"
        self.provider_var.set(provider)
        self._on_provider_change()

        if provider == "groq":
            key = settings.get("GROQ_API_KEY") or os.getenv("GROQ_API_KEY", "")
        elif provider == "gemini":
            key = settings.get("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY", "")
        else:
            key = settings.get("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY", "")

        if _is_valid_configured_key(key):
            self.entry_api_key.delete(0, tk.END)
            self.entry_api_key.insert(0, key)

        if settings.get("OPENAI_BASE_URL"):
            self.entry_base_url.delete(0, tk.END)
            self.entry_base_url.insert(0, settings["OPENAI_BASE_URL"])

        if settings.get("SMTP_EMAIL"):
            self.entry_email.delete(0, tk.END)
            self.entry_email.insert(0, settings["SMTP_EMAIL"])
        if settings.get("SMTP_PASSWORD"):
            self.entry_app_pass.delete(0, tk.END)
            self.entry_app_pass.insert(0, settings["SMTP_PASSWORD"])

        if "FACE_AUTH_ENABLED" in settings:
            self.face_auth_var.set(str(settings["FACE_AUTH_ENABLED"]).lower() == "true")
        if "REQUIRE_CONFIRMATION_FOR_DANGEROUS" in settings:
            self.confirm_dangerous_var.set(
                str(settings["REQUIRE_CONFIRMATION_FOR_DANGEROUS"]).lower() == "true"
            )

    def _on_finish(self):
        name = self.entry_name.get().strip() or "User"
        city = self.entry_city.get().strip() or "New York"
        wake = self.entry_wake.get().strip().lower() or "zenith"
        provider = self.provider_var.get()
        api_key = self.entry_api_key.get().strip()
        face_enabled = self.face_auth_var.get()
        confirm_dangerous = self.confirm_dangerous_var.get()
        email_val = self.entry_email.get().strip()
        pass_val = self.entry_app_pass.get().strip()

        if not api_key:
            res = messagebox.askyesno(
                "No API Key",
                "You haven't entered an API key. ZENITH will run in offline mode with limited knowledge. Proceed anyway?",
            )
            if not res:
                return

        new_settings = {
            "SETUP_COMPLETED": True,
            "USER_NAME": name,
            "USER_CITY": city,
            "WAKE_WORD": wake,
            "LLM_PROVIDER": provider,
            "FACE_AUTH_ENABLED": face_enabled,
            "REQUIRE_CONFIRMATION_FOR_DANGEROUS": confirm_dangerous,
        }

        if provider == "groq":
            new_settings["GROQ_API_KEY"] = api_key
            new_settings["GROQ_MODEL"] = "llama-3.3-70b-versatile"
        elif provider == "gemini":
            new_settings["GEMINI_API_KEY"] = api_key
            new_settings["GEMINI_MODEL"] = "gemini-2.0-flash"
        else:
            new_settings["OPENAI_API_KEY"] = api_key
            new_settings["OPENAI_BASE_URL"] = self.entry_base_url.get().strip() or "https://api.openai.com/v1"
            new_settings["OPENAI_MODEL"] = "gpt-4o-mini"

        if email_val:
            new_settings["SMTP_EMAIL"] = email_val
        if pass_val:
            new_settings["SMTP_PASSWORD"] = pass_val

        if not save_settings(new_settings):
            messagebox.showerror(
                "Configuration Not Saved",
                f"ZENITH could not save settings to {SETTINGS_FILE}. Check folder permissions and try again.",
            )
            return
        for k, v in new_settings.items():
            os.environ[k] = str(v)
        config.reload_config()

        self.setup_successful = True
        logger.info("Setup wizard completed successfully.")
        self.root.destroy()


def run_setup_wizard() -> bool:
    """Launch the setup wizard GUI."""
    if not _authorize_existing_owner():
        return False
    root = tk.Tk()
    wizard = ZenithSetupWizard(root)
    root.mainloop()
    return wizard.setup_successful


def _authorize_existing_owner() -> bool:
    """Require the enrolled owner before changing settings or replacing biometrics."""
    if not config.FACE_AUTH_ENABLED:
        return True

    from face_recognition_module import is_trained
    if not is_trained():
        return True

    from security.auth import verify_enrolled_owner
    if verify_enrolled_owner():
        return True

    logger.warning("Settings access denied because owner verification failed")
    print("Setup denied: owner face verification failed.")
    return False


def run_cli_setup() -> bool:
    """Interactive command-line setup fallback."""
    if not _authorize_existing_owner():
        return False

    print("=" * 52)
    print("  ZENITH AI — First-Run CLI Setup")
    print("=" * 52)

    from core.diagnostics import format_diagnostics_report, run_diagnostics
    print(format_diagnostics_report(run_diagnostics(probe_hardware=False)))
    print()

    name = input("Enter your name (default: User): ").strip() or "User"
    city = input("Enter your city (default: New York): ").strip() or "New York"
    wake = input("Enter wake word (default: zenith): ").strip().lower() or "zenith"

    print("\nChoose AI Provider:")
    print("1. Groq (Free & Fast at https://console.groq.com/keys)")
    print("2. Google Gemini (Free at https://aistudio.google.com/apikey)")
    print("3. OpenAI-Compatible (OpenAI / OpenRouter / Ollama)")
    choice = input("Select [1/2/3] (default: 1): ").strip()

    if choice == "2":
        provider = "gemini"
    elif choice == "3":
        provider = "openai"
    else:
        provider = "groq"

    key = input(f"Enter your {provider.upper()} API Key: ").strip()

    face_choice = input("Enable Face Authentication gate? [Y/n]: ").strip().lower()
    face_enabled = face_choice != "n"

    confirm_choice = input("Require confirmation for sensitive actions (Email/WhatsApp/System)? [Y/n]: ").strip().lower()
    confirm_enabled = confirm_choice != "n"

    email_val = input("Enter email address (optional): ").strip()
    pass_val = input("Enter email app password (optional): ").strip()

    new_settings = {
        "SETUP_COMPLETED": True,
        "USER_NAME": name,
        "USER_CITY": city,
        "WAKE_WORD": wake,
        "LLM_PROVIDER": provider,
        "FACE_AUTH_ENABLED": face_enabled,
        "REQUIRE_CONFIRMATION_FOR_DANGEROUS": confirm_enabled,
    }

    if provider == "groq":
        new_settings["GROQ_API_KEY"] = key
        new_settings["GROQ_MODEL"] = "llama-3.3-70b-versatile"
    elif provider == "gemini":
        new_settings["GEMINI_API_KEY"] = key
        new_settings["GEMINI_MODEL"] = "gemini-2.0-flash"
    else:
        base_url = input("Enter OpenAI-compatible Base URL (default: https://api.openai.com/v1): ").strip()
        new_settings["OPENAI_API_KEY"] = key
        new_settings["OPENAI_BASE_URL"] = base_url or "https://api.openai.com/v1"
        new_settings["OPENAI_MODEL"] = "gpt-4o-mini"

    if email_val:
        new_settings["SMTP_EMAIL"] = email_val
    if pass_val:
        new_settings["SMTP_PASSWORD"] = pass_val

    if not save_settings(new_settings):
        print(f"Error: Could not save settings to {SETTINGS_FILE}. Check folder permissions.")
        return False
    for k, v in new_settings.items():
        os.environ[k] = str(v)
    config.reload_config()

    if face_enabled and not TRAINER_PATH.exists():
        enroll_now = input("No face profile enrolled yet. Enroll from webcam now? [y/N]: ").strip().lower()
        if enroll_now == "y":
            from face_recognition_module import live_register_face
            live_register_face(name)

    print(f"\n✓ Configuration saved to {SETTINGS_FILE}")
    return True


if __name__ == "__main__":
    if "--cli" in sys.argv:
        run_cli_setup()
    else:
        run_setup_wizard()
