# TODO

## Cursor / VS Code terminal support
- [ ] Investigate macOS Accessibility APIs to read Cursor's integrated terminal content
- [ ] Electron apps (Cursor/VS Code) expose xterm.js terminal via AX tree - need to traverse it
- [ ] Alternative: screen capture + OCR (heavy, last resort)
- [ ] Alternative: user runs Claude Code inside tmux within Cursor, then use `tmux capture-pane`

## General improvements
- [ ] Add `--interval` flag to customize poll frequency
- [ ] Add `--dry-run` flag that detects but doesn't approve (for testing)
- [ ] Add `--verbose` / `--quiet` flags
- [ ] iTerm2 backend (has AppleScript support similar to Terminal.app)
- [ ] Kitty backend (has `kitty @ get-text` remote control)
- [ ] Alacritty backend (no API - would need accessibility approach)

## auto_clicker.py
- [ ] Add `--interval` flag (currently hardcoded to 3s)
- [ ] Add `--count` flag to limit number of clicks
- [ ] Add `--position x,y` flag to click at a fixed position
