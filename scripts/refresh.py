import argparse
from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from html import escape
import json
from pathlib import Path
import tempfile
from urllib.parse import urlsplit

import archive_page
import artwork
import profile_data

ROOT = Path(__file__).resolve().parent.parent
ONE_DAY = timedelta(days=1)


def safe_url(value):
    url = urlsplit(value)
    if url.scheme != "https" or not url.hostname or url.username or url.password:
        raise ValueError(f"Expected a public HTTPS URL: {value}")
    return escape(value, quote=True)


def ago_months(day, months):
    year, month = divmod(day.year * 12 + day.month - 1 - months, 12)
    month += 1
    return date(year, month, min(day.day, monthrange(year, month)[1]))


def streaks(counts, today):
    longest = run = 0
    previous = None
    for active in sorted(day for day, total in counts.items() if day <= today and total):
        run = run + 1 if previous and active - previous == ONE_DAY else 1
        longest = max(run, longest)
        previous = active
    if previous in (today, today - ONE_DAY):
        return run, longest, previous - ONE_DAY * (run - 1)
    return 0, longest, None


def total_between(counts, start, end):
    return sum(total for day, total in counts.items() if start <= day <= end)


class Profile:
    def __init__(self):
        self.parts = []
        self.files = {}

    def picture(self, key, description, draw, *, mobile=False, width="100%", url=""):
        base = "assets/profile/" + key
        for theme, palette in artwork.PALETTES.items():
            self.files[f"{base}-{theme}.svg"] = draw(palette, False)
            if mobile:
                self.files[f"{base}-phone-{theme}.svg"] = draw(palette, True)
        sources = []
        if mobile:
            sources.extend([
                f'<source media="(max-width: 600px) and (prefers-color-scheme: dark)" '
                f'srcset="{base}-phone-dark.svg">',
                f'<source media="(max-width: 600px)" srcset="{base}-phone-light.svg">',
            ])
        sources.append(f'<source media="(prefers-color-scheme: dark)" srcset="{base}-dark.svg">')
        img = (f'<img src="{base}-light.svg" alt="{escape(description, quote=True)}" '
               f'width="{width}">')
        markup = "<picture>" + "".join(sources) + img + "</picture>"
        return f'<a href="{safe_url(url)}">{markup}</a>' if url else markup

    def row(self, cards):
        self.parts.append('<p align="center">\n' + "\n".join(cards) + "\n</p>")

    def write(self, output):
        output.mkdir(parents=True, exist_ok=True)
        self.files["README.md"] = "\n\n".join(self.parts) + "\n"
        with tempfile.TemporaryDirectory(prefix=".profile-", dir=output) as scratch:
            staged = Path(scratch)
            for name, content in self.files.items():
                path = staged / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
            # Publish the references after the assets they use.
            for name in self.files:
                destination = output / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                (staged / name).replace(destination)
        for asset in (output / "assets/profile").glob("*.svg"):
            if asset.relative_to(output).as_posix() not in self.files:
                asset.unlink()


def activity_cards(data, today):
    counts = data["counts"]
    year_start = ago_months(today, 12) + ONE_DAY
    current, longest, since = streaks(counts, today)
    period = total_between(counts, year_start, today)
    edges = [ago_months(today, offset) + ONE_DAY for offset in range(12, -1, -1)]
    monthly = [total_between(counts, first, last - ONE_DAY)
               for first, last in zip(edges, edges[1:])]
    recent = [bool(counts.get(today - ONE_DAY * offset)) for offset in range(6, -1, -1)]
    def days(count):
        return f"{count:,} day" + ("s" if count != 1 else "")

    return [
        ("year", "Contributions", f"{period:,}", "Last 12 months", monthly),
        ("current", "Current streak", days(current),
         f"Since {since:%b %d, %Y}" if since else "No active streak", recent),
        ("record", "Longest streak", days(longest), "Personal best", ()),
        ("history", "Lifetime contributions", f"{sum(counts.values()):,}",
         f"Since {data['joined']}", (data["joined"], today.year)),
        ("repos", "Public repositories", f"{data['repos']:,}", "Repositories on GitHub", ()),
        ("stars", "Stars earned", f"{data['stars']:,}", "On public repositories", (data["stars"],)),
    ]


def contribution_history(profile, config, data, today):
    counts = data["counts"]
    profile.parts.append("## Contribution history")
    years = []
    for year in range(today.year, today.year - 10, -1):
        start, end = date(year, 1, 1), date(year, 12, 31)
        total = total_between(counts, start, end)
        chart = profile.picture(
            f"history-{year}", f"{year}: {total:,} contributions",
            lambda p, m: artwork.calendar(p, False, str(year), start, end, counts, today),
            width="630")
        # GitHub shrinks percentage-capped images inside tables. A nonbreaking
        # spacer sets the cell's intrinsic width without relying on stripped CSS.
        spacer = "&#160;" * 130
        years.append(f'<td width="640">{chart}<div aria-hidden="true">{spacer}</div></td>')
    profile.parts.append("<table><tbody><tr>\n" + "\n".join(years) + "\n</tr></tbody></table>")
    login = config["username"]
    archive = f"https://{login.lower()}.github.io/{login}/"
    periods = [("Full year", "")] + [(f"Q{i}", f"?period=q{i}") for i in range(1, 5)]
    profile.parts.append(" · ".join(f"[{label}]({archive}{query})" for label, query in periods))


def recent_activity(counts, today):
    dates = [today - ONE_DAY * index for index in range(29, -1, -1)]
    return dates, [counts.get(day, 0) for day in dates]


def projects(profile, cards, metrics, login):
    profile.parts.append("## Selected work")
    images, links = [], []
    for i, card in enumerate(cards[:4]):
        title, url = card["title"], card["url"]
        description = card.get("description", "")
        stats = metrics.get(card.get("repo", "").lower())
        badge = ""
        full = ""
        if stats:
            badge = f"{stats['stars']:,} STARS  /  {stats['downloads']:,} DOWNLOADS"
            if stats["tag"]:
                badge = artwork.wrapped(stats["tag"], 11, 1)[0] + "  /  " + badge
            full = f"{stats['tag']} · {stats['stars']:,} stars · {stats['downloads']:,} downloads"
        alt = " · ".join(item for item in (title, description, full) if item)
        images.append(profile.picture(f"project-{i + 1}", alt, lambda p, m: artwork.project(
            p, title, description, badge), width="360", url=url))
        for link in card.get("links", []):
            links.append(f'<a href="{safe_url(link["url"])}">{escape(title)} on '
                         f'{escape(link["label"])}</a>')
    if images:
        profile.row(images)
    links.append(f'<a href="https://github.com/{escape(login)}?tab=repositories">All repositories</a>')
    profile.parts.append('<p align="center">' + " · ".join(links) + "</p>")


def render(config, data, today, demo=False):
    profile = Profile()
    if demo:
        profile.parts.append("> Design preview. Activity, projects, and videos use sample data.")
    login, name = config["username"], config["name"]
    github = f"https://github.com/{login}"
    website = config["website"]
    title = f"{name}, @{login} · Engineering Log"
    if data:
        cards = activity_cards(data, today)
        dates, values = recent_activity(data["counts"], today)
        summary = " ".join(f"{label}: {value}. {detail}."
                           for _, label, value, detail, _ in cards)
        alt = f"{title}. GitHub activity: {sum(values):,} contributions in 30 days. {summary}"
        profile.parts.append(profile.picture(
            "engineering-log", alt,
            lambda p, m: artwork.engineering_log(p, m, name, login, dates, values, cards),
            mobile=True, url=website))
    else:
        profile.parts.append(profile.picture("banner", title,
                                             lambda p, m: artwork.banner(p, m, name, login),
                                             mobile=True, url=website))
    links = [{"label": "GitHub", "url": github}, *config["links"]]
    if website:
        links.append({"label": "Website", "url": website})
    channel = config["youtube_channel_id"]
    if channel and not any(link["label"].lower() == "youtube" for link in links):
        links.append({"label": "YouTube", "url": f"https://www.youtube.com/channel/{channel}"})
    if data:
        contribution_history(profile, config, data, today)
    else:
        profile.parts.append(f"[View GitHub activity]({github}#contribution-graph)")
    fields = [
        ("", config["bio"] or (data or {}).get("bio", "")),
        ("LOCATION", config["location"] or (data or {}).get("location", "")),
        ("CURRENT FOCUS", config["current_focus"]),
    ]
    fields = [(label, value) for label, value in fields if value]
    if fields:
        profile.parts.append("## About")
        profile.parts.append(profile.picture(
            "about", ". ".join([name] + [f"{label}: {value}" if label else value
                                       for label, value in fields]),
            lambda p, m: artwork.about(p, m, name, fields), mobile=True))
    badges = [profile.picture(f"link-{i+1}", link["label"],
                                lambda p, m: artwork.badge(p, link["label"]),
                                width=str(max(92, 43 + len(link["label"]) * 8)), url=link["url"])
              for i, link in enumerate(links)]
    profile.parts.append("<p>" + " ".join(badges) + "</p>")
    projects(profile, (data or {}).get("projects", config["projects"]),
             (data or {}).get("metrics", {}), login)
    if data and data["videos"]:
        profile.parts.append("## Latest videos")
        profile.row([profile.picture(f"video-{i+1}", f"Watch {video['title']} on YouTube",
                                    lambda p, m: artwork.video(p, video["title"], video["thumbnail"]),
                                    width="237", url=video["url"])
                     for i, video in enumerate(data["videos"])])
    if data and not demo:
        profile.parts.append('<p align="center"><sub>Activity and cards refresh nightly.</sub></p>')
    return profile


def main():
    parser = argparse.ArgumentParser(description="Render the academy-style GitHub profile.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--demo", action="store_true", help="Use clearly labeled sample data.")
    mode.add_argument("--bootstrap", action="store_true", help="Render profile before the first run.")
    parser.add_argument("--output", type=Path, default=ROOT)
    parser.add_argument("--pages-output", type=Path, help="Generate the interactive activity archive.")
    args = parser.parse_args()
    if args.demo and args.output.resolve() == ROOT:
        parser.error("--demo requires a separate --output directory")
    config = json.loads((ROOT / "profile.json").read_text(encoding="utf-8"))
    today = datetime.now(timezone.utc).date()
    if args.demo:
        data = profile_data.demo(today)
        config["current_focus"] = "Developing the next release of the navigation toolkit."
        config["links"] = [{"label": label, "url": url} for label, url in (
            ("YouTube", "https://www.youtube.com"), ("LinkedIn", "https://www.linkedin.com"),
            ("X", "https://x.com"))]
    else:
        data = None if args.bootstrap else profile_data.fetch(config, today)
    if data and args.pages_output:
        dates, values = recent_activity(data["counts"], today)
        archive_page.build(args.pages_output, config, data["counts"], today, dates, values)
    render(config, data, today, demo=args.demo).write(args.output)


if __name__ == "__main__":
    main()
