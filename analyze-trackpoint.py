#!/usr/bin/env python3
# analyze-trackpoint.py - measure the RAW pointing-stick stream (movement per frame) to
# evaluate drift and pick a dead zone, data-driven. Grabs the device (no cursor chaos).
# Run as root with the filter service stopped (otherwise the device is already grabbed):
#   sudo systemctl stop trackpoint-filter
#   sudo python3 analyze-trackpoint.py 15
#   sudo systemctl start trackpoint-filter
import math, select, sys, time
import evdev
from evdev import InputDevice, ecodes as e

DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 15.0


def is_stick(d):
    name = (d.name or "").lower()
    try:
        if e.INPUT_PROP_POINTING_STICK in d.input_props():
            return True
    except Exception:
        pass
    caps = d.capabilities()
    return (e.EV_REL in caps and e.REL_X in caps.get(e.EV_REL, [])
            and ("trackpoint" in name or "pointing stick" in name))


dev = next((InputDevice(p) for p in evdev.list_devices() if is_stick(InputDevice(p))), None)
if dev is None:
    print("No pointing stick found"); sys.exit(1)
try:
    dev.grab()
except OSError:
    print("Could not grab the device (is the filter still running?)"); sys.exit(1)

frames = []
clicks = {e.BTN_LEFT: 0, e.BTN_RIGHT: 0, e.BTN_MIDDLE: 0}
dx = dy = 0
t0 = time.monotonic()
end = t0 + DUR
try:
    while True:
        to = end - time.monotonic()
        if to <= 0:
            break
        r, _, _ = select.select([dev.fd], [], [], to)
        if not r:
            break
        for ev in dev.read():
            if ev.type == e.EV_REL:
                if ev.code == e.REL_X: dx += ev.value
                elif ev.code == e.REL_Y: dy += ev.value
            elif ev.type == e.EV_KEY and ev.value == 1 and ev.code in clicks:
                clicks[ev.code] += 1
            elif ev.type == e.EV_SYN and ev.code == e.SYN_REPORT:
                frames.append((time.monotonic() - t0, math.hypot(dx, dy)))
                dx = dy = 0
finally:
    try: dev.ungrab()
    except Exception: pass

n = len(frames)
if n == 0:
    print("No movement captured. If measuring active use, move the stick during the window.")
    print("If this was a hands-off window: good news, the hardware does not drift when idle.")
    sys.exit(0)

mags = [m for _, m in frames]
dur = frames[-1][0] - frames[0][0] or 1e-9
buckets = [(0, 1), (1, 2), (2, 3), (3, 5), (5, 10), (10, 1e9)]
hist = [sum(1 for m in mags if lo <= m < hi) for lo, hi in buckets]

WIN = 3.0
best_mean, best = None, None
i = 0
for j in range(n):
    while frames[j][0] - frames[i][0] > WIN:
        i += 1
    seg = mags[i:j + 1]
    if frames[j][0] - frames[i][0] >= WIN - 0.5 and seg:
        mean = sum(seg) / len(seg)
        if best_mean is None or mean < best_mean:
            best_mean, best = mean, (frames[i][0], frames[j][0], seg)

print(f"=== Raw pointing-stick analysis ({dur:.1f}s, {n} frames, {n/dur:.0f} frames/s)")
print(f"Movement/frame:  min {min(mags):.1f}  median {sorted(mags)[n//2]:.1f}  "
      f"mean {sum(mags)/n:.1f}  max {max(mags):.1f}")
print("Distribution (magnitude per frame):")
for (lo, hi), c in zip(buckets, hist):
    hi_s = "+" if hi > 1e8 else f"-{hi:g}"
    print(f"  {lo:g}{hi_s:>4}: {c:5d}  {100*c/n:4.1f}%  {'#' * round(40*c/n)}")
print(f"Clicks: left {clicks[e.BTN_LEFT]}  right {clicks[e.BTN_RIGHT]}  middle {clicks[e.BTN_MIDDLE]}")

dz = 2.0
below = sum(1 for m in mags if m < dz)
print(f"\nDead zone {dz:g} would drop {below}/{n} frames ({100*below/n:.0f}%).")
if best:
    a, b, seg = best
    print(f"Quietest {WIN:g}s window ({a:.1f}-{b:.1f}s) = likely hands-off:")
    print(f"  drift: mean {sum(seg)/len(seg):.2f}, max {max(seg):.2f} per frame, {len(seg)/(b-a):.0f} frames/s")
    print(f"  -> dead zone to swallow this drift: ~{max(1.0, round(max(seg)+0.5, 1)):g}")
