# ⚡ ZENITH AI ASSISTANT

> **Autonomous Windows Desktop AI Assistant with Biometric Face Authentication, Dynamic Desktop Automation, and Multi-LLM Intelligence.**

[![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%7C%2011-0078D6?logo=windows)](https://microsoft.com)
[![Python](https://img.shields.io/badge/Python-3.9%20%7C%203.10%20%7C%203.11-3776AB?logo=python)](https://python.org)
[![Computer Vision](https://img.shields.io/badge/OpenCV-Biometric%20LBPH-5C3EE8?logo=opencv)](https://opencv.org)
[![LLM Engine](https://img.shields.io/badge/LLM-Groq%20%7C%20Gemini-orange)](https://groq.com)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## 📖 Overview

**ZENITH** is an enterprise-grade, privacy-centric AI desktop assistant engineered specifically for Windows. It combines local computer vision, voice interaction, intelligent intent routing, and dynamic desktop automation into a seamless experience.

All user data (biometric face models, conversation memory, intruder logs, and settings) is stored securely in each user's `%APPDATA%\ZENITH` directory. No personal information or models are ever hardcoded or saved inside the application folder, making ZENITH 100% portable and multi-user ready.

---

## ✨ Key Features

- **Biometric Face Login**: Local offline OpenCV LBPH facial recognition with interactive **anti-spoofing liveness challenge** (head turn / tilt detection) to prevent photo attacks.
- **Multi-LLM Intelligence**: Powered by **Groq** (`llama-3.3-70b-versatile`, ultra-low latency) or **Google Gemini** (`gemini-2.0-flash`). Full offline fallback when no internet connection is available.
- **Dynamic Desktop Automation**: Launch applications (VS Code, Chrome, Git Bash, Slack, Spotify, etc.), control system power, adjust volume/brightness, capture screenshots, and automate web tasks.
- **Natural Voice & Text Modes**: Voice interaction with pyttsx3, Windows SAPI, or Edge-TTS, with automatic graceful fallback to keyboard text mode if no microphone is detected.
- **First-Run Setup Wizard**: Modern dark-theme Tkinter GUI to configure user preferences, validate API keys in real time, and enroll faces without manual file editing.
- **Zero Hardcoded Paths**: Complete path portability across any Windows PC.

---

## 🏗️ Architecture Diagram

```mermaid
flowchart TD
    subgraph UI ["User Interface Layer"]
        A1[Voice Input / Microphone]
        A2[Keyboard / Text Mode]
        A3[Webcam / Biometrics]
        A4[Tkinter Setup Wizard]
    end

    subgraph Security ["Security & Perception"]
        B1[Haar Cascade Detection]
        B2[Anti-Spoofing Liveness Check]
        B3[LBPH Face Recognizer]
        B4[Session & Intruders Handler]
    end

    subgraph Core ["Orchestration Core"]
        C1[Speech Engine pyttsx3/SAPI]
        C2[Jarvis Brain Orchestrator]
        C3[Intent Classifier & AI Router]
        C4[Dual-Layer Memory Short/Long]
    end

    subgraph AI ["AI Intelligence Layer"]
        D1[Groq Cloud LLM]
        D2[Google Gemini Flash]
        D3[Offline Rule Knowledge Engine]
    end

    subgraph Desktop ["Windows System Automation"]
        E1[App Resolver GitBash/Chrome/etc]
        E2[Tesseract OCR Engine]
        E3[System Power / Audio / Media]
        E4[PyAutoGUI & Win32 Controls]
    end

    subgraph Storage ["AppData Roaming Storage"]
        F1[%APPDATA%/ZENITH/settings.json]
        F2[%APPDATA%/ZENITH/trainer.yml]
        F3[%APPDATA%/ZENITH/memory/]
        F4[%APPDATA%/ZENITH/logs/zenith.log]
    end

    A1 --> C1
    A2 --> C2
    A3 --> B1 --> B2 --> B3 --> B4 --> C2
    A4 --> F1
    C2 --> C3
    C3 --> D1 & D2 & D3
    C3 --> E1 & E2 & E3 & E4
    C2 --> C4 --> F3
    B3 --> F2
    C2 --> F4
```

---

## 🚀 Installation & Running

You can use ZENITH via three convenient methods:

### Option 1: Windows Installer (Recommended for Users)
1. Download `ZENITH-Setup-v2.0.exe` from the latest GitHub Release.
2. Run the installer and choose whether to create desktop & startup shortcuts.
> [!NOTE]
> **Windows Defender SmartScreen Notice**: Because this installer is freshly built without an expensive enterprise certificate, Windows SmartScreen may show an alert saying *"Windows protected your PC"*.
> Click **"More info"** and then select **"Run anyway"** to continue installation.
3. Launch ZENITH from your Desktop or Start Menu!
4. On first launch, the **ZENITH Setup Wizard** will guide you through API key selection and optional face enrollment.

### Option 2: Portable Distribution
1. Download and extract the standalone `ZENITH` folder to any location on your PC.
2. Double-click `ZENITH.exe` to run. (No Python or pip required).

### Option 3: Run from Source (Developers)

#### Prerequisites:
- Windows 10 or 11
- Python 3.9, 3.10, or 3.11
- Microsoft Visual C++ 2015-2022 Redistributable ([Download](https://aka.ms/vs/17/release/vc_redist.x64.exe))

```powershell
# 1. Clone repository
git clone https://github.com/Manikanta1216/ai-daemon.git
cd ai-daemon

# 2. Create virtual environment
python -m venv venv
venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Launch ZENITH
python jarvis.py
```

---

## 🛠️ First-Run Configuration

When ZENITH launches for the first time, it automatically opens the **Setup Wizard**:

1. **User Profile**: Enter your name, city (for weather forecasts), and preferred wake word (`jarvis` or `zenith`).
2. **AI Provider**:
   - **Groq (Recommended)**: Get a free API key at [console.groq.com/keys](https://console.groq.com/keys).
   - **Google Gemini**: Get a free API key at [aistudio.google.com/apikey](https://aistudio.google.com/apikey).
   - Click **Validate Key** to test connectivity and model readiness before proceeding.
3. **Face Registration**:
   - Check **Enable Face Login on Startup**.
   - Click **Register Face from Webcam**.
   - Look at the camera while the system captures 30 biometric samples and trains the local LBPH recognizer.
4. Click **Save & Launch ZENITH**.

Settings are saved to `%APPDATA%\ZENITH\settings.json`.

---

## 🎯 CLI Commands & Flags

```powershell
python jarvis.py                  # Normal voice daemon + face auth
python jarvis.py --setup          # Re-open the Setup Wizard GUI
python jarvis.py --register-face  # Re-enroll face from webcam
python jarvis.py --reset-face     # Clear all biometric and face data
python jarvis.py --text           # Interactive text command mode (no microphone)
python jarvis.py --no-auth        # Bypass biometric face authentication
python jarvis.py --no-gui         # Run terminal-based setup wizard
```

---

## 🗣️ Voice Commands Reference

| Category | Example Voice Commands | Action |
| :--- | :--- | :--- |
| **App Launching** | *"Open VS Code"*, *"Open Chrome"*, *"Launch Spotify"* | Opens desktop app via fuzzy matching |
| **Web Browsing** | *"Search Google for quantum computing"*, *"Search YouTube for lo-fi"* | Opens query in default browser |
| **System Control** | *"Lock workstation"*, *"Sleep"*, *"Volume up"*, *"Mute"* | Controls Windows system states |
| **Information** | *"What's the weather in Tokyo?"*, *"What time is it?"*, *"Tell me a joke"* | Real-time weather and system info |
| **Productivity** | *"Take screenshot"*, *"Create folder Reports"*, *"Check battery"* | Executes OS file/media automation |
| **Biometrics** | *"Re-register face"*, *"Reset face data"*, *"Open settings"* | Triggers setup and biometric management |
| **Exit** | *"Goodbye"*, *"Exit"*, *"Quit"* | Shuts down the assistant safely |

---

## 📂 Data Storage Architecture

ZENITH adheres to Microsoft Windows application guidelines. Application assets remain read-only in the installation folder, while all user data is isolated in `%APPDATA%\ZENITH`:

```text
%APPDATA%\ZENITH\
├── settings.json       # User settings & API keys (overrides .env)
├── users.json          # ID-to-name biometric mapping
├── contacts.json       # WhatsApp / communication contacts
├── logs\
│   └── zenith.log      # Centralized rotating application log (max 5MB)
├── trainer\
│   └── trainer.yml     # Trained OpenCV LBPH biometric model
├── samples\            # Temporary face training samples
├── registered_faces\   # User face snapshots
├── intruders\          # Security snapshots of failed login attempts
└── memory\
    ├── short_term.json # Session interaction buffer
    └── long_term.json  # Long-term knowledge graph
```

---

## 🔍 Troubleshooting & Graceful Fallbacks

- **Camera Not Found / Disconnected**: If face authentication is enabled but the camera is disconnected, ZENITH logs the error and falls back to limited voice/guest mode without crashing.
- **Microphone Unavailable**: If no microphone or PyAudio device is detected, ZENITH automatically activates keyboard text mode (`You >`).
- **Offline / No Internet**: Local app launching, system power commands, volume controls, and offline conversational responses remain functional.
- **Invalid API Key**: Use `python jarvis.py --setup` to re-enter and validate your API key.
- **Reset All Face Data**: Run `python jarvis.py --reset-face` to wipe corrupted models and start fresh.

---

## 📜 License

Distributed under the MIT License. See [LICENSE](LICENSE) for more details.
