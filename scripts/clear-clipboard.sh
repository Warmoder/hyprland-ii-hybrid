#!/usr/bin/env bash
set -euo pipefail

is_uk() {
  local ui_lang=""
  if command -v jq >/dev/null 2>&1 && [[ -f "$HOME/.config/illogical-impulse/config.json" ]]; then
    ui_lang="$(jq -r '.language.ui // empty' "$HOME/.config/illogical-impulse/config.json" 2>/dev/null || true)"
  fi
  [[ "$ui_lang" == uk* || ( -z "$ui_lang" && "${LANG:-}" == uk* ) || ( "$ui_lang" == "auto" && "${LANG:-}" == uk* ) ]]
}

# Clear active Wayland clipboard (regular + primary selection)
wl-copy --clear 2>/dev/null || true
wl-copy --primary --clear 2>/dev/null || true

# Wipe cliphist database
if command -v cliphist >/dev/null 2>&1; then
  cliphist wipe 2>/dev/null || true
fi

# Refresh Quickshell clipboard list if running
if command -v qs >/dev/null 2>&1; then
  qs -c ii ipc call cliphistService update >/dev/null 2>&1 || true
fi

if command -v notify-send >/dev/null 2>&1; then
  if is_uk; then
    notify-send -a "Clipboard" -i "edit-clear-all" "Буфер обміну очищено" "Історія cliphist та поточний буфер порожні"
  else
    notify-send -a "Clipboard" -i "edit-clear-all" "Clipboard cleared" "Cliphist history and active clipboard are empty"
  fi
fi
