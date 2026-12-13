# Ren Python-test (ingen HA krævet) for Aula API-hygiejne, jitter, LRU, batch-dedup og fejlhåndtering.
# Kør: python3 tests/test_api_hygiene.py
import asyncio
import json
import logging
import pathlib
import sys
import types
from datetime import date, datetime, timedelta, timezone

REPO = pathlib.Path(__file__).parent.parent
PKG_DIR = REPO / "custom_components" / "phome_aula"
sys.path.insert(0, str(PKG_DIR))

import const  # noqa: E402
import tolk  # noqa: E402

D = date(2026, 12, 14)


def mk_post(pid: str, dag: str = "2026-12-14", tekst: str = "Indhold") -> dict:
    return {"id": pid, "titel": f"Titel {pid}", "tekst": tekst, "tid": f"{dag}T10:00:00+01:00",
            "afsender": "Pædagog", "gruppe": "Mariehønen", "slags": "gruppe", "billeder": 0}


# --- 1. manifest.json: "aula" i after_dependencies + Hassfest nøgleorden ---
manifest = json.loads((PKG_DIR / "manifest.json").read_text(encoding="utf-8"))
assert "aula" in manifest["after_dependencies"], manifest["after_dependencies"]
assert manifest["after_dependencies"] == sorted(manifest["after_dependencies"]), manifest["after_dependencies"]
keys = list(manifest.keys())
assert keys[:2] == ["domain", "name"] and keys[2:] == sorted(keys[2:]), keys

# --- 2. Deterministisk jitter (0..55s) ud fra entry_id ---
j_vals = [tolk.jitter_sekunder(f"entry-{i}") for i in range(200)]
assert all(0 <= v <= 55 for v in j_vals), (min(j_vals), max(j_vals))
assert len(set(j_vals)) > 35, f"for dårlig spredning: {len(set(j_vals))}"
assert tolk.jitter_sekunder("abc123") == tolk.jitter_sekunder("abc123")
assert 0 <= tolk.jitter_sekunder("") <= 55 and 0 <= tolk.jitter_sekunder(None) <= 55
assert tolk.jitter_sekunder("abc", maks=0) == 0

# --- 3. tolk.husk_ids() LRU-rækkefølge (fastgjorte/gamle opslag må ikke smides ud og gen-notificere) ---
set_ids = ["pinned"] + [f"g{i}" for i in range(39)]
assert len(set_ids) == 40
# 'pinned' ligger stadig i top-10 sammen med et nyt opslag -> 'pinned' flyttes frem og bevares!
efter = tolk.husk_ids(set_ids, [mk_post("ny1"), mk_post("pinned")])
assert len(efter) == 40
assert "pinned" in efter and efter[-1] == "pinned", efter[-5:]
assert "g0" not in efter  # ældste ikke-sete opslag røg ud i stedet for 'pinned'
# Endnu 45 nye opslag mens 'pinned' stadig er i feedet -> 'pinned' overlever hele tiden
for k in range(45):
    efter = tolk.husk_ids(efter, [mk_post(f"ny_{k}"), mk_post("pinned")])
    assert "pinned" in efter and len(efter) == 40
# Når 'pinned' til sidst forsvinder fra feedet og 40 nye kommer til, ryger den pænt ud
for k in range(40):
    efter = tolk.husk_ids(efter, [mk_post(f"efter_{k}")])
assert "pinned" not in efter and len(efter) == 40

# --- 4. >5 ulæste opslag: kun behandlede opslag markeres som set (ingen lydløs tab af #6..#10) ---
otte = [mk_post(str(i)) for i in range(8, 0, -1)]  # nyeste først (8..1), ligesom posts.getAllPosts
sete: list[str] = []
nye1 = tolk.nye_opslag(otte, sete, False, D, maks=5)
assert [p["id"] for p in nye1] == ["1", "2", "3", "4", "5"], [p["id"] for p in nye1]
sete = tolk.husk_ids(sete, tolk.poster_til_husk(otte, sete, nye1, False, D))
assert sete == ["5", "4", "3", "2", "1"] or set(sete) == {"1", "2", "3", "4", "5"}
assert all(pid not in sete for pid in ("6", "7", "8")), sete
# Næste kørsel fanger de sidste 3 uden tab!
nye2 = tolk.nye_opslag(otte, sete, False, D, maks=5)
assert [p["id"] for p in nye2] == ["6", "7", "8"], [p["id"] for p in nye2]
sete = tolk.husk_ids(sete, tolk.poster_til_husk(otte, sete, nye2, False, D))
assert set(sete) == {str(i) for i in range(1, 9)}
assert tolk.nye_opslag(otte, sete, False, D, maks=5) == []

# Første kørsel med 3 gamle (i går) + 7 fra i dag + 1 tom:
# ældre og tom markeres som set, kun 5 af dagens behandles nu, de sidste 2 fra i dag gemmes til næste kørsel
blandet = (
    [mk_post(f"d{i}", "2026-12-14") for i in range(7, 0, -1)]
    + [mk_post("tom", "2026-12-14", tekst="")]
    + [mk_post(f"g{i}", "2026-12-13") for i in range(3, 0, -1)]
)
nye_f1 = tolk.nye_opslag(blandet, [], True, D, maks=5)
assert [p["id"] for p in nye_f1] == ["d1", "d2", "d3", "d4", "d5"], [p["id"] for p in nye_f1]
sete_f = tolk.husk_ids([], tolk.poster_til_husk(blandet, [], nye_f1, True, D))
assert {"g1", "g2", "g3", "tom", "d1", "d2", "d3", "d4", "d5"} == set(sete_f), sete_f
assert "d6" not in sete_f and "d7" not in sete_f
nye_f2 = tolk.nye_opslag(blandet, sete_f, False, D, maks=5)
assert [p["id"] for p in nye_f2] == ["d6", "d7"], [p["id"] for p in nye_f2]

# --- 5. presence_templates fra scaarup/aula-sensoren ---
pt = [
    {"date": "2026-12-14", "entryTime": "08:00", "exitTime": "16:15", "isOnVacation": False},
    {"date": "2026-12-15", "entryTime": None, "exitTime": "23:59:00", "isOnVacation": True},
    {"byDate": "2026-12-16", "entryTime": "07:45:00", "exitTime": None},
    {"date": ""},
    "ugyldig",
]
assert tolk.tider_fra_sensor(pt) == [
    {"dato": "2026-12-14", "ind": "08:00", "ud": "16:15", "ferie": False},
    {"dato": "2026-12-15", "ind": "", "ud": "", "ferie": True},
    {"dato": "2026-12-16", "ind": "07:45", "ud": "", "ferie": False},
], tolk.tider_fra_sensor(pt)
assert tolk.tider_fra_sensor(None) == [] and tolk.tider_fra_sensor([]) == []

# --- 6. Backoff-progression ---
assert tolk.backoff_sekunder(0) == 0
assert [tolk.backoff_sekunder(i, const.AULA_BACKOFF_SEK) for i in (1, 2, 3, 4, 5)] == [60, 300, 900, 1800, 1800]


# --- 7. Koordinator-test med letvægts-HA-stub (cache, presence_templates, schedule, batch, backoff, fejlisolation) ---
def _install_ha_stubs():
    """Minimal in-memory HA-stub, så koordinator.py kan testes uden fuld Home Assistant-installation."""
    tz = timezone(timedelta(hours=1))
    nu_box = [datetime(2026, 12, 14, 15, 40, 0, tzinfo=tz)]
    tracked_time: list[dict] = []

    vol_mod = types.ModuleType("voluptuous")
    vol_mod.Invalid = type("Invalid", (Exception,), {})
    sys.modules["voluptuous"] = vol_mod

    ha = types.ModuleType("homeassistant")
    sys.modules["homeassistant"] = ha

    ce = types.ModuleType("homeassistant.config_entries")
    ce.ConfigEntry = object
    sys.modules["homeassistant.config_entries"] = ce

    core = types.ModuleType("homeassistant.core")
    core.Event = object
    core.HomeAssistant = object
    core.callback = lambda fn: fn
    sys.modules["homeassistant.core"] = core

    exc = types.ModuleType("homeassistant.exceptions")
    exc.HomeAssistantError = type("HomeAssistantError", (Exception,), {})
    sys.modules["homeassistant.exceptions"] = exc

    helpers = types.ModuleType("homeassistant.helpers")
    sys.modules["homeassistant.helpers"] = helpers

    er = types.ModuleType("homeassistant.helpers.entity_registry")
    er.async_get = lambda hass: hass._er
    sys.modules["homeassistant.helpers.entity_registry"] = er

    ev = types.ModuleType("homeassistant.helpers.event")

    def track_time(hass, fn, **kwargs):
        tracked_time.append(kwargs)
        return lambda: None

    ev.async_track_time_change = track_time
    ev.async_track_state_change_event = lambda hass, eids, fn: (lambda: None)
    ev.async_call_later = lambda hass, delay, fn: (lambda: None)
    sys.modules["homeassistant.helpers.event"] = ev

    st = types.ModuleType("homeassistant.helpers.storage")

    class FakeStore:
        def __init__(self, hass, version, key):
            self.data = None

        async def async_load(self):
            return self.data

        async def async_save(self, data):
            self.data = dict(data)

    st.Store = FakeStore
    sys.modules["homeassistant.helpers.storage"] = st

    util = types.ModuleType("homeassistant.util")
    dt_mod = types.ModuleType("homeassistant.util.dt")
    dt_mod.now = lambda: nu_box[0]
    dt_mod.as_local = lambda dt: dt.astimezone(tz)
    dt_mod.start_of_local_day = lambda: nu_box[0].replace(hour=0, minute=0, second=0, microsecond=0)
    dt_mod.parse_datetime = lambda s: datetime.fromisoformat(s) if s else None
    util.dt = dt_mod
    util.slugify = lambda s: str(s).lower().replace(" ", "_")
    sys.modules["homeassistant.util"] = util
    sys.modules["homeassistant.util.dt"] = dt_mod

    # Opret pakken custom_components.phome_aula så relative imports virker
    cc = types.ModuleType("custom_components")
    cc.__path__ = [str(REPO / "custom_components")]
    sys.modules["custom_components"] = cc
    pa = types.ModuleType("custom_components.phome_aula")
    pa.__path__ = [str(PKG_DIR)]
    sys.modules["custom_components.phome_aula"] = pa

    import custom_components.phome_aula.koordinator as koordinator  # noqa: E402
    return koordinator, nu_box, tracked_time, tz


koordinator, NU, TRACKED_TIME, TZ = _install_ha_stubs()


class FakeState:
    def __init__(self, entity_id: str, state: str, attributes: dict | None = None):
        self.entity_id = entity_id
        self.state = state
        self.attributes = attributes or {}


class FakeStates:
    def __init__(self):
        self._s: dict[str, FakeState] = {}

    def set(self, entity_id: str, state: str, attributes: dict | None = None):
        self._s[entity_id] = FakeState(entity_id, state, attributes)

    def get(self, entity_id: str):
        return self._s.get(entity_id)

    def async_all(self, domain: str | None = None):
        if not domain:
            return list(self._s.values())
        return [s for s in self._s.values() if s.entity_id.startswith(f"{domain}.")]

    def async_entity_ids(self, domain: str):
        return [s.entity_id for s in self.async_all(domain)]


class FakeER:
    def __init__(self):
        self._map: dict[tuple[str, str, str], str] = {}

    def register(self, domain: str, platform: str, unique_id: str, entity_id: str):
        self._map[(domain, platform, unique_id)] = entity_id

    def async_get_entity_id(self, domain: str, platform: str, unique_id: str):
        return self._map.get((domain, platform, unique_id))


class FakeServices:
    def __init__(self, handler):
        self._handler = handler

    async def async_call(self, domain: str, service: str, data: dict, blocking: bool = False, return_response: bool = False):
        return await self._handler(domain, service, data)


class FakeHass:
    def __init__(self, handler):
        self.states = FakeStates()
        self._er = FakeER()
        self.services = FakeServices(handler)


class FakeEntry:
    def __init__(self, entry_id: str, data: dict, options: dict):
        self.entry_id = entry_id
        self.data = data
        self.options = options
        self._unloads: list = []

    def async_on_unload(self, cb):
        self._unloads.append(cb)


async def run_koordinator_tests():
    api_calls: list[str] = []
    posts_payload: list[dict] = []
    fail_mode = {"err": None}

    async def handler(domain, service, data):
        if domain == "aula" and service == "api_call":
            api_calls.append(data["uri"])
            if fail_mode["err"] is not None:
                raise fail_mode["err"]
            if "posts.getAllPosts" in data["uri"]:
                return {"status": {"code": 0}, "data": {"posts": list(posts_payload)}}
            if "getPresenceTemplates" in data["uri"]:
                return {"status": {"code": 0}, "data": {"presenceWeekTemplates": [
                    {"institutionProfile": {"id": 11}, "dayTemplates": [{"byDate": "2026-12-14", "entryTime": "08:00:00", "exitTime": "16:00:00"}]}
                ]}}
            if "getVacationRegistrationsByChildren" in data["uri"]:
                return {"status": {"code": 0}, "data": []}
            if "getClosedDays" in data["uri"]:
                return {"status": {"code": 0}, "data": []}
        if domain == "ai_task":
            if data.get("task_name") == "Aula dagens resumé":
                return {"data": {"resume": "God dag.", "husk": ""}}
            return {"data": {"relevant": "nej", "haster": "nej", "resume": "", "handling": "", "events_json": "[]"}}
        return {}

    hass = FakeHass(handler)
    hass._er.register("sensor", "aula", "aula11", "sensor.solsikken_ida")
    hass._er.register("sensor", "aula", "aula12", "sensor.skolen_bo")
    hass.states.set("sensor.solsikken_ida", "Kommet", {
        "institutionProfileId": 11,
        "checkInTime": "08:00",
        "presence_templates": [{"date": "2026-12-14", "entryTime": "08:00", "exitTime": "16:15", "isOnVacation": False}],
    })
    hass.states.set("sensor.skolen_bo", "n/a", {"presence_templates": []})  # skolebarn uden komme/gå

    entry = FakeEntry(
        "test-entry-hygiene-42",
        {"voksne": [900]},
        {
            "boern": [
                {"id": 11, "fornavn": "Ida", "institution": "Solsikken", "gruppe": "Mariehønen", "kode": "K1"},
                {"id": 12, "fornavn": "Bo", "institution": "Skolen", "gruppe": "2.A", "kode": "K2"},
            ],
            "ai_task": "ai_task.test",
            "funktioner": ["opslag", "resume", "fremmoede", "ferie", "helligdage"],
            "skygge": True,
        },
    )
    a = koordinator.Aula(hass, entry)
    await a.start()

    # 7a. Jitter på async_track_time_change
    assert len(TRACKED_TIME) == 1
    assert TRACKED_TIME[0]["second"] == a._jitter_s == tolk.jitter_sekunder("test-entry-hygiene-42")
    assert 0 <= a._jitter_s <= 55

    # 7b. Dedup af posts.getAllPosts mellem hent_opslag() og dagens_resume() ved kl. 15:40
    api_calls.clear()
    a.t["foerste"] = False
    posts_payload[:] = [{
        "id": 101, "title": "Dagbog", "content": {"html": "<p>Leg i haven</p>"},
        "timestamp": "2026-12-14T11:00:00+00:00", "ownerProfile": {"fullName": "Pædagog"},
        "sharedWithGroups": [{"name": "Mariehønen"}], "attachments": [],
    }]
    NU[0] = datetime(2026, 12, 14, 15, 40, a._jitter_s, tzinfo=TZ)
    await a._tik(NU[0])
    post_calls = [u for u in api_calls if "posts.getAllPosts" in u]
    assert len(post_calls) == 1, f"forventede 1 posts.getAllPosts-kald ved 15:40, fik {len(post_calls)}: {post_calls}"
    assert a.t["resume_dato"] == "2026-12-14"

    # Manuel tvang=True henter friske opslag uden om cachen
    api_calls.clear()
    await a.dagens_resume(tvang=True, proev=True)
    assert len([u for u in api_calls if "posts.getAllPosts" in u]) == 1

    # Efter >60s er cachen udløbet
    api_calls.clear()
    NU[0] = NU[0] + timedelta(seconds=const.OPSLAG_CACHE_SEK + 1)
    assert await a._hent_poster(brug_cache=True) is not None
    assert len([u for u in api_calls if "posts.getAllPosts" in u]) == 1

    # 7c. scaarup/aula presence_templates genbruges -> 0 getPresenceTemplates-kald!
    api_calls.clear()
    await a.hent_fremmoede(fuld=True)
    assert not any("getPresenceTemplates" in u for u in api_calls), api_calls
    assert any("getVacationRegistrationsByChildren" in u for u in api_calls), api_calls
    assert any("getClosedDays" in u for u in api_calls), api_calls
    assert a.v["tider"] == {11: [{"dato": "2026-12-14", "ind": "08:00", "ud": "16:15", "ferie": False}]}

    # 7d. 09:05, 12:05, 18:05 kalder IKKE getVacation/getClosedDays; 06:05 og 15:05 GØR
    for time_h in (9, 12, 18):
        api_calls.clear()
        NU[0] = datetime(2026, 12, 14, time_h, 5, a._jitter_s, tzinfo=TZ)
        await a._tik(NU[0])
        assert not api_calls, f"kl. {time_h}:05 burde give 0 api_calls med presence_templates, fik {api_calls}"
    for time_h in (6, 15):
        api_calls.clear()
        NU[0] = datetime(2026, 12, 14, time_h, 5, a._jitter_s, tzinfo=TZ)
        await a._tik(NU[0])
        assert any("getVacationRegistrationsByChildren" in u for u in api_calls), (time_h, api_calls)
        assert any("getClosedDays" in u for u in api_calls), (time_h, api_calls)
        assert not any("getPresenceTemplates" in u for u in api_calls), (time_h, api_calls)

    # Fallback når ældre scaarup/aula ikke har presence_templates-attributten
    hass.states.set("sensor.solsikken_ida", "Kommet", {"institutionProfileId": 11})
    api_calls.clear()
    await a.hent_fremmoede(fuld=False)
    assert len([u for u in api_calls if "getPresenceTemplates" in u]) == 1, api_calls
    assert a.v["tider"][11][0]["ind"] == "08:00"
    assert not any("getVacation" in u or "getClosedDays" in u for u in api_calls), api_calls

    # 7e. >5 ulæste opslag i _hent_opslag: batch 1 tager 5, batch 2 tager 3, ingen lydløst tabt
    a.t["set_ids"] = []
    a.t["foerste"] = False
    posts_payload[:] = [
        {"id": i, "title": f"P{i}", "content": {"html": f"Tekst {i}"},
         "timestamp": "2026-12-14T10:00:00+00:00", "ownerProfile": {"fullName": "P"},
         "sharedWithGroups": [{"name": "Mariehønen"}], "attachments": []}
        for i in range(8, 0, -1)
    ]
    r1 = await a.hent_opslag()
    assert r1["nye"] == ["P1", "P2", "P3", "P4", "P5"], r1
    assert set(a.t["set_ids"]) == {"1", "2", "3", "4", "5"}, a.t["set_ids"]
    r2 = await a.hent_opslag()
    assert r2["nye"] == ["P6", "P7", "P8"], r2
    assert set(a.t["set_ids"]) == {str(i) for i in range(1, 9)}, a.t["set_ids"]

    # 7f. Netværksfejl + transient outage backoff + genopretning
    logging.disable(logging.CRITICAL)
    try:
        api_calls.clear()
        NU[0] = datetime(2026, 12, 14, 16, 0, 0, tzinfo=TZ)
        fail_mode["err"] = TimeoutError("Aula timeout")
        assert await a._aula_kald("?method=test1") is None
        assert a._aula_fejl == 1 and len(api_calls) == 1
        # Inden for 60s pause -> kaldes slet ikke!
        NU[0] = NU[0] + timedelta(seconds=30)
        assert await a._aula_kald("?method=test2") is None
        assert len(api_calls) == 1
        # Efter 60s pause, stadig fejl (fx ConnectionError / uventet RuntimeError) -> pause stiger til 300s
        NU[0] = NU[0] + timedelta(seconds=31)
        fail_mode["err"] = RuntimeError("aiohttp disconnect")
        assert await a._aula_kald("?method=test3") is None
        assert a._aula_fejl == 2 and len(api_calls) == 2
        NU[0] = NU[0] + timedelta(seconds=200)
        assert await a._aula_kald("?method=test4") is None
        assert len(api_calls) == 2
        # Efter 300s pause og Aula er oppe igen -> nulstiller fejl og pause!
        NU[0] = NU[0] + timedelta(seconds=101)
        fail_mode["err"] = None
        assert await a._aula_kald("?method=posts.getAllPosts") is not None
        assert a._aula_fejl == 0 and a._aula_pause_til is None and len(api_calls) == 3

        # 7g. _efter_start og _tik isolerer fejl: resten kører selvom hent_opslag fejler
        kaldt: list[str] = []

        async def boom():
            kaldt.append("hent_opslag")
            raise RuntimeError("boom")

        async def ok_opdater():
            kaldt.append("opdater")

        async def ok_fremmoede():
            kaldt.append("hent_fremmoede")

        a.hent_opslag = boom
        a.opdater = ok_opdater
        a.hent_fremmoede = ok_fremmoede
        await a._efter_start()
        assert kaldt == ["hent_opslag", "opdater", "hent_fremmoede"], kaldt

        kaldt.clear()
        NU[0] = datetime(2026, 12, 14, 16, 0, a._jitter_s, tzinfo=TZ)  # m=0: både hent_opslag og opdater
        await a._tik(NU[0])
        assert kaldt == ["hent_opslag", "opdater"], kaldt
    finally:
        logging.disable(logging.NOTSET)


asyncio.run(run_koordinator_tests())
print("test_api_hygiene: ok")
