#!/usr/bin/env python3
import json
import os
import subprocess
import sys
import time


def launch_app(app_id: str) -> None:
    app_low = app_id.lower()
    fallback_cmds = {
        "org.kde.dolphin": ["dolphin"],
        "brave-browser": ["brave"],
        "kitty": ["kitty"],
        "antigravity": ["antigravity"],
        "io.missioncenter.missioncenter": ["missioncenter"],
        "trash": ["dolphin", "trash:/"],
    }
    if app_low in fallback_cmds:
        subprocess.Popen(fallback_cmds[app_low], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        subprocess.Popen(["gtk-launch", app_id], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main() -> None:
    if len(sys.argv) < 2:
        return
    try:
        idx = int(sys.argv[1]) - 1
    except ValueError:
        return

    runtime_dir = os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")
    lock_file = os.path.join(runtime_dir, f"dock-launch-{idx}.lock")
    now = time.monotonic()
    try:
        if os.path.exists(lock_file):
            with open(lock_file, "r") as f:
                last_time = float(f.read().strip())
            if now - last_time < 0.15:
                return
    except Exception:
        pass
    try:
        with open(lock_file, "w") as f:
            f.write(str(now))
    except Exception:
        pass

    cfg_path = os.path.expanduser("~/.config/illogical-impulse/config.json")
    try:
        with open(cfg_path, "r") as f:
            cfg = json.load(f)
        pinned = cfg.get("dock", {}).get("pinnedApps", [])
    except Exception:
        pinned = [
            "org.kde.dolphin",
            "brave-browser",
            "kitty",
            "antigravity",
            "io.missioncenter.MissionCenter",
        ]

    if idx < 0 or idx >= len(pinned):
        return

    app_id = pinned[idx]
    app_low = app_id.lower()
    short_id = app_low.split(".")[-1]

    if app_low == "trash":
        launch_app(app_id)
        return

    try:
        clients = json.loads(subprocess.check_output(["hyprctl", "clients", "-j"]).decode())
        active = json.loads(subprocess.check_output(["hyprctl", "activewindow", "-j"]).decode())
        monitors = json.loads(subprocess.check_output(["hyprctl", "monitors", "-j"]).decode())
        active_addr = active.get("address", "")
    except Exception:
        clients = []
        monitors = []
        active_addr = ""

    matching = []
    for c in clients:
        cls = (c.get("class") or "").lower()
        icls = (c.get("initialClass") or "").lower()
        if not cls and not icls:
            continue
        if (
            cls == app_low
            or icls == app_low
            or cls == short_id
            or icls == short_id
            or app_low in cls
            or short_id in cls
        ):
            matching.append(c)

    if matching:
        addrs = [c.get("address") for c in matching]
        if active_addr in addrs and len(matching) > 1:
            next_idx = (addrs.index(active_addr) + 1) % len(matching)
            target = matching[next_idx]
        else:
            target = matching[0]

        target_addr = target.get("address")
        ws_name = (target.get("workspace") or {}).get("name", "")
        cmds = []

        if ws_name == "special:minimized":
            focused_mon = next((m for m in monitors if m.get("focused")), monitors[0] if monitors else None)
            target_ws = (focused_mon.get("activeWorkspace") or {}).get("id", 1) if focused_mon else 1
            if any((m.get("specialWorkspace") or {}).get("name") == "special:minimized" for m in monitors):
                cmds.append('dispatch hl.dsp.workspace.toggle_special("minimized")')
            cmds.append(
                f'dispatch hl.dsp.window.move({{ workspace = {target_ws}, follow = false, window = "address:{target_addr}" }})'
            )

        cmds.append(f'dispatch hl.dsp.focus({{ window = "address:{target_addr}" }})')
        subprocess.run(
            ["hyprctl", "--batch", " ; ".join(cmds)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        if ws_name == "special:minimized":
            tm = os.path.expanduser("~/.local/bin/hypr-tile-memory.py")
            if os.path.isfile(tm):
                subprocess.Popen([tm, "restore", target_addr], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return

    launch_app(app_id)


if __name__ == "__main__":
    main()
