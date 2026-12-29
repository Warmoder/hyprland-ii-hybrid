#!/usr/bin/env bash
# Screenshot helper for Windows (Win+Shift+S / Print) & Ubuntu style screenshots
DIR="$HOME/Pictures/Screenshots"
mkdir -p "$DIR"
FILE="$DIR/Screenshot_$(date +%Y-%m-%d_%H-%M-%S).png"

is_uk() {
  local ui_lang=""
  if command -v jq >/dev/null 2>&1 && [[ -f "$HOME/.config/illogical-impulse/config.json" ]]; then
    ui_lang="$(jq -r '.language.ui // empty' "$HOME/.config/illogical-impulse/config.json" 2>/dev/null || true)"
  fi
  [[ "$ui_lang" == uk* || ( -z "$ui_lang" && "${LANG:-}" == uk* ) || ( "$ui_lang" == "auto" && "${LANG:-}" == uk* ) ]]
}

case "${1:-}" in
  region)
    GEOM=$(slurp 2>/dev/null)
    if [ -n "$GEOM" ]; then
      grim -g "$GEOM" "$FILE" && wl-copy < "$FILE"
      if is_uk; then
        notify-send -i "$FILE" "Знімок області" "Збережено в Pictures/Screenshots і скопійовано"
      else
        notify-send -i "$FILE" "Screenshot Captured" "Saved to Pictures/Screenshots & copied to clipboard"
      fi
    fi
    ;;
  window)
    GEOM=$(hyprctl activewindow -j | python3 -c 'import sys,json; d=json.load(sys.stdin); print(f"{d[\"at\"][0]},{d[\"at\"][1]} {d[\"size\"][0]}x{d[\"size\"][1]}")' 2>/dev/null)
    if [ -n "$GEOM" ]; then
      grim -g "$GEOM" "$FILE" && wl-copy < "$FILE"
      if is_uk; then
        notify-send -i "$FILE" "Знімок вікна" "Збережено в Pictures/Screenshots і скопійовано"
      else
        notify-send -i "$FILE" "Window Screenshot" "Saved to Pictures/Screenshots & copied to clipboard"
      fi
    fi
    ;;
  *)
    grim "$FILE" && wl-copy < "$FILE"
    if is_uk; then
      notify-send -i "$FILE" "Знімок екрана" "Збережено в Pictures/Screenshots і скопійовано"
    else
      notify-send -i "$FILE" "Fullscreen Screenshot" "Saved to Pictures/Screenshots & copied to clipboard"
    fi
    ;;
esac
