# Theming Panel UI

Theme a `panel.ui` app: the `theme_config` palette, typography, web fonts, shape, component overrides, icons, brand assets, and charts that match. For layout, `Page` and component gotchas, see [Using Panel UI](using-panel-ui.md), whose [Lookup](using-panel-ui.md#lookup) section says where to find `panel.ui` documentation.

## Contents

- [Styling Layers](#styling-layers)
- [Palette](#palette)
- [Typography](#typography)
- [Web Fonts](#web-fonts) — loading a webfont, and how to verify it loaded
- [Shape and Component Overrides](#shape-and-component-overrides)
- [Icons](#icons)
- [Brand Assets](#brand-assets)
- [Chart Theming](#chart-theming) — incl. [plot fonts](#plot-fonts-the-page-restyles-bokeh-text)
- [Complete Themed Example](#complete-themed-example)
- [Deep Dives](#deep-dives) — theming API guidance

## Styling Layers

| Layer | Scope | Use |
|-------|-------|-----|
| `theme_config` | Global (flows to children) | App-wide palette, typography, shape, component defaults |
| `sx` | Local instance | One-off styling, nested selectors, dark/light mode overrides |
| `styles` | Local instance | Outer container box (spacing, borders, backgrounds) |
| `stylesheets` | Local instance | Classic Panel internals via CSS selectors |

### sx Examples

```python
# Basic styling
pn.ui.Button(label="Custom", sx={"color": "white", "backgroundColor": "black"})

# Hover states
pn.ui.Button(sx={"&:hover": {"backgroundColor": "gray"}})

# Dark/light mode overrides: the mui-dark class sits on an ancestor, not the styled root
pn.ui.Button(sx={".mui-dark &:hover": {"backgroundColor": "orange"}})

# Target nested MUI parts
pn.ui.FloatSlider(sx={"& .MuiSlider-thumb": {"borderRadius": 0}})
```

## Palette

Each color category has four tokens: `main`, `light`, `dark`, `contrastText`. Only `main` is required; others auto-compute. Colors must be hex, `rgb()` or `hsl()` strings: MUI's color parser throws on CSS names like `"teal"` and the Page fails to render.

```python
theme_config = {
    "palette": {
        "primary": {"main": "#6200ea"},
        "secondary": {"main": "#03dac6"},
        "error": {"main": "#b00020"},
    }
}
```

The same token paths work as `sx` values (`sx={"color": "text.secondary", "bgcolor": "background.paper"}`), which keeps one-off colours theme- and dark-mode-aware instead of hardcoding hex. The full token list is in [MUI's palette docs](https://mui.com/material-ui/customization/palette/).

### Accessibility

```python
theme_config = {
    "palette": {
        "contrastThreshold": 4.5,  # WCAG 2.1 compliance (default: 3)
        "tonalOffset": 0.2,        # Light/dark variant shift
        "primary": {"main": "#3f50b5"},
    }
}
```

## Typography

Declare the whole type scale once in `theme_config["typography"]`, in **rem**, and reference
it by variant name. Don't scatter `font-size` px into `sx` or hand-written HTML.

```python
SANS = "system-ui, -apple-system, 'Segoe UI', Roboto, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

TYPOGRAPHY = {
    "fontFamily": SANS,
    "fontSize": 14,                  # base, in px; everything else in rem
    "h6": {"fontSize": "1.05rem", "fontWeight": 600},
    "caption": {"fontSize": "0.78rem", "lineHeight": 1.6},
    "overline": {"fontSize": "0.68rem", "fontWeight": 600, "letterSpacing": "0.09em"},
    # Custom variants are allowed alongside the built-in thirteen.
    "kpi": {"fontFamily": MONO, "fontSize": "1.6rem", "fontWeight": 600,
            "fontVariantNumeric": "tabular-nums", "whiteSpace": "nowrap"},
}
pn.ui.Typography(f"{value:,.0f}", variant="kpi")
```

- **rem, never px or pt.** MUI sizes in rem so a reader who raises their browser's default
  font size scales the whole app; hardcoded px ignores them, and `pt` is a print unit that
  has no business here. Keys use camelCase (`fontVariantNumeric`), not CSS hyphens.
- **Custom variants make mono semantic.** Adding a `kpi`/`data` variant says "this is a
  machine reading" once, instead of repeating `font-family: MONO` inline. Keep mono for
  measured values, IDs and timestamps only — putting it on *labels* and prose spends the
  signal and makes the page read like a terminal.
- **Mono is wider per character.** A nine-digit figure at 1.9rem wraps mid-number
  (`3,350,6 / 55`) inside a `Grid` card and takes that card's height with it. Add
  `"whiteSpace": "nowrap"` to any numeric variant, and `sx={"height": "100%"}` plus a
  `minHeight` on sibling cards so one two-line label can't unlevel the row.
- **`overline` uppercases and tracks out**, so the same words need noticeably more width
  than they did at `caption` size — re-check any `width=` you set for a label.

### Variants

`h1`–`h6`, `subtitle1/2`, `body1/2`, `button`, `caption`, `overline`, plus any custom key
you add. Set `"h3": None` to disable one.

## Web Fonts

**`theme_config["fontFamily"]` only *selects* a family — it never *delivers* one.** Naming
`"IBM Plex Sans, sans-serif"` in a theme is not loading it, and CSS font fallback is silent:
the page renders in the fallback and looks entirely deliberate. This is the single easiest
way to ship a "custom typography" app that has no custom typography at all.

**Load it into the document head with `css_files`.** Either app-wide or per Page works:

```python
FONT_CSS = "https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;600&display=swap"
pn.extension(css_files=[FONT_CSS])
# or: page = pn.ui.Page(...); page.config.css_files.append(FONT_CSS)
```

`@font-face` rules registered in the document are visible inside every component's shadow
root, so the theme's `fontFamily` then resolves. What does **not** work is loading the font
*inside* a component: a per-component `stylesheets=[url]` (or an `@import` in one) lands in that
component's shadow root, and browsers ignore `@font-face` declared there. `pn.config.raw_css`
is copied into every component's shadow root too, so an `@import url(...)` there fails the same
way.

**Verify before believing it.** In the browser console (or Playwright `page.evaluate`),
`document.fonts.check("16px 'IBM Plex Sans'")` must be `true` and the matching
`[...document.fonts]` entries must show `status: "loaded"`. Or render the target family next to
a control that is certain to exist and compare the letterforms:

```python
pn.pane.HTML("""
<div style="font-size:30px">
  <div style="font-family:'IBM Plex Sans',sans-serif">Plex Sans — Rag 138</div>
  <div style="font-family:Helvetica,Arial,sans-serif">Helvetica — Rag 138</div>
</div>""")
```

If the two lines are identical, the font did not load.

**Prefer system stacks unless a brand face is required.** For a dashboard the design work is
done by the *contrast* between a sans for prose and a mono for data — not by one specific
typeface. A system stack delivers that with no network request, no flash of unstyled text, and
no chance that a customer's proxy blocks `fonts.googleapis.com` mid-demo. If a brand face is
genuinely required, load it as above (self-host it for offline or locked-down deployments) and
confirm with one of the checks rather than assuming.

### Responsive Typography

```python
pn.ui.Typography("Responsive", sx={
    "fontSize": "1.2rem",
    "@media (min-width: 600px)": {"fontSize": "1.5rem"},
    "@media (min-width: 900px)": {"fontSize": "2.4rem"},
})
```

## Shape and Component Overrides

`shape.borderRadius` sets the corner radius for every component. `components` restyles every
instance of an MUI component, keyed by its MUI name (`MuiButton`, `MuiPaper`), not the Panel class
name, with `defaultProps` for prop defaults and `styleOverrides` for CSS per slot:

```python
theme_config = {
    "shape": {"borderRadius": 8},
    "components": {
        "MuiButton": {
            "defaultProps": {"disableRipple": True},
            "styleOverrides": {"root": {"textTransform": "none"}},
        },
    },
}
```

Prefer this over repeating the same `sx` on every instance. Slot names and variant-scoped
overrides follow [MUI's theme components docs](https://mui.com/material-ui/customization/theme-components/).

## Icons

Use Material Icons from [fonts.google.com/icons](https://fonts.google.com/icons?icon.set=Material+Icons).

### Icon Parameter

Buttons and some widgets accept `icon` directly:

```python
pn.ui.Button(label="Save", icon="save")
pn.ui.Button(label="Delete", icon="delete_outlined")  # Outlined variant
pn.ui.IconButton(icon="settings")
```

### Token Syntax in Labels

Embed icons in text with `:material/icon_name:`:

```python
pn.ui.Select(options=["Zoom :material/zoom:", "Pan :material/pan_tool:"])
pn.ui.Button(label="Warning :material/warning@color=warning:")
```

Token options: `@size=large`, `@color=warning`, `@variant=outlined`.

### HTML/Markdown

```python
pn.ui.Typography('<span class="material-icons">lightbulb</span> Idea')
```

## Brand Assets

### Logo and Favicon

```python
pn.ui.Page.logo = "/path/to/logo.png"
pn.ui.Page.favicon = "/path/to/favicon.ico"
pn.ui.Page(meta_name="My App")

# Kiosk / wall-screen dashboard: fixed dark theme, no toggle, reload every 2s.
# theme= and meta_refresh= are constructor aliases for dark_theme and meta=Meta(refresh=...).
pn.ui.Page(title="Monitor", main=[...], theme="dark", theme_toggle=False, meta_refresh="2")
```

### Custom CSS

`pn.config.raw_css` is copied into every component's shadow root, so it *can* reach MUI
internals, but it is a global hammer keyed to generated class names. Style components with
`theme_config` or `sx`, and load webfonts with `css_files` ([Web Fonts](#web-fonts)).

### Component Defaults

```python
pn.pane.Image.stylesheets = ["img {border-radius: 8px}"]
pn.widgets.Tabulator.param.theme.default = "materialize"
pn.ui.Button.param.disable_elevation.default = True
```

## Chart Theming

Plots auto-theme under `pn.ui.Page` or `pn.ui.ThemeToggle`: colours, and the typography font
for axis, title and legend text. See [Plot Fonts](#plot-fonts-the-page-restyles-bokeh-text).

### Categorical Palette

```python
primary = "#6200ea"
colors = pn.ui.theme.generate_palette(primary, n_colors=8)

df.hvplot.scatter(x="x", y="y", color="category", cmap=colors)
```

### Continuous Colormap

```python
cmap = pn.ui.theme.linear_gradient("#ffffff", "#6200ea", n=256)
```

### Plot Fonts: the Page restyles Bokeh text

Under `pn.ui.Page` the browser restyles every Bokeh axis, title, legend and colorbar after
render: text takes `theme_config["typography"]["fontFamily"]` at theme-relative sizes and theme
colours, and axis lines and ticks follow the chart style. That overrides whatever Python set on
those models: `fontsize=`/`fontscale=` opts, a `hooks` function setting `axis_label_text_font`,
and a theme on `hv.renderer("bokeh")` (which the HoloViews pane ignores anyway). So charts match
the page's typeface for free, and per-plot font tweaks silently do nothing.

To style them differently, set a Bokeh theme on the session document; the Page leaves every model
type named in it alone:

```python
from bokeh.themes import Theme

SANS, MONO = "system-ui, sans-serif", "ui-monospace, monospace"

if pn.state.curdoc:
    pn.state.curdoc.theme = Theme(json={"attrs": {
        "Axis": {"axis_label_text_font": SANS, "major_label_text_font": MONO},
        "Title": {"text_font": SANS, "text_font_size": "1.1em"},
    }})
```

Do this at module level of the served script (`pn.state.curdoc` is `None` outside a server
session). A type you name gives up *all* of the Page's styling, including its dark-mode text
colours, so name only the types you need and set their colours too if the app toggles themes.
Outside a Page, Bokeh keeps its own defaults and `hooks` or `fontsize` opts work as usual. Text
glyphs (`hv.Text`, `hv.Labels`) are never restyled.

Keep the Bokeh stacks short (`"system-ui, sans-serif"`) — these become a canvas `font`
string, not a CSS declaration. `pn.widgets.Tabulator` is a Bokeh widget too, so its
`"materialize"` theme font is likewise independent of `theme_config`; closing that gap needs
CSS on the widget, not a theme key.

## Complete Themed Example

```python
import panel as pn

pn.extension(css_files=["https://fonts.googleapis.com/css2?family=Montserrat:wght@400;600&display=swap"])

THEME = {
    "light": {
        "palette": {
            "primary": {"main": "#4099da"},
            "secondary": {"main": "#644c76"},
        },
        "typography": {
            "fontFamily": "Montserrat, sans-serif",
            "fontSize": 14,
        },
        "shape": {"borderRadius": 8},
    },
    "dark": {
        "palette": {
            "primary": {"main": "#64b5f6"},
            "secondary": {"main": "#9575cd"},
        },
        "typography": {
            "fontFamily": "Montserrat, sans-serif",
            "fontSize": 14,
        },
        "shape": {"borderRadius": 8},
    },
}

pn.ui.Page(
    title="Branded App",
    theme_config=THEME,
    sidebar=[pn.ui.Button(label="Action", icon="bolt", color="primary")],
    main=[pn.ui.Typography("Welcome", variant="h4")],
).servable()
```

## Deep Dives

`panel.ui` exposes the Material UI components through a stable Panel namespace. Its theming options use Material UI theme configuration: `palette`, `typography`, `shape`, and `components`. Consult the `Page`, `MaterialUIDesign`, and component API references for the installed Panel version rather than reaching into the implementation package.
