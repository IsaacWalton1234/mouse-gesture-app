#!/usr/bin/env python3
"""
Mouse Gesture Daemon
====================
Hold RIGHT mouse button and draw a shape to trigger an action.
Uses the $1 Unistroke Recognizer algorithm for gesture matching.
Templates are loaded from custom_templates.json (recorded via gesture_trainer.py).
"""

import json
import math
import subprocess
import sys
import threading
import time
from pathlib import Path

from pynput import mouse
import pystray
from PIL import Image, ImageDraw

# ── Paths ─────────────────────────────────────────────────────────────────────

CONFIG_PATH    = Path(__file__).parent / "gestures.json"
TEMPLATES_PATH = Path(__file__).parent / "custom_templates.json"

# ── $1 Unistroke Recognizer ───────────────────────────────────────────────────

NUM_POINTS      = 64
SQUARE_SIZE     = 250.0
ORIGIN          = (0.0, 0.0)
DIAGONAL        = math.sqrt(SQUARE_SIZE ** 2 + SQUARE_SIZE ** 2)
HALF_DIAGONAL   = DIAGONAL / 2
ANGLE_RANGE     = math.radians(45)
ANGLE_PRECISION = math.radians(2)
PHI             = 0.5 * (-1.0 + math.sqrt(5.0))


def _resample(points, n):
    interval = _path_length(points) / (n - 1)
    dist = 0.0
    new_points = [points[0]]
    i = 1
    while i < len(points):
        d = _distance(points[i - 1], points[i])
        if dist + d >= interval:
            qx = points[i-1][0] + ((interval - dist) / d) * (points[i][0] - points[i-1][0])
            qy = points[i-1][1] + ((interval - dist) / d) * (points[i][1] - points[i-1][1])
            new_points.append((qx, qy))
            points.insert(i, (qx, qy))
            dist = 0.0
        else:
            dist += d
        i += 1
    if len(new_points) == n - 1:
        new_points.append(points[-1])
    return new_points


def _indicate_angle(points):
    c = _centroid(points)
    return math.atan2(c[1] - points[0][1], c[0] - points[0][0])


def _rotate_by(points, radians):
    c = _centroid(points)
    cos_r, sin_r = math.cos(radians), math.sin(radians)
    return [
        (
            (p[0] - c[0]) * cos_r - (p[1] - c[1]) * sin_r + c[0],
            (p[0] - c[0]) * sin_r + (p[1] - c[1]) * cos_r + c[1],
        )
        for p in points
    ]


def _scale_to_square(points, size):
    bbox = _bounding_box(points)
    w, h = bbox[2], bbox[3]
    return [
        (
            p[0] * (size / w) if w != 0 else p[0],
            p[1] * (size / h) if h != 0 else p[1],
        )
        for p in points
    ]


def _translate_to(points, origin):
    c = _centroid(points)
    return [(p[0] + origin[0] - c[0], p[1] + origin[1] - c[1]) for p in points]


def _path_distance(a, b):
    return sum(_distance(a[i], b[i]) for i in range(len(a))) / len(a)


def _path_length(points):
    return sum(_distance(points[i - 1], points[i]) for i in range(1, len(points)))


def _bounding_box(points):
    min_x = min(p[0] for p in points)
    min_y = min(p[1] for p in points)
    max_x = max(p[0] for p in points)
    max_y = max(p[1] for p in points)
    return (min_x, min_y, max_x - min_x, max_y - min_y)


def _centroid(points):
    return (
        sum(p[0] for p in points) / len(points),
        sum(p[1] for p in points) / len(points),
    )


def _distance(a, b):
    return math.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2)


def _distance_at_angle(points, template, radians):
    return _path_distance(_rotate_by(points, radians), template)


def _distance_at_best_angle(points, template, a, b, threshold):
    x1 = PHI * a + (1.0 - PHI) * b
    f1 = _distance_at_angle(points, template, x1)
    x2 = (1.0 - PHI) * a + PHI * b
    f2 = _distance_at_angle(points, template, x2)
    while abs(b - a) > threshold:
        if f1 < f2:
            b = x2
            x2, f2 = x1, f1
            x1 = PHI * a + (1.0 - PHI) * b
            f1 = _distance_at_angle(points, template, x1)
        else:
            a = x1
            x1, f1 = x2, f2
            x2 = (1.0 - PHI) * a + PHI * b
            f2 = _distance_at_angle(points, template, x2)
    return min(f1, f2)


def _normalize(points):
    pts = _resample(points, NUM_POINTS)
    radians = _indicate_angle(pts)
    pts = _rotate_by(pts, -radians)
    pts = _scale_to_square(pts, SQUARE_SIZE)
    pts = _translate_to(pts, ORIGIN)
    return pts


def recognize(points, templates):
    if len(points) < 10:
        return None, 0.0

    pts = _normalize(points)
    best_score = float("inf")
    best_name  = None

    for name, tmpl in templates.items():
        d = _distance_at_best_angle(pts, tmpl, -ANGLE_RANGE, ANGLE_RANGE, ANGLE_PRECISION)
        if d < best_score:
            best_score = d
            best_name  = name

    score = 1.0 - best_score / HALF_DIAGONAL
    return best_name, score


# ── Template loader ───────────────────────────────────────────────────────────

def load_templates():
    if not TEMPLATES_PATH.exists():
        print("[Templates] No custom_templates.json found.")
        print("[Templates] Run gesture_trainer.py to record your gestures first.")
        return {}
    with open(TEMPLATES_PATH) as f:
        raw = json.load(f)
    templates = {k: [tuple(p) for p in v] for k, v in raw.items()}
    print(f"[Templates] Loaded {len(templates)} template(s): {', '.join(templates)}")
    return templates


# ── Config loader ─────────────────────────────────────────────────────────────

DEFAULT_CONFIG = {
    "threshold": 0.60,
    "trigger_button": "right",
    "gestures": {}
}


def load_config():
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH) as f:
            cfg = json.load(f)
        print(f"[Config] Loaded from {CONFIG_PATH}")
    else:
        cfg = DEFAULT_CONFIG
        with open(CONFIG_PATH, "w") as f:
            json.dump(cfg, f, indent=2)
        print(f"[Config] Created default config at {CONFIG_PATH}")
    return cfg


# ── Action runner ─────────────────────────────────────────────────────────────

def run_action(gesture_name, action_cfg):
    action = action_cfg.get("action", "notify")
    print(f"[Action] Gesture '{gesture_name}' -> {action}")

    if action == "launch":
        cmd = action_cfg.get("command", [])
        if cmd:
            try:
                subprocess.Popen(cmd)
                print(f"[Launch] {' '.join(cmd)}")
            except FileNotFoundError:
                print(f"[Launch] Command not found: {cmd[0]}")

    elif action == "notify":
        msg = action_cfg.get("message", gesture_name)
        try:
            subprocess.Popen(["notify-send", "Mouse Gesture", msg])
        except FileNotFoundError:
            print(f"[Notify] {msg}")

    elif action == "key":
        key = action_cfg.get("key", "")
        try:
            subprocess.Popen(["xdotool", "key", key])
        except FileNotFoundError:
            print(f"[Key] xdotool not found; cannot send key '{key}'")

    elif action == "script":
        script = action_cfg.get("script", "")
        if script:
            subprocess.Popen(f'{script}', shell=True)

    else:
        print(f"[Action] Unknown action type: {action}")


# ── Tray icon ─────────────────────────────────────────────────────────────────

def make_icon(enabled):
    """Draw a simple mouse icon. Green = enabled, grey = disabled."""
    img  = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    color = (50, 200, 50) if enabled else (150, 150, 150)
    # Mouse body
    draw.ellipse([12, 4, 52, 58], outline=color, width=4)
    # Scroll wheel divider
    draw.line([32, 4, 32, 30], fill=color, width=3)
    # Scroll wheel
    draw.ellipse([26, 14, 38, 26], fill=color)
    return img


# ── Gesture listener ──────────────────────────────────────────────────────────

class GestureListener:
    def __init__(self, config, templates):
        self.config    = config
        self.templates = templates
        self.enabled   = True
        self.recording = False
        self.points    = []
        self._lock     = threading.Lock()
        self.tray      = None

        btn_name = config.get("trigger_button", "right").lower()
        self.trigger = {
            "right":  mouse.Button.right,
            "middle": mouse.Button.middle,
            "left":   mouse.Button.left,
        }.get(btn_name, mouse.Button.right)

    def on_click(self, x, y, button, pressed):
        if not self.enabled or button != self.trigger:
            return
        if pressed:
            with self._lock:
                self.recording = True
                self.points    = [(float(x), float(y))]
            print("[Gesture] Recording started...")
        else:
            with self._lock:
                self.recording = False
                pts = list(self.points)
            print(f"[Gesture] Recording stopped ({len(pts)} points)")
            self._process(pts)

    def on_move(self, x, y):
        if self.enabled and self.recording:
            with self._lock:
                self.points.append((float(x), float(y)))

    def _process(self, points):
        if not self.templates:
            print("[Recognize] No templates loaded -- run gesture_trainer.py first")
            return

        threshold = self.config.get("threshold", 0.60)
        gestures  = self.config.get("gestures", {})
        available = {k: v for k, v in self.templates.items() if k in gestures}

        if not available:
            print("[Recognize] No templates match any gesture in gestures.json")
            return

        name, score = recognize(points, available)
        print(f"[Recognize] best='{name}' score={score:.3f} threshold={threshold}")

        if name and score >= threshold:
            print(f"[Match] '{name}' (score {score:.2f})")
            run_action(name, gestures[name])
        else:
            print(f"[Match] No match (best was '{name}' at {score:.2f})")

    def _toggle(self, icon, item):
        self.enabled = not self.enabled
        icon.icon  = make_icon(self.enabled)
        icon.title = "Mouse Gestures [ON]" if self.enabled else "Mouse Gestures [OFF]"
        print(f"[Tray] Gestures {'enabled' if self.enabled else 'disabled'}")

    def _quit(self, icon, item):
        print("[Tray] Quitting...")
        icon.stop()
        sys.exit(0)

    def start(self):
        print("=" * 50)
        print("  Mouse Gesture Daemon running")
        print(f"  Trigger: hold [{self.config.get('trigger_button', 'right')}] button")
        gestures = self.config.get("gestures", {})
        if gestures:
            print("  Gestures:")
            for g, act in gestures.items():
                loaded = "ok" if g in self.templates else "NO TEMPLATE RECORDED"
                print(f"    '{g}'  ->  {act.get('action', '?')}  [{loaded}]")
        else:
            print("  No gestures configured in gestures.json")
        print("  Right-click the tray icon to toggle or quit")
        print("=" * 50)

        # Start mouse listener in background thread
        listener = mouse.Listener(on_click=self.on_click, on_move=self.on_move)
        listener.start()

        # Build tray menu
        menu = pystray.Menu(
            pystray.MenuItem("Toggle On/Off", self._toggle),
            pystray.MenuItem("Quit", self._quit),
        )
        self.tray = pystray.Icon(
            "MouseGestures",
            make_icon(True),
            "Mouse Gestures [ON]",
            menu,
        )
        self.tray.run()  # Blocks here — tray owns the main thread


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    cfg       = load_config()
    templates = load_templates()
    GestureListener(cfg, templates).start()