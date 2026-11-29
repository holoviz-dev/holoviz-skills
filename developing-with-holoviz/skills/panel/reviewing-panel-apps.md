# Reviewing Panel Apps

Checklist for reviewing Panel applications. Focus on anti-patterns that cause flickering, wasted redraws, or subtle bugs. For general code style (imports, naming, param ordering), see also the [cleanup](../../../contributing-to-holoviz/skills/cleanup/SKILL.md) skill — note this reference is only available if the `contributing-to-holoviz` skill category is also installed alongside `developing-with-holoviz`, since the two ship as separate plugin artifacts. For a complete example that applies all these patterns, see `examples/wizard.py`.

This checklist operationalizes Panel's official best-practices guides for review; consult them for upstream rationale and additional patterns (graceful exception handling, `obj.param.update`, `FlexBox` layouts): [Developer Experience](https://panel.holoviz.org/how_to/best_practices/dev_experience.html) and [User Experience](https://panel.holoviz.org/how_to/best_practices/user_experience.html).

## Contents

- [Flickering from Recreated Components](#flickering-from-recreated-components)
- [Missing Hold on Multi-Property Updates](#missing-hold-on-multi-property-updates)
- [Watcher Dependency Gaps](#watcher-dependency-gaps)
- [Reactive Wiring: Prefer Declarative](#reactive-wiring-prefer-declarative)
- [from_param Widgets Created Before super()](#from_param-widgets-created-before-super)
- [Unintended Stretch and Collapsed Labels](#unintended-stretch-and-collapsed-labels)
- [Spacer vs Margin](#spacer-vs-margin)
- [Mutating Instead of Reassigning](#mutating-instead-of-reassigning)
- [Watch vs Depends Misuse](#watch-vs-depends-misuse)
- [Component Gotchas](#component-gotchas)
- [UX Heuristics](#ux-heuristics)

## Flickering from Recreated Components

The most common Panel anti-pattern. A `@param.depends` method that returns a new layout or widget on every call causes the entire component to be torn down and rebuilt, producing visible flicker.

```python
# WRONG — recreates Row on every step change
@param.depends("active_step")
def _nav_buttons(self):
    return pn.Row(self._back_btn, pn.layout.HSpacer(), self._next_btn)

# CORRECT — create once in __init__, reference in layout
def __init__(self, **params):
    self._nav_row = pn.Row(self._back_btn, pn.layout.HSpacer(), self._next_btn)
    super().__init__(**params)
```

**What to look for**: any `@param.depends` method (without `watch=True`) that returns `pn.Column`, `pn.Row`, `pn.ui.Paper`, or any newly constructed layout, widget or pane; and the same shape in `pn.ui.Column(pn.bind(build_view, ...))`, where `build_view` returns a new layout. The fix is always the same: create the component once and pass the changing value to it as a reactive reference, e.g. `pn.ui.Markdown(self._summary)` where `_summary` returns a string, or `label=self.param.step.rx.pipe(label_for)` ([Reactive Output References](SKILL.md#reactive-output-references)). Setting properties in a `watch=True` callback is the fallback when one change updates several components together. Returning (or yielding) an *existing* instance, e.g. `return self._results_column`, is not this bug: nothing is recreated.

For content that genuinely varies in type (string one moment, plot the next), use `pn.pane.Placeholder`:

```python
# WRONG — recreates widget on every toggle
@param.depends("mode")
def _details(self):
    if self.mode == "A":
        return pn.ui.FloatInput.from_param(self.param.amount)
    return pn.ui.Typography("No input needed")

# CORRECT — create both once, swap via Placeholder
def __init__(self, **params):
    self._no_input_msg = pn.ui.Typography("No input needed")
    self._details = pn.pane.Placeholder()
    super().__init__(**params)
    # from_param after super(); call the updater explicitly instead of on_init
    self._amount_input = pn.ui.FloatInput.from_param(self.param.amount)
    self._update_details()

@param.depends("mode", watch=True)
def _update_details(self):
    if self.mode == "A":
        self._details.update(self._amount_input)
    else:
        self._details.update(self._no_input_msg)
```

## Missing Hold on Multi-Property Updates

A watcher that assigns to 3+ widget properties without batching triggers a separate redraw per assignment. Wrap in `pn.io.hold()` — see [panel/SKILL.md](SKILL.md#performance) for the pattern.

**What to look for**: any watcher that assigns to 3+ widget properties without `pn.io.hold()`. Two assignments are borderline; three or more should always be held.

## Watcher Dependency Gaps

A watcher that lists only some of the parameters it logically depends on. The method runs when one parameter changes but not the other, leaving the UI out of sync.

```python
# WRONG — interest changes don't update complete status
@param.depends("wages", watch=True)
def _on_income_change(self):
    self.complete = self.wages > 0

# CORRECT — watch all inputs that affect the result
@param.depends("wages", "interest", watch=True)
def _on_income_change(self):
    self.complete = (self.wages + self.interest) > 0
```

**What to look for**: read every `self.param_name` inside the method body and verify it appears in the `@param.depends` decorator. Missing dependencies are silent — no error, just stale state.

## Reactive Wiring: Prefer Declarative

Prefer declarative wiring; reach for imperative `.param.watch()` only as a last resort. The full priority ladder — `@param.depends` → `@param.depends(watch=True)` → `pn.bind(..., watch=True)` → `.param.watch()`, every `watch=True` form being side-effects-only — is defined in the [param skill](../param/SKILL.md#watch-vs-paramdepends-vs-link).

**What to look for**: a `.param.watch()` doing what a declarative `pn.bind(fn, other.param.x, watch=True)` or `@param.depends` would do just as well. A plain bind receives the value directly (no `event` unpacking), so it's usually clearer:

```python
# ⚠️ imperative — reserve for .old/.new or runtime wiring
self._nav_menu.param.watch(self._on_menu_select, "active")
# ✅ declarative — fn receives the value
pn.bind(self._on_menu_select, self._nav_menu.param.active, watch=True)
```

## from_param Widgets Created Before super()

`.from_param()` widgets created before `super().__init__(**params)` bind to the class parameter, so this instance's watchers silently never fire — see [panel/SKILL.md](SKILL.md#viewer-class-pattern) for the full ordering rule.

**What to look for**: a `.from_param()` widget, or any other `self.param.<name>` reference (a pane, a `value=self.param.x` widget, a `pn.bind`), *before* `super().__init__()` or an explicit `Base.__init__(self, ...)` — move it below. Symptom, cause, and the WRONG/CORRECT fix: [Troubleshooting Panel Apps](troubleshooting-panel-apps.md#widgets-change-but-nothing-updates-init-ordering).

## Unintended Stretch and Collapsed Labels

Under the default `sizing_mode="stretch_width"`, fixed-size widgets stretch to fill their container. Icon widgets like `Rating` render enormous, and inline `Markdown`/`HTML` labels placed in a `Row` alongside `HSpacer`s collapse to near-zero width and wrap one character per line. The fix — pinning `width` plus `sizing_mode="fixed"` — is in [Using `panel.ui`](using-panel-ui.md#components).

**What to look for**: `Rating`, small buttons, or text labels inside a stretched `Row`/`Column` without an explicit `width`/`sizing_mode="fixed"`.

## Spacer vs Margin

`pn.Spacer(height=N)` creates a real component in the DOM. Margin or padding on the parent achieves the same visual gap without an extra element. This is a style preference, not a bug: flag it only in a cleanup pass, never as a blocking finding.

```python
# AVOID — extra DOM element just for spacing
pn.Column(
    self._content,
    pn.Spacer(height=30),
    self._nav_row,
)

# PREFER — margin on parent
pn.Column(
    self._content,
    self._nav_row,
    margin=(0, 0, 30, 0),
)
```

`pn.layout.HSpacer()` and `pn.layout.VSpacer()` are fine — they're flexbox spacers that push siblings apart, which margin can't replicate.

## Mutating Instead of Reassigning

In-place operations on param values (`list.append()`/`.extend()`/`.pop()`/`.sort()`, `dict.update()`, `+=` on lists, item assignment) don't trigger watchers, so dependents go stale with no error. Mechanism and the reassignment idioms: [param skill](../param/SKILL.md#parameter-types).

**What to look for**: any `self.<param>.append(...)`, `self.<param>[key] = ...`, or `self.<param> +=` where the param has a watcher or a `@param.depends` reader. Rewrite as a whole-object assignment.

## Watch vs Depends Misuse

`@param.depends("x", watch=True)` is for side effects — updating another param, syncing state, calling an API. It should not return content for display.

`@param.depends("x")` (without `watch`) is for lazy rendering — it returns content and is called only when something reads the result. It should not have side effects.

```python
# WRONG — watch=True returning content (never displayed)
@param.depends("query", watch=True)
def results_view(self):
    return pn.pane.DataFrame(self._run_query())

# WRONG — no watch, but has side effects (runs unpredictably)
@param.depends("query")
def results_view(self):
    self.status = "loading"  # side effect!
    return pn.pane.DataFrame(self._run_query())

# CORRECT — watch for side effect, depends for display
@param.depends("query", watch=True, on_init=True)
def _run_query(self):
    self.result = execute(self.query)

@param.depends("result")
def results_view(self):
    return f"**{len(self.result)} rows**"
```

## Component Gotchas

Per-component traps that produce silent bugs rather than errors. Grep for the pattern in review; each cause and fix lives in [Troubleshooting Panel Apps](troubleshooting-panel-apps.md):

- `RadioBoxGroup`/`RadioButtonGroup`/`Select` bound to a `Selector(default=None)` or constructed with `value=None` → [first option can't be selected](troubleshooting-panel-apps.md#first-option-cant-be-selected-selection-widget-with-defaultnone)
- A date-widget value compared directly against a DataFrame column → [date filter returns nothing](troubleshooting-panel-apps.md#date-filter-returns-nothing-or-raises-a-type-error)
- `pn.pane.Markdown` containing headers → [header flickers on hover](troubleshooting-panel-apps.md#markdown-header-flickers-on-hover)

## UX Heuristics

Layout and interaction patterns for data apps and interactive tools:

- **Context before controls**: show the data a control acts on *before* the control itself — users shouldn't scroll back up to act after scrolling down to look. Applies to forms, dashboards, and review screens alike.
- **Neutral defaults for captured input**: don't preselect an answer the user is meant to provide, and keep submit disabled until they choose — a default silently skews the data. Single-select widgets can't show "unset": `RadioBoxGroup`, `RadioButtonGroup` and `Select` coerce `None` to their first option whether built directly or via `from_param`, so use a sentinel option or `AutocompleteInput` (see the `default=None` gotcha above).
- **Group controls with what they affect**: place action controls adjacent to their content rather than in a distant sidebar.
- **Fast first screen**: the slowest view shouldn't block the rest; check for the staged-loading rules in [Designing Panel Architecture](designing-panel-architecture.md#staged-loading).
