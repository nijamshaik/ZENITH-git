"""
ZENITH AI — First-Run Setup Wizard
Modern Tkinter GUI setup wizard for initial configuration:
- API Key setup & live verification (Groq / Gemini)
- User profile & preferences
- Webcam face enrollment & LBPH model training
- Saves configuration to %APPDATA%\\ZENITH\\settings.json
"""

import os
import sys
import json
import logging
import threading
import webbrowser
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
from typing import Dict, Any, Optional

import config
from config import (
    SETTINGS_FILE, USER_DATA_DIR, TRAINER_PATH, USERS_FILE,
    save_settings, load_settings
)

logger = logging.getLogger("zenith.setup")


def is_setup_completed() -> bool:
    """Check if the initial setup has already been completed."""
    settings = load_settings()
    has_api_key = bool(
        settings.get("GROQ_API_KEY")
        or settings.get("GEMINI_API_KEY")
        or os.getenv("GROQ_API_KEY")
        or os.getenv("GEMINI_API_KEY")
    )
    # Ignore default placeholder values
    if has_api_key:
        val = settings.get("GROQ_API_KEY") or os.getenv("GROQ_API_KEY", "")
        if "your_groq_api_key" in val.lower():
            has_api_key = False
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
        elif resp.status_code == 401:
            return False, "Invalid API key (401 Unauthorized)."
        else:
            return False, f"API error ({resp.status_code}): {resp.text[:100]}"
    except Exception as e:
        return False, f"Connection failed: {e}"


def validate_gemini_key(api_key: str) -> tuple:
    """Validate a Google Gemini API key via a test HTTP call."""
    import requests
    if not api_key or not api_key.strip():
        return False, "API key cannot be empty."

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.0-flash:generateContent?key={api_key.strip()}"
    )
    payload = {
        "contents": [{"parts": [{"text": "ping"}]}],
        "generationConfig": {"maxOutputTokens": 5},
    }
    try:
        resp = requests.post(url, json=payload, timeout=10)
        if resp.status_code == 200:
            return True, "Key verified successfully!"
        elif resp.status_code == 400 or resp.status_code == 403:
            return False, "Invalid API key or API not enabled."
        else:
            return False, f"API error ({resp.status_code}): {resp.text[:100]}"
    except Exception as e:
        return False, f"Connection failed: {e}"


class ZenithSetupWizard:
    """Modern Dark-Theme First-Run Setup Wizard for ZENITH."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("ZENITH AI — Setup Wizard")
        self.root.geometry("680x720")
        self.root.minsize(640, 680)
        self.root.configure(bg="#0f172a")

        # Color scheme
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
        # Header banner
        header = tk.Frame(self.root, bg=self.BG_DARK, pady=16)
        header.pack(fill="x", padx=24)

        title = tk.Label(
            header,
            text="⚡ ZENITH AI ASSISTANT",
            font=("Segoe UI", 18, "bold"),
            fg=self.ACCENT,
            bg=self.BG_DARK,
        )
        title.pack(anchor="w")

        subtitle = tk.Label(
            header,
            text="First-Run Setup & Personalization",
            font=("Segoe UI", 10),
            fg=self.TEXT_MUTED,
            bg=self.BG_DARK,
        )
        subtitle.pack(anchor="w")

        # Main scrollable or container card
        container = tk.Frame(self.root, bg=self.BG_DARK)
        container.pack(fill="both", expand=True, padx=24, pady=4)

        canvas = tk.Canvas(container, bg=self.BG_DARK, highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        self.scrollable_frame = tk.Frame(canvas, bg=self.BG_DARK)

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw", width=610)
        canvas.configure(xscrollcommand=None, yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # ── Card 1: User Profile ──
        self._build_profile_section(self.scrollable_frame)

        # ── Card 2: AI Provider & API Key ──
        self._build_ai_section(self.scrollable_frame)

        # ── Card 3: Biometric Face Login ──
        self._build_face_section(self.scrollable_frame)

        # ── Card 4: Email Automation (Optional) ──
        self._build_email_section(self.scrollable_frame)

        # ── Bottom action bar ──
        bottom_bar = tk.Frame(self.root, bg=self.BG_DARK, pady=16)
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
        card.pack(fill="x", pady=8)

        # Name row
        tk.Label(card, text="Your Name:", font=("Segoe UI", 9), fg=self.TEXT_WHITE, bg=self.CARD_BG).grid(row=0, column=0, sticky="w", pady=4)
        default_user = os.getenv("USERNAME", "User")
        self.entry_name = tk.Entry(card, font=("Segoe UI", 10), bg=self.INPUT_BG, fg=self.TEXT_WHITE, insertbackground=self.ACCENT, bd=1)
        self.entry_name.insert(0, default_user)
        self.entry_name.grid(row=0, column=1, sticky="ew", padx=8, pady=4)

        # City row
        tk.Label(card, text="City (Weather):", font=("Segoe UI", 9), fg=self.TEXT_WHITE, bg=self.CARD_BG).grid(row=1, column=0, sticky="w", pady=4)
        self.entry_city = tk.Entry(card, font=("Segoe UI", 10), bg=self.INPUT_BG, fg=self.TEXT_WHITE, insertbackground=self.ACCENT, bd=1)
        self.entry_city.insert(0, "New York")
        self.entry_city.grid(row=1, column=1, sticky="ew", padx=8, pady=4)

        # Wake word row
        tk.Label(card, text="Wake Word:", font=("Segoe UI", 9), fg=self.TEXT_WHITE, bg=self.CARD_BG).grid(row=2, column=0, sticky="w", pady=4)
        self.entry_wake = tk.Entry(card, font=("Segoe UI", 10), bg=self.INPUT_BG, fg=self.TEXT_WHITE, insertbackground=self.ACCENT, bd=1)
        self.entry_wake.insert(0, "jarvis")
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
        card.pack(fill="x", pady=8)

        self.provider_var = tk.StringVar(value="groq")

        rb_frame = tk.Frame(card, bg=self.CARD_BG)
        rb_frame.pack(fill="x", pady=4)

        rb_groq = tk.Radiobutton(
            rb_frame,
            text="Groq (Recommended — Ultra Fast & Free)",
            variable=self.provider_var,
            value="groq",
            font=("Segoe UI", 9, "bold"),
            fg=self.TEXT_WHITE,
            bg=self.CARD_BG,
            selectcolor="#0f172a",
            activebackground=self.CARD_BG,
            activeforeground=self.ACCENT,
            command=self._on_provider_change,
        )
        rb_groq.pack(anchor="w")

        rb_gemini = tk.Radiobutton(
            rb_frame,
            text="Google Gemini (Free API Key)",
            variable=self.provider_var,
            value="gemini",
            font=("Segoe UI", 9, "bold"),
            fg=self.TEXT_WHITE,
            bg=self.CARD_BG,
            selectcolor="#0f172a",
            activebackground=self.CARD_BG,
            activeforeground=self.ACCENT,
            command=self._on_provider_change,
        )
        rb_gemini.pack(anchor="w")

        # API Key input
        key_frame = tk.Frame(card, bg=self.CARD_BG)
        key_frame.pack(fill="x", pady=8)

        tk.Label(key_frame, text="API Key:", font=("Segoe UI", 9), fg=self.TEXT_WHITE, bg=self.CARD_BG).pack(anchor="w")
        
        input_row = tk.Frame(key_frame, bg=self.CARD_BG)
        input_row.pack(fill="x", pady=2)

        self.entry_api_key = tk.Entry(input_row, font=("Segoe UI", 10), bg=self.INPUT_BG, fg=self.TEXT_WHITE, show="•", insertbackground=self.ACCENT, bd=1)
        self.entry_api_key.pack(side="left", fill="x", expand=True)

        self.show_key_var = tk.BooleanVar(value=False)
        self.btn_toggle_show = tk.Checkbutton(
            input_row,
            text="Show",
            variable=self.show_key_var,
            font=("Segoe UI", 8),
            fg=self.TEXT_MUTED,
            bg=self.CARD_BG,
            selectcolor="#0f172a",
            activebackground=self.CARD_BG,
            command=self._toggle_show_key,
        )
        self.btn_toggle_show.pack(side="right", padx=6)

        # Free key link & test button row
        link_row = tk.Frame(card, bg=self.CARD_BG)
        link_row.pack(fill="x", pady=6)

        self.lbl_key_link = tk.Label(
            link_row,
            text="🔗 Get free Groq API key at console.groq.com",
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

        # Status label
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
        card.pack(fill="x", pady=8)

        self.face_auth_var = tk.BooleanVar(value=True)
        cb_face = tk.Checkbutton(
            card,
            text="Enable biometric Face Authentication on startup",
            variable=self.face_auth_var,
            font=("Segoe UI", 9),
            fg=self.TEXT_WHITE,
            bg=self.CARD_BG,
            selectcolor="#0f172a",
            activebackground=self.CARD_BG,
            activeforeground=self.ACCENT,
        )
        cb_face.pack(anchor="w", pady=4)

        desc = tk.Label(
            card,
            text="Enroll your face using your webcam. ZENITH uses local offline LBPH facial recognition with anti-spoofing liveness verification.",
            font=("Segoe UI", 8),
            fg=self.TEXT_MUTED,
            bg=self.CARD_BG,
            wraplength=550,
            justify="left",
        )
        desc.pack(anchor="w", pady=2)

        reg_row = tk.Frame(card, bg=self.CARD_BG)
        reg_row.pack(fill="x", pady=8)

        self.btn_register_face = tk.Button(
            reg_row,
            text="📷 Register Face from Webcam",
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
            text="🗑️ Reset Face",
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

        status_text = "✓ Face model enrolled" if self.face_registered else "⚠️ No face enrolled yet"
        status_color = self.SUCCESS_COLOR if self.face_registered else self.TEXT_MUTED

        self.lbl_face_status = tk.Label(
            reg_row,
            text=status_text,
            font=("Segoe UI", 9),
            fg=status_color,
            bg=self.CARD_BG,
        )
        self.lbl_face_status.pack(side="left", padx=12)

    def _build_email_section(self, parent):
        card = tk.LabelFrame(
            parent,
            text=" 4. Email Automation (Optional) ",
            font=("Segoe UI", 10, "bold"),
            fg=self.ACCENT,
            bg=self.CARD_BG,
            bd=1,
            relief="solid",
            padx=16,
            pady=12,
        )
        card.pack(fill="x", pady=8)

        desc = tk.Label(
            card,
            text="Optional: Configure Gmail / SMTP to send emails via voice command ('send email to Alice'). Use a Google App Password, not your regular password.",
            font=("Segoe UI", 8),
            fg=self.TEXT_MUTED,
            bg=self.CARD_BG,
            wraplength=550,
            justify="left",
        )
        desc.pack(anchor="w", pady=2)

        # Email row
        email_row = tk.Frame(card, bg=self.CARD_BG)
        email_row.pack(fill="x", pady=4)
        tk.Label(email_row, text="Email Address:", font=("Segoe UI", 9), fg=self.TEXT_WHITE, bg=self.CARD_BG, width=14, anchor="w").pack(side="left")
        self.entry_email = tk.Entry(email_row, font=("Segoe UI", 10), bg=self.INPUT_BG, fg=self.TEXT_WHITE, insertbackground=self.ACCENT, bd=1)
        self.entry_email.pack(side="left", fill="x", expand=True)

        # App Password row
        pass_row = tk.Frame(card, bg=self.CARD_BG)
        pass_row.pack(fill="x", pady=4)
        tk.Label(pass_row, text="App Password:", font=("Segoe UI", 9), fg=self.TEXT_WHITE, bg=self.CARD_BG, width=14, anchor="w").pack(side="left")
        self.entry_app_pass = tk.Entry(pass_row, font=("Segoe UI", 10), bg=self.INPUT_BG, fg=self.TEXT_WHITE, show="•", insertbackground=self.ACCENT, bd=1)
        self.entry_app_pass.pack(side="left", fill="x", expand=True)

        self.show_pass_var = tk.BooleanVar(value=False)
        self.btn_toggle_pass = tk.Checkbutton(
            pass_row,
            text="Show",
            variable=self.show_pass_var,
            font=("Segoe UI", 8),
            fg=self.TEXT_MUTED,
            bg=self.CARD_BG,
            selectcolor="#0f172a",
            activebackground=self.CARD_BG,
            command=self._toggle_show_pass,
        )
        self.btn_toggle_pass.pack(side="right", padx=6)

    def _toggle_show_pass(self):
        if self.show_pass_var.get():
            self.entry_app_pass.config(show="")
        else:
            self.entry_app_pass.config(show="•")

    def _reset_face_data(self):
        if messagebox.askyesno("Confirm Face Reset", "Are you sure you want to delete all enrolled face data?"):
            from reset_face_data import reset_all_face_data
            reset_all_face_data()
            self.face_registered = False
            self.lbl_face_status.config(text="⚠️ No face enrolled yet", fg=self.TEXT_MUTED)
            self.btn_register_face.config(text="📷 Register Face from Webcam")
            messagebox.showinfo("Reset Complete", "Biometric face data cleared successfully.")

    def _on_provider_change(self):
        provider = self.provider_var.get()
        if provider == "groq":
            self.lbl_key_link.config(text="🔗 Get free Groq API key at console.groq.com")
        else:
            self.lbl_key_link.config(text="🔗 Get free Gemini API key at aistudio.google.com")
        self.lbl_val_status.config(text="")

    def _open_provider_link(self):
        provider = self.provider_var.get()
        if provider == "groq":
            webbrowser.open_new_tab("https://console.groq.com/keys")
        else:
            webbrowser.open_new_tab("https://aistudio.google.com/apikey")

    def _toggle_show_key(self):
        if self.show_key_var.get():
            self.entry_api_key.config(show="")
        else:
            self.entry_api_key.config(show="•")

    def _test_api_key_async(self):
        api_key = self.entry_api_key.get().strip()
        provider = self.provider_var.get()

        if not api_key:
            self.lbl_val_status.config(text="Please enter an API key first.", fg=self.ERROR_COLOR)
            return

        self.lbl_val_status.config(text="Validating key with API...", fg=self.TEXT_MUTED)
        self.btn_validate.config(state="disabled")

        def run_check():
            if provider == "groq":
                ok, msg = validate_groq_key(api_key)
            else:
                ok, msg = validate_gemini_key(api_key)

            def update_ui():
                self.btn_validate.config(state="normal")
                if ok:
                    self.lbl_val_status.config(text=f"✓ {msg}", fg=self.SUCCESS_COLOR)
                else:
                    self.lbl_val_status.config(text=f"✗ {msg}", fg=self.ERROR_COLOR)

            self.root.after(0, update_ui)

        threading.Thread(target=run_check, daemon=True).start()

    def _register_face_async(self):
        name = self.entry_name.get().strip() or "User"
        self.btn_register_face.config(state="disabled", text="Enrolling...")
        self.lbl_face_status.config(text="Starting webcam...", fg=self.TEXT_MUTED)

        def worker():
            from face_recognition_module import live_register_face
            success = live_register_face(name)

            def update_ui():
                self.btn_register_face.config(state="normal", text="📷 Re-Register Face")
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
        self.provider_var.set(provider)
        self._on_provider_change()

        key = ""
        if provider == "groq":
            key = settings.get("GROQ_API_KEY") or os.getenv("GROQ_API_KEY", "")
        else:
            key = settings.get("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY", "")

        if key and "your_" not in key:
            self.entry_api_key.delete(0, tk.END)
            self.entry_api_key.insert(0, key)

        if settings.get("SMTP_EMAIL"):
            self.entry_email.delete(0, tk.END)
            self.entry_email.insert(0, settings["SMTP_EMAIL"])
        if settings.get("SMTP_PASSWORD"):
            self.entry_app_pass.delete(0, tk.END)
            self.entry_app_pass.insert(0, settings["SMTP_PASSWORD"])

        if "FACE_AUTH_ENABLED" in settings:
            self.face_auth_var.set(str(settings["FACE_AUTH_ENABLED"]).lower() == "true")

    def _on_finish(self):
        name = self.entry_name.get().strip() or "User"
        city = self.entry_city.get().strip() or "New York"
        wake = self.entry_wake.get().strip().lower() or "jarvis"
        provider = self.provider_var.get()
        api_key = self.entry_api_key.get().strip()
        face_enabled = self.face_auth_var.get()
        email_val = self.entry_email.get().strip()
        pass_val = self.entry_app_pass.get().strip()

        if not api_key:
            res = messagebox.askyesno(
                "No API Key",
                "You haven't entered an API key. ZENITH will run in offline mode with limited knowledge. Proceed anyway?"
            )
            if not res:
                return

        new_settings = {
            "USER_NAME": name,
            "USER_CITY": city,
            "WAKE_WORD": wake,
            "LLM_PROVIDER": provider,
            "FACE_AUTH_ENABLED": face_enabled,
        }

        if provider == "groq":
            new_settings["GROQ_API_KEY"] = api_key
            new_settings["GROQ_MODEL"] = "openai/gpt-oss-120b"
        else:
            new_settings["GEMINI_API_KEY"] = api_key
            new_settings["GEMINI_MODEL"] = "gemini-2.0-flash"

        if email_val:
            new_settings["SMTP_EMAIL"] = email_val
        if pass_val:
            new_settings["SMTP_PASSWORD"] = pass_val

        save_settings(new_settings)

        # Apply to current runtime environment
        for k, v in new_settings.items():
            os.environ[k] = str(v)

        self.setup_successful = True
        logger.info("Setup wizard completed successfully.")
        self.root.destroy()


def run_setup_wizard() -> bool:
    """Launch the setup wizard GUI."""
    root = tk.Tk()
    wizard = ZenithSetupWizard(root)
    root.mainloop()
    return wizard.setup_successful


def run_cli_setup() -> bool:
    """Interactive command-line setup fallback."""
    print("=" * 50)
    print("  ZENITH AI — First-Run CLI Setup")
    print("=" * 50)

    name = input("Enter your name (default: User): ").strip() or "User"
    city = input("Enter your city (default: New York): ").strip() or "New York"
    wake = input("Enter wake word (default: jarvis): ").strip().lower() or "jarvis"

    print("\nChoose AI Provider:")
    print("1. Groq (Free & Fast at https://console.groq.com/keys)")
    print("2. Google Gemini (Free at https://aistudio.google.com/apikey)")
    choice = input("Select [1/2] (default: 1): ").strip()

    provider = "gemini" if choice == "2" else "groq"
    key = input(f"Enter your {provider.upper()} API Key: ").strip()

    face_choice = input("Enable Face Authentication? [Y/n]: ").strip().lower()
    face_enabled = face_choice != "n"

    email_val = input("Enter email address (optional): ").strip()
    pass_val = input("Enter email app password (optional): ").strip()

    new_settings = {
        "USER_NAME": name,
        "USER_CITY": city,
        "WAKE_WORD": wake,
        "LLM_PROVIDER": provider,
        "FACE_AUTH_ENABLED": face_enabled,
    }

    if provider == "groq":
        new_settings["GROQ_API_KEY"] = key
        new_settings["GROQ_MODEL"] = "openai/gpt-oss-120b"
    else:
        new_settings["GEMINI_API_KEY"] = key
        new_settings["GEMINI_MODEL"] = "gemini-2.0-flash"

    if email_val:
        new_settings["SMTP_EMAIL"] = email_val
    if pass_val:
        new_settings["SMTP_PASSWORD"] = pass_val

    save_settings(new_settings)
    print("\n✓ Configuration saved to %APPDATA%\\ZENITH\\settings.json")
    return True


if __name__ == "__main__":
    if "--cli" in sys.argv:
        run_cli_setup()
    else:
        run_setup_wizard()
