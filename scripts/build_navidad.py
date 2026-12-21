#!/usr/bin/env python3
"""Genera el banner navideño del perfil (modo oscuro y claro).

Escena en capas: cielo + aurora + luna, colinas con pinos, cabaña con ventana
encendida, árbol con guirnalda y regalos, foquitos que parpadean cada uno a su
ritmo y nieve en tres planos de profundidad. El texto se convierte a trazos
(fontTools) porque GitHub no carga fuentes externas: así se ve igual en todos
lados.

Uso:  python scripts/build_navidad.py
Salida: assets/navidad-dark.svg y assets/navidad-light.svg
"""
from __future__ import annotations
import html
import math
import random
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
ASSETS.mkdir(exist_ok=True)

INTER = "/usr/share/fonts/opentype/inter/"
MONO_TTF = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

# ----------------------------------------------------------------- CONTENIDO
KICKER = "FELICES FIESTAS · 2026"
NAME = "Paulo César Pérez Martínez"
SUBTITLE = "Desarrollo web y de software · Morelia"
WISH = "Feliz Navidad y próspero 2027"
CHIPS = ["Next.js", "TypeScript", "Spring Boot", "PostgreSQL"]
# ---------------------------------------------------------------------------

W, H = 1200, 360
TX = 72                      # margen izquierdo del texto
TREE_CX = 968                # eje del árbol
LIGHT_COLORS = ["#ff4d5e", "#ffc43d", "#3ddc97", "#4cc9f0", "#c084fc"]

THEMES = {
    "dark": dict(
        sky=("#050816", "#0d1636", "#1b2a5e"), horizon="#f59e0b", horizon_op=".10",
        aurora=True, stars=True, moon="#fff7d6", moon_glow="#fde68a",
        far="#101a3d", mid="#16224d", fore="#e8f0ff", fore_shade="#b9c9ee", mid_snow="#c7d6f5",
        pine="#0a1230", text1="#ffffff", text2="#bcd2ff", sub="#e2e8f0", muted="#8fa6d4",
        gold1="#fff1b8", gold2="#fbbf24", chip_bg="#ffffff", chip_bg_op=".07", chip_bd="#7aa2ff", chip_tx="#cfe0ff",
        snow="#ffffff", wire="#3a4a78", g1="#0f5132", g2="#1fae5b", g_hi="#5be08f",
        cabin="#2b1a12", cabin_roof="#1a1020", window="#ffc864", border="#2c3d7a", bokeh_op=1.0, shine="#ffd25e"),
    "light": dict(
        sky=("#a9cbf2", "#d4e6fa", "#fff1e0"), horizon="#fb923c", horizon_op=".16",
        aurora=False, stars=False, moon="#fff3c4", moon_glow="#fcd34d",
        far="#9db9df", mid="#c4d7f2", fore="#ffffff", fore_shade="#dbe7fb", mid_snow="#ffffff",
        pine="#6f8fbd", text1="#0b1b3f", text2="#1d4ed8", sub="#1e293b", muted="#475a85",
        gold1="#b45309", gold2="#d97706", chip_bg="#ffffff", chip_bg_op=".75", chip_bd="#8fb0e8", chip_tx="#1e40af",
        snow="#7ea8e6", wire="#8aa0c8", g1="#0f5132", g2="#1c9d54", g_hi="#4ade80",
        cabin="#6b4423", cabin_roof="#3b2a4a", window="#ffb347", border="#9db9df", bokeh_op=.3, shine="#ffffff"),
}

# ------------------------------------------------------------------- TEXTO
_fonts: dict[str, TTFont] = {}


def font(path: str) -> TTFont:
    if path not in _fonts:
        _fonts[path] = TTFont(path, fontNumber=0)
    return _fonts[path]


def text_path(path: str, text: str, size: float, x: float, y: float, tracking: float = 0.0):
    """Devuelve (d, ancho) del texto convertido a trazos SVG."""
    f = font(path)
    upm = f["head"].unitsPerEm
    gs, cmap, hmtx = f.getGlyphSet(), f.getBestCmap(), f["hmtx"]
    s = size / upm
    pen = SVGPathPen(gs, ntos=lambda v: (f'{v:.1f}'.rstrip('0').rstrip('.') or '0'))
    cx = x
    for ch in text:
        g = cmap.get(ord(ch))
        if g is None:
            g = ".notdef"
        tp = TransformPen(pen, (s, 0, 0, -s, cx, y))
        gs[g].draw(tp)
        cx += hmtx[g][0] * s + tracking
    return pen.getCommands(), cx - x - tracking


def esc(s: str) -> str:
    return html.escape(s, quote=True)


# --------------------------------------------------------------- GEOMETRÍA
def hill(kind: str):
    """Función y(x) de cada plano de colinas."""
    if kind == "far":
        return lambda x: 278 - 14 * math.sin(x / 190 + .6) - 9 * math.sin(x / 71 + 1.7)
    if kind == "mid":
        return lambda x: 304 - 12 * math.sin(x / 230 + 2.1) - 6 * math.sin(x / 83)
    return lambda x: 330 - 8 * math.sin(x / 260 + .4) - 4 * math.sin(x / 97 + 2) - 13 * math.exp(-((x - TREE_CX) / 170) ** 2)


def hill_path(fn, step=8):
    pts = [(x, fn(x)) for x in range(-step, W + 2 * step, step)]
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    return d + f" L{W + step} {H + 4} L{-step} {H + 4} Z"


def star_pts(cx, cy, r1, r2, n=5, rot=-math.pi / 2):
    pts = []
    for i in range(n * 2):
        a = rot + i * math.pi / n
        r = r1 if i % 2 == 0 else r2
        pts.append(f"{cx + r * math.cos(a):.1f},{cy + r * math.sin(a):.1f}")
    return " ".join(pts)


def qpt(p0, c, p1, t):
    return ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * c[0] + t ** 2 * p1[0],
            (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * c[1] + t ** 2 * p1[1])


# ------------------------------------------------------------------ CAPAS
def defs(t):
    out = []
    # gradientes de foquitos y halos
    for i, c in enumerate(LIGHT_COLORS):
        out.append(f'<radialGradient id="b{i}" cx=".38" cy=".32" r=".8"><stop offset="0" stop-color="#fff" stop-opacity=".95"/>'
                   f'<stop offset=".35" stop-color="{c}"/><stop offset="1" stop-color="{c}" stop-opacity=".72"/></radialGradient>')
        out.append(f'<radialGradient id="h{i}"><stop offset="0" stop-color="{c}" stop-opacity=".62"/>'
                   f'<stop offset=".45" stop-color="{c}" stop-opacity=".18"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>')
        out.append(f'<radialGradient id="o{i}" cx=".36" cy=".3" r=".85"><stop offset="0" stop-color="#fff" stop-opacity=".9"/>'
                   f'<stop offset=".28" stop-color="{c}"/><stop offset="1" stop-color="{c}"/></radialGradient>')
    s1, s2, s3 = t["sky"]
    out.append(f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{s1}"/>'
               f'<stop offset=".55" stop-color="{s2}"/><stop offset="1" stop-color="{s3}"/></linearGradient>')
    out.append(f'<radialGradient id="hz" cx=".5" cy="1" r=".7"><stop offset="0" stop-color="{t["horizon"]}" stop-opacity="{t["horizon_op"]}"/>'
               f'<stop offset="1" stop-color="{t["horizon"]}" stop-opacity="0"/></radialGradient>')
    out.append(f'<linearGradient id="tier" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t["g2"]}"/>'
               f'<stop offset="1" stop-color="{t["g1"]}"/></linearGradient>')
    out.append(f'<linearGradient id="snowg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t["fore"]}"/>'
               f'<stop offset="1" stop-color="{t["fore_shade"]}"/></linearGradient>')
    out.append(f'<linearGradient id="gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t["gold1"]}"/>'
               f'<stop offset="1" stop-color="{t["gold2"]}"/></linearGradient>')
    out.append(f'<linearGradient id="goldh" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{t["gold1"]}"/>'
               f'<stop offset="1" stop-color="{t["gold2"]}"/></linearGradient>')
    out.append(f'<linearGradient id="namef" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t["text1"]}"/>'
               f'<stop offset="1" stop-color="{t["text2"]}"/></linearGradient>')
    sc = t["shine"]
    out.append(f'<linearGradient id="shg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{sc}" stop-opacity="0"/>'
               f'<stop offset=".5" stop-color="{sc}" stop-opacity=".95"/><stop offset="1" stop-color="{sc}" stop-opacity="0"/></linearGradient>')
    out.append('<linearGradient id="shg2" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff" stop-opacity=".95"/></linearGradient>')
    out.append('<radialGradient id="moonh"><stop offset="0" stop-color="%s" stop-opacity=".5"/><stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>'
               % (t["moon_glow"], t["moon_glow"]))
    out.append('<radialGradient id="win"><stop offset="0" stop-color="%s" stop-opacity=".8"/><stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>'
               % (t["window"], t["window"]))
    out.append('<linearGradient id="au1" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#34d399" stop-opacity="0"/>'
               '<stop offset=".5" stop-color="#34d399" stop-opacity=".55"/><stop offset="1" stop-color="#60a5fa" stop-opacity="0"/></linearGradient>')
    out.append('<linearGradient id="au2" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#a78bfa" stop-opacity="0"/>'
               '<stop offset=".5" stop-color="#c084fc" stop-opacity=".5"/><stop offset="1" stop-color="#f472b6" stop-opacity="0"/></linearGradient>')
    out.append('<filter id="bl4" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="4"/></filter>'
               '<filter id="bl10" x="-30%" y="-60%" width="160%" height="220%"><feGaussianBlur stdDeviation="10"/></filter>'
               '<filter id="bl22" x="-30%" y="-100%" width="160%" height="300%"><feGaussianBlur stdDeviation="22"/></filter>'
               '<filter id="bl1" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="1.2"/></filter>')
    out.append('<clipPath id="rh"><rect x="960" y="0" width="300" height="%d"/></clipPath>' % H)
    out.append(f'<clipPath id="frame"><rect width="{W}" height="{H}" rx="22"/></clipPath>')
    return "<defs>" + "".join(out) + "</defs>"


def sky(t):
    out = [f'<rect width="{W}" height="{H}" fill="url(#sky)"/>']
    if t["aurora"]:
        out.append('<g filter="url(#bl22)" opacity=".85">'
                   '<path class="au" d="M-40 120 C 200 40, 420 150, 640 80 S 1040 30, 1260 90 L1260 150 C 1040 100, 860 170, 640 140 S 220 90, -40 170 Z" fill="url(#au1)"/>'
                   '<path class="au2" d="M120 80 C 380 20, 600 90, 840 40 S 1120 30, 1300 60 L1300 100 C 1100 80, 900 120, 720 100 S 340 60, 120 120 Z" fill="url(#au2)"/>'
                   '</g>')
    out.append(f'<rect width="{W}" height="{H}" fill="url(#hz)"/>')
    if t["stars"]:
        rnd = random.Random(7)
        for i in range(70):
            x, y = rnd.uniform(0, W), rnd.uniform(0, 190)
            r = rnd.choice([.7, .9, 1.1, 1.4])
            d = rnd.uniform(2, 5)
            out.append(f'<circle class="st" cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="#fff" style="animation-duration:{d:.1f}s;animation-delay:-{rnd.uniform(0, d):.1f}s"/>')
    else:
        rnd = random.Random(9)
        for i in range(16):
            x, y = rnd.uniform(0, W), rnd.uniform(0, 170)
            out.append(f'<path class="st" d="M{x:.0f} {y-3:.0f} V{y+3:.0f} M{x-3:.0f} {y:.0f} H{x+3:.0f}" stroke="#fff" stroke-width="1.2" stroke-linecap="round" '
                       f'style="animation-duration:{rnd.uniform(2.5, 5):.1f}s;animation-delay:-{rnd.uniform(0, 3):.1f}s"/>')
    # luna / sol
    mx, my = 826, 108
    out.append(f'<circle cx="{mx}" cy="{my}" r="64" fill="url(#moonh)"/>')
    out.append(f'<circle cx="{mx}" cy="{my}" r="21" fill="{t["moon"]}"/>')
    if t["stars"]:
        out.append(f'<circle cx="{mx+8}" cy="{my-5}" r="19" fill="#0d1636" opacity=".0"/>')
        for (cx, cy, r) in ((mx - 7, my - 4, 3.6), (mx + 6, my + 7, 2.6), (mx + 3, my - 9, 1.8)):
            out.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#e9dcae" opacity=".7"/>')
    # estrella fugaz (aparece unos instantes cada ciclo)
    if t["stars"]:
        out.append('<g class="sh"><line x1="0" y1="0" x2="-70" y2="-28" stroke="url(#shg2)" stroke-width="2" stroke-linecap="round"/>'
                   '<circle r="2.2" fill="#fff"/></g>')
    return "".join(out)


def bokeh(t):
    """Luces desenfocadas al fondo (como foquitos fuera de foco)."""
    rnd = random.Random(11)
    out = []
    spots = [(540, 200), (610, 238), (660, 180), (760, 214), (820, 150), (1090, 120), (1150, 190), (880, 250),
             (480, 140), (1120, 250)]
    for i, (x, y) in enumerate(spots):
        c = LIGHT_COLORS[i % len(LIGHT_COLORS)]
        r = rnd.choice([10, 14, 18, 24])
        d = rnd.uniform(3.5, 7)
        out.append(f'<circle class="bk" cx="{x}" cy="{y}" r="{r}" fill="{c}" opacity="{.20 * t["bokeh_op"]:.2f}" filter="url(#bl4)" '
                   f'style="animation-duration:{d:.1f}s;animation-delay:-{rnd.uniform(0, d):.1f}s"/>')
    return "".join(out)


def pines(t):
    rnd = random.Random(5)
    far = hill("far")
    out = []
    x = 20
    while x < W:
        h = rnd.uniform(26, 52) * (0.55 if x < 540 else 1.0)
        w = h * .42
        y = far(x) + 3
        out.append(f'<path d="M{x:.0f} {y-h:.0f} L{x-w:.0f} {y:.0f} L{x+w:.0f} {y:.0f} Z" fill="{t["pine"]}"/>'
                   f'<path d="M{x:.0f} {y-h*.62:.0f} L{x-w*1.25:.0f} {y-h*.05:.0f} L{x+w*1.25:.0f} {y-h*.05:.0f} Z" fill="{t["pine"]}"/>')
        x += rnd.uniform(26, 58)
    return "".join(out)


def landscape(t):
    far, mid, fore = hill("far"), hill("mid"), hill("fore")
    out = [f'<path d="{hill_path(far)}" fill="{t["far"]}"/>', pines(t),
           f'<path d="{hill_path(mid)}" fill="{t["mid"]}"/>']
    # nieve en la cresta de la colina media
    pts = " L".join(f"{x:.0f} {mid(x)+1.5:.1f}" for x in range(0, W + 8, 8))
    out.append(f'<path d="M{pts}" fill="none" stroke="{t["mid_snow"]}" stroke-width="3" stroke-linecap="round" opacity=".55"/>')
    out.append(cabin(t, 640))
    return "".join(out)


def cabin(t, x):
    y = hill("mid")(x) + 4
    w, h = 54, 30
    return (
        # humo
        f'<g class="smk"><circle cx="{x+14}" cy="{y-h-26}" r="5" fill="#fff" opacity=".18" filter="url(#bl4)"/>'
        f'<circle cx="{x+19}" cy="{y-h-38}" r="7" fill="#fff" opacity=".12" filter="url(#bl4)"/></g>'
        f'<rect x="{x+10}" y="{y-h-16}" width="9" height="16" fill="{t["cabin"]}"/>'
        f'<rect x="{x}" y="{y-h}" width="{w}" height="{h}" fill="{t["cabin"]}"/>'
        f'<path d="M{x-7} {y-h+2} L{x+w/2} {y-h-24} L{x+w+7} {y-h+2} Z" fill="{t["cabin_roof"]}"/>'
        f'<path d="M{x-7} {y-h+2} L{x+w/2} {y-h-24} L{x+w+7} {y-h+2}" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" opacity=".9"/>'
        f'<circle class="wn" cx="{x+17}" cy="{y-14}" r="18" fill="url(#win)"/>'
        f'<rect x="{x+11}" y="{y-20}" width="12" height="12" rx="1.5" fill="{t["window"]}"/>'
        f'<path d="M{x+17} {y-20} V{y-8} M{x+11} {y-14} H{x+23}" stroke="{t["cabin"]}" stroke-width="1.2"/>'
        f'<rect x="{x+34}" y="{y-20}" width="10" height="20" rx="1.5" fill="#2a1a10" opacity=".9"/>'
    )


def bulb(x, y, i, scale=1.0, dur=2.4, delay=0.0, op=1.0):
    ci = i % len(LIGHT_COLORS)
    c = LIGHT_COLORS[ci]
    return (f'<g transform="translate({x:.1f} {y:.1f}) scale({scale})" opacity="{op}">'
            f'<g class="tw" style="animation-duration:{dur:.2f}s;animation-delay:-{delay:.2f}s">'
            f'<circle cy="16" r="19" fill="url(#h{ci})"/>'
            f'<path d="M-3.4 0 H3.4 L3 6 H-3 Z" fill="#2b3350"/>'
            f'<path d="M-3 5 C-8 11 -7 19 0 22 C7 19 8 11 3 5 Z" fill="url(#b{ci})"/></g></g>')


def garland(t):
    out = []
    rnd = random.Random(21)
    k = 0
    # cuerda trasera (más chica y tenue) para dar profundidad
    seg = 240
    for x0 in range(-60, W, seg):
        p0, c, p1 = (x0, 6), (x0 + seg / 2, 6 + 46), (x0 + seg, 6)
        out.append(f'<path d="M{p0[0]} {p0[1]} Q{c[0]} {c[1]} {p1[0]} {p1[1]}" fill="none" stroke="{t["wire"]}" stroke-width="1.2" opacity=".55"/>')
        for tt in (.12, .3, .5, .7, .88):
            bx, by = qpt(p0, c, p1, tt)
            out.append(bulb(bx, by, k + 2, .62, rnd.uniform(1.8, 3.4), rnd.uniform(0, 3), .65))
            k += 1
    # cuerda frontal
    seg = 200
    for x0 in range(0, W, seg):
        p0, c, p1 = (x0, 10), (x0 + seg / 2, 10 + 70), (x0 + seg, 10)
        out.append(f'<path d="M{p0[0]} {p0[1]} Q{c[0]} {c[1]} {p1[0]} {p1[1]}" fill="none" stroke="{t["wire"]}" stroke-width="1.8"/>')
        for tt in (.14, .32, .5, .68, .86):
            bx, by = qpt(p0, c, p1, tt)
            out.append(bulb(bx, by, k, 1.0, rnd.uniform(1.5, 3.2), rnd.uniform(0, 3)))
            k += 1
    return "".join(out)


def tier_d(cx, top, bot, hw, n):
    d = f"M{cx} {top} Q{cx - hw*.30:.1f} {top+(bot-top)*.55:.1f} {cx - hw} {bot}"
    step = 2 * hw / n
    for i in range(n):
        x0 = cx - hw + i * step
        d += f" Q{x0 + step/2:.1f} {bot-13} {x0 + step:.1f} {bot}"
    d += f" Q{cx + hw*.30:.1f} {top+(bot-top)*.55:.1f} {cx} {top} Z"
    return d


def scallop_d(cx, bot, hw, n):
    """Solo el borde inferior festoneado de una rama (para la nieve)."""
    step = 2 * hw / n
    d = f"M{cx - hw} {bot}"
    for i in range(n):
        x0 = cx - hw + i * step
        d += f" Q{x0 + step/2:.1f} {bot-13} {x0 + step:.1f} {bot}"
    return d


def tree(t, cx=TREE_CX):
    tiers = [(88, 152, 52), (120, 206, 80), (158, 258, 108), (200, 312, 136)]  # (punta, base, medio ancho)
    out = []
    out.append(f'<linearGradient id="shade" gradientUnits="userSpaceOnUse" x1="{cx-140}" y1="0" x2="{cx+140}" y2="0">'
               f'<stop offset="0" stop-color="#fff" stop-opacity=".10"/><stop offset=".48" stop-color="#000" stop-opacity="0"/>'
               f'<stop offset="1" stop-color="#021208" stop-opacity=".42"/></linearGradient>')
    out.append(f'<ellipse cx="{cx}" cy="334" rx="150" ry="11" fill="#000" opacity=".16" filter="url(#bl4)"/>')
    out.append(f'<rect x="{cx-14}" y="302" width="28" height="34" rx="3" fill="#6b3a1b"/>')
    order = list(reversed(list(enumerate(tiers))))
    for i, (top, bot, hw) in order:
        d = tier_d(cx, top, bot, hw, 2 + i)
        out.append(f'<path d="{d}" fill="url(#tier)"/><path d="{d}" fill="url(#shade)"/>')
        # nieve acumulada en el borde de la rama
        out.append(f'<path d="{scallop_d(cx, bot, hw, 2 + i)}" fill="none" stroke="#fff" stroke-width="4.2" stroke-linecap="round" opacity=".92"/>')
    # guirnalda dorada con cuentas + esferas colgando
    balls = []
    for i, (top, bot, hw) in enumerate(tiers[1:], start=1):
        y = bot - 28
        half = hw * (y - top) / (bot - top) * .92
        p0, c, p1 = (cx - half, y), (cx, y + 28), (cx + half, y)
        out.append(f'<path d="M{p0[0]:.1f} {p0[1]} Q{c[0]} {c[1]} {p1[0]:.1f} {p1[1]}" fill="none" stroke="url(#goldh)" stroke-width="3" '
                   f'stroke-linecap="round" stroke-dasharray="0.1 7.6" class="bead"/>')
        for j, tt in enumerate((.2, .5, .8)):
            bx, by = qpt(p0, c, p1, tt)
            balls.append((bx, by + 10 + (4 if j == 1 else 0), 6.2 + i * .9, (i * 3 + j * 2) % 5))
    for k, (bx, by, r, ci) in enumerate(balls):
        out.append(f'<g class="tw" style="animation-duration:{2 + (k % 4) * .5:.1f}s;animation-delay:-{k * .43:.2f}s">'
                   f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{r*2.4:.1f}" fill="url(#h{ci})"/></g>'
                   f'<line x1="{bx:.1f}" y1="{by-r-3:.1f}" x2="{bx:.1f}" y2="{by-r+.5:.1f}" stroke="#d6b45a" stroke-width="1.2"/>'
                   f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{r:.1f}" fill="url(#o{ci})"/>'
                   f'<circle cx="{bx-r*.35:.1f}" cy="{by-r*.38:.1f}" r="{r*.2:.1f}" fill="#fff" opacity=".85"/>')
    # estrella con rayos y halo
    sy = 76
    out.append(f'<circle class="pu" cx="{cx}" cy="{sy}" r="42" fill="url(#h1)"/>')
    rays = "".join(f'<line x1="{cx+22*math.cos(a):.1f}" y1="{sy+22*math.sin(a):.1f}" x2="{cx+36*math.cos(a):.1f}" y2="{sy+36*math.sin(a):.1f}" '
                   f'stroke="#fde68a" stroke-width="1.6" stroke-linecap="round"/>' for a in [i * math.pi / 4 + .39 for i in range(8)])
    out.append(f'<g class="pu2">{rays}</g>')
    out.append(f'<polygon points="{star_pts(cx, sy, 19, 8.2)}" fill="url(#gold)" stroke="#f59e0b" stroke-width="1.6" stroke-linejoin="round"/>')
    out.append(f'<polygon points="{star_pts(cx, sy, 10, 4.4)}" fill="#fff" opacity=".35"/>')
    return "".join(out)


def foreground(t, cx=TREE_CX):
    """Montículo de nieve al pie del árbol y regalos con moño."""
    fore = hill("fore")
    out = [f'<path d="{hill_path(fore)}" fill="url(#snowg)"/>']
    pts = " L".join(f"{x:.0f} {fore(x)+1.2:.1f}" for x in range(0, W + 8, 8))
    out.append(f'<path d="M{pts}" fill="none" stroke="#fff" stroke-width="2" opacity=".6"/>')
    rnd = random.Random(3)
    for _ in range(26):
        x = rnd.uniform(0, W)
        y = fore(x) + rnd.uniform(6, 16)
        out.append(f'<circle class="st" cx="{x:.0f}" cy="{y:.0f}" r="1.1" fill="#fff" style="animation-duration:{rnd.uniform(2, 4):.1f}s;animation-delay:-{rnd.uniform(0, 3):.1f}s"/>')
    gifts = [(cx - 168, 326, 40, 32, "#e11d48", "#fde68a"), (cx - 118, 334, 28, 22, "#0ea5e9", "#ffffff"),
             (cx + 92, 324, 42, 34, "#7c3aed", "#fde68a"), (cx + 140, 336, 28, 20, "#16a34a", "#ffffff"),
             (cx - 72, 338, 22, 17, "#f59e0b", "#7c2d12")]
    for gx, gy, gw, gh, c1, c2 in gifts:
        mx = gx + gw / 2
        out.append(f'<ellipse cx="{mx}" cy="{gy+gh}" rx="{gw*.62:.1f}" ry="3" fill="#000" opacity=".14"/>'
                   f'<rect x="{gx}" y="{gy}" width="{gw}" height="{gh}" rx="2.5" fill="{c1}"/>'
                   f'<rect x="{gx}" y="{gy}" width="{gw}" height="{gh*.26:.1f}" rx="2.5" fill="#fff" opacity=".16"/>'
                   f'<rect x="{mx-2.6}" y="{gy}" width="5.2" height="{gh}" fill="{c2}"/>'
                   f'<rect x="{gx}" y="{gy+gh/2-2.6}" width="{gw}" height="5.2" fill="{c2}"/>'
                   f'<path d="M{mx} {gy} C{mx-12} {gy-10} {mx-14} {gy-1} {mx} {gy} C{mx+14} {gy-1} {mx+12} {gy-10} {mx} {gy} Z" fill="{c2}"/>'
                   f'<circle cx="{mx}" cy="{gy}" r="2.4" fill="{c2}"/>')
    return "".join(out)


def snow(t):
    out = []
    rnd = random.Random(2026)
    layers = [  # (cantidad, radio, opacidad, duración, filtro)
        (46, (.8, 1.4), .55, (15, 24), ""),
        (34, (1.7, 2.5), .85, (9, 15), ""),
        (10, (3.4, 4.8), .8, (6, 9), ' filter="url(#bl1)"'),
    ]
    for n, (r0, r1), op, (d0, d1), flt in layers:
        for _ in range(n):
            x = rnd.uniform(-20, W + 20)
            r = rnd.uniform(r0, r1)
            dur = rnd.uniform(d0, d1)
            dx = rnd.uniform(-60, 60)
            sw = rnd.uniform(3, 6)
            out.append(f'<g class="sw" style="animation-duration:{sw:.1f}s;animation-delay:-{rnd.uniform(0, sw):.1f}s">'
                       f'<circle class="sn" cx="{x:.0f}" cy="0" r="{r:.1f}" fill="{t["snow"]}" opacity="{op}"{flt} '
                       f'style="--dx:{dx:.0f}px;animation-duration:{dur:.1f}s;animation-delay:-{rnd.uniform(0, dur):.1f}s"/></g>')
    return "".join(out)


def snowflake(cx, cy, r, color, sw=1.5):
    segs = []
    for i in range(6):
        a = i * math.pi / 3
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        segs.append(f"M{cx:.1f} {cy:.1f} L{x:.1f} {y:.1f}")
        mx, my = cx + r * .62 * math.cos(a), cy + r * .62 * math.sin(a)
        for s in (-1, 1):
            b = a + s * math.pi / 4
            segs.append(f"M{mx:.1f} {my:.1f} L{mx + r*.3*math.cos(b):.1f} {my + r*.3*math.sin(b):.1f}")
    return f'<path d="{" ".join(segs)}" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" fill="none"/>'


def texts(t):
    out = []
    # kicker
    kd, kw = text_path(INTER + "Inter-SemiBold.otf", KICKER, 12.5, TX + 22, 104, tracking=3.4)
    out.append(snowflake(TX + 8, 99.5, 7.5, t["gold2"], 1.4))
    out.append(f'<path d="{kd}" fill="{t["gold2"]}"/>')
    out.append(f'<rect x="{TX + 22 + kw + 14:.0f}" y="99" width="46" height="1.6" rx=".8" fill="url(#goldh)" opacity=".8"/>')
    # nombre (con brillo que barre el texto)
    nd, nw = text_path(INTER + "Inter-ExtraBold.otf", NAME, 50, TX, 166, tracking=-1.0)
    out.append(f'<path d="{nd}" fill="{t["gold2"]}" opacity=".55" filter="url(#bl10)"/>')
    out.append(f'<path d="{nd}" fill="url(#namef)"/>')
    out.append(f'<clipPath id="nc"><path d="{nd}"/></clipPath>')
    out.append(f'<g clip-path="url(#nc)"><rect class="shine" x="{TX-160}" y="110" width="150" height="70" fill="url(#shg)" transform="skewX(-18)"/></g>')
    # subtítulo
    sd, sw_ = text_path(INTER + "Inter-Regular.otf", SUBTITLE, 19.5, TX, 202)
    out.append(f'<path d="{sd}" fill="{t["sub"]}"/>')
    # deseo
    wd, ww = text_path(INTER + "Inter-MediumItalic.otf", WISH, 21, TX, 238)
    out.append(f'<path d="{wd}" fill="url(#goldh)"/>')
    # chips de stack
    cx = TX
    for lb in CHIPS:
        d, w = text_path(MONO_TTF, lb, 12, 0, 0)
        pw = w + 24
        out.append(f'<rect x="{cx:.1f}" y="262" width="{pw:.1f}" height="27" rx="13.5" fill="{t["chip_bg"]}" fill-opacity="{t["chip_bg_op"]}" stroke="{t["chip_bd"]}" stroke-opacity=".7"/>')
        d, _ = text_path(MONO_TTF, lb, 12, cx + 12, 280)
        out.append(f'<path d="{d}" fill="{t["chip_tx"]}"/>')
        cx += pw + 9
    return "".join(out), nw


STYLE = f"""
@keyframes tw{{0%,100%{{opacity:.38}}50%{{opacity:1}}}}
@keyframes st{{0%,100%{{opacity:.25}}50%{{opacity:1}}}}
@keyframes fall{{from{{transform:translate(0,-24px)}}to{{transform:translate(var(--dx),{H+30}px)}}}}
@keyframes sway{{from{{transform:translateX(-9px)}}to{{transform:translateX(9px)}}}}
@keyframes pu{{0%,100%{{opacity:.45}}50%{{opacity:1}}}}
@keyframes bk{{0%,100%{{opacity:.10}}50%{{opacity:.34}}}}
@keyframes au{{0%,100%{{transform:translateX(-30px);opacity:.75}}50%{{transform:translateX(30px);opacity:1}}}}
@keyframes au2{{0%,100%{{transform:translateX(26px)}}50%{{transform:translateX(-26px)}}}}
@keyframes shine{{0%,55%{{transform:translateX(0) skewX(-18deg)}}100%{{transform:translateX(980px) skewX(-18deg)}}}}
@keyframes shoot{{0%,86%{{opacity:0;transform:translate(430px,18px)}}88%{{opacity:1}}95%{{opacity:0;transform:translate(160px,128px)}}100%{{opacity:0;transform:translate(160px,128px)}}}}
@keyframes smoke{{0%{{transform:translate(0,0);opacity:.9}}100%{{transform:translate(10px,-22px);opacity:0}}}}
@keyframes win{{0%,100%{{opacity:.7}}45%{{opacity:1}}60%{{opacity:.82}}}}
@keyframes bead{{from{{stroke-dashoffset:0}}to{{stroke-dashoffset:-15.2}}}}
.tw{{animation:tw 2.4s ease-in-out infinite}}
.st{{animation:st 3s ease-in-out infinite}}
.sn{{animation:fall linear infinite}}
.sw{{animation:sway 4s ease-in-out infinite alternate}}
.pu{{animation:pu 3s ease-in-out infinite}}
.pu2{{animation:pu 3s ease-in-out infinite;animation-delay:-1.2s}}
.bk{{animation:bk 5s ease-in-out infinite}}
.au{{animation:au 16s ease-in-out infinite}}
.au2{{animation:au2 20s ease-in-out infinite}}
.shine{{animation:shine 7s ease-in-out infinite}}
.sh{{animation:shoot 11s linear infinite}}
.smk{{animation:smoke 5s ease-out infinite}}
.wn{{animation:win 3.6s ease-in-out infinite}}
.bead{{animation:bead 2.4s linear infinite}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
"""


def banner(t, mode):
    txt, _ = texts(t)
    label = f"{NAME} — Feliz Navidad"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{esc(label)}">
<title>{esc(label)}</title>
<style>{STYLE}</style>
{defs(t)}
<g clip-path="url(#frame)">
{sky(t)}
{bokeh(t)}
{landscape(t)}
{tree(t)}
{foreground(t)}
{snow(t)}
{garland(t)}
{txt}
</g>
<rect x=".75" y=".75" width="{W-1.5}" height="{H-1.5}" rx="22" fill="none" stroke="{t["border"]}" stroke-width="1.5"/>
</svg>'''


def main():
    for name, t in THEMES.items():
        svg = banner(t, name)
        (ASSETS / f"navidad-{name}.svg").write_text(svg, encoding="utf-8")
        print(f"navidad-{name}.svg  {len(svg)/1024:.0f} KB")


if __name__ == "__main__":
    main()
