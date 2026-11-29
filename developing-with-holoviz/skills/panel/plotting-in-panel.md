# Plotting in Panel

How to embed plots in Panel apps, across libraries: HoloViews/hvPlot, Matplotlib, Plotly, ECharts, and Bokeh. For standalone HoloViews concepts (elements, `.opts()`, streams, formatters, tools), see the [HoloViews skill](../holoviews/SKILL.md).

Examples build on the penguins Dashboard from the Panel skill.

## Contents

- [HoloViews and hvPlot](#holoviews-and-hvplot)
  - [pn.pane.HoloViews Configuration](#pnpaneholoviews-configuration)
  - [Live Updates: Bind the Render Function Directly (default)](#live-updates-bind-the-render-function-directly-default)
  - [DynamicMap Updates: Depend on the Data, Not a Trigger](#dynamicmap-updates-depend-on-the-data-not-a-trigger)
  - [One Element Per DynamicMap](#one-element-per-dynamicmap)
  - [Responsive Sizing](#responsive-sizing)
- [Matplotlib](#matplotlib)
- [Plotly](#plotly)
- [ECharts](#echarts)
- [Bokeh Toolbar Tools](#bokeh-toolbar-tools)

## HoloViews and hvPlot

The richest Panel integration — hvPlot and HoloViews render through `pn.pane.HoloViews`, with DynamicMap for live updates. Keep each output in a stable component, regardless of whether its reference comes from `pn.bind`, `@param.depends`, `rx`, or a direct Parameter. A DynamicMap takes a *reactive plot callback* such as `pn.bind(plot_fn, widget)` or a `@param.depends` method; that callback returns a HoloViews object, not a Panel pane or layout. Text and table references belong in their own panes (`pn.ui.Markdown(text_ref)`, `pn.ui.DataFrame(table_ref)`), and each independently changing chart gets its own `hv.DynamicMap(plot_ref)`. Do not make one reactive function/method/expression rebuild the entire view or place a reactive plotting function directly in a Panel layout: both replace components instead of updating a stable DynamicMap.

### pn.pane.HoloViews Configuration

```python
pn.pane.HoloViews(
    plot,
    sizing_mode="stretch_width",
    theme="light_minimal",      # Bokeh theme — set here, not globally
    linked_axes=False,          # disable axis linking across plots in layout
)
```

- Sizing (`responsive=True`, `height=N`) goes in the hvPlot call; see [Responsive Sizing](#responsive-sizing).
- `theme=` sets the Bokeh theme on the pane. Options: `"light_minimal"`, `"dark_minimal"`, `"caliber"`, `"night_sky"`, `None`. Do NOT set globally via `hv.renderer("bokeh").theme`. (Inside a `pn.ui.Page`/`ThemeToggle`, plots auto-theme — see [Theming Panel UI](theming-panel-ui.md#chart-theming).)
- `linked_axes=False` prevents axis linking across plots; see [Responsive Sizing](#responsive-sizing) for when you need it.

### Live Updates: Bind the Render Function Directly (default)

**Start here.** For plots driven by scalar widgets (sliders, selects, toggles), bind the render function directly to its parameters and let the plot re-render on any change, no trigger param and no manual signalling. For a pure style change (color, alpha), skip the callback entirely with `element.apply.opts(color=w.param.value)`. For an expensive render, bind to `param.value_throttled` instead of `param.value` so it fires on mouse-up rather than on every drag step. A manual `_trigger` is a last resort (see below).

```python
import holoviews as hv
import numpy as np
import panel as pn
import param

pn.extension(throttled=True)

class SineExplorer(pn.viewable.Viewer):
    amplitude = param.Number(default=1.0, bounds=(0.1, 10.0))
    frequency = param.Number(default=1.0, bounds=(0.1, 10.0))

    def __init__(self, **params):
        super().__init__(**params)  # from_param widgets go AFTER super() (see panel/SKILL.md)
        self._controls = pn.ui.Column(
            pn.ui.FloatSlider.from_param(self.param.amplitude),
            pn.ui.FloatSlider.from_param(self.param.frequency),
        )
        dmap = hv.DynamicMap(pn.bind(self._render, self.param.amplitude, self.param.frequency))
        self._plot = pn.pane.HoloViews(dmap, sizing_mode="stretch_width")

    def _render(self, amplitude, frequency):
        x = np.linspace(0, 10, 500)
        return hv.Curve((x, amplitude * np.sin(frequency * x)), "x", "y").opts(
            responsive=True, height=400, framewise=True,  # framewise rescales axes to new data
        )

    def __panel__(self):
        return pn.ui.Row(self._controls, self._plot)

SineExplorer().servable()  # run with: panel serve app.py --dev --show
```

### DynamicMap Updates: Depend on the Data, Not a Trigger

`DynamicMap` preserves zoom/pan and patches only changed data on every refresh (that is inherent to `DynamicMap`; `pane.object = new_plot` resets the axes). Drive it by depending on the actual data, in one of two forms:

- `hv.DynamicMap(pn.bind(self._render, self.param.x, self.param.y))` — bind to the params.
- Decorate the render method with `@param.depends("x", "y")` (no `watch`) and pass the method itself: `hv.DynamicMap(self._render)`. Preferred when the data lives on `self` (e.g. a `DataFrame`), since nothing is passed as an argument for `DynamicMap` to hash.

```python
import holoviews as hv

# Imports, `penguins` and `species_list` as in the Panel skill's Dashboard.
class Dashboard(pn.viewable.Viewer):
    species = param.ListSelector(default=species_list, objects=species_list)

    def __init__(self, **params):
        super().__init__(**params)
        self._species_widget = pn.ui.CheckBoxGroup.from_param(self.param.species)
        dmap = hv.DynamicMap(self._render_scatter)  # method carries its own @param.depends
        self._chart_pane = pn.pane.HoloViews(
            dmap, sizing_mode="stretch_both", theme="light_minimal",
        )
        self._page = pn.ui.Page(
            title="Penguins",
            sidebar=[self._species_widget],
            main=[self._chart_pane],
        )

    @param.depends("species")
    def _render_scatter(self):
        # no empty-frame branch: zero rows still give an NdOverlay (see One Element Per DynamicMap)
        df = penguins[penguins["species"].isin(self.species)]
        return df.hvplot.scatter(
            x="bill_length_mm", y="bill_depth_mm", by="species",
            responsive=True,
            title="Penguin bill dimensions by species",
            xlabel="Bill length (mm)", ylabel="Bill depth (mm)",
        )

    def __panel__(self):
        return self._page
```

**Multiple plots: one source of truth.** When several plots read the same derived state, don't have each plot watch the raw widgets. Compute the state once into a single `param.DataFrame` via one pipeline watcher (`@param.depends(..., watch=True, on_init=True)`), batch that recompute with `pn.io.hold()` (see [panel/SKILL.md](SKILL.md#performance)) so it is one redraw, and have every `DynamicMap` `@param.depends` on that one param. That param changing is the single redraw signal for all of them. See [Designing Panel Architecture](designing-panel-architecture.md) for the full `DataStore` pattern.

If what changed genuinely isn't a Parameter you can bind or depend on, a `param.Event` fired with `self.param.trigger("_trigger")` can serve as a manual redraw signal — but prefer making that state a Parameter.

### One Element Per DynamicMap

- **Each independently changing plot gets its own reactive callback and DynamicMap**, even when the plots share widgets. A callback can be a `pn.bind` result or a `@param.depends` method. Keep text and tables outside the DynamicMaps, each with its own reference (a Parameter, `rx` expression, depends method, or bound callable). A DynamicMap callback returns a HoloViews/hvPlot object, never `pn.Column`, `pn.pane.Markdown`, or a mixture of those with a plot.
- Returning mixed types (`hv.Scatter` sometimes, `hv.NdOverlay` other times) raises `AssertionError`. The usual culprit is an empty-data branch; `df.hvplot.*(by=...)` on an empty frame already returns an `NdOverlay`, so drop the branch when the initial state is non-empty (or `by` is categorical). If the plot can *start* empty on a non-categorical `by` column, a 0-element `NdOverlay` raises `SkipRendering` on initial render — return a single-entry `hv.NdOverlay({"": hv.Scatter([], ...)}, kdims=[...])` instead.
- Combining scatter + HLines inside `hv.Overlay([...])` loses hover tooltips.
- Create one DynamicMap per element, combine with `*` at layout level. Each callback always returns the same element type.

```python
summary_ref = selector.param.value.rx.pipe(format_summary)
table_ref = pn.bind(make_table, selector)
scatter_ref = pn.bind(make_scatter, selector)
histogram_ref = pn.bind(make_histogram, selector)

pn.ui.Column(
    pn.ui.Markdown(summary_ref),
    pn.ui.DataFrame(table_ref),
    pn.ui.Row(hv.DynamicMap(scatter_ref), hv.DynamicMap(histogram_ref)),
)

# Wrong: a reactive callback returns a new Column with both charts on every change.
pn.ui.Column(pn.bind(make_summary_table_and_plots, selector))
```

```python
...
class Dashboard(pn.viewable.Viewer):
    ...
    def __init__(self, **params):
        super().__init__(**params)
        scatter_dmap = hv.DynamicMap(self._render_scatter)
        mean_dmap = hv.DynamicMap(self._render_mean_line)
        self._chart_pane = pn.pane.HoloViews(scatter_dmap * mean_dmap, sizing_mode="stretch_width")

    @param.depends("species")
    def _render_scatter(self):
        return self._filtered().hvplot.scatter(
            x="bill_length_mm", y="bill_depth_mm", by="species",
            responsive=True, height=300,
        )

    @param.depends("species")
    def _render_mean_line(self):
        df = self._filtered()
        avg = df["bill_depth_mm"].mean() if not df.empty else 0
        return hv.HLine(avg).opts(color="orange", line_dash="dashed")
```

### Responsive Sizing

- **hvPlot**: pass `responsive=True` and `height=N` as **arguments to the hvplot call**, never via `.opts()` or `hv.opts.defaults`. hvPlot writes its own `width=700` onto the element unless one of `responsive`/`aspect`/`frame_width`/`frame_height` is passed to the call, and that per-object value survives `.opts()` and outranks any session default. See [Session Defaults](../holoviews/SKILL.md#session-defaults) for what *can* be defaulted.
- **Pure HoloViews**: `.opts(responsive=True, height=N)` is fine — HoloViews doesn't inject a default width.
- Never set both `width` and `responsive=True` — `width` wins silently.
- The pane infers `sizing_mode` from a responsive plot, but set `sizing_mode="stretch_width"` on `pn.pane.HoloViews` explicitly so the layout intent is visible. To fill height as well (e.g. a chart that should occupy the whole page/`main` area), use `sizing_mode="stretch_both"` and omit `height` — the pane provides the vertical space and `responsive=True` fills it.
- **Overlays**: all elements must have consistent sizing. If one element has `responsive=True` and another has hvPlot's default `width=700`, the overlay warns "responsive mode could not be enabled". Pass `responsive=True, height=N` to every hvPlot call in the overlay.
- **Multi-chart layouts** (`plot_a + plot_b`): use `.opts(shared_axes=False)` on the Layout and `linked_axes=False` on `pn.pane.HoloViews` when charts have different axis types (e.g. time series + categorical bars).

```python
# ✅ hvPlot: responsive and height as arguments
plot = df.hvplot.scatter(x='x', y='y', responsive=True, height=300)
pane = pn.pane.HoloViews(plot, sizing_mode="stretch_width")

# ✅ Pure HoloViews: .opts() is fine
plot = hv.Curve(df, 'x', 'y').opts(responsive=True, height=300)
pane = pn.pane.HoloViews(plot, sizing_mode="stretch_width")

# ❌ BAD: hvplot sets width=700 internally; .opts(responsive=True) doesn't remove it
plot = df.hvplot.scatter(x='x', y='y').opts(responsive=True, height=300)

# ❌ BAD: overlay mixes responsive and non-responsive — triggers warning
area = df.hvplot.area(x='x', y='y', responsive=True, height=300)
line = df.hvplot.line(x='x', y='y2')  # inherits width=700
overlay = area * line

# ✅ Fix: pass responsive=True, height=N to every element
area = df.hvplot.area(x='x', y='y', responsive=True, height=300)
line = df.hvplot.line(x='x', y='y2', responsive=True, height=300)
overlay = area * line
```

## Matplotlib

- Set `matplotlib.use('agg')` BEFORE importing pyplot — required for server-side rendering.
- Don't add `'matplotlib'` to `pn.extension()` — not a JS extension.
- Close figures after rendering: `plt.close(fig)`.

```python
import matplotlib
matplotlib.use('agg')
import matplotlib.pyplot as plt
import panel as pn

pn.extension()  # no 'matplotlib' needed
```

## Plotly

- Add `"plotly"` to `pn.extension("plotly")`.
- Inside a `pn.ui.Page` or next to a `pn.ui.ThemeToggle`, `panel.ui` themes Plotly panes in the browser (backgrounds, fonts, gridlines, colorway) and follows the toggle, so don't set a template.
- Outside `panel.ui`, pick the template from `pn.config.theme`. It is read once when the figure is built and doesn't follow a client-side toggle:

```python
template = "plotly_dark" if pn.config.theme == "dark" else "plotly_white"
fig.update_layout(
    template=template,
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='rgba(0,0,0,0)',
)
```

## ECharts

- Prefer dict config over pyecharts.
- Configs must be JSON-serializable — never use Python functions or lambdas (`SerializationError`).
- Template strings: `{b}` (category), `{c}` (value), `{d}` (percentage), `{value}` (axis). Prefix/suffix: `'{value}%'`.
- Use `replaceMerge` when series count changes dynamically, else old series persist:

```python
chart_pane = pn.pane.ECharts(
    self._chart_config,
    options={"replaceMerge": ["series"]},
    sizing_mode="stretch_width",
    height=400,
)
```

## Bokeh Toolbar Tools

For stripping/configuring the Bokeh toolbar on Bokeh-backed plots (including HoloViews/hvPlot output) — `default_tools`, `active_tools`, `toolbar=None`, gridlines, shared/hidden axes — see [Decluttering Plots](../holoviews/decluttering-plots.md). One Panel-specific note: for cumulative/monotonic curves, `hover_mode="vline"` gives a better tooltip experience.
