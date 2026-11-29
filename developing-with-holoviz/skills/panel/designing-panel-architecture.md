# Designing Panel Architecture

How to build a Panel app that survives growth: composing the code into focused classes (design-time), and how the app behaves once served to real, multi-user load (runtime — sessions, state, caching, threading). The [Viewer Class Pattern](SKILL.md#viewer-class-pattern) covers a *single* `Viewer`; this picks up where one class stops being enough.

## Contents

Composition:

- [When to Reach for This](#when-to-reach-for-this)
- [The Composition Pattern](#the-composition-pattern)
- [Cross-Object Dependencies](#cross-object-dependencies)
- [The `from_data` Factory](#the-from_data-factory)
- [Sharing Derived Data](#sharing-derived-data)
- [Reactive Expressions (`pn.rx`)](#reactive-expressions-pnrx)
- [Computed Read-Only Params](#computed-read-only-params)
- [Wiring Shortcuts](#wiring-shortcuts)
- [Imperative vs Declarative](#imperative-vs-declarative)

Runtime and scale:

- [The Session Model](#the-session-model)
- [Server-Side State and Scheduling](#server-side-state-and-scheduling)
- [URL State Sync](#url-state-sync)
- [Streaming with Generators](#streaming-with-generators)
- [Caching](#caching)
- [Automatic Threading](#automatic-threading)
- [Profiling](#profiling)
- [Batching, Loading, and Memory](#batching-loading-and-memory)
- [Staged Loading](#staged-loading)

## When to Reach for This

- Two or more views need the *same* filtered/derived data — don't recompute it in each.
- State (filter values, selection) is read and written by several components.
- A single `Viewer` is growing past ~150 lines or mixing data transforms with layout.

If none of these hold, stay with one `Viewer`.

## The Composition Pattern

Four roles, each its own class, wired by `param.ClassSelector`:

- **State** (`Filters`) — parameters only, plus its own widget panel. No data logic.
- **DataStore** — holds the raw `data` and a reference to the state; exposes derived data. No UI.
- **View** subclasses — presentation only; each reads from the shared `DataStore`.
- **App** — the shell that composes views and wraps them in `pn.ui.Page`.

```python
import numpy as np
import pandas as pd
import panel as pn
import param

pn.extension("tabulator", throttled=True)

class Filters(pn.viewable.Viewer):
    year = param.Range(default=(2010, 2020), bounds=(2000, 2025))
    manufacturers = param.ListSelector(default=[], objects=[])

    @classmethod
    def from_data(cls, df):  # see "The from_data Factory" below
        f = cls()
        f.param.manufacturers.objects = sorted(df["manufacturer"].unique().tolist())
        return f

    def __panel__(self):
        return pn.ui.Param(
            self,
            parameters=["year", "manufacturers"],
            widgets={"manufacturers": pn.ui.MultiChoice},
            width=320,
        )

class DataStore(param.Parameterized):            # plain Parameterized — no UI
    data = param.DataFrame()
    filters = param.ClassSelector(class_=Filters)

    @param.depends("data", "filters.year", "filters.manufacturers")
    def filtered(self):
        low, high = self.filters.year
        mask = self.data["year"].between(low, high)
        if self.filters.manufacturers:
            mask &= self.data["manufacturer"].isin(self.filters.manufacturers)
        return self.data.loc[mask]

class View(pn.viewable.Viewer):                  # shared base
    data_store = param.ClassSelector(class_=DataStore)

class Indicators(View):
    def __init__(self, **params):
        super().__init__(**params)
        rows = pn.rx(self.data_store.filtered).rx.pipe(len)
        self._number = pn.ui.Number(name="Rows", value=rows, format="{value:,.0f}", font_size="28pt")

    def __panel__(self):
        return self._number

class Table(View):
    def __init__(self, **params):
        super().__init__(**params)
        self._table = pn.ui.Tabulator(
            self.data_store.filtered, pagination="remote", page_size=12,
            sizing_mode="stretch_width",
        )

    def __panel__(self):
        return self._table

class App(pn.viewable.Viewer):
    title = param.String(default="Wind Explorer")
    data_store = param.ClassSelector(class_=DataStore)
    views = param.List()

    def __init__(self, **params):
        super().__init__(**params)
        main = pn.ui.Column(*(view(data_store=self.data_store) for view in self.views))
        # Build the Page once — __panel__ returns it unconditionally.
        self._page = pn.ui.Page(title=self.title, sidebar=[self.data_store.filters], main=[main])

    def __panel__(self):
        return self._page

# Wire it up
rng = np.random.default_rng(0)
df = pd.DataFrame({
    "year": rng.integers(2000, 2026, 500),
    "manufacturer": rng.choice(["Vestas", "GE", "Siemens"], 500),
})
store = DataStore(data=df, filters=Filters.from_data(df))
App(data_store=store, views=[Indicators, Table]).servable()
```

The payoff: `DataStore.filtered()` is testable without rendering any UI, and one `DataStore` feeds every view — add a view by appending a class to `views`, nothing else.

## Cross-Object Dependencies

`@param.depends` accepts **dotted paths** to a sub-object's parameter, so a `DataStore` method can depend on its `Filters`' params:

```python
@param.depends("filters.year", "filters.manufacturers")   # sub-object params
def filtered(self): ...
```

A view consumes that method as a reference rather than naming it in its own `@param.depends`: pass the bound method straight to a component (`pn.ui.Tabulator(self.data_store.filtered)`) or derive from it with `pn.rx(self.data_store.filtered).rx.pipe(len)`. Inside a view method, `@param.depends("data_store.filtered")` also works (it expands to that method's own dependencies), but listing the underlying params (`"data_store.data"`, `"data_store.filters.year"`, …) makes what triggers the view readable at a glance. This is what lets state, transform, and view live in separate classes yet stay reactive. The objects must be linked via `ClassSelector` (or passed at construction) for the path to resolve.

## The `from_data` Factory

Configure `.objects`/`.bounds` from data *outside* `__init__` with a classmethod, so the state class stays construction-agnostic and testable. Note the idiom: after setting `.objects`/`.bounds`, **assign the value to match** — otherwise the default falls outside the new options/bounds.

```python
@classmethod
def from_data(cls, df):
    f = cls()
    f.param.year.bounds = (int(df["year"].min()), int(df["year"].max()))
    f.year = f.param.year.bounds                       # assign value to match bounds
    f.param.manufacturers.objects = sorted(df["manufacturer"].unique().tolist())
    f.manufacturers = f.param.manufacturers.objects     # ...and objects
    return f
```

## Sharing Derived Data

Two ways to expose derived data from a `DataStore`:

- **Method + `@param.depends`** (above) — recomputed each time a consumer calls it. Simple; fine when one or two views read it.
- **Stored `param.DataFrame`** — when *many* components read the same derived frame, compute it once into a param with a `watch=True, on_init=True` watcher and have views depend on that param. Avoids recomputing the filter for every consumer. **Note:** this refactors `filtered` from a *method* into a *parameter* — every consumer that called `self.data_store.filtered()` (or passed the bound method, as `Table` does above) must switch to reading `self.data_store.filtered` (the attribute, no call) or binding to `self.data_store.param.filtered`:

```python
class DataStore(param.Parameterized):
    data = param.DataFrame()
    filters = param.ClassSelector(class_=Filters)
    filtered = param.DataFrame()                        # cached result, shared

    @param.depends("data", "filters.year", "filters.manufacturers",
                   watch=True, on_init=True)
    def _update_filtered(self):
        ...
        self.filtered = self.data.loc[mask]

# Table updates accordingly — bind to the param, not a method call:
class Table(View):
    def __init__(self, **params):
        super().__init__(**params)
        self._table = pn.ui.Tabulator(
            self.data_store.param.filtered, pagination="remote", page_size=12,
            sizing_mode="stretch_width",
        )

    def __panel__(self):
        return self._table
```

## Reactive Expressions (`pn.rx`)

For declarative *data pipelines* — as opposed to `pn.bind`, which wires inputs to a function — `pn.rx` wraps a value (often a DataFrame) so ordinary operations build a reactive expression. Widgets become reactive refs via `widget.rx()`. For the full `rx` API (`.rx.pipe`, `.rx.where`, `.rx.len()`, gotchas), see [Reactive Expressions (rx)](../param/SKILL.md#reactive-expressions-rx). The Panel-specific pattern — building a Tabulator/pane directly from a chained `pn.rx` pipeline over widget refs — is the idiom to reach for here:

```python
rxdf = pn.rx(turbines)
view = rxdf[rxdf.p_year.between(*year.rx()) & rxdf.p_cap.between(*capacity.rx())][cols]
pn.ui.Tabulator(view, pagination="remote", page_size=5)
```

Reach for `pn.rx` when the transform reads naturally as an expression; reach for `pn.bind`/`@param.depends` when it's a function or method.

## Computed Read-Only Params

Mark a derived parameter `constant=True` so external code can't write it, then update it only inside `param.edit_constant`:

```python
import operator

class Calculator(param.Parameterized):
    left = param.Number(default=1)
    right = param.Number(default=1)
    op = param.Selector(default="+", objects=["+", "-", "*", "/"])
    result = param.Number(default=0, constant=True)     # read-only to the outside

    @param.depends("left", "right", "op", watch=True, on_init=True)
    def _calculate(self):
        ops = {"+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.truediv}
        with param.edit_constant(self):
            self.result = ops[self.op](self.left, self.right)
```

## Wiring Shortcuts

Beyond `.from_param()` (see [Using `panel.ui`](using-panel-ui.md#key-differences-from-panel) for which widget matches each Param type):

- **Pass a `Parameter` or widget directly as a constructor arg** to bind it reactively — no callback:

  ```python
  card = pn.ui.Card(title=state.param.title, visible=state.param.visible)
  table = pn.ui.Tabulator(df, page_size=self.param.page_size)
  ```

- **`widget.link(target, value="param_name")`** for one-way sync into another object's param when you only need one direction (cleaner than a manual `.param.watch`):

  ```python
  manufacturers_widget.link(filters, value="manufacturers")
  ```

## Imperative vs Declarative

Default to **declarative** (`@param.depends`, `pn.bind`, `pn.rx`) for data/UI derivations — easier to test and compose. Keep **imperative** `.param.watch` only for true side effects: logging, persisting settings, notifications. The full priority ladder is in the [param skill](../param/SKILL.md#watch-vs-paramdepends-vs-link).

```python
def log_filter_change(event):
    print(f"[filters] {event.name} -> {event.new}")

filters.param.watch(log_filter_change, ["year", "manufacturers"])
```

---

The rest covers runtime behavior once the app is served. It captures the **gotchas and when-to-use judgment** only — for full signatures and options, follow the linked Panel guides rather than relying on this page.

## The Session Model

Each browser tab that connects to a served app gets its own **session** backed by a separate Bokeh `Document`; the app code runs once per session.

- **Gotcha — module-level mutable globals are shared across all sessions.** A list, dict, or DataFrame created at module scope is one object for every user; mutating it leaks state between sessions. Keep per-user state on instances (your `Viewer`/`Parameterized` objects), and use `pn.state.cache` *only* for intentionally shared, read-mostly data.
- `pn.state` is the per-session runtime handle (`served`, `curdoc`, `session_args`, `cache`, scheduling, lifecycle). Don't stash per-user mutable state on it casually.

`panel serve app.py` (CLI) is the standard way to deploy; reach for `pn.serve(...)` only when you need to launch from inside Python. See Panel's [server guide](https://panel.holoviz.org/how_to/server/index.html).

## Server-Side State and Scheduling

Periodic callbacks, deferred execution (`pn.state.execute`), session lifecycle hooks (`onload`, `on_session_created`/`on_session_destroyed`) and process-wide scheduled tasks (`schedule_task`) all live on `pn.state` — see Panel's [Callbacks guide](https://panel.holoviz.org/how_to/callbacks/index.html). What agents get wrong:

- `pn.state.add_periodic_callback(fn, period=...)` — `period` is in **milliseconds**. A callback registered inside a session is stopped automatically when that session is destroyed; keep the returned handle only to `.stop()` it early or toggle `.running`.
- `pn.state.execute(fn)` with the default `schedule="auto"` still runs a sync `fn` on the event loop, so a slow `fn` blocks every session on that process just the same. To keep the UI responsive, make `fn` `async` (awaiting the slow I/O), or pass `schedule="thread"`, which requires `pn.extension(nthreads=N)` and raises otherwise.
- `pn.state.schedule_task(name, fn, period=...)` is **process-global**, not a per-session hook: it runs once per server process no matter how many sessions call it (it is idempotent by `name`). Don't define `fn` in the served script, which is torn down with each session; import it from a module or register it in a `panel serve --setup` script.
- `pn.state.on_session_created(fn)` raises `RuntimeError` when called from inside a session, i.e. from the app script itself. Register it in a `--setup` script, or before `pn.serve(...)`.

## URL State Sync

Share or bookmark the app's exact state by syncing param values to the URL query string with `pn.state.location.sync(obj, [...])` — pass a list to sync names as-is, or a dict mapping param name → query param name for shorter URLs:

```python
class Filters(param.Parameterized):
    year = param.Integer(default=2020)
    region = param.Selector(default="North", objects=["North", "South"])

filters = Filters()
if pn.state.location:
    pn.state.location.sync(filters, {"year": "y", "region": "r"})
```

Gotchas:

- **Guard with `if pn.state.location:`.** It's `None` outside a served app (a notebook cell, `python app.py` without a server context, some embeddings) — calling `.sync()` unconditionally raises at import time in those contexts.
- **Every synced value is written, defaults included.** `.sync()` pushes all non-`None` values into the query string immediately, so even a fresh page reads `?y=2020&r=North`. Sync only the params worth sharing; a long list makes every URL long.
- **Values are JSON-encoded going out.** A synced param holding something without a JSON representation (a custom class, a DataFrame) raises when it changes. Sync only JSON-safe types — numbers, strings, bools, and lists/dicts of those — and keep richer state (like a `param.DataFrame`) derived from the synced params rather than synced directly.
- **`Selector` options that look like integers can misresolve on load** — restoring `?region=01` coerces to the int `1` before matching against string options and fails. Prefer non-numeric option strings for anything synced to the URL.

Call `pn.state.location.unsync(obj)` to stop syncing (e.g. when a component holding synced state is torn down) — pass the same object given to `.sync()`.

## Streaming with Generators

For incremental feedback during long work, bind `pn.bind` to a **generator** (sync or async) — each `yield` replaces the rendered output, so you avoid manual callbacks and state flags. Yield values into stable components, or yield the *same* pre-built layout, rather than constructing a new layout on every step. Full guide: [Binding generators](https://panel.holoviz.org/how_to/interactivity/bind_generators.html).

The one rule agents miss: **a bound generator may `yield` repeatedly but must never `return` a value** — use a bare `return` only to stop early.

```python
progress = pn.ui.LinearProgress(value=0, visible=False)

def runner(run):
    if not run:
        yield "Not run yet"; return        # bare return — no value
    progress.visible = True
    for i in range(101):
        progress.value = i
        yield f"{i}%"
    progress.visible = False
    yield "Done ✅"

pn.ui.Row(button, pn.ui.Column(pn.ui.Markdown(pn.bind(runner, button)), progress))
```

## Caching

Panel has three tiers (full API in the [Caching guide](https://panel.holoviz.org/how_to/caching/index.html)) — the choice is the part worth knowing:

- **`pn.state.cache`** — a plain process-global dict shared across sessions. For a one-time dataset load shared by everyone.
- **`pn.state.as_cached(key, fn, ttl=..., **kwargs)`** — same intent, no manual `if`-check; reruns only when the hashed `kwargs` change.
- **`@pn.cache`** — memoize a function on its arguments; reach for it when results depend on inputs (supports `ttl`, `max_items`, `policy`, `to_disk`, `per_session`).

Warm the cache before the first visitor with `panel serve --warm` (and `--setup script.py` to populate from a separate script).

## Automatic Threading

`pn.extension(nthreads=N)` dispatches every event onto a thread pool automatically — no manual thread management (details in the [Concurrency guide](https://panel.holoviz.org/how_to/concurrency/index.html)). The non-obvious bit: `nthreads=0` auto-sizes to `min(32, os.cpu_count() + 4)`. Threads help when callbacks would otherwise block the event loop: synchronous I/O (a blocking DB driver, `requests`) or compute that releases the GIL (NumPy, pandas, Polars, DuckDB). Pure-Python compute holds the GIL, so threads won't parallelize it. When the I/O library is awaitable, write `async` callbacks instead; they need no thread pool.

## Profiling

Profile a callback with `@pn.io.profile("name", engine=...)` (engines: `pyinstrument`, `snakeviz`, `memray`); results appear in the `/admin` dashboard (`panel serve --admin`). **The function is `pn.io.profile`, not `pn.io.profiler`** — a common hallucination.

## Batching, Loading, and Memory

- **Batch updates:** wrap multiple component assignments in `pn.io.hold()` so they trigger a single redraw instead of one per assignment — see [panel/SKILL.md](SKILL.md#performance).

- **Defer heavy components:** `pn.extension(defer_load=True, loading_indicator=True)` renders the page first and evaluates *rendered functions* (`pn.bind` output and `@param.depends` methods placed in a layout) afterward, with a spinner. Panes and widgets you construct directly are not deferred; wrap a slow one in a function to defer it.
- **Loading spinner:** wrap a slow update in the component's `loading` flag — `with self._main.param.update(loading=True): ...` sets it on enter and reverts on exit. **Caveat:** a synchronous callback won't flush the spinner until it returns; make the slow work `async` if you need it visible *during* the load.
- **Memory:** cap streaming history, call `pn.state.clear_caches()` when appropriate, and schedule periodic restarts for long-running deployments.

## Staged Loading

When one part of the app is far slower than the rest, stage the work so the first screen never waits on it:

- **Warm up after the page is served.** Start connection setup and reference-data loads from `pn.state.onload`, not from `__init__`, so construction returns at once. Create the shared resource under a `threading.Lock` so a request arriving before warm-up finishes waits on the lock instead of opening a second connection. Outside a server, `onload` runs the callback immediately, so headless smoke tests still work.

  ```python
  import asyncio
  import threading

  class MyApp(pn.viewable.Viewer):
      def __init__(self, **params):
          super().__init__(**params)
          self._con = None
          self._init_lock = threading.Lock()
          pn.state.onload(self._warm_up)

      async def _warm_up(self):
          await asyncio.to_thread(self._connection)

      def _connection(self):
          with self._init_lock:
              if self._con is None:
                  self._con = connect()
          return self._con
  ```

- **Render in two phases.** Split the build into a cheap part (tables, KPIs, small charts) and a heavy part (a datashaded map, a large plot). In an `async` callback, publish the cheap results, `await asyncio.sleep(0)` so they flush to the browser, then build the heavy part with `await asyncio.to_thread(...)` and assign it last. Keep the two builders as separate methods so the cheap path never touches the heavy data.
- **Put the heaviest view on a non-default tab.** With `pn.ui.Tabs(dynamic=True)` only the active tab renders, so a light default tab makes the app feel instant while the heavy one serializes on first click. Give the heavy pane a cheap placeholder (a bare basemap, an empty frame) to show until its data arrives.
- **Always clear loading flags.** Set `loading=True` before the work and clear it in a `finally`, so an exception or an early return for a stale request can't leave a spinner up forever. Clearing a flag that is already `False` is a no-op.
