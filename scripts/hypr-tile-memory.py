#!/usr/bin/env python3
"""Remember and restore tiled window side & split sizes across minimize/restore in Hyprland Dwindle."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any


def state_file() -> Path:
    runtime = os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")
    return Path(runtime) / "hypr-tile-memory.json"


def load_state() -> dict[str, Any]:
    p = state_file()
    if p.is_file():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def save_state(data: dict[str, Any]) -> None:
    p = state_file()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def hypr_json(cmd: str) -> Any:
    out = subprocess.check_output(["hyprctl", "-j", cmd], text=True, stderr=subprocess.DEVNULL)
    return json.loads(out)


def find_monitor_for_win(win: dict[str, Any], monitors: list[dict[str, Any]]) -> dict[str, Any] | None:
    mon_id = win.get("monitor")
    return next(
        (m for m in monitors if m.get("id") == mon_id),
        next((m for m in monitors if m.get("focused")), monitors[0] if monitors else None),
    )


def monitor_workarea(mon: dict[str, Any]) -> tuple[float, float, float, float]:
    scale = float(mon.get("scale") or 1.0)
    transform = int(mon.get("transform") or 0)
    raw_w = mon["height"] if transform in (1, 3, 5, 7) else mon["width"]
    raw_h = mon["width"] if transform in (1, 3, 5, 7) else mon["height"]
    mon_w = raw_w / scale
    mon_h = raw_h / scale
    r_left, r_top, r_right, r_bot = mon.get("reserved", [0, 0, 0, 0])
    return (
        float(mon["x"]) + r_left,
        float(mon["y"]) + r_top,
        mon_w - r_left - r_right,
        mon_h - r_top - r_bot,
    )


def norm_addr(addr: str) -> str:
    a = addr.strip()
    return a if a.startswith("0x") else f"0x{a}"


def cmd_save(addr: str) -> None:
    full = norm_addr(addr)
    try:
        clients = hypr_json("clients")
        monitors = hypr_json("monitors")
    except Exception:
        return

    win = next((c for c in clients if c.get("address") == full), None)
    if not win:
        return
    if win.get("floating", False):
        return
    ws = win.get("workspace") or {}
    ws_name = str(ws.get("name", ""))
    if ws_name.startswith("special:"):
        return

    mon = find_monitor_for_win(win, monitors)
    if not mon:
        return
    ux, uy, uw, uh = monitor_workarea(mon)
    at = win.get("at", [0, 0])
    size = win.get("size", [0, 0])
    cx = float(at[0]) + float(size[0]) / 2.0
    cy = float(at[1]) + float(size[1]) / 2.0

    ws_id = ws.get("id")
    siblings = [
        c.get("address")
        for c in clients
        if (c.get("workspace") or {}).get("id") == ws_id
        and c.get("address") != full
        and not c.get("floating", False)
        and c.get("mapped", True)
    ]

    state = load_state()
    state[full] = {
        "ws_id": ws_id,
        "at": [int(at[0]), int(at[1])],
        "size": [int(size[0]), int(size[1])],
        "side_x": "l" if cx < ux + uw / 2.0 else "r",
        "side_y": "t" if cy < uy + uh / 2.0 else "b",
        "siblings": siblings,
    }
    save_state(state)


def cmd_restore(addr: str) -> None:
    full = norm_addr(addr)
    state = load_state()
    entry = state.get(full)
    if not isinstance(entry, dict):
        return

    time.sleep(0.08)

    try:
        clients = hypr_json("clients")
        monitors = hypr_json("monitors")
    except Exception:
        return

    win = next((c for c in clients if c.get("address") == full), None)
    if not win or win.get("floating", False):
        state.pop(full, None)
        save_state(state)
        return

    ws = win.get("workspace") or {}
    ws_id = ws.get("id")
    ws_name = str(ws.get("name", ""))
    if ws_name.startswith("special:"):
        return

    tiled_count = sum(
        1
        for c in clients
        if (c.get("workspace") or {}).get("id") == ws_id
        and not c.get("floating", False)
        and c.get("mapped", True)
    )
    if tiled_count < 2:
        state.pop(full, None)
        save_state(state)
        return

    mon = find_monitor_for_win(win, monitors)
    if not mon:
        return
    ux, uy, uw, uh = monitor_workarea(mon)

    at = win.get("at", [0, 0])
    size = win.get("size", [0, 0])
    cx = float(at[0]) + float(size[0]) / 2.0
    cur_side_x = "l" if cx < ux + uw / 2.0 else "r"
    want_side_x = entry.get("side_x", cur_side_x)

    if cur_side_x != want_side_x:
        subprocess.run(
            ["hyprctl", "dispatch", f'hl.dsp.window.swap({{ direction = "{want_side_x}", window = "address:{full}" }})'],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        time.sleep(0.06)
        try:
            clients = hypr_json("clients")
            win = next((c for c in clients if c.get("address") == full), win)
            size = win.get("size", size)
        except Exception:
            pass

    saved_w, saved_h = entry.get("size", [size[0], size[1]])
    dx = int(saved_w) - int(size[0])
    dy = int(saved_h) - int(size[1])

    # Clamp extreme deltas to avoid collapsing a sibling window
    if abs(dx) > 6 or abs(dy) > 6:
        max_dx = int(uw * 0.45)
        max_dy = int(uh * 0.45)
        dx = max(-max_dx, min(max_dx, dx))
        dy = max(-max_dy, min(max_dy, dy))
        subprocess.run(
            [
                "hyprctl",
                "dispatch",
                f'hl.dsp.window.resize({{ x = {dx}, y = {dy}, relative = true, window = "address:{full}" }})',
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )

    state.pop(full, None)
    save_state(state)


def main() -> None:
    if len(sys.argv) < 3:
        sys.exit(1)
    cmd, addr = sys.argv[1], sys.argv[2]
    if cmd == "save":
        cmd_save(addr)
    elif cmd == "restore":
        cmd_restore(addr)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
