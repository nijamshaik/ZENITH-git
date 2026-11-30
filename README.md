# ZENITH

ZENITH is a Windows desktop assistant that accepts voice or typed commands, routes requests through local intent handling and optional LLM providers, and can operate supported desktop, browser, messaging, and OCR features.

## Proposal alignment

The proposal document was not present in the workspace during this update. This mapping is based on the feature and module descriptions supplied with the request; confirm exact naming against the proposal before treating it as a formal traceability matrix.

| Feature area | Current implementation |
|---|---|
| Face access gate and enrollment | `security/auth.py`, `face_recognition_module.py`, `modules/face_monitor_module.py` |
| Voice command input | `core/speech.py`, `jarvis.py` |
| Typed command input | `jarvis.py --text`, `core/brain.py` |
| Speech recognition and speech output | `core/speech.py` (SpeechRecognition/PyAudio and configured TTS backends) |
| Intent classification | `core/intent_classifier.py` |
| LLM provider routing and offline fallback | `ai/llm_client.py`, `core/ai_router.py` |
| Multi-step task planning and execution | `core/agent.py`, `core/task_runner.py`, `core/executor.py` |
| Session and persistent memory | `core/memory.py` |
| Desktop, browser, system, and media actions | `modules/automation_module.py`, `modules/browser.py`, `modules/system_module.py`, `modules/media_module.py` |
| Email, WhatsApp, OCR, and camera workflows | `modules/email_module.py`, `modules/whatsapp_module.py`, `modules/ocr_module.py`, `OCR.py` |

The corresponding eight implementation groupings are: application/setup, face authentication/security, speech I/O, orchestration/routing, LLM providers, memory, desktop/web/media automation, and communications/vision. Features that depend on external hardware, credentials, or programs are optional and report unavailable dependencies rather than being bundled as services.

## Security behavior

- Face authentication is enabled by default and gates assistant commands when a face profile is enrolled. If authentication is enabled but no face is enrolled, ZENITH asks to enroll and does not continue as an unauthenticated guest.
- Face data, settings, memory, contacts, and logs are stored under `%APPDATA%\ZENITH` on Windows. API credentials in `settings.json` are plaintext; protect the Windows user account and do not share that folder.
- The executor only dispatches registered, allow-listed intents. Email, WhatsApp, system-control, file-operation, process-termination, face-reset, and GUI-automation actions require explicit confirmation by default.
- `--no-auth` bypasses the face gate for that run. Use it only when you intentionally accept that reduced protection.
- ZENITH can only constrain actions routed through its executor. Do not treat face recognition or the action allow-list as a substitute for operating-system account security.

## System requirements

- Windows 10 or 11, 64-bit.
- For the installer or portable package: no Python installation is required. The Microsoft Visual C++ 2015–2022 runtime may be required by OpenCV.
- For source installation: Python 3.11 or newer and `pip`.
- Camera required for face enrollment and verification; microphone required for voice input. Use text mode when no microphone is available.
- Tesseract-OCR is an optional system installation for OCR. It is not bundled.
- An API key is optional. Without one, local commands and the offline conversational fallback remain available.

## Install a published release

1. Open the [ZENITH GitHub Releases](https://github.com/nijamshaik/ZENITH-git/releases) page and download either `ZENITH-Setup-v<version>.exe` or `ZENITH-Windows-x64.zip`, plus `SHA256SUMS.txt`.
2. Verify the download in PowerShell:

   ```powershell
   Get-FileHash .\ZENITH-Setup-v<version>.exe -Algorithm SHA256
   ```

   Compare the hash with the matching line in `SHA256SUMS.txt`.
3. Run the installer and launch ZENITH from the Start Menu or Desktop. For the portable option, extract the ZIP and run `ZENITH.exe`.
4. On first launch, complete the setup wizard. Choose Groq, Gemini, or an OpenAI-compatible provider and enter your own key if you want LLM features. The key is stored in `%APPDATA%\ZENITH\settings.json`.
5. Enroll a face in the wizard or when prompted at startup. If you do not have a camera, disable face authentication in setup and use the explicit text mode as needed.

The release installer is unsigned; Windows SmartScreen may show a warning. Verify its SHA256 checksum before running it.

## Configure with `.env` (optional)

The setup wizard is the recommended option. For source installations, copy `.env.example` to `.env` and set the provider and credentials there; do not edit Python source files or commit `.env`.

Supported settings include:

- `LLM_PROVIDER`: `groq`, `gemini`, or `openai`.
- `GROQ_API_KEY`, `GEMINI_API_KEY`, or `OPENAI_API_KEY`.
- `OPENAI_BASE_URL` and `OPENAI_MODEL` for OpenAI-compatible services.
- `FACE_AUTH_ENABLED`, `FACE_SESSION_DURATION_MINUTES`, and `REQUIRE_CONFIRMATION_FOR_DANGEROUS`.
- Optional SMTP settings for email actions.

Settings saved by the wizard in `%APPDATA%\ZENITH\settings.json` take precedence over `.env`. Keep API keys private.

## Run from source

```powershell
git clone https://github.com/nijamshaik/ZENITH-git.git
cd ZENITH-git
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python jarvis.py
```

For development and tests:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
ruff check --select E9,F63,F7,F82 ai core modules security config.py jarvis.py setup_wizard.py tests
```

## First-run checks and commands

```powershell
python jarvis.py --setup           # Open setup again
python jarvis.py --check           # Check dependencies and configuration
python jarvis.py --check-hardware  # Also probe camera and microphone
python jarvis.py --text            # Type commands instead of using a microphone
python jarvis.py --register-face   # Enroll or replace a face profile
python jarvis.py --reset-face      # Type RESET when prompted to remove biometric data
python jarvis.py --no-auth         # Explicitly bypass face authentication
```

Example requests include:

- “Open Notepad” or “Open Chrome”
- “Search the web for …”
- “Take a screenshot” or “Read text on screen” (OCR needs Tesseract)
- “Set a timer for 60 seconds”
- “Send an email to …” or “Send a WhatsApp message to …” (confirmation required)
- “Lock the workstation” or “Restart” (confirmation required)
- “Remember that …” and “What do you remember?”

Email requires SMTP configuration. WhatsApp actions require the configured WhatsApp workflow and may open a browser. ZENITH will ask for confirmation before carrying out sensitive sends or changes.

## Troubleshooting

- **Face login fails:** check camera permission, lighting, and the enrolled profile. Use `python jarvis.py --check-hardware`; do not disable authentication unless you accept the security impact.
- **No microphone:** start with `python jarvis.py --text`.
- **OCR unavailable:** install Tesseract-OCR separately, then run `python jarvis.py --check`.
- **LLM unavailable:** check the selected provider/key with `python jarvis.py --setup`. Local capabilities remain usable without an API key.
- **Windows blocks an unsigned installer:** verify the SHA256 checksum, then follow your organization’s software policy before deciding whether to run it.
- **Need to reset biometrics:** run `python jarvis.py --reset-face`; this removes the enrolled face data.

## Build and release

For a local Windows build, install `requirements-dev.txt` and Inno Setup 6, then run:

```powershell
.\build.ps1 -SkipInstaller  # Build portable dist\ZENITH only
.\build.ps1                 # Build portable app and Inno Setup installer
```

Pushing a version tag such as `v2.1.2` runs `.github/workflows/build-release.yml`. It scans for committed secrets, compiles and lints the Python sources, runs unit tests and `pip-audit`, builds the Windows application and installer, creates source and portable ZIP archives, writes SHA256 checksums, and publishes the files with generated release notes. Manual workflow runs create downloadable build artifacts but do not publish a release.

## License

ZENITH is distributed under the MIT License. See [LICENSE](LICENSE).
