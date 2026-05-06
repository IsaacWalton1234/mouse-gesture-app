#!/usr/bin/env bash
# Mouse Gesture Daemon — Quick Setup
# ===================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "========================================"
echo "  Mouse Gesture Daemon — Setup"
echo "========================================"

# 1. Install Python dependency
echo ""
echo "[1/3] Installing pynput..."
pip3 install pynput --break-system-packages -q
echo "      ✓ pynput installed"

# 2. Optional: xdotool for key gestures
echo ""
echo "[2/3] Optional: xdotool (for key-press gestures)"
if command -v xdotool &>/dev/null; then
    echo "      ✓ xdotool already installed"
else
    read -p "      Install xdotool? (y/N): " yn
    if [[ "$yn" =~ ^[Yy]$ ]]; then
        sudo apt-get install -y xdotool
    else
        echo "      Skipped. Key gestures won't work without it."
    fi
fi

# 3. Create autostart entry (optional)
echo ""
echo "[3/3] Optional: autostart on login"
AUTOSTART_DIR="$HOME/.config/autostart"
DESKTOP_FILE="$AUTOSTART_DIR/mouse-gesture-daemon.desktop"
read -p "      Add to autostart? (y/N): " yn
if [[ "$yn" =~ ^[Yy]$ ]]; then
    mkdir -p "$AUTOSTART_DIR"
    cat > "$DESKTOP_FILE" <<EOF
[Desktop Entry]
Type=Application
Name=Mouse Gesture Daemon
Exec=python3 $SCRIPT_DIR/gesture_daemon.py
Hidden=false
NoDisplay=false
X-GNOME-Autostart-enabled=true
Comment=Background mouse gesture recognition
EOF
    echo "      ✓ Autostart entry created: $DESKTOP_FILE"
fi

echo ""
echo "========================================"
echo "  Setup complete!"
echo ""
echo "  Run the daemon:"
echo "    python3 $SCRIPT_DIR/gesture_daemon.py"
echo ""
echo "  Train custom gestures:"
echo "    python3 $SCRIPT_DIR/gesture_trainer.py"
echo ""
echo "  Edit gesture→action mappings:"
echo "    $SCRIPT_DIR/gestures.json"
echo "========================================"