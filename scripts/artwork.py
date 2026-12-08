import base64
from datetime import timedelta
from functools import lru_cache
from html import escape
import re
from pathlib import Path
from textwrap import wrap

PALETTES = {
    "light": dict(bg="#eee8dc", panel="#f8f3e9", ink="#15202e", soft="#554f56",
                  line="#c2ae94", gold="#825a32", ruby="#6f2038", ice="#e6d9cc",
                  cells=("#e9dfd1", "#d4ba96", "#aa785d", "#8b4659", "#671e35")),
    "dark": dict(bg="#0b111d", panel="#121d2a", ink="#fff2dc", soft="#c5bdc4",
                 line="#574a42", gold="#dab981", ruby="#d59baa", ice="#262735",
                 navy="#141f30", cells=("#242633", "#694356", "#a05b68", "#cc8d83", "#efbf83")),
}
ONE_DAY = timedelta(days=1)


def rect(x, y, w, h, fill, stroke="none", radius=0):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
            f'fill="{fill}" stroke="{stroke}" rx="{radius}"/>')


def line(x, y, x2, y2, color, weight=1):
    return (f'<path d="M{x} {y}L{x2} {y2}" fill="none" stroke="{color}" '
            f'stroke-width="{weight}"/>')


def text(x, y, value, size, color, *, style="sans", anchor="start", weight=400):
    fonts = {"sans": "Arial, Helvetica, sans-serif",
             "display": "Helvetica Neue, Arial, sans-serif", "serif": "Georgia, serif",
             "mono": "Menlo, Consolas, monospace"}
    spacing = 2 if style == "mono" else 0
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-family="{fonts[style]}" font-weight="{weight}" text-anchor="{anchor}" '
            f'letter-spacing="{spacing}">{escape(str(value))}</text>')


def svg(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}">{"".join(body)}</svg>\n')


def surface(w, h, p):
    if "navy" not in p:
        return [rect(1, 1, w - 2, h - 2, p["panel"], p["line"], 2)]
    # Composite a low-amplitude, blue-weighted Perlin texture into the navy ramp.
    return [
        '<defs><linearGradient id="navy" x2="1" y2="1">'
        f'<stop stop-color="{p["bg"]}"/><stop offset="1" stop-color="{p["navy"]}"/>'
        '</linearGradient><filter id="navy-grain" color-interpolation-filters="sRGB" '
        'x="0%" y="0%" width="100%" height="100%">'
        '<feTurbulence type="fractalNoise" baseFrequency=".46" numOctaves="3" seed="41" '
        'stitchTiles="stitch" result="grain"/>'
        '<feColorMatrix in="grain" type="matrix" '
        'values=".73 .04 .04 0 0  .10 .82 .07 0 0  .15 .14 .94 0 0  0 0 0 0 .019" '
        '/>'
        '</filter></defs>',
        rect(1, 1, w - 2, h - 2, "url(#navy)", radius=2),
        # Keep the noise overlay within the rounded plaque.
        f'<defs><clipPath id="navy-edge">{rect(1, 1, w - 2, h - 2, "white", radius=2)}'
        '</clipPath></defs>',
        f'<g clip-path="url(#navy-edge)"><rect x="1" y="1" width="{w-2}" height="{h-2}" '
        'fill="transparent" filter="url(#navy-grain)"/></g>',
        rect(1, 1, w - 2, h - 2, "none", p["line"], 2),
    ]


def panel(w, h, p):
    return [*surface(w, h, p),
            line(1, 1, w - 15, 1, p["gold"], 1.5),
            f'<path d="M{w-15} 1h14v14z" fill="{p["ruby"]}" opacity=".67"/>']


def layer(drawing, key, x=0, y=0, scale=1):
    drawing = drawing.split(">", 1)[1].rsplit("</svg>", 1)[0]
    drawing = re.sub(r'id="([^"]+)"|url\(#([^)]+)\)',
                     lambda match: (f'id="{key}-{match[1]}"' if match[1] else
                                    f'url(#{key}-{match[2]})'), drawing)
    return f'<g transform="translate({x} {y}) scale({scale})">{drawing}</g>'


@lru_cache(maxsize=1)
def nameplate_inlay():
    material = Path(__file__).with_name("nameplate-inlay.jpg")
    return base64.b64encode(material.read_bytes()).decode("ascii")


def banner(_palette, mobile, name, username):
    w, h = (700, 258) if mobile else (1200, 332)
    left = 32 if mobile else 62
    inset = 514 if mobile else 877
    divide = inset - 23
    title_size = min(48 if mobile else 81, int((divide - left) / max(len(name), 1) / .57))
    art = [
        '<defs><linearGradient id="enamel" x2="1" y2="1">'
        '<stop stop-color="#0b1423"/><stop offset=".63" stop-color="#111e2d"/>'
        '<stop offset="1" stop-color="#1c2531"/></linearGradient>'
        '<linearGradient id="rail"><stop stop-color="#8f683b"/>'
        '<stop offset=".22" stop-color="#e0bb81"/><stop offset=".65" stop-color="#b7894f"/>'
        '<stop offset="1" stop-color="#f1d9a4"/></linearGradient>'
        f'<clipPath id="inlay"><path d="M{inset} 8H{w-6}V{h-8}H{divide}V32Z"/></clipPath>'
        '</defs>',
        rect(0, 0, w, h, "url(#enamel)"),
        f'<image href="data:image/jpeg;base64,{nameplate_inlay()}" x="{divide}" y="8" '
        f'width="{w-divide}" height="{h-16}" preserveAspectRatio="xMidYMid slice" '
        'clip-path="url(#inlay)"/>',
        # One ruled register, plus the seam that mounts the stone insert.
        rect(0, 25, inset - 53, 2 if mobile else 3, "url(#rail)"),
        '<path d="' + "".join(f"M{x} 28l3 -3" for x in range(1, inset - 57, 4))
        + '" stroke="#49311f" stroke-width=".45" opacity=".55"/>',
        f'<path d="M{inset} 8L{divide} 32V{h-8}" fill="none" stroke="url(#rail)" '
        'stroke-width="1.5"/>',
        f'<path d="M{divide-2} 33V{h-8}" fill="none" stroke="#000" opacity=".52"/>',
        text(left-2, 116 if mobile else 151, name, title_size, "#fff0d7", style="display", weight=600),
        text(left, 155 if mobile else 202, "Engineering log", 24 if mobile else 30,
             "#dcc7ac", style="display"),
        line(left, h-47, left+23, h-47, "#b7808e", 2),
        text(left+31, h-42, f"@{username}", 15 if mobile else 17, "#d8c5b7"),
    ]
    return svg(w, h, art)


def badge(p, label):
    w = max(92, 43 + len(label) * 8)
    return svg(w, 36, [*surface(w, 36, p),
                      rect(1, 1, 4, 34, p["gold"], radius=2),
                      text(15, 23, label, 14, p["ink"]),
                      text(w - 12, 23, "↗", 13, p["gold"], anchor="end")])


def activity_card(p, kind, label, value, detail, series):
    w, h = 380, 183
    accent = p["ruby"] if kind in ("current", "history") else p["gold"]
    art = [
        rect(19, 21, 14, 2, accent),
        text(19, 49, label, 16, p["ink"]),
        text(17, 113, value, 55 if len(value) < 6 else 43, p["ink"], style="display", weight=600),
        line(19, 135, w - 19, 135, p["line"]),
        text(19, 160, detail, 14, p["soft"]),
    ]
    if kind == "year":
        peak = max(max(series), 1)
        for index, total in enumerate(series):
            height = round(46 * total / peak, 1)
            x = 226 + index * 11
            art.append(rect(x, 116 - max(height, 2), 7, max(height, 2),
                            accent if index == len(series) - 1 else p["line"], radius=2))
        art.append(line(226, 119, 355, 119, p["line"]))
    elif kind == "current":
        for index, active in enumerate(series):
            x = 227 + index * 19
            art.append(rect(x, 88, 14, 24, accent if active else p["ice"],
                            accent if active else p["line"], radius=4))
        art.append(text(290, 78, "LAST 7 DAYS", 10, p["soft"], style="mono", anchor="middle"))
    elif kind == "record":
        art += [
            f'<path d="M267 89 L254 119 L268 115 L276 126 L287 103 M295 98 L311 124 '
            f'L319 112 L332 116 L315 87" fill="{p["ruby"]}" opacity=".8"/>',
            f'<circle cx="291" cy="83" r="28" fill="{p["ice"]}" stroke="{accent}" stroke-width="2"/>',
            f'<path d="M291 65l4 12 13 0-10 8 4 12-11-7-11 7 4-12-10-8 13 0z" fill="{accent}"/>',
        ]
    elif kind == "history":
        earliest, latest = series
        art.append(line(232, 96, 350, 96, p["line"], 2))
        for index in range(5):
            x = 232 + index * 29.5
            art.append(f'<circle cx="{x}" cy="96" r="{5 if index in (0, 4) else 3}" '
                       f'fill="{accent if index in (0, 4) else p["line"]}"/>')
        art += [text(232, 119, earliest, 11, p["soft"], anchor="middle"),
                text(350, 119, latest, 11, p["soft"], anchor="middle")]
    elif kind == "repos":
        for index, offset in enumerate((26, 13, 0)):
            x, y = 244 + offset, 70 + offset // 2
            art += [rect(x, y, 79, 38, p["ice"] if index < 2 else p["bg"],
                         p["line"] if index < 2 else accent, radius=5),
                    line(x + 13, y + 15, x + 31, y + 15, accent if index == 2 else p["line"], 2),
                    line(x + 13, y + 24, x + 59, y + 24, p["line"])]
    else:
        art += [
            f'<path d="M291 58l9 20 22 2-16 15 5 22-20-12-20 12 5-22-16-15 22-2z" '
            f'fill="{accent if series[0] else p["ice"]}" stroke="{accent}" stroke-width="2"/>',
            line(247, 98, 247, 109, accent),
            line(242, 103.5, 252, 103.5, accent),
            line(329, 66, 329, 79, accent),
            line(323, 72.5, 335, 72.5, accent),
        ]
    return svg(w, h, art)


def engineering_log(p, mobile, name, login, dates, values, cards):
    w, header_height = (700, 258) if mobile else (1200, 332)
    columns = 2 if mobile else 3
    chart_w, chart_h = (520, 181) if mobile else (1200, 219)
    pad = 20 if mobile else 37
    bay_w = (w - 2 * pad) / columns
    chart_scale = (w - 2 * pad) / chart_w
    card_scale = bay_w / 380
    row_h = 183 * card_scale
    chart_y = header_height + 17
    stats_y = chart_y + chart_h * chart_scale + 18
    h = round(stats_y + len(cards) // columns * row_h + 17)
    enamel = PALETTES["dark"]
    # The nameplate and data bays share a continuous enamel base and perimeter.
    # Warm labels and a fine gold divider carry across the join.
    art = surface(w, h, enamel)
    art.append(layer(banner(p, mobile, name, login), "nameplate"))
    art.append(line(pad, header_height + 1, w - pad, header_height + 1, enamel["gold"]))
    art.append(layer(trend(enamel, mobile, values, dates, integrated=True), "recent",
                     pad, chart_y, chart_scale))
    art.append(line(pad, stats_y, w - pad, stats_y, enamel["gold"]))
    for n in range(1, columns):
        x = round(pad + bay_w * n, 2)
        art.append(line(x, stats_y, x, h - 17, enamel["line"]))
    for n in range(1, len(cards) // columns):
        y = round(stats_y + n * row_h, 2)
        art.append(line(pad, y, w - pad, y, enamel["line"]))
    for i, card in enumerate(cards):
        x = round(pad + i % columns * bay_w, 2)
        y = round(stats_y + i // columns * row_h, 2)
        art.append(layer(activity_card(enamel, *card), f"metric-{i}", x, y, card_scale))
    art.append(line(w - 1, header_height, w - 1, h - 1, enamel["gold"]))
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
                    18 if mobile else 24, p["ink"], style="display", weight=600))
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


def trend(p, mobile, values, dates, *, integrated=False):
    w, h = (520, 181) if mobile else (1200, 219)
    left, right, top, bottom = 49, w - 25, 57, h - 35
    top_value = max(max(values), 1)
    points = [(left + i * (right - left) / 29, bottom - value * (bottom - top) / top_value)
              for i, value in enumerate(values)]
    point_string = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    art = [] if integrated else panel(w, h, p)
    art.append(text(19, 32, "30-day activity", 22 if mobile else 25, p["ink"], style="display", weight=600))
    art.append(text(w-22, 31, f"{sum(values):,} contributions", 14 if mobile else 18,
                    p["ruby"], anchor="end"))
    for y, label in [(top, top_value), (bottom, 0)]:
        art += [line(left, y, right, y, p["line"]),
                text(left - 7, y + 4, label, 12, p["soft"], anchor="end")]
    art += [f'<polygon points="{left},{bottom} {point_string} {right},{bottom}" '
            f'fill="{p["ice"]}" opacity=".85"/>',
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
    size, width = (19, 44) if mobile else (21, 97)
    rows = [(label, wrapped(value, width, 3)) for label, value in fields]
    h = 87 + sum(len(lines) * 24 + 24 for _, lines in rows)
    art = panel(w, h, p)
    art += [text(22, 33, "ABOUT", 15, p["ruby"], style="mono"),
            text(22, 70, name, 32, p["ink"], style="display", weight=600)]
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
    art += [text(23, 43, wrapped(title, 36, 1)[0], 30, p["ink"], style="display", weight=600),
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
        art.append(text(19, 216 + i * 25, item, 23, p["ink"], style="display", weight=600))
    art.append(text(19, 267, "WATCH ON YOUTUBE", 12, p["ruby"], style="mono"))
    return svg(w, h, art)
