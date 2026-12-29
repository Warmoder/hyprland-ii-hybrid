# Hyprland + illogical-impulse Windows/Tiling Hybrid Overlay

A modular **Windows 11 + Tiling Hybrid** add-on overlay designed for **Hyprland 0.57+ (Lua config)** on top of **[end-4/dots-hyprland (illogical-impulse)](https://github.com/end-4/dots-hyprland)** and **Quickshell**.

It keeps all customizations isolated in `~/.config/hypr/custom/`, `~/.local/`, and minimal Quickshell overlays so upstream `dots-hyprland` updates remain clean and easy.

---

## Features

### 1. Hybrid Floating + Tiling Window Management (`--hybrid`)
- **Native C++ Aero Snap Plugin (`src/hyprsnap/hyprsnap.cpp` v1.1.0)**:
  - Live translucent OpenGL/RenderPass snap preview (`CRectPassElement` + `CBorderPassElement`) with zero idle overhead (`damageBox`).
  - **Smart foreground tucking**: clicking or explicitly focusing (`Dock`, `Alt+Tab`, `Win+1..9`) a tiled window tucked behind an unpinned floating window automatically hides the overlapping float to `special:minimized`, bringing the tiled window straight to the foreground. Hover (`follow_mouse`), pinned Always-on-Top (`◆`) windows, and modal dialogs are left untouched.
  - **Drag-to-tile**: Hold **`Shift`** while dragging a floating window (or drop at bottom-center) to dock it back into tiling (emerald-green preview) with automatic left/right placement.
  - **Drag-to-detach**: Pulling a sole tiled window more than `48px` smoothly detaches it into a properly sized floating window under the cursor.
  - Auto-rebuilds both `hyprsnap.so` and `libhyprbars.so` via `hyprsnap-ensure.sh` whenever `/usr/bin/Hyprland` is updated.
- **Enhanced `hyprbars` C++ Titlebars (`src/hyprbars/`)**:
  - Compact translucent glass titlebars (`30px`) with 5 subtle glass buttons: Close (`✕`), Maximize/Restore (`□`), Minimize (`─` / `Super + H`), Tile/Float (`⊞`), and **Always-on-Top Pin (`◆` / `Super + Alt + P`)**.
  - Native **`plugin:hyprbars:bar_blur_pct` (`0–100%`)** slider control and proper **`decoration:blur:xray`** optimization (`needsPrecomputeBlur` instead of constant live re-blurring).
- **Per-Workspace Float / Tile Mode (`scripts/hypr-ws-mode.py`)**:
  - Independent mode per workspace (`~/.config/hypr/workspace-modes.json`; defaults to `Workspace 1 = float`, others `tile`).
  - New windows on `float` workspaces open centered with a `+28px` cascade offset.
- **Keyboard Aero Snap State Machine (`scripts/hypr-snap.py`)**:
  - Windows 11-style transitions (`Super + Arrows`, quadrants, `50/50`, `70/30`, `30/70`, 3 columns, `tile-left` / `tile-right` / `tile-all`, Smart Float `Super + Alt + Space` / `Super + Shift + V`).
- **Show Desktop (`scripts/hypr-show-desktop.sh`) & Clear Clipboard (`scripts/clear-clipboard.sh`)**:
  - Toggle minimizing/restoring all windows on the active workspace (`Super + Shift + D` or Dock button).
  - Clear active Wayland clipboard, primary selection, and `cliphist` history in one press (`Super + Alt + V`).
- **Per-Window Keyboard Layout (`scripts/per-window-layout.py`)**:
  - Listens directly to Hyprland's `.socket2.sock` event stream to remember layout (`us`/`ua`) per window, auto-float new windows on `float` workspaces, and restore minimized windows on focus.

### 2. Windows-Style Middle-Button Autoscroll (`--autoscroll`)
- Pure C daemon (`src/win-autoscroll/win-autoscroll.c`) using Linux `evdev` + `uinput`.
- Queries Hyprland's `.socket.sock` directly (`< 50ms`) to stay out of the way in browsers and injects smooth 60 Hz high-resolution scroll events (`REL_WHEEL_HI_RES`) in all other apps.

### 3. Glass & Blur Live Tray Controller (`--glass`)
- PyQt6 tray utility (`scripts/glass-tray.py`) with:
  - Live **titlebar opacity (`0–100%`)** and **titlebar blur (`0–100%`)** sliders + tray presets.
  - Optimized zero-idle-GPU static glass shaders (`Kawase`, `Frost`, `Acrylic`, `Aurora Static`) and 7 clean presets (from `Crystal 15%` to `Eco 0% GPU`).
  - Built-in Quickshell UI language switcher (`en_US` / `uk_UA` / `auto`).

### 4. Quickshell Hybrid Overlays & Localization (`--quickshell`)
- **Top Bar Mode & Snap Button (`WorkspaceModeToggle.qml`)**: live `Float`/`Tile` pill + quick `Snap Layouts` trigger.
- **Win11 Snap Layouts (`SnapLayouts.qml`, `Super + Z`)**: visual selector (`50/50`, `70/30`, `30/70`, 3 columns, 4 quadrants, tiling actions) with keyboard shortcuts (`1–9`, `T`, `C`, `M`, `Esc`).
- **Visual `Alt + Tab` (`AltTab.qml`)**: live `ScreencopyView` previews, workspace/`Min` badges, live typing filter, and close via middle-click or `Delete`.
- **Desktop Icons & Context Menu (`DesktopIcons.qml`)**: renders `~/Desktop` files and `.desktop` entries with real icons/localized names, inline rename, move to Trash (`gio trash`), New Folder/File, Terminal here, Dolphin, Float/Tile toggle, and Wallpaper picker.
- **2D AppShelf (`AppShelf.qml`, `Super + D`) & Enhanced Dock (`Dock.qml` / `DockApps.qml`)**: click active window to minimize, Show Desktop button, `Minimize` in context menu, live previews.
- **Bilingual (`en_US` / `uk_UA`)**: respects Quickshell `Translation.tr(...)` and system locale (`auto` defaults to `en_US` on English systems); includes expanded `translations/uk_UA.json`.

---

## Requirements

- **Arch Linux** (or compatible distro) with **Hyprland `>= 0.57`** (Lua configuration API)
- **[end-4/dots-hyprland](https://github.com/end-4/dots-hyprland)** (`illogical-impulse` Quickshell setup)
- Build & runtime tools: `g++`, `gcc`, `pkg-config`, `python3`, `python-pyqt6`, `jq`, `grim`, `slurp`, `wl-clipboard`, `libnotify`, `glib2` (`gio`)

---

## Installation

```bash
git clone https://github.com/Warmoder/hyprland-ii-hybrid.git
cd hyprland-ii-hybrid
chmod +x install.sh uninstall.sh

# Install all modules (backs up existing files to ~/.cache/hyprland-ii-hybrid-backups/)
./install.sh --all

# Or install selectively:
./install.sh --hybrid --quickshell
```

### Uninstall

```bash
./uninstall.sh
```

---

## Keybinds Cheat Sheet

| Shortcut | Action |
| :--- | :--- |
| `Super + ← / → / ↑ / ↓` | Aero Snap (halves, quadrants, maximize, restore, minimize) |
| `Super + Z` | Open Win11 Snap Layouts overlay (`1–9`, `T`, `C`, `M`) |
| `Super + Alt + ← / →` | Snap Top-Left / Top-Right quadrant |
| `Super + Ctrl + ← / →` | Snap Bottom-Left / Bottom-Right quadrant |
| `Super + Alt + Space` / `Super + Shift + V` | Smart Float / Tile toggle (75% centered) |
| `Super + Alt + T` | Toggle current workspace `Float` / `Tile` mode |
| `Super + Backspace` / `Super + Shift + Backspace` | Return window (or all windows) to tiling |
| `Super + H` | Minimize active window to `special:minimized` |
| `Super + Alt + P` | Pin window Always-on-Top (`◆`) |
| `Super + Shift + D` | Show Desktop (minimize / restore workspace windows) |
| `Alt + Tab` / `Alt + Shift + Tab` | Visual window switcher with live previews & filter |
| `Super + Alt + V` | Clear entire clipboard (`wl-copy` + `cliphist`) |
| `Super + 1..9` | Launch / focus / cycle pinned Dock app |
| `Ctrl + Super + 1..9` | Switch to workspace `1..9` |
| `Super + D` / `Ctrl + Super + Space` | Toggle Quickshell 2D AppShelf |
| `Shift + Drag` (floating window) | Dock window back into tiling with live green preview |

---

## Credits & Attribution

This project is an **independent add-on overlay** built on top of amazing open-source work:

- **[end-4/dots-hyprland (illogical-impulse)](https://github.com/end-4/dots-hyprland)** — base Hyprland Lua configuration structure, Quickshell (`ii`) desktop shell, Material You theming, and Dock architecture.
- **[Hyprland](https://github.com/hyprwm/Hyprland)** & **[hyprland-plugins (`hyprbars`)](https://github.com/hyprwm/hyprland-plugins)** by **Vaxry** and contributors — compositor, Lua API, and titlebar plugin.
- **[Quickshell](https://quickshell.outfoxxed.me/)** — Qt6/QML Wayland shell framework.

Licensed under the **GNU General Public License v3.0** (see [LICENSE](LICENSE)) to stay fully compatible with `end-4/dots-hyprland` and `Hyprland`.
