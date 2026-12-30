#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKUP_DIR="$HOME/.cache/hyprland-ii-hybrid-backups/$(date +%Y%m%d-%H%M%S)"

DO_HYBRID=0
DO_AUTOSCROLL=0
DO_GLASS=0
DO_QUICKSHELL=0

usage() {
  cat <<'EOF'
Usage: ./install.sh [OPTIONS]

Modular overlay installer for end-4/dots-hyprland (illogical-impulse) + Hyprland 0.57+ Lua.
With no options, installs all modules (--all).

Options:
  --all         Install all modules (default)
  --hybrid      Install window/tiling hybrid (hyprsnap C++, hyprbars C++ with blur%, minimize, pin, ws-mode, show-desktop, per-window-layout, dock-launch, clear-clipboard)
  --autoscroll  Build & enable Windows-style middle-button autoscroll daemon (evdev/uinput)
  --glass       Install & enable PyQt6 Glass & Blur tray controller
  --quickshell  Install Quickshell overlays (AppShelf, AltTab, SnapLayouts, DesktopIcons, Bar toggle, Dock, uk_UA translations)
  -h, --help    Show this help
EOF
}

if [[ $# -eq 0 ]]; then
  DO_HYBRID=1
  DO_AUTOSCROLL=1
  DO_GLASS=1
  DO_QUICKSHELL=1
else
  for arg in "$@"; do
    case "$arg" in
      --all) DO_HYBRID=1; DO_AUTOSCROLL=1; DO_GLASS=1; DO_QUICKSHELL=1 ;;
      --hybrid) DO_HYBRID=1 ;;
      --autoscroll) DO_AUTOSCROLL=1 ;;
      --glass) DO_GLASS=1 ;;
      --quickshell) DO_QUICKSHELL=1 ;;
      -h|--help) usage; exit 0 ;;
      *) echo "Unknown option: $arg" >&2; usage; exit 1 ;;
    esac
  done
fi

backup_if_exists() {
  local target="$1"
  if [[ -e "$target" ]]; then
    local rel="${target#"$HOME"/}"
    mkdir -p "$BACKUP_DIR/$(dirname "$rel")"
    cp -a "$target" "$BACKUP_DIR/$rel"
  fi
}

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "ERROR: Required command '$1' not found. Please install it first." >&2
    exit 1
  fi
}

mkdir -p "$HOME/.local/bin" "$HOME/.local/lib" "$HOME/.local/src/hyprsnap" "$HOME/.local/src/hyprland-plugins/hyprbars" "$HOME/.config/systemd/user"

if (( DO_HYBRID )); then
  echo "==> Installing Hybrid Window/Tiling module..."
  require_cmd g++
  require_cmd pkg-config
  require_cmd python3
  require_cmd jq

  cp "$REPO_DIR/src/hyprsnap/hyprsnap.cpp" "$HOME/.local/src/hyprsnap/hyprsnap.cpp"
  cp "$REPO_DIR/src/hyprbars/"* "$HOME/.local/src/hyprland-plugins/hyprbars/"

  install -m 755 \
    "$REPO_DIR/scripts/hypr-snap.py" \
    "$REPO_DIR/scripts/hypr-tile-memory.py" \
    "$REPO_DIR/scripts/hypr-minimize.sh" \
    "$REPO_DIR/scripts/hypr-titlebar-toggle.sh" \
    "$REPO_DIR/scripts/hypr-pin.sh" \
    "$REPO_DIR/scripts/hypr-ws-mode.py" \
    "$REPO_DIR/scripts/hypr-show-desktop.sh" \
    "$REPO_DIR/scripts/hyprsnap-ensure.sh" \
    "$REPO_DIR/scripts/per-window-layout.py" \
    "$REPO_DIR/scripts/dock-launch.py" \
    "$REPO_DIR/scripts/screenshot.sh" \
    "$REPO_DIR/scripts/clear-clipboard.sh" \
    "$REPO_DIR/scripts/desktop-icons-helper.py" \
    "$HOME/.local/bin/"

  echo "    Compiling hyprsnap.so and libhyprbars.so against installed Hyprland headers..."
  if pkg-config --exists hyprland; then
    g++ -shared -fPIC -fno-gnu-unique -O2 -Wall -Wextra -std=c++23 \
      $(pkg-config --cflags hyprland) \
      "$HOME/.local/src/hyprsnap/hyprsnap.cpp" \
      -o "$HOME/.local/lib/hyprsnap.so.tmp"
    mv -f "$HOME/.local/lib/hyprsnap.so.tmp" "$HOME/.local/lib/hyprsnap.so"

    g++ -O2 -shared -fPIC -std=c++2b -Wno-c++11-narrowing --no-gnu-unique \
      $(pkg-config --cflags pixman-1 libdrm hyprland libinput libudev wayland-server xkbcommon) \
      "$HOME/.local/src/hyprland-plugins/hyprbars/main.cpp" \
      "$HOME/.local/src/hyprland-plugins/hyprbars/barDeco.cpp" \
      "$HOME/.local/src/hyprland-plugins/hyprbars/BarPassElement.cpp" \
      -o "$HOME/.local/lib/libhyprbars.so.tmp"
    mv -f "$HOME/.local/lib/libhyprbars.so.tmp" "$HOME/.local/lib/libhyprbars.so"
  else
    echo "    WARN: pkg-config 'hyprland' not found. Install Hyprland headers and run ~/.local/bin/hyprsnap-ensure.sh later."
  fi

  mkdir -p "$HOME/.config/hypr/custom"
  for f in execs.lua general.lua keybinds.lua rules.lua; do
    backup_if_exists "$HOME/.config/hypr/custom/$f"
    cp "$REPO_DIR/hypr/custom/$f" "$HOME/.config/hypr/custom/$f"
  done
fi

if (( DO_AUTOSCROLL )); then
  echo "==> Installing Windows-style middle-button autoscroll daemon..."
  require_cmd gcc
  gcc -O2 -Wall -Wextra "$REPO_DIR/src/win-autoscroll/win-autoscroll.c" -lm -o "$HOME/.local/bin/win-autoscroll.tmp"
  mv -f "$HOME/.local/bin/win-autoscroll.tmp" "$HOME/.local/bin/win-autoscroll"
  chmod 755 "$HOME/.local/bin/win-autoscroll"

  cp "$REPO_DIR/systemd/user/win-autoscroll.service" "$HOME/.config/systemd/user/"
  systemctl --user daemon-reload
  systemctl --user enable --now win-autoscroll.service || true
  echo "    Note: Make sure your user is in the 'input' group (sudo usermod -aG input \$USER) and has /dev/uinput access."
fi

if (( DO_GLASS )); then
  echo "==> Installing Glass & Blur Tray controller..."
  install -m 755 "$REPO_DIR/scripts/glass-tray.py" "$HOME/.local/bin/"
  cp "$REPO_DIR/systemd/user/glass-tray.service" "$HOME/.config/systemd/user/"
  systemctl --user daemon-reload
  systemctl --user enable --now glass-tray.service || true
fi

if (( DO_QUICKSHELL )); then
  QS_DIR="$HOME/.config/quickshell/ii"
  if [[ -d "$QS_DIR" ]]; then
    echo "==> Installing Quickshell hybrid overlays..."
    mkdir -p "$QS_DIR/modules/ii/"{altTab,appShelf,bar,desktop,dock,snapLayouts} "$QS_DIR/translations"

    for f in \
      modules/ii/altTab/AltTab.qml \
      modules/ii/appShelf/AppShelf.qml \
      modules/ii/bar/BarContent.qml \
      modules/ii/bar/WorkspaceModeToggle.qml \
      modules/ii/desktop/DesktopIcons.qml \
      modules/ii/dock/Dock.qml \
      modules/ii/dock/DockApps.qml \
      modules/ii/dock/DockAppButton.qml \
      modules/ii/dock/DockButton.qml \
      modules/ii/dock/DockSeparator.qml \
      modules/ii/snapLayouts/SnapLayouts.qml \
      translations/uk_UA.json; do
      backup_if_exists "$QS_DIR/$f"
      cp "$REPO_DIR/quickshell/ii/$f" "$QS_DIR/$f"
    done

    FAMILY_FILE="$QS_DIR/panelFamilies/IllogicalImpulseFamily.qml"
    if [[ -f "$FAMILY_FILE" ]]; then
      backup_if_exists "$FAMILY_FILE"
      python3 - "$FAMILY_FILE" <<'PY'
import sys
path = sys.argv[1]
text = open(path, "r", encoding="utf-8").read()
changed = False

for mod in ("altTab", "appShelf", "desktop", "snapLayouts"):
    imp = f"import qs.modules.ii.{mod}"
    if imp not in text:
        text = text.replace("import qs.modules.common\n", f"import qs.modules.common\n{imp}\n", 1)
        changed = True

for comp in ("AltTab {}", "AppShelf {}", "DesktopIcons {}", "SnapLayouts {}"):
    if comp not in text:
        text = text.replace("Scope {\n", f"Scope {{\n    PanelLoader {{ component: {comp} }}\n", 1)
        changed = True

if changed:
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print("    Patched IllogicalImpulseFamily.qml with hybrid panels.")
else:
    print("    IllogicalImpulseFamily.qml already includes all hybrid panels.")
PY
    fi
  else
    echo "==> Skipping Quickshell overlay ($QS_DIR not found; install end-4/dots-hyprland first)."
  fi
fi

if [[ -d "$BACKUP_DIR" ]]; then
  echo "==> Previous files backed up to: $BACKUP_DIR"
fi

if [[ -n "${HYPRLAND_INSTANCE_SIGNATURE:-}" ]] && command -v hyprctl >/dev/null 2>&1; then
  echo "==> Reloading Hyprland..."
  hyprctl reload >/dev/null 2>&1 || true
fi

echo "==> Done! Enjoy your hybrid Hyprland setup."
