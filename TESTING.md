# 🧪 ZENITH AI — Clean Machine Validation Checklist

This checklist is designed for testing **ZENITH AI Assistant** on a pristine Windows 10/11 environment with **no Python**, **no Git**, and **no developer tools** installed.

---

## 📋 Test Matrix & Scenarios

| Test Case | Objective | Expected Result | Pass/Fail |
| :--- | :--- | :--- | :---: |
| **TC-01: Clean Machine Install** | Run `ZENITH-Setup-v2.0.exe` without Python installed | Installs smoothly to `C:\Program Files\ZENITH AI`, creates Desktop & Start Menu shortcuts. | [ ] |
| **TC-02: SmartScreen Handling** | Observe Windows Defender SmartScreen prompt | Clicking *"More info"* → *"Run anyway"* allows installer execution. | [ ] |
| **TC-03: First-Run Wizard** | First launch of `ZENITH.exe` | Tkinter dark GUI opens automatically asking for User Name, AI Provider, API Key, and Face Login. | [ ] |
| **TC-04: API Key Live Validation** | Test valid & invalid Groq/Gemini key in wizard | Valid key shows `✓ Valid API key!`. Invalid key shows clear error and rejects save until corrected or confirmed offline. | [ ] |
| **TC-05: Webcam Face Enrollment** | Click "Register Face from Webcam" in wizard | Camera window opens, captures 30 samples, trains LBPH model, and saves `trainer.yml` to `%APPDATA%\ZENITH\trainer\`. | [ ] |
| **TC-06: Face Login & Anti-Spoofing** | Launch ZENITH and look at webcam | Micro-movements verified, face recognized, greets `Welcome back, [Name]!`. | [ ] |
| **TC-07: Impostor / Second Person Face** | Have an unregistered person look at the camera | System rejects access: *"I see someone, but I don't recognize them."* Snapshot saved to `%APPDATA%\ZENITH\intruders\`. | [ ] |
| **TC-08: Photo Spoof Attack** | Hold a printed photo or phone screen photo to webcam | Anti-spoofing challenge fails due to lack of 3D micro-movement variance (`x_var`, `y_var` < 2.0). Access denied. | [ ] |
| **TC-09: No-Webcam Hardware** | Disconnect or disable webcam in Device Manager | Application starts without crashing. Logs camera status and falls back to voice/guest mode. | [ ] |
| **TC-10: No-Microphone Hardware** | Disconnect microphone or disable in Sound Settings | System logs microphone absence and activates interactive keyboard text mode (`>`). No crash or traceback. | [ ] |
| **TC-11: No-Internet / Offline Mode** | Turn on Airplane Mode or disconnect Wi-Fi | Local app launching (*"Open VS Code"*, *"Open Notepad"*), volume control, and offline Q&A dictionary work seamlessly. | [ ] |
| **TC-12: Desktop & System Automation** | Voice command *"Open Chrome"*, *"Take screenshot"*, *"Mute"* | Executes commands accurately using Win32 API and system resolver. | [ ] |
| **TC-13: Re-Configure Settings** | Launch `ZENITH.exe --setup` or Start Menu shortcut | Opens setup wizard with existing settings pre-filled. Changes save directly to `%APPDATA%\ZENITH\settings.json`. | [ ] |
| **TC-14: Reset Face Biometrics** | Click "Reset Face" in setup or run `--reset-face` | Wipes `%APPDATA%\ZENITH\trainer\trainer.yml` and `users.json`. Prompts to re-enroll cleanly. | [ ] |
| **TC-15: Clean Uninstallation** | Uninstall via Control Panel or Start Menu | Removes program files from `Program Files\ZENITH AI`. Prompts user whether to keep or remove `%APPDATA%\ZENITH`. | [ ] |

---

## 🛠️ Step-by-Step Test Procedure

### 1. Impostor Verification (Second Person)
1. Enroll Person A using the Setup Wizard.
2. Restart ZENITH.
3. Have Person B sit in front of the camera.
4. **Expected**: System fails to match confidence threshold (> 65%). Prompt: *"I couldn't recognize your face. Would you like to re-authenticate or register fresh?"*
5. Check `%APPDATA%\ZENITH\intruders\`: A snapshot with timestamp is recorded.

### 2. Disconnected Hardware Resilience
1. In Windows Settings → **Privacy & Security** → **Camera**, toggle Camera off.
2. Launch `ZENITH.exe`.
3. **Expected**: ZENITH announces camera is unavailable and smoothly continues into audio daemon mode.
4. In Windows Settings → **Privacy & Security** → **Microphone**, toggle Microphone off.
5. Launch `ZENITH.exe`.
6. **Expected**: Console displays `[Zenith] (Microphone unavailable) Type command below:` and waits for text input.

### 3. Verification of AppData Isolation
Open File Explorer and navigate to `%APPDATA%\ZENITH`:
- Verify `settings.json` exists and contains configuration.
- Verify `trainer\trainer.yml` contains the trained biometric weights.
- Verify `logs\zenith.log` is logging cleanly without exposing secret API keys.
