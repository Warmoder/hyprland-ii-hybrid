-- Custom user keybinds (Windows / Ubuntu style additions for end-4/dots-hyprland)
hl.bind("CTRL+SUPER+ALT+Slash", hl.dsp.exec_cmd("xdg-open ~/.config/hypr/custom/keybinds.lua"), {description = "Edit user keybinds"} )

-- Windows/Ubuntu Alt+F4 to close active window
hl.unbind("ALT + F4")
hl.bind("ALT + F4", hl.dsp.window.close(), { description = "Window: Close (Alt+F4)" })

-- Visual Alt+Tab window switcher (with live previews & minimized windows)
hl.bind("ALT + Tab", hl.dsp.exec_cmd("qs -c ii ipc call altTab next"), { description = "Window: Visual Alt+Tab" })
hl.bind("ALT + SHIFT + Tab", hl.dsp.exec_cmd("qs -c ii ipc call altTab prev"), { description = "Window: Visual Alt+Shift+Tab" })

-- Win11 Snap Layouts & Hybrid Workspace Mode & Show Desktop
hl.bind("SUPER + Z", hl.dsp.exec_cmd("qs -c ii ipc call snapLayouts toggle"), { description = "Window: Snap Layouts menu" })
hl.bind("SUPER + ALT + T", hl.dsp.exec_cmd(HOME .. "/.local/bin/hypr-ws-mode.py toggle"), { description = "Workspace: Toggle Float/Tile mode" })
hl.bind("SUPER + SHIFT + D", hl.dsp.exec_cmd(HOME .. "/.local/bin/hypr-show-desktop.sh"), { description = "Window: Show Desktop (minimize/restore all)" })
hl.bind("SUPER + ALT + P", hl.dsp.exec_cmd(HOME .. "/.local/bin/hypr-pin.sh"), { description = "Window: Pin Always-on-Top" })

-- F11 Fullscreen
hl.bind("F11", hl.dsp.window.fullscreen({ mode = "fullscreen", action = "toggle" }), { description = "Window: Fullscreen (F11)" })

-- Smart Float Toggle: exits fullscreen if active, switches to a neat centered floating window (or back to tiled)
local function toggleSmartFloat()
    local w = hl.get_active_window()
    if not w then return end
    if (w.fullscreen and w.fullscreen > 0) or not w.floating then
        hl.dispatch(hl.dsp.exec_cmd(HOME .. "/.local/bin/hypr-snap.py center"))
    else
        hl.dispatch(hl.dsp.window.float({ action = "toggle" }))
    end
end

hl.unbind("SUPER + ALT + Space")
hl.bind("SUPER + ALT + Space", toggleSmartFloat, { description = "Window: Smart Float/Tile (75% centered)" })
hl.bind("SUPER + SHIFT + V", toggleSmartFloat, { description = "Window: Smart Float/Tile (75% centered)" })
hl.bind("SUPER + Backspace", hl.dsp.exec_cmd(HOME .. "/.local/bin/hypr-snap.py tile"), { description = "Window: Return to tiling" })
hl.bind("SUPER + SHIFT + Backspace", hl.dsp.exec_cmd(HOME .. "/.local/bin/hypr-snap.py tile-all"), { description = "Window: Tile all windows on workspace" })

-- Windows Aero Snap keybinds (Win + Left / Right / Up / Down)
hl.unbind("SUPER + Left")
hl.unbind("SUPER + Right")
hl.unbind("SUPER + Up")
hl.unbind("SUPER + Down")

hl.bind("SUPER + Left", hl.dsp.exec_cmd(HOME .. "/.local/bin/hypr-snap.py left"), { description = "Window: Snap Left Half (Aero Snap)" })
hl.bind("SUPER + Right", hl.dsp.exec_cmd(HOME .. "/.local/bin/hypr-snap.py right"), { description = "Window: Snap Right Half (Aero Snap)" })
hl.bind("SUPER + Up", hl.dsp.exec_cmd(HOME .. "/.local/bin/hypr-snap.py up"), { description = "Window: Maximize / Snap Top (Aero Snap)" })
hl.bind("SUPER + Down", hl.dsp.exec_cmd(HOME .. "/.local/bin/hypr-snap.py down"), { description = "Window: Restore / Unmaximize (Aero Snap)" })

-- Minimize window to special:minimized (restorable via Dock click or Win+1..9)
hl.bind("SUPER + H", hl.dsp.exec_cmd(HOME .. "/.local/bin/hypr-minimize.sh"), { description = "Window: Minimize" })

-- Corner / Quadrant Snapping
hl.unbind("CTRL + SUPER + Left")
hl.unbind("CTRL + SUPER + Right")
hl.bind("SUPER + ALT + Left", hl.dsp.exec_cmd(HOME .. "/.local/bin/hypr-snap.py top-left"), { description = "Window: Snap Top-Left (Aero Snap)" })
hl.bind("SUPER + ALT + Right", hl.dsp.exec_cmd(HOME .. "/.local/bin/hypr-snap.py top-right"), { description = "Window: Snap Top-Right (Aero Snap)" })
hl.bind("SUPER + CTRL + Left", hl.dsp.exec_cmd(HOME .. "/.local/bin/hypr-snap.py bottom-left"), { description = "Window: Snap Bottom-Left (Aero Snap)" })
hl.bind("SUPER + CTRL + Right", hl.dsp.exec_cmd(HOME .. "/.local/bin/hypr-snap.py bottom-right"), { description = "Window: Snap Bottom-Right (Aero Snap)" })

-- App Drawer / Shelf (native Quickshell 2D grid) + Rofi Run
hl.unbind("SUPER + D")
hl.bind("SUPER + D", hl.dsp.exec_cmd("qs -c ii ipc call appShelf toggle"), { description = "App Launcher: Visual App Shelf" })
hl.bind("SUPER + R", hl.dsp.exec_cmd("pkill rofi || rofi -show drun"), { description = "App Launcher: Rofi (Run dialog)" })
hl.bind("CTRL + SUPER + Space", hl.dsp.exec_cmd("qs -c ii ipc call appShelf toggle"), { description = "App Launcher: Visual App Shelf" })

-- Screenshots:
-- Disable Super+S scratchpad toggle (conflicts with Win+Shift+S screenshots; Ctrl+Super+S still works)
hl.unbind("SUPER + S")
-- Shift+Print -> Interactive region/window snip (same as Win+Shift+S)
hl.bind("SHIFT + Print", hl.dsp.global("quickshell:regionScreenshot"), { description = "Utilities: Screen snip" })
-- Alt+Print -> Active window screenshot (clipboard + ~/Pictures/Screenshots)
hl.bind("ALT + Print", hl.dsp.exec_cmd(HOME .. "/.local/bin/screenshot.sh window"), { description = "Utilities: Active window screenshot" })
-- Print -> Fullscreen screenshot (clipboard + ~/Pictures/Screenshots + notification)
hl.unbind("Print")
hl.bind("Print", hl.dsp.exec_cmd(HOME .. "/.local/bin/screenshot.sh full"), { locked = true, description = "Utilities: Fullscreen screenshot >> clipboard & file" })

-- Clear entire clipboard (active Wayland clipboard + cliphist history + Quickshell)
hl.bind("SUPER + ALT + V", hl.dsp.exec_cmd(HOME .. "/.local/bin/clear-clipboard.sh"), { description = "Utilities: Clear entire clipboard" })

-- Dock Apps (Win+1..9 launches/focuses pinned Dock app; Ctrl+Win+1..9 switches workspace)
do
    local numberkey = { 10, 11, 12, 13, 14, 15, 16, 17, 18 }
    for i = 1, 9 do
        hl.unbind("SUPER + code:" .. numberkey[i])
        hl.bind("SUPER + code:" .. numberkey[i], hl.dsp.exec_cmd(HOME .. "/.local/bin/dock-launch.py " .. i), { description = "Dock: Launch/Focus app " .. i })
        hl.unbind("CTRL + SUPER + code:" .. numberkey[i])
        hl.bind("CTRL + SUPER + code:" .. numberkey[i], function()
            hl.dispatch(hl.dsp.focus({ workspace = workspace_in_group(i) }))
        end, { description = "Workspace: Focus " .. i })
    end
end

-- Cap hardware volume key at 100% (avoid accidental >100% distortion)
hl.unbind("XF86AudioRaiseVolume")
hl.bind("XF86AudioRaiseVolume", hl.dsp.exec_cmd("wpctl set-volume @DEFAULT_AUDIO_SINK@ 2%+ -l 1.0"), { locked = true, repeating = true })

-- Media Stop (square button)
hl.bind("XF86AudioStop", hl.dsp.exec_cmd("playerctl stop || playerctl pause"), { locked = true, description = "Media: Stop" })
