# Building the Mockup Kit

The kit in `assets/kit/` is a working mockup set of five screens: the Panel
skill's penguin dashboard on the Palmer penguins data. Copy it to
`mockups/src/` and change it rather than writing a generator from scratch.

## Contents

- [Files](#files)
- [Page conventions](#page-conventions)
- [Theme](#theme)
- [Primitives labels](#primitives-labels)
- [The Page shell](#the-page-shell)
- [Writing screens](#writing-screens)
- [Capturing](#capturing)

## Files

| File | What it holds | Change it? |
|---|---|---|
| `kit_base.py` | `APP`, `THEME`, `KINDS`, the page wrapper, the `Page` shell (`app`, `phone`), `menu()`, `bars()` | Set `APP`, `THEME` and `KINDS`; add shared pieces |
| `base.css` | MUI tokens, controls, cards, tables, the shell, menus, the mockup chrome | Rarely; put your styles in `extra.css` |
| `extra.css` | Optional, loaded after `base.css` | Create it for app-specific styles |
| `pages.py` | One function per screen, `PAGES`, `TITLES`, `PHONE` | Replace |
| `render.py` | Writes every page and `index.html` to the parent directory | No |
| `capture.py` | Light, dark and annotated shots; `--ref` for an existing app | No |
| `sheet.py` | `contact-sheet.png` from the light shots | No |

Run from `src/`: `python render.py && python capture.py && python sheet.py`.
`python capture.py 02a-foo 02b-bar` recaptures only those screens while you
iterate.

## Page conventions

Every page reads three query flags before the first paint:

- `?theme=light|dark` forces a theme; without it the OS preference wins. The
  page sets `data-theme` on `<html>` and the dark tokens hang off
  `:root[data-theme="dark"]`.
- `?png` hides the floating mockup switch for captures.
- `?annot` turns the Primitives overlay on.

The floating switch (bottom right) toggles the theme and Primitives and links
back to `index.html`. Fonts are Roboto, Roboto Mono and Material Symbols
Outlined from Google Fonts, as `panel.ui` uses them, so captures need network
access.

## Theme

`THEME` is the only colour input:

```python
THEME = {"primary": "#0072B5", "primary_dark": None, "header_color": "primary"}
```

Copy `primary` (and `primary_dark`, if the app sets one) from the app's
`theme_config["palette"]["primary"]["main"]`; `#0072B5` is `panel.ui`'s default.
`header_color` is the `Page` parameter: `"primary"` (a primary header in light
mode, a surface one in dark) or `"paper"`. `base.css` derives every tint with
`color-mix` from `--primary`, so nothing else changes when it does. See
[Theming Panel UI](../panel/theming-panel-ui.md) for the palette itself.

Neutral, success, warning and error tokens are MUI's defaults. If a screen
needs a colour, use a token; a hex in `pages.py` is a bug.

## Primitives labels

`P(name, kind="ui", at=None)` returns attributes for an element:

```python
f'<div class="field"{P("pn.ui.Select")}>...</div>'
f'<div{P(".hvplot.barh()", "plot", "br")}>{bars(rows)}</div>'
f'<div class="timeline"{P("Timeline (JSComponent)", "custom")}>...</div>'
```

With `?annot` the element gets a dashed outline in its kind's colour and a
label with `name`. `at` moves the label when it would cover another: `tl`
(top left), `bl` and `br` (bottom); the default is top right. For anything
else, add a rule on `.annot .<class>[data-p]::after` in `extra.css`.

`KINDS` maps each kind to its legend label and colour:

| Kind | Legend | Use for |
|---|---|---|
| `ui` | panel.ui | `pn.ui.*` components and the `Page` slots |
| `panel` | Panel | Panel classes with no `pn.ui` equivalent (`pn.pane.*`, `pn.indicators.*`) |
| `plot` | hvPlot / HoloViews | A plot, named by the call that makes it: `.hvplot.scatter(by="species")` |
| `custom` | custom component | Anything no shipped component draws: a `Viewer`, `JSComponent` or `ReactComponent` you'd write |

Name the thing an implementer would type: the class (`pn.ui.MultiChoice`),
the call (`.hvplot.line(x="date")`) or the slot (`Page sidebar`). Label
containers and their contents both: a KPI is "pn.ui.Number in a pn.ui.Card".

## The Page shell

The kit draws `pn.ui.Page`, so its regions are the `Page` slots:

```python
app(main, side="", rail_="", context="", actions="", overlay="")
```

- `main` is `Page(main=...)`.
- `side` fills `Page(sidebar=...)`, 320 px; the header gets the sidebar toggle.
- `rail_` is `rail([(label, icon), ...], on)`: `Page(rail=...)`, for apps with
  several views.
- `context` fills `Page(contextbar=...)` on the right, for details of a
  selection.
- `actions` is extra header items (`Page(header=...)`); the theme toggle is
  built in, as in `Page`.
- `overlay` is anything fixed above the page: a menu, a `pn.ui.Dialog`.

`phone(main, side="", drawer_open=False)` is the same `Page` at 390 px: the
sidebar moves behind the header's menu button, and `drawer_open=True` draws it
open over a scrim. Pass `phone=True` to `page()` and list phone screens in
`PHONE` so capture and sheet treat them as phones.

`menu(items, style=, p=)` draws an open menu at an absolute position: items are
`(icon, label, caption, class)` with `on` for the selected and `off` for
disabled ones, or `"-"` for a divider. `bars(rows)` draws a bar chart in the
theme's primary; replace it with SVG of whatever plot the app will draw.

## Writing screens

One function per screen, built from piece functions shared across screens
(the controls, a KPI row, a chart card), so a fix lands everywhere:

```python
def s02_island_open():
    pop = menu([("check", "All", "344 penguins", "on"), "-", ("", "Biscoe", "168"), ...],
               style="left:16px;top:300px", p=("pn.ui.Select menu", "ui"))
    return page("Island menu open", app(overview(), side=controls(open_=True)) + pop)

PAGES = {"01-overview": s01_overview, "02-island-menu": s02_island_open, "04a-phone": p04a_phone}
TITLES = {"01-overview": "Overview: KPIs, two breakdowns and the rows", ...}
PHONE = {"04a-phone"}
```

Keep the data as constants at the top of `pages.py`, with a comment saying
where the numbers come from. Copying the first rows of the real table, nulls
included, is better than tidying them: the mockup should show what users see.

Size things the way `panel.ui` renders them: a `Select` is 40 px tall, a
`Button` 36 px, the header 64 px, the sidebar 320 px. If a screen doesn't fit
1440 × 900, that is worth showing, not hiding by shrinking the fonts.

## Capturing

`capture.py` loads each page from `file://` with `?theme=…&png`, waits for the
fonts, and writes `shots/<name>-light.png`, `-dark.png` and, for light,
`-annotated.png`. Desktop pages use 1440 × 900 at scale 1, phone pages
390 × 844 at scale 2.

`capture.py --ref <url> <name>` screenshots a running app at both sizes into
`ref/<name>-desktop.png` and `ref/<name>-phone.png`. Serve it with
`panel serve app.py --address 127.0.0.1` and stop the server when done. For a
state you can't reach by URL, use the
[Playwright loop](../panel/iterating-on-panel-apps.md#screenshotting-with-playwright) to click there first and
save into `ref/` with the same naming.

`sheet.py` tiles the desktop light shots two per row, with the phones in a row
below, each labelled with its screen name.
