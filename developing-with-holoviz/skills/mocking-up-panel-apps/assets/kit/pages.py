"""The screens of a worked example: the Panel skill's penguin dashboard. Replace them with your app's.

Every number is counted from the Palmer penguins data (344 rows) as hvplot.sampledata.penguins("pandas")
loads it. Use your own data the same way; never make figures up.
"""

from kit_base import P, app, bars, menu, ms, page, phone

SPECIES = [("Adelie", 152), ("Gentoo", 124), ("Chinstrap", 68)]
ISLANDS = [("Biscoe", 168), ("Dream", 124), ("Torgersen", 52)]
COLUMNS = [
    "species",
    "island",
    "bill_length_mm",
    "bill_depth_mm",
    "flipper_length_mm",
    "body_mass_g",
    "sex",
    "year",
]
ROWS = [
    ("Adelie", "Torgersen", "39.1", "18.7", "181", "3,750", "male", "2007"),
    ("Adelie", "Torgersen", "39.5", "17.4", "186", "3,800", "female", "2007"),
    ("Adelie", "Torgersen", "40.3", "18.0", "195", "3,250", "female", "2007"),
    ("Adelie", "Torgersen", "", "", "", "", "", "2007"),
    ("Adelie", "Torgersen", "36.7", "19.3", "193", "3,450", "female", "2007"),
]


def controls(species=("Adelie", "Chinstrap", "Gentoo"), island="All", open_=False):
    chips = "".join(f'<span class="chip on">{s}{ms("cancel", "s16")}</span>' for s in species)
    return (
        '<p class="t2" style="margin:0">Size measurements of three penguin species on three islands '
        "in the Palmer Archipelago, Antarctica.</p>"
        f'<div class="field tall"{P("pn.ui.MultiChoice", "ui")}><label>Species</label><span class="chips">{chips}</span></div>'
        f'<div class="field{" focus" if open_ else ""}"{P("pn.ui.Select", "ui")}><label>Island</label>{island} {ms("arrow_drop_down")}</div>'
    )


def kpis(n="344", species="3", mass="4,202 g"):
    def one(label, value):
        return f'<div class="card kpi s4"{P("pn.ui.Number in a pn.ui.Card", "ui")}><div class="cap">{label}</div><div class="num">{value}</div></div>'

    return one("Penguins", n) + one("Species", species) + one("Mean body mass", mass)


def chart(title, rows, width=460):
    return (
        f'<div class="card s6"{P("pn.ui.Card", "ui", "tl")}><h3>{title}</h3><div class="cap" style="margin-bottom:12px">Count of penguins</div>'
        f'<div{P(".hvplot.barh()", "plot", "br")}>{bars(rows, width=width)}</div></div>'
    )


def table(rows=ROWS, cols=COLUMNS):
    num = [c.endswith(("_mm", "_g", "year")) for c in cols]
    head = "".join(f'<th class="{"n" if n else ""}">{c}</th>' for c, n in zip(cols, num))
    body = "".join(
        "<tr>"
        + "".join(
            f'<td class="{"n" if n else ""}">{v or "<span class=t3>NaN</span>"}</td>'
            for v, n in zip(r, num)
        )
        + "</tr>"
        for r in rows
    )
    return f'<div class="card s12"{P("pn.ui.Tabulator", "ui", "tl")}><table class="tbl"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def overview():
    return f'<div class="grid">{kpis()}{chart("Penguins by species", SPECIES)}{chart("Penguins by island", ISLANDS)}{table()}</div>'


def s01_overview():
    return page("Overview", app(overview(), side=controls()))


def s02_island_open():
    pop = menu(
        [
            ("check", "All", "344 penguins", "on"),
            "-",
            ("", "Biscoe", "168"),
            ("", "Dream", "124"),
            ("", "Torgersen", "52"),
        ],
        style="left:16px;top:300px",
        p=("pn.ui.Select menu", "ui"),
    )
    return page("Island menu open", app(overview(), side=controls(open_=True)) + pop)


def s03_no_match():
    alert = (
        f'<div class="alert s12"{P("pn.ui.Alert", "ui")}>{ms("info")}<div><b>No penguins match.</b> '
        "Chinstrap penguins were only recorded on Dream. Pick Dream, or add another species.</div></div>"
    )
    main = f'<div class="grid">{kpis("0", "0", "–")}{alert}</div>'
    return page("No match", app(main, side=controls(("Chinstrap",), "Biscoe")))


def p04a_phone():
    main = (
        '<div class="grid" style="grid-template-columns:1fr 1fr 1fr;gap:8px">'
        + kpis().replace("card kpi s4", "card kpi")
        + "</div>"
        + f'<div class="card"><h3>Penguins by species</h3><div{P(".hvplot.barh()", "plot", "br")}>{bars(SPECIES, width=360, label_w=80)}</div></div>'
        + f'<div class="card"><h3>Penguins by island</h3>{bars(ISLANDS, width=360, label_w=80)}</div>'
    )
    return page("Phone", phone(main, side=controls()), phone=True)


def p04b_phone_sidebar():
    return page("Phone, sidebar open", phone("", side=controls(), drawer_open=True), phone=True)


PAGES = {
    "01-overview": s01_overview,
    "02-island-menu": s02_island_open,
    "03-no-match": s03_no_match,
    "04a-phone": p04a_phone,
    "04b-phone-sidebar": p04b_phone_sidebar,
}
TITLES = {
    "01-overview": "Overview: KPIs, two breakdowns and the rows",
    "02-island-menu": "The island filter open, with counts",
    "03-no-match": "A filter that matches nothing (Chinstrap on Biscoe)",
    "04a-phone": "Phone: the overview at 390 px",
    "04b-phone-sidebar": "Phone: the sidebar as a drawer",
}
PHONE = {"04a-phone", "04b-phone-sidebar"}
