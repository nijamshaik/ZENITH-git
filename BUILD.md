# 🛠️ ZENITH AI Assistant — Developer & Packaging Guide

This document describes how to package, build, and distribute ZENITH as a standalone Windows executable and Inno Setup installer.

---

## 1. Prerequisites

To build the distributable installer, ensure the following are installed on your Windows machine:

1. **Python 3.9+** (64-bit recommended) with `pip`
2. **Microsoft Visual C++ 2015-2022 Redistributable**
3. **Inno Setup 6** (Optional, for building the `.exe` setup wizard):
   - Download from: [https://jrsoftware.org/isdl.php](https://jrsoftware.org/isdl.php)
   - Ensure `ISCC.exe` is in `C:\Program Files (x86)\Inno Setup 6\` or on system `PATH`.

---

## 2. Setting Up the Build Environment

```powershell
# Clone repo
git clone https://github.com/Manikanta1216/ai-daemon.git
cd ai-daemon

# Create virtual environment
python -m venv venv
venv\Scripts\activate

# Install all production & packaging dependencies
pip install -r requirements.txt
pip install pyinstaller
```

---

## 3. One-Click Automated Build

A complete build script is provided in `build.ps1`. It cleans old artifacts, runs PyInstaller, and invokes Inno Setup:

```powershell
# Run the automated build pipeline
.\build.ps1
```

### Build Script Flags:
- `.\build.ps1 -SkipInstaller`: Compiles PyInstaller output only (`dist/ZENITH/`), skipping Inno Setup.
- `.\build.ps1 -CleanOnly`: Cleans `build/` and `dist/` folders and exits.

---

## 4. Manual Packaging Steps

### Step A: Build with PyInstaller
The configuration is maintained in `ZENITH.spec`. To build manually:

```powershell
pyinstaller ZENITH.spec --clean --noconfirm
```

**Output**:
- `dist/ZENITH/` contains `ZENITH.exe` and all bundled DLLs, models, and assets.
- This directory is completely portable and can be zipped for distribution.

### Step B: Compile Inno Setup Installer
The installer definition is in `installer.iss`. To compile manually:

```powershell
& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer.iss
```

**Output**:
- `dist/installer/ZENITH-Setup-v2.0.exe`

---

## 5. Architectural Principles for Portability

1. **AppData Redirection**:
   - Never write to the application folder (e.g. `C:\Program Files\ZENITH AI` is read-only for standard users).
   - All writable files must reside in `%APPDATA%\ZENITH` (managed centrally by `config.py`).
2. **PyInstaller Asset Resolution**:
   - Use `config.resource_path("relative/path")` to access bundled files.
   - When running frozen, PyInstaller sets `sys._MEIPASS`. The helper transparently redirects to `_MEIPASS` or the development project root.
3. **Graceful Binary Detection**:
   - Never hardcode paths to external tools (`git-bash.exe`, `tesseract.exe`, `chrome.exe`).
   - Use `shutil.which()`, standard `ProgramFiles` candidates, and Windows Registry fallbacks.
4. **Log Sanitization**:
   - `SensitiveDataFilter` in `jarvis.py` intercepts log records and redacts any API keys matching `gsk_*`, `AIzaSy*`, or `Bearer *` before writing to `%APPDATA%\ZENITH\logs\zenith.log`.
