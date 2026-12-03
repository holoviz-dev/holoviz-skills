"""Write one HTML page per screen, and index.html, into the mockup directory (the parent of src/)."""

from kit_base import APP, OUT, page
from pages import PAGES, TITLES

for name, fn in PAGES.items():
    (OUT / f"{name}.html").write_text(fn())
items = "".join(
    f'<li><a href="{n}.html">{TITLES[n]}</a> <span class="cap">{n}.html · <a href="{n}.html?annot">with primitives</a></span></li>'
    for n in PAGES
)
(OUT / "index.html").write_text(
    page(
        f"{APP} mockups",
        f'<main style="padding:32px;max-width:960px;height:100vh;overflow:auto"><h1>{APP} mockups</h1>'
        '<p class="t2">Static screens; see README.md for the decisions they follow. '
        "The Primitives toggle (bottom right) labels what each element is built from.</p>"
        f'<ol style="line-height:30px">{items}</ol><p><a href="contact-sheet.png">Contact sheet</a></p></main>',
    )
)
print("wrote", len(PAGES), "pages to", OUT)
