#!/usr/bin/env python3
import json
import os
import socket
import subprocess
import time


def get_socket2_path():
    xdg = os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")
    sig = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE")
    if sig:
        p = f"{xdg}/hypr/{sig}/.socket2.sock"
        if os.path.exists(p):
            return p
    hypr_dir = f"{xdg}/hypr"
    if os.path.isdir(hypr_dir):
        for entry in sorted(os.listdir(hypr_dir), reverse=True):
            p = os.path.join(hypr_dir, entry, ".socket2.sock")
            if os.path.exists(p):
                return p
    return None


def hypr_sock_json(ctrl_sock_path, cmd):
    if not ctrl_sock_path or not os.path.exists(ctrl_sock_path):
        return None
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(1.0)
            s.connect(ctrl_sock_path)
            s.sendall(cmd.encode("utf-8"))
            chunks = []
            while True:
                chunk = s.recv(65536)
                if not chunk:
                    break
                chunks.append(chunk)
        return json.loads(b"".join(chunks).decode("utf-8", errors="replace"))
    except Exception:
        return None


def restore_if_minimized(ctrl_sock_path, addr_hex):
    clients = hypr_sock_json(ctrl_sock_path, "j/clients")
    if not isinstance(clients, list):
        return
    full_addr = f"0x{addr_hex}"
    target = next((c for c in clients if c.get("address") == full_addr), None)
    if not target:
        return
    if (target.get("workspace") or {}).get("name") != "special:minimized":
        return

    monitors = hypr_sock_json(ctrl_sock_path, "j/monitors")
    target_ws = 1
    minimized_open = False
    if isinstance(monitors, list) and monitors:
        focused_mon = next((m for m in monitors if m.get("focused")), monitors[0])
        ws_id = (focused_mon.get("activeWorkspace") or {}).get("id")
        if isinstance(ws_id, int) and ws_id > 0:
            target_ws = ws_id
        minimized_open = any(
            (m.get("specialWorkspace") or {}).get("name") == "special:minimized"
            for m in monitors
        )

    cmds = []
    if minimized_open:
        cmds.append('dispatch hl.dsp.workspace.toggle_special("minimized")')
    cmds.append(
        f'dispatch hl.dsp.window.move({{ workspace = {target_ws}, follow = false, window = "address:{full_addr}" }})'
    )
    cmds.append(f'dispatch hl.dsp.focus({{ window = "address:{full_addr}" }})')
    subprocess.Popen(
        ["hyprctl", "--batch", " ; ".join(cmds)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def get_initial_state():
    win_addr = ""
    layout_idx = 0
    try:
        out = subprocess.check_output(["hyprctl", "activewindow", "-j"], stderr=subprocess.DEVNULL).decode()
        data = json.loads(out)
        addr = data.get("address", "")
        if addr.startswith("0x"):
            win_addr = addr[2:]
    except Exception:
        pass
    try:
        out = subprocess.check_output(["hyprctl", "devices", "-j"], stderr=subprocess.DEVNULL).decode()
        data = json.loads(out)
        keyboards = data.get("keyboards", [])
        main_kbd = next((k for k in keyboards if k.get("main")), None)
        if not main_kbd:
            main_kbd = next((k for k in keyboards if "active_keymap" in k), None)
        if main_kbd and "Ukrainian" in main_kbd.get("active_keymap", ""):
            layout_idx = 1
    except Exception:
        pass
    return win_addr, layout_idx


def main():
    window_layouts = {}
    current_win, current_layout = get_initial_state()
    if current_win:
        window_layouts[current_win] = current_layout
    ignore_layout_until = 0.0

    while True:
        sock_path = get_socket2_path()
        if not sock_path:
            time.sleep(1)
            continue
        ctrl_sock_path = os.path.join(os.path.dirname(sock_path), ".socket.sock")
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
                s.connect(sock_path)
                f = s.makefile("r", encoding="utf-8", errors="replace")
                for line in f:
                    line = line.strip()
                    if line.startswith("activewindowv2>>"):
                        addr = line.split(">>", 1)[1].strip()
                        if addr.startswith("0x"):
                            addr = addr[2:]
                        if not addr or addr == ",":
                            continue
                        restore_if_minimized(ctrl_sock_path, addr)
                        current_win = addr
                        target = window_layouts.get(addr, 0)
                        window_layouts[addr] = target
                        if target != current_layout:
                            current_layout = target
                            ignore_layout_until = time.monotonic() + 0.20
                            subprocess.Popen(
                                ["hyprctl", "switchxkblayout", "all", str(target)],
                                stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL,
                            )
                    elif line.startswith("activelayout>>"):
                        payload = line.split(">>", 1)[1]
                        if "," in payload:
                            _, layout_name = payload.rsplit(",", 1)
                            new_idx = 1 if "Ukrainian" in layout_name else 0
                            current_layout = new_idx
                            if time.monotonic() >= ignore_layout_until and current_win:
                                window_layouts[current_win] = new_idx
                    elif line.startswith("closewindow>>"):
                        addr = line.split(">>", 1)[1].strip()
                        if addr.startswith("0x"):
                            addr = addr[2:]
                        window_layouts.pop(addr, None)
        except Exception:
            time.sleep(1)


if __name__ == "__main__":
    main()
