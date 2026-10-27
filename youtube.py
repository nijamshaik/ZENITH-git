"""
ZENITH AI — YouTube Search & Browser Launcher
Opens YouTube queries using the system's default browser or detected Chrome browser.
"""

import urllib.parse
import webbrowser
import logging

logger = logging.getLogger("zenith.youtube")


def open_youtube_search(text_to_search: str):
    """Open YouTube search query in the user's default browser."""
    if not text_to_search:
        return
    query = urllib.parse.quote(text_to_search.strip())
    url = f"https://www.youtube.com/results?search_query={query}"
    try:
        webbrowser.open_new_tab(url)
    except Exception as e:
        logger.error(f"Failed to open browser for YouTube: {e}")


def youtube(textToSearch: str):
    """Legacy alias for backward compatibility."""
    open_youtube_search(textToSearch)


if __name__ == "__main__":
    youtube("JARVIS AI")
