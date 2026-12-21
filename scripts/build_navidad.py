#!/usr/bin/env python3
"""Genera el banner navideño del perfil (modo oscuro y claro).

Uso:  python scripts/build_navidad.py
Salida: assets/navidad-dark.svg y assets/navidad-light.svg
"""
from __future__ import annotations
import html
import math
import random
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
ASSETS.mkdir(exist_ok=True)

SANS = "'Segoe UI',Ubuntu,'Helvetica Neue',Arial,sans-serif"
MONO = "'JetBrains Mono','Cascadia Code',Consolas,'DejaVu Sans Mono',monospace"

# ----------------------------------------------------------------- CONTENIDO
KICKER = "FELICES FIESTAS · 2026"
NAME = "Paulo César Pérez Martínez"
SUBTITLE = "Desarrollo web y de software · Morelia"
WISH = "Feliz Navidad y próspero 2027"
CHIPS = ["Next.js", "TypeScript", "Spring Boot", "PostgreSQL"]
# ---------------------------------------------------------------------------

W, H = 1200, 340
LIGHTS = ["#ef4444", "#fbbf24", "#22c55e", "#38bdf8"]

THEMES = {
    "dark": dict(sky1="#0b1020", sky2="#16224a", text="#f1f5f9", muted="#94a3b8",
                 gold="#fbbf24", chip_bg="#111a33", chip_bd="#2b3a66", chip_tx="#7dd3fc",
                 snow="#ffffff", snow_op=".85", ground="#e2e8f0", ground2="#cbd5e1",
                 g1="#166534", g2="#22c55e", trunk="#78350f", border="#2b3a66", wire="#475569"),
    "light": dict(sky1="#dbeafe", sky2="#f8fafc", text="#0f172a", muted="#475569",
                  gold="#d97706", chip_bg="#ffffff", chip_bd="#bfdbfe", chip_tx="#0369a1",
                  snow="#93c5fd", snow_op=".9", ground="#ffffff", ground2="#e0ecff",
                  g1="#14532d", g2="#16a34a", trunk="#78350f", border="#bfdbfe", wire="#94a3b8"),
}


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def chip_w(label: str, size: float = 12) -> float:
    return len(label) * size * 0.62 + 20


def chips(t, x, y):
    out, cx = [], x
    for lb in CHIPS:
        w = chip_w(lb)
        out.append(f'<rect x="{cx:.1f}" y="{y}" width="{w:.1f}" height="26" rx="13" fill="{t["chip_bg"]}" stroke="{t["chip_bd"]}"/>'
                   f'<text x="{cx + w/2:.1f}" y="{y+17.5}" text-anchor="middle" style="font:12px {MONO};fill:{t["chip_tx"]}">{esc(lb)}</text>')
        cx += w + 8
    return "".join(out)


def garland(t):
    """Cable con focos que cuelga en arcos a lo ancho del banner."""
    parts, bulbs, k = [], [], 0
    seg = 200
    for x0 in range(0, W, seg):
        p0, c, p1 = (x0, 12), (x0 + seg / 2, 12 + 64), (x0 + seg, 12)
        parts.append(f"M{p0[0]} {p0[1]} Q{c[0]} {c[1]} {p1[0]} {p1[1]}")
        for tt in (0.14, 0.32, 0.5, 0.68, 0.86):
            bx = (1 - tt) ** 2 * p0[0] + 2 * (1 - tt) * tt * c[0] + tt ** 2 * p1[0]
            by = (1 - tt) ** 2 * p0[1] + 2 * (1 - tt) * tt * c[1] + tt ** 2 * p1[1]
            col = LIGHTS[k % len(LIGHTS)]
            delay = (k * 0.37) % 2.4
            bulbs.append(
                f'<rect x="{bx-2.5:.1f}" y="{by:.1f}" width="5" height="5" rx="1" fill="{t["wire"]}"/>'
                f'<g class="tw" style="animation-delay:-{delay:.2f}s">'
                f'<circle cx="{bx:.1f}" cy="{by+12:.1f}" r="11" fill="{col}" opacity=".16"/>'
                f'<ellipse cx="{bx:.1f}" cy="{by+11:.1f}" rx="4.6" ry="6.4" fill="{col}"/></g>')
            k += 1
    return (f'<path d="{" ".join(parts)}" fill="none" stroke="{t["wire"]}" stroke-width="1.6"/>' + "".join(bulbs))


def snow(t, n=70):
    rnd = random.Random(2026)
    flakes = []
    for _ in range(n):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H)
        r = rnd.choice([1.2, 1.6, 2.0, 2.6, 3.2])
        dur, dx = rnd.uniform(7, 15), rnd.uniform(-45, 45)
        delay = rnd.uniform(0, dur)
        flakes.append(f'<circle class="sn" cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="{t["snow"]}" opacity="{t["snow_op"]}" '
                      f'style="--dx:{dx:.0f}px;animation-duration:{dur:.1f}s;animation-delay:-{delay:.1f}s"/>')
    return "".join(flakes)


def star(cx, cy, r1, r2):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        r = r1 if i % 2 == 0 else r2
        pts.append(f"{cx + r*math.cos(ang):.1f},{cy + r*math.sin(ang):.1f}")
    return " ".join(pts)


def tree(t, cx=985, base=292):
    tiers = [(74, 150, 54), (112, 196, 82), (150, 240, 112), (186, 284, 140)]  # (punta_y, base_y, mitad_ancho)
    out = [f'<defs><linearGradient id="tr" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t["g2"]}"/>'
           f'<stop offset="1" stop-color="{t["g1"]}"/></linearGradient></defs>']
    out.append(f'<rect x="{cx-14}" y="{base-6}" width="28" height="34" rx="3" fill="{t["trunk"]}"/>')
    for top, bot, hw in reversed(tiers):
        out.append(f'<polygon points="{cx},{top} {cx-hw},{bot} {cx+hw},{bot}" fill="url(#tr)"/>')
    # nieve sobre el borde de cada nivel
    for top, bot, hw in tiers:
        out.append(f'<path d="M{cx-hw*0.42:.0f} {bot-(bot-top)*0.42:.0f} Q{cx} {bot-(bot-top)*0.62:.0f} {cx+hw*0.42:.0f} {bot-(bot-top)*0.42:.0f}" '
                   f'fill="none" stroke="#ffffff" stroke-width="3" stroke-linecap="round" opacity=".75"/>')
    # esferas
    balls = [(960, 140, "#ef4444"), (1002, 160, "#fbbf24"), (948, 196, "#38bdf8"), (990, 214, "#ef4444"),
             (1030, 232, "#fbbf24"), (934, 246, "#fbbf24"), (976, 262, "#38bdf8"), (1018, 268, "#ef4444"),
             (900, 276, "#ef4444"), (1066, 280, "#38bdf8")]
    for i, (bx, by, col) in enumerate(balls):
        out.append(f'<g class="tw" style="animation-delay:-{(i*0.53)%2.6:.2f}s"><circle cx="{bx}" cy="{by}" r="9" fill="{col}" opacity=".18"/>'
                   f'<circle cx="{bx}" cy="{by}" r="5" fill="{col}"/><circle cx="{bx-1.6}" cy="{by-1.8}" r="1.4" fill="#fff" opacity=".8"/></g>')
    # estrella
    out.append(f'<circle class="pu" cx="{cx}" cy="64" r="26" fill="{t["gold"]}" opacity=".22"/>'
               f'<polygon points="{star(cx, 66, 17, 7.5)}" fill="#fbbf24" stroke="#f59e0b" stroke-width="1.2" stroke-linejoin="round"/>')
    # regalos
    gifts = [(cx - 118, 300, 34, 28, "#ef4444", "#fde68a"), (cx - 78, 308, 26, 20, "#38bdf8", "#ffffff"),
             (cx + 62, 298, 36, 30, "#a78bfa", "#fde68a"), (cx + 104, 310, 24, 18, "#22c55e", "#ffffff")]
    for gx, gy, gw, gh, c1, c2 in gifts:
        out.append(f'<rect x="{gx}" y="{gy}" width="{gw}" height="{gh}" rx="2" fill="{c1}"/>'
                   f'<rect x="{gx+gw/2-2.5}" y="{gy}" width="5" height="{gh}" fill="{c2}"/>'
                   f'<rect x="{gx}" y="{gy+gh/2-2.5}" width="{gw}" height="5" fill="{c2}"/>')
    return "".join(out)


def banner(t, name):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{esc(NAME)} — Feliz Navidad">
<title>{esc(NAME)} — Feliz Navidad</title>
<style>
@keyframes tw{{0%,100%{{opacity:.35}}50%{{opacity:1}}}}
@keyframes fall{{from{{transform:translate(0,-30px)}}to{{transform:translate(var(--dx),{H+40}px)}}}}
@keyframes pu{{0%,100%{{opacity:.15}}50%{{opacity:.45}}}}
.tw{{animation:tw 2.4s ease-in-out infinite}}
.sn{{animation:fall linear infinite}}
.pu{{animation:pu 2.8s ease-in-out infinite}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t["sky1"]}"/><stop offset="1" stop-color="{t["sky2"]}"/></linearGradient>
<clipPath id="clip"><rect x="0" y="0" width="{W}" height="{H}" rx="20"/></clipPath>
</defs>
<g clip-path="url(#clip)">
<rect width="{W}" height="{H}" fill="url(#sky)"/>
<ellipse cx="{W/2}" cy="{H+30}" rx="{W*0.62}" ry="46" fill="{t["ground2"]}"/>
<ellipse cx="{W/2}" cy="{H+44}" rx="{W*0.58}" ry="46" fill="{t["ground"]}"/>
{tree(t)}
{snow(t)}
{garland(t)}
<text x="72" y="116" style="font:700 13px {MONO};letter-spacing:4px;fill:{t["gold"]}">&#10052; {esc(KICKER)}</text>
<text x="72" y="170" style="font:800 46px {SANS};fill:{t["text"]}">{esc(NAME)}</text>
<text x="72" y="206" style="font:400 19px {SANS};fill:{t["text"]}">{esc(SUBTITLE)}</text>
<text x="72" y="234" style="font:400 14px {MONO};fill:{t["muted"]}">{esc(WISH)}</text>
{chips(t, 72, 256)}
</g>
<rect x=".75" y=".75" width="{W-1.5}" height="{H-1.5}" rx="20" fill="none" stroke="{t["border"]}" stroke-width="1.5"/>
</svg>'''


def main():
    for name, t in THEMES.items():
        (ASSETS / f"navidad-{name}.svg").write_text(banner(t, name), encoding="utf-8")
    print("SVG navideños generados en", ASSETS)


if __name__ == "__main__":
    main()
