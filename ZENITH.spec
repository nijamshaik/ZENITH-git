# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller specification file for ZENITH AI Assistant.
Produces a robust, standalone Windows application distribution in dist/ZENITH.
"""

import os
from PyInstaller.utils.hooks import collect_submodules

block_cipher = None
project_root = os.path.abspath(SPECPATH)

# Bundled read-only assets
datas = [
    (os.path.join(project_root, 'Face Recognition', 'haarcascade_frontalface_default.xml'), 'Face Recognition'),
    (os.path.join(project_root, '.env.example'), '.'),
    (os.path.join(project_root, 'assets'), 'assets'),
    (os.path.join(project_root, 'images'), 'images'),
]

# Explicit hidden imports for dynamic imports and C extensions
hiddenimports = [
    'cv2',
    'cv2.face',
    'pyttsx3',
    'pyttsx3.drivers',
    'pyttsx3.drivers.sapi5',
    'speech_recognition',
    'pyaudio',
    'win32com',
    'win32com.client',
    'win32gui',
    'win32con',
    'pywintypes',
    'pythoncom',
    'PIL',
    'PIL.Image',
    'PIL.ImageTk',
    'requests',
    'psutil',
    'pyjokes',
    'pywinauto',
    'pygetwindow',
    'pyautogui',
    'google.generativeai',
    'groq',
    'setup_wizard',
    'OCR',
    'youtube',
    'reset_face_data',
    'config',
    'core',
    'core.brain',
    'core.speech',
    'core.executor',
    'core.intent_classifier',
    'core.ai_router',
    'core.memory',
    'core.app_resolver',
    'core.agent',
    'core.task_runner',
    'security',
    'security.auth',
    'modules',
    'modules.browser',
    'modules.system_module',
    'modules.media_module',
    'modules.email_module',
    'modules.whatsapp_module',
    'modules.automation_module',
    'modules.face_monitor_module',
    'ai',
    'ai.llm_client',
]

# Collect submodules for core packages
for pkg in ['pyttsx3', 'speech_recognition', 'modules', 'core', 'ai']:
    try:
        hiddenimports.extend(collect_submodules(pkg))
    except Exception:
        pass

hiddenimports = list(sorted(set(hiddenimports)))

icon_path = os.path.join(project_root, 'assets', 'zenith.ico')
if not os.path.exists(icon_path):
    icon_path = None

a = Analysis(
    ['jarvis.py'],
    pathex=[project_root],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    excludes=[
        'unittest', 'torch', 'torchvision', 'torchaudio',
        'tensorflow', 'tensorboard', 'keras', 'scipy',
        'matplotlib', 'pandas', 'IPython', 'jupyter',
    ],
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='ZENITH',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=icon_path,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='ZENITH',
)
