"""Logopakke til PHome Aula – Taskehuset (søster til PHome Madplans Grydehuset: samme tag, skorsten og bogstaver). Kør: python brand/lav_kit.py → brand/kit/
Alt er rene stier (ingen <text>, ingen transform); ordmærket er egne runde enkeltstregs-bogstaver."""
import math
import pathlib

UD = pathlib.Path(__file__).parent / "kit"
UD.mkdir(exist_ok=True)
F = lambda v: f"{v:.2f}".rstrip("0").rstrip(".")  # noqa: E731

BLAEK, BASILIKUM, CREME, NAT = "#2C66D1", "#2A8C50", "#FFF4E2", "#1B2233"  # blæk (tasken) + familiens grønne tag
BLAEK_LYS, BASILIKUM_LYS = "#7DA2FF", "#5CC283"  # på mørk bund (lysere, så de ikke drukner)


# ---------- symbolet ----------
def _sti(cmd, s, ox, oy):
    """Mini-stibygger: absolutte M/H/V/L/A/Z skaleret med s og flyttet (ox, oy)."""
    ud = []
    for c, *a in cmd:
        if c in "ML":
            ud.append(f"{c}{F(ox + a[0] * s)} {F(oy + a[1] * s)}")
        elif c == "H":
            ud.append(f"H{F(ox + a[0] * s)}")
        elif c == "V":
            ud.append(f"V{F(oy + a[0] * s)}")
        elif c == "A":  # r, sweep, x, y
            ud.append(f"A{F(a[0] * s)} {F(a[0] * s)} 0 0 {a[1]} {F(ox + a[2] * s)} {F(oy + a[3] * s)}")
        else:
            ud.append("Z")
    return " ".join(ud)


def symbol_dele(lille=False, dy=-10):
    """Skoletaske (krop, klap som buet spalte, to remme) under tag (30°) med skorsten.
    dy løfter mærket til optisk midte. lille = bredere spalte og remme til 16–32 px."""
    gab, rem, sk = (22, 28, 26) if lille else (14, 20, 20)
    y0 = 146  # klappens kant ved siden
    taske = [("M", 52, 114), ("H", 204), ("V", 186), ("A", 24, 1, 180, 210), ("H", 76), ("A", 24, 1, 52, 186), ("Z",),
             ("M", 52, y0), ("A", 28, 0, 80, y0 + 28), ("H", 176), ("A", 28, 0, 204, y0), ("V", y0 + gab),
             ("A", 28, 1, 176, y0 + 28 + gab), ("H", 80), ("A", 28, 1, 52, y0 + gab), ("Z",)]
    remme = [("M", 92 - rem / 2, 160), ("H", 92 + rem / 2), ("V", 200), ("H", 92 - rem / 2), ("Z",),
             ("M", 164 - rem / 2, 160), ("H", 164 + rem / 2), ("V", 200), ("H", 164 - rem / 2), ("Z",)]
    tag = [("M", 28, 104), ("L", 128, 104 - 100 * math.tan(math.radians(30))), ("L", 228, 104), ("Z",),
           ("M", 174, 50), ("H", 174 + sk), ("V", 90), ("H", 174), ("Z",)]
    return [(taske, "evenodd"), (remme, "nonzero"), (tag, "nonzero")]


def symbol_stier(s=1.0, ox=0.0, oy=0.0, farver=(BLAEK, BASILIKUM), **kw):
    """farver = (taske, tag); remmene har taskens farve."""
    f = (farver[0], farver[0], farver[1])
    return [(_sti(c, s, ox, oy + kw.get("dy", 0) * s), fv, r) for (c, r), fv in zip(symbol_dele(**kw), f)]


# ---------- ordmærket (y op, grundlinje 0, x-højde 100, versal 140, streg 20) ----------
W = 26


def _orient(p, fyld=True):
    a = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1]))  # y ned: positiv = med uret
    return p if (a > 0) == fyld else p[::-1]


def streg(a, b, n=8):
    v, r = math.atan2(b[1] - a[1], b[0] - a[0]), W / 2
    p = [(b[0] + r * math.cos(v - math.pi / 2 + math.pi * i / n), b[1] + r * math.sin(v - math.pi / 2 + math.pi * i / n)) for i in range(n + 1)]
    p += [(a[0] + r * math.cos(v + math.pi / 2 + math.pi * i / n), a[1] + r * math.sin(v + math.pi / 2 + math.pi * i / n)) for i in range(n + 1)]
    return [p]


def bue(c, r, a0, a1, n=32):
    a0, a1, h = math.radians(a0), math.radians(a1), W / 2
    ts = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    k = 1 if a1 > a0 else -1  # omløbsretning langs buen

    def ende(t, start):  # halvcirkel om buens endepunkt, fra vinkel start og en halv omgang i retning k
        return [(c[0] + r * math.cos(t) + h * math.cos(start + k * math.pi * i / 8),
                 c[1] + r * math.sin(t) + h * math.sin(start + k * math.pi * i / 8)) for i in range(9)]
    yd = [(c[0] + (r + h) * math.cos(t), c[1] + (r + h) * math.sin(t)) for t in ts]
    ind = [(c[0] + (r - h) * math.cos(t), c[1] + (r - h) * math.sin(t)) for t in reversed(ts)]
    return [yd + ende(a1, a1) + ind + ende(a0, a0 + math.pi)]


def ring(c, r, n=64):
    yd = [(c[0] + (r + W / 2) * math.cos(2 * math.pi * i / n), c[1] + (r + W / 2) * math.sin(2 * math.pi * i / n)) for i in range(n)]
    ind = [(c[0] + (r - W / 2) * math.cos(2 * math.pi * i / n), c[1] + (r - W / 2) * math.sin(2 * math.pi * i / n)) for i in range(n)]
    return [("fyld", yd), ("hul", ind)]


O, h = (50, 50), W / 2  # stregerne stopper en halv streg inden kanten, så runde ender flugter med o'et (0–100) og versalerne (0–140)
GLYFFER = {  # bredde, dele
    "P": (92, streg((h, h), (h, 140 - h)) + streg((h, 127), (52, 127)) + bue((52, 100), 27, 90, -90) + streg((52, 73), (h, 73))),
    "H": (102, streg((h, h), (h, 140 - h)) + streg((89, h), (89, 140 - h)) + streg((h, 72), (89, 72))),
    "o": (100, ring(O, 50 - h)),
    "m": (126, streg((h, h), (h, 100 - h)) + bue((38, 62), 25, 180, 0) + streg((63, 62), (63, h)) + bue((88, 62), 25, 180, 0)
          + streg((113, 62), (113, h))),
    "e": (100, bue(O, 50 - h, 0, 320) + streg((h, 50), (100 - h, 50))),
    "M": (146, streg((h, h), (h, 140 - h)) + streg((h, 127), (73, 40)) + streg((73, 40), (133, 127)) + streg((133, 127), (133, h))),
    "a": (100, ring(O, 50 - h) + streg((100 - h, h), (100 - h, 100 - h))),
    "d": (100, ring(O, 50 - h) + streg((100 - h, h), (100 - h, 140 - h))),
    "p": (100, ring(O, 50 - h) + streg((h, -40 + h), (h, 100 - h))),
    "l": (W, streg((h, h), (h, 140 - h))),
    "A": (110, streg((h, h), (55, 140 - h)) + streg((55, 140 - h), (110 - h, h)) + streg((29, 45), (81, 45))),
    "u": (84, streg((h, 42), (h, 100 - h)) + bue((42, 42), 29, 180, 360) + streg((71, h), (71, 100 - h))),
    "n": (84, streg((h, h), (h, 100 - h)) + bue((42, 58), 29, 180, 0) + streg((71, 58), (71, h))),
}
LUFT, ORDLUFT = 24, 64


def ord_stier(tekst, x, grund, s):
    """Returnerer (stidata, slut-x) for tekst sat fra x på grundlinjen grund (SVG-y) i skala s."""
    dele = []
    for t in tekst:
        if t == " ":
            x += ORDLUFT * s
            continue
        b, g = GLYFFER[t]
        for d in g:
            slags, p = d if isinstance(d, tuple) else ("fyld", d)
            q = [(x + px * s, grund - py * s) for px, py in p]
            dele.append("M" + " L".join(f"{F(a)} {F(b_)}" for a, b_ in _orient(q, slags == "fyld")) + " Z")
        x += (b + LUFT) * s
    return " ".join(dele), x - LUFT * s


def ord_bredde(tekst, s):
    return ord_stier(tekst, 0, 0, s)[1]


def gem(navn, w, h, lag, bund=None):
    bg = f'<rect width="{math.ceil(w)}" height="{math.ceil(h)}" fill="{bund}"/>' if bund else ""
    ind = "".join(f'<path fill="{f}" fill-rule="{r}" d="{d}"/>' for d, f, r in lag)
    (UD / navn).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {math.ceil(w)} {math.ceil(h)}"><title>PHome Aula</title>{bg}{ind}</svg>',
                           encoding="utf-8")


def ordmaerke(x, grund, s, farver):
    a, x1 = ord_stier("PHome", x, grund, s)
    b, x2 = ord_stier("Aula", x1 + ORDLUFT * s, grund, s)
    return [(a, farver[0], "nonzero"), (b, farver[1], "nonzero")], x2


# symbol, lille symbol, symbol på mørk bund
gem("taskehuset-symbol.svg", 256, 256, symbol_stier())
gem("taskehuset-symbol-lille.svg", 256, 256, symbol_stier(lille=True))
gem("taskehuset-symbol-moerk.svg", 256, 256, symbol_stier(farver=(BLAEK_LYS, BASILIKUM_LYS)))  # til mørk bund – ingen bagt baggrund
gem("taskehuset-symbol-sort.svg", 256, 256, symbol_stier(farver=("#000000", "#000000")))  # én farve

# liggende: symbol 256 høj, versalhøjde ≈ halvdelen af mærkets synlige højde
for navn, farver_s, farver_o in (("vandret", (BLAEK, BASILIKUM), (BASILIKUM, BLAEK)),
                                 ("vandret-moerk", (BLAEK_LYS, BASILIKUM_LYS), (CREME, BLAEK_LYS))):
    s = 0.56
    lag, x2 = ordmaerke(256 + 8, 128 + 140 * s / 2, s, farver_o)
    gem(f"taskehuset-{navn}.svg", x2 + 24, 256, symbol_stier(farver=farver_s) + lag)

# stående: symbol øverst, navnet centreret under
s = 0.5
bw = ord_bredde("PHome Aula", s)
B = max(bw + 48, 256)
lag, _ = ordmaerke((B - bw) / 2, 256 + 140 * s, s, (BASILIKUM, BLAEK))
gem("taskehuset-staaende.svg", B, 256 + 140 * s + 40, symbol_stier(ox=(B - 256) / 2) + lag)

# kun ordmærket
s = 1
bw = ord_bredde("PHome Aula", s)
lag, _ = ordmaerke(20, 160, s, (BASILIKUM, BLAEK))
gem("taskehuset-ordmaerke.svg", bw + 40, 220, lag)


# kontrast (WCAG) til brugsvejledningen
def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def kontrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


for a, b in ((BLAEK, "#FFFFFF"), (BASILIKUM, "#FFFFFF"), (BLAEK, CREME), (BASILIKUM, CREME), (CREME, NAT),
             (BLAEK_LYS, NAT), (BASILIKUM_LYS, NAT), (BLAEK_LYS, "#111111"), (BASILIKUM_LYS, "#111111")):
    print(f"kontrast {a} på {b}: {kontrast(a, b):.2f}")
print("ok", sorted(p.name for p in UD.glob("*.svg")))
