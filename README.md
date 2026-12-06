# TrackPoint Tamer

A small userspace "driver" that makes a ThinkPad **TrackPoint** (or any pointing stick)
feel analog and precise instead of digital, jittery and drifty, on **Wayland and X11**.

Many newer ThinkPads ship an **Elan** TrackPoint that feels steppy at low speed and drifts,
especially while typing. On Wayland there is no libinput setting for a dead zone, and
libinput deliberately leaves the TrackPoint curve to the firmware, so the usual knobs do
nothing. TrackPoint Tamer fixes this below the compositor, at the evdev level.

## What it does

- **Dead zone** against drift and low-level jitter.
- **Smoothing** for an analog feel instead of chunky steps.
- **Fine-range curve**: small movements are attenuated for pixel-precise aiming, while
  normal and fast movements keep full speed.
- **Disable-while-typing**: suppresses pointer motion briefly after each keystroke, which
  kills the classic "cursor wanders while I type" drift. (It only *reads* the keyboard;
  your typing is untouched.)
- **Reimplemented middle-button scrolling**, more responsive and tunable than the default.
- **Drift compensation (zero-point tracking)**: learns the residual idle drift and subtracts
  it, so the cursor stays put without a huge dead zone.
- **Automatic hardware recalibration** (opt-in): if the stick runs away in one direction while
  the keyboard is idle, the driver rebinds the controller driver to re-zero the firmware, then
  re-grabs the fresh device. Fixes the stuck-neutral drift that software alone cannot mask.
- A tiny **GUI** with sliders, per-slider explanations and a **live response curve** that shows
  deflection to pointer speed, with a marker for where your stick currently sits on it.

It grabs the raw device (`EVIOCGRAB`), filters the motion and re-emits clean events through
a virtual `uinput` device. If the service ever stops, the grab is released and the
TrackPoint works normally again (fail-safe).

## How it works

```
 TrackPoint (evdev)  --grab-->  trackpoint-filter  --uinput-->  "TrackPoint Filter (virtual)"  -->  compositor
 keyboard (evdev, read-only) ---------^  (disable-while-typing)
```

The real device is grabbed so the compositor only sees the cleaned virtual device. Your
desktop's own pointer-speed/acceleration still applies on top of the filtered motion
(setting the acceleration profile to *flat* often feels best).

## Install

```sh
git clone https://github.com/JonathanHuettmann/trackpoint-tamer.git
cd trackpoint-tamer
sudo ./install.sh
```

The installer pulls `python3-evdev` (and `python3-tk` for the GUI) via apt/dnf/pacman/zypper,
installs the files, and enables the `trackpoint-filter` service.

## Configure

Launch **TrackPoint Tamer** from your app menu (sliders, "Apply" reloads live via `pkexec`),
or edit `/etc/trackpoint-filter.conf` and run `systemctl reload trackpoint-filter`
(reload re-reads the config with no restart and no input blip).

| Key | Meaning |
|---|---|
| `deadzone` | movement magnitude below which nothing happens (anti drift/jitter) |
| `smoothing` | EMA alpha 0..1; lower = softer/more analog, 1.0 = off |
| `gain` | pointer gain (your desktop pointer speed applies on top) |
| `fine_gain` / `fine_lo` / `fine_hi` | fine-range curve: attenuate small moves for precision |
| `dwt_ms` | suppress motion this many ms after a keystroke (0 = off) |
| `scroll_speed` / `natural_scroll` | middle-button scrolling speed and direction |
| `middle_click_max_ms` / `middle_click_max_move` | a quick middle tap with little movement is a real middle click |
| `drift_comp` | 1 = learn the idle drift baseline and subtract it (zero-point tracking) |
| `drift_learn_max` / `drift_rate` / `drift_clamp` | which frames count as drift, how fast it adapts, max offset subtracted |
| `auto_recal` | 1 = rebind the controller driver on hard runaway drift (re-zero the hardware) |
| `recal_window_ms` / `recal_net` / `recal_streak` / `recal_cooldown_s` | how runaway drift is detected before a recalibration |
| `device` | optional device-name substring to force (default: auto-detect) |

## Tuning tips

- **Still drifts while typing** -> raise `dwt_ms` (e.g. 350-450).
- **Too jumpy for small targets** -> lower `fine_gain` (e.g. 0.25) or raise `fine_hi`.
- **Feels laggy** -> raise `smoothing` toward 1.0 (less smoothing).
- **Slow residual drift at rest** -> keep `drift_comp = 1`; raise `drift_learn_max` a little
  so more of it is learned as baseline.
- **Stick sometimes runs away hard in one direction** -> set `auto_recal = 1`.
- Measure your device's raw drift with `sudo systemctl stop trackpoint-filter && sudo analyze-trackpoint 15 && sudo systemctl start trackpoint-filter`.

## Compatibility

- Linux with `evdev`/`uinput` and `systemd`. Wayland and X11.
- Auto-detects pointing sticks (`INPUT_PROP_POINTING_STICK`, or a name containing
  "TrackPoint"/"pointing stick"). Force a specific one with `device =` in the config.
- The pointing stick's own buttons are preserved; middle-click scrolling is reimplemented.
- Externally plugged keyboards are picked up at service start; after hot-plugging one, run
  `systemctl restart trackpoint-filter` to include it in disable-while-typing.

## Uninstall

```sh
sudo ./uninstall.sh          # keeps your config
sudo ./uninstall.sh --purge  # also removes /etc/trackpoint-filter.conf
```

## License

MIT - see [LICENSE](LICENSE).
