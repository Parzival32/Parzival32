#!/usr/bin/env python3
"""
Builds every image the profile README shows, into assets/.

  pip install -r scripts/requirements.txt
  python3 scripts/build.py              fetch fresh GitHub data, then build everything
  python3 scripts/build.py --offline    build from the last fetch in data/github.json

The workflow in .github/workflows/telemetry.yml runs this every day and commits what changed, so
the telemetry, the "updated" date and the degree progress stay current.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import hero  # noqa: E402
import sections  # noqa: E402
import telemetry  # noqa: E402
from svgkit import ASSETS, ROOT  # noqa: E402

DATA = ROOT / "data" / "github.json"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--offline", action="store_true", help="use data/github.json instead of fetching")
    args = parser.parse_args()

    if args.offline:
        data = json.loads(DATA.read_text())
    else:
        data = telemetry.fetch()
        DATA.parent.mkdir(exist_ok=True)
        DATA.write_text(json.dumps(data, indent=1) + "\n")

    today = date.fromisoformat(data["fetched_at"][:10])
    outputs = {
        "hero.svg": hero.build(),
        "btn-website.svg": sections.button("teov.dev", primary=True, arrow="up-right"),
        "btn-contact.svg": sections.button("Contact", primary=False, arrow="right"),
        "about.svg": sections.about(today),
        "projects.svg": sections.projects_bar(),
        "telemetry.svg": telemetry.render(data),
        "stack.svg": sections.stack(),
    }
    for i, project in enumerate(sections.PROJECTS):
        outputs[f"card-{project['slug']}.svg"] = sections.card(project, wide=i == 0)

    ASSETS.mkdir(exist_ok=True)
    for name, svg in outputs.items():
        (ASSETS / name).write_text(svg, encoding="utf-8")
        print(f"assets/{name:<26} {len(svg.encode()) / 1024:5.1f} KB")


if __name__ == "__main__":
    main()
