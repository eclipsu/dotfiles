#!/usr/bin/env python3
"""Shake the mouse to make the cursor big for a moment (like macOS)."""
import json, os, socket, time
from collections import deque

THEME = os.environ.get("XCURSOR_THEME", "macOS")
WINDOW = 0.30        # seconds of movement to look at
MIN_REVERSALS = 3    # left-right direction changes needed
MIN_TRAVEL = 900     # px of horizontal travel within WINDOW
HOLD = 0.15          # seconds to stay big after shaking stops
STEPS = [24, 40, 60, 80, 96]   # sizes for the grow / shrink animation

sock_path = f"{os.environ['XDG_RUNTIME_DIR']}/hypr/{os.environ['HYPRLAND_INSTANCE_SIGNATURE']}/.socket.sock"

def ipc(cmd):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
        s.connect(sock_path); s.sendall(cmd.encode())
        out = b""
        while chunk := s.recv(4096): out += chunk
    return out.decode()

hist = deque()
big_until = 0.0
level = 0
while True:
    now = time.monotonic()
    try:
        x = json.loads(ipc("j/cursorpos"))["x"]
    except Exception:
        time.sleep(1); continue
    hist.append((now, x))
    while hist and now - hist[0][0] > WINDOW: hist.popleft()

    travel, reversals, last_dir = 0, 0, 0
    pts = list(hist)
    for (_, a), (_, b) in zip(pts, pts[1:]):
        d = b - a
        if abs(d) < 3: continue
        travel += abs(d)
        sign = 1 if d > 0 else -1
        if last_dir and sign != last_dir: reversals += 1
        last_dir = sign

    # Like macOS: grow quickly while shaking, shrink back as soon as it stops.
    shaking = reversals >= MIN_REVERSALS and travel >= MIN_TRAVEL
    if shaking:
        big_until = now + HOLD
    target = len(STEPS) - 1 if now < big_until else 0
    if level != target:
        level += 1 if target > level else -1
        ipc(f"setcursor {THEME} {STEPS[level]}")
        if level == 0:
            hist.clear()   # don't re-trigger from the same old shake

    time.sleep(0.016)
