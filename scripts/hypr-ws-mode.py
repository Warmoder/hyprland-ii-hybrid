#!/usr/bin/env python3
"""Per-workspace Floating / Tiling mode manager for Hyprland."""

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

CONFIG_PATH = Path.home() / ".config/hypr/workspace-modes.json"
DEFAULT_MODES: dict[str, str] = {"1": "float"}


def load_modes() -> dict[str, str]:
    if CONFIG_PATH.is_file():
        try:
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return {str(k): ("float" if v == "float" else "tile") for k, v in data.items()}
        except Exception:
            pass
    return dict(DEFAULT_MODES)


def save_modes(modes: dict[str, str]) -> None:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(modes, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def get_mode(modes: dict[str, str], ws_id: int | str) -> str:
    return modes.get(str(ws_id), "tile")


def hypr_json(cmd: str) -> Any:
    out = subprocess.check_output(["hyprctl", "-j", cmd], text=True, stderr=subprocess.DEVNULL)
    return json.loads(out)


def active_workspace_id() -> int:
    ws = hypr_json("activeworkspace")
    return int(ws.get("id", 1))


def float_workspace_windows(ws_id: int) -> None:
    clients = hypr_json("clients")
    monitors = hypr_json("monitors")
    mon = next((m for m in monitors if (m.get("activeWorkspace") or {}).get("id") == ws_id), None)
    if not mon:
        mon = next((m for m in monitors if m.get("focused")), monitors[0] if monitors else None)
    if not mon:
        return

    scale = float(mon.get("scale") or 1.0)
    transform = int(mon.get("transform") or 0)
    raw_w = mon["height"] if transform in (1, 3, 5, 7) else mon["width"]
    raw_h = mon["width"] if transform in (1, 3, 5, 7) else mon["height"]
    mon_w = raw_w / scale
    mon_h = raw_h / scale
    r_left, r_top, r_right, r_bot = mon.get("reserved", [0, 0, 0, 0])
    ux = float(mon["x"]) + r_left
    uy = float(mon["y"]) + r_top
    uw = mon_w - r_left - r_right
    uh = mon_h - r_top - r_bot

    bar_h = 30
    cw = max(520, round(uw * 0.72))
    ch = max(380, round(uh * 0.76) - bar_h)
    base_x = round(ux + (uw - cw) / 2.0)
    base_y = round(uy + (uh - ch) / 2.0)

    cmds: list[str] = []
    idx = 0
    for c in clients:
        if (c.get("workspace") or {}).get("id") != ws_id:
            continue
        if not c.get("mapped", True) or c.get("hidden", False):
            continue
        addr = c.get("address")
        if not addr:
            continue
        if not c.get("floating", False):
            cmds.append(f'dispatch hl.dsp.window.float({{ action = "enable", window = "address:{addr}" }})')
            ox = base_x + (idx % 5) * 28
            oy = base_y + (idx % 5) * 28
            cmds.append(f'dispatch hl.dsp.window.resize({{ x = {cw}, y = {ch}, relative = false, window = "address:{addr}" }})')
            cmds.append(f'dispatch hl.dsp.window.move({{ x = {ox}, y = {oy}, relative = false, window = "address:{addr}" }})')
            idx += 1

    if cmds:
        subprocess.run(["hyprctl", "--batch", " ; ".join(cmds)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)


def tile_workspace_windows(ws_id: int) -> None:
    clients = hypr_json("clients")
    cmds: list[str] = []
    for c in clients:
        if (c.get("workspace") or {}).get("id") != ws_id:
            continue
        if not c.get("mapped", True):
            continue
        addr = c.get("address")
        if not addr:
            continue
        if int(c.get("fullscreen") or 0) != 0 or int(c.get("fullscreenClient") or 0) != 0:
            cmds.append(f'dispatch hl.dsp.window.fullscreen_state({{ internal = 0, client = 0, action = "set", window = "address:{addr}" }})')
        if c.get("floating", False):
            cmds.append(f'dispatch hl.dsp.window.float({{ action = "disable", window = "address:{addr}" }})')
    if cmds:
        subprocess.run(["hyprctl", "--batch", " ; ".join(cmds)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)


def is_uk_locale() -> bool:
    try:
        cfg_path = Path.home() / ".config/illogical-impulse/config.json"
        if cfg_path.is_file():
            ui = (json.loads(cfg_path.read_text(encoding="utf-8")).get("language") or {}).get("ui", "")
            if ui and ui != "auto":
                return str(ui).startswith("uk")
    except Exception:
        pass
    return os.environ.get("LANG", "").startswith("uk")


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "get"
    modes = load_modes()

    if cmd == "status-json":
        ws_id = active_workspace_id()
        print(json.dumps({"workspace": ws_id, "mode": get_mode(modes, ws_id)}))
        return

    ws_id = int(sys.argv[2]) if len(sys.argv) > 2 else active_workspace_id()

    if cmd == "get":
        print(get_mode(modes, ws_id))
        return

    if cmd == "toggle":
        cur = get_mode(modes, ws_id)
        nxt = "tile" if cur == "float" else "float"
        modes[str(ws_id)] = nxt
        save_modes(modes)

        uk = is_uk_locale()
        if nxt == "tile":
            tile_workspace_windows(ws_id)
            msg = f"Стіл {ws_id}: Тайловий (Tile)" if uk else f"Workspace {ws_id}: Tiling (Tile)"
        else:
            float_workspace_windows(ws_id)
            msg = f"Стіл {ws_id}: Віконний (Float)" if uk else f"Workspace {ws_id}: Floating (Float)"

        subprocess.Popen(
            ["notify-send", "-a", "Hyprland", "-t", "1800", msg],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        subprocess.Popen(
            ["qs", "-c", "ii", "ipc", "call", "wsMode", "refresh"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        print(nxt)
        return

    sys.exit(1)


if __name__ == "__main__":
    main()
