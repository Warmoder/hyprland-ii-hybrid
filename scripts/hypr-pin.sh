#!/usr/bin/env bash
set -euo pipefail

is_uk() {
  local ui_lang=""
  if command -v jq >/dev/null 2>&1 && [[ -f "$HOME/.config/illogical-impulse/config.json" ]]; then
    ui_lang="$(jq -r '.language.ui // empty' "$HOME/.config/illogical-impulse/config.json" 2>/dev/null || true)"
  fi
  [[ "$ui_lang" == uk* || ( -z "$ui_lang" && "${LANG:-}" == uk* ) || ( "$ui_lang" == "auto" && "${LANG:-}" == uk* ) ]]
}

info="$(hyprctl activewindow -j 2>/dev/null || true)"
[[ -z "$info" || "$info" == "{}" ]] && exit 0

read -r addr floating pinned fs fsc < <(
  jq -r '[.address // "", (.floating // false), (.pinned // false), (.fullscreen // 0), (.fullscreenClient // 0)] | @tsv' <<<"$info"
)
[[ -z "$addr" ]] && exit 0

cmds=()
if [[ "$pinned" != "true" ]]; then
  if (( fs != 0 || fsc != 0 )); then
    cmds+=("dispatch hl.dsp.window.fullscreen_state({ internal = 0, client = 0, action = \"set\", window = \"address:${addr}\" })")
  fi
  if [[ "$floating" != "true" ]]; then
    cmds+=("dispatch hl.dsp.window.float({ action = \"enable\", window = \"address:${addr}\" })")
  fi
fi
cmds+=("dispatch hl.dsp.window.pin({ window = \"address:${addr}\" })")

printf '%s ; ' "${cmds[@]}" | sed 's/ ; $//' | xargs -0 -I{} hyprctl --batch "{}" >/dev/null

if command -v notify-send >/dev/null 2>&1; then
  if [[ "$pinned" == "true" ]]; then
    if is_uk; then
      notify-send -a "Hyprland" -t 1500 "Вікно відкріплено"
    else
      notify-send -a "Hyprland" -t 1500 "Window unpinned"
    fi
  else
    if is_uk; then
      notify-send -a "Hyprland" -t 1500 "Вікно закріплено поверх усіх"
    else
      notify-send -a "Hyprland" -t 1500 "Pinned always on top"
    fi
  fi
fi
