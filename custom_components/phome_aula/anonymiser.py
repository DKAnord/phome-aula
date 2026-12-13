"""Lokal, reversibel anonymisering af personoplysninger før kald til en AI (ingen HA-import).

Udskifter kendte navne (børn, institutioner, grupper, afsendere, forældre, afhentere, klassekammerater)
samt strukturerede oplysninger (CPR, e-mail, dansk telefonnummer og dansk gadeadresse) med faste
pladsholdere pr. kald, og genskaber dem i AI-svaret. CPR-numre fjernes én vej og genskabes aldrig.
"""
from __future__ import annotations

import json
import re

# CPR: DDMMÅÅ-XXXX eller DDMMÅÅXXXX (gyldig dag 01-31 og måned 01-12; rammer ikke ISO-datoer ÅÅÅÅ-MM-DD)
_CPR = re.compile(r"(?<!\d)(?:0[1-9]|[12]\d|3[01])(?:0[1-9]|1[0-2])\d{2}-?\d{4}(?!\d)")
_EMAIL = re.compile(r"(?<![\w.+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?!\w)")
# Danske telefonnumre: +45 eller 8 cifre (samlet, 2-2-2-2 med ens skilletegn eller 4-4). Undgår datoer/klokkeslæt.
_TLF = re.compile(
    r"(?<!\d)(?P<land>(?:\+|00)45[\s.-]?)?"
    r"(?P<nr>\d{8}|\d{2}(?P<sep>[\s.-])\d{2}(?P=sep)\d{2}(?P=sep)\d{2}|\d{4}[\s-]\d{4})(?!\d)"
)
_TLF_BELOEB = re.compile(r"^\s*(?:kr\.?|dkk\b|,-|%)", re.I)
_TLF_KL = re.compile(r"kl\.?\s*$", re.I)

_VEJ = r"(?:vej|gade|allé|alle|stræde|boulevard|bakken|vænget|parken|toften|stien|haven)"
_ADRESSE = re.compile(
    rf"\b(?:[A-ZÆØÅa-zæøå][a-zæøå-]{{1,}}{_VEJ}|(?:[A-ZÆØÅ][a-zæøå.-]+\s+){{1,2}}(?:Vej|Gade|Allé|Alle|Stræde|Boulevard))"
    rf"\s+\d+[a-zA-Z]?(?:,\s*\d+\.?\s*(?:th|tv|mf|sal)\.?)?"
    rf"(?:,?\s+\d{{4}}\s+[A-ZÆØÅ][a-zæøå-]+(?:\s+(?:C|N|S|V|Ø|K|F|J|M|NV|SV)\b)?)?(?!\w)"
)
_IKKE_ADRESSE = frozenset({"børnehaven", "dagplejen", "vuggestuen"})
_AFSENDER_PAR = re.compile(r"\s*\([^)]*\)\s*$")

# Udtrækning af klassekammeraters navne fra Aulas fødselsdagskalender
# (fx "Freja: 🎂 Emma Munk Hansen (9)", "Emma 5 år", "Emmas fødselsdag")
_FOEDSEL_BARN_PREFIX = re.compile(r"^[^:]{1,40}:\s*(?:🎂|🎉|🎈)?\s*")
_FOEDSEL_START = re.compile(r"^(?:[^\wæøåÆØÅ]+|(?:fødselsdag|birthday)\s*[:\-–·]\s*)+", re.I)
_FOEDSEL_SLUT = re.compile(
    r"(?:\s*\(\s*\d{1,2}\s*(?:år)?\s*\)\s*$|\s*(?:[-–·(]\s*)?(?:fylder\s+)?\d+\s*år\b.*|"
    r"(?:['’]?s|['’])?\s+fødselsdag\b.*|\s+har\s+fødselsdag\b.*|(?:['’]?s)?\s+birthday\b.*)$",
    re.I,
)
_IKKE_NAVN = frozenset({"fødselsdag", "birthday", "fest", "hurra", "ukendt", "aula"})


def klassekammerater_fra_events(events: list[dict] | list[str]) -> list[str]:
    """Udtræk unikke klassekammerat-navne fra fødselsdagskalenderens begivenheder."""
    ud: list[str] = []
    set_l: set[str] = set()
    for e in events or []:
        s = str(e.get("summary") or "") if isinstance(e, dict) else str(e or "")
        s = _FOEDSEL_BARN_PREFIX.sub("", s.strip())
        s = _FOEDSEL_SLUT.sub("", _FOEDSEL_START.sub("", s.strip())).strip(" -–·:'’\",.()")
        if len(s) < 2 or any(c.isdigit() for c in s) or len(s.split()) > 5 or s.lower() in _IKKE_NAVN or s.lower() in set_l:
            continue
        set_l.add(s.lower())
        ud.append(s)
    return ud


def _moenster(t: str) -> str:
    pre = r"(?<!\w)" if (t[0].isalnum() or t[0] == "_") else ""
    ej = r"s?" if (t[-1].isalnum() and t[-1].lower() not in ("s", "x", "z")) else ""
    post = r"(?!\w)" if (t[-1].isalnum() or t[-1] == "_") else ""
    return f"{pre}{re.escape(t)}{ej}{post}"


class Anonymiser:
    """Deterministisk anonymisering og genskabelse pr. AI-kald."""

    def __init__(
        self,
        boern: list[dict] | None = None,
        afsender: str | list[str] | None = None,
        foraeldre: list[str] | None = None,
        personer: list[str] | None = None,
        klassekammerater: list[str] | None = None,
    ) -> None:
        self._taeller: dict[str, int] = {}
        self._til_token: dict[str, str] = {}  # lowercase navn → [TOKEN_N]
        self._dyn_token: dict[tuple[str, str], str] = {}  # (slags, lowercase tekst) → [TOKEN_N]
        self._tilbage: dict[str, str] = {}  # [TOKEN_N] → rigtigt navn/værdi
        self._navne_re: re.Pattern[str] | None = None
        self._tilbage_re: re.Pattern[str] | None = None

        for b in boern or []:
            fornavn, navn = str(b.get("fornavn") or "").strip(), str(b.get("navn") or "").strip()
            kanonisk = fornavn or navn
            if len(kanonisk) >= 2:
                tok = self._til_token.get(kanonisk.lower()) or self._ny_token("BARN", kanonisk)
                self._registrer(kanonisk, tok)
                if len(navn) >= 2:
                    self._registrer(navn, tok)
                    dele = navn.split()
                    if len(dele) >= 3:
                        self._registrer(f"{dele[0]} {dele[1]}", tok)
                        self._registrer(f"{dele[0]} {dele[-1]}", tok)
            for slags, felt in (("INSTITUTION", "institution"), ("GRUPPE", "gruppe")):
                if v := str(b.get(felt) or "").strip():
                    self._tilfoej(slags, v)

        for f in foraeldre or []:
            self._tilfoej("FORÆLDER", f)
        for p in personer or []:
            self._tilfoej("PERSON", p)
        for a in ([afsender] if isinstance(afsender, str) else list(afsender or [])):
            ren_a = _AFSENDER_PAR.sub("", str(a or "").strip()).strip()
            if ren_a and ren_a.lower() not in _IKKE_NAVN:
                self._tilfoej("AFSENDER", ren_a)
        for k in klassekammerater or []:
            k_ren = str(k or "").strip()
            if len(k_ren) >= 2 and k_ren.lower() not in self._til_token:
                tok = self._ny_token("KLASSEKAMMERAT", k_ren)
                self._registrer(k_ren, tok)
                forste = k_ren.split()[0]
                if len(forste) >= 2 and forste.lower() not in self._til_token:
                    self._registrer(forste, tok)

    def _ny_token(self, slags: str, vaerdi: str) -> str:
        self._taeller[slags] = self._taeller.get(slags, 0) + 1
        tok = f"[{slags}_{self._taeller[slags]}]"
        self._tilbage[tok] = vaerdi
        self._tilbage_re = None
        return tok

    def _registrer(self, navn: str, tok: str) -> None:
        k = navn.strip().lower()
        if len(k) >= 2 and k not in self._til_token:
            self._til_token[k] = tok
            self._navne_re = None

    def _tilfoej(self, slags: str, vaerdi: object) -> str | None:
        v = str(vaerdi or "").strip()
        if len(v) < 2:
            return None
        if (eks := self._til_token.get(v.lower())) is not None:
            return eks
        tok = self._ny_token(slags, v)
        self._registrer(v, tok)
        return tok

    def _dyn(self, slags: str, tekst: str) -> str:
        k = (slags, tekst.lower())
        if (eks := self._dyn_token.get(k)) is None:
            eks = self._dyn_token[k] = self._ny_token(slags, tekst)
        return eks

    def _skjul_tlf(self, m: re.Match[str], hele: str) -> str:
        s = m.group(0)
        if not m.group("land"):
            if _TLF_BELOEB.match(hele[m.end():]) or _TLF_KL.search(hele[:m.start()]):
                return s
            dele = re.split(r"[\s-]", m.group("nr"))
            if len(dele) == 2 and all(len(d) == 4 and 1900 <= int(d) <= 2099 for d in dele):
                return s  # skoleår/årstalspar som "2025-2026"
        return self._dyn("TLF", s)

    def _skjul_adresse(self, m: re.Match[str]) -> str:
        s = m.group(0)
        return s if s.split()[0].lower() in _IKKE_ADRESSE else self._dyn("ADRESSE", s)

    def _skjul_navn(self, m: re.Match[str]) -> str:
        raat = m.group(0)
        low, ej = raat.lower(), ""
        tok = self._til_token.get(low)
        if tok is None and low.endswith("s"):
            tok, ej = self._til_token.get(low[:-1]), "s"
        if tok is None:
            return raat
        base, orig = (raat[:-1] if ej else raat), self._tilbage.get(tok, "")
        if orig and orig == orig.lower() and base and base[0].isupper():
            self._tilbage[tok] = base
        return f"{tok}{ej}"

    def skjul(self, tekst: str) -> str:
        """Anonymisér en tekststreng før den sendes til AI."""
        s = str(tekst or "")
        if not s:
            return s
        s = _CPR.sub("[CPR]", s)
        s = _EMAIL.sub(lambda m: self._dyn("EMAIL", m.group(0)), s)
        s = _TLF.sub(lambda m: self._skjul_tlf(m, s), s)
        s = _ADRESSE.sub(self._skjul_adresse, s)
        if self._navne_re is None and self._til_token:
            self._navne_re = re.compile("|".join(_moenster(n) for n in sorted(self._til_token, key=len, reverse=True)), re.I)
        return self._navne_re.sub(self._skjul_navn, s) if self._navne_re is not None else s

    def skjul_boern(self, boern: list[dict]) -> list[dict]:
        """Returnér en anonymiseret kopi af børnelisten til brug i prompter."""
        return [b | {f: self.skjul(str(b[f])) for f in ("fornavn", "navn", "institution", "gruppe") if b.get(f)} for b in boern]

    def genskab(self, tekst: str) -> str:
        """Genskab pladsholdere i AI-svaret (CPR genskabes aldrig)."""
        s = str(tekst or "")
        if not s or not self._tilbage:
            return s
        lookup = {k.upper(): v for k, v in self._tilbage.items()}
        for k, v in list(lookup.items()):
            if "Æ" in k:
                lookup.setdefault(k.replace("Æ", "AE"), v)
        if self._tilbage_re is None:
            self._tilbage_re = re.compile("|".join(re.escape(k) for k in sorted(lookup, key=len, reverse=True)), re.I)
        return self._tilbage_re.sub(lambda m: lookup[m.group(0).upper()], s)

    def _genskab_vaerdi(self, v: object) -> object:
        if isinstance(v, str):
            return self.genskab(v)
        if isinstance(v, list):
            return [self._genskab_vaerdi(x) for x in v]
        if isinstance(v, dict):
            return {k: self._genskab_vaerdi(val) for k, val in v.items()}
        return v

    def genskab_svar(self, svar: dict) -> dict:
        """Genskab alle pladsholdere rekursivt i et AI-svar – inkl. strengværdier inde i events_json."""
        if not isinstance(svar, dict):
            return svar
        ud: dict = {}
        for k, v in svar.items():
            if k == "events_json" and isinstance(v, str) and v.strip():
                try:
                    ud[k] = json.dumps(self._genskab_vaerdi(json.loads(v)), ensure_ascii=False)
                except ValueError:
                    ud[k] = self.genskab(v)
            else:
                ud[k] = self._genskab_vaerdi(v)
        return ud
