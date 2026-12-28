"""Commit Metro layout, adapted from the GitSkins theme used on this profile."""
from datetime import timedelta
from html import escape
from pathlib import Path
import re

themes = {
    'dark': dict(bg='#0d1117', fg='#f0f6fc', muted='#a6afbb', card='#11161d',
                 border='#262c36', rail='#3d444d', accent='#ab8fc7', green='#3fb950',
                 js='#f1e05a', heat=['#151b23', '#4d405a', '#78648b', '#ab8fc7', '#d4bfee']),
    'light': dict(bg='#ffffff', fg='#1f2328', muted='#59636e', card='#ffffff',
                  border='#e4e8ec', rail='#d1d9e0', accent='#663399', green='#1a7f37',
                  js='#9d923b', heat=['#f2f5f8', '#d9cce6', '#ab8fc7', '#663399', '#47246b']),
}
SYMBOLS = Path(__file__).with_name('icons.svg').read_text(encoding='utf-8')
ICONS = {'JavaScript': 'javascript', 'Java': 'openjdk', 'HTML': 'html5', 'C#': 'dotnet', 'CSS': 'css3'}
STYLE = """
text{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}
.mono{font-family:ui-monospace,Consolas,monospace;letter-spacing:1px}
@media(prefers-reduced-motion:no-preference){
.route{stroke-dasharray:1;animation:draw 1.3s ease-out}
@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}
.appear{animation:fade .48s both}
@keyframes fade{from{opacity:0}to{opacity:1}}
.grow{transform-box:fill-box;transform-origin:left;animation:grow 1s ease-out}
@keyframes grow{from{transform:scaleX(0)}}
.pulse{animation:pulse 2.6s ease-out infinite}
@keyframes pulse{from{opacity:.6;transform:scale(1)}to{opacity:0;transform:scale(1.85)}}
}
@media(prefers-reduced-motion:reduce){.train{display:none}}
"""


def svg(t, height, title, parts, icons=True):
    body = '\n'.join(parts)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="880" height="{height}" '
            f'viewBox="0 0 880 {height}" role="img" fill="{t["fg"]}" aria-label="{escape(title)}">\n'
            f'<style>{STYLE}</style>\n{SYMBOLS if icons else ""}\n{body}\n</svg>\n')


def text(x, y, label, size=13, weight=400, anchor='start', extra=''):
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}" {extra}>{escape(str(label))}</text>')


def rect(x, y, w, h, color, radius, extra=''):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}" rx="{radius}" {extra}/>'


def paint(t, name, colors):
    default = '#758597'
    color = {'JavaScript': t['js'], 'CSS': t['accent']}.get(name, colors.get(name))
    if not color or not re.fullmatch('#[0-9a-fA-F]{6}', color):
        color = default
    r, g, b = bytes.fromhex(color[1:])
    ink = '#171b21' if (299*r + 587*g + 114*b) > 153000 else '#fff'
    return color, ink


def icon(name, x, y, ink):
    if name not in ICONS:
        return ''
    return f'<use href="#lg-{ICONS[name]}" x="{x}" y="{y}" width="14" height="14" fill="{ink}"/>'


def shorten(name, limit):
    return name if len(name) <= limit else name[:limit - 1] + '…'


def line_badge(name, y, color, ink):
    label = shorten(name.upper(), 12)
    offset = 27 if name in ICONS else 10
    width = min(132, offset + len(label) * 8 + 13)
    x = 142 - width
    return (rect(x, y - 12, width, 24, color, 12)
            + icon(name, x + 7, y - 7, ink)
            + text(x + offset, y + 4, label, 11, 700, extra=f'fill="{ink}"'))


def station(t, name, x, y, below, color, limit):
    label = shorten(name, limit)
    # Give wide names a fixed maximum width without stretching short labels.
    width = limit * 7
    fit = f'textLength="{width}" lengthAdjust="spacingAndGlyphs"' if len(label) >= limit else ''
    return (f'<g data-repo="{escape(name)}" class="appear" style="animation-delay:.65s">'
            f'<title>{escape(name)}</title><circle cx="{x}" cy="{y}" r="8" '
            f'fill="{t["bg"]}" stroke="{color}" stroke-width="4"/>'
            + text(x, y + (27 if below else -17), label, 12, 600, 'middle', fit) + '</g>')


def metro_map(t, owner, avatar, groups, colors):
    # Two branches on each side of the hub. Overflow continues on full-width
    # tracks below it, so adding repositories never removes an existing stop.
    layout = [(110, 285, 520, 220), (178, 324, 564, 136),
              (370, 324, 564, 402), (438, 285, 520, 322)]
    routes, trains, stops = [], [], []
    extra_y = 510
    lines = sorted(groups, key=lambda name: (name == 'Other', -len(groups[name])))
    for index, name in enumerate(lines):
        repos = groups[name]
        color, ink = paint(t, name, colors)
        tracks = []
        if index < len(layout):
            y, bend, end, out_y = layout[index]
            tracks.append((y, f'M150 {y} H{bend} L440 270 L{end} {out_y} H850'))
            main, repos = repos[:5], repos[5:]
            left = (len(main) + 1) // 2 if len(main) < 5 else 2
            for i, repo in enumerate(main[:left]):
                x = round(150 + (bend - 150) * (i + 1) / (left + 1))
                stops.append(station(t, repo, x, y, i % 2, color, 21 if left == 1 else 15))
            right = main[left:]
            for i, repo in enumerate(right):
                x = round(end + (850 - end) * (i + .5) / len(right))
                stops.append(station(t, repo, x, out_y, i % 2, color, 20 if len(right) < 3 else 15))
        for start in range(0, len(repos), 6):
            batch = repos[start:start + 6]
            tracks.append((extra_y, f'M150 {extra_y} H850'))
            for i, repo in enumerate(batch):
                x = round(150 + 700 * (i + .5) / len(batch))
                stops.append(station(t, repo, x, extra_y, i % 2, color, 17))
            extra_y += 72
        for y, path in tracks:
            line = f'line{len(routes)}'
            routes.append(f'<path id="{line}" d="{path}" fill="none" stroke="{color}" stroke-width="9" '
                          'stroke-linejoin="round" stroke-linecap="round" class="route" pathLength="1"/>')
            stops.append(line_badge(name, y, color, ink))
            trains.append(f'<g class="train" opacity="0" fill="{t["fg"]}" stroke="{color}" stroke-width="3">'
                          f'<set attributeName="opacity" to="1" begin="{1.4 + (index % 4)*.5:.1f}s"/>'
                          '<rect x="-13" y="-7" width="26" height="14" rx="5"/>'
                          f'<animateMotion dur="{9 + (index % 4)*2}s" begin="{1.4 + (index % 4)*.5:.1f}s" '
                          f'repeatCount="indefinite" rotate="auto"><mpath href="#{line}"/></animateMotion></g>')

    height = extra_y - 10
    parts = [
        text(0, 26, 'COMMIT METRO', 12, 500, extra=f'class="mono" fill="{t["green"]}"'),
        text(0, 56, 'Every line is a language, every stop a project', 26, 700, extra='letter-spacing="-.02em"'),
        *routes, *stops, *trains,
        f'<circle cx="440" cy="270" r="32" fill="none" stroke="{t["green"]}" stroke-width="2" '
        'class="pulse" opacity="0" style="transform-origin:440px 270px"/>',
        f'<circle cx="440" cy="270" r="26" fill="{t["bg"]}" stroke="{t["fg"]}" stroke-width="5"/>',
        '<clipPath id="hub"><circle cx="440" cy="270" r="23.5"/></clipPath>',
        f'<image href="{escape(avatar)}" x="416.5" y="246.5" width="47" height="47" clip-path="url(#hub)"/>',
        rect(380, 304, 120, 20, t['bg'], 10),
        text(440, 318, '@' + owner, 14, 800, 'middle'),
        text(870, height - 8, 'gitskins.com', 10, 600, 'end', f'fill="{t["muted"]}"'),
    ]
    return svg(t, height, f'@{owner} · {sum(map(len, groups.values()))} public projects', parts)

def panel(t, height, label):
    return [
        rect(.5, .5, 879, height - 1, t['card'], 16, f'stroke="{t["border"]}"'),
        rect(0, 0, 880, 10, t['accent'], 5),
        f'<circle cx="47" cy="47" r="11" fill="{t["accent"]}"/>',
        text(47, 51, 'M', 12, 800, 'middle', 'fill="#fff"'),
        text(66, 52, label, 13, 800, extra='letter-spacing=".04em"'),
    ]


def stack(t, sizes, colors, projects, stars):
    ranked = sizes.most_common(5)
    height = 108 + 36 * max(1, len(ranked))
    parts = panel(t, height, 'Lines')
    meta = f'{projects} public projects   ·   ★ {stars}'
    parts.append(text(844, 52, meta, 13, 600, 'end', f'fill="{t["muted"]}"'))
    if not ranked:
        parts.append(text(36, 108, 'Waiting for GitHub to detect a language.'))
    for i, (name, size) in enumerate(ranked):
        color, ink = paint(t, name, colors)
        y = 104 + 36*i
        value = size / sizes.total()
        label = f'{value:.0%}' if value >= .005 else '<1%'
        length = max(2, round(540 * size / ranked[0][1]))
        parts += [
            rect(36, y - 11, 22, 22, color, 5), icon(name, 40, y - 7, ink),
            text(68, y + 6, shorten(name, 18), 15, 700),
            rect(230, y - 8, 540, 16, t['rail'], 8),
            rect(230, y - 8, length, 16, color, 8, 'class="grow"'),
            text(844, y + 6, label, 14, 700, 'end', f'fill="{t["muted"]}"'),
        ]
    return svg(t, height, 'Top languages by code size · ' + meta, parts)


def streaks(days, today):
    active = {d for d, (count, _) in days.items() if count}
    yesterday = timedelta(days=1)
    longest = current = run = 0
    last = today if today in active else today - yesterday
    for day in sorted(active):
        run = run + 1 if day - yesterday in active else 1
        longest = max(longest, run)
        if day == last:
            current = run
    annual = sum(n for d, (n, _) in days.items() if d.year == today.year)
    return current, longest, annual


def timetable(t, days, today):
    parts = panel(t, 264, 'Timetable · 26 weeks')
    levels = ['NONE', 'FIRST_QUARTILE', 'SECOND_QUARTILE', 'THIRD_QUARTILE', 'FOURTH_QUARTILE']
    start = today - timedelta(weeks=25, days=(today.weekday() + 1) % 7)
    for i in range((today - start).days + 1):
        day = start + timedelta(days=i)
        count, level = days.get(day, (0, 'NONE'))
        x, y = 36 + 16*(i // 7), 86 + 16*(i % 7)
        color = t['heat'][levels.index(level)]
        parts.append(f'<rect x="{x}" y="{y}" width="13" height="13" rx="3" fill="{color}" '
                     f'class="appear" style="animation-delay:{i/180:.2f}s"><title>{day} · {count}</title></rect>')
    current, longest, annual = streaks(days, today)
    rows = [('RUNNING FOR', current), ('LONGEST SERVICE', longest), ('TRIPS THIS YEAR', annual)]
    for i, (label, n) in enumerate(rows):
        y = 92 + 56*i
        value = f'{n:,}' if i == 2 else f'{n} day' + ('s' if n != 1 else '')
        parts.append(text(520, y, label, 11.5, 400, extra=f'class="mono" fill="{t["muted"]}"'))
        parts.append(text(520, y + 26, value, 22, 800, extra='class="appear"'))
    return svg(t, 264, f'{annual} contributions in {today.year} · streak {current} · best {longest}', parts, False)
