# From Mockup to Panel Code

Once a mockup is agreed, its Primitives labels are the build plan: each label
names the class or call that builds that element, and each screen names a
state the app has to reach. This turns them into a `panel.ui` app. For the
build loop itself (one verified component at a time, then assembly, then
theming) follow [Converting Designs to Panel UI](../panel/converting-designs-to-panel-ui.md),
with the mockup's shots as the reference images.

## Contents

- [Labels to components](#labels-to-components)
- [Screens to state](#screens-to-state)
- [The worked example](#the-worked-example)
- [Checking the build against the mockup](#checking-the-build-against-the-mockup)

## Labels to components

List every label from the annotated shots, grouped by `Page` slot, and write
the code for each. The kinds map directly:

| Kind | Becomes |
|---|---|
| `Page header`, `Page sidebar`, `Page rail`, `Page contextbar` | `pn.ui.Page(header=[...], sidebar=[...], rail=[...], contextbar=[...], main=[...])` |
| `ui`: `pn.ui.Select`, `pn.ui.MultiChoice`, ... | That class, usually `.from_param(self.param.x, label=...)` on a `Viewer` |
| `ui`: `pn.ui.Number in a pn.ui.Card` | `pn.ui.Card(pn.ui.Number(name=..., value=self._method), hide_header=True)` |
| `ui`: `pn.ui.Tabulator` | `pn.ui.Tabulator(self._filtered, ...)`; see [Using Tabulator](../panel/using-tabulator.md) |
| `plot`: `.hvplot.barh()` | A `@param.depends` method returning the plot, in `pn.pane.HoloViews(hv.DynamicMap(method))` |
| `custom` | A `Viewer` composing `panel.ui` pieces, or a `JSComponent` / `ReactComponent`; see [Building Custom Components](../panel/building-custom-components.md) |

Build the `custom` ones first, or at least spike them: they are where the
estimate is least certain.

## Screens to state

Each screen is a state the app reaches. Write down the parameters that
produce it, and the data condition behind any empty or error screen:

| Screen | State |
|---|---|
| 01 Overview | `species` = all three, `island = "All"` |
| 02 Island menu | The `Select`'s own open menu; nothing to build |
| 03 No match | `species = ["Chinstrap"]`, `island = "Biscoe"`: zero rows, so the charts and table hide and the `Alert` shows |
| 04 Phone | The `Page`'s own responsive layout; check it at 390 px |

A screen with no state behind it (an open menu, the phone drawer) needs no code
but still needs checking in the built app.

## The worked example

[`examples/penguin_explorer.py`](examples/penguin_explorer.py) is the kit's
penguin mockup built as an app. The parts that carry the mockup over:

```python
class PenguinExplorer(pn.viewable.Viewer):
    species = param.ListSelector(default=SPECIES, objects=SPECIES)
    island = param.Selector(default="All", objects=ISLANDS)

    def __init__(self, **params):
        super().__init__(**params)
        with pn.config.set(sizing_mode="stretch_width"):
            sidebar = pn.ui.Column(                                          # Page sidebar
                pn.ui.Typography("Size measurements of three penguin species ..."),
                pn.ui.MultiChoice.from_param(self.param.species, label="Species"),
                pn.ui.Select.from_param(self.param.island, label="Island"),
            )
            kpis = pn.ui.Row(                                                # pn.ui.Number in a pn.ui.Card
                self._kpi("Penguins", self._count),
                self._kpi("Species", self._n_species),
                self._kpi("Mean body mass", self._mass, "{value:,.0f} g"),
            )
            charts = pn.ui.Row(                                              # pn.ui.Card + .hvplot.barh()
                self._chart("Penguins by species", self._by_species),
                self._chart("Penguins by island", self._by_island),
                visible=self._has_rows,
            )
            ...
            alert = pn.ui.Alert(                                             # screen 03
                object="**No penguins match.** Pick another island, or add another species.",
                severity="info",
                visible=self._no_rows,
            )
        self._page = pn.ui.Page(title="Penguin Explorer", sidebar=[sidebar],
                                main=[pn.ui.Column(kpis, alert, charts, table, margin=10)])
```

Every reactive value is a `@param.depends` method passed as a reference
(`value=self._count`, `visible=self._has_rows`), so the layout is built once
and only the values change, as the [Panel skill](../panel/SKILL.md) requires.

## Checking the build against the mockup

Serve the app, reach each screen's state, and screenshot it at the mockup's
sizes (the [Playwright loop](../panel/iterating-on-panel-apps.md#screenshotting-with-playwright)).
Put each shot beside the mockup's and list the differences. Building the
example turned up the kind of gaps to expect:

- **Defaults that differ from the mockup.** `pn.ui.Number` renders much larger
  than the mockup's KPI (`font_size="30px", title_size="13px"` fixes it);
  `.hvplot.barh()` draws the first row at the bottom (`value_counts(ascending=True)`
  puts the largest on top); Tabulator formats the `year` integer as `2,007`
  (`formatters={"year": {"type": "plaintext"}}`).
- **Things the mockup decided that the code must too.** The empty state hides
  the charts and the table, not just the numbers; the mean of no rows shows
  as `-`, where the mockup showed a dash without the unit.
- **Things only the mockup has.** The mockup's alert names the reason
  ("Chinstrap penguins were only recorded on Dream"); the app needs a
  cross-tab of species by island to say that. Decide whether to build it or
  change the mockup, rather than letting it drop silently.
- **Theme.** The charts use hvPlot's default colour and toolbar; matching the
  mockup's primary-coloured bars is a theming step, see
  [Theming Panel UI](../panel/theming-panel-ui.md).

When a difference is a better choice than the mockup made, update the mockup
so the two stay a record of the same design.
