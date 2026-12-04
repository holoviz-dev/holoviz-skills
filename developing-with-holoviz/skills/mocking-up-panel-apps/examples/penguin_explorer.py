"""
The penguin dashboard built from the mocking-up-panel-apps kit's worked example.

Each element is the component its Primitives label names in the mockup:
pn.ui.Page with a sidebar of a pn.ui.MultiChoice and a pn.ui.Select, KPIs
as pn.ui.Number in pn.ui.Card, two .hvplot.barh() charts in cards, a
pn.ui.Tabulator of the rows, and a pn.ui.Alert for a filter that matches
nothing (Chinstrap on Biscoe).

Run: panel serve examples/penguin_explorer.py --dev --show
"""

import holoviews as hv
import hvplot.pandas  # noqa
import panel as pn
import param

pn.extension("tabulator", throttled=True)

penguins = hvplot.sampledata.penguins("pandas")
SPECIES = sorted(penguins["species"].unique())
ISLANDS = ["All", *sorted(penguins["island"].unique())]


class PenguinExplorer(pn.viewable.Viewer):
    species = param.ListSelector(default=SPECIES, objects=SPECIES)
    island = param.Selector(default="All", objects=ISLANDS)

    def __init__(self, **params):
        super().__init__(**params)
        with pn.config.set(sizing_mode="stretch_width"):
            sidebar = pn.ui.Column(
                pn.ui.Typography(
                    "Size measurements of three penguin species on three islands "
                    "in the Palmer Archipelago, Antarctica."
                ),
                pn.ui.MultiChoice.from_param(self.param.species, label="Species"),
                pn.ui.Select.from_param(self.param.island, label="Island"),
            )
            kpis = pn.ui.Row(
                self._kpi("Penguins", self._count),
                self._kpi("Species", self._n_species),
                self._kpi("Mean body mass", self._mass, "{value:,.0f} g"),
            )
            charts = pn.ui.Row(
                self._chart("Penguins by species", self._by_species),
                self._chart("Penguins by island", self._by_island),
                visible=self._has_rows,
            )
            table = pn.ui.Tabulator(
                self._filtered,
                show_index=False,
                page_size=10,
                pagination="local",
                formatters={"year": {"type": "plaintext"}},
                visible=self._has_rows,
            )
            alert = pn.ui.Alert(
                object="**No penguins match.** Pick another island, or add another species.",
                severity="info",
                visible=self._no_rows,
            )
        self._page = pn.ui.Page(
            title="Penguin Explorer",
            sidebar=[sidebar],
            main=[pn.ui.Column(kpis, alert, charts, table, margin=10)],
        )

    @staticmethod
    def _kpi(label, value, fmt="{value:,.0f}"):
        return pn.ui.Card(
            pn.ui.Number(name=label, value=value, format=fmt, font_size="30px", title_size="13px"),
            hide_header=True,
        )

    @staticmethod
    def _chart(title, plot):
        return pn.ui.Card(pn.pane.HoloViews(hv.DynamicMap(plot)), title=title, collapsible=False)

    @param.depends("species", "island")
    def _filtered(self):
        df = penguins[penguins["species"].isin(self.species)]
        return df if self.island == "All" else df[df["island"] == self.island]

    @param.depends("species", "island")
    def _count(self):
        return len(self._filtered())

    @param.depends("species", "island")
    def _has_rows(self):
        return self._count() > 0

    @param.depends("species", "island")
    def _no_rows(self):
        return self._count() == 0

    @param.depends("species", "island")
    def _n_species(self):
        return self._filtered()["species"].nunique()

    @param.depends("species", "island")
    def _mass(self):
        return self._filtered()["body_mass_g"].mean()

    @param.depends("species", "island")
    def _by_species(self):
        counts = self._filtered()["species"].value_counts(ascending=True).rename("count")
        return counts.hvplot.barh(responsive=True, height=180)

    @param.depends("species", "island")
    def _by_island(self):
        counts = self._filtered()["island"].value_counts(ascending=True).rename("count")
        return counts.hvplot.barh(responsive=True, height=180)

    def __panel__(self):
        return self._page


PenguinExplorer().servable()
