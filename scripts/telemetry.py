"""
~/telemetry: contribution analytics drawn from live GitHub data.

Data (no token needed, so the same code runs locally and in Actions):
  - the contribution calendar from github.com/users/<login>/contributions, the one on the profile.
    It counts private work only when "Include private contributions on my profile" is on.
  - profile and repositories from the REST API. GITHUB_TOKEN raises the rate limit. STATS_TOKEN, a
    token of yours that can read your private repositories, adds their languages to the breakdown.
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta, timezone

from svgkit import (
    EASE, FG, FULL_W, GUTTER, MUTED, MUTED_BG, SIGNAL, document, hline, ledger, ledger_width, live_dot,
    odometer, once, panel, pct, text, title_bar, uid, vline, width,
)

LOGIN = "Parzival32"
SKIP_REPOS = {LOGIN}  # this repository: its Python is only the README build
UA = "profile-readme-telemetry"


# ── Fetch ──────────────────────────────────────────────────────────────────────────────────────


def _get(url: str, token: str | None = None, accept: str = "application/vnd.github+json") -> bytes:
    headers = {"User-Agent": UA, "Accept": accept}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as res:
        return res.read()


def fetch_calendar(login: str) -> list[tuple[str, int, int]]:
    """(date, contributions, level 0–4) for every day on the profile's contribution graph."""
    page = _get(f"https://github.com/users/{login}/contributions", accept="text/html").decode()
    cells = re.findall(r'data-date="(\d{4}-\d{2}-\d{2})" id="(contribution-day-component-\d+-\d+)" data-level="(\d)"', page)
    tips = dict(re.findall(r'for="(contribution-day-component-\d+-\d+)"[^>]*>([^<]*)</tool-tip>', page))
    if len(cells) < 360:
        raise RuntimeError(f"found {len(cells)} days on the contribution graph; GitHub's markup may have changed")
    days = []
    for day, cell_id, level in cells:
        m = re.match(r"\s*(No|[\d,]+) contributions?", tips.get(cell_id, ""))
        if not m:
            raise RuntimeError(f"no contribution count for {day}: {tips.get(cell_id)!r}")
        days.append((day, 0 if m.group(1) == "No" else int(m.group(1).replace(",", "")), int(level)))
    return sorted(days)


def fetch_languages(login: str, token: str | None, private_token: str | None) -> tuple[dict[str, int], int]:
    if private_token:
        url, token = "https://api.github.com/user/repos?affiliation=owner&per_page=100", private_token
    else:
        url = f"https://api.github.com/users/{login}/repos?type=owner&per_page=100"
    repos = [r for r in json.loads(_get(url, token)) if not r["fork"] and r["name"] not in SKIP_REPOS]
    total: Counter = Counter()
    for repo in repos:
        total.update(json.loads(_get(repo["languages_url"], token)))
    return dict(total.most_common()), len(repos)


CONTRIBUTIONS_QUERY = """
query {
  viewer {
    login
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
      totalIssueContributions
      totalRepositoriesWithContributedCommits
      commitContributionsByRepository(maxRepositories: 100) {
        repository { isPrivate }
        contributions { totalCount }
      }
      contributionCalendar {
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
}
"""
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def parse_contributions(response: dict, login: str) -> tuple[list, dict]:
    """The calendar and commit totals from CONTRIBUTIONS_QUERY. Only counts and an is-private flag
    are kept: private repository names never leave GitHub."""
    if response.get("errors"):
        raise RuntimeError("; ".join(e.get("message", "?") for e in response["errors"]))
    viewer = response["data"]["viewer"]
    if viewer["login"].lower() != login.lower():
        raise RuntimeError(f"STATS_TOKEN belongs to {viewer['login']}, not {login}")
    c = viewer["contributionsCollection"]
    days = sorted(
        (d["date"], d["contributionCount"], LEVELS[d["contributionLevel"]])
        for week in c["contributionCalendar"]["weeks"] for d in week["contributionDays"]
    )
    private = sum(r["contributions"]["totalCount"] for r in c["commitContributionsByRepository"] if r["repository"]["isPrivate"])
    public = sum(r["contributions"]["totalCount"] for r in c["commitContributionsByRepository"] if not r["repository"]["isPrivate"])
    commits = {
        "total": c["totalCommitContributions"],
        "private": private,
        "public": public,
        "repos": c["totalRepositoriesWithContributedCommits"],
        "pull_requests": c["totalPullRequestContributions"],
        "reviews": c["totalPullRequestReviewContributions"],
        "issues": c["totalIssueContributions"],
    }
    return days, commits


def fetch_contributions(login: str, token: str) -> tuple[list, dict]:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": CONTRIBUTIONS_QUERY}).encode(),
        headers={"User-Agent": UA, "Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        return parse_contributions(json.loads(res.read()), login)


def fetch(login: str = LOGIN) -> dict:
    token = os.environ.get("GITHUB_TOKEN") or None
    private_token = os.environ.get("STATS_TOKEN") or None
    profile = json.loads(_get(f"https://api.github.com/users/{login}", token))
    try:
        languages, repo_count = fetch_languages(login, token, private_token)
    except Exception as e:
        if not private_token:
            raise
        print(f"::warning::STATS_TOKEN could not list your repositories, counting public ones only: {e}")
        languages, repo_count = fetch_languages(login, token, None)
        private_token_repos = False
    else:
        private_token_repos = bool(private_token)

    # With your own token, the calendar and commit totals include private repositories whatever the
    # profile setting says. Without it, the public calendar counts private work only when
    # "Include private contributions on my profile" is on, and per-repository commits aren't known.
    days, commits, source = None, None, "public calendar"
    if private_token:
        try:
            days, commits = fetch_contributions(login, private_token)
            source = "GraphQL with STATS_TOKEN"
        except Exception as e:  # keep the daily build going on the public calendar, but say why
            print(f"::warning::STATS_TOKEN could not read your contributions, using the public calendar instead: {e}")
    if days is None:
        days = fetch_calendar(login)
    print(f"contributions: {sum(n for _, n, _ in days)} from the {source}" + (f", commits: {commits['total']}" if commits else ""))
    return {
        "login": login,
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "days": days,
        "commits": commits,
        "since": profile["created_at"][:10],
        "public_repos": profile["public_repos"],
        "languages": languages,
        "language_repos": repo_count,
        "private_repos_included": private_token_repos,
    }


# ── Analysis ───────────────────────────────────────────────────────────────────────────────────


def fmt_day(d: date, year=False) -> str:
    return f"{d.day} {d:%b}" + (f" {d.year}" if year else "")


def analyse(data: dict) -> dict:
    days = [(date.fromisoformat(d), n, lvl) for d, n, lvl in data["days"]]
    counts = [n for _, n, _ in days]
    total, active = sum(counts), sum(1 for n in counts if n)

    # Longest run of days with something, and the run that is still going (today may be empty so far).
    longest, best_span, run, run_start = 0, None, 0, None
    for d, n, _ in days:
        if n:
            run_start = d if run == 0 else run_start
            run += 1
            if run > longest:
                longest, best_span = run, (run_start, d)
        else:
            run = 0
    current, i = 0, len(days) - 1
    if i >= 0 and days[i][1] == 0:
        i -= 1
    while i >= 0 and days[i][1]:
        current, i = current + 1, i - 1
    current_since = days[i + 1][0] if current else None

    weekdays = [0] * 7  # Monday first
    for d, n, _ in days:
        weekdays[d.weekday()] += n
    first = days[0][0] - timedelta(days=(days[0][0].weekday() + 1) % 7)  # the graph's first Sunday
    weeks = [0] * ((days[-1][0] - first).days // 7 + 1)
    for d, n, _ in days:
        weeks[(d - first).days // 7] += n
    best_day = max(days, key=lambda x: x[1])
    best_week = max(range(len(weeks)), key=lambda w: weeks[w])
    return {
        "days": days, "first": first, "total": total, "active": active, "longest": longest,
        "longest_span": best_span, "current": current, "current_since": current_since, "weekdays": weekdays,
        "weeks": weeks, "best_day": best_day, "best_week": (first + timedelta(weeks=best_week), weeks[best_week]),
    }


# ── Render ─────────────────────────────────────────────────────────────────────────────────────

LEVEL_FILL = [("#fff", 0.045), (SIGNAL, 0.3), (SIGNAL, 0.52), (SIGNAL, 0.76), (SIGNAL, 1)]


def cell(x, y, s, level, extra="") -> str:
    color, opacity = LEVEL_FILL[level]
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{s}" height="{s}" rx="3" fill="{color}" fill-opacity="{opacity}"{extra}/>'


def plural(n: int, word: str) -> str:
    return word if n == 1 else word + "s"


def share(part: int, commits: dict) -> float:
    seen = commits["private"] + commits["public"]
    return part / seen if seen else 0.0


def commit_row(c: dict, x0: float, w: float, left: float, right: float, y: float) -> list[str]:
    """Where the year's commits went: private against public repositories, plus the other work."""
    out = [hline(x0, x0 + w, y), ledger(left, y + 36, "Commits by visibility")]
    other = [(c["repos"], "repo"), (c["pull_requests"], "pull request"), (c["reviews"], "review"), (c["issues"], "issue")]
    out.append(ledger(right, y + 36, " · ".join(f"{n:,} {plural(n, word)}" for n, word in other), 12, MUTED, "end"))
    parts = [("Private repos", c["private"], SIGNAL, 1.0), ("Public repos", c["public"], FG, 0.45)]
    bx, span = left, right - left
    for i, (name, n, fill, op) in enumerate(parts):
        seg = span * share(n, c)
        if seg > 0:
            out.append(f'<rect class="growx" x="{bx:.1f}" y="{y + 54}" width="{max(seg - 3, 1):.1f}" height="8" rx="4" '
                       f'fill="{fill}" fill-opacity="{op}"{once("growx", 1.2, 0.3 + i * 0.15)}/>')
        bx += seg
    if not c["private"] + c["public"]:
        out.append(f'<rect x="{left}" y="{y + 54}" width="{span}" height="8" rx="4" fill="{MUTED_BG}"/>')
    lx = left
    for name, n, fill, op in parts:
        value = f"{n:,} · {share(n, c):.0%}"
        out.append(f'<circle cx="{lx + 4}" cy="{y + 89}" r="4" fill="{fill}" fill-opacity="{op}"/>')
        out.append(text(lx + 14, y + 94, name, 13, FG) + text(lx + 14 + width(name + " ", 13), y + 94, value, 13, MUTED))
        lx += 14 + width(f"{name} {value}", 13) + 32
    return out


def render(data: dict) -> str:
    a = analyse(data)
    css: set = set()
    x0, w = GUTTER, FULL_W - 2 * GUTTER
    left, right = x0 + 40, x0 + w - 40
    updated = datetime.strptime(data["fetched_at"], "%Y-%m-%dT%H:%MZ")
    langs = {k: v for k, v in data["languages"].items() if v}
    show_langs = len(langs) >= 2
    commits = data.get("commits")
    h = 640 + (124 if commits else 0) + (124 if show_langs else 0) + 44

    body = [panel(x0, 0, w, h)]
    stamp = f"Updated {fmt_day(updated.date(), True)}"
    body += title_bar(x0, w, "telemetry",
                      live_dot(right + 12 - ledger_width(stamp) - 14, 29.5, 3.5) + ledger(right + 12, 34, stamp, 12, MUTED, "end"))

    # KPI band.
    d0, d1 = a["longest_span"] or (None, None)
    kpis = [
        ("Commits", f"{commits['total']:,}", "", f"{share(commits['private'], commits):.0%} in private repos")
        if commits else ("Contributions", f"{a['total']:,}", "", "in the last year"),
        ("Active days", str(a["active"]), "", f"{a['active'] / len(a['days']):.0%} of the year"),
        ("Current streak", str(a["current"]), plural(a["current"], " day"),
         f"since {fmt_day(a['current_since'])}" if a["current"] else "starts with the next commit"),
        ("Longest streak", str(a["longest"]), plural(a["longest"], " day"),
         (fmt_day(d0) + (f" — {fmt_day(d1, True)}" if d1 != d0 else f" {d0.year}")) if d0 else "nothing yet"),
    ]
    tile = w / 4
    for i, (label, value, unit, sub) in enumerate(kpis):
        tx = x0 + i * tile
        if i:
            body.append(vline(tx, 56, 176))
        body.append(ledger(tx + 28, 92, label))
        body.append(odometer(css, tx + 28, 142, value, 40, 600, FG, 0.2 + i * 0.12, -1.2))
        if unit:
            body.append(text(tx + 28 + len(value) * (40 * 0.6 - 1.2) + 2, 142, unit, 15, MUTED))
        body.append(text(tx + 28, 166, sub, 13, MUTED))
    body.append(hline(x0, x0 + w, 176))

    # Heatmap.
    pitch, size, top = 20, 16, 252
    gx = right - len(a["weeks"]) * pitch + (pitch - size)
    body.append(ledger(left, 214, f"Contribution graph · {a['total']:,} in the last year"))
    # Legend, right-aligned: LESS ■■■■■ MORE
    lx = right
    more_w = ledger_width("More")
    body.append(ledger(lx, 214, "More", 12, MUTED, "end"))
    sx = lx - more_w - 10 - 5 * 15
    for lvl in range(5):
        body.append(cell(sx + lvl * 15, 203, 11, lvl))
    body.append(ledger(sx - 10, 214, "Less", 12, MUTED, "end"))

    last_month = None
    last_label_week = -9
    for wk in range(len(a["weeks"])):
        sunday = a["first"] + timedelta(weeks=wk)
        month = (sunday + timedelta(days=6)).month if wk == 0 else sunday.month
        if month != last_month and wk - last_label_week >= 3:
            label_day = sunday if wk else sunday + timedelta(days=6)
            body.append(text(gx + wk * pitch, top - 12, f"{label_day:%b}".lower(), 12, MUTED))
            last_label_week = wk
        last_month = month
    for row, name in ((1, "mon"), (3, "wed"), (5, "fri")):
        body.append(text(left, top + row * pitch + 12, name, 12, MUTED))

    by_week: dict[int, list] = {}
    for d, n, lvl in a["days"]:
        by_week.setdefault((d - a["first"]).days // 7, []).append((d, n, lvl))
    for wk, cells in sorted(by_week.items()):
        col = "".join(cell(gx + wk * pitch, top + ((d.weekday() + 1) % 7) * pitch, size, lvl) for d, _, lvl in cells)
        body.append(f'<g{once("rise", 0.6, 0.15 + wk * 0.014)}>{col}</g>')
    today, n_today, _ = a["days"][-1]
    tx_, ty_ = gx + (len(a["weeks"]) - 1) * pitch, top + ((today.weekday() + 1) % 7) * pitch
    body.append(f'<rect class="ping" x="{tx_:.1f}" y="{ty_:.1f}" width="{size}" height="{size}" rx="3" fill="none" stroke="{SIGNAL}" stroke-width="1.5"/>')

    # A slow scan across the graph, like the plate scanner.
    grid_w = len(a["weeks"]) * pitch
    gid, cid = uid("sweep"), uid("grid")
    css.add(f"@keyframes sweep{{0%{{transform:translateX(-60px)}}70%,100%{{transform:translateX({grid_w + 20}px)}}}}")
    body.append(
        f'<defs><linearGradient id="{gid}"><stop offset="0" stop-color="{SIGNAL}" stop-opacity="0"/>'
        f'<stop offset="1" stop-color="{SIGNAL}" stop-opacity="0.16"/></linearGradient>'
        f'<clipPath id="{cid}"><rect x="{gx - 2:.1f}" y="{top - 2}" width="{grid_w}" height="{7 * pitch}"/></clipPath></defs>'
        f'<g clip-path="url(#{cid})"><g style="animation:sweep 9s linear 2s infinite" transform="translate(-60 0)">'
        f'<rect x="{gx:.1f}" y="{top - 2}" width="40" height="{7 * pitch}" fill="url(#{gid})"/>'
        f'<path d="M{gx + 40:.1f} {top - 2}v{7 * pitch}" stroke="{SIGNAL}" stroke-opacity="0.5"/></g></g>'
    )

    best_d, best_n, _ = a["best_day"]
    week_start, week_n = a["best_week"]
    notes = [
        ("Busiest day", f"{best_d:%a} {fmt_day(best_d)} · {best_n}" if best_n else "none yet"),
        ("Best week", f"{fmt_day(week_start)} · {week_n}" if week_n else "none yet"),
        ("Favourite day", f"{['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'][max(range(7), key=lambda i: a['weekdays'][i])]}s" if a["total"] else "none yet"),
    ]
    nx = left
    for label, value in notes:
        body.append(ledger(nx, 418, label))
        vx = nx + ledger_width(label) + 12
        body.append(text(vx, 418, value, 13, FG))
        nx = vx + width(value, 13) + 40
    body.append(hline(x0, x0 + w, 444))

    # By weekday.
    body.append(ledger(left, 480, "By weekday"))
    peak = max(a["weekdays"]) or 1
    base, tall, bw = 604, 84, 40
    span = (x0 + w / 2 - 40) - left
    step = (span - bw) / 6
    for i, (name, n) in enumerate(zip(["mon", "tue", "wed", "thu", "fri", "sat", "sun"], a["weekdays"])):
        bx = left + i * step
        bh = max(2.0, tall * n / peak) if n else 2.0
        top_n = n == peak and n > 0
        body.append(f'<rect x="{bx:.1f}" y="{base - tall}" width="{bw}" height="{tall}" rx="4" fill="#fff" fill-opacity="0.03"/>')
        body.append(f'<rect class="grow" x="{bx:.1f}" y="{base - bh:.1f}" width="{bw}" height="{bh:.1f}" rx="4" '
                    f'fill="{SIGNAL}" fill-opacity="{1 if top_n else 0.45}"{once("grow", 1.1, 0.4 + i * 0.07)}/>')
        body.append(text(bx + bw / 2, base - bh - 8, str(n), 12, FG if top_n else MUTED, align="middle", extra=once("fade", 0.6, 0.9 + i * 0.07)))
        body.append(text(bx + bw / 2, base + 22, name, 12, MUTED, align="middle"))
    mid = x0 + w / 2
    body.append(vline(mid, 444, 640))

    # Weekly trend.
    cx0, cx1, cy0, cy1 = mid + 40, right, 508, 604
    body.append(ledger(cx0, 480, "Weekly"))
    body.append(ledger(cx1, 480, f"Last {len(a['weeks'])} weeks", 12, MUTED, "end"))
    weeks = a["weeks"]
    wmax = max(weeks) or 1
    pts = [(cx0 + i * (cx1 - cx0) / (len(weeks) - 1), cy1 - (cy1 - cy0) * n / wmax) for i, n in enumerate(weeks)]
    line = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    fid = uid("area")
    body.append(
        f'<defs><linearGradient id="{fid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{SIGNAL}" stop-opacity="0.28"/>'
        f'<stop offset="1" stop-color="{SIGNAL}" stop-opacity="0"/></linearGradient></defs>'
    )
    body.append(hline(cx0, cx1, cy1, 0.12))
    body.append(f'<path d="{line}L{cx1:.1f} {cy1}L{cx0:.1f} {cy1}Z" fill="url(#{fid})"{once("fade", 1.2, 1.6)}/>')
    body.append(f'<path d="{line}" pathLength="1" stroke-dasharray="1" fill="none" stroke="{SIGNAL}" stroke-width="1.8" '
                f'stroke-linejoin="round"{once("draw", 2.2, 0.5, "ease-in-out")}/>')
    pk = max(range(len(weeks)), key=lambda i: weeks[i])
    if weeks[pk]:
        px, py = pts[pk]
        body.append(f'<g{once("fade", 0.5, 2.4)}><circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="{SIGNAL}"/>'
                    f'{text(px + (10 if px < cx1 - 60 else -10), py + 4, str(weeks[pk]), 12, FG, 600, align="start" if px < cx1 - 60 else "end")}</g>')
    body.append(text(cx0, cy1 + 22, f"{a['first']:%b %Y}".lower(), 12, MUTED))
    body.append(text(cx1, cy1 + 22, "now", 12, MUTED, align="end"))

    y = 640
    if commits:
        body += commit_row(commits, x0, w, left, right, y)
        y += 124
    if show_langs:
        body.append(hline(x0, x0 + w, y))
        total = sum(langs.values())
        shown = list(langs.items())[:5]
        other = total - sum(v for _, v in shown)
        if other:
            shown.append(("Other", other))
        scope = "public and private" if data.get("private_repos_included") else "public"
        body.append(ledger(left, y + 36, "Languages"))
        body.append(ledger(right, y + 36, f"By code size · {data['language_repos']} {scope} {plural(data['language_repos'], 'repo')}", 12, MUTED, "end"))
        bx = left
        for i, (name, v) in enumerate(shown):
            seg = (right - left) * v / total
            body.append(f'<rect class="growx" x="{bx:.1f}" y="{y + 54}" width="{max(seg - 3, 1):.1f}" height="8" rx="4" '
                        f'fill="{SIGNAL if i == 0 else FG}" fill-opacity="{1 if i == 0 else max(0.15, 0.7 - i * 0.14):.2f}"'
                        f'{once("growx", 1.2, 0.3 + i * 0.1)}/>')
            bx += seg
        lx = left
        for i, (name, v) in enumerate(shown):
            fill = SIGNAL if i == 0 else FG
            op = 1 if i == 0 else max(0.15, 0.7 - i * 0.14)
            label = f"{name} {v / total:.1%}"
            body.append(f'<circle cx="{lx + 4}" cy="{y + 89}" r="4" fill="{fill}" fill-opacity="{op:.2f}"/>')
            body.append(text(lx + 14, y + 94, name, 13, FG) + text(lx + 14 + width(name + " ", 13), y + 94, f"{v / total:.1%}", 13, MUTED))
            lx += 14 + width(label, 13) + 32
        y += 124

    # Source line.
    body.append(hline(x0, x0 + w, y))
    source = f"Source: github.com/{data['login']} · on GitHub since {data['since'][:4]} · refreshed daily by a workflow in this repo"
    body.append(ledger(left, y + 27, source, 11, MUTED))

    label = (f"GitHub telemetry for {data['login']}: {a['total']} contributions in the last year over {a['active']} active days, "
             f"current streak {a['current']} days, longest streak {a['longest']} days.")
    return document(FULL_W, h, label, body, css)
