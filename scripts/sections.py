"""
The README's static panels, in the style of teov.dev: the two buttons, ~/about, the ~/projects bar,
the project cards with their animated cover art, and ~/stack. The words come from
dev_portfolio/content; edit them here when those change.
"""

from __future__ import annotations

from datetime import date

from svgkit import (
    ADVANCE, BG, CARD, COVER, EASE, FG, FULL_W, GUTTER, HALF_W, MUTED, MUTED_BG, SIGNAL, SURFACE, arrow_right,
    arrow_up_right, check, document, hline, ledger, ledger_width, live_dot, odometer, once, panel, pct,
    stroke_path, text, title_bar, translate_keyframes, uid, vline, width, wrap,
)

# ── Buttons ────────────────────────────────────────────────────────────────────────────────────


def button(label: str, primary: bool, arrow: str) -> str:
    """The site's two CTA styles: solid foreground and outlined. 44 tall, sized to the label."""
    size, pad, h = 15, 20, 44
    tw = width(label, size, -0.3)
    w = round(pad + tw + 10 + 11 + pad)
    fill, ink = (FG, BG) if primary else (BG, FG)
    stroke = BG if primary else "#fff"
    so = "0.9" if primary else "0.18"
    body = [
        f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="9" fill="{fill}" stroke="{stroke}" stroke-opacity="{so}"/>',
        text(pad, 27.5, label, size, ink, 600, -0.3),
    ]
    ax = pad + tw + 10
    if arrow == "up-right":
        body.append(f'<g style="animation:nudge 4s ease-in-out infinite">{arrow_up_right(ax, 27, 10, ink, 1.7)}</g>')
    else:
        body.append(f'<g style="animation:nudgex 4s ease-in-out 2s infinite">{arrow_right(ax, 22, 11, ink, 1.7)}</g>')
    return document(w, h, label, body)


# ── ~/about (content/about.md, content/education.md) ──────────────────────────────────────────

HEADLINE = "I build web apps end to end, from the database schema to the last test."
BIO = (
    "I work mostly in TypeScript and Python. On the web that means Next.js, React and Postgres "
    "with Drizzle; for vision work, OpenCV and YOLO models. I write tests for the parts that handle "
    "money, data or concurrency, and I'd rather a system fail loudly than quietly."
)
CURRENTLY = [
    ("building", "Formify, a form builder", True),
    ("learning", "Swift and SwiftUI", False),
    ("open to", "Software engineering internships", False),
    ("based in", "Opatija, Croatia", False),
]
DEGREE = ("BSc Computer Science · RITEH", date(2023, 10, 1), date(2027, 7, 15))


def about(today: date) -> str:
    h, x0 = 400, GUTTER
    css: list[str] = []
    body = [panel(x0, 0, FULL_W - 2 * GUTTER, h)]
    body += title_bar(x0, FULL_W - 2 * GUTTER, "about", ledger(x0 + 1172, 34, "Opatija, Croatia", 12, MUTED, "end"))

    left = x0 + 40
    for k, line in enumerate(wrap(HEADLINE, 30, 690)):
        body.append(f'<g{once("rise", 0.9, 0.1 + k * 0.08)}>{text(left, 116 + k * 40, line, 30, FG, 600, -0.9)}</g>')
    for k, line in enumerate(wrap(BIO, 16, 680)):
        body.append(f'<g{once("fade", 1.2, 0.35 + k * 0.06)}>{text(left, 204 + k * 26, line, 16, MUTED)}</g>')

    # Degree track: where today sits between the first lecture and the expected graduation.
    name, start, end = DEGREE
    bar_x, bar_w, y = left, 640, 336
    done = min(1.0, max(0.0, (today - start).days / (end - start).days))
    body.append(ledger(bar_x, y - 18, name, 12, MUTED))
    body.append(ledger(bar_x + bar_w, y - 18, f"{round(done * 100)}% · expected {end.year}", 12, MUTED, "end"))
    body.append(f'<rect x="{bar_x}" y="{y}" width="{bar_w}" height="4" rx="2" fill="{MUTED_BG}"/>')
    body.append(f'<rect class="growx" x="{bar_x}" y="{y}" width="{bar_w * done:.1f}" height="4" rx="2" fill="{SIGNAL}"{once("growx", 1.6, 0.5)}/>')
    for yr in range(start.year + 1, end.year + 1):
        tx = bar_x + bar_w * (date(yr, 1, 1) - start).days / (end - start).days
        body.append(f'<path d="M{tx:.1f} {y + 8}v5" stroke="#fff" stroke-opacity="0.2"/>')
        if tx - bar_x > 60:  # a January right after the start would collide with its label
            body.append(text(tx, y + 30, str(yr), 12, MUTED, align="middle"))
    body.append(text(bar_x, y + 30, str(start.year), 12, MUTED))
    body.append(f'<g{once("fade", 0.6, 1.9)}>{live_dot(bar_x + bar_w * done, y + 2, 5)}</g>')

    # Currently: a small ledger table on the right.
    tx, tw, top, row = x0 + 760, 412, 96, 56
    body.append(ledger(tx, top, "Currently", 12, MUTED))
    for i, (label, value, live) in enumerate(CURRENTLY):
        ry = top + 16 + i * row
        cells = [hline(tx, tx + tw, ry), ledger(tx, ry + 35, label, 12, MUTED), text(tx + 112, ry + 35, value, 15, FG)]
        if live:
            cells.append(live_dot(tx + tw - 6, ry + 30, 4))
        body.append(f'<g{once("rise", 0.8, 0.3 + i * 0.12)}>{"".join(cells)}</g>')
    body.append(hline(tx, tx + tw, top + 16 + len(CURRENTLY) * row))
    return document(FULL_W, h, f"About: {HEADLINE} {BIO}", body, css)


# ── ~/projects bar ─────────────────────────────────────────────────────────────────────────────


def projects_bar() -> str:
    h = 64
    label = "All write-ups"
    rx = GUTTER + CONTENT_RIGHT
    body = [
        panel(GUTTER, 0, FULL_W - 2 * GUTTER, h),
        f'<text x="{GUTTER + 28}" y="38" font-size="16" font-weight="600" letter-spacing="-0.3" xml:space="preserve">'
        f'<tspan fill="{MUTED}">~/</tspan><tspan fill="{FG}">projects</tspan></text>',
        ledger(GUTTER + 160, 37, "Case studies: the problem, how I built it, what I learned", 12, MUTED),
        ledger(rx - 22, 37, label, 12, FG, "end"),
        f'<g style="animation:nudgex 4s ease-in-out infinite">{arrow_right(rx - 13, 33, 11, FG)}</g>',
    ]
    return document(FULL_W, h, "Projects: all write-ups on teov.dev", body)


CONTENT_RIGHT = FULL_W - 2 * GUTTER - 28  # right text edge inside a full-width panel, from its left


# ── Cover art (dev_portfolio/src/components/projects/project-cover.tsx), in a 480×300 box ────


def frame(url: str) -> list[str]:
    return [
        f'<rect x="36" y="32" width="408" height="236" rx="10" fill="{SURFACE}"/>',
        *(f'<circle cx="{cx}" cy="44" r="3.5" fill="{MUTED}" fill-opacity="0.35"/>' for cx in (54, 67, 80)),
        text(240, 47.5, url, 9.5, MUTED, align="middle"),
        f'<path d="M36 56.5H444" stroke="#fff" stroke-opacity="0.09"/>',
    ]


FRAME_BORDER = '<rect x="36.5" y="32.5" width="407" height="235" rx="9.5" fill="none" stroke="#fff" stroke-opacity="0.09"/>'


def form_art(css: list[str]) -> list[str]:
    """Formify: someone types their name, presses enter, and the response fans out to three channels."""
    T = 9.0
    name = "Ana Kovač"
    cw = 12 * ADVANCE
    typed_at, step, submit = 0.6, 0.12, 2.3
    frames = [(0.0, 0), (typed_at, 0)] + [(typed_at + k * step, k) for k in range(1, len(name) + 1)] + [(T - 0.35, 0)]
    a = uid("fm")
    css.append(translate_keyframes(f"{a}type", frames, cw, T))
    css.append(f"@keyframes {a}press{{0%,{pct(submit, T)}{{opacity:1}}{pct(submit + 0.08, T)}{{opacity:.55}}{pct(submit + 0.25, T)},100%{{opacity:1}}}}")
    css.append(f"@keyframes {a}prog{{0%,{pct(submit + 0.1, T)}{{transform:scaleX(1)}}{pct(submit + 0.6, T)},{pct(T - 0.4, T)}{{transform:scaleX(1.3)}}100%{{transform:scaleX(1)}}}}")
    for i in range(3):
        t0 = submit + 0.45 + i * 0.5
        css.append(f"@keyframes {a}row{i}{{0%,{pct(t0, T)}{{opacity:0;transform:translateX(-6px)}}{pct(t0 + 0.35, T)},{pct(T - 0.5, T)}{{opacity:1;transform:none}}100%{{opacity:0}}}}")
    body = frame("formify.cc/f/onboarding")
    body += [
        text(60, 92, "2", 8.5, MUTED),
        arrow_right(69, 89, 7, MUTED, 1),
        text(80, 92, "3 of 6", 8.5, MUTED),
        text(60, 118, "What should we call you?", 14, FG, 700),
        text(60, 152, name, 12, MUTED),
        f'<rect x="59" y="138" width="{len(name) * cw + 2:.1f}" height="18" fill="{SURFACE}" '
        f'transform="translate({len(name) * cw:.1f} 0)" style="animation:{a}type {T}s step-end infinite"/>',
        f'<g transform="translate({len(name) * cw:.1f} 0)" style="animation:{a}type {T}s step-end infinite">'
        f'<rect class="blink" x="61" y="141" width="1.4" height="14" fill="{FG}"/></g>',
        f'<path d="M60 162H268" stroke="{SIGNAL}" stroke-width="2"/>',
        f'<g style="animation:{a}press {T}s linear infinite"><rect x="60" y="180" width="44" height="22" rx="4" fill="{FG}"/>'
        f'{text(68, 194.5, "OK", 9.5, BG, 700)}{stroke_path("M93 187v5.5h-7m2.2-2.2-2.2 2.2 2.2 2.2", BG, 1.3)}</g>',
        text(114, 194.5, "press enter", 8, MUTED),
        f'<rect x="60" y="228" width="208" height="3" rx="1.5" fill="{MUTED_BG}"/>',
        f'<rect class="growx" x="60" y="228" width="92" height="3" rx="1.5" fill="{SIGNAL}" style="animation:{a}prog {T}s {EASE} infinite"/>',
        '<path d="M296.5 56V267.5" stroke="#fff" stroke-opacity="0.09"/>',
        text(312, 92, "DELIVERIES", 8.5, MUTED),
    ]
    for i, (channel, status, warn) in enumerate([("webhook", "200 · 84 ms", False), ("sheets", "appended", False), ("slack", "retry in 5m", True)]):
        y = 110 + i * 28
        body.append(
            f'<g style="animation:{a}row{i} {T}s {EASE} infinite">{text(312, y + 10, channel, 9.5, MUTED)}'
            f'{text(428, y + 10, status, 9.5, SIGNAL if warn else FG, align="end")}'
            f'<path d="M312 {y + 19}.5H428" stroke="#fff" stroke-opacity="0.09"/></g>'
        )
    body.append(FRAME_BORDER)
    return body


def dashboard_art(css: list[str]) -> list[str]:
    """Autoskola Plus: the mock-exam trend draws itself and crosses the pass mark."""
    T = 8.0
    scores, passing = [64, 78, 86, 103, 112], 108
    x = lambda i: 162 + i * 46  # noqa: E731
    y = lambda v: 238 - (v - 50) / 70 * 96  # noqa: E731
    a = uid("db")
    draw_end, seg_end = 1.6, 2.1
    css.append(f"@keyframes {a}line{{0%{{stroke-dashoffset:1;opacity:1}}{pct(draw_end, T)}{{stroke-dashoffset:0}}{pct(T - 0.5, T)}{{stroke-dashoffset:0;opacity:1}}{pct(T - 0.05, T)}{{opacity:0}}100%{{stroke-dashoffset:1;opacity:0}}}}")
    css.append(f"@keyframes {a}seg{{0%,{pct(draw_end, T)}{{stroke-dashoffset:1;opacity:1}}{pct(seg_end, T)}{{stroke-dashoffset:0}}{pct(T - 0.5, T)}{{stroke-dashoffset:0;opacity:1}}{pct(T - 0.05, T)}{{opacity:0}}100%{{stroke-dashoffset:1;opacity:0}}}}")
    line = " ".join(f"{'L' if i else 'M'}{x(i)} {y(v):.1f}" for i, v in enumerate(scores[:4]))
    body = frame("autoskola / statistika")
    body += [
        text(56, 84, "MOCK EXAM", 8.5, MUTED),
        text(56, 114, "112", 26, FG, 700),
        text(108, 114, "/ 120", 11, MUTED),
        text(56, 132, f"pass · {passing} needed", 9, SIGNAL, 600),
    ]
    for i, w in enumerate([70, 62, 66, 48]):
        body.append(f'<rect x="56" y="{150 + i * 22}" width="70" height="6" rx="3" fill="{MUTED_BG}"/>')
        tone = f'fill="{MUTED}" fill-opacity="0.45"' if i == 3 else f'fill="{FG}" fill-opacity="0.55"'
        body.append(f'<rect class="growx" x="56" y="{150 + i * 22}" width="{w}" height="6" rx="3" {tone}{once("growx", 1.2, 0.2 + i * 0.1)}/>')
    body += [
        f'<path d="M150 {y(passing):.1f}H356" stroke="{SIGNAL}" stroke-opacity="0.6" stroke-dasharray="3 3"/>',
        f'<path d="{line}" pathLength="1" stroke-dasharray="1" fill="none" stroke="{MUTED}" stroke-opacity="0.7" stroke-width="2" style="animation:{a}line {T}s ease-in-out infinite"/>',
        f'<path d="M{x(3)} {y(103):.1f}L{x(4)} {y(112):.1f}" pathLength="1" stroke-dasharray="1" fill="none" stroke="{SIGNAL}" stroke-width="2" style="animation:{a}seg {T}s ease-out infinite"/>',
    ]
    for i, v in enumerate(scores):
        t0 = draw_end * i / 3 if i < 4 else seg_end
        css.append(f"@keyframes {a}p{i}{{0%,{pct(t0, T)}{{opacity:0}}{pct(t0 + 0.15, T)},{pct(T - 0.5, T)}{{opacity:1}}100%{{opacity:0}}}}")
        body.append(f'<circle cx="{x(i)}" cy="{y(v):.1f}" r="3" fill="{SIGNAL if v >= passing else MUTED}" style="animation:{a}p{i} {T}s linear infinite"/>')
    body += [
        f'<rect x="376.5" y="74.5" width="53" height="177" rx="12" fill="{BG}" stroke="#fff" stroke-opacity="0.09"/>',
        f'<rect x="394" y="80" width="18" height="4" rx="2" fill="{MUTED_BG}"/>',
        f'<rect x="384" y="98" width="38" height="24" rx="4" fill="{MUTED_BG}"/>',
        f'<rect x="384" y="128" width="30" height="5" rx="2.5" fill="{FG}" fill-opacity="0.45"/>',
        f'<rect x="384" y="138" width="38" height="5" rx="2.5" fill="{MUTED}" fill-opacity="0.35"/>',
        f'<rect x="384" y="148" width="34" height="5" rx="2.5" fill="{MUTED}" fill-opacity="0.35"/>',
        f'<rect x="384" y="222" width="38" height="16" rx="4" fill="{SIGNAL}"/>',
        FRAME_BORDER,
    ]
    return body


def plate_art(css: list[str]) -> list[str]:
    """PlateTracker: the camera view scans the plate, and the track confirms after three reads."""
    T = 6.0
    a = uid("pl")
    css.append(f"@keyframes {a}scan{{from{{transform:translateY(0)}}to{{transform:translateY(92px)}}}}")
    css.append(f"@keyframes {a}rec{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}")
    for i in range(3):
        css.append(f"@keyframes {a}r{i}{{0%,{pct(i * 2, T)}{{opacity:0}}{pct(i * 2 + 0.01, T)},{pct(i * 2 + 2, T)}{{opacity:1}}{pct(i * 2 + 2.01, T)},100%{{opacity:0}}}}")
    body = [
        stroke_path("M24 46V24h22M434 24h22v22M24 254v22h22M434 276h22v-22", MUTED, 1.5, ' stroke-opacity="0.5"'),
        f'<circle cx="50" cy="50" r="4" fill="{SIGNAL}" style="animation:{a}rec 2s ease-in-out infinite"/>',
        text(60, 54, "REC", 10.5, MUTED),
        text(430, 54, "CAM 01 · 30 FPS", 10.5, MUTED, align="end"),
        '<g transform="translate(110 114)">'
        f'<rect x="1.5" y="1.5" width="257" height="69" rx="7" stroke-width="3" fill="{SURFACE}" stroke="{FG}"/>'
        f'<rect x="1.5" y="1.5" width="34" height="69" rx="6.5" fill="{FG}"/><rect x="20" y="1.5" width="15.5" height="69" fill="{FG}"/>'
        f'<circle cx="18.5" cy="24" r="8" fill="none" stroke-width="1.6" stroke-dasharray="1.6 2.6" stroke="{BG}"/>'
        + text(18.5, 54, "HR", 12, BG, 700, align="middle")
        + text(148, 48, "RI 123-AB", 31, FG, 700, 1, align="middle")
        + "</g>",
        f'<rect x="96" y="100" width="288" height="100" fill="none" stroke-width="2" stroke="{SIGNAL}"/>',
        f'<rect x="96" y="78" width="104" height="22" fill="{SIGNAL}"/>',
        text(104, 93, "plate 0.94", 11.5, BG, 600),
        f'<path d="M100 104H380" stroke="{SIGNAL}" stroke-opacity="0.7" stroke-width="1.5" style="animation:{a}scan 2.4s ease-in-out infinite alternate"/>',
    ]
    prefix = "track #07 · reads "
    full = prefix + "3/3 · " + "  confirmed"
    x0 = 240 - width(full, 11.5) / 2
    for i in range(3):
        n = i + 1
        parts = text(x0, 238, f"{prefix}{n}/3 · ", 11.5, MUTED)
        tail_x = x0 + width(f"{prefix}{n}/3 · ", 11.5)
        if n == 3:
            parts += check(tail_x + 1, 237, 8.5, SIGNAL, 1.5) + text(tail_x + width("  ", 11.5), 238, "confirmed", 11.5, SIGNAL)
        else:
            parts += text(tail_x, 238, "reading" + "." * n, 11.5, MUTED)
        still = "" if n == 3 else ' opacity="0"'
        body.append(f'<g{still} style="animation:{a}r{i} {T}s linear infinite">{parts}</g>')
    return body


# ── Project cards (content/projects/*.md) ──────────────────────────────────────────────────────

PROJECTS = [
    {
        "slug": "formify", "index": "01", "meta": ["Web", "2026"], "status": "wip", "art": form_art,
        "title": "Formify",
        "summary": "A form builder: one-question-at-a-time forms, endpoints any HTML form can post to, and delivery "
        "of every response to email, Slack, Sheets or a signed webhook. Pre-launch.",
        "stats": [("333", "commits, Oct to Dec 2026"), ("56", "Postgres tables"), ("1,140+", "Vitest tests")],
        "stack": ["Next.js 16", "TypeScript", "PostgreSQL 18", "Drizzle ORM", "Better Auth", "Stripe", "Resend",
                  "Cloudflare R2", "Vitest", "Playwright", "fast-check", "Docker", "Dokploy"],
    },
    {
        "slug": "autoskola", "index": "02", "meta": ["Web + iOS", "2026"], "status": "wip", "art": dashboard_art,
        "title": "Autoskola Plus",
        "summary": "Web and iPhone app for the Croatian driving theory exam: lessons, practice and mock exams "
        "graded by the official rules.",
        "stats": [("13", "lessons"), ("21", "mobile API routes"), ("105", "tests, web and iOS")],
        "stack": ["Next.js 16", "TypeScript", "SwiftUI", "Swift 6", "PostgreSQL", "PGlite", "Drizzle ORM",
                  "Better Auth", "Vitest", "Playwright", "Swift Testing"],
    },
    {
        "slug": "plate-tracker", "index": "03", "meta": ["Computer vision", "2025"], "status": "prototype", "art": plate_art,
        "title": "PlateTracker",
        "summary": "Real-time license plate recognition for Croatian plates: YOLOv8 detection, object tracking "
        "and OCR that votes across frames before it trusts a read.",
        "stats": [("45 px", "smallest plate it reads"), ("4", "binarisations scored per crop"), ("2", "valid reads before it votes")],
        "stack": ["Python", "OpenCV", "YOLOv8", "PaddleOCR", "NumPy", "FastALPR"],
    },
]
STATUS = {"live": "Live", "wip": "In progress", "prototype": "Prototype"}


def card_body(css: set, card: dict, x0: float, w: float, y0: float) -> list[str]:
    """Everything under a card's cover: ledger line, title, summary, stats band, stack and link."""
    pad, size = 28, 13
    out = []
    y, x = y0 + 50, x0 + pad
    out.append(ledger(x, y, card["index"], size, SIGNAL))
    x += ledger_width(card["index"], size) + width(" ", size)
    meta = "· " + " · ".join(card["meta"])
    out.append(ledger(x, y, meta, size))
    x += ledger_width(meta, size) + 14
    label = STATUS[card["status"]]
    right = x0 + w - pad - ledger_width(label, size)
    out.append(ledger(right, y, label, size))
    out.append(f'<circle cx="{right - 12:.1f}" cy="{y - 4.5}" r="4" fill="none" stroke="{SIGNAL if card["status"] == "wip" else MUTED}" stroke-width="1.3"/>')
    out.append(f'<path d="M{x:.1f} {y - 4}.5H{right - 26:.1f}" stroke="#fff" stroke-opacity="0.09"/>')

    out.append(text(x0 + pad, y0 + 104, card["title"], 30, FG, 600, -0.9))
    lines = wrap(card["summary"], 16, w - 2 * pad)
    assert len(lines) <= 4, f"{card['slug']}: the summary needs {len(lines)} lines, the card fits 4"
    for k, line in enumerate(lines):
        out.append(text(x0 + pad, y0 + 142 + k * 24, line, 16, MUTED))

    top = y0 + 244
    out.append(hline(x0, x0 + w, top))
    col = w / len(card["stats"])
    for k, (value, label) in enumerate(card["stats"]):
        cx = x0 + k * col
        if k:
            out.append(vline(cx, top, top + 96))
        out.append(odometer(css, cx + pad, top + 40, value, 26, 600, FG, 0.3 + k * 0.15, -0.6))
        for j, line in enumerate(wrap(label, 14, col - 2 * pad)[:2]):
            out.append(text(cx + pad, top + 64 + j * 19, line, 14, MUTED))

    fy = top + 96
    out.append(hline(x0, x0 + w, fy))
    shown, rest = " · ".join(card["stack"][:3]), len(card["stack"]) - 3
    out.append(
        f'<text x="{x0 + pad}" y="{fy + 31}" font-size="15" fill="{MUTED}" xml:space="preserve">{shown}'
        + (f'<tspan fill-opacity="0.6"> +{rest}</tspan>' if rest > 0 else "") + "</text>"
    )
    out.append(ledger(x0 + w - pad - 18, fy + 31, "Write-up", size, MUTED, "end"))
    out.append(f'<g style="animation:nudgex 4s ease-in-out infinite">{arrow_right(x0 + w - pad - 11, fy + 26.5, 11, MUTED)}</g>')
    return out


def card(card: dict, wide: bool) -> str:
    """A project card. Wide: cover on the left, 1224 across. Otherwise: cover on top, 612 across."""
    css: set = set()
    art_css: list[str] = []
    art = card["art"](art_css)
    clip = uid("card")
    if wide:
        w, h, cover_w = FULL_W - 2 * GUTTER, 400, 640
        canvas = FULL_W
        cover = (f'<g clip-path="url(#{clip})"><rect x="{GUTTER}" y="0" width="{cover_w}" height="{h}" fill="{COVER}"/>'
                 f'<g transform="translate({GUTTER} 0) scale({cover_w / 480:.4f})">{"".join(art)}</g></g>')
        body_parts = card_body(css, card, GUTTER + cover_w, w - cover_w, 0) + [vline(GUTTER + cover_w, 0, h)]
    else:
        w, cover_h = HALF_W - 2 * GUTTER, 320
        h, canvas = cover_h + 392, HALF_W
        scale = w / 480
        cover = (f'<g clip-path="url(#{clip})"><rect x="{GUTTER}" y="0" width="{w}" height="{cover_h}" fill="{COVER}"/>'
                 f'<g transform="translate({GUTTER} {(cover_h - 300 * scale) / 2:.1f}) scale({scale:.4f})">{"".join(art)}</g></g>')
        body_parts = card_body(css, card, GUTTER, w, cover_h) + [hline(GUTTER, GUTTER + w, cover_h)]
    body = [
        f'<defs><clipPath id="{clip}"><rect x="{GUTTER}" y="0" width="{w}" height="{h}" rx="12"/></clipPath></defs>',
        f'<rect x="{GUTTER}" y="0" width="{w}" height="{h}" rx="12" fill="{CARD}"/>',
        cover,
        *body_parts,
        f'<rect x="{GUTTER + 0.5}" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="none" stroke="#fff" stroke-opacity="0.09"/>',
    ]
    alt = f"{card['title']}: {card['summary']}"
    return document(canvas, h, alt, body, sorted(css) + art_css)


# ── ~/stack (content/about.md skills) ──────────────────────────────────────────────────────────

STACK = [
    ("Languages", ["TypeScript", "JavaScript", "Python", "Swift", "SQL", "HTML/CSS"]),
    ("Frontend", ["React", "Next.js", "Tailwind CSS", "shadcn/ui", "Motion", "Three.js", "SwiftUI"]),
    ("Backend", ["Node.js", "Server Actions", "Better Auth", "Stripe", "Resend", "FastAPI", "REST"]),
    ("Data & ML", ["PostgreSQL", "Drizzle ORM", "OpenCV", "YOLOv8", "PaddleOCR", "NumPy"]),
    ("Testing & infra", ["Vitest", "Playwright", "Docker", "Cloudflare", "Vercel", "Git"]),
]
DAILY = {"TypeScript", "Python", "Next.js", "React", "PostgreSQL", "Drizzle ORM"}


def stack() -> str:
    row, top = 56, 84
    h = top + len(STACK) * row + 20
    body = [panel(GUTTER, 0, FULL_W - 2 * GUTTER, h)]
    right = GUTTER + CONTENT_RIGHT
    legend = "Every day"
    body += title_bar(GUTTER, FULL_W - 2 * GUTTER, "stack",
                      f'<circle cx="{right - ledger_width(legend) - 12:.1f}" cy="29.5" r="3.5" fill="{SIGNAL}"/>'
                      + ledger(right, 34, legend, 12, MUTED, "end"))
    n = 0
    for i, (group, items) in enumerate(STACK):
        y = top + i * row
        body.append(f'<g{once("fade", 0.8, 0.1 + i * 0.1)}>{ledger(GUTTER + 40, y + 21, group, 12, MUTED)}</g>')
        x = GUTTER + 240
        for item in items:
            daily = item in DAILY
            cw = width(item, 14) + 28 + (14 if daily else 0)
            chip = [f'<rect x="{x + 0.5:.1f}" y="{y + 0.5}" width="{cw - 1:.1f}" height="31" rx="7" fill="#fff" fill-opacity="0.025" '
                    f'stroke="{SIGNAL if daily else "#fff"}" stroke-opacity="{0.45 if daily else 0.12}"/>']
            tx = x + 14
            if daily:
                chip.append(f'<circle cx="{x + 16:.1f}" cy="{y + 16}" r="3" fill="{SIGNAL}"/>')
                tx += 14
            chip.append(text(tx, y + 21, item, 14, FG))
            body.append(f'<g{once("rise", 0.7, 0.2 + i * 0.1 + n * 0.012)}>{"".join(chip)}</g>')
            x += cw + 10
            n += 1
    return document(FULL_W, h, "Stack: " + "; ".join(f"{g}: {', '.join(items)}" for g, items in STACK), body)
