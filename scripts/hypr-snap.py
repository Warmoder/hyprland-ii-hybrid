#!/usr/bin/env python3
"""Windows 11 style Aero Snap and titlebar maximize/restore helper for Hyprland."""

import json
import os
import subprocess
import sys
import time
from typing import Any


TOL = 18
MINIMIZE_SCRIPT = os.path.expanduser("~/.local/bin/hypr-minimize.sh")


def hypr_batch_json(commands: list[str]) -> list[Any]:
    out = subprocess.check_output(
        ["hyprctl", "-j", "--batch", " ; ".join(commands)],
        text=True,
    )
    decoder = json.JSONDecoder()
    objs: list[Any] = []
    idx = 0
    length = len(out)
    while idx < length:
        while idx < length and out[idx].isspace():
            idx += 1
        if idx >= length:
            break
        obj, idx = decoder.raw_decode(out, idx)
        objs.append(obj)
    return objs


def hypr_batch_dispatch(commands: list[str]) -> None:
    if not commands:
        return
    subprocess.run(
        ["hyprctl", "--batch", " ; ".join(commands)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )


def get_window_decorations(addr: str) -> set[str]:
    try:
        out = subprocess.check_output(
            ["hyprctl", "-j", "decorations", f"address:{addr}"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        if not out or out == "none":
            return set()
        data = json.loads(out)
        if isinstance(data, list):
            return {
                str(item.get("decorationName", ""))
                for item in data
                if isinstance(item, dict)
            }
    except Exception:
        pass
    return {"Border", "Hyprbar"}


def parse_css_gap(opt: dict[str, Any], default: int) -> tuple[int, int, int, int]:
    css = opt.get("css")
    if isinstance(css, str) and css.strip():
        try:
            vals = [int(float(v)) for v in css.split()]
            if len(vals) == 1:
                v = vals[0]
                return (v, v, v, v)
            if len(vals) == 2:
                return (vals[0], vals[1], vals[0], vals[1])
            if len(vals) == 3:
                return (vals[0], vals[1], vals[2], vals[1])
            if len(vals) >= 4:
                return (vals[0], vals[1], vals[2], vals[3])
        except ValueError:
            pass
    val = int(opt.get("int", default)) if isinstance(opt, dict) else default
    return (val, val, val, val)


def parse_opt_int(opt: Any, default: int) -> int:
    if isinstance(opt, dict) and "int" in opt:
        return int(opt["int"])
    return default


def parse_opt_bool(opt: Any, default: bool) -> bool:
    if isinstance(opt, dict) and "bool" in opt:
        return bool(opt["bool"])
    return default


def near_rect(actual: tuple[float, float, float, float], target: tuple[int, int, int, int]) -> bool:
    return all(abs(actual[i] - target[i]) <= TOL for i in range(4))


def compute_slots(
    mon: dict[str, Any],
    gap_out: tuple[int, int, int, int],
    gap_in: tuple[int, int, int, int],
) -> dict[str, tuple[int, int, int, int]]:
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

    got, gor, gob, gol = gap_out
    git, gir, gib, gil = gap_in

    x0 = ux + gol
    y0 = uy + got
    x1 = ux + uw - gor
    y1 = uy + uh - gob

    mid_x = round((x0 + x1) / 2.0)
    mid_y = round((y0 + y1) / 2.0)

    lx0 = round(x0)
    lx1 = round(mid_x - gir)
    rx0 = round(mid_x + gil)
    rx1 = round(x1)

    ty0 = round(y0)
    ty1 = round(mid_y - gib)
    by0 = round(mid_y + git)
    by1 = round(y1)

    full_x = round(x0)
    full_w = round(x1) - full_x
    full_y = round(y0)
    full_h = round(y1) - full_y

    cw = max(480, round(uw * 0.76))
    ch = max(360, round(uh * 0.78))
    cx = round(ux + (uw - cw) / 2.0)
    cy = round(uy + (uh - ch) / 2.0)

    w70 = round((x1 - x0 - gir) * 0.70)
    w30 = round((x1 - x0 - gir) - w70)
    r30_x0 = round(x0 + w70 + gir)
    r70_x0 = round(x0 + w30 + gir)

    third_w = round((x1 - x0 - 2 * gir) / 3.0)
    t2_x0 = round(x0 + third_w + gir)
    t3_x0 = round(t2_x0 + third_w + gir)
    t3_w = round(x1) - t3_x0

    return {
        "left": (lx0, full_y, lx1 - lx0, full_h),
        "right": (rx0, full_y, rx1 - rx0, full_h),
        "left-70": (lx0, full_y, w70, full_h),
        "right-30": (r30_x0, full_y, w30, full_h),
        "left-30": (lx0, full_y, w30, full_h),
        "right-70": (r70_x0, full_y, w70, full_h),
        "third-left": (lx0, full_y, third_w, full_h),
        "third-center": (t2_x0, full_y, third_w, full_h),
        "third-right": (t3_x0, full_y, t3_w, full_h),
        "two-thirds-left": (lx0, full_y, round(t3_x0 - gir - lx0), full_h),
        "two-thirds-right": (t2_x0, full_y, round(x1 - t2_x0), full_h),
        "top": (full_x, ty0, full_w, ty1 - ty0),
        "bottom": (full_x, by0, full_w, by1 - by0),
        "top-left": (lx0, ty0, lx1 - lx0, ty1 - ty0),
        "top-right": (rx0, ty0, rx1 - rx0, ty1 - ty0),
        "bottom-left": (lx0, by0, lx1 - lx0, by1 - by0),
        "bottom-right": (rx0, by0, rx1 - rx0, by1 - by0),
        "center": (cx, cy, cw, ch),
    }


def apply_slot(
    addr: str,
    win: dict[str, Any],
    slot: tuple[int, int, int, int],
    border: int,
    bar_h: int,
) -> None:
    sx, sy, sw, sh = slot
    cx = int(sx + border)
    cy = int(sy + border + bar_h)
    cw = max(120, int(sw - 2 * border))
    ch = max(80, int(sh - 2 * border - bar_h))

    fs = int(win.get("fullscreen") or 0)
    fsc = int(win.get("fullscreenClient") or 0)
    is_floating = bool(win.get("floating", False))

    cmds: list[str] = []
    if fs != 0 or fsc != 0:
        cmds.append(
            f'dispatch hl.dsp.window.fullscreen_state({{ internal = 0, client = 0, action = "set", window = "address:{addr}" }})'
        )
    if not is_floating:
        cmds.append(
            f'dispatch hl.dsp.window.float({{ action = "enable", window = "address:{addr}" }})'
        )
    cmds.append(
        f'dispatch hl.dsp.window.resize({{ x = {cw}, y = {ch}, relative = false, window = "address:{addr}" }})'
    )
    cmds.append(
        f'dispatch hl.dsp.window.move({{ x = {cx}, y = {cy}, relative = false, window = "address:{addr}" }})'
    )
    hypr_batch_dispatch(cmds)


def set_tiled_state(addr: str, win: dict[str, Any]) -> list[str]:
    fs = int(win.get("fullscreen") or 0)
    fsc = int(win.get("fullscreenClient") or 0)
    is_floating = bool(win.get("floating", False))
    cmds: list[str] = []
    if fs != 0 or fsc != 0:
        cmds.append(
            f'dispatch hl.dsp.window.fullscreen_state({{ internal = 0, client = 0, action = "set", window = "address:{addr}" }})'
        )
    if is_floating:
        cmds.append(
            f'dispatch hl.dsp.window.float({{ action = "disable", window = "address:{addr}" }})'
        )
    return cmds


def set_fullscreen_mode(addr: str, mode: int) -> None:
    hypr_batch_dispatch(
        [
            f'dispatch hl.dsp.window.fullscreen_state({{ internal = {mode}, client = {mode}, action = "set", window = "address:{addr}" }})'
        ]
    )


def restore_from_maximized(
    addr: str,
    win: dict[str, Any],
    clients: list[dict[str, Any]],
    slots: dict[str, tuple[int, int, int, int]],
    border: int,
    bar_h: int,
) -> None:
    is_floating = bool(win.get("floating", False))
    if not is_floating:
        ws_id = (win.get("workspace") or {}).get("id")
        ws_windows = sum(
            1
            for c in clients
            if (c.get("workspace") or {}).get("id") == ws_id and c.get("mapped", True)
        )
        if ws_windows <= 1:
            apply_slot(addr, win, slots["center"], border, bar_h)
            return
    set_fullscreen_mode(addr, 0)


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(0)
    action = sys.argv[1]

    try:
        results = hypr_batch_json(
            [
                "activewindow",
                "monitors",
                "clients",
                "getoption general:gaps_out",
                "getoption general:gaps_in",
                "getoption general:border_size",
                "getoption plugin:hyprbars:bar_height",
                "getoption plugin:hyprbars:bar_part_of_window",
            ]
        )
    except Exception:
        sys.exit(0)

    if len(results) < 8:
        sys.exit(0)

    win, monitors, clients, opt_go, opt_gi, opt_border, opt_barh, opt_bar_part = results[:8]
    if not isinstance(win, dict) or not win.get("address"):
        sys.exit(0)

    addr = str(win["address"])
    mon_id = win.get("monitor")
    mon = next(
        (m for m in monitors if m.get("id") == mon_id),
        next((m for m in monitors if m.get("focused")), monitors[0] if monitors else None),
    )
    if not mon:
        sys.exit(0)

    decos = get_window_decorations(addr)
    has_border = "Border" in decos
    has_bar = "Hyprbar" in decos
    bar_part = parse_opt_bool(opt_bar_part, True)

    border = parse_opt_int(opt_border, 1) if has_border else 0
    bar_h = parse_opt_int(opt_barh, 0) if (has_bar and bar_part) else 0

    gap_out = parse_css_gap(opt_go, 5)
    gap_in = parse_css_gap(opt_gi, 4)
    slots = compute_slots(mon, gap_out, gap_in)

    at = win.get("at", [0, 0])
    size = win.get("size", [0, 0])
    outer_rect = (
        float(at[0]) - border,
        float(at[1]) - border - bar_h,
        float(size[0]) + 2 * border,
        float(size[1]) + 2 * border + bar_h,
    )

    is_floating = bool(win.get("floating", False))
    fs = int(win.get("fullscreen") or 0)
    fsc = int(win.get("fullscreenClient") or 0)
    effective_fs = max(fs, fsc)

    zone = None
    if is_floating and effective_fs == 0:
        for name in (
            "left",
            "right",
            "top-left",
            "top-right",
            "bottom-left",
            "bottom-right",
            "top",
            "bottom",
            "center",
        ):
            if near_rect(outer_rect, slots[name]):
                zone = name
                break

    if action == "tile":
        hypr_batch_dispatch(set_tiled_state(addr, win))
        return

    if action == "tile-toggle":
        if effective_fs != 0 or is_floating:
            hypr_batch_dispatch(set_tiled_state(addr, win))
        else:
            apply_slot(addr, win, slots["center"], border, bar_h)
        return

    if action == "tile-all":
        ws_id = (win.get("workspace") or {}).get("id")
        cmds: list[str] = []
        for c in clients:
            if (c.get("workspace") or {}).get("id") == ws_id and c.get("mapped", True):
                c_addr = str(c.get("address") or "")
                if c_addr:
                    cmds.extend(set_tiled_state(c_addr, c))
        hypr_batch_dispatch(cmds)
        return

    if action in ("tile-left", "tile-right"):
        hypr_batch_dispatch(set_tiled_state(addr, win))
        time.sleep(0.06)
        try:
            new_win = json.loads(subprocess.check_output(["hyprctl", "-j", "activewindow"], text=True))
            if new_win.get("address") == addr and not new_win.get("floating", False):
                mid_x = float(mon["x"]) + float(mon.get("width", 1920)) / float(mon.get("scale") or 1.0) / 2.0
                win_cx = float(new_win["at"][0]) + float(new_win["size"][0]) / 2.0
                if action == "tile-left" and win_cx > mid_x:
                    hypr_batch_dispatch([f'dispatch hl.dsp.window.swap({{ direction = "l", window = "address:{addr}" }})'])
                elif action == "tile-right" and win_cx < mid_x:
                    hypr_batch_dispatch([f'dispatch hl.dsp.window.swap({{ direction = "r", window = "address:{addr}" }})'])
        except Exception:
            pass
        return

    if action == "titlebar-toggle":
        if effective_fs == 2:
            set_fullscreen_mode(addr, 0)
        elif effective_fs == 1:
            restore_from_maximized(addr, win, clients, slots, border, bar_h)
        else:
            set_fullscreen_mode(addr, 1)
        return

    if action == "maximize":
        set_fullscreen_mode(addr, 1)
        return

    if action in slots:
        apply_slot(addr, win, slots[action], border, bar_h)
        return

    if action == "left":
        if effective_fs == 0 and zone == "top-right":
            apply_slot(addr, win, slots["top-left"], border, bar_h)
        elif effective_fs == 0 and zone == "bottom-right":
            apply_slot(addr, win, slots["bottom-left"], border, bar_h)
        elif effective_fs == 0 and zone == "right":
            apply_slot(addr, win, slots["center"], border, bar_h)
        else:
            apply_slot(addr, win, slots["left"], border, bar_h)
        return

    if action == "right":
        if effective_fs == 0 and zone == "top-left":
            apply_slot(addr, win, slots["top-right"], border, bar_h)
        elif effective_fs == 0 and zone == "bottom-left":
            apply_slot(addr, win, slots["bottom-right"], border, bar_h)
        elif effective_fs == 0 and zone == "left":
            apply_slot(addr, win, slots["center"], border, bar_h)
        else:
            apply_slot(addr, win, slots["right"], border, bar_h)
        return

    if action == "up":
        if effective_fs == 0 and zone == "left":
            apply_slot(addr, win, slots["top-left"], border, bar_h)
        elif effective_fs == 0 and zone == "right":
            apply_slot(addr, win, slots["top-right"], border, bar_h)
        elif effective_fs == 0 and zone == "bottom-left":
            apply_slot(addr, win, slots["left"], border, bar_h)
        elif effective_fs == 0 and zone == "bottom-right":
            apply_slot(addr, win, slots["right"], border, bar_h)
        elif effective_fs != 1:
            set_fullscreen_mode(addr, 1)
        return

    if action == "down":
        if effective_fs == 2:
            set_fullscreen_mode(addr, 0)
        elif effective_fs == 1:
            restore_from_maximized(addr, win, clients, slots, border, bar_h)
        elif zone == "top-left":
            apply_slot(addr, win, slots["left"], border, bar_h)
        elif zone == "top-right":
            apply_slot(addr, win, slots["right"], border, bar_h)
        elif zone == "left":
            apply_slot(addr, win, slots["bottom-left"], border, bar_h)
        elif zone == "right":
            apply_slot(addr, win, slots["bottom-right"], border, bar_h)
        elif zone in ("bottom-left", "bottom-right", "top", "bottom") or not is_floating:
            apply_slot(addr, win, slots["center"], border, bar_h)
        elif os.path.isfile(MINIMIZE_SCRIPT):
            subprocess.run([MINIMIZE_SCRIPT], check=False)
        return


if __name__ == "__main__":
    main()
