#!/usr/bin/env bash
# install.sh - install TrackPoint Tamer (filter daemon, GUI, service). Run with sudo.
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"

if [ "$(id -u)" -ne 0 ]; then
  echo "Please run as root:  sudo $0"; exit 1
fi

echo "== Installing dependency python3-evdev (+ tkinter for the GUI)"
if command -v apt-get >/dev/null; then
  apt-get update -q && apt-get install -y python3-evdev python3-tk
elif command -v dnf >/dev/null; then
  dnf install -y python3-evdev python3-tkinter
elif command -v pacman >/dev/null; then
  pacman -Sy --noconfirm python-evdev tk
elif command -v zypper >/dev/null; then
  zypper install -y python3-evdev python3-tk
else
  echo "No known package manager found. Install python3-evdev (and python3-tk) manually."
fi

echo "== Installing files"
install -m 755 "$SRC/trackpoint-filter"        /usr/local/bin/trackpoint-filter
install -m 755 "$SRC/trackpoint-filter-apply"   /usr/local/bin/trackpoint-filter-apply
install -m 755 "$SRC/trackpoint-filter-gui"     /usr/local/bin/trackpoint-filter-gui
install -m 755 "$SRC/analyze-trackpoint.py"     /usr/local/bin/analyze-trackpoint
install -Dm 644 "$SRC/trackpoint-tamer.desktop" /usr/share/applications/trackpoint-tamer.desktop
install -Dm 644 "$SRC/trackpoint-filter.service" /etc/systemd/system/trackpoint-filter.service
if [ ! -e /etc/trackpoint-filter.conf ]; then
  install -m 644 "$SRC/trackpoint-filter.conf" /etc/trackpoint-filter.conf
else
  echo "   keeping existing /etc/trackpoint-filter.conf"
fi

echo "== Enabling service"
systemctl daemon-reload
systemctl enable --now trackpoint-filter.service
update-desktop-database /usr/share/applications 2>/dev/null || true

echo "== Done"
systemctl is-active trackpoint-filter.service
echo "Tune it: launch 'TrackPoint Tamer' from your app menu, or edit /etc/trackpoint-filter.conf"
echo "then run: systemctl reload trackpoint-filter"
