#!/usr/bin/env python3
import subprocess
import json
import sys
import os
import re
import time
from datetime import datetime

PERMISSION_PATTERNS = [
    r"allow\s+\w+\s+tool",       # "Allow Bash tool", "Allow Read tool", etc.
    r"\(y/n\)",                   # The (y/n) prompt indicator
    r"do you want to proceed",
    r"do you want to allow",      # "Do you want to allow Claude to fetch this content?"
]

POLL_INTERVAL = 5  # seconds


# --- WezTerm backend ---

def wezterm_get_all_panes():
    result = subprocess.run(
        ["wezterm", "cli", "list", "--format", "json"],
        capture_output=True, text=True, timeout=10
    )
    if result.returncode != 0:
        return []
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        return []


def wezterm_read_pane(pane_id):
    result = subprocess.run(
        ["wezterm", "cli", "get-text", "--pane-id", str(pane_id), "--start-line", "-10"],
        capture_output=True, text=True, timeout=10
    )
    if result.returncode != 0:
        return ""
    return result.stdout


def wezterm_send_enter(pane_id):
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


def wezterm_get_own_pane():
    pane = os.environ.get("WEZTERM_PANE")
    return int(pane) if pane is not None else None


def wezterm_scan_and_approve(own_pane):
    panes = wezterm_get_all_panes()
    panes = [p for p in panes if p.get("pane_id") != own_pane]
    now = datetime.now().strftime("%H:%M:%S")
    print(f"[{now}] Scanning {len(panes)} pane(s)...")

    approved_any = False
    for pane in panes:
        pane_id = pane["pane_id"]
        title = pane.get("title", "")
        content = wezterm_read_pane(pane_id)
        text = content.lower()

        matched = [p for p in PERMISSION_PATTERNS if re.search(p, text)]
        if matched:
            print(f"[{now}] Pane {pane_id} ({title}) matched: {matched}")
            wezterm_send_enter(pane_id)
            print(f"[{now}] Approved!")
            approved_any = True
    return approved_any


# --- Terminal.app backend ---

def terminal_get_tab_layout():
    script = '''
    set output to ""
    tell application "Terminal"
        set wcount to count of windows
        repeat with i from 1 to wcount
            set wid to id of window i
            set tcount to count of tabs of window i
            set output to output & wid & "x" & tcount & "n"
        end repeat
    end tell
    return output
    '''
    result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=10)
    if result.returncode != 0:
        return []
    layout = []
    for pair in result.stdout.strip().split("n"):
        pair = pair.strip()
        if not pair or "x" not in pair:
            continue
        parts = pair.split("x")
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            win_id, tcount = int(parts[0]), int(parts[1])
            for tab in range(1, tcount + 1):
                layout.append((win_id, tab))
    return layout


def terminal_read_tab(win_id, tab_idx):
    script = f'''
    set output to ""
    tell application "Terminal"
        set c to contents of tab {tab_idx} of (first window whose id is {win_id})
        set clen to count of c
    end tell
    if clen > 300 then
        set output to text (clen - 299) thru clen of c
    else
        set output to c
    end if
    return output
    '''
    result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=10)
    if result.returncode != 0:
        return ""
    return result.stdout.strip()


def terminal_send_enter(win_id, tab_idx):
    script = f'''
    tell application "System Events"
        set frontApp to name of first application process whose frontmost is true
    end tell

    tell application "Terminal"
        set targetWin to first window whose id is {win_id}
        set selected tab of targetWin to tab {tab_idx} of targetWin
        set frontmost of targetWin to true
    end tell

    delay 0.3

    tell application "System Events"
        tell process "Terminal"
            keystroke return
        end tell
    end tell

    delay 0.2

    if frontApp is not "Terminal" then
        tell application frontApp to activate
    end if
    '''
    subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=10)


def terminal_get_own_window():
    own_tty = os.ttyname(0) if os.isatty(0) else None
    if not own_tty:
        return None
    own_tty_name = os.path.basename(own_tty)
    script = f'''
    tell application "Terminal"
        set wcount to count of windows
        repeat with i from 1 to wcount
            set tcount to count of tabs of window i
            repeat with j from 1 to tcount
                set t to tab j of window i
                set ttyName to tty of t
                if ttyName contains "{own_tty_name}" then
                    return id of window i
                end if
            end repeat
        end repeat
    end tell
    return ""
    '''
    result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=10)
    if result.returncode == 0 and result.stdout.strip().isdigit():
        return int(result.stdout.strip())
    return None


def terminal_scan_and_approve(own_win_id):
    layout = terminal_get_tab_layout()
    tabs = []
    for win_id, tab_idx in layout:
        if win_id == own_win_id:
            continue
        content = terminal_read_tab(win_id, tab_idx)
        tabs.append((win_id, tab_idx, content))

    now = datetime.now().strftime("%H:%M:%S")
    print(f"[{now}] Scanning {len(tabs)} tab(s)...")

    approved_any = False
    for win_id, tab_idx, content in tabs:
        text = content.lower()
        matched = [p for p in PERMISSION_PATTERNS if re.search(p, text)]
        if matched:
            print(f"[{now}] Window:{win_id} Tab:{tab_idx} matched: {matched}")
            terminal_send_enter(win_id, tab_idx)
            print(f"[{now}] Approved!")
            approved_any = True
    return approved_any


# --- Main ---

def is_app_running(app_name):
    """Check if a macOS app is running."""
    result = subprocess.run(
        ["pgrep", "-f", app_name],
        capture_output=True, text=True
    )
    return result.returncode == 0


def discover_backends():
    """Find all running terminal emulators we can monitor."""
    backends = []

    # WezTerm: check if wezterm CLI can talk to a running instance
    try:
        result = subprocess.run(
            ["wezterm", "cli", "list"], capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            own_pane = wezterm_get_own_pane()
            backends.append(("WezTerm", lambda: wezterm_scan_and_approve(own_pane)))
            if own_pane is not None:
                print(f"  WezTerm: monitoring (skipping own pane {own_pane})")
            else:
                print(f"  WezTerm: monitoring all panes")
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    # Terminal.app: check if it's running
    if is_app_running("Terminal.app"):
        own_win = terminal_get_own_window()
        backends.append(("Terminal.app", lambda: terminal_scan_and_approve(own_win)))
        if own_win is not None:
            print(f"  Terminal.app: monitoring (skipping own window {own_win})")
        else:
            print(f"  Terminal.app: monitoring all tabs")

    return backends


def main():
    print("Discovering running terminal emulators...")
    backends = discover_backends()

    if not backends:
        print("\nError: No supported terminal emulators found running.")
        print("Supported: WezTerm, Terminal.app")
        sys.exit(1)

    labels = ", ".join(name for name, _ in backends)
    print(f"\nWatching {labels} for Claude permission dialogs...")
    print(f"Polling every {POLL_INTERVAL}s. Press Ctrl+C to stop.\n")

    while True:
        try:
            approved = False
            for name, scan in backends:
                if scan():
                    approved = True
            time.sleep(3 if approved else POLL_INTERVAL)
        except KeyboardInterrupt:
            print("\nStopped.")
            break
        except Exception as e:
            now = datetime.now().strftime("%H:%M:%S")
            print(f"[{now}] Error: {e}. Retrying in 10s...")
            time.sleep(10)


if __name__ == "__main__":
    main()
