"""
ZENITH AI — Automation Module
Handles safe file operations, clipboard, window control, and GUI workflow automation.
"""

import logging
import os
import shutil

from modules.face_monitor_module import start_face_monitor, stop_face_monitor
from security.auth import validate_safe_path

logger = logging.getLogger("zenith.modules.automation")


def create_folder(folder_name: str) -> str:
    """Create a new folder at a validated path."""
    ok, resolved = validate_safe_path(folder_name)
    if not ok:
        return resolved
    try:
        os.makedirs(resolved, exist_ok=True)
        logger.info(f"Created folder: {resolved}")
        return f"Folder '{folder_name}' created successfully"
    except Exception as e:
        return f"Failed to create folder: {e}"


def create_file(filename: str) -> str:
    """Create a new empty file at a validated path."""
    ok, resolved = validate_safe_path(filename)
    if not ok:
        return resolved
    try:
        parent = os.path.dirname(resolved)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(resolved, "w", encoding="utf-8"):
            pass
        logger.info(f"Created file: {resolved}")
        return f"File '{filename}' created successfully"
    except Exception as e:
        return f"Failed to create file: {e}"


def delete_file(filename: str) -> str:
    """Delete a file or folder (guarded by path validation and executor confirmation)."""
    ok, resolved = validate_safe_path(filename)
    if not ok:
        return resolved
    try:
        if os.path.isfile(resolved):
            os.remove(resolved)
            logger.info(f"Deleted file: {resolved}")
            return f"File '{filename}' deleted"
        elif os.path.isdir(resolved):
            shutil.rmtree(resolved)
            logger.info(f"Deleted folder: {resolved}")
            return f"Folder '{filename}' deleted"
        else:
            return f"'{filename}' not found"
    except Exception as e:
        return f"Failed to delete: {e}"


def move_file(source: str, destination: str) -> str:
    """Move or rename a file/folder between validated paths."""
    ok_src, src_resolved = validate_safe_path(source)
    if not ok_src:
        return src_resolved
    ok_dst, dst_resolved = validate_safe_path(destination)
    if not ok_dst:
        return dst_resolved
    if not os.path.exists(src_resolved):
        return f"Source '{source}' not found"
    try:
        shutil.move(src_resolved, dst_resolved)
        logger.info(f"Moved {src_resolved} -> {dst_resolved}")
        return f"Moved '{source}' to '{destination}'"
    except Exception as e:
        return f"Failed to move file: {e}"


def copy_to_clipboard(text: str) -> str:
    """Copy text to clipboard."""
    if not text:
        return "Nothing to copy to clipboard."
    try:
        import pyperclip
        pyperclip.copy(str(text))
        return "Copied to clipboard."
    except ImportError:
        return "pyperclip not installed for clipboard operations."


def get_clipboard() -> str:
    """Get text from clipboard."""
    try:
        import pyperclip
        text = pyperclip.paste()
        if not text:
            return "Clipboard is empty."
        return f"Clipboard contains: {text[:200]}"
    except ImportError:
        return "pyperclip not installed for clipboard operations."


def clipboard_operation(action: str = "paste", text: str = "") -> str:
    """Route clipboard read/write requests."""
    act = (action or "paste").lower().strip()
    if act in ("copy", "set", "write"):
        return copy_to_clipboard(text)
    return get_clipboard()


def file_operation(action: str, filename: str = "", destination: str = "", **kwargs) -> str:
    """Route file operations."""
    act = (action or "").lower().strip()
    if act == "create_folder":
        return create_folder(filename)
    if act == "create_file":
        return create_file(filename)
    if act == "delete":
        return delete_file(filename)
    if act == "move":
        return move_file(filename, destination)
    return f"Unknown file operation: {action}"


def type_text(text: str) -> str:
    """Type text using keyboard simulation."""
    if not text:
        return "Nothing to type."
    try:
        import pyautogui
        pyautogui.write(text, interval=0.05)
        return f"Typed: {text[:20]}..."
    except Exception as e:
        return f"Typing failed: {e}"


def press_key(key: str) -> str:
    """Press a specific key or hotkey."""
    if not key:
        return "No key specified."
    try:
        import pyautogui
        if "+" in key:
            keys = [k.strip() for k in key.split("+")]
            pyautogui.hotkey(*keys)
        else:
            pyautogui.press(key)
        return f"Pressed: {key}"
    except Exception as e:
        return f"Key press failed: {e}"


def click_mouse(x: int = None, y: int = None) -> str:
    """Click mouse at current position or specified coordinates."""
    try:
        import pyautogui
        if x is not None and y is not None:
            pyautogui.click(x, y)
            return f"Clicked at {x}, {y}"
        pyautogui.click()
        return "Clicked at current position"
    except Exception as e:
        return f"Click failed: {e}"


def window_control(action: str, window_title: str = "") -> str:
    """Minimize, maximize, focus, or close windows."""
    act = (action or "").lower().strip()
    if act == "focus":
        return focus_window(window_title)
    try:
        import pygetwindow as gw
        if not window_title:
            win = gw.getActiveWindow()
        else:
            wins = gw.getWindowsWithTitle(window_title)
            win = wins[0] if wins else None

        if not win:
            return f"Window '{window_title}' not found."

        if act == "minimize":
            win.minimize()
        elif act == "maximize":
            win.maximize()
        elif act == "close":
            win.close()
        else:
            return f"Unknown window action: {action}"
        return f"Window {act} successful"
    except Exception as e:
        return f"Window control failed: {e}"


def wait(seconds: str) -> str:
    """Pause execution for a specified number of seconds (capped at 30s)."""
    try:
        import time
        s = max(0.0, min(30.0, float(seconds)))
        time.sleep(s)
        return f"Waited {s} seconds"
    except Exception:
        return "Invalid wait duration"


def focus_window(title: str) -> str:
    """Bring a window to the front."""
    try:
        import pygetwindow as gw
        wins = gw.getWindowsWithTitle(title)
        if wins:
            wins[0].activate()
            return f"Focused window: {title}"
        return f"Window '{title}' not found"
    except Exception as e:
        return f"Focus failed: {e}"


def gui_automation(action: str, value: str = "", **kwargs) -> str:
    """Route GUI automation tasks."""
    actions = {
        "type_text": type_text,
        "press_key": press_key,
        "click": lambda val: click_mouse(),
        "minimize": lambda val: window_control("minimize", val),
        "maximize": lambda val: window_control("maximize", val),
        "close": lambda val: window_control("close", val),
        "wait": wait,
        "focus": focus_window,
    }
    func = actions.get(action)
    if func:
        return func(value)
    return f"Unknown automation action: {action}"


# Module capabilities
CAPABILITIES = {
    "file_operation": {
        "handler": lambda entities: file_operation(
            action=entities.get("action", ""),
            filename=entities.get("filename", ""),
            destination=entities.get("destination", ""),
        ),
        "description": "File and folder operations",
        "dangerous": True,
    },
    "automation": {
        "handler": lambda entities: gui_automation(
            action=entities.get("type", entities.get("action", "")),
            value=entities.get("value", entities.get("text", "")),
        ),
        "description": "GUI and keyboard automation",
        "dangerous": True,
    },
    "clipboard": {
        "handler": lambda entities: clipboard_operation(
            action=entities.get("action", "paste"),
            text=entities.get("text", entities.get("body", "")),
        ),
        "description": "Read or write system clipboard",
        "dangerous": False,
    },
    "window_control": {
        "handler": lambda entities: window_control(
            action=entities.get("action", "minimize"),
            window_title=entities.get("target", entities.get("app", "")),
        ),
        "description": "Minimize, maximize, focus, or close windows",
        "dangerous": False,
    },
    "face_monitor": {
        "handler": lambda entities: (
            start_face_monitor()
            if entities.get("state", "start").lower() == "start"
            else stop_face_monitor()
        ),
        "description": "Continuous live face-recognition side-car monitor",
        "dangerous": False,
    },
}
