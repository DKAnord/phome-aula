"""Integrationens ikon og logo til HA (custom_components/phome_aula/brand/ – læses af HA's brands-komponent).
Kør med en Python, der har Pillow: H brand/lav_ha_brand.py (kør lav_kit.py først)."""
import pathlib
import re
import subprocess
import tempfile

from PIL import Image

KIT = pathlib.Path(__file__).parent / "kit"
UD = pathlib.Path(__file__).parents[1] / "custom_components" / "phome_aula" / "brand"
RENDER = pathlib.Path.home() / ".claude/plugins/cache/logo-design-skill/logo-design/1.4.5/skills/logo-design/scripts/render_png.py"
UD.mkdir(exist_ok=True)


def raa(svg: str, w: int, h: int) -> Image.Image:
    """Render stort og beskær til det synlige (HA vil have beskårne, gennemsigtige billeder)."""
    with tempfile.TemporaryDirectory() as d:
        ud = pathlib.Path(d) / "x.png"
        subprocess.run(["python", str(RENDER), str(KIT / svg), "-o", str(ud), "--width", str(w), "--height", str(h)], check=True,
                       capture_output=True)
        im = Image.open(ud)
        im.load()
    return im.crop(im.getbbox())


for forstavelse, symbol, vandret in (("", "taskehuset-symbol.svg", "taskehuset-vandret.svg"),
                                     ("dark_", "taskehuset-symbol-moerk.svg", "taskehuset-vandret-moerk.svg")):
    for k, efter in ((1, ""), (2, "@2x")):
        im = raa(symbol, 1024 * k, 1024 * k)  # ikon: kvadratisk, mærket centreret
        s = max(im.size)
        sq = Image.new("RGBA", (s, s))
        sq.paste(im, ((s - im.width) // 2, (s - im.height) // 2))
        sq.resize((256 * k, 256 * k), Image.LANCZOS).save(UD / f"{forstavelse}icon{efter}.png", optimize=True)
        vb = [float(x) for x in re.search(r'viewBox="([^"]+)"', (KIT / vandret).read_text(encoding="utf-8")).group(1).split()]
        im = raa(vandret, round(vb[2] / vb[3] * 1024 * k), 1024 * k)  # logo: korteste side 128–256 (@2x: 256–512)
        h = 158 * k
        im.resize((round(im.width * h / im.height), h), Image.LANCZOS).save(UD / f"{forstavelse}logo{efter}.png", optimize=True)
for p in sorted(UD.iterdir()):
    print(p.name, Image.open(p).size, p.stat().st_size)
