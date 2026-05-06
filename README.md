# 🖱️ Mouse Gesture Daemon

A lightweight Linux background app that recognises mouse gestures and triggers actions.
Hold the **right mouse button**, draw a shape, and release — that's it.

---

## Files

| File | Purpose |
|------|---------|
| `gesture_daemon.py` | The main background daemon |
| `gesture_trainer.py` | Interactive tool to record your own gestures |
| `gestures.json` | Your gesture → action configuration |
| `setup.sh` | One-time setup script |

---

## Quick Start

```bash
# 1. Install dependency
pip3 install pynput --break-system-packages

# 2. Run the daemon
python3 gesture_daemon.py
```

Then hold **right-click** and draw one of the built-in gestures.

---

## Built-in Gestures

| Shape | Name | Default action |
|-------|------|---------------|
| D shape | `d` | Open terminal (`xterm`) |
| ○ Circle | `circle` | Open Firefox |
| L shape | `l` | Open file manager |
| V shape | `v` | Show notification |
| ✓ Checkmark | `checkmark` | Ctrl+C (copy) |
| Z shape | `z` | Ctrl+Z (undo) |

---

## Configuring Actions (`gestures.json`)

### Launch an application
```json
"d": {
  "action": "launch",
  "command": ["gnome-terminal"]
}
```

### Send a keyboard shortcut (requires `xdotool`)
```json
"circle": {
  "action": "key",
  "key": "super"
}
```

### Show a notification
```json
"v": {
  "action": "notify",
  "message": "Hello from mouse gesture!"
}
```

### Run a shell script
```json
"l": {
  "action": "script",
  "script": "xdg-open $HOME"
}
```

### Tune sensitivity
```json
"threshold": 0.60
```
Lower (0.50) = more lenient. Higher (0.75) = stricter.

---

## Adding Your Own Gestures

1. Run the trainer:
   ```bash
   python3 gesture_trainer.py
   ```
2. Choose **[r] Record**, name it (e.g. `e`), draw it 3 times.
3. Add it to `gestures.json`:
   ```json
   "e": {
     "action": "launch",
     "command": ["code"]
   }
   ```

---

## Autostart on Login

Run `bash setup.sh` and choose **yes** when asked about autostart.
Or manually add the daemon to your desktop environment's startup applications.

---

## Tips

- Draw gestures **slowly and clearly** — speed doesn't matter, shape does.
- If gestures aren't matching, lower `threshold` in `gestures.json`.
- Use the trainer's **[t] Test** mode to check your confidence scores.
- The right-click context menu won't appear while the daemon is running (the right button is consumed for gestures). Change `trigger_button` to `"middle"` if you prefer.