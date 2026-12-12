#!/usr/bin/env python3
"""
Builds the SVG images the profile README shows, in the style of teov.dev:

  assets/hero.svg          the banner: prompt, name, typed roles and the plate-reading network
  assets/card-<slug>.svg   one card per project, laid out like the cards on teov.dev/projects

Run it from anywhere, then commit the SVGs:

  python3 scripts/build_assets.py

Standard library only. The words come from the content files of the portfolio (dev_portfolio/content):
edit them here when those change. Colours mirror dev_portfolio/src/app/globals.css.

GitHub shows README images without loading web fonts, so JetBrains Mono (SIL Open Font License 1.1,
see assets/fonts/README.md) is embedded in every SVG. It's the Latin subset: characters outside it,
like ❯ ↗ → ●, are drawn as shapes instead of typed.
"""

from __future__ import annotations

import base64
import random
import textwrap
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONT = ASSETS / "fonts" / "JetBrainsMono-latin.woff2"

# ── Palette (globals.css) ───────────────────────────────────────────────────────────────────────

BG = "#0a0a0a"
CARD = "#111111"  # --card is white at 3% over the background
FG = "#ededec"
MUTED = "#8b8b88"
IDLE = "#74746f"  # unlit network nodes (network-sim.ts)
SIGNAL = "#ff7a2f"
ADVANCE = 0.6  # every JetBrains Mono glyph is 0.6 em wide, so text width is len × size × 0.6

# ── Hero content (content/site.md) ─────────────────────────────────────────────────────────────

FIRST, LAST = "Teo", "Vozila"
ROLES = ["software developer", "cs student @ riteh", "typescript + python", "next.js + postgres"]
PITCH = (
    "Computer science student at RITEH in Rijeka. I build full-stack web apps "
    "in TypeScript and computer vision tools in Python."
)
AVAILABILITY = "Open to internships"
LOCATION = "Opatija, Croatia"
SITE = "teov.dev"

# The plate the hero network reads, its 5×7 glyphs and look-alikes (dev_portfolio/src/components/hero).
PLATE = "RI 123-AB"
GLYPHS = {
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
}
LOOKALIKES = {"R": "PB", "I": "1L", "1": "I7", "2": "Z7", "3": "8B", "A": "4H", "B": "8R"}

# ── Cards (content/projects/*.md and content/competitions.md) ──────────────────────────────────

CARDS = [
    {
        "slug": "formify",
        "index": "01",
        "meta": ["Web", "2026"],
        "status": "wip",
        "title": "Formify",
        "summary": "A form builder: one-question-at-a-time forms, endpoints any HTML form can post to, "
        "and delivery of every response to email, Slack, Sheets or a signed webhook. Pre-launch.",
        "stats": [("333", "commits, Oct to Dec 2026"), ("56", "Postgres tables"), ("1,140+", "Vitest tests")],
        "stack": ["Next.js 16", "TypeScript", "PostgreSQL 18", "Drizzle ORM", "Better Auth", "Stripe", "Resend",
                  "Cloudflare R2", "Vitest", "Playwright", "fast-check", "Docker", "Dokploy"],
    },
    {
        "slug": "autoskola",
        "index": "02",
        "meta": ["Web", "2026"],
        "status": "wip",
        "title": "Autoskola Plus",
        "summary": "Web and iPhone app for the Croatian driving theory exam: lessons, practice and mock "
        "exams graded by the official rules.",
        "stats": [("13", "lessons"), ("21", "mobile API routes"), ("105", "tests, web and iOS")],
        "stack": ["Next.js 16", "TypeScript", "SwiftUI", "Swift 6", "PostgreSQL", "PGlite", "Drizzle ORM",
                  "Better Auth", "Vitest", "Playwright", "Swift Testing"],
    },
    {
        "slug": "plate-tracker",
        "index": "03",
        "meta": ["Computer vision", "2025"],
        "status": "prototype",
        "title": "PlateTracker",
        "summary": "Real-time license plate recognition for Croatian plates: YOLOv8 detection, object "
        "tracking and OCR that votes across frames before it trusts a read.",
        "stats": [("45 px", "smallest plate it reads"), ("4", "binarisations scored per crop"),
                  ("2", "valid reads before it votes")],
        "stack": ["Python", "OpenCV", "YOLOv8", "PaddleOCR", "NumPy", "FastALPR"],
    },
    {
        "slug": "hacknite",
        "index": None,
        "meta": ["CTF", "Oct 2022"],
        "result": "1st place",
        "title": "Hacknite 3.0",
        "summary": "Two days, 35 challenges, team NullDev. How we solved every one: a buffer overflow "
        "found from leaked addresses, an integer overflow in a malloc size, SQL injection, cookie "
        "tampering and more.",
        "stats": [("35/35", "challenges solved"), ("2,845", "points"), ("8", "categories")],
        "stack": ["Python", "netcat", "Burp Suite"],
    },
]

STATUS_LABELS = {"live": "Live", "wip": "In progress", "prototype": "Prototype"}


# ── SVG helpers ────────────────────────────────────────────────────────────────────────────────


def font_face() -> str:
    data = base64.b64encode(FONT.read_bytes()).decode("ascii")
    return (
        '@font-face{font-family:"JBM";font-weight:100 800;'
        f'src:url(data:font/woff2;base64,{data}) format("woff2")}}'
        'text{font-family:"JBM",ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}'
    )


def width(s: str, size: float, spacing: float = 0) -> float:
    """Advance width of a monospace string, letter-spacing included."""
    return len(s) * (size * ADVANCE + spacing)


def text(x, y, s, size, fill=FG, weight=400, spacing=0, extra="") -> str:
    ls = f' letter-spacing="{spacing:g}"' if spacing else ""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" fill="{fill}"{ls} '
        f'xml:space="preserve"{extra}>{escape(s)}</text>'
    )


def ledger(x, y, s, size, fill=MUTED, extra="") -> str:
    """The site's small uppercase label: 0.12em tracking."""
    return text(x, y, s.upper(), size, fill, 500, round(size * 0.12, 2), extra)


def ledger_width(s: str, size: float) -> float:
    return width(s, size, size * 0.12)


def hline(x1, x2, y, opacity=0.09) -> str:
    return f'<path d="M{x1} {y}.5H{x2}" stroke="#fff" stroke-opacity="{opacity}"/>'


def svg(w: int, h: int, label: str, style: str, body: list[str]) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{escape(label)}">\n'
        f"<title>{escape(label)}</title>\n"
        f"<style>{font_face()}\n{style}</style>\n" + "\n".join(body) + "\n</svg>\n"
    )


def pct(t: float, total: float) -> str:
    return f"{max(0.0, min(100.0, t / total * 100)):.3f}%"


# Small icons (lucide, 24×24 viewBox), drawn at `scale` with their top-left at (x, y).
ICONS = {
    "pin": '<path d="M20 10c0 5-5.5 10.2-7.4 11.8a1 1 0 0 1-1.2 0C9.5 20.2 4 15 4 10a8 8 0 0 1 16 0"/>'
    '<circle cx="12" cy="10" r="3"/>',
    "globe": '<circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/>'
    '<path d="M2 12h20"/>',
}


def icon(name, x, y, scale, color=MUTED) -> str:
    return (
        f'<g transform="translate({x:.1f} {y:.1f}) scale({scale})" fill="none" stroke="{color}" '
        f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</g>'
    )


def arrow_right(x, y, size, color) -> str:
    """→ with its left end at (x, y)."""
    s = size
    return (
        f'<path d="M{x} {y}h{s}M{x + s * 0.55} {y - s * 0.45}L{x + s} {y}L{x + s * 0.55} {y + s * 0.45}" '
        f'fill="none" stroke="{color}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def arrow_up_right(x, y, size, color) -> str:
    """↗ in a size×size box with its bottom-left at (x, y)."""
    s = size
    return (
        f'<path d="M{x} {y}L{x + s} {y - s}M{x + s * 0.3} {y - s}H{x + s}V{y - s * 0.3}" fill="none" '
        f'stroke="{color}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
    )


# ── Hero ───────────────────────────────────────────────────────────────────────────────────────

W, H = 1200, 540
LEFT = 64

# Network timing: each character gets SLOT seconds; inside it the pass reaches each layer in turn.
SLOT = 2.6
READS = [(c, i) for i, c in enumerate(PLATE) if c.isalnum()]
CYCLE = SLOT * len(READS)
ROW_STEP = 0.06  # the glyph scans in row by row
PHASES = {"e01": 0.5, "n1": 0.62, "e12": 0.82, "n2": 0.94, "e23": 1.14, "out": 1.26}

# Typing timing, like TypedText on the site.
TYPE, HOLD, DELETE, GAP = 0.075, 1.9, 0.035, 0.35


def hero_network(style: list[str]) -> list[str]:
    rnd = random.Random(32)

    # Each layer is a plane of dots: centre, column step and row step (a faked 3D turn), size.
    layers = [
        {"c": (738, 286), "u": (18, 4.5), "v": (-2, 18.5), "cols": 5, "rows": 7, "label": "in 5×7"},
        {"c": (868, 286), "u": (8, 6), "v": (-1.2, 21), "cols": 4, "rows": 6, "label": "dense 24"},
        {"c": (976, 286), "u": (10, 7), "v": (-1.2, 29), "cols": 3, "rows": 4, "label": "dense 12"},
        {"c": (1062, 286), "u": (0, 0), "v": (0, 42), "cols": 1, "rows": 3, "label": "softmax"},
    ]
    fan_in = [0, 5, 4, 6]
    nodes: list[list[tuple[float, float]]] = []
    for layer in layers:
        (cx, cy), (ux, uy), (vx, vy) = layer["c"], layer["u"], layer["v"]
        pts = []
        for r in range(layer["rows"]):
            for c in range(layer["cols"]):
                dc, dr = c - (layer["cols"] - 1) / 2, r - (layer["rows"] - 1) / 2
                pts.append((cx + dc * ux + dr * vx, cy + dc * uy + dr * vy))
        nodes.append(pts)

    # Seeded wiring and weights, then a real forward pass per character, so each one lights its own pattern.
    edges: list[list[tuple[int, int, float]]] = [[]]
    for li in range(1, len(layers)):
        prev = len(nodes[li - 1])
        layer_edges = []
        for j in range(len(nodes[li])):
            for i in rnd.sample(range(prev), min(fan_in[li], prev)):
                layer_edges.append((i, j, rnd.gauss(0.3, 1)))
        edges.append(layer_edges)

    def forward(bits):
        acts = [bits]
        for li in range(1, 3):
            z = [0.0] * len(nodes[li])
            for i, j, w in edges[li]:
                z[j] += w * acts[-1][i]
            z = [max(0.0, v) for v in z]
            top = max(z) or 1
            acts.append([v / top for v in z])
        return acts

    out: list[str] = []

    # Planes and their labels.
    for layer, pts in zip(layers, nodes):
        if layer["cols"] == 1:
            continue
        (cx, cy), (ux, uy), (vx, vy) = layer["c"], layer["u"], layer["v"]
        hu, hv = (layer["cols"] - 1) / 2 + 0.75, (layer["rows"] - 1) / 2 + 0.6
        corners = [(cx + su * hu * ux + sv * hv * vx, cy + su * hu * uy + sv * hv * vy)
                   for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in corners) + "Z"
        out.append(f'<path d="{d}" fill="#fff" fill-opacity="0.025" stroke="#fff" stroke-opacity="0.1"/>')
    for layer in layers:
        x = layer["c"][0] - width(layer["label"], 11) / 2
        out.append(text(x, 430, layer["label"], 11, IDLE))

    # Idle wiring and nodes.
    wires = []
    for li in range(1, len(layers)):
        for i, j, _ in edges[li]:
            (x1, y1), (x2, y2) = nodes[li - 1][i], nodes[li][j]
            wires.append(f"M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}")
    out.append(f'<path d="{"".join(wires)}" stroke="#fff" stroke-opacity="0.06" stroke-width="0.8"/>')
    for li, pts in enumerate(nodes):
        r = 4 if li == 3 else 2.6
        out.append("".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{IDLE}" fill-opacity="0.45"/>'
                           for x, y in pts))

    # Keyframes: one per start offset, each holding until the slot ends.
    offsets = sorted({r * ROW_STEP for r in range(7)} | set(PHASES.values()))
    kf_name = {}
    for k, d in enumerate(offsets):
        name = f"on{k}"
        kf_name[d] = name
        style.append(
            f"@keyframes {name}{{0%{{opacity:0}}{pct(0.12, CYCLE)}{{opacity:1}}"
            f"{pct(SLOT - d - 0.22, CYCLE)}{{opacity:1}}{pct(SLOT - d - 0.06, CYCLE)},100%{{opacity:0}}}}"
        )

    def group(ci, d, body):
        cls = ' class="lit first"' if ci == 0 else ' class="lit"'
        anim = f"{kf_name[d]} {CYCLE:g}s linear {ci * SLOT + d:.2f}s infinite"
        return f'<g{cls} style="animation:{anim}">{body}</g>'

    caption_y = 498
    counter_x = 668 + width("plate_ocr.onnx · char ", 12)
    reading = f"reading {PLATE} · "
    read_x = 1144 - width(reading + "R 0.94", 12)
    plate_x = read_x + width("reading ", 12)

    # The fixed part of the caption, under the per-character overlays.
    out.append(text(668, caption_y, "plate_ocr.onnx · char ", 12, MUTED))
    out.append(text(read_x, caption_y, "reading ", 12, MUTED))
    out.append(text(plate_x, caption_y, PLATE, 12, MUTED, 600))
    out.append(text(plate_x + width(PLATE, 12), caption_y, " · ", 12, MUTED))

    for ci, (char, at) in enumerate(READS):
        bits = [1.0 if b == "#" else 0.0 for b in "".join(GLYPHS[char])]
        acts = forward(bits)

        # The glyph, row by row.
        for r in range(7):
            lit = [nodes[0][r * 5 + c] for c in range(5) if bits[r * 5 + c]]
            if lit:
                body = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="{SIGNAL}"/>' for x, y in lit)
                out.append(group(ci, r * ROW_STEP, body))

        # Hidden layers: node glow by activation, and the strongest connections into them.
        for li, (e_phase, n_phase) in ((1, ("e01", "n1")), (2, ("e12", "n2"))):
            src = acts[li - 1]
            flows = sorted(((w * src[i], i, j) for i, j, w in edges[li] if w * src[i] > 0), reverse=True)
            strong = flows[: (7 if li == 1 else 5)]
            d = "".join(f"M{nodes[li - 1][i][0]:.1f} {nodes[li - 1][i][1]:.1f}L{nodes[li][j][0]:.1f} {nodes[li][j][1]:.1f}"
                        for _, i, j in strong)
            out.append(group(ci, PHASES[e_phase],
                             f'<path d="{d}" stroke="{SIGNAL}" stroke-opacity="0.38" stroke-width="0.9"/>'))
            body = "".join(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.9" fill="{SIGNAL}" fill-opacity="{0.3 + 0.7 * a:.2f}"/>'
                for (x, y), a in zip(nodes[li], acts[li]) if a > 0.3
            )
            out.append(group(ci, PHASES[n_phase], body))

        # Output: connections into the winning node, the top three and their probabilities.
        top = 0.94 + ((ci * 7) % 6) / 100
        probs = [top, (1 - top) * 0.7, (1 - top) * 0.3]
        labels = [char, *LOOKALIKES[char]]
        src = acts[2]
        into_top = [(i, j) for i, j, w in edges[3] if j == 0 and w * src[i] > 0]
        d = "".join(f"M{nodes[2][i][0]:.1f} {nodes[2][i][1]:.1f}L{nodes[3][j][0]:.1f} {nodes[3][j][1]:.1f}"
                    for i, j in into_top)
        out.append(group(ci, PHASES["e23"], f'<path d="{d}" stroke="{SIGNAL}" stroke-opacity="0.38" stroke-width="0.9"/>'))
        body = []
        for k, ((x, y), label, p) in enumerate(zip(nodes[3], labels, probs)):
            color = SIGNAL if k == 0 else MUTED
            body.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.4" fill="{SIGNAL}" fill-opacity="{1 if k == 0 else 0.25}"/>')
            body.append(text(x + 14, y + 4.5, f"{label} {p:.2f}", 13, color, 500 if k == 0 else 400))
        body.append(text(read_x + width(reading, 12), caption_y, f"{char} {top:.2f}", 12, FG))
        out.append(group(ci, PHASES["out"], "".join(body)))

        # Caption: which character, and where it is on the plate.
        caption = text(counter_x, caption_y, f"{ci + 1}/{len(READS)}", 12, MUTED)
        caption += text(plate_x + width(PLATE[:at], 12), caption_y, char, 12, SIGNAL, 600)
        out.append(group(ci, 0.0, caption))

    return out


def hero_typing(style: list[str], x: float, y: float, size: float) -> list[str]:
    cw = size * ADVANCE
    schedule = []  # (role index, start, end of typing, start of delete, end)
    t = 0.0
    for i, role in enumerate(ROLES):
        n = len(role)
        typed, deleted = t + n * TYPE, t + n * TYPE + HOLD
        schedule.append((i, t, typed, deleted, deleted + n * DELETE))
        t = deleted + n * DELETE + GAP
    total = t

    def reveal_frames(i, start, typed, deleted, end):
        n = len(ROLES[i])
        frames = [(0.0, 0), (start, 0)]
        frames += [(start + k * TYPE, k) for k in range(1, n + 1)]
        frames += [(deleted + k * DELETE, n - k) for k in range(1, n + 1)]
        return frames

    out = [f'<g clip-path="url(#typing)">']
    cursor_frames: list[tuple[float, int]] = []
    for i, start, typed, deleted, end in schedule:
        n = len(ROLES[i])
        frames = reveal_frames(i, start, typed, deleted, end)
        cursor_frames += frames[1:]
        style.append(
            f"@keyframes role{i}{{0%{{opacity:0}}{pct(start, total)}{{opacity:1}}{pct(end + 0.01, total)}"
            f"{{opacity:0}}100%{{opacity:0}}}}"
        )
        style.append(
            f"@keyframes cover{i}{{"
            + "".join(f"{pct(tm, total)}{{transform:translateX({k * cw:.2f}px)}}" for tm, k in frames)
            + f"100%{{transform:translateX(0px)}}}}"
        )
        style.append(
            f".role{i}{{opacity:{1 if i == 0 else 0};animation:role{i} {total:.2f}s step-end infinite}}"
            f".cover{i}{{animation:cover{i} {total:.2f}s step-end infinite}}"
        )
        rest = f' transform="translate({n * cw:.2f} 0)"' if i == 0 else ""
        out.append(
            f'<g class="role{i}">{text(x, y, ROLES[i], size, FG)}'
            f'<rect class="cover{i}" x="{x - 1:.1f}" y="{y - size}" width="{n * cw + 2:.1f}" height="{size * 1.4:.1f}" '
            f'fill="{BG}"{rest}/></g>'
        )
    out.append("</g>")

    style.append(
        "@keyframes caret{"
        + "".join(f"{pct(tm, total)}{{transform:translateX({k * cw:.2f}px)}}" for tm, k in [(0.0, 0)] + cursor_frames)
        + "100%{transform:translateX(0px)}}"
        f".caret{{animation:caret {total:.2f}s step-end infinite}}"
    )
    out.append(
        f'<g class="caret" transform="translate({len(ROLES[0]) * cw:.2f} 0)">'
        f'<rect class="blink" x="{x + 2:.1f}" y="{y - size * 0.82:.1f}" width="{cw * 0.55:.1f}" height="{size * 1.02:.1f}" '
        f'fill="{SIGNAL}"/></g>'
    )
    return out


def build_hero() -> str:
    style = [
        "@keyframes blink{0%,100%{opacity:1}50%{opacity:0}}",
        ".blink{animation:blink 1.1s step-end infinite}",
        "@keyframes ping{0%{transform:scale(1);opacity:.55}80%,100%{transform:scale(2.6);opacity:0}}",
        ".ping{transform-box:fill-box;transform-origin:center;animation:ping 2s cubic-bezier(0,0,.2,1) infinite}",
        ".lit{opacity:0}",
    ]
    body: list[str] = [
        f'<defs><clipPath id="typing"><rect width="620" height="{H}"/></clipPath>'
        '<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse">'
        '<circle cx="12" cy="12" r="1" fill="#fff" fill-opacity="0.05"/></pattern></defs>',
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="16" fill="{BG}" stroke="#fff" stroke-opacity="0.09"/>',
    ]

    # Header: the wordmark and where this lives.
    body.append(
        f'<text x="32" y="37" font-size="16" font-weight="600" letter-spacing="-0.4" xml:space="preserve">'
        f'<tspan fill="{FG}">teo</tspan><tspan fill="{MUTED}">@dev</tspan><tspan fill="{SIGNAL}">:~$</tspan></text>'
    )
    site_x = W - 32 - 14 - width(SITE, 14)
    body.append(text(site_x, 37, SITE, 14, MUTED))
    body.append(arrow_up_right(W - 32 - 9, 36, 9, MUTED))
    body.append(hline(0, W, 60))

    # Figure frame with corner brackets and a faint dot grid, like the canvas on the site.
    fx1, fy1, fx2, fy2, arm = 652, 84, 1160, 516, 14
    body.append(f'<rect x="{fx1}" y="{fy1}" width="{fx2 - fx1}" height="{fy2 - fy1}" fill="url(#dots)"/>')
    brackets = "".join(
        f"M{x} {y + sy * arm}V{y}H{x + sx * arm}"
        for x, y, sx, sy in ((fx1, fy1, 1, 1), (fx2, fy1, -1, 1), (fx1, fy2, 1, -1), (fx2, fy2, -1, -1))
    )
    body.append(f'<path d="{brackets}" fill="none" stroke="{MUTED}" stroke-opacity="0.5"/>')

    # ❯ hello, friend. I'm
    body.append(
        f'<path d="M{LEFT} 117l5.5 5-5.5 5" fill="none" stroke="{SIGNAL}" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
    )
    body.append(text(LEFT + 16, 127, "hello, friend. I'm", 16, MUTED))

    # Name on two lines, tight like the h1.
    body.append(text(LEFT - 4, 218, FIRST, 104, FG, 800, -6.24))
    body.append(
        f'<text x="{LEFT - 4}" y="312" font-size="104" font-weight="800" letter-spacing="-6.24" xml:space="preserve">'
        f'<tspan fill="{FG}">{escape(LAST)}</tspan><tspan fill="{SIGNAL}">.</tspan></text>'
    )

    # ~/ and the typed roles.
    role_size = 22
    body.append(text(LEFT, 366, "~/", role_size, MUTED))
    body += hero_typing(style, LEFT + width("~/", role_size), 366, role_size)

    # The pitch.
    for k, line in enumerate(textwrap.wrap(PITCH, 54)):
        body.append(text(LEFT, 406 + k * 24, line, 15, MUTED))

    # Availability, place and site in one quiet line.
    y = 496
    body.append(f'<circle class="ping" cx="{LEFT + 4}" cy="{y - 4.5}" r="4" fill="{SIGNAL}"/>')
    body.append(f'<circle cx="{LEFT + 4}" cy="{y - 4.5}" r="4" fill="{SIGNAL}"/>')
    x = LEFT + 18
    body.append(ledger(x, y, AVAILABILITY, 12, FG))
    x += ledger_width(AVAILABILITY, 12) + 22
    body.append(icon("pin", x, y - 11, 0.5))
    body.append(ledger(x + 18, y, LOCATION, 12))
    x += 18 + ledger_width(LOCATION, 12) + 22
    body.append(icon("globe", x, y - 11, 0.5))
    body.append(ledger(x + 18, y, SITE, 12))

    body += hero_network(style)

    # Reduced motion: a still frame, the first role typed and the first character read.
    style.append(
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}.lit.first{opacity:1}"
        ".role0{opacity:1}}"
    )
    return svg(W, H, "Teo Vozila, software developer: banner in the style of teov.dev", "\n".join(style), body)


# ── Cards ──────────────────────────────────────────────────────────────────────────────────────

CW, CH, PAD = 600, 392, 28


def build_card(card: dict) -> str:
    body = [f'<rect x="0.5" y="0.5" width="{CW - 1}" height="{CH - 1}" rx="12" fill="{CARD}" stroke="#fff" stroke-opacity="0.09"/>']
    size = 14

    # Ledger line: index · category · year, a hairline, then the status or result.
    y, x = 50, PAD
    if card["index"]:
        body.append(ledger(x, y, card["index"], size, SIGNAL))
        x += ledger_width(card["index"], size)
        meta = " · " + " · ".join(card["meta"])
    else:
        meta = " · ".join(card["meta"])
    body.append(ledger(x, y, meta, size))
    x += ledger_width(meta, size) + 10

    if "result" in card:
        label = card["result"]
        right = CW - PAD - ledger_width(label, size)
        body.append(ledger(right, y, label, size, SIGNAL))
    else:
        label = STATUS_LABELS[card["status"]]
        right = CW - PAD - ledger_width(label, size)
        body.append(ledger(right, y, label, size))
        ring = SIGNAL if card["status"] == "wip" else MUTED
        body.append(f'<circle cx="{right - 12:.1f}" cy="{y - 4.5}" r="4" fill="none" stroke="{ring}" stroke-width="1.3"/>')
        right -= 20
    body.append(f'<path d="M{x:.1f} {y - 4}.5H{right - 10:.1f}" stroke="#fff" stroke-opacity="0.09"/>')

    # Title and summary.
    body.append(text(PAD, 104, card["title"], 30, FG, 600, -0.9))
    lines = textwrap.wrap(card["summary"], 55)
    assert len(lines) <= 4, f"{card['slug']}: summary is {len(lines)} lines, the card fits 4"
    for k, line in enumerate(lines):
        body.append(text(PAD, 142 + k * 24, line, 16, MUTED))

    # Stats band: three columns with hairlines between.
    top = 244
    body.append(hline(0, CW, top))
    col = CW / len(card["stats"])
    for k, (value, label) in enumerate(card["stats"]):
        cx = k * col
        if k:
            body.append(f'<path d="M{cx:.1f} {top}V{top + 96}" stroke="#fff" stroke-opacity="0.09"/>')
        body.append(text(cx + PAD, top + 40, value, 26, FG, 600, -0.6))
        for j, line in enumerate(textwrap.wrap(label, int((col - 2 * PAD) / (14 * ADVANCE)))[:2]):
            body.append(text(cx + PAD, top + 64 + j * 19, line, 14, MUTED))

    # Footer: the first three tools, how many more, and the link.
    fy = top + 96
    body.append(hline(0, CW, fy))
    shown = " · ".join(card["stack"][:3])
    rest = len(card["stack"]) - 3
    body.append(
        f'<text x="{PAD}" y="{fy + 31}" font-size="15" fill="{MUTED}" xml:space="preserve">{escape(shown)}'
        + (f'<tspan fill-opacity="0.6"> +{rest}</tspan>' if rest > 0 else "")
        + "</text>"
    )
    cta = "Write-up"
    cta_x = CW - PAD - 16 - ledger_width(cta, size)
    body.append(ledger(cta_x, fy + 31, cta, size))
    body.append(arrow_right(CW - PAD - 11, fy + 26.5, 11, MUTED))

    alt = f"{card['title']}: {card['summary']}"
    return svg(CW, CH, alt, "", body)


def main() -> None:
    ASSETS.mkdir(exist_ok=True)
    outputs = {"hero.svg": build_hero()}
    for card in CARDS:
        outputs[f"card-{card['slug']}.svg"] = build_card(card)
    for name, content in outputs.items():
        (ASSETS / name).write_text(content, encoding="utf-8")
        print(f"assets/{name}  {len(content.encode()) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
