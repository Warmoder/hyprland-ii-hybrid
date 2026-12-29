-- Custom general config (persists across end-4/dots-hyprland updates)

-- Display scale: 1.1
hl.monitor({
    output = "",
    mode = "highrr",
    position = "auto",
    scale = 1.0,
})

hl.config({
    input = {
        kb_layout = "us,ua",
        kb_variant = ",winkeysenhanced",
        kb_options = "grp:alt_shift_toggle,grp:win_space_toggle",
        numlock_by_default = true,
        repeat_delay = 500,
        repeat_rate = 25,
        -- Windows 10/11 Enhance Pointer Precision curve tuned for ~1000 DPI at calmer speed
        sensitivity = 0.0,
        accel_profile = "custom 0.25 0.0000 0.2048 0.4386 0.7467 1.0548 1.3629 1.8308 2.2988 2.7668 3.2348 3.7028 4.1707 4.6387 5.1067 5.5747 6.0427 6.7902 7.7573 8.7244 9.6916 10.6587",
        touchpad = {
            natural_scroll = true,
            disable_while_typing = true,
            clickfinger_behavior = true,
            scroll_factor = 0.85,
        },
    },
    misc = {
        font_family = "Ubuntu",
    },
    binds = {
        drag_center_window = false,
        drag_threshold = 8,
    },
    general = {
        border_size = 0,
        gaps_in = 1,
        gaps_out = 2,
        extend_border_grab_area = 6,
        snap = {
            enabled = true,
            window_gap = 12,
            monitor_gap = 12,
            respect_gaps = true,
        },
        col = {
            active_border = "rgba(44474f77)",
            inactive_border = "rgba(1a1b2033)",
        },
    },
    animations = {
        enabled = true,
    },
    dwindle = {
        smart_resizing = true,
    },
    xwayland = {
        force_zero_scaling = true,
    },
    render = {
        new_render_scheduling = true,
        direct_scanout = 2,
    },
    decoration = {
        rounding = 24,
        active_opacity = 0.92,
        inactive_opacity = 0.88,
        fullscreen_opacity = 1.0,
        dim_inactive = true,
        dim_strength = 0.08,
        shadow = {
            enabled = true,
            range = 10,
            render_power = 3,
            offset = {0, 2},
            color = "rgba(00000024)",
        },
        glow = {
            enabled = false,
            range = 12,
            render_power = 3,
            color = "rgba(d8f0ff48)",
            color_inactive = "rgba(ffffff18)",
        },
        blur = {
            enabled = true,
            variant = 0,
            xray = true,
            special = false,
            new_optimizations = true,
            size = 8,
            passes = 2,
            noise = 0.050,
            contrast = 1.05,
            brightness = 1.05,
            vibrancy = 0.20,
            vibrancy_darkness = 0.25,
            popups = false,
            popups_ignorealpha = 0.6,
            input_methods = false,
            ignore_opacity = true,
            acrylic = {
                refraction = 18,
                bulb = 40,
                clarity = 0.12,
                aberration = 0.024,
                tint = "rgba(12182640)",
            },
            glass = {
                refraction = 14,
                size = 32,
                roughness = 0.80,
            },
            haze = {
                intensity = 0.38,
                iridescence = 0.75,
            },
            aurora = {
                speed = 1,
                intensity = 0.35,
            },
        },
    },
})

-- Hyprsnap Aero Snap Plugin (mouse-drag snap with preview + smooth tiling detach)
pcall(function()
    hl.plugin.load(HOME .. "/.local/lib/hyprsnap.so")
end)

-- Optional: keep a specific laptop touchpad on adaptive curve while external mice use the Windows EPP custom curve
-- Replace the device name with your touchpad from `hyprctl devices`:
-- hl.device({
--     name = "your-touchpad-device-name",
--     sensitivity = 0.25,
--     accel_profile = "adaptive",
-- })

pcall(function()
    hl.plugin.load(HOME .. "/.local/lib/libhyprbars.so")
    hl.config({
        plugin = {
            hyprbars = {
                enabled = true,
                bar_height = 30,
                bar_color = "rgba(18192099)",
                bar_blur = true,
                bar_blur_pct = 85,
                ["col.text"] = "rgba(f5f5f5ff)",
                bar_text_size = 11,
                bar_text_font = "Ubuntu",
                bar_text_align = "center",
                bar_buttons_alignment = "right",
                bar_button_padding = 6,
                bar_padding = 10,
                bar_precedence_over_border = false,
                bar_part_of_window = true,
                on_double_click = HOME .. "/.local/bin/hypr-titlebar-toggle.sh",
            }
        }
    })

    if hl.plugin and hl.plugin.hyprbars then
        -- Close button (Subtle Red Glass Pill)
        hl.plugin.hyprbars.add_button({
            bg_color = "rgba(e0525244)",
            fg_color = "rgba(ffd6d6ff)",
            size = 20,
            icon = "✕",
            action = "hyprctl dispatch 'hl.dsp.window.close()'",
        })
        -- Maximize/Restore button (Subtle Glass Pill)
        hl.plugin.hyprbars.add_button({
            bg_color = "rgba(ffffff18)",
            fg_color = "rgba(eceff4ff)",
            size = 20,
            icon = "□",
            action = HOME .. "/.local/bin/hypr-titlebar-toggle.sh",
        })
        -- Minimize button (Subtle Glass Pill)
        hl.plugin.hyprbars.add_button({
            bg_color = "rgba(ffffff18)",
            fg_color = "rgba(eceff4ff)",
            size = 20,
            icon = "─",
            action = HOME .. "/.local/bin/hypr-minimize.sh",
        })
        -- Tile/Float toggle button (Subtle Teal Glass Pill)
        hl.plugin.hyprbars.add_button({
            bg_color = "rgba(34d39933)",
            fg_color = "rgba(a7f3d0ff)",
            size = 20,
            icon = "⊞",
            action = HOME .. "/.local/bin/hypr-snap.py tile-toggle",
        })
        -- Pin Always-on-Top button (Subtle Blue Glass Pill)
        hl.plugin.hyprbars.add_button({
            bg_color = "rgba(60a5fa33)",
            fg_color = "rgba(bfdbfeff)",
            size = 20,
            icon = "◆",
            action = HOME .. "/.local/bin/hypr-pin.sh",
        })
    end
end)
