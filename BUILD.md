# Windows build and release guide

## Prerequisites

- Windows 10/11, 64-bit
- Python 3.11+
- Inno Setup 6 for the installer (optional when building only the portable folder)
- Microsoft Visual C++ 2015–2022 runtime for OpenCV on target machines, if not already installed

## Local build

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
.\build.ps1 -SkipInstaller
```

This creates `dist\ZENITH\ZENITH.exe` and its bundled dependencies. To also build the Inno Setup installer, install Inno Setup 6 and run:

```powershell
.\build.ps1
```

The `ZENITH_VERSION` environment variable sets the installer version; local builds default to `2.1.0`. The script's `-CleanOnly` option removes generated `build\` and `dist\` outputs.

## Automated release

Push a version tag such as `v2.1.0` to run `.github/workflows/build-release.yml`. Before packaging, CI:

1. Scans the repository for committed secrets.
2. Compiles sources, runs Ruff checks and unit tests, and audits declared production dependencies with `pip-audit`.
3. Builds the Windows app and installer.
4. Creates a portable ZIP and tracked-source ZIP, rejects `.env`/`venv_new` content in the executable bundle, and writes `SHA256SUMS.txt`.
5. Uploads build artifacts for manual runs and publishes versioned files with generated release notes for version tags.

Each release is unsigned. End users should verify the downloaded file against its entry in `SHA256SUMS.txt`.
