#!/usr/bin/env bash
set -euo pipefail

# Minimize the currently active window by moving it silently to special:minimized.
info="$(hyprctl activewindow -j 2>/dev/null || true)"
[[ -z "$info" || "$info" == "{}" ]] && exit 0

read -r addr ws fs fsc < <(
  jq -r '[.address // "", .workspace.name // "", (.fullscreen // 0), (.fullscreenClient // 0)] | @tsv' <<<"$info"
)

[[ -z "$addr" || "$ws" == "special:minimized" ]] && exit 0

if [[ -x "$HOME/.local/bin/hypr-tile-memory.py" ]]; then
  "$HOME/.local/bin/hypr-tile-memory.py" save "$addr" >/dev/null 2>&1 || true
fi

if (( fs != 0 || fsc != 0 )); then
  hyprctl --batch \
    "dispatch hl.dsp.window.fullscreen_state({ internal = 0, client = 0, action = \"set\", window = \"address:${addr}\" }) ; dispatch hl.dsp.window.move({ workspace = \"special:minimized\", follow = false, window = \"address:${addr}\" })" \
    >/dev/null
else
  hyprctl dispatch "hl.dsp.window.move({ workspace = \"special:minimized\", follow = false, window = \"address:${addr}\" })" >/dev/null
fi
