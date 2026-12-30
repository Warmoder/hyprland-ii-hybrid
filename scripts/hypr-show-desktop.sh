#!/usr/bin/env bash
set -euo pipefail

ws_json="$(hyprctl activeworkspace -j 2>/dev/null || true)"
ws_id="$(jq -r '.id // empty' <<<"$ws_json")"
[[ -z "$ws_id" ]] && exit 0

runtime_dir="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
state_file="${runtime_dir}/hypr-show-desktop-ws-${ws_id}.json"

clients_json="$(hyprctl clients -j 2>/dev/null || echo '[]')"

# Check if there are any mapped windows currently on this workspace
mapfile -t visible_addrs < <(
  jq -r --argjson ws "$ws_id" '
    .[] | select(.workspace.id == $ws and (.mapped // true) and ((.hidden // false) | not)) | .address
  ' <<<"$clients_json"
)

if (( ${#visible_addrs[@]} > 0 )); then
  printf '%s\n' "${visible_addrs[@]}" | jq -R . | jq -s . > "$state_file"
  cmds=()
  for addr in "${visible_addrs[@]}"; do
    if [[ -x "$HOME/.local/bin/hypr-tile-memory.py" ]]; then
      "$HOME/.local/bin/hypr-tile-memory.py" save "$addr" >/dev/null 2>&1 || true
    fi
    cmds+=("dispatch hl.dsp.window.fullscreen_state({ internal = 0, client = 0, action = \"set\", window = \"address:${addr}\" })")
    cmds+=("dispatch hl.dsp.window.move({ workspace = \"special:minimized\", follow = false, window = \"address:${addr}\" })")
  done
  printf '%s ; ' "${cmds[@]}" | sed 's/ ; $//' | xargs -0 -I{} hyprctl --batch "{}" >/dev/null
  exit 0
fi

# Otherwise restore previously hidden windows from special:minimized
if [[ -f "$state_file" ]]; then
  mapfile -t saved_addrs < <(jq -r '.[]' "$state_file" 2>/dev/null || true)
  cmds=()
  for addr in "${saved_addrs[@]}"; do
    in_min="$(jq -r --arg a "$addr" '.[] | select(.address == $a and .workspace.name == "special:minimized") | .address' <<<"$clients_json")"
    if [[ -n "$in_min" ]]; then
      cmds+=("dispatch hl.dsp.window.move({ workspace = ${ws_id}, follow = false, window = \"address:${addr}\" })")
    fi
  done
  rm -f "$state_file"
  if (( ${#cmds[@]} > 0 )); then
    printf '%s ; ' "${cmds[@]}" | sed 's/ ; $//' | xargs -0 -I{} hyprctl --batch "{}" >/dev/null
    if [[ -x "$HOME/.local/bin/hypr-tile-memory.py" ]]; then
      for addr in "${saved_addrs[@]}"; do
        "$HOME/.local/bin/hypr-tile-memory.py" restore "$addr" >/dev/null 2>&1 || true
      done
    fi
  fi
fi
