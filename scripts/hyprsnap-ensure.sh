#!/usr/bin/env bash
set -euo pipefail

SRC="$HOME/.local/src/hyprsnap/hyprsnap.cpp"
OUT="$HOME/.local/lib/hyprsnap.so"
HYPR="/usr/bin/Hyprland"

mkdir -p "$(dirname "$OUT")"

needs_build=0
if [[ ! -f "$OUT" || "$SRC" -nt "$OUT" || "$HYPR" -nt "$OUT" ]]; then
    needs_build=1
fi

if (( needs_build )); then
    g++ -shared -fPIC -fno-gnu-unique -O2 -Wall -Wextra -std=c++23 $(pkg-config --cflags hyprland) "$SRC" -o "${OUT}.tmp"
    mv -f "${OUT}.tmp" "$OUT"
fi

if [[ -n "${HYPRLAND_INSTANCE_SIGNATURE:-}" ]]; then
    if ! hyprctl plugin list 2>/dev/null | grep -q "Plugin hyprsnap"; then
        hyprctl plugin load "$OUT" >/dev/null 2>&1 || true
    fi
fi

# Also keep libhyprbars.so rebuilt against the installed Hyprland binary
HB_DIR="$HOME/.local/src/hyprland-plugins/hyprbars"
HB_OUT="$HOME/.local/lib/libhyprbars.so"
if [[ -d "$HB_DIR" ]]; then
    hb_needs_build=0
    if [[ ! -f "$HB_OUT" || "$HYPR" -nt "$HB_OUT" ]]; then
        hb_needs_build=1
    fi
    if (( hb_needs_build )); then
        g++ -O2 -shared -fPIC -std=c++2b -Wno-c++11-narrowing --no-gnu-unique \
            $(pkg-config --cflags pixman-1 libdrm hyprland libinput libudev wayland-server xkbcommon) \
            "$HB_DIR/main.cpp" "$HB_DIR/barDeco.cpp" "$HB_DIR/BarPassElement.cpp" \
            -o "${HB_OUT}.tmp"
        mv -f "${HB_OUT}.tmp" "$HB_OUT"
    fi
    if [[ -n "${HYPRLAND_INSTANCE_SIGNATURE:-}" ]]; then
        if ! hyprctl plugin list 2>/dev/null | grep -q "Plugin hyprbars"; then
            hyprctl plugin load "$HB_OUT" >/dev/null 2>&1 || true
        fi
    fi
fi
