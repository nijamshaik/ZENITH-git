"""
ZENITH AI — Face Monitor Runner
Launches the background face monitoring daemon.
"""

import sys
from pathlib import Path

# Ensure project root is on sys.path
project_root = Path(__file__).resolve().parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from modules.face_monitor_module import start_face_monitor, stop_face_monitor

if __name__ == "__main__":
    print(start_face_monitor())
    try:
        input("Press ENTER to stop the monitor…\n")
    except (KeyboardInterrupt, EOFError):
        pass
    print(stop_face_monitor())
