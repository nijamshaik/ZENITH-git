# =====================================================================
# ZENITH AI Assistant — One-Click Automated Build Pipeline
# Packages Python application using PyInstaller, then compiles
# Windows installer using Inno Setup (ISCC) if installed.
# =====================================================================

[CmdletBinding()]
param (
    [switch]$SkipInstaller = $false,
    [switch]$CleanOnly = $false
)

$ErrorActionPreference = "Stop"
$ProjectRoot = $PSScriptRoot
if (-not $env:ZENITH_VERSION) {
    $env:ZENITH_VERSION = "2.1.2"
}

Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "       ZENITH AI ASSISTANT - BUILD PIPELINE             " -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "Project directory: $ProjectRoot" -ForegroundColor Gray

# ── 1. Clean previous build artifacts ──
Write-Host ""
Write-Host "[1/4] Cleaning previous build outputs..." -ForegroundColor Yellow
$DirectoriesToClean = @(
    (Join-Path $ProjectRoot "build"),
    (Join-Path $ProjectRoot "dist")
)

foreach ($dir in $DirectoriesToClean) {
    if (Test-Path $dir) {
        Write-Host "  Removing $dir..." -ForegroundColor DarkGray
        Remove-Item -Path $dir -Recurse -Force
    }
}

if ($CleanOnly) {
    Write-Host "Clean complete. Exiting." -ForegroundColor Green
    exit 0
}

# ── 2. Validate prerequisites ──
Write-Host ""
Write-Host "[2/4] Verifying build prerequisites..." -ForegroundColor Yellow

$PythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $PythonCmd) {
    Write-Error "Python was not found on PATH. Please install Python 3.11+."
}
Write-Host "  Python: $(python --version)" -ForegroundColor DarkGray
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"
if ($LASTEXITCODE -ne 0) {
    throw "Python 3.11 or newer is required to build ZENITH."
}

$PyInstallerInstalled = python -c "import PyInstaller; print(PyInstaller.__version__)" 2>$null
if (-not $PyInstallerInstalled) {
    Write-Host "  PyInstaller not found. Installing..." -ForegroundColor DarkGray
    pip install pyinstaller
} else {
    Write-Host "  PyInstaller: $PyInstallerInstalled" -ForegroundColor DarkGray
}

# Ensure assets exist
$IconPath = Join-Path $ProjectRoot "assets\zenith.ico"
if (-not (Test-Path $IconPath)) {
    Write-Host "  Warning: Icon not found at $IconPath" -ForegroundColor Yellow
}

# ── 3. Run PyInstaller ──
Write-Host ""
Write-Host "[3/4] Running PyInstaller build (onedir)..." -ForegroundColor Yellow
$SpecPath = Join-Path $ProjectRoot "ZENITH.spec"
if (-not (Test-Path $SpecPath)) {
    Write-Error "ZENITH.spec was not found in $ProjectRoot"
}

$BuildStartTime = Get-Date
pyinstaller $SpecPath --clean --noconfirm

$ExePath = Join-Path $ProjectRoot "dist\ZENITH\ZENITH.exe"
if (-not (Test-Path $ExePath)) {
    Write-Error "PyInstaller build completed, but $ExePath was not found!"
}

$BuildDuration = (Get-Date) - $BuildStartTime
Write-Host "  Compilation succeeded in $([math]::Round($BuildDuration.TotalSeconds, 1))s!" -ForegroundColor Green
Write-Host "  Output folder: $(Join-Path $ProjectRoot 'dist\ZENITH')" -ForegroundColor DarkCyan

if ($SkipInstaller) {
    Write-Host ""
    Write-Host "Build complete (--SkipInstaller flag used)." -ForegroundColor Green
    exit 0
}

# ── 4. Compile Inno Setup Installer ──
Write-Host ""
Write-Host "[4/4] Checking for Inno Setup Compiler (ISCC.exe)..." -ForegroundColor Yellow

$pf86 = [System.Environment]::GetEnvironmentVariable("ProgramFiles(x86)")
$pf = [System.Environment]::GetEnvironmentVariable("ProgramFiles")
$localApp = [System.Environment]::GetEnvironmentVariable("LOCALAPPDATA")

$ISCCCandidates = @(
    "ISCC.exe",
    (Join-Path $pf86 "Inno Setup 6\ISCC.exe"),
    (Join-Path $pf "Inno Setup 6\ISCC.exe"),
    (Join-Path $pf86 "Inno Setup 5\ISCC.exe"),
    (Join-Path $localApp "Programs\Inno Setup 6\ISCC.exe")
)

$ISCCPath = $null
foreach ($candidate in $ISCCCandidates) {
    if ([string]::IsNullOrEmpty($candidate)) { continue }
    if (Get-Command $candidate -ErrorAction SilentlyContinue) {
        $ISCCPath = (Get-Command $candidate).Source
        break
    } elseif (Test-Path $candidate) {
        $ISCCPath = $candidate
        break
    }
}

if ($ISCCPath) {
    Write-Host "  Found Inno Setup at: $ISCCPath" -ForegroundColor DarkGray
    Write-Host "  Compiling installer package..." -ForegroundColor Yellow
    
    $IssPath = Join-Path $ProjectRoot "installer.iss"
    & $ISCCPath $IssPath
    if ($LASTEXITCODE -ne 0) {
        throw "Inno Setup compiler failed with exit code $LASTEXITCODE."
    }

    $InstallerExe = Join-Path $ProjectRoot "dist\installer\ZENITH-Setup-v$($env:ZENITH_VERSION).exe"
    if (-not (Test-Path $InstallerExe)) {
        throw "Inno Setup completed without creating the expected installer: $InstallerExe"
    }
    $InstallerSize = [math]::Round(((Get-Item $InstallerExe).Length / 1MB), 1)
    Write-Host ""
    Write-Host "========================================================" -ForegroundColor Green
    Write-Host "  INSTALLER SUCCESSFULLY CREATED!" -ForegroundColor Green
    Write-Host "  File: $InstallerExe" -ForegroundColor Green
    Write-Host "  Size: $InstallerSize MB" -ForegroundColor Green
    Write-Host "========================================================" -ForegroundColor Green
} else {
    Write-Host "  Inno Setup Compiler (ISCC.exe) not found on this machine." -ForegroundColor Yellow
    Write-Host "  To build a standalone .exe installer wizard:" -ForegroundColor Gray
    Write-Host "    1. Download Inno Setup from: https://jrsoftware.org/isdl.php" -ForegroundColor Gray
    Write-Host "    2. Run ISCC.exe on installer.iss" -ForegroundColor Gray
    Write-Host ""
    Write-Host "  Note: Portable standalone folder is ready at: dist\ZENITH\ZENITH.exe" -ForegroundColor Green
}

Write-Host ""
Write-Host "Done." -ForegroundColor Cyan
