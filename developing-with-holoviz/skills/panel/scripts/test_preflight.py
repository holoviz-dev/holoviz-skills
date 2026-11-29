"""Tests for preflight.py.

Fixtures are the exact WRONG/CORRECT code pairs already published in
reviewing-panel-apps.md and troubleshooting-panel-apps.md, so this suite doubles as "does
the lint tool agree with the docs it enforces": a rule that doesn't fire on its
own documented WRONG example, or fires on its CORRECT one, is a bug in the rule.

Run with `pytest test_preflight.py` (pytest puts this directory on sys.path, so
it works from any cwd) or `python test_preflight.py` from inside `scripts/`.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import preflight
import pytest

# ---------------------------------------------------------------------------
# Fixtures — copied verbatim from reviewing-panel-apps.md / troubleshooting-panel-apps.md
# ---------------------------------------------------------------------------

CASES: dict[str, dict[str, str]] = {
    "flicker_recreated_layout": {
        "wrong": """
import param
import panel as pn

class C:
    @param.depends("active_step")
    def _nav_buttons(self):
        return pn.ui.Row(self._back_btn, self._next_btn)
""",
        "correct": """
import param
import panel as pn

class C:
    def __init__(self, **params):
        self._nav_row = pn.ui.Row(self._back_btn, self._next_btn)
        super().__init__(**params)
""",
        "check": "FLICKER_RECREATED_LAYOUT",
    },
    "watch_vs_depends_misuse": {
        "wrong": """
import param
import pandas as pd

class C:
    @param.depends("query", watch=True)
    def results_view(self):
        return pd.DataFrame(self._run_query())
""",
        "correct": """
import param

class C:
    @param.depends("query", watch=True, on_init=True)
    def _run_query(self):
        self.result = execute(self.query)

    @param.depends("result")
    def results_view(self):
        return f"{len(self.result)} rows"
""",
        "check": "WATCH_RETURNS_VALUE",
    },
    "from_param_before_super": {
        "wrong": """
import panel as pn

class C:
    def __init__(self, **params):
        self._toggle = pn.ui.RadioButtonGroup.from_param(self.param.chart_type)
        super().__init__(**params)
""",
        "correct": """
import panel as pn

class C:
    def __init__(self, **params):
        super().__init__(**params)
        self._toggle = pn.ui.RadioButtonGroup.from_param(self.param.chart_type)
""",
        "check": "FROM_PARAM_BEFORE_SUPER",
    },
    "missing_hold": {
        "wrong": """
class C:
    def _update(self):
        self._breadcrumbs.active = self.active_step
        self._next_btn.label = "Submit"
        self._content.update("x")
""",
        "correct": """
import panel as pn

class C:
    def _update(self):
        with pn.io.hold():
            self._breadcrumbs.active = self.active_step
            self._next_btn.label = "Submit"
            self._content.update("x")
""",
        "check": "MISSING_HOLD",
    },
    "mutating_instead_of_reassigning": {
        "wrong": """
class C:
    def add(self, item):
        self.items.append(item)
""",
        "correct": """
class C:
    def add(self, item):
        self.items = self.items + [item]
""",
        "check": "MUTATING_PARAM_METHOD",
    },
    "radio_default_none": {
        "wrong": """
import panel as pn

w = pn.ui.RadioButtonGroup(options=["a", "b"], value=None)
""",
        "correct": """
import panel as pn

w = pn.ui.RadioButtonGroup(options=["a", "b"], value="a")
""",
        "check": "RADIO_DEFAULT_NONE",
    },
    "missing_throttled": {
        "wrong": """
import panel as pn
pn.extension()
w = pn.widgets.IntSlider(start=0, end=10)
""",
        "correct": """
import panel as pn
pn.extension(throttled=True)
w = pn.widgets.IntSlider(start=0, end=10)
""",
        "check": "MISSING_THROTTLED",
    },
}

# ---------------------------------------------------------------------------
# Regressions for the specific bugs found reviewing the first cut of this tool
# ---------------------------------------------------------------------------

REGRESSIONS: dict[str, dict[str, object]] = {
    "nested_closure_not_misattributed": {
        # A `return pn.ui.Row()` inside a nested function must not be blamed
        # on the enclosing @param.depends method (ast.walk-based traversal
        # used to leak into nested scopes here).
        "src": """
import param
import panel as pn

class C:
    @param.depends("x")
    def outer(self):
        def inner():
            return pn.ui.Row()
        inner()
        return self._cached
""",
        "expect_checks": set(),
    },
    "comparison_not_flagged_as_mutation": {
        # `==` inside an `if` must not match the subscript-assignment check.
        "src": """
class C:
    def f(self):
        if self.x[0] == 5:
            return True
""",
        "expect_checks": set(),
    },
    "docstring_text_not_scanned": {
        # A WRONG example quoted in a docstring must not fire the checks.
        "src": '''
def helper():
    """
    WRONG example:
        w = pn.ui.RadioButtonGroup(options=["a", "b"], value=None)
    """
''',
        "expect_checks": set(),
    },
    "multiline_call_still_caught": {
        # Anti-pattern split across lines (the common formatter output) must
        # still be caught — this used to be missed by line-scoped regexes.
        "src": """
import panel as pn

w = pn.ui.RadioButtonGroup(
    options=["a", "b"],
    value=None,
)
""",
        "expect_checks": {"RADIO_DEFAULT_NONE"},
    },
    "pn_depends_alias_matched": {
        "src": """
import panel as pn

class C:
    @pn.depends("x")
    def bad(self):
        return pn.ui.Row()
""",
        "expect_checks": {"FLICKER_RECREATED_LAYOUT"},
    },
    "pn_config_throttled_recognized": {
        "src": """
import panel as pn
pn.config.throttled = True
w = pn.widgets.IntSlider(start=0, end=10)
""",
        "expect_checks": set(),
    },
    "private_attr_mutation_not_flagged": {
        # Leading-underscore attrs are this codebase's convention for private
        # instance state (not a watched param) — should stay quiet.
        "src": """
class C:
    def f(self):
        self._cache = {}
        self._cache[1] = 2
        self._private_list = []
        self._private_list.append(1)
""",
        "expect_checks": set(),
    },
    "async_watch_returns_value_caught": {
        # check_function_level used to filter on ast.FunctionDef only, so an
        # `async def` watcher returning a value sailed through entirely.
        "src": """
import param

class C:
    @param.depends("x", watch=True)
    async def bad(self):
        return 5
""",
        "expect_checks": {"WATCH_RETURNS_VALUE"},
    },
    "async_missing_hold_caught": {
        # Same gap, for the ungrouped-writes check.
        "src": """
class C:
    async def _update(self):
        self._a.value = 1
        self._b.value = 2
        self._c.update("x")
""",
        "expect_checks": {"MISSING_HOLD"},
    },
    "augassign_list_caught": {
        # self.items += [item] — list.__iadd__ mutates in place and rebinds
        # the same object, so the param may see old-is-new and skip watchers.
        # This used to pass silently: the AugAssign branch only checked
        # Subscript targets, not a plain Attribute target.
        "src": """
class C:
    def add(self, item):
        self.items += [item]
""",
        "expect_checks": {"MUTATING_PARAM_AUGASSIGN"},
    },
    "augassign_numeric_not_flagged": {
        # += on a plain number is normal (int has no __iadd__, so this is an
        # ordinary rebind that watchers see fine) — must not be flagged just
        # because the target shape matches the list case.
        "src": """
class C:
    def bump(self):
        self.counter += 1
""",
        "expect_checks": set(),
    },
    "helper_only_called_under_hold_not_flagged": {
        # examples/dashboard.py `_update_kpis` / wizard.py `_update_controls`:
        # every caller already holds, and hold is reentrant.
        "src": """
import panel as pn

class C:
    def _refresh(self, *events):
        with pn.io.hold():
            self._stepper.items = []
            self._update_controls()

    def _other(self):
        with pn.io.hold():
            self._update_controls()

    def _update_controls(self):
        self._back_btn.visible = False
        self._next_btn.label = "Submit"
        self._alert.visible = True
""",
        "expect_checks": set(),
    },
    "helper_also_called_outside_hold_flagged": {
        "src": """
import panel as pn

class C:
    def _refresh(self):
        with pn.io.hold():
            self._update_controls()

    def _other(self):
        self._update_controls()

    def _update_controls(self):
        self._back_btn.visible = False
        self._next_btn.label = "Submit"
        self._alert.visible = True
""",
        "expect_checks": {"MISSING_HOLD"},
    },
    "helper_passed_as_callback_flagged": {
        # Referenced without a call: the watcher invokes it outside any hold.
        "src": """
import panel as pn

class C:
    def __init__(self):
        self._btn.on_click(self._update_controls)
        with pn.io.hold():
            self._update_controls()

    def _update_controls(self, *events):
        self._back_btn.visible = False
        self._next_btn.label = "Submit"
        self._alert.visible = True
""",
        "expect_checks": {"MISSING_HOLD"},
    },
    "helper_never_called_flagged": {
        "src": """
class C:
    def _update_controls(self):
        self._back_btn.visible = False
        self._next_btn.label = "Submit"
        self._alert.visible = True
""",
        "expect_checks": {"MISSING_HOLD"},
    },
    "bind_to_function_returning_layout": {
        # The SKILL.md headline case.
        "src": """
import panel as pn

def make_entire_dashboard(selection):
    return pn.ui.Column(pn.ui.Typography(selection))

selector = pn.ui.Select(options=["a", "b"])
pn.ui.Column(pn.bind(make_entire_dashboard, selector)).servable()
""",
        "expect_checks": {"FLICKER_RECREATED_LAYOUT"},
    },
    "bind_to_method_returning_pane_in_list_kwarg": {
        "src": """
import panel as pn

class App:
    def _view(self, value):
        return pn.pane.Markdown(f"**{value}**")

    def __panel__(self):
        return pn.ui.Page(main=[pn.bind(self._view, self._select)])
""",
        "expect_checks": {"FLICKER_RECREATED_LAYOUT"},
    },
    "bind_to_function_returning_value_not_flagged": {
        # Returning a plain value lets Panel update one pane in place.
        "src": """
import panel as pn

def summary(selection):
    return f"**{selection}**"

selector = pn.ui.Select(options=["a", "b"])
pn.ui.Column(pn.ui.Markdown(pn.bind(summary, selector)))
""",
        "expect_checks": set(),
    },
    "bind_to_unresolvable_function_not_flagged": {
        "src": """
import panel as pn
from views import make_view

pn.ui.Column(pn.bind(make_view, 1))
""",
        "expect_checks": set(),
    },
    "depends_returns_from_param_widget": {
        # reviewing-panel-apps.md's Placeholder WRONG example.
        "src": """
import param
import panel as pn

class C:
    @param.depends("mode")
    def _details(self):
        if self.mode == "A":
            return pn.ui.FloatInput.from_param(self.param.amount)
        return pn.ui.Typography("No input needed")
""",
        "expect_checks": {"FLICKER_RECREATED_LAYOUT"},
    },
    "depends_returns_pmui_dialog": {
        "src": """
import param
import panel_material_ui as pmui

class C:
    @param.depends("open")
    def _dialog(self):
        return pmui.Dialog("hi", open=self.open)
""",
        "expect_checks": {"FLICKER_RECREATED_LAYOUT"},
    },
    "depends_returns_plain_value_not_flagged": {
        "src": """
import param
import panel as pn

class C:
    @param.depends("x")
    def _view(self):
        return pn.bind(len, self.x)
""",
        "expect_checks": set(),
    },
    "selector_default_none_from_param": {
        "src": """
import param
import panel as pn

class C(pn.viewable.Viewer):
    city = param.Selector(default=None, objects=["Paris", "Rome"])

    def __init__(self, **params):
        super().__init__(**params)
        self._radio = pn.ui.RadioBoxGroup.from_param(self.param.city)
        self._select = pn.ui.Select.from_param(self.param.city)
""",
        "expect_checks": {"RADIO_DEFAULT_NONE"},
    },
    "selector_real_default_from_param_not_flagged": {
        "src": """
import param
import panel as pn

class C(pn.viewable.Viewer):
    city = param.Selector(default="Paris", objects=["Paris", "Rome"])

    def __init__(self, **params):
        super().__init__(**params)
        self._radio = pn.ui.RadioBoxGroup.from_param(self.param.city)
""",
        "expect_checks": set(),
    },
    "selector_default_none_autocomplete_not_flagged": {
        # AutocompleteInput is the documented fix: it stays None.
        "src": """
import param
import panel as pn

class C(pn.viewable.Viewer):
    city = param.Selector(default=None, objects=["Paris", "Rome"])

    def __init__(self, **params):
        super().__init__(**params)
        self._input = pn.ui.AutocompleteInput.from_param(self.param.city)
""",
        "expect_checks": set(),
    },
    "select_value_none": {
        "src": """
import panel as pn

w = pn.ui.Select(options=["a", "b"], value=None)
""",
        "expect_checks": {"RADIO_DEFAULT_NONE"},
    },
    "explicit_base_init_is_super": {
        "src": """
import panel as pn

class C(pn.viewable.Viewer):
    def __init__(self, **params):
        self._toggle = pn.ui.RadioButtonGroup.from_param(self.param.chart_type)
        pn.viewable.Viewer.__init__(self, **params)
""",
        "expect_checks": {"FROM_PARAM_BEFORE_SUPER"},
    },
    "explicit_base_init_then_from_param_not_flagged": {
        "src": """
import panel as pn

class C(Base):
    def __init__(self, **params):
        Base.__init__(self, **params)
        self._toggle = pn.ui.RadioButtonGroup.from_param(self.param.chart_type)
""",
        "expect_checks": set(),
    },
    "any_param_reference_before_super": {
        "src": """
import panel as pn

class C(pn.viewable.Viewer):
    def __init__(self, **params):
        self._md = pn.pane.Markdown(self.param.title)
        self._text = pn.ui.TextInput(value=self.param.query)
        self._count = pn.bind(len, self.param.items)
        super().__init__(**params)
""",
        "expect_checks": {"FROM_PARAM_BEFORE_SUPER"},
        "expect_count": 3,
    },
    "param_methods_before_super_not_flagged": {
        "src": """
import panel as pn

class C(pn.viewable.Viewer):
    def __init__(self, **params):
        params = {**self.param.values(), **params}
        super().__init__(**params)
""",
        "expect_checks": set(),
    },
    "mutation_methods_flagged": {
        "src": """
class C:
    def f(self, item):
        self.items.extend([item])
        self.items.insert(0, item)
        self.items.pop()
        self.items.remove(item)
        self.items.sort()
        self.items.clear()
        self.mapping.update({"a": 1})
        self.mapping.update(a=1)
""",
        "expect_checks": {"MUTATING_PARAM_METHOD"},
        "expect_count": 8,
    },
    "placeholder_update_and_param_update_not_flagged": {
        "src": """
class C:
    def f(self, step):
        self.content.update(step)
        self.param.update(x=1)
""",
        "expect_checks": set(),
    },
    "slider_in_component_module_not_flagged": {
        # A component module of a multi-file app; app.py sets throttled.
        "src": """
import panel as pn

class Controls(pn.viewable.Viewer):
    def __init__(self, **params):
        super().__init__(**params)
        self._slider = pn.ui.IntSlider(start=0, end=10)
""",
        "expect_checks": set(),
    },
    "slider_in_servable_module_flagged": {
        "src": """
import panel as pn

pn.ui.IntSlider(start=0, end=10).servable()
""",
        "expect_checks": {"MISSING_THROTTLED"},
    },
    "modal_show_in_component_module_not_entry_point": {
        "src": """
import panel as pn

class Controls(pn.viewable.Viewer):
    def __init__(self, **params):
        super().__init__(**params)
        self._slider = pn.ui.IntSlider(start=0, end=10)
        self._modal = pn.ui.Modal("hi")

    def _open(self):
        self._modal.show()
""",
        "expect_checks": set(),
    },
    "annotated_selector_default_none_flagged": {
        "src": """
import param
import panel as pn

class C(pn.viewable.Viewer):
    city: str | None = param.Selector(default=None, objects=["Paris", "Rome"])

    def __init__(self, **params):
        super().__init__(**params)
        self._select = pn.ui.Select.from_param(self.param.city)
""",
        "expect_checks": {"RADIO_DEFAULT_NONE"},
    },
    "selector_default_none_scoped_per_class": {
        "src": """
import param
import panel as pn

class A(pn.viewable.Viewer):
    mode = param.Selector(default=None, objects=["fast", "accurate"])

class B(pn.viewable.Viewer):
    mode = param.Selector(default="fast", objects=["fast", "accurate"])

    def __init__(self, **params):
        super().__init__(**params)
        self._select = pn.ui.Select.from_param(self.param.mode)
""",
        "expect_checks": set(),
    },
    "two_bound_layouts_on_same_line": {
        "src": """
import panel as pn

def make_a(x):
    return pn.ui.Column(pn.ui.Typography(x))

def make_b(y):
    return pn.ui.Column(pn.ui.Typography(y))

pn.ui.Row(pn.bind(make_a, 1), pn.bind(make_b, 2))
""",
        "expect_checks": {"FLICKER_RECREATED_LAYOUT"},
        "expect_count": 2,
    },
}


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def _lint_source(source: str) -> list[preflight.Violation]:
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False, encoding="utf-8") as f:
        f.write(source)
        path = f.name
    try:
        return preflight.lint_file(path)
    finally:
        Path(path).unlink(missing_ok=True)


@pytest.mark.parametrize("name", CASES)
def test_wrong_fixture_triggers(name):
    case = CASES[name]
    assert case["check"] in {v.check for v in _lint_source(case["wrong"])}


@pytest.mark.parametrize("name", CASES)
def test_correct_fixture_is_clean(name):
    case = CASES[name]
    assert case["check"] not in {v.check for v in _lint_source(case["correct"])}


@pytest.mark.parametrize("name", REGRESSIONS)
def test_regression(name):
    case = REGRESSIONS[name]
    violations = _lint_source(case["src"])
    assert {v.check for v in violations} == case["expect_checks"]
    if "expect_count" in case:
        assert len(violations) == case["expect_count"]


EXAMPLES = sorted((Path(__file__).parent.parent / "examples").glob("*.py"))


@pytest.mark.parametrize("path", EXAMPLES, ids=[p.name for p in EXAMPLES])
def test_example_is_clean(path):
    assert [v.format(path.name) for v in preflight.lint_file(str(path))] == []


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
