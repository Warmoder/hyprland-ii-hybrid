#!/usr/bin/env python3
"""Backend helper for Quickshell Windows-style Desktop Icons (grid positions, Home/Trash, batch actions)."""

import configparser
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

STATE_PATH = Path.home() / ".config/hypr/desktop-icons.json"
DESKTOP_DIR = Path.home() / "Desktop"
TRASH_FILES_DIR = Path.home() / ".local/share/Trash/files"


def load_state() -> dict[str, Any]:
    default = {"showHome": True, "showTrash": True, "positions": {}}
    if STATE_PATH.is_file():
        try:
            data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                default["showHome"] = bool(data.get("showHome", True))
                default["showTrash"] = bool(data.get("showTrash", True))
                pos = data.get("positions", {})
                if isinstance(pos, dict):
                    default["positions"] = {
                        str(k): [int(v[0]), int(v[1])]
                        for k, v in pos.items()
                        if isinstance(v, list) and len(v) == 2
                    }
        except Exception:
            pass
    return default


def save_state(state: dict[str, Any]) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def is_uk_locale() -> bool:
    try:
        cfg = Path.home() / ".config/illogical-impulse/config.json"
        if cfg.is_file():
            ui = (json.loads(cfg.read_text(encoding="utf-8")).get("language") or {}).get("ui", "")
            if ui and ui != "auto":
                return str(ui).startswith("uk")
    except Exception:
        pass
    return os.environ.get("LANG", "").startswith("uk")


def trash_has_items() -> bool:
    if not TRASH_FILES_DIR.is_dir():
        return False
    try:
        return any(TRASH_FILES_DIR.iterdir())
    except Exception:
        return False


def cmd_list(max_rows: int) -> None:
    max_rows = max(1, max_rows)
    DESKTOP_DIR.mkdir(parents=True, exist_ok=True)
    state = load_state()
    positions: dict[str, list[int]] = state["positions"]
    uk = is_uk_locale()

    raw_items: list[dict[str, Any]] = []
    if state["showHome"]:
        raw_items.append({
            "id": "__HOME__",
            "name": "Home",
            "displayName": "Домашня" if uk else "Home",
            "path": str(Path.home()),
            "icon": "user-home",
            "isDir": True,
            "isVirtual": True,
            "isTrash": False,
            "isHome": True,
            "isDesktop": False,
        })
    if state["showTrash"]:
        full = trash_has_items()
        raw_items.append({
            "id": "__TRASH__",
            "name": "Trash",
            "displayName": "Кошик" if uk else "Trash",
            "path": "trash:/",
            "icon": "user-trash-full" if full else "user-trash",
            "isDir": False,
            "isVirtual": True,
            "isTrash": True,
            "isHome": False,
            "isDesktop": False,
        })

    for p in sorted(DESKTOP_DIR.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
        if p.name.startswith("."):
            continue
        disp = p.name
        icon = "folder" if p.is_dir() else "text-x-generic"
        if p.suffix == ".desktop":
            icon = "application-x-executable"
            cp = configparser.ConfigParser(interpolation=None)
            try:
                cp.read(p, encoding="utf-8")
                if cp.has_section("Desktop Entry"):
                    if uk:
                        disp = cp.get("Desktop Entry", "Name[uk]", fallback=cp.get("Desktop Entry", "Name", fallback=p.name))
                    else:
                        disp = cp.get("Desktop Entry", "Name", fallback=p.name)
                    icon = cp.get("Desktop Entry", "Icon", fallback=icon)
            except Exception:
                pass
        raw_items.append({
            "id": p.name,
            "name": p.name,
            "displayName": disp,
            "path": str(p),
            "icon": icon,
            "isDir": p.is_dir(),
            "isVirtual": False,
            "isTrash": False,
            "isHome": False,
            "isDesktop": p.suffix == ".desktop",
        })

    valid_ids = {it["id"] for it in raw_items}
    changed = False

    # Prune deleted entries
    for k in list(positions.keys()):
        if k not in valid_ids:
            del positions[k]
            changed = True

    occupied: set[tuple[int, int]] = set()
    for it in raw_items:
        pos = positions.get(it["id"])
        if pos is not None:
            c, r = max(0, pos[0]), max(0, min(max_rows - 1, pos[1]))
            if (c, r) not in occupied:
                it["col"], it["row"] = c, r
                occupied.add((c, r))
                continue
        # Find next free slot top-to-bottom
        c, r = 0, 0
        while (c, r) in occupied:
            r += 1
            if r >= max_rows:
                r = 0
                c += 1
        it["col"], it["row"] = c, r
        positions[it["id"]] = [c, r]
        occupied.add((c, r))
        changed = True

    if changed:
        save_state(state)

    print(json.dumps({
        "showHome": state["showHome"],
        "showTrash": state["showTrash"],
        "items": raw_items,
    }, ensure_ascii=False))


def cmd_save_positions(payload: str) -> None:
    state = load_state()
    updates = json.loads(payload)
    if isinstance(updates, dict):
        for k, v in updates.items():
            if isinstance(v, list) and len(v) == 2:
                state["positions"][str(k)] = [max(0, int(v[0])), max(0, int(v[1]))]
        save_state(state)


def cmd_toggle_system(which: str) -> None:
    state = load_state()
    if which == "home":
        state["showHome"] = not state["showHome"]
    elif which == "trash":
        state["showTrash"] = not state["showTrash"]
    save_state(state)


def cmd_trash(paths: list[str]) -> None:
    real_paths = [p for p in paths if p and not p.startswith("trash:") and os.path.exists(p) and p != str(Path.home())]
    if real_paths:
        subprocess.run(["gio", "trash", *real_paths], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)


def cmd_empty_trash() -> None:
    subprocess.run(["gio", "trash", "--empty"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)


def cmd_move_into(target_dir: str, paths: list[str]) -> None:
    if not target_dir or not os.path.isdir(target_dir):
        return
    target = Path(target_dir).resolve()
    for p in paths:
        if not p or p.startswith("trash:") or p == str(Path.home()):
            continue
        src = Path(p)
        if not src.exists():
            continue
        if src.resolve() == target:
            continue
        dst = target / src.name
        if dst.exists():
            continue
        try:
            shutil.move(str(src), str(dst))
        except Exception:
            pass


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(1)
    cmd = sys.argv[1]
    if cmd == "list":
        rows = int(sys.argv[2]) if len(sys.argv) > 2 else 8
        cmd_list(rows)
    elif cmd == "save-positions" and len(sys.argv) > 2:
        cmd_save_positions(sys.argv[2])
    elif cmd == "toggle-system" and len(sys.argv) > 2:
        cmd_toggle_system(sys.argv[2])
    elif cmd == "trash":
        cmd_trash(sys.argv[2:])
    elif cmd == "empty-trash":
        cmd_empty_trash()
    elif cmd == "move-into" and len(sys.argv) > 3:
        cmd_move_into(sys.argv[2], sys.argv[3:])
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
