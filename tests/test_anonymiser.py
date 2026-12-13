# Ren logik (ingen HA). Kør: python3 tests/test_anonymiser.py
import json
import pathlib
import sys
from datetime import date

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "custom_components" / "phome_aula"))
import anonymiser  # noqa: E402
import prompt  # noqa: E402
import tolk  # noqa: E402

B2 = [
    {"id": 11, "navn": "Ida Test Jensen", "fornavn": "Ida", "institution": "Solsikken", "gruppe": "Mariehønen"},
    {"id": 12, "navn": "Bo Test Jensen", "fornavn": "Bo", "institution": "Skovskolen", "gruppe": "2.A"},
]
D = date(2026, 12, 14)

# --- 1. Flere børn, fulde navne, institutioner, grupper, possessiver og ordgrænser ---
a = anonymiser.Anonymiser(
    boern=B2,
    afsender="Mette Nielsen (Mariehønen)",
    foraeldre=["Anne Test Jensen", "Peter Test Jensen"],
    personer=["morfar", "Tante Lise"],
    klassekammerater=["Emma", "Mads Sørensen"],
)

raat = (
    "Hej Anne Test Jensen! Ida Test Jensen og Bo skal i skoven med Mariehønen og 2.A. "
    "Husk Idas regntøj, Ida's gummistøvler, Bos madpakke og Bo's drikkedunk. "
    "Solsikkens bus kører kl. 09.00 fra Skovskolen. "
    "Morfar og Tante Lise må gerne hente. Vi skal ikke blande fodbold, nabo eller børnehaven 2 gange ind i det. "
    "Emma og Mads Sørensen (Mads' mor) kommer også. Kh. Mette Nielsen"
)
skjult = a.skjul(raat)
for privat in (
    "Ida", "Bo", "Test Jensen", "Solsikken", "Mariehønen", "Skovskolen", "2.A",
    "Anne", "Morfar", "Tante Lise", "Emma", "Mads", "Sørensen", "Mette Nielsen",
):
    assert privat not in skjult, (privat, skjult)

assert "[BARN_1]s regntøj" in skjult, skjult
assert "[BARN_1]'s gummistøvler" in skjult, skjult
assert "[BARN_2]s madpakke" in skjult, skjult
assert "[BARN_2]'s drikkedunk" in skjult, skjult
assert "[INSTITUTION_1]s bus" in skjult, skjult
assert "fodbold" in skjult and "nabo" in skjult and "børnehaven 2 gange" in skjult, skjult
assert "[KLASSEKAMMERAT_2]' mor" in skjult, skjult
assert "Kh. [AFSENDER_1]" in skjult, skjult
assert a.skjul("Mette Nielsen (Mariehønen)") == "[AFSENDER_1] ([GRUPPE_1])"

genskabt = a.genskab(skjult)
# Fulde børnenavne genskabes som fornavn (så tolk.events og beskeder bruger fornavnet)
assert "Hej Anne Test Jensen! Ida og Bo skal i skoven med Mariehønen og 2.A." in genskabt, genskabt
assert "Husk Idas regntøj, Ida's gummistøvler, Bos madpakke og Bo's drikkedunk." in genskabt, genskabt
assert "Solsikkens bus kører kl. 09.00 fra Skovskolen." in genskabt, genskabt
assert "Morfar og Tante Lise må gerne hente." in genskabt, genskabt  # kapitalisering af "Morfar" bevaret!
assert "Emma og Mads Sørensen (Mads Sørensen' mor) kommer også. Kh. Mette Nielsen" in genskabt, genskabt

# Case-insensitiv genskabelse (hvis LLM skriver små bogstaver eller ASCII-variant af FORÆLDER)
assert a.genskab("[barn_1]s taske ved [foraelder_1] og [FORÆLDER_2]") == "Idas taske ved Anne Test Jensen og Peter Test Jensen"

# --- 2. Struktureret PII: CPR (én-vejs!), telefon, e-mail, danske adresser ---
a2 = anonymiser.Anonymiser(boern=B2[:1], afsender="Skoleleder Søren")
pii = (
    "CPR 010218-1234 og 1506194321 må aldrig sendes, men dato 2026-12-14 og 14.12.2026 og skoleåret 2025-2026 "
    "samt kl. 08.00-15.00 og 1234 5678 kr skal blive stående. "
    "Ring +45 20 30 40 50 eller 87654321 eller 20-30-40-50, eller skriv til ida.mor@eksempel.dk. "
    "Vi mødes på Skovbakken 14B, 8000 Aarhus C eller Nørre Allé 15, 2200 København N. "
    "Ikke en adresse: vi legede i haven 2 timer og i parken 3 gange."
)
skjult_pii = a2.skjul(pii)
for hemmelig in (
    "010218-1234", "1506194321", "20 30 40 50", "87654321", "20-30-40-50",
    "ida.mor@eksempel.dk", "Skovbakken 14B", "8000 Aarhus", "Nørre Allé 15", "2200 København",
):
    assert hemmelig not in skjult_pii, (hemmelig, skjult_pii)

assert skjult_pii.count("[CPR]") == 2, skjult_pii
assert "2026-12-14" in skjult_pii and "14.12.2026" in skjult_pii and "2025-2026" in skjult_pii, skjult_pii
assert "08.00-15.00" in skjult_pii and "1234 5678 kr" in skjult_pii, skjult_pii
assert "i haven 2 timer" in skjult_pii and "i parken 3 gange" in skjult_pii, skjult_pii
assert "[EMAIL_1]" in skjult_pii and "[TLF_1]" in skjult_pii and "[TLF_2]" in skjult_pii and "[ADRESSE_1]" in skjult_pii and "[ADRESSE_2]" in skjult_pii

# Genskabelse: telefon, e-mail og adresser kommer tilbage – CPR forbliver [CPR]!
tilbage_pii = a2.genskab(skjult_pii)
assert "[CPR]" in tilbage_pii and "010218-1234" not in tilbage_pii and "1506194321" not in tilbage_pii
assert "+45 20 30 40 50" in tilbage_pii and "87654321" in tilbage_pii and "20-30-40-50" in tilbage_pii
assert "ida.mor@eksempel.dk" in tilbage_pii
assert "Skovbakken 14B, 8000 Aarhus C" in tilbage_pii
assert "Nørre Allé 15, 2200 København N" in tilbage_pii

# Adresse + dansk "I" bagefter må ikke sluge "I"
a_addr = anonymiser.Anonymiser()
s_addr = a_addr.skjul("Mødested: Testvej 1, 8000 Aarhus I skal medbringe madpakke")
assert s_addr == "Mødested: [ADRESSE_1] I skal medbringe madpakke", s_addr
assert a_addr.genskab(s_addr) == "Mødested: Testvej 1, 8000 Aarhus I skal medbringe madpakke"

# Determinisme: samme e-mail/tlf/adresse får samme pladsholder ved gentagelse
a_det = anonymiser.Anonymiser()
assert a_det.skjul("Ring 12345678 eller 12345678 og skriv a@b.dk / A@B.DK") == "Ring [TLF_1] eller [TLF_1] og skriv [EMAIL_1] / [EMAIL_1]"

# --- 3. Udtræk af klassekammerater fra calendar.fodselsdage_* ---
foed_evs = [
    {"summary": "Emma 5 år"},
    {"summary": "🎂 Lukas Jensen (6 år)"},
    {"summary": "Sofies fødselsdag"},
    {"summary": "Mads' fødselsdag"},
    {"summary": "Fødselsdag: Anna-Marie - 7 år"},
    {"summary": "Emma har fødselsdag"},  # dublet
    {"summary": "Fødselsdag"},  # intet navn
]
kammerater = anonymiser.klassekammerater_fra_events(foed_evs)
assert kammerater == ["Emma", "Lukas Jensen", "Sofie", "Mads", "Anna-Marie"], kammerater

# --- 4. genskab_svar() inkl. JSON inde i events_json + fuldt prompt + tolk.events round-trip ---
a3 = anonymiser.Anonymiser(
    boern=B2,
    afsender="Pædagog Ole",
    foraeldre=["Anne Test Jensen"],
    klassekammerater=kammerater,
)
boern_a = a3.skjul_boern(B2)
p_txt = prompt.besked(
    boern_a,
    D,
    a3.skjul("Pædagog Ole"),
    a3.skjul("Tur for Ida og Bo"),
    a3.skjul("Ida og Bo mødes på Testvej 12, 8000 Aarhus. Ring 22 33 44 55 eller skriv ole@skole.dk. CPR 010218-1234."),
    uden_foedselsdage=True,
)
for privat in ("Ida", "Bo", "Solsikken", "Mariehønen", "Skovskolen", "2.A", "Pædagog Ole", "Testvej 12", "22 33 44 55", "ole@skole.dk", "010218-1234"):
    assert privat not in p_txt, (privat, p_txt)
assert "[BARN_1]" in p_txt and "[BARN_2]" in p_txt and "[TLF_1]" in p_txt and "[EMAIL_1]" in p_txt and "[ADRESSE_1]" in p_txt and "[CPR]" in p_txt

ai_svar = {
    "relevant": "ja",
    "haster": "ja",
    "resume": "[BARN_1] og [BARN_2] skal på tur fra [ADRESSE_1] ([GRUPPE_1]). Kontakt [AFSENDER_1] på [TLF_1] eller [EMAIL_1]. CPR: [CPR].",
    "handling": "Ring til [TLF_1] hvis [BARN_1]s sko mangler.",
    "events_json": json.dumps([
        {"titel": "Tur fra [ADRESSE_1]", "dato": "2026-12-15", "start": "09:00", "slut": "13:00",
         "hele_dagen": False, "medbring": "Ring [TLF_1] ved forsinkelse", "barn": "[BARN_1]"},
        {"titel": "Skoleudflugt med [GRUPPE_2]", "dato": "2026-12-16", "hele_dagen": True, "barn": "[BARN_2]"},
    ]),
}
svar_ud = a3.genskab_svar(ai_svar)
assert svar_ud["resume"] == "Ida og Bo skal på tur fra Testvej 12, 8000 Aarhus (Mariehønen). Kontakt Pædagog Ole på 22 33 44 55 eller ole@skole.dk. CPR: [CPR].", svar_ud
assert svar_ud["handling"] == "Ring til 22 33 44 55 hvis Idas sko mangler.", svar_ud
evs = tolk.events(svar_ud["events_json"], B2, D, uden_foedselsdage=True)
assert len(evs) == 2, evs
assert evs[0]["barn"] == "Ida" and evs[0]["titel"] == "Tur fra Testvej 12, 8000 Aarhus" and evs[0]["medbring"] == "Ring 22 33 44 55 ved forsinkelse", evs[0]
assert evs[1]["barn"] == "Bo" and evs[1]["titel"] == "Skoleudflugt med 2.A", evs[1]

# Ugyldig events_json håndteres pænt uden exception
assert a3.genskab_svar({"resume": "[BARN_1]", "events_json": "ikke json [BARN_2]"}) == {"resume": "Ida", "events_json": "ikke json Bo"}

# Samme barn i to institutioner (skole + SFO) får samme [BARN_1], men to institutioner og to grupper
b_sfo = [
    {"id": 11, "navn": "Ida Test Jensen", "fornavn": "Ida", "institution": "Skovskolen", "gruppe": "1.A"},
    {"id": 12, "navn": "Ida Test Jensen", "fornavn": "Ida", "institution": "SFO Nord", "gruppe": "Blå stue"},
]
a_sfo = anonymiser.Anonymiser(boern=b_sfo)
assert a_sfo.skjul("Ida går i 1.A på Skovskolen og i Blå stue i SFO Nord") == "[BARN_1] går i [GRUPPE_1] på [INSTITUTION_1] og i [GRUPPE_2] i [INSTITUTION_2]"
assert a_sfo.genskab("[BARN_1] · [INSTITUTION_1] · [INSTITUTION_2] · [GRUPPE_1] · [GRUPPE_2]") == "Ida · Skovskolen · SFO Nord · 1.A · Blå stue"

# Gendannelse af gadeadresse med anførselstegn inde i JSON giver stadig gyldigt JSON
a_q = anonymiser.Anonymiser(boern=[{"id": 1, "navn": 'Ida "Lille" Jensen', "fornavn": "Ida", "institution": 'Skolen "Nord"', "gruppe": "1.B"}])
s_q = a_q.genskab_svar({"events_json": json.dumps([{"titel": "Møde på [INSTITUTION_1]", "dato": "2026-12-15", "barn": "[BARN_1]"}])})
assert json.loads(s_q["events_json"])[0]["titel"] == 'Møde på Skolen "Nord"'

print("test_anonymiser: ok")
