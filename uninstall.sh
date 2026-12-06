#!/usr/bin/env bash
# uninstall.sh - remove TrackPoint Tamer. Run with sudo. Keeps the config unless --purge.
set -euo pipefail
if [ "$(id -u)" -ne 0 ]; then
  echo "Please run as root:  sudo $0 [--purge]"; exit 1
fi
systemctl disable --now trackpoint-filter.service 2>/dev/null || true
rm -f /usr/local/bin/trackpoint-filter /usr/local/bin/trackpoint-filter-apply \
      /usr/local/bin/trackpoint-filter-gui /usr/local/bin/analyze-trackpoint \
      /usr/share/applications/trackpoint-tamer.desktop \
      /etc/systemd/system/trackpoint-filter.service
systemctl daemon-reload
if [ "${1:-}" = "--purge" ]; then
  rm -f /etc/trackpoint-filter.conf
  echo "Removed config too."
else
  echo "Kept /etc/trackpoint-filter.conf (use --purge to remove)."
fi
echo "Uninstalled. The TrackPoint works normally again."
