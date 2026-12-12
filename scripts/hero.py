"""
The banner: the teov.dev hero as an image. Prompt, name, typed roles, the quiet availability line,
and plate_ocr.onnx reading RI 123-AB one character at a time.
"""

from __future__ import annotations

import random

from svgkit import (
    ADVANCE, BG, FG, FULL_W, GUTTER, IDLE, MUTED, SIGNAL, arrow_up_right, chevron, document, hline, icon,
    ledger, ledger_width, live_dot, pct, text, width, wrap,
)

# content/site.md
FIRST, LAST = "Teo", "Vozila"
ROLES = ["software developer", "cs student @ riteh", "typescript + python", "next.js + postgres"]
PITCH = (
    "Computer science student at RITEH in Rijeka. I build full-stack web apps "
    "in TypeScript and computer vision tools in Python."
)
AVAILABILITY = "Open to internships"
LOCATION = "Opatija, Croatia"
SITE = "teov.dev"

# dev_portfolio/src/components/hero: the plate, its 5×7 glyphs and the look-alikes.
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

W, H = 1200, 540  # drawn in this box, shifted right by the gutter
LEFT = 64

SLOT = 2.6  # seconds per character
READS = [(c, i) for i, c in enumerate(PLATE) if c.isalnum()]
CYCLE = SLOT * len(READS)
ROW_STEP = 0.06  # the glyph scans in row by row
PHASES = {"e01": 0.5, "n1": 0.62, "e12": 0.82, "n2": 0.94, "e23": 1.14, "out": 1.26}

TYPE, HOLD, DELETE, GAP = 0.075, 1.9, 0.035, 0.35  # TypedText timing


def network(css: list[str]) -> list[str]:
    rnd = random.Random(32)
    # Each layer is a plane of dots: centre, column step and row step (a faked 3D turn), size.
    layers = [
        {"c": (738, 286), "u": (18, 4.5), "v": (-2, 18.5), "cols": 5, "rows": 7, "label": "in 5×7"},
        {"c": (868, 286), "u": (8, 6), "v": (-1.2, 21), "cols": 4, "rows": 6, "label": "dense 24"},
        {"c": (976, 286), "u": (10, 7), "v": (-1.2, 29), "cols": 3, "rows": 4, "label": "dense 12"},
        {"c": (1062, 286), "u": (0, 0), "v": (0, 42), "cols": 1, "rows": 3, "label": "softmax"},
    ]
    fan_in = [0, 5, 4, 6]
    nodes = []
    for layer in layers:
        (cx, cy), (ux, uy), (vx, vy) = layer["c"], layer["u"], layer["v"]
        pts = []
        for r in range(layer["rows"]):
            for c in range(layer["cols"]):
                dc, dr = c - (layer["cols"] - 1) / 2, r - (layer["rows"] - 1) / 2
                pts.append((cx + dc * ux + dr * vx, cy + dc * uy + dr * vy))
        nodes.append(pts)

    # Seeded wiring, then a real forward pass per character, so each one lights its own pattern.
    edges = [[]]
    for li in range(1, len(layers)):
        prev = len(nodes[li - 1])
        edges.append([(i, j, rnd.gauss(0.3, 1)) for j in range(len(nodes[li])) for i in rnd.sample(range(prev), min(fan_in[li], prev))])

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

    out = []
    for layer in layers[:3]:
        (cx, cy), (ux, uy), (vx, vy) = layer["c"], layer["u"], layer["v"]
        hu, hv = (layer["cols"] - 1) / 2 + 0.75, (layer["rows"] - 1) / 2 + 0.6
        corners = [(cx + su * hu * ux + sv * hv * vx, cy + su * hu * uy + sv * hv * vy) for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in corners) + "Z"
        out.append(f'<path d="{d}" fill="#fff" fill-opacity="0.025" stroke="#fff" stroke-opacity="0.1"/>')
    for layer in layers:
        out.append(text(layer["c"][0], 430, layer["label"], 11, IDLE, align="middle"))

    wires = "".join(
        f"M{nodes[li - 1][i][0]:.1f} {nodes[li - 1][i][1]:.1f}L{nodes[li][j][0]:.1f} {nodes[li][j][1]:.1f}"
        for li in range(1, len(layers)) for i, j, _ in edges[li]
    )
    out.append(f'<path d="{wires}" stroke="#fff" stroke-opacity="0.06" stroke-width="0.8"/>')
    for li, pts in enumerate(nodes):
        r = 4 if li == 3 else 2.6
        out.append("".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{IDLE}" fill-opacity="0.45"/>' for x, y in pts))

    # One keyframe per start offset, each holding until its character's slot ends.
    offsets = sorted({r * ROW_STEP for r in range(7)} | set(PHASES.values()) | {0.0})
    kf = {}
    for k, d in enumerate(offsets):
        kf[d] = f"on{k}"
        css.append(
            f"@keyframes on{k}{{0%{{opacity:0}}{pct(0.12, CYCLE)}{{opacity:1}}"
            f"{pct(SLOT - d - 0.22, CYCLE)}{{opacity:1}}{pct(SLOT - d - 0.06, CYCLE)},100%{{opacity:0}}}}"
        )

    def group(ci, d, body):
        cls = "lit first" if ci == 0 else "lit"
        return f'<g class="{cls}" style="animation:{kf[d]} {CYCLE:g}s linear {ci * SLOT + d:.2f}s infinite">{body}</g>'

    def lines(pairs, a, b):
        d = "".join(f"M{nodes[a][i][0]:.1f} {nodes[a][i][1]:.1f}L{nodes[b][j][0]:.1f} {nodes[b][j][1]:.1f}" for i, j in pairs)
        return f'<path d="{d}" stroke="{SIGNAL}" stroke-opacity="0.38" stroke-width="0.9"/>'

    cy = 498
    counter_x = 668 + width("plate_ocr.onnx · char ", 12)
    reading = f"reading {PLATE} · "
    read_x = 1144 - width(reading + "R 0.94", 12)
    plate_x = read_x + width("reading ", 12)
    out += [
        text(668, cy, "plate_ocr.onnx · char ", 12, MUTED),
        text(read_x, cy, "reading ", 12, MUTED),
        text(plate_x, cy, PLATE, 12, MUTED, 600),
        text(plate_x + width(PLATE, 12), cy, " · ", 12, MUTED),
    ]

    for ci, (char, at) in enumerate(READS):
        bits = [1.0 if b == "#" else 0.0 for b in "".join(GLYPHS[char])]
        acts = forward(bits)
        for r in range(7):
            lit = [nodes[0][r * 5 + c] for c in range(5) if bits[r * 5 + c]]
            if lit:
                out.append(group(ci, r * ROW_STEP, "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="{SIGNAL}"/>' for x, y in lit)))
        for li, (ep, np_) in ((1, ("e01", "n1")), (2, ("e12", "n2"))):
            src = acts[li - 1]
            flows = sorted(((w * src[i], i, j) for i, j, w in edges[li] if w * src[i] > 0), reverse=True)
            out.append(group(ci, PHASES[ep], lines([(i, j) for _, i, j in flows[: (7 if li == 1 else 5)]], li - 1, li)))
            out.append(group(ci, PHASES[np_], "".join(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.9" fill="{SIGNAL}" fill-opacity="{0.3 + 0.7 * a:.2f}"/>'
                for (x, y), a in zip(nodes[li], acts[li]) if a > 0.3)))
        top = 0.94 + ((ci * 7) % 6) / 100
        probs = [top, (1 - top) * 0.7, (1 - top) * 0.3]
        out.append(group(ci, PHASES["e23"], lines([(i, j) for i, j, w in edges[3] if j == 0 and w * acts[2][i] > 0], 2, 3)))
        body = []
        for k, ((x, y), label, p) in enumerate(zip(nodes[3], [char, *LOOKALIKES[char]], probs)):
            body.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.4" fill="{SIGNAL}" fill-opacity="{1 if k == 0 else 0.25}"/>')
            body.append(text(x + 14, y + 4.5, f"{label} {p:.2f}", 13, SIGNAL if k == 0 else MUTED, 500 if k == 0 else 400))
        body.append(text(read_x + width(reading, 12), cy, f"{char} {top:.2f}", 12, FG))
        out.append(group(ci, PHASES["out"], "".join(body)))
        out.append(group(ci, 0.0, text(counter_x, cy, f"{ci + 1}/{len(READS)}", 12, MUTED)
                         + text(plate_x + width(PLATE[:at], 12), cy, char, 12, SIGNAL, 600)))
    return out


def typing(css: list[str], x: float, y: float, size: float) -> list[str]:
    cw = size * ADVANCE
    schedule, t = [], 0.0
    for i, role in enumerate(ROLES):
        n = len(role)
        deleted = t + n * TYPE + HOLD
        schedule.append((i, t, deleted, deleted + n * DELETE))
        t = deleted + n * DELETE + GAP
    total = t

    out = ['<g clip-path="url(#typing)">']
    caret = [(0.0, 0)]
    for i, start, deleted, end in schedule:
        n = len(ROLES[i])
        frames = [(0.0, 0), (start, 0)] + [(start + k * TYPE, k) for k in range(1, n + 1)] + [(deleted + k * DELETE, n - k) for k in range(1, n + 1)]
        caret += frames[1:]
        css.append(f"@keyframes role{i}{{0%{{opacity:0}}{pct(start, total)}{{opacity:1}}{pct(end + 0.01, total)}{{opacity:0}}100%{{opacity:0}}}}")
        css.append("@keyframes cover%d{%s100%%{transform:translateX(0px)}}" % (i, "".join(f"{pct(tm, total)}{{transform:translateX({k * cw:.2f}px)}}" for tm, k in frames)))
        css.append(f".role{i}{{opacity:{1 if i == 0 else 0};animation:role{i} {total:.2f}s step-end infinite}}.cover{i}{{animation:cover{i} {total:.2f}s step-end infinite}}")
        rest = f' transform="translate({n * cw:.2f} 0)"' if i == 0 else ""
        out.append(
            f'<g class="role{i}">{text(x, y, ROLES[i], size, FG)}<rect class="cover{i}" x="{x - 1:.1f}" y="{y - size}" '
            f'width="{n * cw + 2:.1f}" height="{size * 1.4:.1f}" fill="{BG}"{rest}/></g>'
        )
    out.append("</g>")
    css.append("@keyframes caret{%s100%%{transform:translateX(0px)}}" % "".join(f"{pct(tm, total)}{{transform:translateX({k * cw:.2f}px)}}" for tm, k in caret))
    css.append(f".caret{{animation:caret {total:.2f}s step-end infinite}}")
    out.append(
        f'<g class="caret" transform="translate({len(ROLES[0]) * cw:.2f} 0)"><rect class="blink" x="{x + 2:.1f}" '
        f'y="{y - size * 0.82:.1f}" width="{cw * 0.55:.1f}" height="{size * 1.02:.1f}" fill="{SIGNAL}"/></g>'
    )
    return out


def build() -> str:
    css = [".lit{opacity:0}"]
    body = [
        f'<defs><clipPath id="typing"><rect width="620" height="{H}"/></clipPath>'
        '<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse">'
        '<circle cx="12" cy="12" r="1" fill="#fff" fill-opacity="0.05"/></pattern></defs>',
        f'<g transform="translate({GUTTER} 0)">',
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="16" fill="{BG}" stroke="#fff" stroke-opacity="0.09"/>',
        f'<text x="32" y="37" font-size="16" font-weight="600" letter-spacing="-0.4" xml:space="preserve">'
        f'<tspan fill="{FG}">teo</tspan><tspan fill="{MUTED}">@dev</tspan><tspan fill="{SIGNAL}">:~$</tspan></text>',
        text(W - 32 - 14, 37, SITE, 14, MUTED, align="end"),
        arrow_up_right(W - 32 - 9, 36, 9, MUTED),
        hline(0, W, 60),
    ]

    # Figure frame: corner brackets and a faint dot grid, like the canvas on the site.
    fx1, fy1, fx2, fy2, arm = 652, 84, 1160, 516, 14
    body.append(f'<rect x="{fx1}" y="{fy1}" width="{fx2 - fx1}" height="{fy2 - fy1}" fill="url(#dots)"/>')
    brackets = "".join(f"M{x} {y + sy * arm}V{y}H{x + sx * arm}" for x, y, sx, sy in ((fx1, fy1, 1, 1), (fx2, fy1, -1, 1), (fx1, fy2, 1, -1), (fx2, fy2, -1, -1)))
    body.append(f'<path d="{brackets}" fill="none" stroke="{MUTED}" stroke-opacity="0.5"/>')

    body.append(chevron(LEFT, 127, 10, SIGNAL))
    body.append(text(LEFT + 16, 127, "hello, friend. I'm", 16, MUTED))
    body.append(text(LEFT - 4, 218, FIRST, 104, FG, 800, -6.24))
    body.append(
        f'<text x="{LEFT - 4}" y="312" font-size="104" font-weight="800" letter-spacing="-6.24" xml:space="preserve">'
        f'<tspan fill="{FG}">{LAST}</tspan><tspan fill="{SIGNAL}">.</tspan></text>'
    )
    body.append(text(LEFT, 366, "~/", 22, MUTED))
    body += typing(css, LEFT + width("~/", 22), 366, 22)
    for k, line in enumerate(wrap(PITCH, 15, 54 * 9)):
        body.append(text(LEFT, 406 + k * 24, line, 15, MUTED))

    y = 496
    body.append(live_dot(LEFT + 4, y - 4.5))
    x = LEFT + 18
    body.append(ledger(x, y, AVAILABILITY, 12, FG))
    x += ledger_width(AVAILABILITY) + 24
    body.append(icon("pin", x, y - 11, 0.5))
    body.append(ledger(x + 18, y, LOCATION))
    x += 18 + ledger_width(LOCATION) + 24
    body.append(icon("globe", x, y - 11, 0.5))
    body.append(ledger(x + 18, y, SITE))

    body += network(css)
    body.append("</g>")
    label = "teo@dev:~$ hello, friend. I'm Teo Vozila, software developer. " + PITCH
    return document(FULL_W, H, label, body, css, still=".lit.first{opacity:1}.role0{opacity:1}")
