"""
Shared drawing kit for the profile SVGs: the teov.dev palette, JetBrains Mono, text, shapes and
the small animation helpers every panel uses.

GitHub shows README images without loading web fonts, so each SVG embeds JetBrains Mono, subset to
the characters that SVG uses (a few KB instead of 55 KB). Characters missing from the font, like
↗ → ✓ ↵, are drawn as shapes. Colours mirror dev_portfolio/src/app/globals.css.
"""

from __future__ import annotations

import base64
import html
import io
import itertools
import re
from functools import lru_cache
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONTS = [ASSETS / "fonts" / "JetBrainsMono-latin.woff2", ASSETS / "fonts" / "JetBrainsMono-latin-ext.woff2"]

# ── Palette ────────────────────────────────────────────────────────────────────────────────────
BG = "#0a0a0a"
CARD = "#111111"  # --card: white at 3% over the background
SURFACE = "#121212"
COVER = "#141414"  # cover art backdrop: --muted at 40% over the card
MUTED_BG = "#1a1a1a"
FG = "#ededec"
MUTED = "#8b8b88"
IDLE = "#74746f"
SIGNAL = "#ff7a2f"
ADVANCE = 0.6  # every JetBrains Mono glyph is 0.6 em wide

# ── Grid ───────────────────────────────────────────────────────────────────────────────────────
# Full-width images are 1224 wide and half cards 612, each with a 12-unit transparent gutter on
# both sides. Shown at width 100% and 50% with nothing between the halves, every edge lines up and
# the gap between two halves matches the gap between rows.
FULL_W, HALF_W, GUTTER = 1224, 612, 12
CONTENT_W = FULL_W - 2 * GUTTER  # 1200

_ids = itertools.count(1)


def uid(prefix: str) -> str:
    return f"{prefix}{next(_ids)}"


# ── Text ───────────────────────────────────────────────────────────────────────────────────────


def width(s: str, size: float, spacing: float = 0) -> float:
    """Advance width of a monospace string, letter-spacing included."""
    return len(s) * (size * ADVANCE + spacing)


def text(x, y, s, size, fill=FG, weight=400, spacing=0.0, align="start", extra="") -> str:
    """One line of text. `align` is done here from the monospace advance, not with text-anchor,
    so letter-spacing can't shift it."""
    if align == "end":
        x -= width(s, size, spacing) - spacing
    elif align == "middle":
        x -= (width(s, size, spacing) - spacing) / 2
    ls = f' letter-spacing="{spacing:g}"' if spacing else ""
    w = f' font-weight="{weight}"' if weight != 400 else ""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size:g}"{w} fill="{fill}"{ls} '
        f'xml:space="preserve"{extra}>{escape(s)}</text>'
    )


def ledger_spacing(size: float) -> float:
    return round(size * 0.12, 2)


def ledger(x, y, s, size=12, fill=MUTED, align="start", extra="") -> str:
    """The site's small uppercase label: 0.12em tracking."""
    return text(x, y, s.upper(), size, fill, 500, ledger_spacing(size), align, extra)


def ledger_width(s: str, size: float = 12) -> float:
    return width(s, size, ledger_spacing(size)) - ledger_spacing(size)


def wrap(s: str, size: float, max_width: float) -> list[str]:
    import textwrap

    return textwrap.wrap(s, int(max_width / (size * ADVANCE)))


# ── Shapes ─────────────────────────────────────────────────────────────────────────────────────


def hline(x1, x2, y, opacity=0.09) -> str:
    return f'<path d="M{x1:g} {y:g}.5H{x2:g}" stroke="#fff" stroke-opacity="{opacity}"/>'


def vline(x, y1, y2, opacity=0.09) -> str:
    return f'<path d="M{x:g}.5 {y1:g}V{y2:g}" stroke="#fff" stroke-opacity="{opacity}"/>'


def panel(x, y, w, h, fill=BG, rx=14) -> str:
    return (
        f'<rect x="{x + 0.5:g}" y="{y + 0.5:g}" width="{w - 1:g}" height="{h - 1:g}" rx="{rx}" '
        f'fill="{fill}" stroke="#fff" stroke-opacity="0.09"/>'
    )


def stroke_path(d, color, w=1.5, extra="") -> str:
    return (
        f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round" '
        f'stroke-linejoin="round"{extra}/>'
    )


def arrow_right(x, y, s, color, w=1.6, extra="") -> str:
    """→ with its left end at (x, y), s wide."""
    return stroke_path(f"M{x} {y}h{s}M{x + s * 0.55} {y - s * 0.45}L{x + s} {y}L{x + s * 0.55} {y + s * 0.45}", color, w, extra)


def arrow_up_right(x, y, s, color, w=1.6, extra="") -> str:
    """↗ in an s×s box with its bottom-left corner at (x, y)."""
    return stroke_path(f"M{x} {y}L{x + s} {y - s}M{x + s * 0.3} {y - s}H{x + s}V{y - s * 0.3}", color, w, extra)


def check(x, y, s, color, w=1.6) -> str:
    """✓ in an s×s box with its bottom-left corner at (x, y)."""
    return stroke_path(f"M{x} {y - s * 0.45}L{x + s * 0.38} {y - s * 0.08}L{x + s} {y - s * 0.9}", color, w)


def chevron(x, y, s, color, w=2) -> str:
    """❯ with its tip at mid-height, the glyph box's bottom-left at (x, y)."""
    return stroke_path(f"M{x} {y - s}l{s * 0.55} {s / 2}-{s * 0.55} {s / 2}", color, w)


ICONS = {  # lucide, 24×24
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


def live_dot(cx, cy, r=4, color=SIGNAL) -> str:
    """The site's LiveDot: a solid dot with a ring that keeps pinging out."""
    return (
        f'<circle class="ping" cx="{cx:g}" cy="{cy:g}" r="{r}" fill="{color}"/>'
        f'<circle cx="{cx:g}" cy="{cy:g}" r="{r}" fill="{color}"/>'
    )


def title_bar(x, w, name, right: str = "", h=56) -> list[str]:
    """A panel's top strip: ~/name on the left, anything on the right, a hairline under it."""
    return [
        f'<text x="{x + 28}" y="{h / 2 + 6:g}" font-size="16" font-weight="600" letter-spacing="-0.3" xml:space="preserve">'
        f'<tspan fill="{MUTED}">~/</tspan><tspan fill="{FG}">{escape(name)}</tspan></text>',
        right,
        hline(x, x + w, h),
    ]


# ── Motion ─────────────────────────────────────────────────────────────────────────────────────

BASE_CSS = [
    "@keyframes blink{0%,100%{opacity:1}50%{opacity:0}}",
    ".blink{animation:blink 1.1s step-end infinite}",
    "@keyframes ping{0%{transform:scale(1);opacity:.55}80%,100%{transform:scale(2.6);opacity:0}}",
    ".ping{transform-box:fill-box;transform-origin:center;animation:ping 2s cubic-bezier(0,0,.2,1) infinite}",
    "@keyframes rise{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}",
    "@keyframes fade{from{opacity:0}to{opacity:1}}",
    "@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}",
    "@keyframes grow{from{transform:scaleY(0)}to{transform:none}}",
    "@keyframes growx{from{transform:scaleX(0)}to{transform:none}}",
    ".grow{transform-box:fill-box;transform-origin:bottom}",
    ".growx{transform-box:fill-box;transform-origin:left}",
    "@keyframes nudge{0%,70%,100%{transform:none}80%{transform:translate(2px,-2px)}}",
    "@keyframes nudgex{0%,70%,100%{transform:none}80%{transform:translateX(3px)}}",
]
EASE = "cubic-bezier(.16,1,.3,1)"  # ease-out-expo, the site's motion curve


def pct(t: float, total: float) -> str:
    return f"{max(0.0, min(100.0, t / total * 100)):.3f}%"


def once(name: str, dur: float, delay: float = 0, ease: str = EASE) -> str:
    """Inline style for an entrance animation that plays once and holds its end state."""
    return f' style="animation:{name} {dur:g}s {ease} {delay:.2f}s both"'


def odometer(css: set, x, y, value: str, size: int, weight=600, fill=FG, delay=0.0, spacing=0.0) -> str:
    """A number whose digits roll up from 0 like a mechanical counter, then stay.
    Without motion, the final digits show."""
    cw = size * ADVANCE + spacing
    pitch = round(size * 1.25, 2)
    cid = uid("odo")
    out = [
        f'<clipPath id="{cid}"><rect x="{x - 2:.1f}" y="{y - size * 0.95:.1f}" width="{len(value) * cw + 4:.1f}" '
        f'height="{size * 1.25:.1f}"/></clipPath><g clip-path="url(#{cid})">'
    ]
    for i, ch in enumerate(value):
        cx = x + i * cw
        if ch.isdigit():
            d = int(ch)
            name = f"roll{size}d{d}"
            css.add(f"@keyframes {name}{{from{{transform:translateY(0)}}to{{transform:translateY(-{d * pitch:g}px)}}}}")
            column = "".join(text(cx, y + k * pitch, str(k), size, fill, weight) for k in range(d + 1))
            out.append(
                f'<g transform="translate(0 {-d * pitch:g})" '
                f'style="animation:{name} 1.6s {EASE} {delay + i * 0.07:.2f}s both">{column}</g>'
            )
        else:
            out.append(text(cx, y, ch, size, fill, weight))
    out.append("</g>")
    return "".join(out)


def reveal_frames(n: int, start: float, step: float, hold_until: float, delete_step: float | None = None):
    """(time, chars shown) keyframes for typing n characters, holding, then deleting or clearing."""
    frames = [(0.0, 0), (start, 0)] + [(start + k * step, k) for k in range(1, n + 1)]
    if delete_step:
        frames += [(hold_until + k * delete_step, n - k) for k in range(1, n + 1)]
    else:
        frames.append((hold_until, 0))
    return frames


def translate_keyframes(name: str, frames, unit: float, total: float) -> str:
    """Step keyframes moving an element right by `unit` per character shown."""
    body = "".join(f"{pct(t, total)}{{transform:translateX({k * unit:.2f}px)}}" for t, k in frames)
    return f"@keyframes {name}{{{body}100%{{transform:translateX(0px)}}}}"


# ── Font and document ──────────────────────────────────────────────────────────────────────────


@lru_cache(maxsize=None)
def _codepoints(path: Path) -> frozenset[int]:
    from fontTools.ttLib import TTFont

    return frozenset(TTFont(path).getBestCmap())


def font_css(chars: set[str]) -> str:
    """@font-face rules embedding JetBrains Mono subset to `chars`, one per source file."""
    from fontTools import subset
    from fontTools.ttLib import TTFont

    wanted = {ord(c) for c in chars if c.isprintable()} | {0x20}
    rules = []
    for path in FONTS:
        cps = sorted(wanted & _codepoints(path))
        if not cps:
            continue
        wanted -= set(cps)
        font = TTFont(path, recalcTimestamp=False)  # same bytes every build, so unchanged SVGs stay unchanged
        options = subset.Options()
        options.flavor = "woff2"
        options.name_IDs = []
        subsetter = subset.Subsetter(options)
        subsetter.populate(unicodes=cps)
        subsetter.subset(font)
        buf = io.BytesIO()
        font.flavor = "woff2"
        font.save(buf)
        data = base64.b64encode(buf.getvalue()).decode("ascii")
        ranges = ",".join(f"U+{cp:X}" for cp in cps)
        rules.append(
            '@font-face{font-family:"JBM";font-weight:100 800;'
            f'src:url(data:font/woff2;base64,{data}) format("woff2");unicode-range:{ranges}}}'
        )
    return "".join(rules)


def document(w: int, h: int, label: str, body: list[str], css: list[str] | set[str] = (), still: str = "") -> str:
    """A complete SVG. `still` is extra CSS for prefers-reduced-motion, after all animation stops."""
    content = "\n".join(b for b in body if b)
    visible = html.unescape(re.sub(r"<[^>]+>", "", content))
    rules = sorted(css) if isinstance(css, set) else list(css)
    style = "\n".join(
        [
            font_css(set(visible)),
            'text{font-family:"JBM",ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}',
            *BASE_CSS,
            *rules,
            "@media (prefers-reduced-motion:reduce){*{animation:none!important}" + still + "}",
        ]
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{escape(label, {chr(34): "&quot;"})}">\n'
        f"<title>{escape(label)}</title>\n<style>{style}</style>\n{content}\n</svg>\n"
    )
