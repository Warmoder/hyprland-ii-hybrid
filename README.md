# Hyprland + illogical-impulse Windows/Tiling Hybrid Overlay

A modular **Windows 11 + Tiling Hybrid** add-on overlay designed for **Hyprland 0.57+ (Lua config)** on top of **[end-4/dots-hyprland (illogical-impulse)](https://github.com/end-4/dots-hyprland)** and **Quickshell**.

It keeps all customizations isolated in `~/.config/hypr/custom/`, `~/.local/`, and minimal Quickshell overlays so upstream `dots-hyprland` updates remain clean and easy.

---

## Features

### 1. Hybrid Floating + Tiling Window Management (`--hybrid`)
- **Native C++ Aero Snap Plugin (`src/hyprsnap/hyprsnap.cpp`)**:
  - Live translucent OpenGL/RenderPass snap preview (`CRectPassElement` + `CBorderPassElement`) with zero idle overhead (`damageBox`).
  - Drag windows to screen edges/corners to snap into halves, quadrants, or maximize.
  - **Drag-to-tile**: Hold **`Shift`** while dragging a floating window (or drop at bottom-center) to dock it back into tiling (emerald-green preview) with automatic left/right placement.
  - **Drag-to-detach**: Pulling a sole tiled window more than `48px` smoothly detaches it into a properly sized floating window under the cursor.
  - Auto-rebuilds `hyprsnap.so` via `hyprsnap-ensure.sh` whenever `/usr/bin/Hyprland` is updated.
- **Keyboard Aero Snap State Machine (`scripts/hypr-snap.py`)**:
  - Windows 11-style directional transitions (`Super + Arrows`, quadrants with `Super + Alt/Ctrl + Left/Right`, Smart Float `Super + Alt + Space` / `Super + Shift + V`, return to tiling `Super + Backspace`).
  - Pixel-accurate decoration compensation for `hyprbars` (`32px`) and `gaps_in`/`gaps_out`.
- **Window Titlebars (`hyprbars`) + Minimize to `special:minimized`**:
  - Blurred titlebar with 4 action buttons: Close (`✕`), Maximize/Restore (`⛶`), Minimize (`─` / `Super + H`), and Tile/Float toggle (`⊞`).
  - Minimized windows live on `special:minimized` and automatically restore to your current workspace when activated from the Dock or `Win + 1..9`.
- **Per-Window Keyboard Layout (`scripts/per-window-layout.py`)**:
  - Listens directly to Hyprland's `.socket2.sock` event stream to remember layout (`us`/`ua`) per window and restore minimized windows on focus.

### 2. Windows-Style Middle-Button Autoscroll (`--autoscroll`)
- Pure C daemon (`src/win-autoscroll/win-autoscroll.c`) using Linux `evdev` + `uinput`.
- Queries Hyprland's `.socket.sock` directly (`< 50ms`) to stay out of the way in browsers (which already have native autoscroll) and injects smooth 60 Hz high-resolution scroll events (`REL_WHEEL_HI_RES`) in all other apps.

### 3. Glass & Blur Live Tray Controller (`--glass`)
- PyQt6 tray utility (`scripts/glass-tray.py`) with presets and fine-grained sliders for Hyprland blur (`acrylic`, `glass`, `haze`, `aurora`, `xray`), opacity, Kitty, Rofi, Fuzzel, and Quickshell panel transparency.

### 4. Quickshell 2D AppShelf & Dock Overlay (`--quickshell`)
- Native Quickshell 2D searchable App Grid (`AppShelf.qml`, toggled via `Super + D` or the Dock button) and enhanced `Dock` with live `ScreencopyView` window previews.

---

## Requirements

- **Arch Linux** (or compatible distro) with **Hyprland `>= 0.57`** (Lua configuration API)
- **[end-4/dots-hyprland](https://github.com/end-4/dots-hyprland)** (`illogical-impulse` Quickshell setup)
- `hyprbars` plugin (`/usr/lib/libhyprbars.so`, from `hyprland-plugins`)
- Build & runtime tools: `g++`, `gcc`, `pkg-config`, `python3`, `python-pyqt6`, `jq`, `grim`, `slurp`, `wl-clipboard`, `libnotify`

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
| `Super + Alt + ← / →` | Snap Top-Left / Top-Right quadrant |
| `Super + Ctrl + ← / →` | Snap Bottom-Left / Bottom-Right quadrant |
| `Super + Alt + Space` / `Super + Shift + V` | Smart Float / Tile toggle (75% centered) |
| `Super + Backspace` / `Super + Shift + Backspace` | Return window (or all windows) to tiling |
| `Super + H` | Minimize active window to `special:minimized` |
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
