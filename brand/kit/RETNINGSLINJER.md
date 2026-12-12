# PHome Aula – logo og farver

**Taskehuset:** skoletasken står under familiens tag – skole og dagtilbud, set hjemmefra.
Søster til PHome Madplans Grydehuset: samme tag, skorsten og bogstaver. Grøn = hjemmet (PHome), blå = tasken (Aula).
Navnet bruger samme farvedeling.

Alt bygges af `brand/lav_kit.py` (kør `python brand/lav_kit.py`). Ret dér – aldrig i de færdige filer.

## Filer
| Brug | Fil |
|---|---|
| Symbol | `taskehuset-symbol.svg` |
| Symbol under 48 px (bredere spalte og remme) | `taskehuset-symbol-lille.svg` |
| Én farve | `taskehuset-symbol-sort.svg` |
| Liggende med navn (standard) | `taskehuset-vandret.svg` |
| Stående med navn | `taskehuset-staaende.svg` |
| Kun navnet | `taskehuset-ordmaerke.svg` |
| På mørk bund | `taskehuset-symbol-moerk.svg`, `taskehuset-vandret-moerk.svg` |
| Home Assistant (integrationens ikon og logo) | `custom_components/phome_aula/brand/` – icon/logo (+ @2x og dark_), bygges af `brand/lav_ha_brand.py` |
| Overblik | `oversigt.png` |

## Farver
| Navn | HEX | RGB | Bruges til |
|---|---|---|---|
| Blæk | `#2C66D1` | 44 102 209 | tasken, "Aula" |
| Basilikum | `#2A8C50` | 42 140 80 | taget, "PHome" (som Madplan) |
| Creme | `#FFF4E2` | 255 244 226 | baggrund |
| Nat | `#1B2233` | 27 34 51 | mørk baggrund, tekst |
| Blæk lys | `#7DA2FF` | 125 162 255 | tasken på mørk bund |
| Basilikum lys | `#5CC283` | 92 194 131 | taget på mørk bund |

Kontrast (WCAG): blæk på hvid 5,4:1, basilikum på hvid 4,2:1. Lyse udgaver på nat 6,4:1 / 7,2:1. Brug nat til brødtekst.
Bevidst blå og grøn, ikke lilla – PHome Aula er uofficiel og må ikke ligne Aulas egen identitet.

## Frirum og mindste størrelse
- Frirum rundt om logoet: mindst **tagets højde** på alle sider.
- Symbol: mindst **16 px**. Under 48 px bruges den lille udgave.
- Liggende med navn: mindst **120 px** bred. Stående: mindst 80 px bred.

## Undgå
- Byt farverne om, eller tilføj farver, skygger og forløb.
- Fjern mellemrummet mellem tag og taske eller klappens spalte – det er det, der gør én-farve-udgaven læselig.
- Stræk, drej eller sæt navnet med en anden skrift (bogstaverne er tegnet til logoet).
- Brug Aulas eget logo, navn eller farver sammen med mærket.

## Åbne punkter
- Ordmærket er tegnet som mange korte linjestykker. Lav det om til rigtige buer før skilte/skæring.
- Ingen varemærkesøgning er lavet.
