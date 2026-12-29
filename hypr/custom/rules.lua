-- Custom window and layer rules (persists across end-4/dots-hyprland updates)

-- Re-enable window blur globally (overrides no_blur = true in hyprland/rules.lua; paired with xray=true for zero-lag wallpaper blur)
-- glass-tray:blur-scope=all
hl.window_rule({ name = "glass-global-window-blur", match = { class = ".*" }, no_blur = false })
hl.window_rule({ name = "unblur-heavy-apps", match = { class = "^(brave-browser|chromium|google-chrome|antigravity|code)$" }, no_blur = false })
hl.window_rule({ match = { class = "^()$", title = "^()$" }, no_blur = true })
hl.window_rule({ name = "unblur-when-fullscreen", match = { fullscreen = true }, no_blur = true })
hl.window_rule({ name = "unblur-media-players", match = { class = "^(mpv|vlc)$" }, no_blur = true })
hl.window_rule({ name = "glass-tray-sliders", match = { title = "^(Glass & Blur — Точні повзунки)$" }, float = true, center = true, size = {"710", "565"} })

-- Keep Kitty text crisp (Kitty applies its own background_opacity)
hl.window_rule({ match = { class = "^(kitty)$" }, opacity = "1.0 override 0.92 override 1.0 override" })

-- Optional crisp readability override for browser/IDE (toggled from glass-tray)
-- glass-tray:crisp-apps=false
-- hl.window_rule({ name = "glass-crisp-apps", match = { class = "^(brave-browser|chromium|google-chrome|antigravity|code)$" }, opacity = "0.94 override 0.90 override 1.0 override" })

-- Frosted glass blur behind Quickshell panels, top bar, dock, Rofi, and launchers
-- Keep xray = true on persistent layers (bar, dock, popups) so moving mouse or scrolling windows never forces per-frame shader re-blurring
hl.layer_rule({ match = { namespace = "quickshell:.*" }, xray = true })
hl.layer_rule({ match = { namespace = "quickshell:.*" }, blur_popups = false })
hl.layer_rule({ match = { namespace = "quickshell:.*" }, ignore_alpha = 0.02 })

hl.layer_rule({ match = { namespace = "quickshell:background" }, blur = false })
hl.layer_rule({ match = { namespace = "quickshell:screenCorners" }, blur = false })
hl.layer_rule({ match = { namespace = "quickshell:overlay" }, blur = false })
hl.layer_rule({ match = { namespace = "quickshell:overlay" }, ignore_alpha = 1 })
hl.layer_rule({ match = { namespace = "quickshell:lockWindowPusher" }, blur = false })
hl.layer_rule({ match = { namespace = "quickshell:regionSelector" }, blur = false })
hl.layer_rule({ match = { namespace = "quickshell:screenshot" }, blur = false })

hl.layer_rule({ match = { namespace = "quickshell:bar" }, xray = true })
hl.layer_rule({ match = { namespace = "quickshell:bar" }, blur = true })
hl.layer_rule({ match = { namespace = "quickshell:bar" }, blur_popups = true })
hl.layer_rule({ match = { namespace = "quickshell:bar" }, ignore_alpha = 0.02 })

hl.layer_rule({ match = { namespace = "quickshell:dock" }, xray = true })
hl.layer_rule({ match = { namespace = "quickshell:dock" }, blur = true })
hl.layer_rule({ match = { namespace = "quickshell:dock" }, blur_popups = true })
hl.layer_rule({ match = { namespace = "quickshell:dock" }, ignore_alpha = 0.02 })

hl.layer_rule({ match = { namespace = "quickshell:popup" }, blur = true })
hl.layer_rule({ match = { namespace = "quickshell:popup" }, xray = false })
hl.layer_rule({ match = { namespace = "quickshell:popup" }, ignore_alpha = 0.02 })

hl.layer_rule({ match = { namespace = "quickshell:mediaControls" }, blur = true })
hl.layer_rule({ match = { namespace = "quickshell:mediaControls" }, xray = true })
hl.layer_rule({ match = { namespace = "quickshell:mediaControls" }, ignore_alpha = 0.02 })

-- Transient modal/launcher overlays only blur dynamically while open
hl.layer_rule({ match = { namespace = "quickshell:session" }, blur = true })
hl.layer_rule({ match = { namespace = "quickshell:session" }, xray = false })
hl.layer_rule({ match = { namespace = "quickshell:session" }, ignore_alpha = 0 })

hl.layer_rule({ match = { namespace = "quickshell:appShelf" }, blur = true })
hl.layer_rule({ match = { namespace = "quickshell:appShelf" }, xray = false })
hl.layer_rule({ match = { namespace = "quickshell:appShelf" }, ignore_alpha = 0.02 })

hl.layer_rule({ match = { namespace = "quickshell:altTab" }, blur = true })
hl.layer_rule({ match = { namespace = "quickshell:altTab" }, xray = false })
hl.layer_rule({ match = { namespace = "quickshell:altTab" }, ignore_alpha = 0.02 })

hl.layer_rule({ match = { namespace = "quickshell:snapLayouts" }, blur = true })
hl.layer_rule({ match = { namespace = "quickshell:snapLayouts" }, xray = false })
hl.layer_rule({ match = { namespace = "quickshell:snapLayouts" }, ignore_alpha = 0.02 })

hl.layer_rule({ match = { namespace = "quickshell:desktop" }, blur = false })

hl.layer_rule({ match = { namespace = "rofi" }, blur = true })
hl.layer_rule({ match = { namespace = "rofi" }, ignore_alpha = 0.5 })
hl.layer_rule({ match = { namespace = "rofi" }, xray = false })

hl.layer_rule({ match = { namespace = "launcher" }, blur = true })
hl.layer_rule({ match = { namespace = "launcher" }, ignore_alpha = 0.5 })
hl.layer_rule({ match = { namespace = "launcher" }, xray = false })
