#!/usr/bin/env python3
import subprocess
import shutil
import sys
import os
import re
import time
from datetime import datetime

# Regex patterns matching actual Claude Code permission prompts
PERMISSION_PATTERNS = [
    r"allow\s+\w+\s+tool",       # "Allow Bash tool", "Allow Read tool", etc.
    r"\(y/n\)",                   # The (y/n) prompt indicator
    r"do you want to proceed",
    r"do you want to allow",      # "Do you want to allow Claude to fetch this content?"
]

POLL_INTERVAL = 5  # seconds


def check_wezterm():
    """Ensure we're running inside WezTerm."""
    if os.environ.get("TERM_PROGRAM") != "WezTerm":
        print("Error: This script only works inside WezTerm.")
        print(f"Detected terminal: {os.environ.get('TERM_PROGRAM', 'unknown')}")
        sys.exit(1)
    if not shutil.which("wezterm"):
        print("Error: 'wezterm' CLI not found on PATH.")
        sys.exit(1)


def get_all_panes():
    """Get all WezTerm pane IDs using the CLI."""
    result = subprocess.run(
        ["wezterm", "cli", "list", "--format", "json"],
        capture_output=True, text=True, timeout=10
    )
    if result.returncode != 0:
        return []
    import json
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        return []


def read_pane(pane_id):
    """Read the last 10 lines of a WezTerm pane."""
    result = subprocess.run(
        ["wezterm", "cli", "get-text", "--pane-id", str(pane_id), "--start-line", "-10"],
        capture_output=True, text=True, timeout=10
    )
    if result.returncode != 0:
        return ""
    return result.stdout


def send_enter_to_pane(pane_id, tab_id):
    """Send Enter key to a WezTerm pane via macOS keyboard event."""
    # Save current frontmost app, activate the right tab/pane, send keystroke, restore focus
    script = f'''
    tell application "System Events"
        set frontApp to name of first application process whose frontmost is true
    end tell

    tell application "wezterm" to activate

    do shell script "wezterm cli activate-pane --pane-id {pane_id}"

    delay 0.3

    tell application "System Events"
        tell process "wezterm-gui"
            keystroke return
        end tell
    end tell

    delay 0.2

    if frontApp is not "wezterm-gui" then
        tell application frontApp to activate
    end if
    '''
    subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=10)


def main():
    check_wezterm()

    own_pane = os.environ.get("WEZTERM_PANE")
    if own_pane is not None:
        own_pane = int(own_pane)

    print("Watching all WezTerm panes for Claude permission dialogs...")
    print(f"Polling every {POLL_INTERVAL}s. Press Ctrl+C to stop.")
    if own_pane is not None:
        print(f"My pane ID: {own_pane} (will skip)")
    print()

    while True:
        now = datetime.now().strftime("%H:%M:%S")

        try:
            panes = get_all_panes()
            # Skip our own pane
            panes = [p for p in panes if p.get("pane_id") != own_pane]
            print(f"[{now}] Scanning {len(panes)} pane(s)...")

            approved_any = False
            for pane in panes:
                pane_id = pane["pane_id"]
                title = pane.get("title", "")
                content = read_pane(pane_id)
                text = content.lower()

                matched = [p for p in PERMISSION_PATTERNS if re.search(p, text)]
                if matched:
                    print(f"[{now}] Pane {pane_id} ({title}) matched: {matched}")
                    send_enter_to_pane(pane_id, pane.get("tab_id", 0))
                    print(f"[{now}] Approved!")
                    approved_any = True

            if approved_any:
                time.sleep(3)  # Cooldown
            else:
                time.sleep(POLL_INTERVAL)

        except KeyboardInterrupt:
            print("\nStopped.")
            break
        except Exception as e:
            print(f"[{now}] Error: {e}. Retrying in 10s...")
            time.sleep(10)


if __name__ == "__main__":
    main()
