"""Put every screen's light shot on one contact-sheet.png: desktop two per row, phones in a row below."""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
from pages import PAGES, PHONE  # noqa: E402

OUT = Path(__file__).parents[1]
desk = [n for n in PAGES if n not in PHONE]
phones = [n for n in PAGES if n in PHONE]
w, h, cols, pad, label = 720, 450, 2, 24, 28
ph_w = round(h * 390 / 844)
rows = -(-len(desk) // cols) + (1 if phones else 0)
width = max(cols * (w + pad), len(phones) * (ph_w + 3 * pad)) + pad
sheet = Image.new("RGB", (width, rows * (h + pad + label) + pad), "#eceff3")
draw = ImageDraw.Draw(sheet)
font = ImageFont.load_default(size=16)


def put(name, x, y, size):
    draw.text((x, y), name, fill="#1d2025", font=font)
    sheet.paste(Image.open(OUT / "shots" / f"{name}-light.png").resize(size), (x, y + label))


for i, n in enumerate(desk):
    put(n, pad + (i % cols) * (w + pad), pad + (i // cols) * (h + pad + label), (w, h))
y = pad + (rows - 1) * (h + pad + label)
for j, n in enumerate(phones):
    put(n, pad + j * (ph_w + 3 * pad), y, (ph_w, h))
sheet.save(OUT / "contact-sheet.png")
print("sheet", len(desk) + len(phones))
