"""Shell for static mockups of a panel.ui app: the page, theme, Primitives labels and the pn.ui.Page slots.

Copy this directory to <mockups>/src/, set APP, THEME and KINDS for your app, and write the screens in pages.py.
"""

from pathlib import Path

SRC = Path(__file__).parent
OUT = SRC.parent
CSS = "".join((SRC / f).read_text() for f in ("base.css", "extra.css") if (SRC / f).exists())

APP = "Penguin Explorer"

# The app's theme_config palette: copy primary.main (and the dark one, if set) from it. Without a
# theme_config, panel.ui's default primary is #0072B5. None derives the dark primary from the light one.
# header_color is pn.ui.Page's: "primary" (the default) or "paper".
THEME = {"primary": "#0072B5", "primary_dark": None, "header_color": "primary"}

# What each element would be built with. Keys go in P(..., kind); the colours are mockup chrome.
KINDS = {
    "ui": ("panel.ui", "#455A64"),
    "panel": ("Panel", "#1565C0"),
    "plot": ("hvPlot / HoloViews", "#2E7D32"),
    "custom": ("custom component", "#8E24AA"),
}

FONTS = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link href="https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700&family=Roboto+Mono:wght@400;500&display=swap" rel="stylesheet">'
    '<link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@20..24,400,0..1,0&display=block" rel="stylesheet">'
)

# ?theme=light|dark forces a theme, ?png hides the mockup switch for captures, ?annot turns on Primitives.
HEAD_JS = """(function(){var q=new URLSearchParams(location.search),r=document.documentElement;
r.dataset.theme=q.get('theme')||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');
if(q.has('png'))r.classList.add('png');if(q.has('annot'))r.classList.add('annot');})();
function toggleTheme(){var r=document.documentElement;r.dataset.theme=r.dataset.theme==='dark'?'light':'dark';}
function toggleAnnot(){document.documentElement.classList.toggle('annot');}"""


def theme_css():
    light = THEME["primary"]
    dark = THEME["primary_dark"] or f"color-mix(in oklab, {light} 55%, white)"
    kinds = "".join(
        f'[data-k="{k}"]{{--pk:{c}}} .plegend i.k-{k}{{background:{c}}}'
        for k, (_, c) in KINDS.items()
    )
    return (
        f":root{{--primary:{light};--on-primary:#fff}}"
        f':root[data-theme="dark"]{{--primary:{dark};--on-primary:color-mix(in oklab, {light} 30%, black)}}{kinds}'
    )


def legend():
    items = "".join(f'<span><i class="k-{k}"></i>{label}</span>' for k, (label, _) in KINDS.items())
    return f'<div class="plegend" aria-hidden="true"><b>Built with</b>{items}</div>'


def ms(name, cls=""):
    """A Material Symbols icon, the icon set panel.ui uses."""
    return f'<span class="ms {cls}" aria-hidden="true">{name}</span>'


def P(name, kind="ui", at=None):
    """Annotation attributes naming what an element is built with; `at` moves the label (tl, bl, br)."""
    pos = f' data-at="{at}"' if at else ""
    return f' data-p="{name}" data-k="{kind}"{pos}'


def page(title, body, phone=False):
    cls = ' class="phone"' if phone else ""
    return f"""<!doctype html>
<html lang="en"{cls}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>{FONTS}<script>{HEAD_JS}</script><style>{CSS}{theme_css()}</style></head>
<body>{body}{legend()}
<div class="mock-switch">Mockup <button class="btn sm" onclick="toggleTheme()">Light / dark</button><button class="btn sm" onclick="toggleAnnot()">Primitives</button><a href="index.html">All screens</a></div>
</body></html>"""


# ---------------------------------------------------------------- pn.ui.Page


def header(actions="", menu_button=True):
    """The Page header: sidebar toggle, title, your header items, and the built-in theme toggle."""
    burger = (
        f'<button class="ib" aria-label="Toggle sidebar">{ms("menu")}</button>'
        if menu_button
        else ""
    )
    return (
        f'<header class="hdr {THEME["header_color"]}"{P("pn.ui.Page header", "ui", "bl")}>{burger}'
        f'<span class="brand">{APP}</span><span class="grow"></span>{actions}'
        f'<button class="ib" aria-label="Toggle theme">{ms("dark_mode")}</button></header>'
    )


def rail(items, on):
    """Page(rail=[...]): icon buttons down the left edge, for apps with several views."""
    links = "".join(
        f'<a class="{"on" if n == on else ""}"><span class="pill">{ms(i, "fill" if n == on else "")}</span>{n}</a>'
        for n, i in items
    )
    return f'<nav class="rail" aria-label="Views"{P("Page rail", "ui", "bl")}>{links}</nav>'


def sidebar(content):
    return f'<aside class="sidebar"{P("Page sidebar", "ui", "bl")}>{content}</aside>'


def contextbar(content):
    return f'<aside class="contextbar"{P("Page contextbar", "ui", "bl")}>{content}</aside>'


def app(main, side="", rail_="", context="", actions="", overlay=""):
    """A desktop pn.ui.Page: header, then rail, sidebar, main and contextbar, each optional but main."""
    body = f'{rail_}{sidebar(side) if side else ""}<main class="main">{main}</main>{contextbar(context) if context else ""}'
    return f'<div class="app">{header(actions, menu_button=bool(side))}<div class="body">{body}</div></div>{overlay}'


def phone(main, side="", drawer_open=False):
    """The same Page at phone width: the sidebar becomes a drawer behind the header's menu button."""
    drawer = ""
    if side and drawer_open:
        drawer = f'<div class="scrim"></div><aside class="pdrawer"{P("Page sidebar as a drawer", "ui")}>{side}</aside>'
    return f'<div class="papp">{header(menu_button=bool(side))}<main class="pmain">{main}</main>{drawer}</div>'


# ---------------------------------------------------------------- pieces


def menu(items, style="", p=None):
    """An open menu: items are (icon, label[, caption[, class]]) or "-" for a divider; class is on or off."""
    rows = []
    for it in items:
        if it == "-":
            rows.append("<hr>")
            continue
        icon, label, *rest = it
        sub = f"<small>{rest[0]}</small>" if rest and rest[0] else ""
        cls = rest[1] if len(rest) > 1 else ""
        rows.append(
            f'<div class="mi {cls}">{ms(icon)}<span class="mt"><span>{label}</span>{sub}</span></div>'
        )
    a = P(*p) if p else ""
    return f'<div class="menu" role="menu" style="{style}"{a}>{"".join(rows)}</div>'


def bars(rows, width=560, bar_h=22, gap=10, label_w=90):
    """A horizontal bar chart as SVG from (label, value) rows, in the theme's primary."""
    top = max(v for _, v in rows)
    h = len(rows) * (bar_h + gap)
    out = []
    for i, (label, v) in enumerate(rows):
        y = i * (bar_h + gap)
        w = (width - label_w - 60) * v / top
        out.append(
            f'<text x="0" y="{y + bar_h * 0.7}" class="vl">{label}</text>'
            f'<rect x="{label_w}" y="{y}" width="{w:.1f}" height="{bar_h}" rx="3" class="vb"/>'
            f'<text x="{label_w + w + 6:.1f}" y="{y + bar_h * 0.7}" class="vv">{v:,}</text>'
        )
    return f'<svg class="viz" viewBox="0 0 {width} {h}" role="img">{"".join(out)}</svg>'
