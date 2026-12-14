# Maintaining this profile

How the profile README is put together, and how to change it.

## Layout

```
Aweksha/
├── README.md                     The profile
├── MAINTAINING.md                This guide
├── assets/                       Generated SVGs (commit them, never hand-edit)
│   ├── hero.svg                  Banner: name, planet, orbiting moon
│   ├── typing.svg                Typing line under the banner
│   ├── highlights.svg            GPA, degree, internship, interests tiles
│   ├── tech.svg                  Technology logos in three groups
│   ├── divider.svg, star.svg     Section ornaments
│   ├── footer.svg                Closing card
│   ├── projects/*.svg            Framed project screenshots
│   └── social/*.svg              LinkedIn, Portfolio, Email buttons
├── scripts/
│   ├── build_assets.py           Builds everything in assets/
│   └── screenshots/*.jpg         Source screenshots (960 x 600)
└── .github/workflows/snake.yml   Contribution snake, daily
```

The snake SVGs are not in `main`. The workflow writes them to the `output`
branch once a day, and you can also run it from **Actions → Contribution snake → Run workflow**.

## Changing anything visual

All text, colors, and logos shown inside images live at the top of
`scripts/build_assets.py`: `TYPING`, `HIGHLIGHTS`, `TECH`, `SOCIAL`,
`FOOTER_LINE`, and the palette. Edit them, then rebuild:

```bash
python3 -m venv .venv && .venv/bin/pip install fonttools brotli   # first time only
.venv/bin/python scripts/build_assets.py
```

The first run downloads the fonts (Newsreader and Geist, SIL Open Font
License) and logo tiles into `scripts/.cache/`, which git ignores. Commit the
changed files in `assets/`. When you change text that an image shows, update
that image's `alt` text in `README.md` to match.

**Banner text:** the `hello`, `name`, and `subtitle` lines in `hero()`.

**A logo:** add `(id, "Label")` to a group in `TECH`. The id is a
[Skill Icons](https://skillicons.dev) id. For a logo Skill Icons lacks, add it
to `LOCAL_ICONS` with its [Simple Icons](https://simpleicons.org) slug and
brand color.

**A project screenshot:** save a 960 x 600 JPEG of the live site as
`scripts/screenshots/<name>.jpg`, add a `screenshot(...)` line in `main()`,
and rebuild. PREDIXA has a title card instead of a screenshot because it has no
public deployment. To replace it, add `scripts/screenshots/predixa.jpg` and
switch its line in `main()` from `cover(...)` to `screenshot(...)`.

**Project text and links:** edit the table in `README.md` directly.

## Design rules this follows

- Images that sit on their own dark surface (banner, typing line, tiles, tech
  panel, buttons, footer) have one version. They read well on both light and
  dark pages, so they can never fall out of sync with the viewer's theme.
- Only the snake uses `<picture>` light and dark versions. If you add another
  `<picture>`, never put a comma in a `srcset` URL. GitHub splits `srcset` at
  commas, which silently drops everything after the first one. Write `%2C` instead.
- Two or three animations at most: the typing line, the banner's moon, and
  the snake. All of them respect "reduce motion" settings.

## Checklist after a change

- [ ] Preview in light and dark mode (GitHub **Settings → Appearance**).
- [ ] Narrow the browser window, or open the profile on a phone.
- [ ] Every image loads, every link opens the right page.
- [ ] Every image has meaningful `alt` text that matches what it shows.
- [ ] No em dashes, no invented facts.
