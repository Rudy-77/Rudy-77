#!/usr/bin/env python3
"""Genera las secciones de abajo del perfil: resumen, tarjetas de proyectos y
contribuciones en equipo (modo oscuro y claro).

Mismo lenguaje visual que el banner navideño: foquitos arriba, texto en trazos
(GitHub no carga fuentes externas) y datos que salen del historial de git.

Uso:  python scripts/build_perfil.py
Salida: assets/resumen-*.svg, assets/tarjeta-*-*.svg, assets/equipo-*.svg
"""
from __future__ import annotations
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_navidad import INTER, MONO_TTF, LIGHT_COLORS, esc, qpt, text_path  # noqa: E402

ASSETS = Path(__file__).resolve().parent.parent / "assets"
MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
REG, SEMI, BOLD, XBOLD = (INTER + f for f in ("Inter-Regular.otf", "Inter-SemiBold.otf", "Inter-Bold.otf", "Inter-ExtraBold.otf"))

THEMES = {
    "dark": dict(bg1="#0e1733", bg2="#0a1124", border="#27396f", text="#e8efff", muted="#8ea3d1", accent="#67e8f9",
                 green="#34d399", gold="#fbbf24", div="#1f2d5c", chip_bg="#ffffff", chip_op=".06", chip_bd="#36519a",
                 chip_tx="#c3d8ff", pill_bg="#122046", pill_bd="#2f4690", pill_tx="#dbe7ff", box_bg="#ffffff", box_op=".04",
                 box_bd="#2a3d78", wire="#3a4a78", glow=".5"),
    "light": dict(bg1="#ffffff", bg2="#f2f7ff", border="#b9cdee", text="#0b1b3f", muted="#4c618f", accent="#0369a1",
                  green="#059669", gold="#b45309", div="#d6e2f7", chip_bg="#ffffff", chip_op=".9", chip_bd="#9db9e6",
                  chip_tx="#1e40af", pill_bg="#eaf2ff", pill_bd="#9db9e6", pill_tx="#1e3a8a", box_bg="#ffffff", box_op=".8",
                  box_bd="#c6d7f2", wire="#8aa0c8", glow=".35"),
}

# ----------------------------------------------------------------- DATOS
# Cifras: commits propios SIN merges (git log --no-merges), tomadas del historial de cada repo.
PROJECTS = [
    dict(slug="hackapony", letter="R", c1="#14b8a6", c2="#22c55e", repo="EnrMar17/Hackapony",
         title="RutaSegura ITM", sub="1.er lugar · HackaPony 2026",
         bullets=["Panel del mapa y UX móvil de la app", "Reporte de incidencias en un toque",
                  "UX del selector «¿A dónde vas?» y del feed"],
         metrics=[("Equipo", "4"), ("Mis commits", "64"), ("Rol", "Front-end / UX")],
         flow=["PANEL", "RUTA", "PARADA", "REPORTE"], chips=["Next.js", "Supabase", "MapLibre", "TypeScript"]),
    dict(slug="caam", letter="C", c1="#6366f1", c2="#38bdf8", repo="TonyMed12/Adopciones-CAAM",
         title="Adopciones CAAM", sub="Centro de Atención Animal · Morelia",
         bullets=["Dashboards de admin y de usuario", "Flujo de adopción hasta agendar cita",
                  "Módulo de cifrado AES-256-GCM"],
         metrics=[("Equipo", "6"), ("Mis commits", "18"), ("Rol", "Front-end")],
         flow=["SOLICITUD", "CITA", "ADOPCIÓN", "SEGUIMIENTO"], chips=["Next.js", "TypeScript", "Supabase", "Tailwind"]),
    dict(slug="projexus", letter="P", c1="#f59e0b", c2="#ef4444", repo="TonyMed12/ProjeXus",
         title="ProjeXus", sub="Convocatorias y evaluación de proyectos",
         bullets=["Registro de jueces y validación de roles", "Equipos y convocatorias con filtros y PDF",
                  "Dashboards: admin, estudiante y juez"],
         metrics=[("Equipo", "4"), ("Mis commits", "14"), ("Rol", "Full-stack")],
         flow=["CONVOCATORIA", "EQUIPOS", "EVALUACIÓN", "PDF"], chips=["Next.js", "Spring Boot", "PostgreSQL"]),
    dict(slug="kuni", letter="K", c1="#3b82f6", c2="#06b6d4", repo="EnrMar17/Kuni",
         title="Kuni", sub="Pacientes con diabetes e hipertensión",
         bullets=["Lógica de dominio y pruebas unitarias", "Alta y edición de pacientes (UI + datos)",
                  "Modelo de ML y predicción de trayectoria"],
         metrics=[("Equipo", "3"), ("Mis commits", "24"), ("Rol", "Full-stack")],
         flow=["PACIENTE", "DOMINIO", "ML", "REPORTE"], chips=["Next.js", "TypeScript", "PostgreSQL", "Vitest"]),
    dict(slug="ia", letter="IA", c1="#ec4899", c2="#8b5cf6", repo="Rudy-77/IA",
         title="Inteligencia Artificial", sub="Proyectos de la materia · 2026",
         bullets=["Agente que juega: árbol y red neuronal", "CNN desde cero: rostros, 97.8 % en prueba",
                  "Fine-tuning de Stable Diffusion con LoRA"],
         metrics=[("Proyectos", "3"), ("CNN rostros", "97.8 %"), ("Lenguaje", "Python")],
         flow=["DATASET", "ENTRENAR", "EVALUAR", "PRUEBA"], chips=["Python", "Keras", "TensorFlow", "OpenCV"]),
    dict(slug="portafolio", letter="P", c1="#22d3ee", c2="#6366f1", repo="Rudy-77/Portafolio",
         title="Portafolio", sub="Sitio personal · Vercel",
         bullets=["Proyectos, stack y contacto en línea", "Hecho con React 19, Vite y Tailwind",
                  "Rediseño en curso: casos de estudio, ES/EN"],
         metrics=[("Estado", "En línea"), ("Rediseño", "En curso"), ("Rol", "Autor")],
         flow=["DISEÑO", "REACT", "VERCEL"], chips=["React", "Vite", "Tailwind CSS"]),
]
TEAM = [("RutaSegura ITM", "Front-end / UX", 64, "#14b8a6"), ("Kuni", "Full-stack", 24, "#3b82f6"),
        ("Adopciones CAAM", "Front-end", 18, "#6366f1"), ("ProjeXus", "Full-stack", 14, "#f59e0b")]


# ---------------------------------------------------------------- HELPERS
def T(font, text, size, x, y, fill, tracking=0.0, anchor="start", maxw=None, op=None, minsize=None):
    """Texto en trazos. Si no cabe en maxw reduce el tamaño (hasta minsize) o falla."""
    s = size
    while True:
        d, w = text_path(font, text, s, 0, 0, tracking)
        if maxw is None or w <= maxw:
            break
        s -= .2
        if s < (minsize or size - 1.6):
            raise ValueError(f"no cabe: {text!r} ({w:.0f}px > {maxw})")
    x0 = x - w if anchor == "end" else x - w / 2 if anchor == "middle" else x
    d, w = text_path(font, text, s, x0, y, tracking)
    o = f' opacity="{op}"' if op else ""
    return f'<path d="{d}" fill="{fill}"{o}/>', w


def tw(font, text, size, tracking=0.0):
    return text_path(font, text, size, 0, 0, tracking)[1]


def arrow(x, y, color):
    return (f'<path d="M{x:.1f} {y} H{x+12:.1f} M{x+8:.1f} {y-3.5} L{x+12.5:.1f} {y} L{x+8:.1f} {y+3.5}" '
            f'fill="none" stroke="{color}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>')


def pills(t, items, x, y, maxw):
    """Cadena de pastillas con flechas; devuelve (svg, ancho)."""
    out, cx = [], x
    for i, it in enumerate(items):
        w = tw(MONO_B, it, 10, .6) + 20
        out.append(f'<rect x="{cx:.1f}" y="{y}" width="{w:.1f}" height="24" rx="12" fill="{t["pill_bg"]}" stroke="{t["pill_bd"]}"/>')
        out.append(f'<circle cx="{cx+10:.1f}" cy="{y+12}" r="2.4" fill="{LIGHT_COLORS[i % 5]}"/>')
        p, _ = T(MONO_B, it, 10, cx + 17, y + 15.6, t["pill_tx"], .6)
        out.append(p)
        cx += w + 8
        if i < len(items) - 1:
            out.append(arrow(cx, y + 12, t["muted"]))
            cx += 22
    if cx - 6 - x > maxw:
        raise ValueError(f"flujo muy ancho: {items} ({cx-6-x:.0f} > {maxw})")
    return "".join(out), cx - x


def chips(t, items, x, y):
    out, cx = [], x
    for it in items:
        w = tw(MONO_TTF, it, 10.5) + 20
        out.append(f'<rect x="{cx:.1f}" y="{y}" width="{w:.1f}" height="22" rx="11" fill="{t["chip_bg"]}" fill-opacity="{t["chip_op"]}" stroke="{t["chip_bd"]}" stroke-opacity=".8"/>')
        p, _ = T(MONO_TTF, it, 10.5, cx + 10, y + 15, t["chip_tx"])
        out.append(p)
        cx += w + 7
    return "".join(out)


def bulbs_row(t, width, seed=0):
    """Cuerda de foquitos chiquitos (misma que el banner) para el borde superior."""
    out = [f'<path d="M0 6 ' + " ".join(f"Q{x+60} 21 {x+120} 6" for x in range(0, int(width), 120)) + f'" fill="none" stroke="{t["wire"]}" stroke-width="1.3"/>']
    k = seed
    for x0 in range(0, int(width), 120):
        for tt in (.15, .38, .62, .85):
            bx, by = qpt((x0, 6), (x0 + 60, 21), (x0 + 120, 6), tt)
            if bx > width - 8:
                continue
            ci = k % 5
            dur, dl = 1.8 + (k * 37 % 15) / 10, (k * 53 % 30) / 10
            out.append(f'<g transform="translate({bx:.1f} {by:.1f}) scale(.5)"><g class="tw" style="animation-duration:{dur:.1f}s;animation-delay:-{dl:.1f}s">'
                       f'<circle cy="14" r="16" fill="url(#h{ci})"/><path d="M-3.4 0H3.4L3 6H-3Z" fill="#2b3350"/>'
                       f'<path d="M-3 5C-8 11-7 19 0 22C7 19 8 11 3 5Z" fill="url(#b{ci})"/></g></g>')
            k += 1
    return "".join(out)


def common_defs(t, w, h, tile=None):
    out = []
    for i, c in enumerate(LIGHT_COLORS):
        out.append(f'<radialGradient id="b{i}" cx=".38" cy=".32" r=".8"><stop offset="0" stop-color="#fff" stop-opacity=".95"/>'
                   f'<stop offset=".35" stop-color="{c}"/><stop offset="1" stop-color="{c}" stop-opacity=".75"/></radialGradient>'
                   f'<radialGradient id="h{i}"><stop offset="0" stop-color="{c}" stop-opacity="{t["glow"]}"/>'
                   f'<stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>')
    out.append(f'<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t["bg1"]}"/><stop offset="1" stop-color="{t["bg2"]}"/></linearGradient>')
    out.append(f'<clipPath id="fr"><rect width="{w}" height="{h}" rx="18"/></clipPath>')
    if tile:
        out.append(f'<linearGradient id="tile" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{tile[0]}"/><stop offset="1" stop-color="{tile[1]}"/></linearGradient>')
    return "<defs>" + "".join(out) + "</defs>"


STYLE = ("@keyframes tw{0%,100%{opacity:.4}50%{opacity:1}}@keyframes ps{0%,100%{opacity:.55}50%{opacity:1}}"
         ".tw{animation:tw 2.4s ease-in-out infinite}.ps{animation:ps 2.2s ease-in-out infinite}"
         "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")


def wrap(t, w, h, body, label, tile=None):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">'
            f'<title>{esc(label)}</title><style>{STYLE}</style>{common_defs(t, w, h, tile)}'
            f'<g clip-path="url(#fr)"><rect width="{w}" height="{h}" fill="url(#bg)"/>{body}</g>'
            f'<rect x=".75" y=".75" width="{w-1.5}" height="{h-1.5}" rx="18" fill="none" stroke="{t["border"]}" stroke-width="1.5"/></svg>')


# ---------------------------------------------------------------- TARJETA
def card(t, p):
    W, H = 480, 348
    o = [bulbs_row(t, W, seed=len(p["slug"]))]
    o.append(f'<circle cx="30" cy="45" r="3" fill="{t["green"]}"/>')
    o.append(T(MONO_TTF, p["repo"], 11, 40, 49, t["muted"])[0])
    o.append(f'<rect x="24" y="58" width="{W-48}" height="1" fill="{t["div"]}"/>')
    # logo + título
    o.append(f'<rect x="24" y="72" width="44" height="44" rx="12" fill="url(#tile)"/>')
    o.append(T(XBOLD, p["letter"], 20 if len(p["letter"]) == 1 else 17, 46, 100, "#fff", anchor="middle")[0])
    o.append(T(BOLD, p["title"], 20, 80, 93, t["text"], maxw=W - 104)[0])
    o.append(T(MONO_TTF, p["sub"], 11.5, 80, 111, t["muted"], maxw=W - 104, minsize=9)[0])
    # columnas
    o.append(T(MONO_B, "MI CONTRIBUCIÓN", 10, 24, 148, t["accent"], 2)[0])
    o.append(T(MONO_B, "EN NÚMEROS", 10, 324, 148, t["accent"], 2)[0])
    o.append(f'<rect x="306" y="136" width="1" height="102" fill="{t["div"]}"/>')
    for i, b in enumerate(p["bullets"]):
        y = 174 + i * 26
        o.append(f'<circle cx="29" cy="{y-4}" r="2.7" fill="{t["green"]}"/>')
        o.append(T(REG, b, 12.8, 40, y, t["text"], maxw=254, minsize=11)[0])
    for i, (lb, val) in enumerate(p["metrics"]):
        y = 174 + i * 26
        o.append(T(MONO_TTF, lb, 11, 324, y, t["muted"])[0])
        o.append(T(BOLD, val, 14, W - 24, y, t["accent"], anchor="end", maxw=112, minsize=11)[0])
    o.append(f'<rect x="24" y="250" width="{W-48}" height="1" fill="{t["div"]}"/>')
    o.append(T(MONO_B, "FLUJO", 10, 24, 270, t["accent"], 2)[0])
    pl, _ = pills(t, p["flow"], 24, 280, W - 48)
    o.append(pl)
    o.append(chips(t, p["chips"], 24, 316))
    return wrap(t, W, H, "".join(o), f'{p["title"]}: {p["sub"]}', (p["c1"], p["c2"]))


# ---------------------------------------------------------------- RESUMEN
def panel(t, x, y, w, h):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{t["box_bg"]}" fill-opacity="{t["box_op"]}" stroke="{t["box_bd"]}"/>'


def overview(t):
    W, H = 1000, 376
    o = [bulbs_row(t, W, 3)]
    o.append(T(MONO_B, "RESUMEN", 11, 28, 46, t["muted"], 3)[0])
    o.append(T(MONO_TTF, "paulo.perfil()", 11, W - 28, 46, t["muted"], anchor="end")[0])
    o.append(f'<rect x="0" y="58" width="{W}" height="1" fill="{t["div"]}"/>')
    py, ph = 72, 232
    # 01 qué construyo
    o.append(panel(t, 16, py, 312, ph))
    o.append(T(MONO_B, "01  QUÉ CONSTRUYO", 10.5, 34, py + 28, t["accent"], 2)[0])
    rows = [("Interfaces web", "Next.js · React · Tailwind · UX móvil", "#34d399"),
            ("Aplicaciones full-stack", "Spring Boot · REST · JWT · PostgreSQL", "#38bdf8"),
            ("Datos e IA", "Supabase · Python · Keras · CNN · LoRA", "#a78bfa")]
    for i, (a, b, c) in enumerate(rows):
        y = py + 54 + i * 44
        o.append(f'<rect x="34" y="{y-4}" width="3.5" height="36" rx="1.7" fill="{c}"/>')
        o.append(T(BOLD, a, 15, 48, y + 10, t["text"], maxw=262)[0])
        o.append(T(MONO_TTF, b, 10.2, 48, y + 28, t["muted"], maxw=262, minsize=8.5)[0])
    o.append(T(REG, "De un hackathon a sistemas con roles,", 12, 34, py + ph - 30, t["muted"])[0])
    o.append(T(REG, "datos y despliegue.", 12, 34, py + ph - 14, t["muted"])[0])
    # 02 en números
    o.append(panel(t, 340, py, 320, ph))
    o.append(T(MONO_B, "02  EN NÚMEROS", 10.5, 358, py + 28, t["accent"], 2)[0])
    boxes = [("1.º", "HACKAPONY 2026", t["gold"]), ("120", "COMMITS EN EQUIPO", t["accent"]),
             ("4", "PROYECTOS EN EQUIPO", t["accent"]), ("97.8 %", "CNN ROSTROS · IA", t["accent"])]
    for i, (v, lb, c) in enumerate(boxes):
        bx, by = 358 + (i % 2) * 150, py + 46 + (i // 2) * 86
        o.append(f'<rect x="{bx}" y="{by}" width="140" height="76" rx="11" fill="{t["box_bg"]}" fill-opacity="{t["box_op"]}" stroke="{t["box_bd"]}"/>')
        o.append(T(XBOLD, v, 26, bx + 14, by + 38, t["text"] if c != t["gold"] else t["gold"])[0])
        o.append(T(MONO_B, lb, 8.6, bx + 14, by + 60, t["muted"], .8, maxw=114, minsize=7)[0])
    # 03 ahora mismo
    o.append(panel(t, 672, py, 312, ph))
    o.append(T(MONO_B, "03  AHORA MISMO", 10.5, 690, py + 28, t["accent"], 2)[0])
    o.append(f'<circle class="ps" cx="696" cy="{py+58}" r="5" fill="{t["green"]}"/><circle cx="696" cy="{py+58}" r="9" fill="{t["green"]}" opacity=".18"/>')
    o.append(T(BOLD, "Disponible", 16, 712, py + 64, t["text"])[0])
    o.append(T(MONO_TTF, "residencia profesional", 10.5, 690, py + 84, t["muted"])[0])
    o.append(T(MONO_B, "FORMACIÓN", 9, 690, py + 116, t["muted"], 1.8)[0])
    o.append(T(BOLD, "Ing. en Sistemas Computacionales", 13.5, 690, py + 137, t["text"], maxw=280)[0])
    o.append(T(MONO_TTF, "Instituto Tecnológico de Morelia", 10.2, 690, py + 153, t["muted"], maxw=280)[0])
    o.append(T(MONO_B, "RESIDENCIA", 9, 690, py + 183, t["muted"], 1.8)[0])
    o.append(T(BOLD, "11 ene – 11 jun 2027", 13.5, 690, py + 204, t["text"])[0])
    o.append(T(MONO_TTF, "Morelia · desarrollo web y de software", 10.2, 690, py + 220, t["muted"], maxw=280, minsize=8.5)[0])
    # flujo
    o.append(f'<rect x="0" y="{py+ph+14}" width="{W}" height="1" fill="{t["div"]}"/>')
    o.append(T(MONO_B, "FLUJO DE TRABAJO", 9.5, 28, py + ph + 47, t["muted"], 2)[0])
    pl, _ = pills(t, ["CLIENTE · NEXT.JS", "API · SPRING BOOT", "DATOS · POSTGRESQL", "DESPLIEGUE · VERCEL"], 190, py + ph + 32, 780)
    o.append(pl)
    return wrap(t, W, H, "".join(o), "Resumen: qué construyo, cifras y disponibilidad")


# ---------------------------------------------------------------- EQUIPO
def team(t):
    W, H = 1000, 294
    o = [bulbs_row(t, W, 5)]
    o.append(T(MONO_B, "CONTRIBUCIONES EN EQUIPO", 11, 28, 46, t["muted"], 3)[0])
    o.append(T(MONO_TTF, "commits propios · sin merges · historial de git", 10.5, W - 28, 46, t["muted"], anchor="end")[0])
    o.append(f'<rect x="0" y="58" width="{W}" height="1" fill="{t["div"]}"/>')
    mx = max(c for *_, c, _ in TEAM)
    bx, bw = 250, 480
    for i, (name, role, n, col) in enumerate(TEAM):
        y = 86 + i * 42
        o.append(T(BOLD, name, 14, 28, y + 14, t["text"], maxw=190)[0])
        o.append(f'<rect x="{bx}" y="{y}" width="{bw}" height="20" rx="10" fill="{t["box_bg"]}" fill-opacity="{t["box_op"]}" stroke="{t["box_bd"]}"/>')
        w = max(22, bw * n / mx)
        o.append(f'<rect x="{bx}" y="{y}" width="{w:.1f}" height="20" rx="10" fill="{col}" opacity=".9"/>')
        o.append(T(XBOLD, str(n), 13, bx + w + 10 if w < bw - 40 else bx + w - 12, y + 15, t["text"] if w < bw - 40 else "#fff", anchor="start" if w < bw - 40 else "end")[0])
        o.append(T(MONO_TTF, role, 10.5, 756, y + 14, t["muted"], maxw=216)[0])
    total = sum(c for *_, c, _ in TEAM)
    o.append(f'<rect x="0" y="{H-52}" width="{W}" height="1" fill="{t["div"]}"/>')
    o.append(T(XBOLD, str(total), 22, 28, H - 18, t["gold"])[0])
    o.append(T(REG, "commits propios en 4 proyectos de equipo, entre front-end, full-stack y pruebas.", 12.5, 28 + tw(XBOLD, str(total), 22) + 12, H - 20, t["muted"], maxw=W - 120)[0])
    return wrap(t, W, H, "".join(o), f"Contribuciones en equipo: {total} commits propios en 4 proyectos")


def main():
    for mode, t in THEMES.items():
        files = {f"resumen-{mode}.svg": overview(t), f"equipo-{mode}.svg": team(t)}
        for p in PROJECTS:
            files[f"tarjeta-{p['slug']}-{mode}.svg"] = card(t, p)
        for name, svg in files.items():
            (ASSETS / name).write_text(svg, encoding="utf-8")
    print("generados:", len(PROJECTS) * 2 + 4, "SVG")


if __name__ == "__main__":
    main()
