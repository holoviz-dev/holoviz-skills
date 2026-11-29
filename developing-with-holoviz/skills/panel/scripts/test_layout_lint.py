"""Tests for layout_lint.py.

Fixtures are hand-built HTML with a known, deliberately-planted violation
(WRONG) and its fix (CORRECT), loaded via `file://` (no HTTP server needed).
Panel renders most components inside open shadow roots, which is where a
`document.querySelectorAll`-based walk goes blind, so the `shadow_*` fixtures
build their content with `attachShadow` to exercise that path the way a served
Panel app does; plain light-DOM fixtures alone would not.

`clean_realistic` is a small dashboard-shaped page (header, sidebar, KPI row,
button) checked across all three default widths — it must come back
violation-free, since a false positive on ordinary-looking content is the
failure mode that trains agents to ignore this tool.

Run with `pytest test_layout_lint.py` or `python test_layout_lint.py` (requires
pytest and `playwright install chromium` to have been run once).
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import layout_lint
import pytest
from playwright.sync_api import sync_playwright


def _shadow_page(inner_html: str, nested: bool = False) -> str:
    """A page whose content lives in an open shadow root, optionally two deep."""
    inner = inner_html.replace("`", "\\`")
    if nested:
        script = f"""
            const outer = document.getElementById('host').attachShadow({{mode: 'open'}});
            outer.innerHTML = '<div id="inner-host"></div>';
            const inner = outer.getElementById('inner-host').attachShadow({{mode: 'open'}});
            inner.innerHTML = `{inner}`;"""
    else:
        script = f"""
            document.getElementById('host').attachShadow({{mode: 'open'}}).innerHTML = `{inner}`;"""
    return f"""<!doctype html><html>
        <body style="margin:0; padding:40px; background:#ffffff;">
        <div id="host"></div><script>{script}</script>
        </body></html>"""


# ---------------------------------------------------------------------------
# Fixtures — one deliberately-planted violation per check, plus its fix
# ---------------------------------------------------------------------------

CASES: dict[str, dict] = {
    "overflow": {
        "check": "VIEWPORT_OVERFLOW",
        "width": 1400,
        "wrong": """<!doctype html><html><body style="margin:0">
            <div style="width:2000px; height:200px; background:#eee;">too wide</div>
            </body></html>""",
        "correct": """<!doctype html><html><body style="margin:0">
            <div style="max-width:100%; height:200px; background:#eee;">fits fine</div>
            </body></html>""",
    },
    "touch_target": {
        "check": "TOUCH_TARGET_TOO_SMALL",
        "width": 1400,
        "wrong": """<!doctype html><html><body style="margin:0; padding:40px;">
            <button style="width:20px; height:20px; padding:0;">x</button>
            </body></html>""",
        "correct": """<!doctype html><html><body style="margin:0; padding:40px;">
            <button style="width:48px; height:48px;">x</button>
            </body></html>""",
    },
    "thin_touch_target": {
        # Wide but under the 24px minimum height; a 36px-tall one is fine.
        "check": "TOUCH_TARGET_TOO_SMALL",
        "width": 1400,
        "wrong": """<!doctype html><html><body style="margin:0; padding:40px;">
            <button style="width:200px; height:16px; padding:0;">Apply</button>
            </body></html>""",
        "correct": """<!doctype html><html><body style="margin:0; padding:40px;">
            <button style="width:200px; height:36px;">Apply</button>
            </body></html>""",
    },
    "contrast": {
        "check": "LOW_CONTRAST",
        "width": 1400,
        "wrong": """<!doctype html><html>
            <body style="margin:0; padding:40px; background:#ffffff;">
            <p style="color:#cccccc; font-size:16px;">Hard to read text</p>
            </body></html>""",
        "correct": """<!doctype html><html>
            <body style="margin:0; padding:40px; background:#ffffff;">
            <p style="color:#222222; font-size:16px;">Easy to read text</p>
            </body></html>""",
    },
    "overlap": {
        "check": "ELEMENT_OVERLAP",
        "width": 1400,
        "wrong": """<!doctype html><html><body style="margin:0; padding:40px;">
            <div style="position:relative;">
              <div style="width:200px; height:100px; background:#ffcccc; position:relative;">A</div>
              <div style="width:200px; height:100px; background:#ccccff; position:relative;
                          margin-top:-60px; margin-left:80px;">B</div>
            </div></body></html>""",
        "correct": """<!doctype html><html><body style="margin:0; padding:40px;">
            <div style="position:relative;">
              <div style="width:200px; height:100px; background:#ffcccc; position:relative;">A</div>
              <div style="width:200px; height:100px; background:#ccccff; position:relative;
                          margin-top:10px;">B</div>
            </div></body></html>""",
    },
    "misaligned_left_edge": {
        "check": "MISALIGNED_LEFT_EDGE",
        "width": 1400,
        "wrong": """<!doctype html><html><body style="margin:0; padding:40px;"><div>
            <div class="card" style="width:300px; height:60px; background:#eee;
                        margin-bottom:8px; margin-left:0px;">Row 1</div>
            <div class="card" style="width:300px; height:60px; background:#eee;
                        margin-bottom:8px; margin-left:24px;">Row 2</div>
            <div class="card" style="width:300px; height:60px; background:#eee;
                        margin-bottom:8px; margin-left:0px;">Row 3</div>
            </div></body></html>""",
        "correct": """<!doctype html><html><body style="margin:0; padding:40px;"><div>
            <div class="card" style="width:300px; height:60px; background:#eee;
                        margin-bottom:8px;">Row 1</div>
            <div class="card" style="width:300px; height:60px; background:#eee;
                        margin-bottom:8px;">Row 2</div>
            <div class="card" style="width:300px; height:60px; background:#eee;
                        margin-bottom:8px;">Row 3</div>
            </div></body></html>""",
    },
    "font_scale": {
        "check": "FONT_SCALE_SPRAWL",
        "width": 1400,
        "wrong": """<!doctype html><html><body style="margin:0; padding:20px;">
            <p style="font-size:11px;">a</p><p style="font-size:13px;">b</p>
            <p style="font-size:15px;">c</p><p style="font-size:17px;">d</p>
            <p style="font-size:19px;">e</p><p style="font-size:21px;">f</p>
            <p style="font-size:23px;">g</p><p style="font-size:27px;">h</p>
            </body></html>""",
        "correct": """<!doctype html><html><body style="margin:0; padding:20px;">
            <p style="font-size:14px;">a</p><p style="font-size:14px;">b</p>
            <p style="font-size:16px;">c</p><p style="font-size:16px;">d</p>
            <p style="font-size:24px;">e</p>
            </body></html>""",
    },
    "shadow_contrast": {
        "check": "LOW_CONTRAST",
        "width": 1400,
        "wrong": _shadow_page('<p style="color:#bbbbbb; font-size:16px;">Hard to read</p>'),
        "correct": _shadow_page('<p style="color:#222222; font-size:16px;">Easy to read</p>'),
    },
    "nested_shadow_contrast": {
        "check": "LOW_CONTRAST",
        "width": 1400,
        "wrong": _shadow_page('<p style="color:#bbbbbb;">Hard to read</p>', nested=True),
        "correct": _shadow_page('<p style="color:#222222;">Easy to read</p>', nested=True),
    },
    "shadow_touch_target": {
        "check": "TOUCH_TARGET_TOO_SMALL",
        "width": 1400,
        "wrong": _shadow_page('<button style="width:20px; height:20px; padding:0;">x</button>'),
        "correct": _shadow_page('<button style="width:48px; height:48px;">x</button>'),
    },
    "shadow_background_inherited_from_host": {
        # The text sits in a shadow root whose host has the dark background, so
        # the background walk must step from the shadow root up to its host.
        "check": "LOW_CONTRAST",
        "width": 1400,
        "wrong": """<!doctype html><html><body style="margin:0; padding:40px;">
            <div id="host" style="background:#333333;"></div><script>
            document.getElementById('host').attachShadow({mode: 'open'}).innerHTML =
              '<p style="color:#555555;">Dark on dark</p>';
            </script></body></html>""",
        "correct": """<!doctype html><html><body style="margin:0; padding:40px;">
            <div id="host" style="background:#333333;"></div><script>
            document.getElementById('host').attachShadow({mode: 'open'}).innerHTML =
              '<p style="color:#ffffff;">Light on dark</p>';
            </script></body></html>""",
    },
    "translucent_text": {
        # rgba(0,0,0,0.3) renders light grey; scoring it as opaque black hides it.
        "check": "LOW_CONTRAST",
        "width": 1400,
        "wrong": """<!doctype html><html><body style="margin:0; padding:40px; background:#fff;">
            <p style="color:rgba(0, 0, 0, 0.3);">Faint text</p></body></html>""",
        "correct": """<!doctype html><html><body style="margin:0; padding:40px; background:#fff;">
            <p style="color:rgba(0, 0, 0, 0.87);">Readable text</p></body></html>""",
    },
    "translucent_background": {
        # White text on a 10% black wash over white is near-white on white.
        "check": "LOW_CONTRAST",
        "width": 1400,
        "wrong": """<!doctype html><html><body style="margin:0; padding:40px; background:#fff;">
            <div style="background:rgba(0, 0, 0, 0.1); padding:8px;">
            <p style="color:#ffffff;">Washed out</p></div></body></html>""",
        "correct": """<!doctype html><html><body style="margin:0; padding:40px; background:#fff;">
            <div style="background:rgba(0, 0, 0, 0.85); padding:8px;">
            <p style="color:#ffffff;">Readable</p></div></body></html>""",
    },
}

# A small dashboard-shaped page — header, sidebar (collapses under 600px),
# a 3-card KPI row, a button, body text — checked across ALL default widths.
# Must stay completely clean; this is the primary anti-false-positive guard.
CLEAN_REALISTIC_HTML = """<!doctype html>
<html><head><style>
  body { margin:0; font-family: sans-serif; background:#fafafa; color:#1a1a1a; }
  .header { height:56px; background:#1565c0; color:#fff; display:flex;
            align-items:center; padding:0 16px; font-size:18px; }
  .layout { display:flex; }
  .sidebar { width:220px; padding:16px; box-sizing:border-box; }
  .main { flex:1; padding:16px; box-sizing:border-box; max-width:100%; min-width:0; }
  .kpi-row { display:flex; gap:16px; flex-wrap:wrap; }
  .kpi-card { flex:1; min-width:100px; background:#fff; border-radius:8px; padding:16px;
              box-sizing:border-box; box-shadow:0 1px 3px rgba(0,0,0,0.1); }
  .kpi-card h3 { margin:0 0 8px 0; font-size:14px; color:#555; }
  .kpi-card .value { font-size:24px; font-weight:600; }
  .btn { display:inline-block; padding:10px 16px; min-width:44px; min-height:44px;
         box-sizing:border-box; background:#1565c0; color:#fff; border:none;
         border-radius:6px; font-size:14px; cursor:pointer; }
  p { font-size:14px; line-height:1.6; color:#333; }
  @media (max-width: 600px) {
    .layout { flex-direction: column; }
    .sidebar { width:100%; }
  }
</style></head>
<body>
  <div class="header">Sales Dashboard</div>
  <div class="layout">
    <div class="sidebar"><p>Filters</p><button class="btn">Apply</button></div>
    <div class="main">
      <div class="kpi-row">
        <div class="kpi-card"><h3>Revenue</h3><div class="value">$12,400</div></div>
        <div class="kpi-card"><h3>Units</h3><div class="value">340</div></div>
        <div class="kpi-card"><h3>Margin</h3><div class="value">28%</div></div>
      </div>
      <p>Select rows to filter the charts above.</p>
    </div>
  </div>
</body></html>
"""


# ---------------------------------------------------------------------------
# Regressions — edge cases validated manually during development, locked in
# ---------------------------------------------------------------------------

# position:absolute overlays (Tooltip/Dialog/SpeedDial-shaped elements) must
# NOT trigger ELEMENT_OVERLAP — check_overlap only considers static/relative.
ABSOLUTE_OVERLAY_HTML = """<!doctype html><html><body style="margin:0; padding:40px;">
    <div style="position:relative; width:300px; height:100px; background:#eee;">Card content</div>
    <div style="position:absolute; top:50px; left:250px; background:#333; color:#fff;
                padding:4px 8px; border-radius:4px; font-size:12px;">Tooltip</div>
    </body></html>"""

# cursor:pointer inherits into the icon inside a button; only the 48px button
# is a touch target, not its 16px svg/path.
ICON_BUTTON_HTML = _shadow_page(
    '<button style="width:48px; height:48px; cursor:pointer;">'
    '<svg width="16" height="16" viewBox="0 0 16 16"><path d="M0 0h16v16H0z"/></svg>'
    "</button>"
)

# Material Icons renders a ligature name ("check_circle") as a glyph; it is
# not text to score for contrast.
ICON_FONT_HTML = """<!doctype html><html><body style="margin:0; padding:40px; background:#fff;">
    <span style="font-family:'Material Icons'; color:#cccccc;">check_circle</span>
    </body></html>"""

# A fixed app bar over a padded main area is intentional overlap.
FIXED_HEADER_HTML = """<!doctype html><html><body style="margin:0;">
    <header style="position:fixed; top:0; left:0; right:0; height:56px; background:#1565c0;
                   color:#fff;"><span style="background:#0d47a1;">Title</span></header>
    <main style="padding-top:64px; background:#fafafa;"><p>Content</p></main>
    </body></html>"""

# A .pn-loading overlay that never clears must produce a LOAD_TIMEOUT
# violation and let the run continue to other widths, not crash and discard
# everything already collected.
STUCK_SPINNER_HTML = """<!doctype html><html><body>
    <div class="pn-loading" style="width:100px;height:100px;">stuck spinner, never clears</div>
    </body></html>"""

# The same, but inside a shadow root, where Panel's nested panes put it.
STUCK_SHADOW_SPINNER_HTML = _shadow_page(
    '<div class="pn-loading" style="width:100px;height:100px;">stuck, in a shadow root</div>'
)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        yield browser
        browser.close()


def _write_html(html: str) -> str:
    with tempfile.NamedTemporaryFile(mode="w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(html)
        return f.name


def _lint_html(browser, html: str, width: int) -> set[str]:
    path = _write_html(html)
    page = browser.new_page()
    try:
        page.goto(f"file://{path}")
        page.set_viewport_size({"width": width, "height": layout_lint.VIEWPORT_HEIGHT})
        assert layout_lint.wait_for_panel_loaded(page, timeout=5000)
        page.wait_for_timeout(50)
        dom = page.evaluate(layout_lint.DOM_EXTRACT_JS)
        return {v.check for v in layout_lint.run_checks(dom, width)}
    finally:
        page.close()
        Path(path).unlink(missing_ok=True)


@pytest.mark.parametrize("name", CASES)
def test_wrong_fixture_triggers(browser, name):
    case = CASES[name]
    assert case["check"] in _lint_html(browser, case["wrong"], case["width"])


@pytest.mark.parametrize("name", CASES)
def test_correct_fixture_is_clean(browser, name):
    case = CASES[name]
    assert case["check"] not in _lint_html(browser, case["correct"], case["width"])


@pytest.mark.parametrize("width", layout_lint.DEFAULT_WIDTHS)
def test_clean_realistic(browser, width):
    assert _lint_html(browser, CLEAN_REALISTIC_HTML, width) == set()


def test_absolute_overlay_not_flagged(browser):
    assert "ELEMENT_OVERLAP" not in _lint_html(browser, ABSOLUTE_OVERLAY_HTML, 1400)


def test_fixed_header_not_flagged(browser):
    assert "ELEMENT_OVERLAP" not in _lint_html(browser, FIXED_HEADER_HTML, 1400)


def test_icon_font_not_scored_for_contrast(browser):
    assert "LOW_CONTRAST" not in _lint_html(browser, ICON_FONT_HTML, 1400)


def test_icon_inside_button_not_a_touch_target(browser):
    assert "TOUCH_TARGET_TOO_SMALL" not in _lint_html(browser, ICON_BUTTON_HTML, 1400)


@pytest.mark.parametrize(
    "html", [STUCK_SPINNER_HTML, STUCK_SHADOW_SPINNER_HTML], ids=["light", "shadow"]
)
def test_load_timeout_reported_per_width(browser, html):
    path = _write_html(html)
    page = browser.new_page()
    try:
        violations = layout_lint.lint_page(page, f"file://{path}", widths=[1400, 768], timeout=1000)
    finally:
        page.close()
        Path(path).unlink(missing_ok=True)
    assert [v.check for v in violations] == ["LOAD_TIMEOUT", "LOAD_TIMEOUT"]


def test_unreachable_url_raises_connection_error(browser):
    page = browser.new_page()
    try:
        with pytest.raises(ConnectionError):
            layout_lint.lint_page(page, "http://localhost:1/nope", widths=[1400])
    finally:
        page.close()


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
