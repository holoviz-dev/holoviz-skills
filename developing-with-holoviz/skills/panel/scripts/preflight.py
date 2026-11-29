#!/usr/bin/env python3
"""Static lint for generated Panel/`panel.ui` app code.

Greps the mechanical anti-patterns already documented in reviewing-panel-apps.md
and troubleshooting-panel-apps.md, before the first `panel serve`. Cheap and deterministic —
run this before spending a screenshot on a visual check.

Usage:
    python preflight.py app.py [more_files.py ...]

If clean, prints `preflight: clean (N file(s) checked)` and exits 0. Otherwise
prints one line per violation and exits 1:
    file:line: [CHECK_ID] message (see reviewing-panel-apps.md#anchor)

All checks are AST-based (no source-text regexes), so they don't fire on
docstrings/comments/strings and aren't sensitive to line breaks inside a call.
Checks that walk a single function's body use `iter_own_scope`, which — unlike
`ast.walk` — does not descend into nested `def`/`lambda`/`class`, so a construct
inside a nested closure isn't misattributed to the enclosing method.

MISSING_HOLD skips a method whose every reference in its class is a
`self.<method>()` call inside a `with ...hold():` block (hold is reentrant).
Calls from other classes or modules aren't followed, so read the flagged line
before editing.
"""

from __future__ import annotations

import ast
import sys
from dataclasses import dataclass

LAYOUT_CONSTRUCTOR_SUFFIXES = (
    "Column",
    "Row",
    "Paper",
    "Grid",
    "Container",
    "Card",
    "Tabs",
    "Accordion",
    "GridSpec",
    "GridBox",
    "FlexBox",
    "Drawer",
    "Dialog",
    "WidgetBox",
    "Page",
)
PANEL_MODULES = ("panel", "panel_material_ui")
# Single-select widgets that coerce a None value to their first option.
COERCING_SELECT_NAMES = ("RadioBoxGroup", "RadioButtonGroup", "Select")
MUTATING_METHODS = ("append", "extend", "insert", "pop", "remove", "sort", "clear", "update")
# `self.param.<x>` names that are Parameters methods rather than parameters.
PARAMETERS_METHODS = frozenset(
    ("watch", "watch_values", "unwatch", "update", "values", "objects", "trigger")
    + ("add_parameter", "method_dependencies", "schema", "serialize_parameters", "pprint")
)
SLIDER_SUFFIX = "Slider"
SCOPE_NODES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)
WITH_NODES = (ast.With, ast.AsyncWith)
BRANCHING_NODES = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.TryStar)
MIN_UNGROUPED_WRITES = 3  # below this, batching under pn.io.hold() isn't worth it
FuncDef = ast.FunctionDef | ast.AsyncFunctionDef
CONTAINER_LITERAL_NODES = ast.List | ast.Tuple | ast.Set | ast.ListComp | ast.SetComp


@dataclass
class Violation:
    line: int
    check: str
    message: str
    doc: str

    def format(self, path: str) -> str:
        return f"{path}:{self.line}: [{self.check}] {self.message} (see {self.doc})"


# ---------------------------------------------------------------------------
# AST helpers
# ---------------------------------------------------------------------------


def iter_own_scope(node: ast.AST):
    """DFS over *node*'s descendants, without crossing into a nested scope.

    Unlike `ast.walk`, this stops descending at a nested FunctionDef/
    AsyncFunctionDef/Lambda/ClassDef, so a `return` or a call inside a nested
    helper is never attributed to the enclosing function.
    """
    stack = list(ast.iter_child_nodes(node))
    while stack:
        child = stack.pop()
        yield child
        if isinstance(child, SCOPE_NODES):
            continue
        stack.extend(ast.iter_child_nodes(child))


def _call_name(node: ast.AST) -> str | None:
    """Trailing name of a Call's func, e.g. `pn.ui.Row(...)` -> 'Row'."""
    if not isinstance(node, ast.Call):
        return None
    func = node.func
    if isinstance(func, ast.Attribute):
        return func.attr
    if isinstance(func, ast.Name):
        return func.id
    return None


def _is_self_attr(node: ast.AST, name: str | None = None) -> bool:
    """True if *node* is `self.<attr>` (optionally a specific `name`)."""
    if not (isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)):
        return False
    if node.value.id != "self":
        return False
    return name is None or node.attr == name


def _decorator_depends_call(dec: ast.AST) -> ast.Call | None:
    """The Call node if *dec* is a call to `depends`.

    Matched on the trailing attribute/name only, so `@param.depends(...)`,
    `@pn.depends(...)` (Panel's re-export), and a bare `@depends(...)` from
    `from param import depends` all qualify.
    """
    if isinstance(dec, ast.Call) and _call_name(dec) == "depends":
        return dec
    return None


def _kwarg_is(call: ast.Call, kwarg: str, value) -> bool:
    return any(
        kw.arg == kwarg and isinstance(kw.value, ast.Constant) and kw.value.value is value
        for kw in call.keywords
    )


def _dotted(node: ast.AST) -> list[str]:
    """`pn.ui.Row` -> ['pn', 'ui', 'Row']; [] if not a plain Name/Attribute chain."""
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name):
        return []
    parts.append(node.id)
    return parts[::-1]


def panel_aliases(tree: ast.Module) -> set[str]:
    """Names bound to panel / panel_material_ui (or one of their submodules)."""
    aliases: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] in PANEL_MODULES:
                    aliases.add(alias.asname or alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            if node.module.split(".")[0] in PANEL_MODULES:
                aliases.update(a.asname or a.name for a in node.names if a.name[:1].islower())
    return aliases


def _creates_component(node: ast.AST, aliases: set[str]) -> bool:
    """True if *node* constructs a Panel layout, widget or pane.

    Matches `pn.ui.Row(...)`, `pn.pane.Markdown(...)`, `pn.ui.FloatInput.from_param(...)`
    (any capitalized name reached through a Panel module alias), and a bare
    layout name such as `Row(...)` imported directly.
    """
    if not isinstance(node, ast.Call):
        return False
    if _call_name(node) in LAYOUT_CONSTRUCTOR_SUFFIXES:
        return True
    parts = _dotted(node.func)
    if len(parts) < 2 or parts[0] not in aliases:
        return False
    if parts[-1] == "from_param":
        return parts[-2][:1].isupper()
    return parts[-1][:1].isupper()


def _returns_component(func: FuncDef, aliases: set[str]) -> ast.Return | None:
    for node in iter_own_scope(func):
        if isinstance(node, ast.Return) and _creates_component(node.value, aliases):
            return node
    return None


def _returns_nonnull_value(func: FuncDef) -> ast.Return | None:
    for node in iter_own_scope(func):
        if isinstance(node, ast.Return) and node.value is not None:
            if not (isinstance(node.value, ast.Constant) and node.value.value is None):
                return node
    return None


def _find_super_init_line(func: FuncDef) -> int | None:
    """Line of `super().__init__(...)` or an explicit `Base.__init__(self, ...)`."""
    for node in iter_own_scope(func):
        if not (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "__init__"
        ):
            continue
        target = node.func.value
        is_super = isinstance(target, ast.Call) and _call_name(target) == "super"
        is_explicit = (
            bool(node.args) and isinstance(node.args[0], ast.Name) and (node.args[0].id == "self")
        )
        if is_super or is_explicit:
            return node.lineno
    return None


def _param_refs_before(func: FuncDef, boundary_line: int) -> list[ast.Attribute]:
    """`self.param.<name>` parameter references on lines before *boundary_line*."""
    refs = {}
    for node in iter_own_scope(func):
        if (
            isinstance(node, ast.Attribute)
            and _is_self_attr(node.value, "param")
            and node.attr not in PARAMETERS_METHODS
            and node.lineno < boundary_line
        ):
            refs.setdefault(node.lineno, node)
    return list(refs.values())


def _is_hold_context(node: ast.With | ast.AsyncWith) -> bool:
    return any(
        isinstance(item.context_expr, ast.Call) and _call_name(item.context_expr) == "hold"
        for item in node.items
    )


def _sub_bodies(stmt: ast.stmt) -> list[list[ast.stmt]]:
    """Statement lists nested directly inside a branching statement."""
    bodies = [
        body for attr in ("body", "orelse", "finalbody") if (body := getattr(stmt, attr, None))
    ]
    return bodies + [handler.body for handler in getattr(stmt, "handlers", [])]


def _is_redraw_write(stmt: ast.stmt) -> bool:
    """True if *stmt* is a property write Panel would redraw on.

    Either `x.y = ...` where `x` is itself an attribute (e.g.
    `self._widget.value =`), or `.update(...)` on such an attribute (the
    Placeholder/pane idiom, e.g. `self._content.update(step)`) — a method call
    rather than an assignment, but the same redraw-per-call cost `pn.io.hold()`
    exists to batch.
    """
    if isinstance(stmt, ast.Assign):
        return any(
            isinstance(t, ast.Attribute) and isinstance(t.value, ast.Attribute)
            for t in stmt.targets
        )
    if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
        func = stmt.value.func
        return (
            isinstance(func, ast.Attribute)
            and func.attr == "update"
            and isinstance(func.value, ast.Attribute)
        )
    return False


def _ungrouped_redraw_writes(func: FuncDef) -> list[ast.stmt]:
    """Redraw-triggering writes in *func* that aren't inside a `pn.io.hold()`."""
    hits: list[ast.stmt] = []

    def walk(body: list[ast.stmt], inside_hold: bool) -> None:
        for stmt in body:
            if isinstance(stmt, WITH_NODES):
                walk(stmt.body, inside_hold or _is_hold_context(stmt))
            elif isinstance(stmt, BRANCHING_NODES):
                for sub in _sub_bodies(stmt):
                    walk(sub, inside_hold)
            elif not inside_hold and _is_redraw_write(stmt):
                hits.append(stmt)

    walk(func.body, False)
    return hits


# ---------------------------------------------------------------------------
# Checks — each takes the parsed module and returns its violations
# ---------------------------------------------------------------------------


FLICKER_DOC = "reviewing-panel-apps.md#flickering-from-recreated-components"
MUTATION_DOC = "reviewing-panel-apps.md#mutating-instead-of-reassigning"


def _check_depends(func: FuncDef, aliases: set[str]) -> list[Violation]:
    depends = next(
        (call for dec in func.decorator_list if (call := _decorator_depends_call(dec))), None
    )
    if depends is None:
        return []

    if _kwarg_is(depends, "watch", True):
        ret = _returns_nonnull_value(func)
        if ret is None:
            return []
        return [
            Violation(
                ret.lineno,
                "WATCH_RETURNS_VALUE",
                f"`{func.name}` is @param.depends(..., watch=True) but returns a value — "
                "watch=True is for side effects (won't be displayed anywhere); split into "
                "a watch=True updater plus a plain @param.depends view method.",
                "reviewing-panel-apps.md#watch-vs-depends-misuse",
            )
        ]

    ret = _returns_component(func, aliases)
    if ret is None:
        return []
    return [
        Violation(
            ret.lineno,
            "FLICKER_RECREATED_LAYOUT",
            f"`{func.name}` is @param.depends (no watch=True) and returns a newly "
            "constructed layout/widget/pane — recreates it on every dependency change, "
            "causing flicker. Create once in __init__, update properties or use "
            "pn.pane.Placeholder instead.",
            FLICKER_DOC,
        )
    ]


def _check_from_param_before_super(func: FuncDef) -> list[Violation]:
    boundary = _find_super_init_line(func)
    if boundary is None:
        return []
    return [
        Violation(
            ref.lineno,
            "FROM_PARAM_BEFORE_SUPER",
            f"`self.param.{ref.attr}` referenced before super().__init__() — the instance "
            "parameter doesn't exist yet, so a widget, pane or pn.bind made from it binds "
            "to the class parameter: widget edits overwrite the class default and this "
            "instance's watchers never fire. Move it after super().__init__().",
            "reviewing-panel-apps.md#from_param-widgets-created-before-super",
        )
        for ref in _param_refs_before(func, boundary)
    ]


def _check_missing_hold(func: FuncDef) -> list[Violation]:
    hits = _ungrouped_redraw_writes(func)
    if len(hits) < MIN_UNGROUPED_WRITES:
        return []
    return [
        Violation(
            hits[0].lineno,
            "MISSING_HOLD",
            f"`{func.name}` makes {len(hits)} ungrouped widget/pane property assignments — "
            "wrap in `with pn.io.hold(): ...` to batch into one redraw. If every caller "
            "outside this class already wraps the call in `pn.io.hold()`, it is fine as-is.",
            "panel/SKILL.md#performance",
        )
    ]


def _methods_only_called_under_hold(cls: ast.ClassDef) -> set[int]:
    """ids of undecorated methods of *cls* referenced only as `self.m()` inside a hold.

    A method also referenced any other way (passed as a callback, called outside
    a hold, or decorated with a watcher) is excluded.
    """
    refs: dict[str, list[ast.Attribute]] = {}
    held: set[int] = set()

    def visit(node: ast.AST, in_hold: bool) -> None:
        if isinstance(node, WITH_NODES) and _is_hold_context(node):
            for item in node.items:
                visit(item, in_hold)
            for stmt in node.body:
                visit(stmt, True)
            return
        if isinstance(node, SCOPE_NODES):
            in_hold = False
        if isinstance(node, ast.Call) and _is_self_attr(node.func) and in_hold:
            held.add(id(node.func))
        if _is_self_attr(node):
            refs.setdefault(node.attr, []).append(node)
        for child in ast.iter_child_nodes(node):
            visit(child, in_hold)

    visit(cls, False)
    return {
        id(item)
        for item in cls.body
        if isinstance(item, FuncDef)
        and not item.decorator_list
        and (calls := refs.get(item.name))
        and all(id(ref) in held for ref in calls)
    }


def _resolve_bound_function(
    target: ast.AST, functions: dict[str, FuncDef], methods: dict[str, FuncDef]
) -> FuncDef | None:
    if isinstance(target, ast.Name):
        return functions.get(target.id)
    if _is_self_attr(target):
        return methods.get(target.attr)
    return None


def _layout_children(call: ast.Call):
    for value in [*call.args, *(kw.value for kw in call.keywords)]:
        if isinstance(value, ast.List | ast.Tuple):
            yield from value.elts
        else:
            yield value


def check_bound_layouts(tree: ast.Module, aliases: set[str]) -> list[Violation]:
    """`pn.ui.Column(pn.bind(fn, ...))` where `fn` returns a new layout/widget/pane.

    `fn` is resolved to a function in the same module, or to a method of the
    enclosing class for `pn.bind(self.method, ...)`.
    """
    functions = {n.name: n for n in tree.body if isinstance(n, FuncDef)}
    scopes = [(tree, {})] + [
        (cls, {n.name: n for n in cls.body if isinstance(n, FuncDef)})
        for cls in ast.walk(tree)
        if isinstance(cls, ast.ClassDef)
    ]
    found: dict[tuple[int, int], Violation] = {}
    for scope, methods in scopes:
        for node in ast.walk(scope):
            if not (
                _creates_component(node, aliases)
                and _call_name(node) in LAYOUT_CONSTRUCTOR_SUFFIXES
            ):
                continue
            for child in _layout_children(node):
                if not (isinstance(child, ast.Call) and _call_name(child) == "bind" and child.args):
                    continue
                func = _resolve_bound_function(child.args[0], functions, methods)
                if func is None or not _returns_component(func, aliases):
                    continue
                found[(child.lineno, child.col_offset)] = Violation(
                    child.lineno,
                    "FLICKER_RECREATED_LAYOUT",
                    f"`pn.bind({func.name}, ...)` is a layout child and `{func.name}` returns "
                    "a newly constructed layout/widget/pane — the whole subtree is rebuilt on "
                    "every change, causing flicker. Build the components once and bind or "
                    "update their properties instead.",
                    FLICKER_DOC,
                )
    return list(found.values())


def check_function_level(tree: ast.Module, aliases: set[str]) -> list[Violation]:
    hold_safe: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            hold_safe |= _methods_only_called_under_hold(node)
    violations: list[Violation] = []
    for node in ast.walk(tree):
        if not isinstance(node, FuncDef):
            continue
        violations += _check_depends(node, aliases)
        if node.name == "__init__":
            violations += _check_from_param_before_super(node)
        elif id(node) not in hold_safe:
            violations += _check_missing_hold(node)
    return violations


def _class_none_default_selectors(cls: ast.ClassDef) -> set[str]:
    """Names of `param.Selector(default=None, ...)` parameters defined on *cls*."""
    names: set[str] = set()
    for stmt in cls.body:
        if isinstance(stmt, ast.Assign):
            targets = stmt.targets
            value = stmt.value
        elif isinstance(stmt, ast.AnnAssign) and stmt.value is not None:
            targets = [stmt.target]
            value = stmt.value
        else:
            continue
        if _call_name(value) in ("Selector", "ObjectSelector") and _kwarg_is(
            value, "default", None
        ):
            names.update(t.id for t in targets if isinstance(t, ast.Name))
    return names


def check_radio_default_none(tree: ast.Module) -> list[Violation]:
    by_class = {
        id(node): _class_none_default_selectors(node)
        for node in ast.walk(tree)
        if isinstance(node, ast.ClassDef)
    }
    all_none_params = set().union(*by_class.values()) if by_class else set()
    violations: list[Violation] = []

    def visit(node: ast.AST, cls_none_params: set[str] | None) -> None:
        if isinstance(node, ast.ClassDef):
            cls_none_params = by_class[id(node)]
        if isinstance(node, ast.Call):
            parts = _dotted(node.func)
            if parts[-2:-1] and parts[-1] == "from_param":
                widget = parts[-2]
                arg = node.args[0] if node.args else None
                if (
                    isinstance(arg, ast.Attribute)
                    and isinstance(arg.value, ast.Attribute)
                    and arg.value.attr == "param"
                ):
                    pool = (
                        cls_none_params
                        if cls_none_params is not None and _is_self_attr(arg.value, "param")
                        else all_none_params
                    )
                    hit = arg.attr in pool
                else:
                    hit = False
            else:
                widget = _call_name(node)
                hit = _kwarg_is(node, "value", None) or _kwarg_is(node, "default", None)
            if widget in COERCING_SELECT_NAMES and hit:
                violations.append(
                    Violation(
                        node.lineno,
                        "RADIO_DEFAULT_NONE",
                        f"{widget} bound to a None value — it coerces to and displays the first "
                        "option, so picking that option fires no event. Set a real default, add "
                        "a sentinel option, or use AutocompleteInput.",
                        "troubleshooting-panel-apps.md"
                        "#first-option-cant-be-selected-selection-widget-with-defaultnone",
                    )
                )
        for child in ast.iter_child_nodes(node):
            visit(child, cls_none_params)

    visit(tree, None)
    return violations


def _is_dict_style_update(call: ast.Call) -> bool:
    """`.update(k=v)` / `.update({...})` / `.update(dict(...))`, not `Placeholder.update(obj)`."""
    if call.keywords:
        return True
    return len(call.args) == 1 and (
        isinstance(call.args[0], ast.Dict | ast.DictComp) or _call_name(call.args[0]) == "dict"
    )


def check_mutating_params(tree: ast.Module) -> list[Violation]:
    """In-place mutation of `self.<name>` where `<name>` has no leading underscore.

    The underscore is this codebase's convention for "private instance state,
    not a watched param" (see panel/SKILL.md naming conventions), so excluding
    it keeps the noise down. `.update()` is only flagged in its dict form, since
    `.update(obj)` is also how content is pushed into a `pn.pane.Placeholder`.
    """
    violations = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr in MUTATING_METHODS
            and _is_self_attr(node.func.value)
            and not node.func.value.attr.startswith("_")
            and node.func.value.attr != "param"
            and (node.func.attr != "update" or _is_dict_style_update(node))
        ):
            attr, method = node.func.value.attr, node.func.attr
            violations.append(
                Violation(
                    node.lineno,
                    "MUTATING_PARAM_METHOD",
                    f"In-place `.{method}()` on `self.{attr}` — won't trigger watchers if this "
                    f"is a param. Build a new object and reassign it, e.g. `self.{attr} = "
                    f"self.{attr} + [item]` or `self.{attr} = {{**self.{attr}, key: value}}`.",
                    MUTATION_DOC,
                )
            )
        if isinstance(node, ast.Assign | ast.AugAssign):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if (
                    isinstance(target, ast.Subscript)
                    and _is_self_attr(target.value)
                    and not target.value.attr.startswith("_")
                ):
                    violations.append(
                        Violation(
                            node.lineno,
                            "MUTATING_PARAM_ITEM",
                            f"In-place item assignment on `self.{target.value.attr}` — won't "
                            "trigger watchers if this is a param. Reassign the whole object "
                            "instead.",
                            MUTATION_DOC,
                        )
                    )
        # Scoped to a container-literal RHS so ordinary numeric accumulators
        # (`self.counter += 1`) aren't flagged — there's no type info here, so
        # the RHS shape is the only available signal.
        if (
            isinstance(node, ast.AugAssign)
            and isinstance(node.op, ast.Add)
            and isinstance(node.target, ast.Attribute)
            and _is_self_attr(node.target)
            and not node.target.attr.startswith("_")
            and isinstance(node.value, CONTAINER_LITERAL_NODES)
        ):
            attr = node.target.attr
            violations.append(
                Violation(
                    node.lineno,
                    "MUTATING_PARAM_AUGASSIGN",
                    f"`self.{attr} += ...` against a list/tuple/set literal — list.__iadd__ "
                    "mutates in place and rebinds the same object, so the param may not "
                    f"detect a change and skip watchers. Reassign instead: `self.{attr} = "
                    f"self.{attr} + [...]`.",
                    MUTATION_DOC,
                )
            )
    return violations


def _is_entry_point_call(node: ast.Call) -> bool:
    name = _call_name(node)
    if name in ("extension", "servable", "serve"):
        return True
    if name == "show":
        # Exclude component methods like `self._modal.show()` inside a Viewer class.
        return not (isinstance(node.func, ast.Attribute) and _is_self_attr(node.func.value))
    return False


def check_throttled(tree: ast.Module) -> list[Violation]:
    """Sliders without throttling, in a module that sets up or serves the app.

    A component module in a multi-file app neither calls `pn.extension` nor
    marks anything servable; the entry point that does is where throttling is
    configured, so only that module is checked.
    """
    has_slider = False
    has_throttled = False
    is_entry_point = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = _call_name(node)
            if name and name.endswith(SLIDER_SUFFIX):
                has_slider = True
            if _is_entry_point_call(node):
                is_entry_point = True
            if name == "extension" and _kwarg_is(node, "throttled", True):
                has_throttled = True
        # pn.config.throttled = True
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant):
            has_throttled = has_throttled or any(
                isinstance(target, ast.Attribute)
                and target.attr == "throttled"
                and isinstance(target.value, ast.Attribute)
                and target.value.attr == "config"
                and node.value.value is True
                for target in node.targets
            )
    if not (has_slider and is_entry_point and not has_throttled):
        return []
    return [
        Violation(
            1,
            "MISSING_THROTTLED",
            "Sliders are used but throttled mode isn't set (`pn.extension(throttled=True)` "
            "or `pn.config.throttled = True`) — every drag pixel fires a callback instead "
            "of only on release.",
            "panel/SKILL.md#widgets-and-extensions",
        )
    ]


def lint_file(path: str) -> list[Violation]:
    with open(path, encoding="utf-8") as f:
        source = f.read()
    try:
        tree = ast.parse(source, filename=path)
    except SyntaxError as e:
        return [Violation(e.lineno or 1, "SYNTAX_ERROR", str(e), "-")]
    aliases = panel_aliases(tree)
    violations = [
        *check_function_level(tree, aliases),
        *check_bound_layouts(tree, aliases),
        *check_radio_default_none(tree),
        *check_mutating_params(tree),
        *check_throttled(tree),
    ]
    violations.sort(key=lambda v: v.line)
    return violations


def main(argv: list[str]) -> int:
    if not argv:
        print("usage: python preflight.py app.py [more_files.py ...]", file=sys.stderr)
        return 2
    total = 0
    for path in argv:
        violations = lint_file(path)
        for v in violations:
            print(v.format(path))
        total += len(violations)
    if total == 0:
        print(f"preflight: clean ({len(argv)} file(s) checked)")
        return 0
    print(f"\npreflight: {total} violation(s) across {len(argv)} file(s)", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
