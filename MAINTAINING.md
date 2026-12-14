# Maintaining this profile

How the profile README is put together, and how to change it.

## Layout

```
Aweksha/
├── README.md                     The profile itself
├── MAINTAINING.md                This guide
├── assets/
│   ├── header.svg                Banner: name, subtitle, constellation
│   ├── footer.svg                Closing wave
│   ├── typing-light.svg          Typing line for light mode (generated)
│   └── typing-dark.svg           Typing line for dark mode (generated)
├── scripts/
│   └── build_typing_svg.py       Regenerates the two typing SVGs
└── .github/workflows/
    └── snake.yml                 Draws the contribution snake once a day
```

The snake SVGs are not in `main`. The workflow writes them to a separate
`output` branch so daily updates never clutter your commit history.

## First-time setup

1. Push these files to the `main` branch of the `Aweksha/Aweksha` repository.
2. On GitHub, open the repository, then **Actions**. If GitHub asks, click
   **I understand my workflows, go ahead and enable them**.
3. Click **Contribution snake** in the left sidebar, then **Run workflow**,
   then the green **Run workflow** button. It takes about a minute.
4. When the run shows a green check, an `output` branch exists and the snake
   appears on your profile. After that it refreshes every day on its own.

If the run fails with a permissions error, open **Settings → Actions → General →
Workflow permissions**, choose **Read and write permissions**, save, and run it again.

## Common edits

**Text and projects.** Edit `README.md` directly. Each project is one table cell:
a heading link, a short description, an italic tech line, and links.
Keep the table at two cells per row.

**Typing phrases.** Edit `PHRASES` in `scripts/build_typing_svg.py`, then run:

```bash
python3 scripts/build_typing_svg.py
```

Keep each phrase under about 45 characters so it fits on one line.
Commit both generated files. Also update the `alt` text on the typing image in
`README.md` to match, since screen readers read that instead.

**Banner text.** Open `assets/header.svg` and edit the three `<text>` lines near
the bottom. Update the `<title>`, the `<desc>`, and the README `alt` text to match.

**Contact links.** The Portfolio, Email, and LinkedIn badges appear twice: under
the typing line and in "Let's talk". Change both when a link changes.

## Colors

| Role | Hex |
| --- | --- |
| Midnight background | `#0D0B1E` |
| Deep space purple | `#1E163D` |
| Indigo | `#312E81` |
| Violet | `#7C3AED` |
| Soft lavender | `#A78BFA` |
| Starlight white | `#EDE9FE` |

Where each color is used:

- **SVGs:** search and replace the hex values in `assets/`. For the typing line,
  change `THEMES` in the script and run it again.
- **Badges:** the color comes right after the label in each shields.io URL,
  for example `.../badge/Python-312E81`. `labelColor` sets the left half.
- **Stats cards:** the `bg_color`, `border_color`, `title_color`, `text_color`
  and `icon_color` parameters, without `#`. Each card has a dark version
  (`<source>`) and a light version (`<img>`).
- **Snake:** `color_snake` and `color_dots` in `.github/workflows/snake.yml`.
  `color_dots` takes exactly five colors, from no contributions to the most.

Lavender (`#A78BFA`) is too light for text on a white page, so light-mode
text uses violet `#6D28D9` instead.

## If a service goes down

- **Stats cards** come from the public github-readme-stats server, which is
  sometimes rate-limited. If they show an error, you can deploy your own copy
  for free on Vercel (see github.com/anuraghazra/github-readme-stats) and
  replace `github-readme-stats.vercel.app` in the URLs. You can also delete the
  "On GitHub" stats `<p>` block. The rest of the page doesn't depend on it.
- **Badges** come from shields.io. If they ever fail, the alt text still shows
  each skill's name.
- **Everything else** (banner, typing line, footer, snake) is served from this
  repository, so it keeps working without any outside service.

## Checklist after a change

- [ ] The profile renders in both light and dark mode (GitHub **Settings → Appearance**).
- [ ] It reads well on a phone, or with the browser window narrowed.
- [ ] Every link opens the right page, and no `YOUR-HANDLE`-style placeholder is showing.
- [ ] Every image has meaningful `alt` text.
- [ ] No em dashes, no invented facts.
