# Path: desktop.py
"""
Purpose:
    Entry point of the Windows desktop app (InvoiceManager.exe, built with PyInstaller).

What it does:
    InvoiceManager.exe               Opens the dashboard in its own window. Starts the server
                                     in the background first if it isn't running yet.
    InvoiceManager.exe --background  Runs only the server, with no window. The installer starts
                                     this when Windows starts, so the app opens instantly.

    The server listens on 127.0.0.1 only (this computer), on PORT. Before it starts, the
    database is created or upgraded with the bundled Alembic migrations. Logs go to
    %LOCALAPPDATA%\\Invoice Manager\\logs\\server.log.

Run from source (for testing): uv run python -m app.desktop [--background]
"""
from __future__ import annotations

import json
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from app.config import DATA_DIR, FROZEN

HOST = "127.0.0.1"
PORT = 18765
URL = f"http://{HOST}:{PORT}/"
APP_TITLE = "Invoice Manager"
LOG_DIR = DATA_DIR / "logs"
LOG_FILE = LOG_DIR / "server.log"
MAX_LOG_BYTES = 5 * 1024 * 1024
START_TIMEOUT_SECONDS = 90  # first start creates the database; antivirus scans can be slow


# ---------------------------------------------------------------- helpers


def message_box(text: str, error: bool = True) -> None:
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.user32.MessageBoxW(None, text, APP_TITLE, 0x10 if error else 0x40)
    else:
        print(text, file=sys.stderr)


def server_status() -> str:
    """'ours' when our server answers, 'other' when another program holds the port, else 'free'."""
    try:
        with urllib.request.urlopen(f"{URL}health", timeout=1.5) as resp:
            if json.load(resp).get("app") == "invoice-manager":
                return "ours"
    except Exception:
        pass
    with socket.socket() as sock:
        sock.settimeout(0.5)
        return "other" if sock.connect_ex((HOST, PORT)) == 0 else "free"


def find_edge() -> str | None:
    if sys.platform != "win32":
        return None
    import os
    import winreg

    key_path = r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe"
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(hive, key_path) as key:
                path = winreg.QueryValue(key, None)
                if path and Path(path).is_file():
                    return path
        except OSError:
            pass
    for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA")):
        if base and (candidate := Path(base) / "Microsoft" / "Edge" / "Application" / "msedge.exe").is_file():
            return str(candidate)
    return None


def open_window() -> None:
    """The dashboard in its own window (Edge app mode); the default browser if Edge is missing."""
    edge = find_edge()
    if edge:
        subprocess.Popen(
            [
                edge,
                f"--app={URL}",
                # Own profile: keeps the login and theme, and opens as a separate app window.
                f"--user-data-dir={DATA_DIR / 'window'}",
                "--no-first-run",
                "--no-default-browser-check",
                "--window-size=1366,860",
            ],
            close_fds=True,
        )
        return
    import webbrowser

    webbrowser.open(URL)


def start_background_server() -> None:
    args = [sys.executable, "--background"] if FROZEN else [sys.executable, "-m", "app.desktop", "--background"]
    flags = 0
    if sys.platform == "win32":
        flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
    subprocess.Popen(
        args,
        creationflags=flags,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        close_fds=True,
    )


def wait_for_server() -> bool:
    deadline = time.monotonic() + START_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if server_status() == "ours":
            return True
        time.sleep(0.5)
    return False


# ---------------------------------------------------------------- server


def log_to_file() -> None:
    """The packaged app has no console (stdout/stderr are None): send all output to the log."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    if LOG_FILE.exists() and LOG_FILE.stat().st_size > MAX_LOG_BYTES:
        LOG_FILE.replace(LOG_FILE.with_suffix(".log.1"))
    stream = open(LOG_FILE, "a", encoding="utf-8", buffering=1, errors="replace")  # noqa: SIM115
    sys.stdout = sys.stderr = stream


def run_server() -> int:
    log_to_file()
    print(f"\n==== {time.strftime('%Y-%m-%d %H:%M:%S')} starting on {URL} (data: {DATA_DIR})")

    # Imported here so their logging setup sees the log file as stdout.
    import uvicorn

    from app.db.migrate import upgrade_to_head
    from app.main import app

    try:
        upgrade_to_head()
    except Exception:
        import traceback

        traceback.print_exc()
        return 1

    uvicorn.run(app, host=HOST, port=PORT, log_config=None, access_log=False)
    return 0


# ---------------------------------------------------------------- entry point


def main(argv: list[str]) -> int:
    background = "--background" in argv
    status = server_status()

    if status == "other":
        if not background:
            message_box(
                f"{APP_TITLE} can't start: another program is using port {PORT}.\n\n"
                "Restart the computer and try again."
            )
        return 1

    if background:
        return 0 if status == "ours" else run_server()

    if status == "free":
        start_background_server()
        if not wait_for_server():
            message_box(f"{APP_TITLE} didn't start.\n\nDetails are in:\n{LOG_FILE}")
            return 1
    open_window()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
