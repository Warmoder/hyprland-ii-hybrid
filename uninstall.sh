#!/usr/bin/env bash
set -euo pipefail

echo "==> Disabling user services..."
systemctl --user disable --now glass-tray.service 2>/dev/null || true
systemctl --user disable --now win-autoscroll.service 2>/dev/null || true
rm -f "$HOME/.config/systemd/user/glass-tray.service" "$HOME/.config/systemd/user/win-autoscroll.service"
systemctl --user daemon-reload || true

echo "==> Removing installed scripts and binaries..."
rm -f \
  "$HOME/.local/lib/hyprsnap.so" \
  "$HOME/.local/src/hyprsnap/hyprsnap.cpp" \
  "$HOME/.local/bin/hypr-snap.py" \
  "$HOME/.local/bin/hypr-minimize.sh" \
  "$HOME/.local/bin/hypr-titlebar-toggle.sh" \
  "$HOME/.local/bin/hyprsnap-ensure.sh" \
  "$HOME/.local/bin/per-window-layout.py" \
  "$HOME/.local/bin/dock-launch.py" \
  "$HOME/.local/bin/screenshot.sh" \
  "$HOME/.local/bin/glass-tray.py" \
  "$HOME/.local/bin/win-autoscroll"

echo "==> Note: Your ~/.config/hypr/custom/*.lua and Quickshell files were left intact."
echo "    Restore from ~/.cache/hyprland-ii-hybrid-backups/ if you want to revert them."
