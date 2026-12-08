from datetime import date, timedelta
from html import escape
import json
from pathlib import Path

import artwork

TEMPLATE = Path(__file__).with_name("archive.html")
PERIODS = {"full": (1, 12), "q1": (1, 3), "q2": (4, 6), "q3": (7, 9), "q4": (10, 12)}


def limits(year, period):
    first, last = PERIODS[period]
    end = date(year, 12, 31) if last == 12 else date(year, last + 1, 1) - timedelta(days=1)
    return date(year, first, 1), end


def build(path, config, counts, today, dates, values):
    charts = path / "charts"
    charts.mkdir(parents=True, exist_ok=True)
    cards = []
    for year in range(today.year, today.year - 10, -1):
        totals = {}
        for period in PERIODS:
            start, end = limits(year, period)
            title = str(year) if period == "full" else f"{year} · {period.upper()}"
            totals[period] = sum(n for day, n in counts.items() if start <= day <= end)
            for color, palette in artwork.PALETTES.items():
                image = artwork.calendar(palette, False, title, start, end, counts, today)
                (charts / f"{year}-{period}-{color}.svg").write_text(image, encoding="utf-8")
        metadata = escape(json.dumps(totals), quote=True)
        cards.append(
            f'      <li data-year="{year}" data-totals="{metadata}"><picture>'
            f'<source media="(prefers-color-scheme: dark)" srcset="charts/{year}-full-dark.svg">'
            f'<img src="charts/{year}-full-light.svg" loading="lazy" width="1200" height="227" '
            f'alt="{year}, {totals["full"]:,} contributions"></picture></li>'
        )
    for color, palette in artwork.PALETTES.items():
        for mobile in (False, True):
            suffix = f"phone-{color}" if mobile else color
            (charts / f"trend-{suffix}.svg").write_text(
                artwork.trend(palette, mobile, values, dates), encoding="utf-8")
    html = TEMPLATE.read_text(encoding="utf-8")
    for label, value in {
        "NAME": escape(config["name"]), "LOGIN": escape(config["username"], quote=True),
        "RECENT": f"{sum(values):,}", "YEAR_RANGE": f"{today.year - 9}–{today.year}",
        "YEAR_CARDS": "\n".join(cards),
    }.items():
        html = html.replace(f"__{label}__", value)
    (path / "index.html").write_text(html, encoding="utf-8")
