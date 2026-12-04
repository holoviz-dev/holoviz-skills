"""The mocking-up-panel-apps skill's kit renders a working mockup set from a fresh copy."""

import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

KIT = (
    Path(__file__).parents[1]
    / "developing-with-holoviz"
    / "skills"
    / "mocking-up-panel-apps"
    / "assets"
    / "kit"
)


@pytest.fixture(scope="module")
def mockups(tmp_path_factory):
    root = tmp_path_factory.mktemp("mockups")
    shutil.copytree(KIT, root / "src", ignore=shutil.ignore_patterns("__pycache__"))
    subprocess.run([sys.executable, "render.py"], cwd=root / "src", check=True, capture_output=True)
    return root


def test_render_writes_every_page_and_the_index(mockups):
    sys.path.insert(0, str(KIT))
    try:
        from pages import PAGES, PHONE, TITLES
    finally:
        sys.path.remove(str(KIT))
    assert set(TITLES) == set(PAGES) and PHONE <= set(PAGES)
    index = (mockups / "index.html").read_text()
    for name in PAGES:
        assert (mockups / f"{name}.html").exists()
        assert f'href="{name}.html?annot"' in index


def test_every_page_has_the_theme_and_primitives_toggles(mockups):
    for html in mockups.glob("*.html"):
        text = html.read_text()
        assert "toggleTheme()" in text and "toggleAnnot()" in text
        assert 'class="plegend"' in text


def test_screens_annotate_primitives_with_known_kinds(mockups):
    kinds = {"ui", "panel", "plot", "custom"}
    for html in mockups.glob("0*.html"):
        found = set(re.findall(r'data-k="([^"]+)"', html.read_text()))
        assert found, html.name
        assert found <= kinds, html.name


def test_the_primary_comes_from_the_theme_only():
    css = (KIT / "base.css").read_text()
    assert "--primary:" not in css
    assert not re.search(r"#[0-9A-Fa-f]{3,8}\b", (KIT / "pages.py").read_text())
