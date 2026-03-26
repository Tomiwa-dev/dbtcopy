import shutil
import subprocess
import sys


def detect_clipboard_tool():
    """Detect the available clipboard tool for the current platform.

    Returns a list of command args to pipe text into, or None if no tool found.
    """
    tools = [
        ("pbcopy", ["pbcopy"]),
        ("xclip", ["xclip", "-selection", "clipboard"]),
        ("wl-copy", ["wl-copy"]),
        ("clip.exe", ["clip.exe"]),
    ]
    for name, cmd in tools:
        if shutil.which(name):
            return cmd
    return None


def copy_to_clipboard(text):
    """Copy text to the system clipboard.

    Returns True if copied successfully, False if no clipboard tool was found
    (in which case the text is printed to stdout as a fallback).
    """
    cmd = detect_clipboard_tool()
    if cmd is None:
        print(
            "Warning: no clipboard tool found. Printing SQL to stdout instead.",
            file=sys.stderr,
        )
        print(text)
        return False

    subprocess.run(cmd, input=text.encode(), check=True)
    return True
