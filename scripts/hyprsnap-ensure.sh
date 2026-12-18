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
