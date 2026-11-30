"""
ZENITH AI — System Module
Handles OS-level operations safely without arbitrary shell injection:
open apps, shutdown, restart, lock, sleep, volume, brightness, timers,
process termination, battery, weather, and system info.
"""

import logging
import os
import platform
import shlex
import subprocess
import sys
import threading

from security.auth import contains_shell_metacharacters

logger = logging.getLogger("zenith.modules.system")


def _launch_command_safely(cmd: str) -> None:
    """
    Launch a resolved Windows app command without arbitrary shell chaining.
    Supports URI schemes (e.g. 'start ms-settings:') and executable names.
    """
    if contains_shell_metacharacters(cmd):
        raise ValueError("Unsafe characters rejected in launch command.")

    stripped = cmd.strip()
    if stripped.lower().startswith('start "" '):
        target = stripped[9:].strip().strip('"')
        if sys.platform == "win32":
            os.startfile(target)
        else:
            subprocess.Popen([target])
        return

    if stripped.lower().startswith("start "):
        target = stripped[6:].strip().strip('"')
        if sys.platform == "win32":
            os.startfile(target)
        else:
            subprocess.Popen([target])
        return

    parts = shlex.split(stripped, posix=(sys.platform != "win32"))
    subprocess.Popen(parts, shell=False)


def open_app(app_name: str) -> str:
    """Open a desktop application by name using app_resolver."""
    if not app_name or not str(app_name).strip():
        return "Please tell me which application to open."

    if contains_shell_metacharacters(app_name):
        logger.warning(f"Rejected unsafe app name: {app_name}")
        return "Rejected unsafe characters in application name."

    app_lower = str(app_name).lower().strip()

    from core.app_resolver import get_app_suggestions, resolve_app

    resolved = resolve_app(app_lower)
    if resolved:
        try:
            _launch_command_safely(resolved["command"])
            logger.info(f"Opened app: {resolved['name']} ({resolved['command']})")
            return f"Opening {resolved['name']}"
        except Exception as e:
            logger.error(f"Failed to open {resolved['name']}: {e}")
            return f"Failed to open {resolved['name']}: {e}"

    # Allow-listed safe fallback only for simple single-token executable/app names
    if sys.platform == "win32" and app_lower.replace("-", "").replace("_", "").replace(".", "").isalnum():
        try:
            os.startfile(app_lower)
            logger.info(f"Attempted to open app via startfile: {app_name}")
            return f"Attempting to open {app_name}"
        except Exception:
            pass

    suggestions = get_app_suggestions(app_lower)
    if suggestions:
        suggestion_text = ", ".join(suggestions)
        return f"I couldn't find '{app_name}'. Did you mean: {suggestion_text}?"
    return f"I couldn't find an application called '{app_name}'"


def shutdown_system() -> str:
    """Shutdown the system."""
    if sys.platform == "win32":
        subprocess.run(["shutdown", "/s", "/t", "5"], check=False)
    else:
        return "Shutdown command is only configured for Windows."
    return "Shutting down system in 5 seconds"


def restart_system() -> str:
    """Restart the system."""
    if sys.platform == "win32":
        subprocess.run(["shutdown", "/r", "/t", "5"], check=False)
    else:
        return "Restart command is only configured for Windows."
    return "Restarting system in 5 seconds"


def lock_system() -> str:
    """Lock the workstation."""
    if sys.platform == "win32":
        subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"], check=False)
    else:
        return "Lock workstation is only supported on Windows."
    return "System locked"


def sleep_system() -> str:
    """Put system to sleep."""
    if sys.platform == "win32":
        subprocess.run(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"], check=False)
    else:
        return "Sleep command is only supported on Windows."
    return "System going to sleep"


def system_control(action: str, target: str = "") -> str:
    """Execute a system control action."""
    if not action:
        return "Please specify what system action to perform."

    act = action.lower().strip()
    if act == "kill_process":
        return kill_process(target)
    if act == "volume":
        return volume_control(target or "volume_up")
    if act == "brightness":
        return set_brightness(target or "50")

    actions = {
        "shutdown": shutdown_system,
        "restart": restart_system,
        "lock": lock_system,
        "sleep": sleep_system,
    }
    func = actions.get(act)
    if func:
        return func()
    return f"Unknown system action: {action}. Available: shutdown, restart, lock, sleep."


def volume_control(action: str) -> str:
    """Control system volume."""
    if not action:
        return "Please specify: volume up, volume down, or mute."

    try:
        import pyautogui
        actions = {
            "volume_up": ("volumeup", "Volume increased"),
            "volume_down": ("volumedown", "Volume decreased"),
            "mute": ("volumemute", "Volume muted"),
        }
        key, msg = actions.get(action, (None, None))
        if key:
            pyautogui.press(key)
            return msg
        return f"Unknown volume action: {action}"
    except ImportError:
        logger.warning("pyautogui not installed for volume control")
        return "Volume control requires pyautogui to be installed."


def set_brightness(level) -> str:
    """Adjust screen brightness (0-100) on Windows via WMI."""
    try:
        pct = max(0, min(100, int(str(level).replace("%", "").strip())))
    except (ValueError, TypeError):
        return "Please specify a brightness percentage between 0 and 100."

    if sys.platform != "win32":
        return "Screen brightness control is only supported on Windows."

    ps_cmd = (
        f"(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods)"
        f".WmiSetBrightness(1, {pct})"
    )
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if res.returncode == 0:
            return f"Brightness set to {pct} percent."
        return "Brightness control is not supported on this display."
    except Exception as e:
        logger.error(f"Brightness error: {e}")
        return f"Failed to adjust brightness: {e}"


def set_timer(seconds, label: str = "Timer") -> str:
    """Schedule a non-blocking countdown timer that notifies via speech."""
    try:
        dur = float(seconds)
    except (ValueError, TypeError):
        return "Please specify a valid timer duration in seconds."

    if dur <= 0 or dur > 86400:
        return "Timer duration must be between 1 second and 24 hours."

    def _on_timer():
        try:
            from core.speech import speak
            speak(f"Time is up! Your {label} has finished.")
        except Exception as exc:
            logger.error(f"Timer notification failed: {exc}")

    timer = threading.Timer(dur, _on_timer)
    timer.daemon = True
    timer.start()
    mins = int(dur // 60)
    secs = int(dur % 60)
    pretty = f"{mins} minute(s) and {secs} second(s)" if mins else f"{secs} second(s)"
    return f"Timer set for {pretty}."


def get_battery_status() -> str:
    """Get battery percentage."""
    try:
        import psutil
        battery = psutil.sensors_battery()
        if battery:
            status = "plugged in" if battery.power_plugged else "on battery"
            return f"Battery is at {battery.percent}% ({status})"
        return "No battery detected — you might be on a desktop PC."
    except ImportError:
        return "Battery check requires psutil to be installed."


def get_system_info() -> str:
    """Get basic system information."""
    info = platform.uname()
    try:
        import psutil
        cpu = psutil.cpu_percent(interval=0.1)
        mem = psutil.virtual_memory().percent
        return (
            f"System: {info.system} {info.release} ({info.machine}), "
            f"CPU usage: {cpu}%, Memory usage: {mem}%."
        )
    except ImportError:
        return (
            f"System: {info.system} {info.release}, "
            f"Machine: {info.machine}, "
            f"Processor: {info.processor}"
        )


def check_internet() -> str:
    """Check internet connectivity."""
    try:
        import requests
        requests.get("https://google.com", timeout=5)
        return "Internet connection is active."
    except Exception:
        return "Internet connection is not available."


def get_info(query: str) -> str:
    """Get system/general info based on query."""
    import datetime

    if not query:
        return "What information would you like?"

    query_lower = query.lower()

    if query_lower == "time":
        return f"The time is {datetime.datetime.now().strftime('%I:%M %p')}"
    elif query_lower == "date":
        return f"Today is {datetime.datetime.now().strftime('%B %d, %Y')}"
    elif query_lower == "battery":
        return get_battery_status()
    elif query_lower == "system_info":
        return get_system_info()
    elif query_lower == "internet":
        return check_internet()
    elif query_lower == "joke":
        try:
            import pyjokes
            return pyjokes.get_joke()
        except ImportError:
            return "Why did the programmer quit? Because they didn't get arrays!"
    else:
        return f"I don't have info about '{query}'."


def get_weather(city: str = None) -> str:
    """Get weather for a city."""
    try:
        import requests
        from config import USER_CITY
        city = city or USER_CITY
        response = requests.get(f"https://wttr.in/{city}?format=3", timeout=10)
        return response.text.strip()
    except Exception as e:
        logger.error(f"Weather error: {e}")
        return "Unable to fetch weather information right now."


def kill_process(process_name: str) -> str:
    """Kill a process by name with input validation."""
    if not process_name or not str(process_name).strip():
        return "Which process should I terminate?"

    if contains_shell_metacharacters(process_name):
        return "Rejected unsafe characters in process name."

    proc_map = {
        "chrome": "chrome.exe",
        "browser": "chrome.exe",
        "code": "Code.exe",
        "vs code": "Code.exe",
        "notepad": "notepad.exe",
        "whatsapp": "WhatsApp.exe",
        "spotify": "Spotify.exe",
    }

    target = proc_map.get(process_name.lower().strip(), process_name.strip())
    if not target.endswith(".exe") and platform.system() == "Windows":
        target += ".exe"

    # Protect critical Windows system processes
    if target.lower() in {"csrss.exe", "wininit.exe", "winlogon.exe", "lsass.exe", "services.exe", "smss.exe", "explorer.exe"}:
        return f"Refusing to terminate protected system process '{target}'."

    try:
        res = subprocess.run(["taskkill", "/F", "/IM", target], capture_output=True, text=True)
        if res.returncode == 0:
            logger.info(f"Terminated process: {target}")
            return f"Terminated {process_name}"
        return f"Could not terminate {process_name}: {(res.stderr or res.stdout).strip() or 'process not running'}"
    except Exception as e:
        return f"Failed to terminate {process_name}: {e}"


def advanced_ui_control(app_name: str, action: str, target_element: str = "") -> str:
    """UI element interaction using pywinauto."""
    try:
        from pywinauto import Application
        import pygetwindow as gw

        wins = gw.getWindowsWithTitle(app_name)
        if not wins:
            return f"Could not find window for {app_name}"

        app = Application(backend="uia").connect(title_re=f".*{app_name}.*", timeout=5)
        main_win = app.window(title_re=f".*{app_name}.*")

        if action == "click":
            main_win.child_window(title_re=f".*{target_element}.*").click_input()
            return f"Clicked {target_element} in {app_name}"
        elif action == "type":
            main_win.type_keys(target_element, with_spaces=True)
            return f"Typed into {app_name}"

        return "Unknown advanced UI action"
    except Exception as e:
        logger.error(f"Advanced UI error: {e}")
        return f"Advanced UI control failed: {e}"


# Module capabilities for auto-registration
CAPABILITIES = {
    "open_app": {
        "handler": lambda entities: open_app(entities.get("app", "")),
        "description": "Open a desktop application",
        "dangerous": False,
    },
    "advanced_ui": {
        "handler": lambda entities: advanced_ui_control(
            app_name=entities.get("app", ""),
            action=entities.get("action", ""),
            target_element=entities.get("target", ""),
        ),
        "description": "UI element interaction",
        "dangerous": True,
    },
    "system_control": {
        "handler": lambda entities: system_control(
            entities.get("action", ""),
            target=entities.get("target", ""),
        ),
        "description": "System control (shutdown, restart, lock, sleep)",
        "dangerous": True,
    },
    "kill_process": {
        "handler": lambda entities: kill_process(
            entities.get("target", entities.get("app", ""))
        ),
        "description": "Terminate a running application process",
        "dangerous": True,
    },
    "volume_control": {
        "handler": lambda entities: volume_control(entities.get("action", "")),
        "description": "Control system volume",
        "dangerous": False,
    },
    "brightness": {
        "handler": lambda entities: set_brightness(entities.get("level", entities.get("target", "50"))),
        "description": "Adjust screen brightness",
        "dangerous": False,
    },
    "set_timer": {
        "handler": lambda entities: set_timer(
            entities.get("seconds", 60),
            label=entities.get("target", "Timer"),
        ),
        "description": "Set a countdown timer",
        "dangerous": False,
    },
    "get_info": {
        "handler": lambda entities: get_info(entities.get("query", "")),
        "description": "Get system info, time, date, battery, jokes",
        "dangerous": False,
    },
    "weather": {
        "handler": lambda entities: get_weather(entities.get("city")),
        "description": "Get weather information",
        "dangerous": False,
    },
}
