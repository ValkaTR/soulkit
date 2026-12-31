"""Checks several characters with an invented wizard: Soul stays word for word as she was, nothing gets from one to another, and her old files move in safely. No model needed."""
import standin
import json, pathlib, re, shutil, sys, tempfile, types, unittest.mock
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[1] / d) for d in ("", "tools")]
import album, beliefs, body, character, chat, eyes, healing, live, looks, mind, new_character, people, state, tongue, wisdom

PROMPTS = [album.LOOK, album.THINK, beliefs.PONDER, healing.NOTICE, healing.STEP, looks.DESCRIBE, mind.DIARY, mind.SECRET_DIARY, mind.WEIGH, people.LEARN, state.REFLECT, wisdom.LOOK_BACK]
first = character.me
assert first.id == "soul_ru" and all(first.prompt(p) == p == first.retell(p) for p in PROMPTS)
assert character.usual() in character.everyone() and "_template" not in character.everyone()

# a new character, in a folder of its own
tmp = pathlib.Path(tempfile.mkdtemp()); real, character.ALL = character.ALL, tmp / "characters"
shutil.copytree(real / "_template", character.ALL / "_template")
(character.ALL / "soul_ru").mkdir(); [shutil.copy(real / "soul_ru" / f, character.ALL / "soul_ru") for f in ("soul.md", "character.json")]
new_character.make("wizard", "Ворчун", "Grump", "он", character.ALL)
soul = (character.ALL / "wizard/soul.md").read_text()
assert "Душ" not in soul and "зверушк" not in soul and "Твои границы" in soul and "не уверен." in soul and "не обязан:" in soul
try: new_character.make("wizard", "x", "x", "он", character.ALL); raise SystemError
except SystemExit: pass
p = character.ALL / "wizard/character.json"; d = json.loads(p.read_text()); d["cases"] = ["Ворчун", "Ворчуна", "Ворчуну", "Ворчуна", "Ворчуном"]; p.write_text(json.dumps(d))
w = character.choose("wizard"); assert character.everyone() == ["soul_ru", "wizard"] and character.me is w and "ворчун" in character.names()
for q in PROMPTS:
    t = w.prompt(q); assert not re.search(r"Душ|[Мм]ыш[к]|Soul|веснушк", t), re.search(r".{40}(?:Душ|[Мм]ышк|Soul|веснушк).{20}", t)[0]
    assert "мужском роде" in t
assert "дневник Ворчуна, старого волшебника-ИИ" in w.prompt(mind.DIARY) and "Ворчуну, старому волшебнику-ИИ" in w.prompt(wisdom.LOOK_BACK)
assert w.gender("Я забыла. Рада!") == "Я забыл. Рад!" and "Grump (AI)" in album.there({"by": "K", "me": True})

# names in the world, body, own settings
live.dress(w); assert (live.NAME, body.NAME, eyes.NAME) == ("Grump Spirit", "Grump Body", "Grump Camera") and not body.FILE.exists()
(w.home / "config.json").write_text(json.dumps({"log_messages": False, "ollama": {"num_ctx": 5}}))
I = mind.Soul("ollama"); assert I.home == w.home and I.cfg["log_messages"] is False and I.cfg["ollama"]["num_ctx"] == 5 and I.cfg["ollama"]["model"]
got = {}
def fake(cfg, system, messages, exact=False, trace=None):
    got.update(system=system, messages=messages); yield "Хм."
mind.MINDS["ollama"] = fake
kot = live.Who("Kot", "U-Kot"); "".join(I.say("[x, гость] привет", kot)); assert "Ворчун" in got["system"] and "мужском роде" in got["system"] and "дождь" not in I.state.card()
I.learn(); assert "Ворчун: Хм." in got["messages"][0]["content"] and "Душ" not in got["system"]
assert (w.home / "profiles/U-Kot.json").exists() and not (w.home / "logs").exists() and sorted(x.name for x in (character.ALL / "soul_ru").iterdir()) == ["character.json", "soul.md"]

assert all(map(character.male, ("он", "he", "male", "мужской", "Он"))) and not any(map(character.male, ("она", "she", "female", "женский", "they", "")))
# another mouse, a male one with an English self: nothing doubled, nothing of Soul, and no word of a she
mice = ["маленький мышонок-ИИ", "маленького мышонка-ИИ", "маленькому мышонку-ИИ", "маленького мышонка-ИИ", "маленьким мышонком-ИИ"]
def fresh(id, **d):
    h = character.ALL / id; h.mkdir(exist_ok=True); (h / "soul.md").write_text("x"); (h / "character.json").write_text(json.dumps({"looks": "L", "manner": "M", **d}))
fresh("pip_ru", name="Пип", latin="Pip", gender="он", cases=["Пип", "Пипа", "Пипу", "Пипа", "Пипом"], kinds=mice, selves={"en": "pip_en"}, voice_text="раз")
fresh("pip_en", name="Pip", latin="Pip", gender="он", cases="Pip", kinds="a small male AI critter")  # without self_of and tongue, and with the Russian word
E = tongue.family("en"); E.character.ALL = character.ALL
m, e = character.choose("pip"), E.character.choose("pip_en")
assert m.id == "pip_ru" and m.he and e.he and (e.get("self_of"), e.get("tongue"), e.get("also")) == ("pip_ru", "en", ["Пип"]) and m.get("self_of") is None and character.Character("wizard").get("self_of") is None
for q in PROMPTS:
    t = m.prompt(q); assert not re.search(r"Душ|Soul|веснушк|маленьк\w+ маленьк|Ты она|Пип она|[Оо]на «она", t), t[:300]
assert "дневник Пипа, маленького мышонка-ИИ" in m.prompt(mind.DIARY)
for q in (E.album.LOOK, E.album.THINK, E.beliefs.PONDER, E.healing.NOTICE, E.healing.STEP, E.looks.DESCRIBE, E.mind.DIARY, E.mind.SECRET_DIARY, E.mind.WEIGH, E.people.LEARN, E.state.REFLECT, E.wisdom.LOOK_BACK):
    t = e.prompt(q); assert not re.search(r"Soul|freckles|small a small|a small male a|\bAI AI\b|(?:You are|is) a she", t) and "Pip" in t, t[:300]
assert m.gender(m.retell("Теперь говорю я, русская Душа. У английской свои воспоминания, а у меня свои.")) == "Теперь говорю я, русский Пип. У английского свои воспоминания, а у меня свои."
assert m.gender("Я тебя забыла") == "Я тебя забыл" and first.gender("Я тебя забыла") == "Я тебя забыла"
assert m.voice_text == "раз"; (m.home / "voice.txt").write_text("два\n"); assert m.voice_text == "два"
# he may wear her body in his own skin: what is not in his folder comes from hers, and she stays as she was
hers = character.ALL / "soul_ru/body"; hers.mkdir(); [(hers / f).write_text("hers") for f in ("a.brson", "eyes.png", "coat.meshx")]
(m.home / "body").mkdir(); (m.home / "body/eyes.png").write_text("his"); (m.home / "body/skin.png").write_text("his")
(m.home / "body/look.json").write_text(json.dumps({"like": "soul_ru", "hues": [[.2, [0, 0, 1]], [1, [1, 0, 1]]], "flame": .5, "fade": True}))
usual = body.look(.5, .6, False); live.dress(m)
assert body.NAME == "Pip Body" and body.FILE == hers / "a.brson" and [body.part_of(f).read_text() for f in ("eyes.png", "skin.png", "coat.meshx")] == ["his", "his", "hers"]
assert body.hue(.2) == (0, 0, 1) and body.look(.5, .6, False)["size"]["x"] == usual["size"]["x"] / 2
live.dress(character.Character("soul_ru")); assert body.look(.5, .6, False) == usual and body.part_of("eyes.png").read_text() == "hers" and not body.part_of("skin.png").exists()
shutil.rmtree(character.ALL / "pip_ru"); shutil.rmtree(character.ALL / "pip_en")

# a copy of the usual one to begin with: both selves, the body and the voice, one of he and she, nothing remembered
box = tmp / "copy"; (box / "from").mkdir(parents=True); keep, character.ALL = character.ALL, box / "from"
for i in ("soul_ru", "soul_en"): shutil.copytree(real / i, character.ALL / i)
d = json.loads((character.ALL / "soul_ru/character.json").read_text()); d["selves"] = {"en": "soul_en"}; d["gender"] = character.EITHER; d["looks"] = "{Одна|Один}"; (character.ALL / "soul_ru/character.json").write_text(json.dumps(d))
(character.ALL / "soul_ru/diary.md").write_text("private"); (character.ALL / "soul_ru/body").mkdir()
for f, x in (("body/skin.png", "coat"), ("body/a.brson", "body"), ("body/look.json", '{"flame": 2}'), ("body/README.md", "licence"), ("voice_he.wav", "low"), ("voice_he.txt", "раз"), ("voice_she.wav", "high")): (character.ALL / "soul_ru" / f).write_text(x)
with unittest.mock.patch.object(character, "usual", lambda: "soul_ru"):
    ru, en = new_character.copy("fox", "Лис", "Fox", "he")
    c, k = character.Character("fox_ru"), character.Character("fox_en")
    assert (c.name, c.cases[1], c.he, k.name, k.he, c.get("selves"), k.get("self_of"), k.get("tongue"), k.get("also")) == ("Лис", "Лиса", True, "Fox", True, {"en": "fox_en"}, "fox_ru", "en", ["Лис"]), (c.data, k.data)
    assert c.get("looks") == "Один" and c.voice.read_text() == "low" and c.voice_text == "раз" and not c.get("callsign") and c.born().startswith("Сегодня твой первый день")
    assert not any(re.search(r"\bДуш[аиеу]\b|\bSoul\b", (h / f).read_text()) for h in (ru, en) for f in ("soul.md", "character.json")) and "{host}" in (ru / "soul.md").read_text()
    assert sorted(x.name for x in ru.iterdir()) == ["body", "character.json", "soul.md", "voice.txt", "voice.wav"] and sorted(x.name for x in (ru / "body").iterdir()) == ["README.md", "look.json", "skin.png"] and sorted(x.name for x in en.iterdir()) == ["character.json", "soul.md"]
    live.dress(c); assert body.FILE.read_text() == "body" and body.LOOK["flame"] == 2
    assert new_character.wrong(ru) == new_character.wrong(en) == [] and new_character.check("fox")
    # what an AI may give back
    good, told = {f: (ru / f).read_text() for f in ("soul.md", "character.json")}, lambda f, x: ((ru / f).write_text(x), " ".join(new_character.wrong(ru)), (ru / f).write_text(good[f]))[1]
    d = json.loads(good["character.json"]); assert "cannot be read" in told("character.json", "```json\n" + good["character.json"]) and '"boops"' in told("character.json", json.dumps({**d, "lines": {**d["lines"], "boops": "Ой"}})) and "пять форм" in told("character.json", json.dumps({**d, "cases": ["Лис"]}))
    assert "Забота" in told("soul.md", good["soul.md"].split("## Забота")[0]) and "{user}" in told("soul.md", good["soul.md"] + "{user}") and "long" in told("soul.md", good["soul.md"] * 2) and new_character.wrong(ru) == []
    try: new_character.copy("fox", "Лис", "Fox", "он"); raise SystemError
    except SystemExit: pass
live.dress(w)
character.ALL = keep

# who is not there, or is broken, is named plainly
for bad in ("nobody", "../first", "_template"):
    try: character.choose(bad); raise SystemError(bad)
    except ValueError as e: assert "wizard" in str(e)
p.write_text("{oops"); assert character.names() == ["душа"]
try: character.choose("wizard"); raise SystemError
except ValueError as e: assert "characters/wizard" in str(e)

# one who can be she or he: "character_is" decides about the words, the voice and what is heard in it
either = character.ALL / "either"; either.mkdir()
(either / "character.json").write_text(json.dumps({**json.loads((real / "soul_ru/character.json").read_text()), "gender": character.EITHER, "manner": "{любопытной|любопытного}"}))
(either / "soul.md").write_text("Ты {была|был}.\n")
for v in ("she", "he"): (either / f"voice_{v}.wav").write_bytes(b""); (either / f"voice_{v}.txt").write_text(v)
for v, manner, was in (("she", "любопытной", "была"), ("he", "любопытного", "был"), (None, "любопытной", "была")):
    (either / "config.json").write_text(json.dumps({"character_is": v})); c = character.Character("either")
    assert c.he == (v == "he") and c.get("manner") == manner and c.voice.name == f"voice_{v or 'she'}.wav" and c.voice_text == (v or "she") and character.mine((either / "soul.md").read_text(), c.he) == f"Ты {was}.\n", v

# awake, from one to the other: everybody who holds this character sees it; the rest of the settings stays
(either / "config.json").write_text(json.dumps({"character_is": "she", "voice": False})); c = character.Character("either"); c.turn("he")
assert c.either and c.he and c.voice.name == "voice_he.wav" and c.get("manner") == "любопытного" and json.loads((either / "config.json").read_text()) == {"character_is": "he", "voice": False} and not character.Character("soul_ru").either
import live
L = live.Life.__new__(live.Life); did = []; L.flesh, L.selves, L.isk = c, {"ru": 1}, types.SimpleNamespace(cfg={"voice": True}, turned=lambda: None); L.minds = lambda: [L.isk]; L.know = lambda: did.append("know"); L.waits = lambda t, going: did.append(t); L.bubble = did.append; L.voice_anew = lambda: did.append(c.voice.name) or True
was = character.me; character.me = c
assert "уже" in L.turn("he") and not did and "теперь" in L.turn("she") and not c.he and not live.console.HE and did == ["know", "Меняю голос...", "voice_she.wav", "know", did[-1]] and "теперь" in did[-1]
assert "теперь" in L.turn("he") and live.console.HE; live.console.HE = False; L.flesh = character.Character("soul_ru"); did.clear(); assert "всегда" in L.turn("he") and not did
M = mind.Soul.__new__(mind.Soul); M.talk, M.me, M.keep = [], c, lambda: did.append("kept"); did.clear(); M.turned(); assert not M.talk and not did, "nothing was said yet"
M.talk.append({}); M.turned(); assert "раньше ты говорила о себе «она», с этой минуты «он»" in M.talk[-1]["message"] and set(M.talk[-1]) >= {"at", "who", "key", "answer", "alone"} and did == ["kept"]
M.people = types.SimpleNamespace(key=lambda who: None); by = types.SimpleNamespace(name="host")
assert not M.same(M.talk[-1]["who"], by) and not M.same(by, None) and M.same(by, by), "words from the console right after an event, which is nobody's"
# in F4 one Enter does it, and nothing else can be done with that row
import papers
turned = []; D = papers.Desk([either], lambda job: job(), None, None, lambda kind, id: turned.append((kind, id)) or "ок"); at = lambda: next(i for i, r in enumerate(D.rows) if r.text == "Он или она")
for key in (b"\x1b[3~", b"+", b" ", b"\x1b[2~"): D.at = at(); D.feed(key)
while D.trail: D.feed(b"\x1b[D")
assert not turned and (either / "config.json").exists(); D.at = at(); D.feed(b"\r"); assert turned == [("gender", "she")]
character.me = was; assert "Он или она" not in [r.text for r in papers.Desk([was.home], None, None, None).rows]

# a full name stands above the head and in the prompts about it; called by either name, they answer
(either / "character.json").write_text(json.dumps({**json.loads((real / "soul_ru/character.json").read_text()), "latin": "Pip", "full_name": "PipAI"})); c = character.Character("either")
assert c.tag == "PipAI" and "«PipAI» над головой" in c.retell("«Soul (AI)» над головой, Soul") and c.retell("Soul").endswith("Pip") and character.Character("soul_ru").tag.endswith(" (AI)") and "pipai" in character.called()
assert chat.Chat.called("PipAI, hi", c) and chat.Chat.called("hey Pip", c)

# start.sh --as: the same character as a creature of the host, or as a user
(either / "config.json").write_text(json.dumps({"body": "user", "resonite": {"command": "x"}}))
for as_, kind, cmd in ((None, "user", "x"), ("own", "user", "x"), ("host", "object", None)):
    with unittest.mock.patch.dict("os.environ", {"SOULKIT_AS": as_} if as_ else {}): s = character.settings(either)
    assert s["body"] == kind and s["resonite"].get("command") == cmd, as_

# the first steps ask for the way, and keep what was set by hand
import first_steps
(tmp / "characters/pip").mkdir(parents=True); (tmp / "own_account").mkdir(); (tmp / "own_account/config.example.json").write_text('{"body": "user", "roam": true, "resonite": {"command": "x"}}'); cfg = tmp / "characters/pip/config.json"
first_steps.account(tmp, "pip", False); assert not cfg.exists()
cfg.write_text('{"roam": false}'); first_steps.account(tmp, "pip", True); assert json.loads(cfg.read_text()) == {"body": "user", "roam": False, "resonite": {"command": "x"}}
first_steps.account(tmp, "pip", False); assert json.loads(cfg.read_text())["body"] == "object"; first_steps.account(tmp, "pip", True); assert json.loads(cfg.read_text())["resonite"] == {"command": "x"}

him = object.__new__(character.Character); him.he, him.name, him.latin, him.tag, him.data, him.cases, him.kinds = True, "Х", "X", "X (AI)", {}, character.CASES, character.KINDS
assert "«рад», «немного растерян»" in him.prompt(state.REFLECT) and "обижена |" not in him.prompt(state.REFLECT)  # small models copy the examples

# her old files move in once, and nothing is ever overwritten
root, home = tmp / "old", tmp / "old/characters/soul_ru"; (root / "profiles").mkdir(parents=True); (root / "music").mkdir(); (home / "music").mkdir(parents=True)
for f in ("diary.md", "diary_old.md", "state.json", "profiles/host.json", "music/opened.json", "music/a.ogg", "README.md"): (root / f).write_text(f)
(home / "state.json").write_text("newer")
assert sorted(character.move_in(root, home)) == ["diary.md", "diary_old.md", "music/a.ogg", "music/opened.json", "profiles"]
assert (home / "profiles/host.json").read_text() == "profiles/host.json" and (home / "state.json").read_text() == "newer" and (root / "state.json").exists() and (root / "README.md").exists()
assert character.move_in(root, home) == []
shutil.rmtree(tmp); print("CHARACTER OK")
