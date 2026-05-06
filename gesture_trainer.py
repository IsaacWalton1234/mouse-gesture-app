#!/usr/bin/env python3
"""
Gesture Trainer
===============
Use this tool to record your own gesture shapes.
Run: python gesture_trainer.py

1. Record a gesture by name
2. Draw it 3 times to build a robust template
3. Add it to gestures.json to bind it to an action
"""

import json
import sys
import threading
from pathlib import Path

from pynput import mouse

sys.path.insert(0, str(Path(__file__).parent))
from gesture_daemon import _normalize, recognize

TEMPLATES_PATH = Path(__file__).parent / "custom_templates.json"


def load_templates():
    if TEMPLATES_PATH.exists():
        with open(TEMPLATES_PATH) as f:
            raw = json.load(f)
        return {k: [tuple(p) for p in v] for k, v in raw.items()}
    return {}


def save_templates(templates):
    with open(TEMPLATES_PATH, "w") as f:
        json.dump({k: list(v) for k, v in templates.items()}, f, indent=2)
    print(f"[Saved] {TEMPLATES_PATH}")


class Recorder:
    def __init__(self):
        self.recording = False
        self.points    = []
        self.done      = threading.Event()
        self._lock     = threading.Lock()

    def on_click(self, x, y, button, pressed):
        if button != mouse.Button.right:
            return
        if pressed:
            with self._lock:
                self.recording = True
                self.points    = [(float(x), float(y))]
        else:
            with self._lock:
                self.recording = False
            self.done.set()

    def on_move(self, x, y):
        if self.recording:
            with self._lock:
                self.points.append((float(x), float(y)))

    def record(self, prompt):
        self.done.clear()
        self.points = []
        print(f"\n  {prompt}")
        print("  Hold RIGHT mouse button, draw the shape, release to finish")
        with mouse.Listener(on_click=self.on_click, on_move=self.on_move) as listener:
            self.done.wait()
            listener.stop()
        pts = list(self.points)
        print(f"  Captured {len(pts)} points")
        return pts


def main():
    print("=" * 50)
    print("  Mouse Gesture Trainer")
    print("=" * 50)

    templates = load_templates()
    recorder  = Recorder()

    while True:
        print("\nOptions:")
        print("  [r] Record a new gesture")
        print("  [t] Test recognition")
        print("  [l] List saved gestures")
        print("  [d] Delete a gesture")
        print("  [q] Quit")
        choice = input("\n> ").strip().lower()

        if choice == "q":
            break

        elif choice == "l":
            if templates:
                print("  Saved gestures:", ", ".join(templates.keys()))
            else:
                print("  No gestures saved yet.")

        elif choice == "r":
            name = input("  Gesture name (e.g. 'c', 'arrow'): ").strip().lower()
            if not name:
                print("  Cancelled.")
                continue

            samples = []
            print(f"\n  Draw '{name}' THREE times for a robust template.")
            for i in range(3):
                pts = recorder.record(f"Sample {i+1}/3 — draw '{name}'")
                if len(pts) < 10:
                    print("  Too few points, try again.")
                    continue
                samples.append(_normalize(pts))
                print(f"  Sample {i+1} recorded")

            if not samples:
                print("  No valid samples. Aborting.")
                continue

            # Average the samples
            n = len(samples[0])
            avg = [(
                sum(s[j][0] for s in samples) / len(samples),
                sum(s[j][1] for s in samples) / len(samples),
            ) for j in range(n)]

            templates[name] = avg
            save_templates(templates)
            print(f"  '{name}' saved! Add it to gestures.json to bind an action.")

        elif choice == "t":
            if not templates:
                print("  No templates saved yet — record some first.")
                continue
            pts = recorder.record("Draw any gesture to test")
            if len(pts) < 10:
                print("  Too few points.")
                continue
            name, score = recognize(pts, templates)
            print(f"\n  Best match: '{name}' (confidence: {score:.2f})")
            if score >= 0.60:
                print("  Would trigger at default threshold (0.60)")
            else:
                print("  Below threshold — try drawing more clearly or lower threshold in gestures.json")

        elif choice == "d":
            if not templates:
                print("  No gestures to delete.")
                continue
            name = input(f"  Delete which? {list(templates.keys())}: ").strip().lower()
            if name in templates:
                del templates[name]
                save_templates(templates)
                print(f"  Deleted '{name}'")
            else:
                print(f"  '{name}' not found.")

    print("\nBye!")


if __name__ == "__main__":
    main()