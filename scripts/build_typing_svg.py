#!/usr/bin/env python3
"""
Builds the typing animation shown under the profile banner.

    python3 scripts/build_typing_svg.py

Writes assets/typing-dark.svg and assets/typing-light.svg. Standard library
only. Edit PHRASES or the colors below, run it again, and commit both files.

How it works: each phrase is drawn in a monospace font with a fixed
textLength, so every character sits at a known x position. A clip rectangle
grows one character at a time (typing), holds, then shrinks (deleting).
SMIL animations are used because GitHub renders README SVGs as images, where
scripts are blocked but SMIL and CSS still run. Visitors who prefer reduced
motion see the first phrase, still.
"""

from pathlib import Path
from xml.sax.saxutils import escape

PHRASES = [
    "Computer Science, UT Arlington '26",
    "Fixed income tech, Janus Henderson '25",
    "Software that shows its work",
    "Open to SWE, data, and fintech roles",
]

THEMES = {
    # Lavender on GitHub's dark background, violet on the light one (5.7:1).
    "dark": {"text": "#A78BFA", "cursor": "#7C3AED"},
    "light": {"text": "#6D28D9", "cursor": "#A78BFA"},
}

WIDTH, HEIGHT = 640, 44
FONT_SIZE = 20
CHAR_W = 12.0  # 0.6em, the advance width of common monospace fonts
TYPE_S = 0.075  # seconds per character typed
DELETE_S = 0.03  # seconds per character deleted
HOLD_S = 2.4  # pause on a finished phrase
GAP_S = 0.45  # pause on an empty line before the next phrase
BASELINE = 29

FONT = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"


def phrase_timeline(n):
    """(time, visible_chars) steps for one phrase, starting at t=0."""
    steps, t = [], 0.0
    for k in range(1, n + 1):
        t += TYPE_S
        steps.append((t, k))
    t += HOLD_S
    for k in range(n - 1, -1, -1):
        steps.append((t, k))
        t += DELETE_S
    t += GAP_S
    return steps, t


def build(theme):
    colors = THEMES[theme]
    timelines, offsets, total = [], [], 0.0
    for phrase in PHRASES:
        steps, length = phrase_timeline(len(phrase))
        timelines.append(steps)
        offsets.append(total)
        total += length

    def kt(t):
        return f"{t / total:.5f}"

    clips, texts, cursor_x, cursor_t = [], [], [], []
    for i, phrase in enumerate(PHRASES):
        width = len(phrase) * CHAR_W
        x0 = (WIDTH - width) / 2
        # Discrete steps: hidden until this phrase starts, hidden after it ends.
        times, values = [0.0], [0.0]
        start = offsets[i]
        if start > 0:
            times.append(start)
            values.append(0.0)
        for t, k in timelines[i]:
            times.append(start + t)
            values.append(k * CHAR_W)
            cursor_t.append(start + t)
            cursor_x.append(x0 + k * CHAR_W)
        times.append(total)
        values.append(0.0)

        clips.append(
            f'<clipPath id="c{i}"><rect x="{x0:.1f}" y="0" height="{HEIGHT}" width="0">'
            f'<animate attributeName="width" calcMode="discrete" dur="{total:.2f}s" '
            f'repeatCount="indefinite" keyTimes="{";".join(kt(t) for t in times)}" '
            f'values="{";".join(f"{v:.0f}" for v in values)}"/></rect></clipPath>'
        )
        texts.append(
            f'<text x="{x0:.1f}" y="{BASELINE}" textLength="{width:.0f}" '
            f'lengthAdjust="spacing" clip-path="url(#c{i})">{escape(phrase)}</text>'
        )

    first = PHRASES[0]
    first_w = len(first) * CHAR_W
    first_x = (WIDTH - first_w) / 2
    cursor_t = [0.0] + cursor_t + [total]
    cursor_x = [(WIDTH - len(PHRASES[0]) * CHAR_W) / 2] + cursor_x + [cursor_x[-1]]

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-labelledby="title">
<title id="title">{escape(" | ".join(PHRASES))}</title>
<style>
text {{ font-family: {FONT}; font-size: {FONT_SIZE}px; fill: {colors["text"]}; }}
.still {{ display: none; }}
@media (prefers-reduced-motion: reduce) {{
  .moving {{ display: none; }}
  .still {{ display: inline; }}
}}
</style>
<defs>{"".join(clips)}</defs>
<g class="moving">
{chr(10).join(texts)}
<rect y="9" width="2" height="25" rx="1" fill="{colors["cursor"]}">
<animate attributeName="x" calcMode="discrete" dur="{total:.2f}s" repeatCount="indefinite" keyTimes="{";".join(kt(t) for t in cursor_t)}" values="{";".join(f"{x:.1f}" for x in cursor_x)}"/>
<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.5;1" dur="1.1s" repeatCount="indefinite"/>
</rect>
</g>
<g class="still"><text x="{first_x:.1f}" y="{BASELINE}" textLength="{first_w:.0f}" lengthAdjust="spacing">{escape(first)}</text></g>
</svg>
"""


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "assets"
    out.mkdir(exist_ok=True)
    for theme in THEMES:
        path = out / f"typing-{theme}.svg"
        path.write_text(build(theme), encoding="utf-8")
        print(f"wrote {path.relative_to(out.parent)}")
