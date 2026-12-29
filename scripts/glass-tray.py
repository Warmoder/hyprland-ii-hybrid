#!/usr/bin/env python3
"""System tray controller for Hyprland glass/blur/effects and Quickshell panels."""

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QPointF, Qt, QTimer
from PyQt6.QtGui import QAction, QColor, QCursor, QIcon, QLinearGradient, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QSlider,
    QSystemTrayIcon,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

HOME = Path.home()
HYPR_GENERAL = HOME / ".config/hypr/custom/general.lua"
HYPR_RULES = HOME / ".config/hypr/custom/rules.lua"
HYPR_COLORS = HOME / ".config/hypr/hyprland/colors.lua"
KITTY_CONF = HOME / ".config/kitty/kitty.conf"
APPLYCOLOR_SH = HOME / ".config/quickshell/ii/scripts/colors/applycolor.sh"
II_CONFIG = HOME / ".config/illogical-impulse/config.json"
ROFI_CONF = HOME / ".config/rofi/config.rasi"
FUZZEL_FILES = [
    HOME / ".config/fuzzel/fuzzel_theme.ini",
    HOME / ".config/matugen/templates/fuzzel/fuzzel_theme.ini",
]

PANEL_PRESETS = [
    ("░░░░░   5% · Фул скло (макс.)", 5, 0.88),
    ("░░░░░  12% · Кришталеве", 12, 0.85),
    ("▓░░░░  22% · Чуть щільніше", 22, 0.82),
    ("▓░░░░  30% · Ще чуть", 30, 0.80),
    ("▓▓░░░  35% · Як Ubuntu ★", 35, 0.78),
    ("▓▓░░░  42% · Легке тонування", 42, 0.76),
    ("▓▓▓░░  50% · Половина", 50, 0.74),
    ("▓▓▓░░  62% · Чуть більше", 62, 0.71),
    ("▓▓▓▓░  72% · Ще чуть", 72, 0.69),
    ("▓▓▓▓░  82% · Щільне 82% ★", 82, 0.66),
    ("▓▓▓▓▓  92% · Майже суцільні", 92, 0.58),
    ("█████ 100% · Суцільні", 100, 0.48),
]

CONTENT_PRESETS = [
    ("10% · Повітряні картки (макс. скло)", 0.90),
    ("15% · Легке скло", 0.85),
    ("22% · Як Ubuntu ★", 0.78),
    ("32% · Збалансовані", 0.68),
    ("45% · Щільніші", 0.55),
    ("65% · Насичені", 0.35),
    ("100% · Суцільні картки й віджети", 0.00),
]

WINDOW_PRESETS = [
    (5, "░░░░░   5% · Ультра-привид (макс. скло)"),
    (10, "░░░░░  10% · Привид (ультра-скло)"),
    (20, "░░░░░  20% · Напівневидимка"),
    (30, "░░░░░  30% · Кришталь екстрим"),
    (40, "░░░░░  40% · Мега-скло"),
    (48, "░░░░░  48% · Майже половина"),
    (55, "░░░░░  55% · Фул скло"),
    (62, "▓░░░░  62% · Дуже прозорі"),
    (68, "▓░░░░  68% · Чуть щільніше"),
    (74, "▓▓░░░  74% · Ще чуть"),
    (78, "▓▓▓░░  78% · Комфортна середина"),
    (82, "▓▓▓▓░  82% · Як Ubuntu ★"),
    (86, "▓▓▓▓░  86% · Чуть більше"),
    (90, "▓▓▓▓░  90% · Ще чуть"),
    (94, "▓▓▓▓▓  94% · Майже суцільні"),
    (97, "▓▓▓▓▓  97% · Ледь прозорі"),
    (100, "█████ 100% · Суцільні"),
]

INACTIVE_GAP_PRESETS = [
    (0, "Без різниці (0%)"),
    (4, "Легке згасання (-4%) ★"),
    (8, "Помітне (-8%)"),
    (14, "Контрастне (-14%)"),
    (20, "Сильне приглушення (-20%)"),
]

DIM_PRESETS = [
    ("Вимкнено (0%)", False, 0.05),
    ("Легке (5%) ★", True, 0.05),
    ("Помірне (12%)", True, 0.12),
    ("Виразне (22%)", True, 0.22),
]

# (label, enabled, size, passes, vibrancy, brightness, contrast, noise, xray)
BLUR_PRESETS = [
    ("░░░░░  1 · Ледь помітний (3/1, xray — макс. FPS)", True, 3, 1, 0.18, 0.80, 0.92, 0.000, True),
    ("▓░░░░  2 · Повітряний (5/1, xray)", True, 5, 1, 0.22, 0.80, 0.93, 0.004, True),
    ("▓░░░░  3 · Легкий Eco (6/2, xray — плавно)", True, 6, 2, 0.25, 0.78, 0.94, 0.008, True),
    ("▓▓░░░  4 · Оптимальний ★ (8/2, xray — без лагів)", True, 8, 2, 0.30, 0.78, 0.94, 0.010, True),
    ("▓▓▓░░  5 · Середній баланс (10/2, xray)", True, 10, 2, 0.36, 0.78, 0.95, 0.012, True),
    ("▓▓▓░░  6 · Широке скло (12/2, xray)", True, 12, 2, 0.42, 0.80, 0.96, 0.012, True),
    ("▓▓▓▓░  7 · Густий матовий (10/3, xray)", True, 10, 3, 0.45, 0.80, 0.96, 0.015, True),
    ("▓▓▓▓░  8 · Глибокий оксамит (14/3, xray)", True, 14, 3, 0.50, 0.82, 0.97, 0.015, True),
    ("▓▓▓▓▓  9 · Ультра макс. (18/3, xray)", True, 18, 3, 0.56, 0.84, 0.98, 0.016, True),
    ("⚡ Live 1 · Живий Crisp (8/2, live — від мережі)", True, 8, 2, 0.32, 0.78, 0.94, 0.010, False),
    ("⚡ Live 2 · Живий Ubuntu Deep (14/3, live — макс.)", True, 14, 3, 0.50, 0.82, 0.96, 0.015, False),
    ("○ Вимкнути блюр (лише прозорість)", False, 8, 2, 0.30, 0.78, 0.94, 0.010, True),
]

VIBRANCY_PRESETS = [
    ("0.00 · Нейтральне", 0.00),
    ("0.18 · Спокійне", 0.18),
    ("0.30 · Стандарт ★", 0.30),
    ("0.45 · Соковите", 0.45),
    ("0.65 · Яскраве скло", 0.65),
    ("0.85 · Максимум", 0.85),
]

NOISE_PRESETS = [
    ("0.000 · Гладке скло", 0.000),
    ("0.010 · Тонка фактура ★", 0.010),
    ("0.025 · Матове скло", 0.025),
    ("0.045 · Зернисте", 0.045),
]

BRIGHTNESS_PRESETS = [
    ("0.55 · Глибоке димчасте скло", 0.55),
    ("0.68 · Темніше (топ для світлих шпалер)", 0.68),
    ("0.78 · Збалансоване димчасте ★", 0.78),
    ("0.90 · М'яке", 0.90),
    ("1.00 · Без затемнення", 1.00),
    ("1.10 · Яскраве", 1.10),
]

BLUR_SCOPES = [
    ("Усі вікна + панелі", "all"),
    ("Панелі + Kitty (без браузера/IDE)", "no-browsers"),
    ("Лише панелі (Top bar, Dock, Rofi)", "panels-only"),
]

ROUNDING_PRESETS = [
    ("0 px · Прямі кути", 0),
    ("6 px · Акуратні", 6),
    ("12 px · Сучасні", 12),
    ("18 px · Стандарт ★", 18),
    ("24 px · М'які", 24),
]

GAPS_PRESETS = [
    ("0 / 0 · Без відступів", 0, 0),
    ("2 / 3 · Компактні", 2, 3),
    ("4 / 5 · Стандарт ★", 4, 5),
    ("8 / 10 · Повітряні", 8, 10),
    ("12 / 14 · Широкі", 12, 14),
]

BORDER_PRESETS = [
    ("0 px · Без рамки", 0),
    ("1 px · Тонка ★", 1),
    ("2 px · Чітка", 2),
    ("3 px · Товста", 3),
]

BLUR_VARIANT_NAMES = {
    0: "Kawase",
    1: "Frost",
    2: "Ripple",
    3: "Drops",
    4: "Water",
    5: "Fluid",
    6: "Prism",
    7: "Heat",
    8: "Acrylic",
    9: "Aurora",
    10: "Haze",
}

# (label, variant_id, subblock, sub_updates, clarity_tag, speed_tag)
BLUR_VARIANTS = [
    ("Kawase · Класичне матове скло (найшвидший) ★", 0, None, {}, None, None),
    ("Frost · Тонкий кришталь (оптимізований)", 1, "glass", {"refraction": "8", "size": "18", "roughness": "0.65"}, None, None),
    ("Acrylic · Гладке скло (без спотворень)", 8, "acrylic", {"refraction": "8", "bulb": "18", "clarity": "0.18", "aberration": "0.000", "tint": '"rgba(14182230)"'}, 0.18, None),
    ("Aurora Static · М'який відтінок (0% idle GPU)", 9, "aurora", {"speed": "0", "intensity": "0.22"}, None, 0.0),
]

# (label, enabled, range, render_power, color, color_inactive)
GLOW_PRESETS = [
    ("○ Вимкнено (0% GPU) ★", False, 10, 3, '"rgba(d8f0ff38)"', '"rgba(ffffff14)"'),
    ("💎 Тонкий білий контур", True, 8, 3, '"rgba(ffffff40)"', '"rgba(ffffff14)"'),
    ("❄️ Холодний лід", True, 10, 3, '"rgba(cfe8ff44)"', '"rgba(ffffff14)"'),
    ("🌌 Бірюзовий акцент", True, 10, 3, '{ colors = { "rgba(34d39948)", "rgba(60a5fa48)" }, angle = 45 }', '"rgba(ffffff14)"'),
]

# (label, style_key, active_border_or_none, inactive_border_or_none)
BORDER_STYLE_PRESETS = [
    ("🎨 Стандарт · Тема шпалер", "theme", None, None),
    ("💎 Білий кристал", "crystal", '{ colors = { "rgba(ffffff88)", "rgba(ffffff2e)" }, angle = 135 }', '"rgba(ffffff1a)"'),
    ("❄️ Холодний метал", "cold-metal", '{ colors = { "rgba(cfe8ff88)", "rgba(60a5fa55)" }, angle = 45 }', '"rgba(ffffff1e)"'),
    ("🌌 Неон Аврора", "aurora", '{ colors = { "rgba(45f0b888)", "rgba(8a63ff77)" }, angle = 45 }', '"rgba(ffffff22)"'),
]

# Smooth overall gradation ladder:
# (label, panel_pct, content_tr, win_pct, blur_preset, rounding, scope, aero_cfg)
# aero_cfg: (variant, glow_enabled, glow_range, glow_color, border_style_key, border_size) | None
QUICK_PROFILES = [
    ("💎 Кришталь 15% (панелі 12% · вікна 60% · 6/2 xray)", 12, 0.85, 60, BLUR_PRESETS[2], 18, "all", None),
    ("✨ Легке скло 35% ★ (панелі 35% · вікна 82% · 8/2 xray)", 35, 0.78, 82, BLUR_PRESETS[3], 18, "all", None),
    ("🌗 Збалансоване 60% (панелі 58% · вікна 86% · 8/2 xray)", 58, 0.72, 86, BLUR_PRESETS[3], 16, "all", None),
    ("🌑 Щільне темне 82% ★ (панелі 82% · вікна 90% · 10/2 xray)", 82, 0.66, 90, BLUR_PRESETS[4], 16, "all", None),
    ("🪟 Гладкий Acrylic (панелі 35% · вікна 85% · Acrylic xray)", 35, 0.78, 85, BLUR_PRESETS[3], 18, "all", (8, False, 10, '"rgba(d8f0ff38)"', "crystal", 1)),
    ("⬛ Суцільне 100% (без прозорості й блюру)", 100, 0.48, 100, BLUR_PRESETS[11], 12, "panels-only", (0, False, 10, '"rgba(d8f0ff38)"', "theme", 0)),
    ("⚡ Еко 0% GPU (прозорість без блюру — макс. батарея)", 35, 0.78, 82, BLUR_PRESETS[11], 18, "panels-only", (0, False, 10, '"rgba(d8f0ff38)"', "theme", None)),
]


def find_lua_block(text: str, name: str) -> tuple[int, int] | None:
    """Return (start_idx_of_brace, end_idx_exclusive) for `<name> = { ... }`."""
    m = re.search(rf"\b{re.escape(name)}\s*=\s*\{{", text)
    if not m:
        return None
    brace_start = text.find("{", m.start())
    depth = 0
    for idx in range(brace_start, len(text)):
        ch = text[idx]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return brace_start, idx + 1
    return None


def iter_top_level_lines(block_body: str):
    """Yield (line, at_block_top_level) tracking relative brace depth inside a block."""
    depth = 0
    for line in block_body.splitlines(keepends=True):
        yield line, depth == 1
        depth += line.count("{") - line.count("}")


def _split_lua_kv(line: str) -> tuple[str, str, str, bool, str] | None:
    """Parse a single-line `key = value[,]` entry, ignoring multi-line sub-block openers."""
    if line.count("{") != line.count("}"):
        return None
    eol = "\n" if line.endswith("\n") else ""
    raw = line.rstrip("\r\n")
    m = re.match(r"^(\s*)([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+)$", raw)
    if not m:
        return None
    rhs = m.group(3).rstrip()
    had_comma = rhs.endswith(",")
    if had_comma:
        rhs = rhs[:-1].strip()
    return m.group(1), m.group(2), rhs, had_comma, eol


def extract_block_values(text: str, block_name: str) -> dict[str, str]:
    span = find_lua_block(text, block_name)
    if not span:
        return {}
    body = text[span[0] : span[1]]
    values: dict[str, str] = {}
    for line, is_top in iter_top_level_lines(body):
        if not is_top:
            continue
        parsed = _split_lua_kv(line)
        if parsed:
            _, key, val, _, _ = parsed
            values[key] = val
    return values


def patch_lua_block_file(path: Path, block_name: str, updates: dict[str, str]) -> None:
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    span = find_lua_block(text, block_name)
    if not span:
        return
    body = text[span[0] : span[1]]
    new_lines: list[str] = []
    for line, is_top in iter_top_level_lines(body):
        if is_top:
            parsed = _split_lua_kv(line)
            if parsed and parsed[1] in updates:
                indent, key, _, had_comma, eol = parsed
                line = f"{indent}{key} = {updates[key]}{',' if had_comma else ''}{eol}"
        new_lines.append(line)
    updated_block = "".join(new_lines)
    updated = text[: span[0]] + updated_block + text[span[1] :]
    if updated != text:
        path.write_text(updated, encoding="utf-8")


def replace_regex(path: Path, pattern: str, replacement: str, flags: int = 0) -> None:
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    updated, count = re.subn(pattern, replacement, text, flags=flags)
    if count and updated != text:
        path.write_text(updated, encoding="utf-8")


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")


def reload_hyprland() -> None:
    subprocess.run(["hyprctl", "reload", "config-only"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def reload_kitty() -> None:
    try:
        out = subprocess.check_output(["pgrep", "-x", "kitty"], text=True)
    except subprocess.CalledProcessError:
        return
    for line in out.splitlines():
        if line.strip().isdigit():
            try:
                os.kill(int(line.strip()), signal.SIGUSR1)
            except OSError:
                pass


def content_tr_for_panel_pct(pct: int) -> float:
    """Smoothly interpolate Quickshell contentTransparency across 0..100% panel opacity."""
    if pct >= 100:
        return 0.48
    if pct <= 10:
        return 0.86
    # Maps 10% -> 0.86 down to 95% -> 0.56 cleanly
    return round(max(0.54, min(0.88, 0.89 - 0.0034 * pct)), 2)


def read_sys_info() -> tuple[str, str]:
    try:
        raw_profile = Path("/sys/firmware/acpi/platform_profile").read_text(encoding="utf-8").strip()
        power_profile = {"low-power": "power-saver"}.get(raw_profile, raw_profile)
    except Exception:
        power_profile = "unknown"

    try:
        scx_state = Path("/sys/kernel/sched_ext/state").read_text(encoding="utf-8").strip()
        if scx_state == "enabled":
            ops = Path("/sys/kernel/sched_ext/root/ops").read_text(encoding="utf-8").strip()
            scx_name = ops.split("_")[0] if ops else "enabled"
        else:
            scx_name = "off"
    except Exception:
        scx_name = "off"

    return power_profile, scx_name


def read_blur_scope() -> str:
    if not HYPR_RULES.is_file():
        return "all"
    text = HYPR_RULES.read_text(encoding="utf-8")
    m = re.search(r"--\s*glass-tray:blur-scope=([a-z-]+)", text)
    return m.group(1) if m else "all"


def read_crisp_apps() -> bool:
    if not HYPR_RULES.is_file():
        return False
    text = HYPR_RULES.read_text(encoding="utf-8")
    m = re.search(r"--\s*glass-tray:crisp-apps=(true|false)", text)
    return (m.group(1) == "true") if m else False


def read_theme_borders() -> tuple[str, str]:
    default_active = '"rgba(47464877)"'
    default_inactive = '"rgba(1b1b1d33)"'
    if not HYPR_COLORS.is_file():
        return default_active, default_inactive
    col_vals = extract_block_values(HYPR_COLORS.read_text(encoding="utf-8"), "col")
    return (
        col_vals.get("active_border", default_active),
        col_vals.get("inactive_border", default_inactive),
    )


def _norm_lua_expr(expr: str) -> str:
    return re.sub(r"\s+", "", expr.strip().lower())


def _parse_rgba_alpha_pct(val: str, default: int = 60) -> int:
    m = re.search(r"rgba\([0-9a-fA-F]{6}([0-9a-fA-F]{2})\)", str(val))
    if not m:
        return default
    return round(int(m.group(1), 16) / 255.0 * 100)


def read_state() -> dict:
    general_text = HYPR_GENERAL.read_text(encoding="utf-8") if HYPR_GENERAL.is_file() else ""

    gen_vals = extract_block_values(general_text, "general")
    col_vals = extract_block_values(general_text, "col")
    anim_vals = extract_block_values(general_text, "animations")
    dec_vals = extract_block_values(general_text, "decoration")
    sh_vals = extract_block_values(general_text, "shadow")
    glow_vals = extract_block_values(general_text, "glow")
    blur_vals = extract_block_values(general_text, "blur")
    acrylic_vals = extract_block_values(general_text, "acrylic")
    aurora_vals = extract_block_values(general_text, "aurora")
    bars_vals = extract_block_values(general_text, "hyprbars")

    def as_float(d: dict[str, str], k: str, default: float) -> float:
        try:
            return float(d[k])
        except Exception:
            return default

    def as_int(d: dict[str, str], k: str, default: int) -> int:
        try:
            return int(float(d[k]))
        except Exception:
            return default

    def as_bool(d: dict[str, str], k: str, default: bool) -> bool:
        v = d.get(k)
        return (v == "true") if v in ("true", "false") else default

    active_op = as_float(dec_vals, "active_opacity", 0.82)
    inactive_op = as_float(dec_vals, "inactive_opacity", 0.78)
    win_pct = round(active_op * 100)
    inactive_gap = 4 if win_pct == 100 else max(0, round((active_op - inactive_op) * 100))

    cur_active_border = col_vals.get("active_border", '"rgba(47464877)"')
    border_style = "theme"
    for _lbl, skey, act_expr, _inact_expr in BORDER_STYLE_PRESETS:
        if act_expr is not None and _norm_lua_expr(cur_active_border) == _norm_lua_expr(act_expr):
            border_style = skey
            break

    cfg = read_json(II_CONFIG)
    tr = cfg.get("appearance", {}).get("transparency", {})
    if not tr.get("enable", False):
        panel_pct = 100
    else:
        panel_pct = round((1.0 - float(tr.get("backgroundTransparency", 0.45))) * 100)
    content_tr = round(float(tr.get("contentTransparency", 0.78)), 2)

    bar_cfg = cfg.get("bar", {})
    dock_cfg = cfg.get("dock", {})
    power_profile, scx_name = read_sys_info()

    return {
        "win_pct": win_pct,
        "inactive_gap": inactive_gap,
        "panel_pct": panel_pct,
        "content_tr": content_tr,
        "blur_enabled": as_bool(blur_vals, "enabled", True),
        "blur_variant": as_int(blur_vals, "variant", 0),
        "blur_acrylic_clarity": round(as_float(acrylic_vals, "clarity", 0.45), 2),
        "blur_aurora_speed": round(as_float(aurora_vals, "speed", 0.0), 1),
        "blur_xray": as_bool(blur_vals, "xray", True),
        "blur_size": as_int(blur_vals, "size", 8),
        "blur_passes": as_int(blur_vals, "passes", 2),
        "blur_vibrancy": round(as_float(blur_vals, "vibrancy", 0.30), 2),
        "blur_brightness": round(as_float(blur_vals, "brightness", 1.00), 2),
        "blur_contrast": round(as_float(blur_vals, "contrast", 0.92), 2),
        "blur_noise": round(as_float(blur_vals, "noise", 0.010), 3),
        "blur_scope": read_blur_scope(),
        "crisp_apps": read_crisp_apps(),
        "rounding": as_int(dec_vals, "rounding", 18),
        "gaps_in": as_int(gen_vals, "gaps_in", 4),
        "gaps_out": as_int(gen_vals, "gaps_out", 5),
        "border_size": as_int(gen_vals, "border_size", 1),
        "border_style": border_style,
        "glow_enabled": as_bool(glow_vals, "enabled", False),
        "glow_color": glow_vals.get("color", '"rgba(d8f0ff48)"'),
        "dim_inactive": as_bool(dec_vals, "dim_inactive", True),
        "dim_strength": round(as_float(dec_vals, "dim_strength", 0.05), 2),
        "shadow_enabled": as_bool(sh_vals, "enabled", True),
        "animations_enabled": as_bool(anim_vals, "enabled", True),
        "hyprbars_enabled": as_bool(bars_vals, "enabled", True),
        "hyprbars_blur": as_bool(bars_vals, "bar_blur", True),
        "hyprbars_blur_pct": max(0, min(100, as_int(bars_vals, "bar_blur_pct", 85 if as_bool(bars_vals, "bar_blur", True) else 0))),
        "hyprbars_opacity": _parse_rgba_alpha_pct(bars_vals.get("bar_color", '"rgba(18192099)"'), 60),
        "bar_floating": int(bar_cfg.get("cornerStyle", 0)) == 1,
        "bar_bottom": bool(bar_cfg.get("bottom", False)),
        "bar_borderless": bool(bar_cfg.get("borderless", False)),
        "bar_autohide": bool(bar_cfg.get("autoHide", {}).get("enable", False)),
        "dock_pinned": bool(dock_cfg.get("pinnedOnStartup", False)),
        "dock_hover": bool(dock_cfg.get("hoverToReveal", True)),
        "dock_mono": bool(dock_cfg.get("monochromeIcons", True)),
        "power_profile": power_profile,
        "scx_name": scx_name,
    }


def create_tray_icon(blur_enabled: bool, panel_pct: int) -> QIcon:
    pix = QPixmap(64, 64)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)

    grad = QLinearGradient(QPointF(8, 8), QPointF(56, 56))
    if blur_enabled:
        grad.setColorAt(0.0, QColor(140, 215, 255, 225))
        grad.setColorAt(1.0, QColor(80, 130, 235, 210))
    else:
        grad.setColorAt(0.0, QColor(145, 145, 155, 200))
        grad.setColorAt(1.0, QColor(85, 85, 95, 200))

    p.setBrush(grad)
    p.setPen(QPen(QColor(255, 255, 255, 215), 3))
    p.drawRoundedRect(10, 12, 34, 34, 9, 9)

    p.setBrush(QColor(24, 28, 38, 175))
    p.setPen(QPen(QColor(255, 255, 255, 190), 2.5))
    p.drawRoundedRect(20, 22, 34, 30, 8, 8)

    p.setPen(QColor(255, 255, 255, 240))
    font = p.font()
    font.setFamily("Ubuntu")
    font.setBold(True)
    font.setPixelSize(15)
    p.setFont(font)
    label = f"{panel_pct}" if panel_pct < 100 else "100"
    p.drawText(20, 22, 34, 30, Qt.AlignmentFlag.AlignCenter, label)
    p.end()
    return QIcon(pix)


def _match_quick_profile(st: dict, prof: tuple) -> bool:
    """Return True if state `st` matches quick profile entry `prof`."""
    _lbl, p_pct, _ctr, w_pct, b_pr, rnd, sc, aero_cfg = prof
    _, b_en, b_sz, b_ps, *_rest, b_xr = b_pr
    blur_match = (not b_en and not st["blur_enabled"]) or (
        b_en
        and st["blur_enabled"]
        and st["blur_size"] == b_sz
        and st["blur_passes"] == b_ps
        and st["blur_xray"] == b_xr
    )
    aero_match = True
    if aero_cfg is not None:
        a_var, a_glow, _rng, _gcol, a_bkey, _bsz = aero_cfg
        aero_match = (
            st["blur_variant"] == a_var
            and st["glow_enabled"] == a_glow
            and (not b_en or a_bkey == "theme" or st["border_style"] == a_bkey)
        )
    return (
        st["panel_pct"] == p_pct
        and st["win_pct"] == w_pct
        and blur_match
        and aero_match
        and st["rounding"] == rnd
        and st["blur_scope"] == sc
    )


def _match_blur_variant(st: dict, v_preset: tuple) -> bool:
    """Return True if state `st` matches blur variant preset entry."""
    _lbl, vid, _sub, _upd, cl_tag, sp_tag = v_preset
    ok = st["blur_variant"] == vid
    if ok and cl_tag is not None:
        ok = abs(st["blur_acrylic_clarity"] - cl_tag) < 0.05
    if ok and sp_tag is not None:
        ok = (st["blur_aurora_speed"] > 0) == (sp_tag > 0)
    return ok


def _match_glow_preset(st: dict, g_preset: tuple) -> bool:
    """Return True if state `st` matches glow preset entry."""
    _lbl, g_en, _rng, _pwr, g_col, _inact = g_preset
    if not g_en:
        return not st["glow_enabled"]
    return st["glow_enabled"] and _norm_lua_expr(st["glow_color"]) == _norm_lua_expr(g_col)


class GlassSlidersWindow(QWidget):
    """Compact floating live-control window exposing every tray setting and action."""

    def __init__(self, tray: GlassTray) -> None:
        super().__init__()
        self.tray = tray
        self.setWindowTitle("Glass & Blur — Точні повзунки")
        self.setFixedSize(710, 565)
        self.setStyleSheet(
            """
            QWidget {
                background-color: #161822;
                color: #e6eaf5;
                font-family: Ubuntu, sans-serif;
                font-size: 12px;
            }
            QLabel#title {
                font-size: 14px;
                font-weight: bold;
                color: #9dc6ff;
            }
            QLabel#sec {
                font-size: 12px;
                font-weight: bold;
                color: #9dc6ff;
            }
            QLabel#val {
                color: #b7d2ff;
                font-weight: bold;
            }
            QFrame#card {
                background-color: #1c2030;
                border: 1px solid #2b3248;
                border-radius: 8px;
            }
            QTabWidget::pane {
                border: 1px solid #2b3248;
                border-radius: 8px;
                background-color: #191d2b;
                top: -1px;
            }
            QTabBar::tab {
                background-color: #1e2334;
                color: #aeb7cf;
                border: 1px solid #2b3248;
                border-bottom: none;
                border-top-left-radius: 7px;
                border-top-right-radius: 7px;
                padding: 6px 14px;
                margin-right: 4px;
            }
            QTabBar::tab:selected {
                background-color: #252c42;
                color: #eaf1ff;
                border-color: #5b8de0;
                font-weight: bold;
            }
            QComboBox {
                background-color: #222738;
                border: 1px solid #39415c;
                border-radius: 6px;
                padding: 4px 8px;
                color: #e6eaf5;
            }
            QComboBox:hover {
                border-color: #6da8ff;
            }
            QComboBox QAbstractItemView {
                background-color: #1d2232;
                color: #e6eaf5;
                selection-background-color: #36507d;
                border: 1px solid #39415c;
            }
            QSlider::groove:horizontal {
                height: 5px;
                background: #2b3042;
                border-radius: 3px;
            }
            QSlider::sub-page:horizontal {
                background: #6da8ff;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #eaf1ff;
                width: 13px;
                height: 13px;
                margin: -4px 0;
                border-radius: 6px;
            }
            QPushButton {
                background-color: #252a3b;
                border: 1px solid #39415c;
                border-radius: 7px;
                padding: 5px 9px;
                color: #e6eaf5;
            }
            QPushButton:hover {
                background-color: #323a52;
                border-color: #6da8ff;
            }
            QCheckBox {
                spacing: 7px;
            }
            """
        )

        self._panel_timer = QTimer(self)
        self._panel_timer.setSingleShot(True)
        self._panel_timer.timeout.connect(self._commit_panel)

        self._hypr_timer = QTimer(self)
        self._hypr_timer.setSingleShot(True)
        self._hypr_timer.timeout.connect(self._commit_hypr)

        self._slider_specs: list[tuple[QSlider, QLabel, callable]] = []
        self._sliders: list[QSlider] = []
        self._checks: list[QCheckBox] = []
        self._combos: list[QComboBox] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 10, 12, 10)
        root.setSpacing(8)

        top_bar = QHBoxLayout()
        header = QLabel("Керування склом, блюром та панелями")
        header.setObjectName("title")
        top_bar.addWidget(header)
        top_bar.addStretch()
        self.cmb_quick = self._make_combo(
            [("— Обрати готовий пресет —", -1)] + [(p[0], idx) for idx, p in enumerate(QUICK_PROFILES)],
            self._on_quick_combo,
            min_width=290,
        )
        top_bar.addWidget(self.cmb_quick)
        root.addLayout(top_bar)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_opacity_blur_tab(), "Прозорість і Блюр")
        self.tabs.addTab(self._build_aero_windows_tab(), "Вікна, Заголовки та Шейдери")
        self.tabs.addTab(self._build_shell_sys_tab(), "Панелі, Док і Система")
        root.addWidget(self.tabs, 1)

        quick_row = QHBoxLayout()
        quick_row.setSpacing(6)
        for label, prof_idx in [
            ("💎 Кришталь", 0),
            ("✨ Легке 35%", 1),
            ("🌗 Баланс 60%", 2),
            ("🌑 Щільне 82%", 3),
            ("🪟 Acrylic", 4),
            ("⚡ Еко 0% GPU", 6),
        ]:
            btn = QPushButton(label)
            btn.clicked.connect(lambda _=False, idx=prof_idx: self._pick_quick(idx))
            quick_row.addWidget(btn)
        root.addLayout(quick_row)

    def _build_opacity_blur_tab(self) -> QWidget:
        tab = QWidget()
        outer = QVBoxLayout(tab)
        outer.setContentsMargins(10, 10, 10, 10)
        outer.setSpacing(8)

        cols = QHBoxLayout()
        cols.setSpacing(14)

        left_col = QVBoxLayout()
        left_col.setSpacing(4)
        self.sl_panel, _ = self._add_slider(left_col, "Панелі (Топ-бар і Док)", 5, 100, self._fmt_pct, self._on_panel)
        self.sl_content, _ = self._add_slider(left_col, "Щільність карток панелі", 5, 100, self._fmt_pct, self._on_panel)
        self.sl_win, _ = self._add_slider(left_col, "Вікна / Kitty / Rofi", 5, 100, self._fmt_pct, self._on_hypr)
        self.sl_gap, _ = self._add_slider(left_col, "Різниця неактивних вікон", 0, 25, self._fmt_pct, self._on_hypr)
        self.sl_dim, _ = self._add_slider(left_col, "Сила затемнення (Dim)", 0, 30, self._fmt_pct, self._on_hypr)
        left_col.addStretch()

        right_col = QVBoxLayout()
        right_col.setSpacing(4)
        self.sl_size, _ = self._add_slider(right_col, "Сила блюру (Size)", 2, 20, lambda v: f"{v} px", self._on_hypr)
        self.sl_passes, _ = self._add_slider(right_col, "Глибина (Passes)", 1, 4, lambda v: f"{v}", self._on_hypr)
        self.sl_vib, _ = self._add_slider(right_col, "Насиченість (Vibrancy)", 0, 90, self._fmt_pct, self._on_hypr)
        self.sl_bri, _ = self._add_slider(right_col, "Яскравість фону (Brightness)", 50, 115, self._fmt_pct, self._on_hypr)
        self.sl_con, _ = self._add_slider(right_col, "Контраст (Contrast)", 80, 120, self._fmt_pct, self._on_hypr)
        right_col.addStretch()

        cols.addLayout(left_col, 1)
        cols.addLayout(right_col, 1)
        outer.addLayout(cols, 1)

        opts = QGridLayout()
        opts.setHorizontalSpacing(14)
        opts.setVerticalSpacing(6)
        self.cb_blur = self._make_check("Блюр увімкнено", self._on_hypr)
        self.cb_xray = self._make_check("Кешований блюр (xray)", self._on_hypr)
        self.cb_dim = self._make_check("Затемнення неактивних (Dim)", self._on_hypr)
        self.cb_crisp = self._make_check("Чіткий текст Brave / Antigravity (94%)", lambda: self._run_tray(self.tray.toggle_crisp_apps))
        opts.addWidget(self.cb_blur, 0, 0)
        opts.addWidget(self.cb_xray, 0, 1)
        opts.addWidget(self.cb_dim, 1, 0)
        opts.addWidget(self.cb_crisp, 1, 1)
        outer.addLayout(opts)

        scope_row = QHBoxLayout()
        scope_row.addWidget(QLabel("Де блюрити (Область):"))
        self.cmb_scope = self._make_combo([(lbl, sc) for lbl, sc in BLUR_SCOPES], self._on_scope_combo)
        scope_row.addWidget(self.cmb_scope, 1)
        outer.addLayout(scope_row)
        return tab

    def _build_aero_windows_tab(self) -> QWidget:
        tab = QWidget()
        outer = QVBoxLayout(tab)
        outer.setContentsMargins(10, 10, 10, 10)
        outer.setSpacing(8)

        combos = QGridLayout()
        combos.setHorizontalSpacing(10)
        combos.setVerticalSpacing(6)
        self.cmb_variant = self._make_combo(
            [(v[0], idx) for idx, v in enumerate(BLUR_VARIANTS)], self._on_variant_combo
        )
        self.cmb_glow = self._make_combo(
            [(g[0], idx) for idx, g in enumerate(GLOW_PRESETS)], self._on_glow_combo
        )
        self.cmb_border_style = self._make_combo(
            [(b[0], idx) for idx, b in enumerate(BORDER_STYLE_PRESETS)], self._on_border_style_combo
        )
        combos.addWidget(QLabel("Шейдер скла:"), 0, 0)
        combos.addWidget(self.cmb_variant, 0, 1)
        combos.addWidget(QLabel("Підсвітка країв (Glow):"), 1, 0)
        combos.addWidget(self.cmb_glow, 1, 1)
        combos.addWidget(QLabel("Стиль рамки вікон:"), 2, 0)
        combos.addWidget(self.cmb_border_style, 2, 1)
        combos.setColumnStretch(1, 1)
        outer.addLayout(combos)

        cols = QHBoxLayout()
        cols.setSpacing(14)

        left_col = QVBoxLayout()
        left_col.setSpacing(4)
        self.sl_noise, _ = self._add_slider(left_col, "Фактура / Зерно (Noise)", 0, 50, lambda v: f"{v / 1000.0:.3f}", self._on_hypr)
        self.sl_round, _ = self._add_slider(left_col, "Округлення кутів", 0, 28, lambda v: f"{v} px", self._on_hypr)
        self.sl_border, _ = self._add_slider(left_col, "Товщина рамки (Border)", 0, 4, lambda v: f"{v} px", self._on_hypr)
        self.sl_gi, _ = self._add_slider(left_col, "Відступ всередині (Gaps In)", 0, 16, lambda v: f"{v} px", self._on_hypr)
        left_col.addStretch()

        right_col = QVBoxLayout()
        right_col.setSpacing(4)
        self.sl_go, _ = self._add_slider(right_col, "Відступ зовні (Gaps Out)", 0, 20, lambda v: f"{v} px", self._on_hypr)
        self.sl_bar_op, _ = self._add_slider(right_col, "Прозорість заголовків (Hyprbars)", 0, 100, lambda v: f"{v}%", self._on_hypr)
        self.sl_bar_blur, _ = self._add_slider(right_col, "Блюр заголовків (Hyprbars)", 0, 100, lambda v: "Вимк." if v == 0 else f"{v}%", self._on_hypr)
        right_col.addStretch()

        cols.addLayout(left_col, 1)
        cols.addLayout(right_col, 1)
        outer.addLayout(cols, 1)

        flags = QGridLayout()
        flags.setHorizontalSpacing(14)
        flags.setVerticalSpacing(6)
        self.cb_shadow = self._make_check("Тіні вікон (Shadow)", lambda: self._run_tray(self.tray.toggle_shadow))
        self.cb_anim = self._make_check("Анімації (Animations)", lambda: self._run_tray(self.tray.toggle_animations))
        self.cb_bars = self._make_check("Заголовки вікон (Hyprbars)", lambda: self._run_tray(self.tray.toggle_hyprbars))
        flags.addWidget(self.cb_shadow, 0, 0)
        flags.addWidget(self.cb_anim, 0, 1)
        flags.addWidget(self.cb_bars, 1, 0)
        outer.addLayout(flags)
        return tab

    def _build_shell_sys_tab(self) -> QWidget:
        tab = QWidget()
        outer = QVBoxLayout(tab)
        outer.setContentsMargins(10, 10, 10, 10)
        outer.setSpacing(10)

        cards = QHBoxLayout()
        cards.setSpacing(10)

        bar_card = QFrame()
        bar_card.setObjectName("card")
        bar_l = QVBoxLayout(bar_card)
        bar_l.setContentsMargins(12, 10, 12, 10)
        bar_l.setSpacing(8)
        bar_hdr = QLabel("Топ-бар (Quickshell)")
        bar_hdr.setObjectName("sec")
        bar_l.addWidget(bar_hdr)
        self.cb_bar_float = self._make_check("Плаваючий (Floating)", lambda: self._run_tray(self.tray.toggle_bar_float))
        self.cb_bar_bottom = self._make_check("Знизу екрана (Bottom)", lambda: self._run_tray(lambda: self.tray.toggle_ii_flag("bar", "bottom")))
        self.cb_bar_borderless = self._make_check("Мінімалістичний (Borderless)", lambda: self._run_tray(lambda: self.tray.toggle_ii_flag("bar", "borderless")))
        self.cb_bar_autohide = self._make_check("Автоприховування", lambda: self._run_tray(self.tray.toggle_bar_autohide))
        for w in (self.cb_bar_float, self.cb_bar_bottom, self.cb_bar_borderless, self.cb_bar_autohide):
            bar_l.addWidget(w)
        bar_l.addStretch()

        dock_card = QFrame()
        dock_card.setObjectName("card")
        dock_l = QVBoxLayout(dock_card)
        dock_l.setContentsMargins(12, 10, 12, 10)
        dock_l.setSpacing(8)
        dock_hdr = QLabel("Док-панель (Dock)")
        dock_hdr.setObjectName("sec")
        dock_l.addWidget(dock_hdr)
        self.cb_dock_pin = self._make_check("Закріпити знизу", lambda: self._run_tray(lambda: self.tray.toggle_ii_flag("dock", "pinnedOnStartup")))
        self.cb_dock_hover = self._make_check("Показувати при наведенні", lambda: self._run_tray(lambda: self.tray.toggle_ii_flag("dock", "hoverToReveal")))
        self.cb_dock_mono = self._make_check("Монохромні іконки", lambda: self._run_tray(lambda: self.tray.toggle_ii_flag("dock", "monochromeIcons")))
        for w in (self.cb_dock_pin, self.cb_dock_hover, self.cb_dock_mono):
            dock_l.addWidget(w)
        dock_l.addStretch()

        cards.addWidget(bar_card, 1)
        cards.addWidget(dock_card, 1)
        outer.addLayout(cards)

        sys_card = QFrame()
        sys_card.setObjectName("card")
        sys_l = QVBoxLayout(sys_card)
        sys_l.setContentsMargins(12, 10, 12, 10)
        sys_l.setSpacing(6)
        sys_hdr = QLabel("Поточний стан і система")
        sys_hdr.setObjectName("sec")
        self.lbl_status = QLabel("...")
        self.lbl_sys = QLabel("...")
        sys_l.addWidget(sys_hdr)
        sys_l.addWidget(self.lbl_status)
        sys_l.addWidget(self.lbl_sys)
        outer.addWidget(sys_card)

        btns = QHBoxLayout()
        btns.setSpacing(8)
        btn_reload = QPushButton("Перезавантажити Hyprland")
        btn_reload.clicked.connect(reload_hyprland)
        btn_qs = QPushButton("Перезапустити панелі (Quickshell)")
        btn_qs.clicked.connect(lambda: subprocess.Popen(["systemctl", "--user", "restart", "quickshell.service"]))
        btn_quit = QPushButton("Вийти з трея")
        btn_quit.clicked.connect(self.tray.app.quit)
        btns.addWidget(btn_reload)
        btns.addWidget(btn_qs)
        btns.addWidget(btn_quit)
        outer.addLayout(btns)
        outer.addStretch()
        return tab

    @staticmethod
    def _fmt_pct(v: int) -> str:
        return f"{v}%"

    def _add_slider(self, parent: QVBoxLayout, title: str, lo: int, hi: int, fmt, slot):
        top = QHBoxLayout()
        lbl_name = QLabel(title)
        lbl_val = QLabel("")
        lbl_val.setObjectName("val")
        lbl_val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        top.addWidget(lbl_name)
        top.addWidget(lbl_val)
        parent.addLayout(top)

        sl = QSlider(Qt.Orientation.Horizontal)
        sl.setRange(lo, hi)
        sl.valueChanged.connect(lambda v, lv=lbl_val, fn=fmt: lv.setText(fn(v)))
        sl.valueChanged.connect(slot)
        parent.addWidget(sl)
        self._slider_specs.append((sl, lbl_val, fmt))
        self._sliders.append(sl)
        return sl, lbl_val

    def _make_check(self, text: str, on_click) -> QCheckBox:
        cb = QCheckBox(text)
        cb.clicked.connect(lambda _checked=False, fn=on_click: fn())
        self._checks.append(cb)
        return cb

    def _make_combo(self, items: list[tuple[str, object]], on_activated, min_width: int = 0) -> QComboBox:
        cmb = QComboBox()
        if min_width:
            cmb.setMinimumWidth(min_width)
        for label, data in items:
            cmb.addItem(label, data)
        cmb.activated.connect(on_activated)
        self._combos.append(cmb)
        return cmb

    def has_pending_edits(self) -> bool:
        return self._panel_timer.isActive() or self._hypr_timer.isActive()

    def _set_combo_index(self, cmb: QComboBox, idx: int) -> None:
        if 0 <= idx < cmb.count():
            cmb.setCurrentIndex(idx)

    def _set_slider(self, sl: QSlider, val: int) -> None:
        sl.setValue(max(sl.minimum(), min(sl.maximum(), val)))

    def sync_from_state(self, st: dict) -> None:
        for w in (*self._sliders, *self._checks, *self._combos):
            w.blockSignals(True)

        self._set_slider(self.sl_panel, st["panel_pct"])
        self._set_slider(self.sl_content, round((1.0 - st["content_tr"]) * 100))
        self._set_slider(self.sl_win, st["win_pct"])
        self._set_slider(self.sl_gap, st["inactive_gap"])
        self._set_slider(self.sl_dim, round(st["dim_strength"] * 100))
        self._set_slider(self.sl_size, st["blur_size"])
        self._set_slider(self.sl_passes, st["blur_passes"])
        self._set_slider(self.sl_vib, round(st["blur_vibrancy"] * 100))
        self._set_slider(self.sl_bri, round(st["blur_brightness"] * 100))
        self._set_slider(self.sl_con, round(st["blur_contrast"] * 100))
        self._set_slider(self.sl_noise, round(st["blur_noise"] * 1000))
        self._set_slider(self.sl_round, st["rounding"])
        self._set_slider(self.sl_gi, st["gaps_in"])
        self._set_slider(self.sl_go, st["gaps_out"])
        self._set_slider(self.sl_bar_op, st["hyprbars_opacity"])
        self._set_slider(self.sl_bar_blur, st["hyprbars_blur_pct"])
        self._set_slider(self.sl_border, st["border_size"])
        for sl, lbl, fmt in self._slider_specs:
            lbl.setText(fmt(sl.value()))

        self.cb_blur.setChecked(st["blur_enabled"])
        self.cb_xray.setChecked(st["blur_xray"])
        self.cb_dim.setChecked(st["dim_inactive"])
        self.cb_crisp.setChecked(st["crisp_apps"])
        self.cb_shadow.setChecked(st["shadow_enabled"])
        self.cb_anim.setChecked(st["animations_enabled"])
        self.cb_bars.setChecked(st["hyprbars_enabled"])
        self.cb_bar_float.setChecked(st["bar_floating"])
        self.cb_bar_bottom.setChecked(st["bar_bottom"])
        self.cb_bar_borderless.setChecked(st["bar_borderless"])
        self.cb_bar_autohide.setChecked(st["bar_autohide"])
        self.cb_dock_pin.setChecked(st["dock_pinned"])
        self.cb_dock_hover.setChecked(st["dock_hover"])
        self.cb_dock_mono.setChecked(st["dock_mono"])

        q_idx = next((i + 1 for i, prof in enumerate(QUICK_PROFILES) if _match_quick_profile(st, prof)), 0)
        self._set_combo_index(self.cmb_quick, q_idx)

        sc_idx = next((i for i, (_lbl, sc) in enumerate(BLUR_SCOPES) if sc == st["blur_scope"]), 0)
        self._set_combo_index(self.cmb_scope, sc_idx)

        v_idx = next((i for i, vp in enumerate(BLUR_VARIANTS) if _match_blur_variant(st, vp)), 0)
        self._set_combo_index(self.cmb_variant, v_idx)

        g_idx = next((i for i, gp in enumerate(GLOW_PRESETS) if _match_glow_preset(st, gp)), 0)
        self._set_combo_index(self.cmb_glow, g_idx)

        bs_idx = next((i for i, bp in enumerate(BORDER_STYLE_PRESETS) if bp[1] == st["border_style"]), 0)
        self._set_combo_index(self.cmb_border_style, bs_idx)

        mode_tag = "xray" if st["blur_xray"] else "live"
        v_name = BLUR_VARIANT_NAMES.get(st["blur_variant"], str(st["blur_variant"]))
        blur_txt = f"{st['blur_size']}/{st['blur_passes']} ({mode_tag} · {v_name})" if st["blur_enabled"] else "вимкнено"
        self.lbl_status.setText(f"Панелі: {st['panel_pct']}% | Вікна: {st['win_pct']}% | Блюр: {blur_txt}")
        self.lbl_sys.setText(f"Профіль живлення: {st['power_profile']} | sched_ext: {st['scx_name']} | Кути: {st['rounding']}px")

        for w in (*self._sliders, *self._checks, *self._combos):
            w.blockSignals(False)

    def _on_panel(self) -> None:
        self._panel_timer.start(80)

    def _on_hypr(self) -> None:
        self._hypr_timer.start(140)

    def _commit_panel(self) -> None:
        self.tray.set_panel_opacity(self.sl_panel.value(), round(1.0 - self.sl_content.value() / 100.0, 2))

    def _commit_hypr(self) -> None:
        self.tray._write_window_opacity(self.sl_win.value(), self.sl_gap.value())
        self.tray._write_hyprbars_style(self.sl_bar_op.value(), self.sl_bar_blur.value())
        self.tray._write_blur(
            self.cb_blur.isChecked(),
            self.sl_size.value(),
            self.sl_passes.value(),
            round(self.sl_vib.value() / 100.0, 2),
            round(self.sl_bri.value() / 100.0, 2),
            round(self.sl_con.value() / 100.0, 2),
            round(self.sl_noise.value() / 1000.0, 3),
            self.cb_xray.isChecked(),
        )
        patch_lua_block_file(
            HYPR_GENERAL,
            "decoration",
            {
                "rounding": str(self.sl_round.value()),
                "dim_inactive": "true" if self.cb_dim.isChecked() else "false",
                "dim_strength": f"{self.sl_dim.value() / 100.0:.2f}",
            },
        )
        patch_lua_block_file(
            HYPR_GENERAL,
            "general",
            {
                "gaps_in": str(self.sl_gi.value()),
                "gaps_out": str(self.sl_go.value()),
                "border_size": str(self.sl_border.value()),
            },
        )
        reload_hyprland()
        reload_kitty()
        self.tray.refresh_state()

    def _run_tray(self, fn) -> None:
        fn()
        self.sync_from_state(read_state())

    def _on_quick_combo(self, row: int) -> None:
        idx = self.cmb_quick.itemData(row)
        if isinstance(idx, int) and idx >= 0:
            self._pick_quick(idx)

    def _on_scope_combo(self, row: int) -> None:
        scope = self.cmb_scope.itemData(row)
        if scope:
            self._run_tray(lambda: self.tray.set_blur_scope(scope))

    def _on_variant_combo(self, row: int) -> None:
        idx = self.cmb_variant.itemData(row)
        if isinstance(idx, int) and 0 <= idx < len(BLUR_VARIANTS):
            _lbl, v_id, v_sub, v_upd, *_tags = BLUR_VARIANTS[idx]
            self._run_tray(lambda: self.tray.set_blur_variant(v_id, v_sub, v_upd))

    def _on_glow_combo(self, row: int) -> None:
        idx = self.cmb_glow.itemData(row)
        if isinstance(idx, int) and 0 <= idx < len(GLOW_PRESETS):
            self._run_tray(lambda: self.tray.set_glow(*GLOW_PRESETS[idx][1:]))

    def _on_border_style_combo(self, row: int) -> None:
        idx = self.cmb_border_style.itemData(row)
        if isinstance(idx, int) and 0 <= idx < len(BORDER_STYLE_PRESETS):
            _lbl, skey, act_expr, inact_expr = BORDER_STYLE_PRESETS[idx]
            self._run_tray(lambda: self.tray.set_border_style(skey, act_expr, inact_expr))

    def _pick_quick(self, idx: int) -> None:
        self.tray.apply_quick_profile(*QUICK_PROFILES[idx][1:])
        self.sync_from_state(read_state())

    def closeEvent(self, event) -> None:
        event.ignore()
        self.hide()


class GlassTray(QSystemTrayIcon):
    def __init__(self, app: QApplication) -> None:
        super().__init__()
        self.app = app
        self.menu = QMenu()
        self._sliders_win: GlassSlidersWindow | None = None
        self._last_state: dict | None = None
        self._last_icon_key: tuple[bool, int] | None = None

        self.quick_actions: list[tuple[tuple, QAction]] = []
        self.panel_actions: list[tuple[int, float, QAction]] = []
        self.content_actions: list[tuple[float, QAction]] = []
        self.window_actions: list[tuple[int, QAction]] = []
        self.gap_actions: list[tuple[int, QAction]] = []
        self.dim_actions: list[tuple[bool, float, QAction]] = []
        self.blur_actions: list[tuple[tuple, QAction]] = []
        self.variant_actions: list[tuple[tuple, QAction]] = []
        self.vibrancy_actions: list[tuple[float, QAction]] = []
        self.noise_actions: list[tuple[float, QAction]] = []
        self.brightness_actions: list[tuple[float, QAction]] = []
        self.scope_actions: list[tuple[str, QAction]] = []
        self.rounding_actions: list[tuple[int, QAction]] = []
        self.gaps_actions: list[tuple[int, int, QAction]] = []
        self.border_actions: list[tuple[int, QAction]] = []
        self.border_style_actions: list[tuple[tuple, QAction]] = []
        self.glow_actions: list[tuple[tuple, QAction]] = []

        self.build_menu()
        self.setContextMenu(self.menu)
        self.activated.connect(self.on_activated)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_state)
        self.timer.start(10000)
        self.refresh_state()

    def build_menu(self) -> None:
        self.menu.clear()

        self.act_status = QAction("Glass & Blur...", self.menu)
        self.act_status.setEnabled(False)
        self.menu.addAction(self.act_status)

        self.act_sys = QAction("Система...", self.menu)
        self.act_sys.setEnabled(False)
        self.menu.addAction(self.act_sys)
        self.menu.addSeparator()

        quick_menu = self.menu.addMenu("⚡ Пресети скла (Оптимізовані)")
        for idx, prof in enumerate(QUICK_PROFILES):
            if idx == 5:
                quick_menu.addSeparator()
            act = QAction(prof[0], quick_menu)
            act.setCheckable(True)
            act.triggered.connect(lambda _=False, p=prof: self.apply_quick_profile(*p[1:]))
            quick_menu.addAction(act)
            self.quick_actions.append((prof, act))

        panel_menu = self.menu.addMenu("▬ Топ-бар і Док (прозорість)")
        for label, pct, content_tr in PANEL_PRESETS:
            act = QAction(label, panel_menu)
            act.setCheckable(True)
            act.triggered.connect(lambda _=False, p=pct, c=content_tr: self.set_panel_opacity(p, c))
            panel_menu.addAction(act)
            self.panel_actions.append((pct, content_tr, act))
        panel_menu.addSeparator()
        content_sub = panel_menu.addMenu("Щільність карток/віджетів панелі")
        for label, c_val in CONTENT_PRESETS:
            act = QAction(label, content_sub)
            act.setCheckable(True)
            act.triggered.connect(lambda _=False, c=c_val: self.set_panel_content_tr(c))
            content_sub.addAction(act)
            self.content_actions.append((c_val, act))

        win_menu = self.menu.addMenu("🪟 Вікна / Kitty / Rofi (прозорість)")
        for pct, label in WINDOW_PRESETS:
            act = QAction(label, win_menu)
            act.setCheckable(True)
            act.triggered.connect(lambda _=False, p=pct: self.set_window_opacity(p))
            win_menu.addAction(act)
            self.window_actions.append((pct, act))
        win_menu.addSeparator()
        self.act_crisp_apps = QAction("Чіткий текст у Brave / Antigravity (94%)", win_menu)
        self.act_crisp_apps.setCheckable(True)
        self.act_crisp_apps.triggered.connect(self.toggle_crisp_apps)
        win_menu.addAction(self.act_crisp_apps)

        gap_sub = win_menu.addMenu("Різниця неактивних вікон")
        for gap_pct, label in INACTIVE_GAP_PRESETS:
            act = QAction(label, gap_sub)
            act.setCheckable(True)
            act.triggered.connect(lambda _=False, g=gap_pct: self.set_inactive_gap(g))
            gap_sub.addAction(act)
            self.gap_actions.append((gap_pct, act))
        dim_sub = win_menu.addMenu("Затемнення неактивних (Dim)")
        for label, enabled, strength in DIM_PRESETS:
            act = QAction(label, dim_sub)
            act.setCheckable(True)
            act.triggered.connect(lambda _=False, e=enabled, s=strength: self.set_dim(e, s))
            dim_sub.addAction(act)
            self.dim_actions.append((enabled, strength, act))

        blur_menu = self.menu.addMenu("✨ Блюр і скло (сила розмиття)")
        for idx, preset in enumerate(BLUR_PRESETS):
            if idx in (9, 11):
                blur_menu.addSeparator()
            label, enabled, size, passes, vibrancy, brightness, contrast, noise, xray = preset
            act = QAction(label, blur_menu)
            act.setCheckable(True)
            act.triggered.connect(
                lambda _=False, pr=(enabled, size, passes, vibrancy, brightness, contrast, noise, xray): self.set_blur(*pr)
            )
            blur_menu.addAction(act)
            self.blur_actions.append((preset, act))
        blur_menu.addSeparator()
        variant_sub = blur_menu.addMenu("🪟 Шейдер скла (Оптимізовані)")
        for idx, v_preset in enumerate(BLUR_VARIANTS):
            v_lbl, v_id, v_sub, v_upd, *_tags = v_preset
            act = QAction(v_lbl, variant_sub)
            act.setCheckable(True)
            act.triggered.connect(
                lambda _=False, vid=v_id, sb=v_sub, upd=v_upd: self.set_blur_variant(vid, sb, upd)
            )
            variant_sub.addAction(act)
            self.variant_actions.append((v_preset, act))

        tune_sub = blur_menu.addMenu("Тонкі параметри блюру")

        self.act_xray = QAction("Кешований блюр (xray — без лагів)", tune_sub)
        self.act_xray.setCheckable(True)
        self.act_xray.triggered.connect(self.toggle_xray)
        tune_sub.addAction(self.act_xray)

        scope_sub = tune_sub.addMenu("Де блюрити (Область)")
        for label, scope in BLUR_SCOPES:
            act = QAction(label, scope_sub)
            act.setCheckable(True)
            act.triggered.connect(lambda _=False, s=scope: self.set_blur_scope(s))
            scope_sub.addAction(act)
            self.scope_actions.append((scope, act))

        vib_sub = tune_sub.addMenu("Насиченість під склом (Vibrancy)")
        for label, vib in VIBRANCY_PRESETS:
            act = QAction(label, vib_sub)
            act.setCheckable(True)
            act.triggered.connect(lambda _=False, v=vib: self.patch_blur_field("vibrancy", f"{v:.2f}"))
            vib_sub.addAction(act)
            self.vibrancy_actions.append((vib, act))

        noise_sub = tune_sub.addMenu("Фактура / Зерно скла (Noise)")
        for label, ns in NOISE_PRESETS:
            act = QAction(label, noise_sub)
            act.setCheckable(True)
            act.triggered.connect(lambda _=False, n=ns: self.patch_blur_field("noise", f"{n:.3f}"))
            noise_sub.addAction(act)
            self.noise_actions.append((ns, act))

        bri_sub = tune_sub.addMenu("Яскравість фону (Brightness)")
        for label, br in BRIGHTNESS_PRESETS:
            act = QAction(label, bri_sub)
            act.setCheckable(True)
            act.triggered.connect(lambda _=False, b=br: self.patch_blur_field("brightness", f"{b:.2f}"))
            bri_sub.addAction(act)
            self.brightness_actions.append((br, act))

        fx_menu = self.menu.addMenu("📐 Кути, відступи та ефекти")
        round_sub = fx_menu.addMenu("Округлення кутів (Rounding)")
        for label, r in ROUNDING_PRESETS:
            act = QAction(label, round_sub)
            act.setCheckable(True)
            act.triggered.connect(lambda _=False, val=r: self.patch_decoration({"rounding": str(val)}))
            round_sub.addAction(act)
            self.rounding_actions.append((r, act))

        gaps_sub = fx_menu.addMenu("Відступи вікон (Gaps)")
        for label, gi, go in GAPS_PRESETS:
            act = QAction(label, gaps_sub)
            act.setCheckable(True)
            act.triggered.connect(
                lambda _=False, a=gi, b=go: self.patch_general({"gaps_in": str(a), "gaps_out": str(b)})
            )
            gaps_sub.addAction(act)
            self.gaps_actions.append((gi, go, act))

        border_sub = fx_menu.addMenu("Товщина рамки (Border)")
        for label, bw in BORDER_PRESETS:
            act = QAction(label, border_sub)
            act.setCheckable(True)
            act.triggered.connect(lambda _=False, val=bw: self.patch_general({"border_size": str(val)}))
            border_sub.addAction(act)
            self.border_actions.append((bw, act))

        bstyle_sub = fx_menu.addMenu("🎨 Стиль рамки вікон (Колір / Скло)")
        for bs_preset in BORDER_STYLE_PRESETS:
            bs_lbl, bs_key, bs_act, bs_inact = bs_preset
            act = QAction(bs_lbl, bstyle_sub)
            act.setCheckable(True)
            act.triggered.connect(
                lambda _=False, k=bs_key, a=bs_act, i=bs_inact: self.set_border_style(k, a, i)
            )
            bstyle_sub.addAction(act)
            self.border_style_actions.append((bs_preset, act))

        glow_sub = fx_menu.addMenu("✨ Світіння країв (Aero Glow)")
        for g_preset in GLOW_PRESETS:
            g_lbl, g_en, g_rng, g_pwr, g_col, g_inact = g_preset
            act = QAction(g_lbl, glow_sub)
            act.setCheckable(True)
            act.triggered.connect(
                lambda _=False, e=g_en, r=g_rng, pw=g_pwr, c=g_col, ci=g_inact: self.set_glow(e, r, pw, c, ci)
            )
            glow_sub.addAction(act)
            self.glow_actions.append((g_preset, act))

        fx_menu.addSeparator()
        self.act_shadow = QAction("Тіні вікон (Shadow)", fx_menu)
        self.act_shadow.setCheckable(True)
        self.act_shadow.triggered.connect(self.toggle_shadow)
        fx_menu.addAction(self.act_shadow)

        self.act_animations = QAction("Анімації (Animations)", fx_menu)
        self.act_animations.setCheckable(True)
        self.act_animations.triggered.connect(self.toggle_animations)
        fx_menu.addAction(self.act_animations)

        fx_menu.addSeparator()
        self.act_hyprbars = QAction("Заголовки вікон (Hyprbars)", fx_menu)
        self.act_hyprbars.setCheckable(True)
        self.act_hyprbars.triggered.connect(self.toggle_hyprbars)
        fx_menu.addAction(self.act_hyprbars)

        bars_blur_menu = fx_menu.addMenu("Блюр заголовків (Hyprbars)")
        for pct in (0, 35, 65, 85, 100):
            act = QAction("Вимкнено (0%)" if pct == 0 else f"{pct}%", bars_blur_menu)
            act.triggered.connect(lambda _c=False, p=pct: self.set_hyprbars_blur(p))
            bars_blur_menu.addAction(act)

        bars_op_menu = fx_menu.addMenu("Прозорість заголовків (Hyprbars)")
        for pct in (25, 45, 60, 85, 100):
            act = QAction(f"{pct}%", bars_op_menu)
            act.triggered.connect(lambda _c=False, p=pct: self.set_hyprbars_opacity(p))
            bars_op_menu.addAction(act)

        shell_menu = self.menu.addMenu("🧩 Панелі і Док (Quickshell)")
        lang_menu = shell_menu.addMenu("🌐 Мова інтерфейсу (Quickshell)")
        for lbl, code in (("Українська (uk_UA)", "uk_UA"), ("English (en_US)", "en_US"), ("Авто (System)", "auto")):
            act = QAction(lbl, lang_menu)
            act.triggered.connect(lambda _c=False, c=code: self.set_ui_language(c))
            lang_menu.addAction(act)
        shell_menu.addSeparator()
        self.act_bar_float = QAction("Топ-бар: плаваючий (Floating)", shell_menu)
        self.act_bar_float.setCheckable(True)
        self.act_bar_float.triggered.connect(self.toggle_bar_float)
        shell_menu.addAction(self.act_bar_float)

        self.act_bar_bottom = QAction("Топ-бар: знизу екрана", shell_menu)
        self.act_bar_bottom.setCheckable(True)
        self.act_bar_bottom.triggered.connect(lambda: self.toggle_ii_flag("bar", "bottom"))
        shell_menu.addAction(self.act_bar_bottom)

        self.act_bar_borderless = QAction("Топ-бар: мінімалістичний (Borderless)", shell_menu)
        self.act_bar_borderless.setCheckable(True)
        self.act_bar_borderless.triggered.connect(lambda: self.toggle_ii_flag("bar", "borderless"))
        shell_menu.addAction(self.act_bar_borderless)

        self.act_bar_autohide = QAction("Топ-бар: автоприховування", shell_menu)
        self.act_bar_autohide.setCheckable(True)
        self.act_bar_autohide.triggered.connect(self.toggle_bar_autohide)
        shell_menu.addAction(self.act_bar_autohide)

        shell_menu.addSeparator()
        self.act_dock_pin = QAction("Док: закріпити знизу", shell_menu)
        self.act_dock_pin.setCheckable(True)
        self.act_dock_pin.triggered.connect(lambda: self.toggle_ii_flag("dock", "pinnedOnStartup"))
        shell_menu.addAction(self.act_dock_pin)

        self.act_dock_hover = QAction("Док: показувати при наведенні", shell_menu)
        self.act_dock_hover.setCheckable(True)
        self.act_dock_hover.triggered.connect(lambda: self.toggle_ii_flag("dock", "hoverToReveal"))
        shell_menu.addAction(self.act_dock_hover)

        self.act_dock_mono = QAction("Док: монохромні іконки", shell_menu)
        self.act_dock_mono.setCheckable(True)
        self.act_dock_mono.triggered.connect(lambda: self.toggle_ii_flag("dock", "monochromeIcons"))
        shell_menu.addAction(self.act_dock_mono)

        self.menu.addSeparator()

        act_sliders = QAction("🎛 Точні повзунки (Live)...", self.menu)
        act_sliders.triggered.connect(self.open_sliders)
        self.menu.addAction(act_sliders)

        self.menu.addSeparator()

        act_reload = QAction("Перезавантажити Hyprland", self.menu)
        act_reload.triggered.connect(reload_hyprland)
        self.menu.addAction(act_reload)

        act_qs = QAction("Перезапустити панелі (Quickshell)", self.menu)
        act_qs.triggered.connect(
            lambda: subprocess.Popen(["systemctl", "--user", "restart", "quickshell.service"])
        )
        self.menu.addAction(act_qs)

        act_quit = QAction("Вийти з трея", self.menu)
        act_quit.triggered.connect(self.app.quit)
        self.menu.addAction(act_quit)

    def open_sliders(self) -> None:
        if self._sliders_win is None:
            self._sliders_win = GlassSlidersWindow(self)
        self._sliders_win.sync_from_state(read_state())
        self._sliders_win.show()
        self._sliders_win.raise_()
        self._sliders_win.activateWindow()

    def refresh_state(self) -> None:
        st = read_state()
        if st == self._last_state:
            return
        self._last_state = st

        mode_tag = "xray" if st["blur_xray"] else "live"
        v_name = BLUR_VARIANT_NAMES.get(st["blur_variant"], str(st["blur_variant"]))
        glow_tag = " + Glow" if st["glow_enabled"] else ""
        blur_txt = (
            f"{st['blur_size']}/{st['blur_passes']} ({mode_tag} · {v_name}{glow_tag})"
            if st["blur_enabled"]
            else "вимкнено"
        )
        self.act_status.setText(
            f"Панелі: {st['panel_pct']}% | Вікна: {st['win_pct']}% | Блюр: {blur_txt}"
        )
        self.act_sys.setText(
            f"Профіль: {st['power_profile']} | sched_ext: {st['scx_name']} | Кути: {st['rounding']}px"
        )

        for prof, act in self.quick_actions:
            act.setChecked(_match_quick_profile(st, prof))

        for pct, _content_tr, act in self.panel_actions:
            act.setChecked(st["panel_pct"] == pct)
        for c_val, act in self.content_actions:
            act.setChecked(abs(st["content_tr"] - c_val) < 0.015)
        for pct, act in self.window_actions:
            act.setChecked(st["win_pct"] == pct)
        for gap_pct, act in self.gap_actions:
            act.setChecked(st["inactive_gap"] == gap_pct)
        for en, strength, act in self.dim_actions:
            if not en:
                act.setChecked(not st["dim_inactive"])
            else:
                act.setChecked(st["dim_inactive"] and abs(st["dim_strength"] - strength) < 0.02)
        for (_lbl, en, sz, ps, _vib, _bri, _con, _noi, xr), act in self.blur_actions:
            if not en:
                act.setChecked(not st["blur_enabled"])
            else:
                act.setChecked(
                    st["blur_enabled"]
                    and st["blur_size"] == sz
                    and st["blur_passes"] == ps
                    and st["blur_xray"] == xr
                )

        for v_preset, act in self.variant_actions:
            act.setChecked(_match_blur_variant(st, v_preset))

        self.act_xray.setChecked(st["blur_xray"])
        for scope, act in self.scope_actions:
            act.setChecked(st["blur_scope"] == scope)
        for vib, act in self.vibrancy_actions:
            act.setChecked(abs(st["blur_vibrancy"] - vib) < 0.03)
        for ns, act in self.noise_actions:
            act.setChecked(abs(st["blur_noise"] - ns) < 0.004)
        for br, act in self.brightness_actions:
            act.setChecked(abs(st["blur_brightness"] - br) < 0.02)

        for r, act in self.rounding_actions:
            act.setChecked(st["rounding"] == r)
        for gi, go, act in self.gaps_actions:
            act.setChecked(st["gaps_in"] == gi and st["gaps_out"] == go)
        for bw, act in self.border_actions:
            act.setChecked(st["border_size"] == bw)
        for (_lbl, bs_key, _a, _i), act in self.border_style_actions:
            act.setChecked(st["border_style"] == bs_key)
        for g_preset, act in self.glow_actions:
            act.setChecked(_match_glow_preset(st, g_preset))

        self.act_shadow.setChecked(st["shadow_enabled"])
        self.act_animations.setChecked(st["animations_enabled"])
        self.act_hyprbars.setChecked(st["hyprbars_enabled"])
        self.act_crisp_apps.setChecked(st["crisp_apps"])
        self.act_bar_float.setChecked(st["bar_floating"])
        self.act_bar_bottom.setChecked(st["bar_bottom"])
        self.act_bar_borderless.setChecked(st["bar_borderless"])
        self.act_bar_autohide.setChecked(st["bar_autohide"])
        self.act_dock_pin.setChecked(st["dock_pinned"])
        self.act_dock_hover.setChecked(st["dock_hover"])
        self.act_dock_mono.setChecked(st["dock_mono"])

        if (
            self._sliders_win is not None
            and self._sliders_win.isVisible()
            and not self._sliders_win.has_pending_edits()
        ):
            self._sliders_win.sync_from_state(st)

        icon_key = (st["blur_enabled"], st["panel_pct"])
        if icon_key != self._last_icon_key:
            self._last_icon_key = icon_key
            self.setIcon(create_tray_icon(st["blur_enabled"], st["panel_pct"]))
        self.setToolTip(
            f"Glass & Blur Control\n"
            f"Панелі: {st['panel_pct']}% | Вікна: {st['win_pct']}%\n"
            f"Блюр: {blur_txt} | Кути: {st['rounding']}px\n"
            f"sched_ext: {st['scx_name']} | {st['power_profile']}"
        )

    def on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.refresh_state()
            self.menu.popup(QCursor.pos())
        elif reason == QSystemTrayIcon.ActivationReason.MiddleClick:
            st = read_state()
            self.set_blur(
                not st["blur_enabled"],
                st["blur_size"],
                st["blur_passes"],
                st["blur_vibrancy"],
                st["blur_brightness"],
                st["blur_contrast"],
                st["blur_noise"],
                st["blur_xray"],
            )

    def apply_quick_profile(
        self,
        panel_pct: int,
        content_tr: float,
        win_pct: int,
        blur_preset: tuple,
        rounding: int,
        scope: str,
        aero_cfg: tuple | None = None,
    ) -> None:
        self._write_panel_cfg(panel_pct, content_tr)
        self._write_window_opacity(win_pct, self._last_state["inactive_gap"] if self._last_state else 4)
        _, enabled, size, passes, vib, bri, con, noi, xray = blur_preset
        self._write_blur(enabled, size, passes, vib, bri, con, noi, xray)
        patch_lua_block_file(HYPR_GENERAL, "decoration", {"rounding": str(rounding)})
        self._write_blur_scope(scope)
        if aero_cfg is not None:
            a_var, a_glow, a_rng, a_gcol, a_bkey, a_bsz = aero_cfg
            v_match = next((v for v in BLUR_VARIANTS if v[1] == a_var), None)
            self._write_blur_variant(a_var, v_match[2] if v_match else None, v_match[3] if v_match else {})
            patch_lua_block_file(
                HYPR_GENERAL,
                "glow",
                {"enabled": "true" if a_glow else "false", "range": str(a_rng), "color": a_gcol},
            )
            bs_entry = next((b for b in BORDER_STYLE_PRESETS if b[1] == a_bkey), BORDER_STYLE_PRESETS[0])
            self._write_border_style(bs_entry[1], bs_entry[2], bs_entry[3], ensure_size=a_bsz)
        reload_hyprland()
        reload_kitty()
        self.refresh_state()

    def _write_panel_cfg(self, pct: int, content_tr: float) -> None:
        cfg = read_json(II_CONFIG)
        tr = cfg.setdefault("appearance", {}).setdefault("transparency", {})
        tr["enable"] = pct < 100
        tr["automatic"] = False
        tr["backgroundTransparency"] = round(1.0 - pct / 100.0, 2)
        tr["contentTransparency"] = content_tr
        write_json(II_CONFIG, cfg)

    def set_panel_opacity(self, pct: int, content_tr: float) -> None:
        self._write_panel_cfg(pct, content_tr)
        self.refresh_state()

    def set_panel_content_tr(self, content_tr: float) -> None:
        cfg = read_json(II_CONFIG)
        tr = cfg.setdefault("appearance", {}).setdefault("transparency", {})
        tr["contentTransparency"] = content_tr
        write_json(II_CONFIG, cfg)
        self.refresh_state()

    def _write_window_opacity(self, pct: int, gap: int) -> None:
        active = round(pct / 100.0, 2)
        inactive = 1.0 if pct == 100 else round(max(0.05, active - gap / 100.0), 2)
        hex_alpha = f"{round(active * 255):02x}"

        patch_lua_block_file(
            HYPR_GENERAL,
            "decoration",
            {"active_opacity": f"{active:.2f}", "inactive_opacity": f"{inactive:.2f}"},
        )
        replace_regex(KITTY_CONF, r"^(background_opacity\s+)[0-9.]+", rf"\g<1>{active:.2f}", flags=re.M)
        replace_regex(APPLYCOLOR_SH, r"^(term_alpha=)[0-9]+", rf"\g<1>{pct}", flags=re.M)
        replace_regex(
            ROFI_CONF,
            r"^(\s*(?:bg|bg-alt):\s*#[0-9a-fA-F]{6})[0-9a-fA-F]{2}(;)",
            rf"\g<1>{hex_alpha}\g<2>",
            flags=re.M,
        )
        for fuzzel_file in FUZZEL_FILES:
            replace_regex(
                fuzzel_file,
                r"^(background=.*?\})[0-9a-fA-F]{2}$|^(background=[0-9a-fA-F]{6})[0-9a-fA-F]{2}$",
                lambda m: (m.group(1) or m.group(2)) + hex_alpha,
                flags=re.M,
            )

    def set_window_opacity(self, pct: int) -> None:
        gap = self._last_state["inactive_gap"] if self._last_state else 4
        self._write_window_opacity(pct, gap)
        reload_hyprland()
        reload_kitty()
        self.refresh_state()

    def set_inactive_gap(self, gap: int) -> None:
        pct = self._last_state["win_pct"] if self._last_state else 82
        self._write_window_opacity(pct, gap)
        reload_hyprland()
        self.refresh_state()

    def set_dim(self, enabled: bool, strength: float) -> None:
        patch_lua_block_file(
            HYPR_GENERAL,
            "decoration",
            {"dim_inactive": "true" if enabled else "false", "dim_strength": f"{strength:.2f}"},
        )
        reload_hyprland()
        self.refresh_state()

    def _sync_layer_xray(self, xray: bool) -> None:
        if not HYPR_RULES.is_file():
            return
        xr_val = "true" if xray else "false"
        for ns in ("quickshell:.*", "quickshell:bar", "quickshell:dock", "quickshell:mediaControls"):
            replace_regex(
                HYPR_RULES,
                rf'(namespace\s*=\s*"{re.escape(ns)}"\s*\}}\s*,\s*xray\s*=\s*)(?:true|false)',
                rf"\g<1>{xr_val}",
            )

    def _write_blur_variant(self, variant: int, subblock: str | None, sub_updates: dict[str, str]) -> None:
        patch_lua_block_file(HYPR_GENERAL, "blur", {"variant": str(variant)})
        if subblock and sub_updates:
            patch_lua_block_file(HYPR_GENERAL, subblock, sub_updates)

    def set_blur_variant(self, variant: int, subblock: str | None, sub_updates: dict[str, str]) -> None:
        self._write_blur_variant(variant, subblock, sub_updates)
        patch_lua_block_file(HYPR_GENERAL, "blur", {"enabled": "true"})
        reload_hyprland()
        self.refresh_state()

    def set_glow(self, enabled: bool, rng: int, power: int, color: str, color_inactive: str) -> None:
        patch_lua_block_file(
            HYPR_GENERAL,
            "glow",
            {
                "enabled": "true" if enabled else "false",
                "range": str(rng),
                "render_power": str(power),
                "color": color,
                "color_inactive": color_inactive,
            },
        )
        reload_hyprland()
        self.refresh_state()

    def _write_border_style(
        self,
        style_key: str,
        active_expr: str | None,
        inactive_expr: str | None,
        ensure_size: int | None = None,
    ) -> None:
        if style_key == "theme" or active_expr is None or inactive_expr is None:
            active_expr, inactive_expr = read_theme_borders()
        patch_lua_block_file(
            HYPR_GENERAL,
            "col",
            {"active_border": active_expr, "inactive_border": inactive_expr},
        )
        if ensure_size is not None:
            patch_lua_block_file(HYPR_GENERAL, "general", {"border_size": str(ensure_size)})
        elif style_key != "theme":
            st = read_state()
            if st["border_size"] == 0:
                patch_lua_block_file(HYPR_GENERAL, "general", {"border_size": "1"})

    def set_border_style(self, style_key: str, active_expr: str | None, inactive_expr: str | None) -> None:
        self._write_border_style(style_key, active_expr, inactive_expr)
        reload_hyprland()
        self.refresh_state()

    def _write_blur(
        self,
        enabled: bool,
        size: int,
        passes: int,
        vibrancy: float,
        brightness: float,
        contrast: float,
        noise: float,
        xray: bool,
    ) -> None:
        patch_lua_block_file(
            HYPR_GENERAL,
            "blur",
            {
                "enabled": "true" if enabled else "false",
                "xray": "true" if xray else "false",
                "special": "false",
                "popups": "false",
                "size": str(size),
                "passes": str(passes),
                "vibrancy": f"{vibrancy:.2f}",
                "brightness": f"{brightness:.2f}",
                "contrast": f"{contrast:.2f}",
                "noise": f"{noise:.3f}",
            },
        )
        self._sync_layer_xray(xray)

    def set_blur(
        self,
        enabled: bool,
        size: int,
        passes: int,
        vibrancy: float,
        brightness: float,
        contrast: float,
        noise: float,
        xray: bool,
    ) -> None:
        self._write_blur(enabled, size, passes, vibrancy, brightness, contrast, noise, xray)
        reload_hyprland()
        self.refresh_state()

    def patch_blur_field(self, key: str, value: str) -> None:
        patch_lua_block_file(HYPR_GENERAL, "blur", {key: value})
        reload_hyprland()
        self.refresh_state()

    def toggle_xray(self) -> None:
        st = read_state()
        new_xray = not st["blur_xray"]
        patch_lua_block_file(HYPR_GENERAL, "blur", {"xray": "true" if new_xray else "false"})
        self._sync_layer_xray(new_xray)
        reload_hyprland()
        self.refresh_state()

    def _write_blur_scope(self, scope: str) -> None:
        global_no_blur = "true" if scope == "panels-only" else "false"
        heavy_no_blur = "true" if scope in ("no-browsers", "panels-only") else "false"
        replace_regex(HYPR_RULES, r"(--\s*glass-tray:blur-scope=)[a-z-]+", rf"\g<1>{scope}")
        replace_regex(
            HYPR_RULES,
            r'(name\s*=\s*"glass-global-window-blur"[^\n]*no_blur\s*=\s*)(?:true|false)',
            rf"\g<1>{global_no_blur}",
        )
        replace_regex(
            HYPR_RULES,
            r'(name\s*=\s*"unblur-heavy-apps"[^\n]*no_blur\s*=\s*)(?:true|false)',
            rf"\g<1>{heavy_no_blur}",
        )

    def set_blur_scope(self, scope: str) -> None:
        self._write_blur_scope(scope)
        reload_hyprland()
        self.refresh_state()

    def toggle_crisp_apps(self) -> None:
        new_val = not read_crisp_apps()
        replace_regex(
            HYPR_RULES,
            r"(--\s*glass-tray:crisp-apps=)(?:true|false)",
            rf"\g<1>{'true' if new_val else 'false'}",
        )
        prefix = "" if new_val else "-- "
        replace_regex(
            HYPR_RULES,
            r'^(?:--\s*)?(hl\.window_rule\(\{\s*name\s*=\s*"glass-crisp-apps"[^\n]+)',
            rf"{prefix}\1",
            flags=re.M,
        )
        reload_hyprland()
        self.refresh_state()

    def patch_decoration(self, updates: dict[str, str]) -> None:
        patch_lua_block_file(HYPR_GENERAL, "decoration", updates)
        reload_hyprland()
        self.refresh_state()

    def patch_general(self, updates: dict[str, str]) -> None:
        patch_lua_block_file(HYPR_GENERAL, "general", updates)
        reload_hyprland()
        self.refresh_state()

    def _toggle_lua_bool(self, block: str, field: str, state_key: str) -> None:
        st = read_state()
        patch_lua_block_file(
            HYPR_GENERAL, block, {field: "false" if st[state_key] else "true"}
        )
        reload_hyprland()
        self.refresh_state()

    def toggle_shadow(self) -> None:
        self._toggle_lua_bool("shadow", "enabled", "shadow_enabled")

    def toggle_animations(self) -> None:
        self._toggle_lua_bool("animations", "enabled", "animations_enabled")

    def toggle_hyprbars(self) -> None:
        self._toggle_lua_bool("hyprbars", "enabled", "hyprbars_enabled")

    def _write_hyprbars_style(self, opacity_pct: int, blur_pct: int) -> None:
        alpha = max(0, min(255, round(max(0, min(100, opacity_pct)) / 100.0 * 255)))
        bpct = max(0, min(100, blur_pct))
        b_en = "true" if bpct > 0 else "false"
        patch_lua_block_file(
            HYPR_GENERAL,
            "hyprbars",
            {
                "bar_color": f'"rgba(181920{alpha:02x})"',
                "bar_blur": b_en,
                "bar_blur_pct": str(bpct),
            },
        )
        subprocess.run(
            [
                "hyprctl",
                "--batch",
                f"keyword plugin:hyprbars:bar_color rgba(181920{alpha:02x}) ; keyword plugin:hyprbars:bar_blur {b_en} ; keyword plugin:hyprbars:bar_blur_pct {bpct}",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    def set_hyprbars_opacity(self, pct: int) -> None:
        st = read_state()
        self._write_hyprbars_style(pct, st["hyprbars_blur_pct"])
        reload_hyprland()
        self.refresh_state()

    def set_hyprbars_blur(self, pct: int) -> None:
        st = read_state()
        self._write_hyprbars_style(st["hyprbars_opacity"], pct)
        reload_hyprland()
        self.refresh_state()

    def toggle_bar_float(self) -> None:
        cfg = read_json(II_CONFIG)
        bar = cfg.setdefault("bar", {})
        bar["cornerStyle"] = 0 if int(bar.get("cornerStyle", 0)) == 1 else 1
        write_json(II_CONFIG, cfg)
        self.refresh_state()

    def toggle_bar_autohide(self) -> None:
        cfg = read_json(II_CONFIG)
        ah = cfg.setdefault("bar", {}).setdefault("autoHide", {})
        ah["enable"] = not bool(ah.get("enable", False))
        write_json(II_CONFIG, cfg)
        self.refresh_state()

    def toggle_ii_flag(self, section: str, key: str) -> None:
        cfg = read_json(II_CONFIG)
        sec = cfg.setdefault(section, {})
        sec[key] = not bool(sec.get(key, False))
        write_json(II_CONFIG, cfg)
        self.refresh_state()

    def set_ui_language(self, lang_code: str) -> None:
        cfg = read_json(II_CONFIG)
        cfg.setdefault("language", {})["ui"] = lang_code
        write_json(II_CONFIG, cfg)
        self.refresh_state()


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("glass-tray")
    app.setQuitOnLastWindowClosed(False)
    tray = GlassTray(app)
    tray.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
