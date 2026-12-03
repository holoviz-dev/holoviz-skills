"""Capture shots/<name>-{light,dark,annotated}.png for every screen, or today's app into ref/.

python capture.py                      # all screens
python capture.py 01-overview          # some screens
python capture.py --ref URL NAME       # ref/NAME-desktop.png and ref/NAME-phone.png from a running app
"""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent))
from pages import PAGES, PHONE  # noqa: E402

OUT = Path(__file__).parents[1]
DESKTOP = {"viewport": {"width": 1440, "height": 900}}
PHONE_VP = {"viewport": {"width": 390, "height": 844}, "device_scale_factor": 2}


def screens(b, names):
    shots = OUT / "shots"
    shots.mkdir(exist_ok=True)
    for theme in ("light", "dark"):
        for phone in (False, True):
            ctx = b.new_context(color_scheme=theme, **(PHONE_VP if phone else DESKTOP))
            pg = ctx.new_page()
            for n in names:
                if (n in PHONE) != phone:
                    continue
                for annot in (False, True) if theme == "light" else (False,):
                    pg.goto(
                        f"file://{OUT}/{n}.html?theme={theme}&png" + ("&annot" if annot else "")
                    )
                    pg.evaluate("document.fonts.ready")
                    pg.wait_for_timeout(300)
                    pg.screenshot(path=str(shots / f"{n}-{'annotated' if annot else theme}.png"))
            ctx.close()


def ref(b, url, name):
    out = OUT / "ref"
    out.mkdir(exist_ok=True)
    for label, opts in (("desktop", DESKTOP), ("phone", PHONE_VP)):
        ctx = b.new_context(**opts)
        pg = ctx.new_page()
        pg.goto(url, wait_until="networkidle")
        pg.wait_for_timeout(1500)
        pg.screenshot(path=str(out / f"{name}-{label}.png"))
        ctx.close()


if __name__ == "__main__":
    args = sys.argv[1:]
    with sync_playwright() as p:
        b = p.chromium.launch()
        if args[:1] == ["--ref"]:
            ref(b, args[1], args[2])
        else:
            screens(b, args or list(PAGES))
        b.close()
    print("captured", args or list(PAGES))
