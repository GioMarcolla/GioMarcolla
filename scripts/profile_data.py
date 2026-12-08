import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import json
import os
import re
from urllib.error import URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree

API = "https://api.github.com"
ONE_DAY = timedelta(days=1)


def request(url, token="", payload=None, limit=8_000_000):
    headers = {"User-Agent": "academy-profile-readme"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if payload is not None:
        headers["Content-Type"] = "application/json"
    with urlopen(Request(url, data=payload, headers=headers), timeout=30) as response:
        content = response.read(limit + 1)
    if len(content) > limit:
        raise ValueError(f"Response exceeded size limit: {url}")
    return content


def api(path, token):
    return json.loads(request(API + path, token))


def pages(path, token):
    for page in range(1, 1001):
        separator = "&" if "?" in path else "?"
        items = api(f"{path}{separator}per_page=100&page={page}", token)
        yield from items
        if len(items) < 100:
            return
    raise ValueError(f"Pagination limit exceeded: {path}")


def graphql(query, variables, token):
    payload = json.dumps({"query": query, "variables": variables}).encode()
    result = json.loads(request(API + "/graphql", token, payload))
    if result.get("errors"):
        message = result["errors"][0]["message"]
        raise ValueError(f"GitHub GraphQL: {message}. Check the profile login and PROFILE_TOKEN.")
    return result["data"]["user"]


def contribution_days(login, today, token):
    user = graphql(
        "query($login:String!) { user(login:$login) { createdAt "
        "contributionsCollection { contributionYears } } }",
        {"login": login}, token,
    )
    if user is None:
        raise ValueError(f"GitHub account unavailable: {login}")
    joined = date.fromisoformat(user["createdAt"][:10])
    years = set(user["contributionsCollection"]["contributionYears"])
    # Include quiet years and the previous year for rolling windows.
    years.update(range(min(joined.year, today.year - 1), today.year + 1))
    ordered = sorted(years, reverse=True)
    counts = {}
    for offset in range(0, len(ordered), 6):
        aliases = []
        for year in ordered[offset:offset + 6]:
            end = min(date(year, 12, 31), today)
            aliases.append(
                f'y{year}: contributionsCollection(from:"{year}-01-01T00:00:00Z", '
                f'to:"{end}T23:59:59Z") '
                '{ contributionCalendar { weeks { contributionDays { date contributionCount } } } }'
            )
        user = graphql("query($login:String!) { user(login:$login) { "
                       + " ".join(aliases) + " } }", {"login": login}, token)
        for alias, collection in user.items():
            for week in collection["contributionCalendar"]["weeks"]:
                for item in week["contributionDays"]:
                    day = date.fromisoformat(item["date"])
                    if day.year == int(alias[1:]) and day <= today:
                        counts[day] = item["contributionCount"]
    return joined.year, counts


def releases(repo, token):
    items = pages("/repos/" + quote(repo["full_name"], safe="/") + "/releases", token)
    downloads = 0
    tag = ""
    for release in items:
        if release["draft"]:
            continue
        tag = tag or release["tag_name"]
        downloads += sum(item["download_count"] for item in release["assets"])
    return {"tag": tag, "downloads": downloads, "stars": repo["stargazers_count"]}


def videos(channel):
    if not channel:
        return []
    if not re.fullmatch(r"UC[A-Za-z0-9_-]{22}", channel):
        raise ValueError("youtube_channel_id must be a YouTube channel ID beginning with UC.")
    url = "https://www.youtube.com/xml/feeds/videos.xml?" + urlencode({"channel_id": channel})
    feed = ElementTree.fromstring(request(url))
    namespaces = {"atom": "http://www.w3.org/2005/Atom",
                  "yt": "http://www.youtube.com/xml/schemas/2015"}
    items = []
    for entry in sorted(feed.findall("atom:entry", namespaces),
                        key=lambda node: node.findtext("atom:published", "", namespaces),
                        reverse=True)[:3]:
        identifier = entry.findtext("yt:videoId", "", namespaces)
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", identifier):
            continue
        thumbnail = ""
        try:
            raw = request(f"https://i.ytimg.com/vi/{identifier}/mqdefault.jpg", limit=200_000)
            if raw.startswith(b"\xff\xd8\xff"):
                thumbnail = base64.b64encode(raw).decode("ascii")
        except (URLError, TimeoutError, ValueError):
            pass
        items.append({"title": entry.findtext("atom:title", "YouTube video", namespaces),
                      "url": f"https://www.youtube.com/watch?v={identifier}",
                      "thumbnail": thumbnail})
    return items


def fetch(config, today):
    login = config["username"]
    gh_token = os.environ.get("GH_TOKEN", "")
    profile_token = os.environ.get("PROFILE_TOKEN") or gh_token
    if not profile_token:
        raise ValueError("Set GH_TOKEN or PROFILE_TOKEN to retrieve GitHub contribution data.")
    user = api("/users/" + quote(login, safe=""), gh_token)
    owned = list(pages(f"/users/{quote(login, safe='')}/repos?type=owner", gh_token))
    repos = [repo for repo in owned if not repo["fork"] and not repo["private"]]
    all_repos = {repo["full_name"].lower(): repo for repo in repos}
    for card in config["projects"]:
        slug = card.get("repo", "").lower()
        if slug and slug not in all_repos:
            repo = api("/repos/" + quote(slug, safe="/"), gh_token)
            if not repo["private"]:
                all_repos[slug] = repo
    with ThreadPoolExecutor(max_workers=5) as pool:
        history = pool.submit(contribution_days, login, today, profile_token)
        uploads = pool.submit(videos, config["youtube_channel_id"])
        metrics = dict(zip(all_repos, pool.map(lambda repo: releases(repo, gh_token),
                                               all_repos.values())))
        joined, counts = history.result()
        recent = uploads.result()
    featured = config["projects"] or [
        {"title": repo["name"], "url": repo["html_url"], "repo": repo["full_name"],
         "description": repo["description"] or repo["language"] or "Public GitHub repository"}
        for repo in sorted(repos, key=lambda item: (item["stargazers_count"], item["pushed_at"] or ""),
                           reverse=True)
        if repo["name"].lower() != login.lower() and not repo["archived"]
    ][:4]
    return {
        "joined": joined, "counts": counts, "videos": recent, "projects": featured,
        "metrics": metrics, "repos": user["public_repos"],
        "stars": sum(repo["stargazers_count"] for repo in repos),
        "downloads": sum(metrics[repo["full_name"].lower()]["downloads"] for repo in repos),
        "bio": user.get("bio") or "", "location": user.get("location") or "",
    }


def demo(today):
    start = today - timedelta(days=850)
    counts = {start + timedelta(days=index): (index * index + index // 11) % 18
              for index in range(851) if index % 7 not in (1, 5) or index > 839}
    projects = [
        {"title": name, "description": description, "url": "https://github.com",
         "repo": f"sample/{name.lower()}"}
        for name, description in [
            ("Waypoint", "An offline navigation toolkit for trail planning."),
            ("Monograph", "A clean publication workflow for technical notes."),
            ("Relay", "Local message queues for development and testing."),
            ("Atlas", "An interactive catalog of open mapping data."),
        ]
    ]
    return {
        "joined": start.year, "counts": counts, "projects": projects, "repos": 12,
        "stars": 134, "downloads": 936, "bio": "Sample biography for the design preview.",
        "location": "", "metrics": {card["repo"]: {"tag": "v1.2", "stars": 22, "downloads": 107}
                                    for card in projects},
        "videos": [{"title": title, "url": "https://youtube.com", "thumbnail": ""}
                   for title in ("Designing a navigation toolkit", "A small build log",
                                 "What changed in the latest release")],
    }
