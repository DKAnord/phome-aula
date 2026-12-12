"""Designbilleder til README fra prøvesiden (opdigtede børn). Kør: H tests/js/lav_proeve.py && H tools/design_billeder.py"""
import datetime
import pathlib

from playwright.sync_api import sync_playwright

ROD = pathlib.Path(__file__).resolve().parents[1]
SIDE = (ROD / "tests" / "js" / "proeve_samlet.html").as_uri()
UD = ROD / "docs" / "billeder" / "design"
UD.mkdir(parents=True, exist_ok=True)
BILLEDER = [  # navn, hash, bredde, højde, skala
    ("taskehuset-lys", "lys&tema=taskehuset&boern=3", 1100, 1330, 1),
    ("taskehuset-moerk", "tema=taskehuset&boern=3", 1100, 1330, 1),
    ("solnedgang-lys", "lys&tema=solnedgang&boern=3", 1100, 1330, 1),
    ("solnedgang-moerk", "tema=solnedgang&boern=3", 1100, 1330, 1),
    ("hav-lys", "lys&tema=hav&boern=3", 1100, 1330, 1),
    ("hav-moerk", "tema=hav&boern=3", 1100, 1330, 1),
    ("mobil-moerk-1barn", "tema=taskehuset&boern=1", 390, 844, 2),
    ("mobil-lys-3boern", "lys&tema=hav&boern=3", 390, 844, 2),
]

with sync_playwright() as p:
    br = p.chromium.launch(channel="chrome")
    for navn, hash_, b, h, skala in BILLEDER:
        ctx = br.new_context(viewport={"width": b, "height": h}, device_scale_factor=skala, locale="da-DK", reduced_motion="reduce")
        side = ctx.new_page()
        side.clock.set_fixed_time(datetime.datetime(2026, 12, 21, 14, 20))  # mandag før jul: fridage i ugen
        side.goto(SIDE + "#ren&" + hash_)
        side.add_style_tag(content="nav{display:none!important}")
        side.wait_for_timeout(1500)
        side.screenshot(path=str(UD / f"{navn}.png"))
        print("gemt", navn)
        ctx.close()
    br.close()
