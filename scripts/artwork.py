from datetime import timedelta
from html import escape
from textwrap import wrap

PALETTES = {
    "light": dict(bg="#f8f5ef", panel="#ffffff", ink="#13243c", soft="#46546a",
                  line="#c9c3b8", gold="#967036", ruby="#68283b", ice="#dce7ed",
                  cells=("#e9e3d9", "#d4bd8c", "#ae824d", "#85505b", "#68283b")),
    "dark": dict(bg="#101c2e", panel="#182943", ink="#faf3e7", soft="#bac9da",
                 line="#41526b", gold="#d6b77a", ruby="#c78093", ice="#263b55",
                 cells=("#263650", "#614658", "#955364", "#c28173", "#e4bc78")),
}
ONE_DAY = timedelta(days=1)


def rect(x, y, w, h, fill, stroke="none", radius=0):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
            f'fill="{fill}" stroke="{stroke}" rx="{radius}"/>')


def line(x, y, x2, y2, color, weight=1):
    return (f'<path d="M{x} {y}L{x2} {y2}" fill="none" stroke="{color}" '
            f'stroke-width="{weight}"/>')


def text(x, y, value, size, color, *, style="sans", anchor="start"):
    fonts = {"sans": "Arial, Helvetica, sans-serif", "serif": "Georgia, serif",
             "mono": "Menlo, Consolas, monospace"}
    spacing = 2 if style == "mono" else 0
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-family="{fonts[style]}" text-anchor="{anchor}" '
            f'letter-spacing="{spacing}">{escape(str(value))}</text>')


def svg(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}">{"".join(body)}</svg>\n')


def panel(w, h, p):
    return [rect(1, 1, w - 2, h - 2, p["panel"], p["line"], 7),
            rect(1, 16, 4, h - 32, p["gold"])]


def banner(p, mobile, name, username):
    w, h = (640, 224) if mobile else (1200, 238)
    x = 38 if mobile else 58
    cx, cy, radius = (w - 112, 101, 62) if mobile else (w - 165, 109, 82)
    title_size = min(55 if mobile else 84, int((cx - radius - x - 25) / max(len(name), 1) / .64))
    art = [
        '<defs><linearGradient id="surface" x2="1" y2="1" gradientUnits="objectBoundingBox">'
        f'<stop stop-color="{p["bg"]}"/><stop offset="1" stop-color="{p["ice"]}"/>'
        '</linearGradient><linearGradient id="metal"><stop stop-color="#8d6434"/>'
        '<stop offset=".48" stop-color="#e6c992"/><stop offset="1" stop-color="#9d7746"/>'
        '</linearGradient></defs>',
        rect(1, 1, w - 2, h - 2, "url(#surface)", p["line"], 8),
        rect(17, 14, w - 34, 3, "url(#metal)"),
        f'<path d="M {cx - radius - 35} 24 H {w - 25} V {h - 62} H {cx + 28} Z" '
        f'fill="{p["panel"]}" opacity=".55"/>',
        f'<path d="M {cx - radius - 4} 28 L {cx + 22} {h - 61} M {cx - radius + 14} 29 '
        f'L {cx + 36} {h - 61}" fill="none" stroke="{p["line"]}" opacity=".45"/>',
        f'<path d="M {x} 64 Q {w // 4} 41 {w // 3} 67 T {w // 2 + 20} 70" '
        f'fill="none" stroke="{p["line"]}" opacity=".26"/>',
        f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="{p["gold"]}"/>',
        f'<circle cx="{cx}" cy="{cy}" r="{radius - 12}" fill="none" stroke="{p["line"]}"/>',
        f'<ellipse cx="{cx}" cy="{cy}" rx="{radius - 8}" ry="{radius // 3}" '
        f'transform="rotate(-39 {cx} {cy})" fill="none" stroke="{p["gold"]}" stroke-width="2"/>',
        f'<path d="M {cx} {cy-28} l 6 22 22 6 -22 6 -6 22 -6 -22 -22 -6 22 -6 Z" '
        f'fill="{p["ink"]}"/>',
        f'<circle cx="{cx + radius // 2}" cy="{cy - radius // 2}" r="5" fill="{p["ruby"]}"/>',
        text(x, 58, "ENGINEERING LOG", 18, p["gold"], style="mono"),
        text(x - 2, 131, name, title_size, p["ink"], style="serif"),
        line(x, 151, cx - radius - 27, 151, p["gold"]),
        rect(1, h - 50, w - 2, 37, "#632a3c"),
        rect(1, h - 50, w - 2, 2, "url(#metal)"),
        text(x, h - 24, f"@{username}", 16 if mobile else 18, "#fff3e5", style="mono"),
    ]
    return svg(w, h, art)


def badge(p, label):
    w = max(92, 43 + len(label) * 8)
    return svg(w, 36, [rect(1, 1, w - 2, 34, p["panel"], p["line"], 4),
                      rect(1, 1, 4, 34, p["gold"], radius=2),
                      text(15, 23, label, 14, p["ink"]),
                      text(w - 12, 23, "↗", 13, p["gold"], anchor="end")])


def statistics(p, mobile, stats):
    cols, cell_width = (2, 214) if mobile else (4, 284)
    w, h = (460, 373) if mobile else (1200, 239)
    art = panel(w, h, p)
    art.append(text(22, 34, "GITHUB ACTIVITY", 18 if mobile else 20, p["ruby"], style="mono"))
    for i, (label, value, detail) in enumerate(stats):
        x, y = 22 + (i % cols) * cell_width, 58 + (i // cols) * 74
        art += [line(x, y, x + cell_width - 17, y, p["line"]),
                text(x, y + 30, value, 26 if mobile else 29, p["ink"], style="serif"),
                text(x, y + 49, label, 13 if mobile else 15, p["soft"])]
        if detail:
            art.append(text(x, y + 65, detail, 12, p["soft"]))
    return svg(w, h, art)


def calendar(p, mobile, title, start, end, counts, today):
    first = start - timedelta(days=(start.weekday() + 1) % 7)
    n = (end - first).days // 7 + 1
    w, h = ((520, 156) if mobile else (1200, 227))
    left, top = (38, 66) if mobile else (57, 90)
    step = min((w - left - 14) / n, 15 if mobile else 28)
    row = 9 if mobile else 16
    cell = min(step - 1.5, row - 2)
    total = sum(value for day, value in counts.items() if start <= day <= end)
    art = panel(w, h, p)
    art.append(text(20 if mobile else 25, 31 if mobile else 39, title,
                    18 if mobile else 24, p["ink"], style="serif"))
    art.append(text(w - 17, 30 if mobile else 39, f"{total:,}", 16 if mobile else 22,
                    p["ruby"], anchor="end"))
    for dow, label in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        art.append(text(left - 6, round(top + dow * row + cell - 1, 2), label,
                        8 if mobile else 12, p["soft"], anchor="end"))
    peak = max((value for day, value in counts.items() if start <= day <= end), default=0)
    last_label = -20
    for i in range((end - first).days + 1):
        day = first + timedelta(days=i)
        if day < start:
            continue
        x = round(left + (i // 7) * step, 2)
        y = top + (i % 7) * row
        if (day.day == 1 or day == start) and x - last_label >= (27 if mobile else 42):
            art.append(text(x, top - 8, day.strftime("%b"), 9 if mobile else 13, p["soft"]))
            last_label = x
        if day <= today:
            count = counts.get(day, 0)
            level = 0 if not count else min(4, 1 + (count * 4 - 1) // max(peak, 1))
            art.append(rect(x, y, round(cell, 2), round(cell, 2), p["cells"][level], radius=1.3))
    ly = h - 16
    art.append(text(w - 110, ly + 1, "Less", 9 if mobile else 12, p["soft"], anchor="end"))
    for i, shade in enumerate(p["cells"]):
        art.append(rect(w - 103 + i * 11, ly - 7, 8, 8, shade, radius=1))
    art.append(text(w - 18, ly + 1, "More", 9 if mobile else 12, p["soft"], anchor="end"))
    return svg(w, h, art)


def trend(p, mobile, values, dates):
    w, h = (520, 181) if mobile else (1200, 219)
    left, right, top, bottom = 49, w - 25, 57, h - 35
    top_value = max(max(values), 1)
    points = [(left + i * (right - left) / 29, bottom - value * (bottom - top) / top_value)
              for i, value in enumerate(values)]
    point_string = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    art = panel(w, h, p)
    art.append(text(22, 32, "30-day activity", 22 if mobile else 25, p["ink"], style="serif"))
    art.append(text(w-22, 31, f"{sum(values):,} contributions", 14 if mobile else 18,
                    p["ruby"], anchor="end"))
    for y, label in [(top, top_value), (bottom, 0)]:
        art += [line(left, y, right, y, p["line"]),
                text(left - 7, y + 4, label, 12, p["soft"], anchor="end")]
    art += [f'<polygon points="{left},{bottom} {point_string} {right},{bottom}" '
            f'fill="{p["ice"]}"/>',
            f'<polyline points="{point_string}" fill="none" stroke="{p["ruby"]}" '
            'stroke-width="2.5" stroke-linejoin="round"/>']
    for i in (0, 10, 20, 29):
        x, _ = points[i]
        art.append(text(x, h - 12, dates[i].strftime("%b %d"), 11 if mobile else 13,
                        p["soft"], anchor="end" if i == 29 else "middle"))
    return svg(w, h, art)


def wrapped(value, width, lines):
    return wrap(value, width, max_lines=lines, placeholder="…")


def about(p, mobile, name, fields):
    w = 520 if mobile else 1200
    size, width = (16, 51) if mobile else (19, 105)
    rows = [(label, wrapped(value, width, 3)) for label, value in fields]
    h = 87 + sum(len(lines) * 24 + 24 for _, lines in rows)
    art = panel(w, h, p)
    art += [text(22, 33, "ABOUT", 15, p["ruby"], style="mono"),
            text(22, 70, name, 31, p["ink"], style="serif")]
    y = 98
    for label, lines in rows:
        if label:
            art.append(text(22, y, label, 12, p["gold"], style="mono"))
            y += 20
        for item in lines:
            art.append(text(22, y, item, size, p["soft"]))
            y += 24
        y += 4
    return svg(w, h, art)


def project(p, title, description, metadata):
    w, h = 630, 178
    art = panel(w, h, p)
    art += [text(23, 43, wrapped(title, 36, 1)[0], 30, p["ink"], style="serif"),
            text(w - 22, 42, "↗", 23, p["gold"], anchor="end")]
    for i, item in enumerate(wrapped(description, 56, 2)):
        art.append(text(23, 79 + i * 23, item, 20, p["soft"]))
    art += [line(23, 127, w - 24, 127, p["line"]),
            text(23, 154, metadata or "VIEW PROJECT", 15, p["ruby"], style="mono")]
    return svg(w, h, art)


def video(p, title, thumbnail):
    w, h = 392, 279
    art = panel(w, h, p)
    art.append(rect(12, 12, 368, 170, p["ice"], radius=4))
    if thumbnail:
        art += ['<defs><clipPath id="thumb"><rect x="12" y="12" width="368" height="170" '
                'rx="4"/></clipPath></defs>',
                f'<image href="data:image/jpeg;base64,{thumbnail}" x="12" y="12" width="368" '
                'height="170" preserveAspectRatio="xMidYMid slice" clip-path="url(#thumb)"/>']
    art += ['<circle cx="196" cy="97" r="28" fill="#652b3d"/>',
            '<path d="M189 83l21 14-21 14z" fill="#fff4e6"/>']
    for i, item in enumerate(wrapped(title, 31, 2)):
        art.append(text(19, 216 + i * 25, item, 23, p["ink"], style="serif"))
    art.append(text(19, 267, "WATCH ON YOUTUBE", 12, p["ruby"], style="mono"))
    return svg(w, h, art)
