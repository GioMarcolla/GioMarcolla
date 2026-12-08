from datetime import timedelta
from html import escape
import re
from textwrap import wrap

PALETTES = {
    "light": dict(bg="#f8f5ef", panel="#ffffff", ink="#13243c", soft="#46546a",
                  line="#c9c3b8", gold="#967036", ruby="#68283b", ice="#dce7ed",
                  cells=("#e9e3d9", "#d4bd8c", "#ae824d", "#85505b", "#68283b")),
    "dark": dict(bg="#101c2e", panel="#182943", ink="#faf3e7", soft="#bac9da",
                 line="#41526b", gold="#d6b77a", ruby="#c78093", ice="#263b55",
                 navy="#1b2f4a", cells=("#263650", "#614658", "#955364", "#c28173", "#e4bc78")),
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


def surface(w, h, p, *, banner=False):
    if "navy" not in p:
        return [rect(1, 1, w - 2, h - 2, "url(#surface)" if banner else p["panel"],
                     p["line"], 8)]
    # Composite a low-amplitude, blue-weighted Perlin texture into the navy ramp.
    return [
        '<defs><linearGradient id="navy" x2="1" y2="1">'
        f'<stop stop-color="{p["bg"]}"/><stop offset="1" stop-color="{p["navy"]}"/>'
        '</linearGradient><filter id="navy-grain" color-interpolation-filters="sRGB" '
        'x="0%" y="0%" width="100%" height="100%">'
        '<feTurbulence type="fractalNoise" baseFrequency=".46" numOctaves="3" seed="41" '
        'stitchTiles="stitch" result="grain"/>'
        '<feColorMatrix in="grain" type="matrix" '
        'values=".73 .04 .04 0 0  .10 .82 .07 0 0  .15 .14 .94 0 0  0 0 0 0 .032" '
        '/>'
        '</filter></defs>',
        rect(1, 1, w - 2, h - 2, "url(#navy)", radius=8),
        # Keep the noise overlay within the rounded plaque.
        f'<defs><clipPath id="navy-edge">{rect(1, 1, w - 2, h - 2, "white", radius=8)}'
        '</clipPath></defs>',
        f'<g clip-path="url(#navy-edge)"><rect x="1" y="1" width="{w-2}" height="{h-2}" '
        'fill="transparent" filter="url(#navy-grain)"/></g>',
        rect(1, 1, w - 2, h - 2, "none", p["line"], 8),
    ]


def fabric():
    return ('<defs><linearGradient id="cloth">'
            '<stop stop-color="#391320"/><stop offset=".23" stop-color="#854359"/>'
            '<stop offset=".39" stop-color="#a95870"/><stop offset=".54" stop-color="#5d263d"/>'
            '<stop offset=".78" stop-color="#74334a"/><stop offset="1" stop-color="#431828"/>'
            '</linearGradient></defs>')


def panel(w, h, p):
    return [*surface(w, h, p), fabric(),
            f'<path d="M1 14 Q8 19 13 16 C8 49 15 83 7 {h-19} L1 {h-15}Z" fill="url(#cloth)"/>',
            f'<path d="M4 21 Q10 {h//2} 5 {h-22}" fill="none" stroke="#b86578" opacity=".6"/>']


def metal():
    return ('<defs><linearGradient id="brass" x2="0" y2="1">'
            '<stop stop-color="#754823"/><stop offset=".22" stop-color="#e8c58a"/>'
            '<stop offset=".52" stop-color="#bc8a4f"/><stop offset=".8" stop-color="#f0d39c"/>'
            '<stop offset="1" stop-color="#8d5a31"/></linearGradient>'
            '<pattern id="knurl" width="5" height="5" patternUnits="userSpaceOnUse">'
            '<path d="M-1 1L4 6M3 -1L6 2M-1 4L4 -1M3 6L6 3" '
            'stroke="#62401f" stroke-width=".65" opacity=".8"/>'
            '<path d="M0 5L5 0M0 0L5 5" stroke="#fff2cb" stroke-width=".45" opacity=".8"/>'
            '</pattern></defs>')


def trim(x, y, w, h):
    return [rect(x, y + 3, w, h + 1, "#241525", radius=1),
            rect(x, y, w, h, "url(#brass)", radius=1),
            rect(x, y, w, h, "url(#knurl)", radius=1)]


def marble(w, h, dark):
    art = [
        '<defs><linearGradient id="stone" x2="1" y2="1">'
        '<stop stop-color="#fffdfa"/><stop offset=".56" stop-color="#e8e3dd"/>'
        '<stop offset="1" stop-color="#c7c1bb"/></linearGradient>'
        f'<clipPath id="stone-edge">{rect(0, 0, w, h, "white", radius=7)}</clipPath></defs>',
        f'<g clip-path="url(#stone-edge)" opacity="{.92 if dark else 1}">',
        rect(0, 0, w, h, "url(#stone)"),
    ]
    paths = [
        "M-25 226 C70 188 101 182 160 128 S276 94 329 40 S386 16 455 -17",
        "M-19 240 C74 202 106 171 170 137 S284 114 342 52 S423 0 471 -21",
        "M146 145 C175 130 183 110 212 101 S269 79 285 66",
        "M260 103 C294 100 320 81 350 77 S401 56 432 22",
        "M310 291 C397 235 445 219 480 173 S588 126 617 75 S663 34 718 -7",
        "M332 286 C401 255 464 210 491 181 S585 144 633 75 S683 28 737 -7",
        "M487 175 C514 175 537 159 559 153 S613 126 629 113",
        "M620 285 C711 230 740 204 781 173 S891 125 923 83 S991 22 1040 -14",
        "M645 281 C695 246 761 210 805 177 S905 134 943 86 S987 29 1051 -12",
        "M865 300 C916 246 983 270 1018 221 S1124 144 1218 106",
    ]
    for i, path in enumerate(paths):
        art.append(f'<path d="{path}" fill="none" stroke="#8b7a78" '
                   f'stroke-width="{9 if i % 4 == 0 else 3}" opacity="{.13 if i % 4 == 0 else .27}"/>')
        art.append(f'<path d="{path}" fill="none" stroke="#655961" stroke-width=".7" opacity=".44"/>')
    art.append('</g>')
    return art


def banner(p, mobile, name, username):
    w, h = (640, 244) if mobile else (1200, 268)
    x = 41 if mobile else 64
    dark = "navy" in p
    slab_x = w - (156 if mobile else 277)
    cx, cy, radius = (w - 106, 113, 47) if mobile else (w - 171, 127, 69)
    title_size = min(55 if mobile else 82, int((slab_x - x - 13) / max(len(name), 1) / .52))
    cape_x = w - (68 if mobile else 104)
    art = [metal(), fabric(),
           rect(14, 26, w - 28, h - 39, "#141421", radius=9),
           '<g transform="translate(12 20)">']
    if dark:
        art.extend(surface(w - 24, h - 40, p))
        art += [f'<g transform="translate({slab_x-12} 0)">',
                *marble(w - slab_x, h - 40, True), '</g>']
    else:
        art.extend(marble(w - 24, h - 40, False))
        art.append(f'<path d="M{slab_x-44} 0 H{w-23} V{h-40} H{slab_x+12}Z" '
                   'fill="#d8e2e9" opacity=".36"/>')
    art += ['</g>',
            # The rail and the cape intentionally break the marble silhouette.
            *trim(1, 34, slab_x - 26, 6),
            *trim(x, 154, slab_x - x - 22, 4),
            f'<path d="M{cape_x-6} 15 C{cape_x-2} 55 {cape_x+2} 149 {cape_x-14} {h-6} '
            f'Q{cape_x+22} {h-17} {w-8} {h-6} L{w-4} 13Z" fill="#191020" opacity=".43"/>',
            f'<path d="M{cape_x} 8 Q{cape_x+25} 15 {w-10} 4 C{w-24} 55 {w-6} 163 {w-18} {h-4} '
            f'Q{cape_x+27} {h-22} {cape_x-8} {h-4} C{cape_x+5} 143 {cape_x+5} 62 {cape_x} 8Z" '
            'fill="url(#cloth)"/>',
            f'<path d="M{cape_x+13} 15 C{cape_x+25} 60 {cape_x+10} 170 {cape_x+5} {h-14} '
            f'M{w-27} 14 C{w-42} 63 {w-20} 161 {w-30} {h-13}" '
            'fill="none" stroke="#d48898" opacity=".5" stroke-width="2"/>',
            f'<g transform="translate({w-13} 4) rotate(90)">', *trim(0, 0, h-9, 6), '</g>',
            f'<circle cx="{cx+4}" cy="{cy+7}" r="{radius+4}" fill="#221c27" opacity=".35"/>',
            f'<circle cx="{cx}" cy="{cy}" r="{radius+4}" fill="url(#brass)"/>',
            f'<circle cx="{cx}" cy="{cy}" r="{radius+4}" fill="url(#knurl)"/>',
            f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="#17283d" stroke="#d2ab73"/>',
            f'<ellipse cx="{cx}" cy="{cy}" rx="{radius-9}" ry="{radius//3}" '
            f'transform="rotate(-40 {cx} {cy})" fill="none" stroke="#d9b87d" stroke-width="1.5"/>',
            f'<path d="M {cx} {cy-24} l 5 19 19 5 -19 5 -5 19 -5 -19 -19 -5 19 -5 Z" '
            'fill="#fff0d9"/>',
            text(x, 70 if mobile else 63, "ENGINEERING LOG", 16 if mobile else 19, p["ruby"], style="mono"),
            text(x - 2, 135, name, title_size, p["ink"], style="display", weight=600),
            f'<path d="M1 {h-69} Q{w//5} {h-76} {w//3} {h-66} T{slab_x-5} {h-67} '
            f'L{slab_x-35} {h-35} Q{w//4} {h-45} 0 {h-32}Z" fill="#2a1621" opacity=".3"/>',
            f'<path d="M0 {h-73} Q{w//6} {h-81} {w//3} {h-72} Q{w//2} {h-62} {slab_x-8} {h-80} '
            f'L{slab_x-33} {h-42} Q{w//3} {h-34} {w//5} {h-44} Q{w//10} {h-53} 0 {h-37}Z" '
            'fill="url(#cloth)"/>',
            f'<path d="M2 {h-70} Q{w//6} {h-78} {w//3} {h-69} Q{w//2} {h-59} {slab_x-9} {h-78}" '
            'fill="none" stroke="#d59689" opacity=".68"/>',
            text(x, h - 51, f"@{username}", 14 if mobile else 17, "#fff1e8", style="mono"),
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
    art = surface(w, h, p)
    art += [fabric(), metal(),
        '<path d="M295 1 H371 Q378 1 379 9 V66 Q358 54 347 37 Q324 14 295 1Z" '
        'fill="url(#cloth)"/>',
        '<path d="M311 1 Q344 15 357 34 Q366 44 379 46" fill="none" '
        'stroke="#d48da0" opacity=".56"/>',
        *trim(18, 19, 34, 4),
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


def activity_grid(p, mobile, cards):
    columns = 2 if mobile else 3
    width, height, gap = 380, 183, 4
    body = []
    for index, card in enumerate(cards):
        drawing = activity_card(p, *card).split(">", 1)[1].rsplit("</svg>", 1)[0]
        drawing = re.sub(r'id="([^"]+)"|url\(#([^)]+)\)',
                         lambda match: (f'id="c{index}-{match[1]}"' if match[1] else
                                        f'url(#c{index}-{match[2]})'), drawing)
        x, y = (width + gap) * (index % columns), (height + gap) * (index // columns)
        body.append(f'<g transform="translate({x} {y})">{drawing}</g>')
    rows = (len(cards) + columns - 1) // columns
    return svg(columns * width + (columns - 1) * gap, rows * height + (rows - 1) * gap, body)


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
