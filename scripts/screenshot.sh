#!/usr/bin/env bash
# Screenshot helper for Windows (Win+Shift+S / Print) & Ubuntu style screenshots
DIR="$HOME/Pictures/Screenshots"
mkdir -p "$DIR"
FILE="$DIR/Screenshot_$(date +%Y-%m-%d_%H-%M-%S).png"

case "$1" in
  region)
    GEOM=$(slurp 2>/dev/null)
    if [ -n "$GEOM" ]; then
      grim -g "$GEOM" "$FILE" && wl-copy < "$FILE"
      notify-send -i "$FILE" "Screenshot Captured" "Saved to Pictures/Screenshots & copied to clipboard"
    fi
    ;;
  window)
    # Active window geometry via hyprctl
    GEOM=$(hyprctl activewindow -j | python3 -c 'import sys,json; d=json.load(sys.stdin); print(f"{d[\"at\"][0]},{d[\"at\"][1]} {d[\"size\"][0]}x{d[\"size\"][1]}")' 2>/dev/null)
    if [ -n "$GEOM" ]; then
      grim -g "$GEOM" "$FILE" && wl-copy < "$FILE"
      notify-send -i "$FILE" "Window Screenshot" "Saved to Pictures/Screenshots & copied to clipboard"
    fi
    ;;
  *)
    grim "$FILE" && wl-copy < "$FILE"
    notify-send -i "$FILE" "Fullscreen Screenshot" "Saved to Pictures/Screenshots & copied to clipboard"
    ;;
esac
