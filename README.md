# say-yes

Auto-approve Claude Code permission dialogs across terminal emulators on macOS.

When Claude Code asks "Do you want to proceed?" or similar permission prompts, this tool detects them and presses Enter automatically so you don't have to switch tabs.

## Scripts

### `say_yes.py` (universal)

Auto-detects running terminal emulators and monitors all of them. Run it from **any** terminal (WezTerm, Terminal.app, Cursor, etc.) and it will find and approve prompts in supported backends.

**Supported backends:**
- **WezTerm** - reads panes via `wezterm cli`, sends keystrokes via macOS System Events
- **Terminal.app** - reads tabs and sends keystrokes via AppleScript

### `say_yes_wezterm.py` (WezTerm-only)

Standalone version that only works inside WezTerm. Refuses to run in other terminals.

### `auto_clicker.py`

Clicks at the current mouse position every 3 seconds. Uses [`cliclick`](https://github.com/BlueM/cliclick).

## Setup

```bash
# Clone
git clone https://github.com/chintanckg/say-yes.git
cd say-yes

# Install cliclick (needed for auto_clicker.py)
brew install cliclick

# Make scripts executable
chmod +x say_yes.py say_yes_wezterm.py auto_clicker.py

# Symlink to ~/.local/bin (or anywhere on your PATH)
mkdir -p ~/.local/bin
ln -sf "$(pwd)/say_yes.py" ~/.local/bin/say-yes
ln -sf "$(pwd)/say_yes_wezterm.py" ~/.local/bin/say-yes-wez
ln -sf "$(pwd)/auto_clicker.py" ~/.local/bin/auto-clicker
```

Make sure `~/.local/bin` is in your PATH. Add to `~/.zshrc` if needed:
```bash
export PATH="$HOME/.local/bin:$PATH"
```

## Usage

```bash
# Universal - monitors all running supported terminals
say-yes

# WezTerm-only
say-yes-wez

# Auto-clicker
auto-clicker
```

Press `Ctrl+C` to stop any of them.

## How it works

1. Polls terminal panes/tabs every 5 seconds
2. Reads the last few lines of each pane looking for permission patterns
3. When a match is found, sends Enter (via macOS System Events keystroke) to approve
4. Skips its own pane/window to avoid infinite loops
5. Restores focus to whatever app was in front before

## Permission patterns detected

- `Allow <tool> tool` (e.g., "Allow Bash tool")
- `(y/n)` prompts
- `Do you want to proceed?`
- `Do you want to allow...?`

## Requirements

- macOS (uses AppleScript / System Events)
- Accessibility permissions for your terminal emulator (System Settings > Privacy & Security > Accessibility)
- Python 3
- `cliclick` (only for auto_clicker.py): `brew install cliclick`
