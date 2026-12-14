#!/usr/bin/env python3
"""
Builds every image the profile README uses, from one palette.

    pip install fonttools brotli          # once
    python3 scripts/build_assets.py

Writes SVGs into assets/. Commit them: GitHub serves the files, it never runs
this script. Fonts (Newsreader and Geist, both SIL Open Font License, the same
pair the portfolio uses) are downloaded into scripts/.cache on first run and
embedded as small subsets, so the type looks identical on every device.
Skill Icons tiles are cached there too.

Why SVG files and not live services: GitHub shows README images through a
proxy that blocks scripts and outside requests made by the image, but still
plays CSS and SMIL animation. Everything here is self-contained so it loads
reliably and animates where animation is allowed.
"""

import base64
import io
import random
import re
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
CACHE = Path(__file__).resolve().parent / ".cache"
SHOTS = Path(__file__).resolve().parent / "screenshots"

# Palette
MIDNIGHT, DEEP, INDIGO, VIOLET, LAVENDER, LILAC, STAR = (
    "#0D0B1E", "#1E163D", "#312E81", "#7C3AED", "#A78BFA", "#C4B5FD", "#EDE9FE")
VIOLET_TEXT = "#6D28D9"  # violet dark enough for text on white (7:1)

# ---------------------------------------------------------------- content ---

TYPING = [
    "CS grad · UT Arlington '26",
    "Former Janus Henderson intern",
    "Open to SWE, data & fintech roles",
]

HIGHLIGHTS = [  # (value, caption)
    ("4.0 GPA", "B.S. Computer Science"),
    ("UT Arlington", "Graduated December 2026"),
    ("Janus Henderson", "Fixed Income Tech intern"),
    ("Software + data", "for finance"),
]

TECH = [  # (group title lines, [(skillicons id or local key, label)])
    (["Languages"], [
        ("py", "Python"), ("ts", "TypeScript"), ("cs", "C#"), ("js", "JavaScript"),
        ("java", "Java"), ("c", "C"), ("@sql", "SQL")]),
    (["Frameworks &", "development"], [
        ("angular", "Angular"), ("react", "React"), ("dotnet", ".NET"),
        ("fastapi", "FastAPI"), ("nodejs", "Node.js"), ("express", "Express"),
        ("tailwind", "Tailwind"), ("vite", "Vite")]),
    (["Data, cloud &", "engineering tools"], [
        ("postgres", "PostgreSQL"), ("@snowflake", "Snowflake"), ("sqlite", "SQLite"),
        ("@pandas", "pandas"), ("sklearn", "scikit-learn"), ("docker", "Docker"),
        ("azure", "Azure DevOps"), ("githubactions", "Actions"), ("git", "Git")]),
]

# Logos Skill Icons lacks, drawn on its tile with Simple Icons paths.
LOCAL_ICONS = {  # key: (simple-icons slug, color on dark tile, color on light tile)
    "@snowflake": ("snowflake", "#29B5E8", "#29B5E8"),
    "@pandas": ("pandas", "#E70488", "#150458"),
}

SOCIAL = [  # (file, icon, label)
    ("linkedin", "linkedin", "LinkedIn"),
    ("portfolio", "@planet", "Portfolio"),
    ("email", "gmail", "Email"),
]

FOOTER_LINE = "Always curious. Always building."

# ------------------------------------------------------------------ fonts ---

FONT_SOURCES = {
    "Newsreader.ttf": "newsreader/Newsreader%5Bopsz,wght%5D.ttf",
    "Newsreader-Italic.ttf": "newsreader/Newsreader-Italic%5Bopsz,wght%5D.ttf",
    "Geist.ttf": "geist/Geist%5Bwght%5D.ttf",
    "GeistMono.ttf": "geistmono/GeistMono%5Bwght%5D.ttf",
}

FONTS = {  # family name in SVG: (file, axes, CSS fallback)
    "NR": ("Newsreader.ttf", {"wght": 440, "opsz": 72}, "Georgia, 'Times New Roman', serif"),
    "NRI": ("Newsreader-Italic.ttf", {"wght": 400, "opsz": 36}, "Georgia, serif"),
    "Geist": ("Geist.ttf", {"wght": 420}, "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"),
    "GeistMed": ("Geist.ttf", {"wght": 560}, "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"),
    "GeistMono": ("GeistMono.ttf", {"wght": 400}, "ui-monospace, Menlo, Consolas, monospace"),
}

_instances = {}


def fetch(url, dest):
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (asset-build)"})
        with urllib.request.urlopen(req, timeout=30) as r:
            dest.write_bytes(r.read())
    return dest


def instance(family):
    if family not in _instances:
        file, axes, _ = FONTS[family]
        path = fetch("https://raw.githubusercontent.com/google/fonts/main/ofl/" + FONT_SOURCES[file],
                     CACHE / file)
        _instances[family] = instancer.instantiateVariableFont(TTFont(path), axes)
    return _instances[family]


def text_width(family, text, size):
    """Advance width in px (no kerning: close enough for layout)."""
    font = instance(family)
    cmap, hmtx = font.getBestCmap(), font["hmtx"]
    units = sum(hmtx[cmap.get(ord(ch), cmap[ord("?")])][0] for ch in text)
    return units * size / font["head"].unitsPerEm


def font_css(usage):
    """@font-face rules embedding only the glyphs each family uses."""
    rules = []
    for family, text in usage.items():
        font = TTFont()
        buf = io.BytesIO()
        instance(family).save(buf)
        buf.seek(0)
        font = TTFont(buf)
        opts = Options()
        opts.flavor = "woff2"
        opts.layout_features = ["kern", "liga", "calt"]
        opts.name_IDs = []
        sub = Subsetter(opts)
        sub.populate(text=text + " ")
        sub.subset(font)
        out = io.BytesIO()
        font.flavor = "woff2"
        font.save(out)
        data = base64.b64encode(out.getvalue()).decode()
        rules.append(f"@font-face{{font-family:'{family}';src:url(data:font/woff2;base64,{data}) format('woff2');}}")
    return "\n".join(rules)


def ff(family):
    return f"font-family:'{family}',{FONTS[family][2]};"

# ---------------------------------------------------------------- helpers ---


def sparkle(x, y, s):
    """Four-point star."""
    return (f"M{x} {y - s} Q{x} {y} {x + s} {y} Q{x} {y} {x} {y + s} "
            f"Q{x} {y} {x - s} {y} Q{x} {y} {x} {y - s}Z")


def write(name, svg):
    path = ASSETS / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg, encoding="utf-8")
    print(f"  {path.relative_to(ROOT)}  {path.stat().st_size // 1024} KB")


def skill_icon(key, theme):
    """Inner markup of a 256x256 Skill Icons tile, with ids made unique."""
    if key == "@sql":
        bg = "#242938" if theme == "dark" else "#F4F2ED"
        c = LILAC if theme == "dark" else VIOLET
        return (f'<rect width="256" height="256" rx="60" fill="{bg}"/>'
                f'<g fill="none" stroke="{c}" stroke-width="14">'
                f'<ellipse cx="128" cy="78" rx="62" ry="22"/>'
                f'<path d="M66 78v100c0 12 28 22 62 22s62-10 62-22V78"/>'
                f'<path d="M66 128c0 12 28 22 62 22s62-10 62-22"/></g>')
    if key == "@planet":
        bg = "#242938"
        return (f'<rect width="256" height="256" rx="60" fill="{bg}"/>'
                f'<circle cx="128" cy="128" r="50" fill="{LAVENDER}"/>'
                f'<ellipse cx="128" cy="128" rx="96" ry="26" fill="none" stroke="{LILAC}" '
                f'stroke-width="12" transform="rotate(-20 128 128)"/>'
                f'<path d="M78 128a50 50 0 0 0 100 0" fill="{LAVENDER}" transform="rotate(-20 128 128)"/>')
    if key in LOCAL_ICONS:
        slug, dark_c, light_c = LOCAL_ICONS[key]
        src = fetch(f"https://cdn.jsdelivr.net/npm/simple-icons@13/icons/{slug}.svg",
                    CACHE / "si" / f"{slug}.svg").read_text()
        d = re.search(r'<path d="([^"]+)"', src).group(1)
        bg = "#242938" if theme == "dark" else "#F4F2ED"
        color = dark_c if theme == "dark" else light_c
        return (f'<rect width="256" height="256" rx="60" fill="{bg}"/>'
                f'<path d="{d}" fill="{color}" transform="translate(50 50) scale(6.5)"/>')
    src = fetch(f"https://skillicons.dev/icons?i={key}&theme={theme}",
                CACHE / "skill" / f"{key}-{theme}.svg").read_text()
    # The response wraps the tile: <svg><g translate><svg>TILE</svg></g></svg>.
    inner = re.search(r'<g transform="translate\(0, 0\)">\s*<svg[^>]*>(.*)</svg>\s*</g>', src, re.S).group(1)
    tag = f"{key}{theme[0]}"
    inner = re.sub(r'id="([^"]+)"', lambda m: f'id="{tag}_{m.group(1)}"', inner)
    inner = re.sub(r'url\(#([^)]+)\)', lambda m: f'url(#{tag}_{m.group(1)})', inner)
    inner = re.sub(r'href="#([^"]+)"', lambda m: f'href="#{tag}_{m.group(1)}"', inner)
    return inner


def icon(key, theme, x, y, size):
    return (f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="0 0 256 256">'
            f'{skill_icon(key, theme)}</svg>')

# ------------------------------------------------------------------- hero ---


def hero():
    W, H = 1200, 400
    px, py, pr = 930, 200, 84  # planet
    tilt = -16
    rnd = random.Random(11)
    stars = []
    for _ in range(46):
        x, y = rnd.uniform(16, W - 16), rnd.uniform(14, H - 14)
        r = rnd.choice([0.6, 0.7, 0.8, 0.9, 1.1, 1.3])
        o = rnd.uniform(0.25, 0.75)
        if x < 690 and 80 < y < 320:  # keep the type area calm
            o *= 0.45
        if (x - px) ** 2 + (y - py) ** 2 < (pr + 8) ** 2:
            continue
        stars.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" opacity="{o:.2f}"/>')
    sparkles = "".join(
        f'<path d="{sparkle(x, y, s)}" fill="{STAR}" opacity="{o}"/>'
        for x, y, s, o in [(742, 70, 7, .8), (1128, 330, 5, .6), (560, 52, 4, .5), (1150, 92, 3.5, .55)])

    hello, name = "Hello, universe.", "Aweksha Ghimire"
    subtitle = "Software engineer building for finance & data"
    usage = {"NRI": hello, "NR": name, "Geist": subtitle}

    orbit = "M-258 0 A258 64 0 1 0 258 0 A258 64 0 1 0 -258 0"
    moon = (f'<g><circle r="11" fill="url(#moonglow)"/><circle r="4.2" fill="{STAR}"/>'
            f'<animateMotion dur="48s" repeatCount="indefinite" path="{orbit}"/></g>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">
<title id="t">Aweksha Ghimire</title>
<desc id="d">Hello, universe. Aweksha Ghimire, software engineer building for finance and data. A ringed lavender planet with a small orbiting moon glows on a midnight purple sky.</desc>
<style>
{font_css(usage)}
.hello{{{ff("NRI")}font-size:28px;fill:{LILAC};}}
.name{{{ff("NR")}font-size:80px;fill:{STAR};letter-spacing:-.5px;}}
.sub{{{ff("Geist")}font-size:23px;fill:{STAR};fill-opacity:.74;}}
.still{{display:none;}}
@media (prefers-reduced-motion: reduce){{.moving{{display:none;}}.still{{display:inline;}}}}
</style>
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{MIDNIGHT}"/><stop offset=".5" stop-color="{DEEP}"/><stop offset="1" stop-color="{INDIGO}"/></linearGradient>
<radialGradient id="neb1" cx=".78" cy=".46" r=".55"><stop offset="0" stop-color="{VIOLET}" stop-opacity=".42"/><stop offset="1" stop-color="{VIOLET}" stop-opacity="0"/></radialGradient>
<radialGradient id="neb2" cx=".42" cy="1.05" r=".5"><stop offset="0" stop-color="{LILAC}" stop-opacity=".12"/><stop offset="1" stop-color="{LILAC}" stop-opacity="0"/></radialGradient>
<radialGradient id="neb3" cx="0" cy="0" r=".6"><stop offset="0" stop-color="{INDIGO}" stop-opacity=".55"/><stop offset="1" stop-color="{INDIGO}" stop-opacity="0"/></radialGradient>
<radialGradient id="halo"><stop offset=".55" stop-color="{LAVENDER}" stop-opacity=".22"/><stop offset="1" stop-color="{LAVENDER}" stop-opacity="0"/></radialGradient>
<radialGradient id="body" cx=".34" cy=".28" r=".82"><stop offset="0" stop-color="{STAR}"/><stop offset=".2" stop-color="{LILAC}"/><stop offset=".45" stop-color="{LAVENDER}"/><stop offset=".72" stop-color="{VIOLET}"/><stop offset="1" stop-color="{INDIGO}"/></radialGradient>
<radialGradient id="shade" cx=".3" cy=".22" r=".95"><stop offset=".55" stop-color="{MIDNIGHT}" stop-opacity="0"/><stop offset="1" stop-color="{MIDNIGHT}" stop-opacity=".7"/></radialGradient>
<linearGradient id="ring" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{LILAC}" stop-opacity=".15"/><stop offset=".35" stop-color="{STAR}" stop-opacity=".85"/><stop offset=".7" stop-color="{LILAC}" stop-opacity=".7"/><stop offset="1" stop-color="{LAVENDER}" stop-opacity=".2"/></linearGradient>
<radialGradient id="moonglow"><stop offset="0" stop-color="{LILAC}" stop-opacity=".7"/><stop offset="1" stop-color="{LILAC}" stop-opacity="0"/></radialGradient>
<linearGradient id="rule" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{VIOLET}"/><stop offset="1" stop-color="{LILAC}"/></linearGradient>
<clipPath id="card"><rect width="{W}" height="{H}" rx="28"/></clipPath>
<clipPath id="ball"><circle r="{pr}"/></clipPath>
<clipPath id="front"><rect x="-400" y="0" width="800" height="200"/></clipPath>
</defs>
<g clip-path="url(#card)">
<rect width="{W}" height="{H}" fill="url(#bg)"/>
<rect width="{W}" height="{H}" fill="url(#neb3)"/>
<rect width="{W}" height="{H}" fill="url(#neb1)"/>
<rect width="{W}" height="{H}" fill="url(#neb2)"/>
<g fill="{STAR}">{"".join(stars)}</g>
{sparkles}

<g transform="translate({px} {py}) rotate({tilt})">
  <circle r="150" fill="url(#halo)"/>
  <path d="{orbit}" fill="none" stroke="{LAVENDER}" stroke-opacity=".28" stroke-width="1.2" stroke-dasharray="2 7"/>
  <ellipse rx="178" ry="42" fill="none" stroke="url(#ring)" stroke-width="3" opacity=".55"/>
  <ellipse rx="150" ry="35" fill="none" stroke="url(#ring)" stroke-width="12"/>
  <g class="moving">{moon}</g>
</g>
<g transform="translate({px} {py})">
  <circle r="{pr}" fill="url(#body)"/>
  <g clip-path="url(#ball)" transform="rotate({tilt})" fill="{STAR}">
    <rect x="-90" y="-38" width="180" height="9" opacity=".08"/>
    <rect x="-90" y="-12" width="180" height="16" opacity=".06"/>
    <rect x="-90" y="22" width="180" height="7" opacity=".07"/>
    <rect x="-90" y="44" width="180" height="12" opacity=".05"/>
  </g>
  <circle r="{pr}" fill="url(#shade)"/>
</g>
<g transform="translate({px} {py}) rotate({tilt})" clip-path="url(#front)">
  <path d="{orbit}" fill="none" stroke="{LAVENDER}" stroke-opacity=".28" stroke-width="1.2" stroke-dasharray="2 7"/>
  <ellipse rx="178" ry="42" fill="none" stroke="url(#ring)" stroke-width="3" opacity=".55"/>
  <ellipse rx="150" ry="35" fill="none" stroke="url(#ring)" stroke-width="12"/>
  <g class="moving">{moon}</g>
  <g class="still" transform="translate(190 43)"><circle r="11" fill="url(#moonglow)"/><circle r="4.2" fill="{STAR}"/></g>
</g>

<text x="86" y="138" class="hello">{escape(hello)}</text>
<text x="82" y="226" class="name">{escape(name)}</text>
<rect x="86" y="254" width="56" height="3" rx="1.5" fill="url(#rule)"/>
<text x="86" y="300" class="sub">{escape(subtitle)}</text>
</g>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="27.25" fill="none" stroke="{LAVENDER}" stroke-opacity=".22" stroke-width="1.5"/>
</svg>
"""

# ----------------------------------------------------------------- typing ---


def typing():
    W, H, SIZE = 520, 46, 18
    CW = SIZE * 0.6
    color, cursor = LILAC, LAVENDER
    TYPE_S, DEL_S, HOLD_S, GAP_S = .075, .03, 2.6, .5

    offsets, steps, total = [], [], 0.0
    for p in TYPING:
        s, t = [], 0.0
        for k in range(1, len(p) + 1):
            t += TYPE_S
            s.append((t, k))
        t += HOLD_S
        for k in range(len(p) - 1, -1, -1):
            s.append((t, k))
            t += DEL_S
        t += GAP_S
        offsets.append(total)
        steps.append(s)
        total += t

    def kt(t):
        return f"{t / total:.5f}"

    clips, texts, cx, ct = [], [], [], [0.0]
    cx.append((W - len(TYPING[0]) * CW) / 2)
    for i, p in enumerate(TYPING):
        w = len(p) * CW
        x0 = (W - w) / 2
        times, vals = [0.0], [0.0]
        if offsets[i]:
            times.append(offsets[i])
            vals.append(0.0)
            ct.append(offsets[i])
            cx.append(x0)
        for t, k in steps[i]:
            times.append(offsets[i] + t)
            vals.append(k * CW)
            ct.append(offsets[i] + t)
            cx.append(x0 + k * CW)
        times.append(total)
        vals.append(0.0)
        clips.append(
            f'<clipPath id="c{i}"><rect x="{x0:.1f}" y="0" height="{H}" width="0">'
            f'<animate attributeName="width" calcMode="discrete" dur="{total:.2f}s" repeatCount="indefinite" '
            f'keyTimes="{";".join(kt(t) for t in times)}" values="{";".join(f"{v:.1f}" for v in vals)}"/></rect></clipPath>')
        texts.append(f'<text x="{x0:.1f}" y="29" textLength="{w:.1f}" lengthAdjust="spacing" '
                     f'clip-path="url(#c{i})">{escape(p)}</text>')
    ct.append(total)
    cx.append(cx[-1])
    first = TYPING[0]
    fw = len(first) * CW
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t">
<title id="t">{escape(". ".join(TYPING))}</title>
<style>
{font_css({"GeistMono": "".join(TYPING)})}
text{{{ff("GeistMono")}font-size:{SIZE}px;fill:{color};}}
.still{{display:none;}}
@media (prefers-reduced-motion: reduce){{.moving{{display:none;}}.still{{display:inline;}}}}
</style>
<defs>{"".join(clips)}</defs>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="{(H - 1.5) / 2}" fill="{DEEP}" stroke="{LAVENDER}" stroke-opacity=".4" stroke-width="1.5"/>
<g class="moving">
{chr(10).join(texts)}
<rect y="12" width="2" height="22" rx="1" fill="{cursor}">
<animate attributeName="x" calcMode="discrete" dur="{total:.2f}s" repeatCount="indefinite" keyTimes="{";".join(kt(t) for t in ct)}" values="{";".join(f"{x:.1f}" for x in cx)}"/>
<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;.5;.5;1" dur="1.1s" repeatCount="indefinite"/>
</rect>
</g>
<g class="still"><text x="{(W - fw) / 2:.1f}" y="29" textLength="{fw:.1f}" lengthAdjust="spacing">{escape(first)}</text></g>
</svg>
"""

# ------------------------------------------------------------- highlights ---


def highlights():
    dark = True
    VS, CS, PAD, GAP, H = 30, 14.5, 24, 14, 108
    widths = [max(text_width("NR", v, VS), text_width("Geist", c, CS)) + 2 * PAD + 6 for v, c in HIGHLIGHTS]
    W = sum(widths) + GAP * (len(widths) - 1)
    fill = "url(#tile)" if dark else "#F7F5FF"
    stroke = INDIGO if dark else "#DDD6FE"
    val_c = STAR if dark else DEEP
    cap_c = LILAC if dark else VIOLET_TEXT
    tiles, x = [], 0.0
    for (v, c), w in zip(HIGHLIGHTS, widths):
        tiles.append(
            f'<rect x="{x + .75:.1f}" y=".75" width="{w - 1.5:.1f}" height="{H - 1.5}" rx="18" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
            f'<path d="{sparkle(x + w - 20, 20, 5)}" fill="{LAVENDER if dark else VIOLET}" opacity=".7"/>'
            f'<text x="{x + PAD:.1f}" y="56" class="v">{escape(v)}</text>'
            f'<text x="{x + PAD:.1f}" y="84" class="c">{escape(c)}</text>')
        x += w + GAP
    usage = {"NR": "".join(v for v, _ in HIGHLIGHTS), "Geist": "".join(c for _, c in HIGHLIGHTS)}
    alt = "; ".join(f"{v}, {c}" for v, c in HIGHLIGHTS)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H}" viewBox="0 0 {W:.0f} {H}" role="img" aria-labelledby="t">
<title id="t">{escape(alt)}</title>
<style>
{font_css(usage)}
.v{{{ff("NR")}font-size:{VS}px;fill:{val_c};}}
.c{{{ff("Geist")}font-size:{CS}px;fill:{cap_c};}}
</style>
<defs><linearGradient id="tile" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{DEEP}"/><stop offset="1" stop-color="{MIDNIGHT}"/></linearGradient></defs>
{"".join(tiles)}
</svg>
"""

# ------------------------------------------------------------------- tech ---


def tech():
    theme, dark = "dark", True
    PAD, LABEL_W, CELL, ICON, ROW = 28, 186, 78, 46, 96
    cols = max(len(items) for _, items in TECH)
    W = 2 * PAD + LABEL_W + cols * CELL
    H = ROW * len(TECH) + 16
    title_c = LAVENDER if dark else VIOLET_TEXT
    label_c = STAR if dark else DEEP
    rule_c = INDIGO if dark else "#E4DEFB"
    parts, used_t, used_l = [], "", ""
    for r, (title, items) in enumerate(TECH):
        y0 = r * ROW + 8
        if r:
            parts.append(f'<line x1="{PAD}" y1="{y0}" x2="{W - PAD}" y2="{y0}" stroke="{rule_c}" stroke-width="1"/>')
        ty = y0 + ROW / 2 - (len(title) - 1) * 10 + 5
        for i, line in enumerate(title):
            parts.append(f'<text x="{PAD}" y="{ty + i * 20:.0f}" class="g">{escape(line)}</text>')
            used_t += line
        for i, (key, label) in enumerate(items):
            cx = PAD + LABEL_W + i * CELL + CELL / 2
            parts.append(icon(key, theme, cx - ICON / 2, y0 + 16, ICON))
            parts.append(f'<text x="{cx:.0f}" y="{y0 + 80}" class="l" text-anchor="middle">{escape(label)}</text>')
            used_l += label
    alt = ". ".join(f"{' '.join(t)}: {', '.join(l for _, l in items)}" for t, items in TECH)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t">
<title id="t">{escape(alt)}</title>
<style>
{font_css({"GeistMed": used_t, "Geist": used_l})}
.g{{{ff("GeistMed")}font-size:15px;fill:{title_c};}}
.l{{{ff("Geist")}font-size:11.5px;fill:{label_c};fill-opacity:.82;}}
</style>
<defs><linearGradient id="panel" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{DEEP}"/><stop offset="1" stop-color="{MIDNIGHT}"/></linearGradient></defs>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="22" fill="url(#panel)" stroke="{INDIGO}" stroke-width="1.5"/>
{"".join(parts)}
</svg>
"""

# --------------------------------------------------------------- projects ---


def frame(name, inner, label):
    W, BAR, IH, RX = 960, 34, 600, 16
    H = BAR + IH
    dots = "".join(f'<circle cx="{22 + i * 16}" cy="{BAR / 2}" r="4.5" fill="{c}"/>'
                   for i, c in enumerate([VIOLET, LAVENDER, LILAC]))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t">
<title id="t">{escape(label)}</title>
<defs><clipPath id="f"><rect width="{W}" height="{H}" rx="{RX}"/></clipPath></defs>
<g clip-path="url(#f)">
<rect width="{W}" height="{H}" fill="{DEEP}"/>
{dots}
<g transform="translate(0 {BAR})">{inner}</g>
</g>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="{RX - .75}" fill="none" stroke="{LAVENDER}" stroke-opacity=".45" stroke-width="1.5"/>
</svg>
"""


def screenshot(slug, label):
    data = base64.b64encode((SHOTS / f"{slug}.jpg").read_bytes()).decode()
    inner = f'<image width="960" height="600" href="data:image/jpeg;base64,{data}" xlink:href="data:image/jpeg;base64,{data}"/>'
    return frame(slug, inner, label)


def cover(title, line):
    """Title card for a project with no deployment to screenshot. Not a mock UI."""
    usage = {"GeistMed": title, "NRI": line}
    tw = text_width("GeistMed", title, 64) + 12 * (len(title) - 1)
    inner = f"""<style>
{font_css(usage)}
.t{{{ff("GeistMed")}font-size:64px;letter-spacing:12px;fill:{STAR};}}
.s{{{ff("NRI")}font-size:30px;fill:{LILAC};}}
</style>
<defs>
<linearGradient id="cb" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{MIDNIGHT}"/><stop offset=".6" stop-color="{DEEP}"/><stop offset="1" stop-color="{INDIGO}"/></linearGradient>
<radialGradient id="cg" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{VIOLET}" stop-opacity=".35"/><stop offset="1" stop-color="{VIOLET}" stop-opacity="0"/></radialGradient>
</defs>
<rect width="960" height="600" fill="url(#cb)"/>
<ellipse cx="480" cy="300" rx="420" ry="260" fill="url(#cg)"/>
<g fill="none" stroke="{LAVENDER}" transform="rotate(-12 480 300)">
<ellipse cx="480" cy="300" rx="360" ry="120" stroke-opacity=".22" stroke-dasharray="2 8"/>
<ellipse cx="480" cy="300" rx="260" ry="84" stroke-opacity=".3"/>
</g>
<circle cx="788" cy="238" r="5" fill="{STAR}"/>
<text x="{480 - tw / 2 + 6:.0f}" y="300" class="t">{escape(title)}</text>
<text x="480" y="350" class="s" text-anchor="middle">{escape(line)}</text>"""
    return frame("cover", inner, f"{title}: {line}")

# ---------------------------------------------------------------- social ---


def pill(icon_key, label):
    H, IC = 44, 28
    tw = text_width("GeistMed", label, 15)
    W = 8 + IC + 11 + tw + 20
    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W:.0f}" height="{H}" viewBox="0 0 {W:.0f} {H}" role="img" aria-labelledby="t">
<title id="t">{escape(label)}</title>
<style>
{font_css({"GeistMed": label})}
text{{{ff("GeistMed")}font-size:15px;fill:{STAR};}}
</style>
<rect x=".75" y=".75" width="{W - 1.5:.1f}" height="{H - 1.5}" rx="{(H - 1.5) / 2}" fill="{DEEP}" stroke="{LAVENDER}" stroke-opacity=".45" stroke-width="1.5"/>
{icon(icon_key, "dark", 8, (H - IC) / 2, IC)}
<text x="{8 + IC + 11}" y="27.5">{escape(label)}</text>
</svg>
"""

# -------------------------------------------------------- small ornaments ---


def heading_star():
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="22" height="22" viewBox="0 0 22 22" aria-hidden="true">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{LAVENDER}"/><stop offset="1" stop-color="{VIOLET}"/></linearGradient></defs>
<path d="{sparkle(11, 11, 10)}" fill="url(#g)"/>
</svg>
"""


def divider():
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="36" viewBox="0 0 1200 36" aria-hidden="true">
<defs><linearGradient id="l" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{VIOLET}" stop-opacity="0"/><stop offset=".42" stop-color="{VIOLET}" stop-opacity=".6"/><stop offset=".58" stop-color="{LAVENDER}" stop-opacity=".6"/><stop offset="1" stop-color="{LAVENDER}" stop-opacity="0"/></linearGradient></defs>
<path d="M0 18H566M634 18H1200" stroke="url(#l)" stroke-width="1.5"/>
<circle cx="600" cy="18" r="7" fill="{LAVENDER}"/>
<ellipse cx="600" cy="18" rx="17" ry="4.5" fill="none" stroke="{VIOLET}" stroke-width="1.6" transform="rotate(-18 600 18)"/>
<path d="M593 18a7 7 0 0 0 14 0" fill="{LAVENDER}" transform="rotate(-18 600 18)"/>
</svg>
"""


def footer():
    W, H = 1200, 190
    rnd = random.Random(5)
    stars = "".join(
        f'<circle cx="{rnd.uniform(20, W - 20):.0f}" cy="{rnd.uniform(14, H - 14):.0f}" r="{rnd.choice([.6, .8, 1, 1.2])}" opacity="{rnd.uniform(.2, .6):.2f}"/>'
        for _ in range(30))
    pts = [(118, 128), (166, 104), (214, 116), (262, 78)]
    path = "M" + " L".join(f"{x} {y}" for x, y in pts)
    nodes = "".join(f'<circle cx="{x}" cy="{y}" r="8" fill="url(#gl)"/><circle cx="{x}" cy="{y}" r="2.2" fill="{STAR}"/>' for x, y in pts)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t">
<title id="t">{escape(FOOTER_LINE)}</title>
<style>
{font_css({"NRI": FOOTER_LINE})}
.p{{{ff("NRI")}font-size:38px;fill:{STAR};}}
.twinkle{{animation:tw 5s ease-in-out infinite;}}
@keyframes tw{{0%,100%{{opacity:.4;}}50%{{opacity:1;}}}}
@media (prefers-reduced-motion: reduce){{.twinkle{{animation:none;}}}}
</style>
<defs>
<linearGradient id="bg" x1="1" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{MIDNIGHT}"/><stop offset=".5" stop-color="{DEEP}"/><stop offset="1" stop-color="{INDIGO}"/></linearGradient>
<radialGradient id="neb" cx=".5" cy="1.1" r=".6"><stop offset="0" stop-color="{VIOLET}" stop-opacity=".4"/><stop offset="1" stop-color="{VIOLET}" stop-opacity="0"/></radialGradient>
<radialGradient id="gl"><stop offset="0" stop-color="{LAVENDER}" stop-opacity=".55"/><stop offset="1" stop-color="{LAVENDER}" stop-opacity="0"/></radialGradient>
<radialGradient id="body" cx=".34" cy=".28" r=".82"><stop offset="0" stop-color="{STAR}"/><stop offset=".45" stop-color="{LAVENDER}"/><stop offset="1" stop-color="{VIOLET}"/></radialGradient>
<clipPath id="card"><rect width="{W}" height="{H}" rx="28"/></clipPath>
</defs>
<g clip-path="url(#card)">
<rect width="{W}" height="{H}" fill="url(#bg)"/>
<rect width="{W}" height="{H}" fill="url(#neb)"/>
<g fill="{STAR}">{stars}</g>
<path d="{path}" fill="none" stroke="{LAVENDER}" stroke-opacity=".5" stroke-width="1.3"/>
{nodes}
<g transform="translate(1050 92) rotate(-18)">
<ellipse rx="54" ry="13" fill="none" stroke="{LILAC}" stroke-opacity=".6" stroke-width="4"/>
<circle r="25" fill="url(#body)"/>
<path d="M-54 0a54 13 0 0 0 108 0" fill="none" stroke="{LILAC}" stroke-opacity=".75" stroke-width="4"/>
</g>
<path class="twinkle" d="{sparkle(330, 60, 5)}" fill="{STAR}"/>
<path class="twinkle" style="animation-delay:2s" d="{sparkle(930, 150, 4)}" fill="{STAR}"/>
<text x="600" y="108" text-anchor="middle" class="p">{escape(FOOTER_LINE)}</text>
</g>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="27.25" fill="none" stroke="{LAVENDER}" stroke-opacity=".22" stroke-width="1.5"/>
</svg>
"""

# ------------------------------------------------------------------- main ---


def main():
    print("Building assets:")
    write("hero.svg", hero())
    write("footer.svg", footer())
    write("divider.svg", divider())
    write("star.svg", heading_star())
    # Each sits on its own dark surface, so one file reads well whether the
    # page is light or dark (no <picture> switching to fall out of sync).
    write("typing.svg", typing())
    write("highlights.svg", highlights())
    write("tech.svg", tech())
    write("projects/reality-gap.svg", screenshot("reality-gap", "The REALity Gap landing page: how far are you, really, from owning a home?"))
    write("projects/bondmind.svg", screenshot("bondmind", "bondMIND Bond Explorer: filters, summary figures, and a table of bonds with yield, duration, and spread"))
    write("projects/fed-tone.svg", screenshot("fed-tone", "Fed Tone Tracker: speeches scored, average tone, and a chart of Fed tone over time"))
    write("projects/predixa.svg", cover("PREDIXA", "Senior design capstone, UT Arlington"))
    for file, key, label in SOCIAL:
        write(f"social/{file}.svg", pill(key, label))


if __name__ == "__main__":
    main()
