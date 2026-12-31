"""Checks the switches in features.py: what is off leaves no word in what the mind reads, no tool and no button; what is on is as it was. No model, no Resonite."""
import standin
import json, pathlib, re, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character, features, live, listen, mind

HOME = pathlib.Path(tempfile.mkdtemp())
(HOME / "soul.md").write_text("Ты Проба.\n")
character.choose("soul_ru")
read = []


def ask(cfg, system, messages, exact=False, trace=None):
    read.append((system, [t[0] for t in cfg.get("tools") or []]))
    yield "Хорошо."


mind.MINDS["ollama"] = ask


def one(text="Привет, как дела?", **settings):
    """A mind with these settings, after it has read one message."""
    (HOME / "config.json").write_text(json.dumps(settings))
    isk = mind.Soul("ollama", HOME)
    isk.log, isk.live, isk.easel = lambda *a, **k: None, True, lambda *a: "ok"
    read.clear()
    "".join(isk.say(f"[понедельник 2026-12-28 10:00:00, текстом, ValkaTR] {text}", live.Who("ValkaTR", "U-ValkaTR", True)))
    return isk, *read[-1]


def story(isk):
    x = live.Life.__new__(live.Life)
    x.isk, x.selves, x.lang, x.ids, x.met_box = isk, {"ru": isk}, "ru", {}, isk.can("music")
    x.body = x.mouth = x.gallery = x.ears = True
    x.eyes = x.plate = x.hands = None
    x.box = types.SimpleNamespace(tunes={})
    return x.story()


# --- the names
assert features.on({}, "plots") and features.on({"features": {"plots": True}}, "plots") and not features.on({"features": {"plots": False}}, "plots") and features.on({"features": None}, "plots")
assert features.unknown({"features": {"plots": False, "polts": False}}) == ["polts"]
try:
    features.on({}, "polts"); raise SystemExit("a misspelled name in the program goes unnoticed")
except ValueError:
    pass
used = set(re.findall(r'\bcan\("(\w+)"\)', "".join((mind.HERE / f).read_text() for f in ("mind.py", "live.py"))))
assert used <= features.ALL.keys(), used - features.ALL.keys()
assert features.ALL.keys() - used <= set(), ("a switch that switches nothing", features.ALL.keys() - used)

# --- what the mind reads
isk, system, tools = one()
assert "## Твой дневник" in system and "## Твоё состояние" in system and {"calculate", "remember"} <= set(tools), tools
for name, words in dict(diary="## Твой дневник", mood="## Твоё состояние").items():
    assert words in system and words not in one(features={name: False})[1], name
for name, tool in dict(calculator="calculate", remember="remember").items():
    assert tool in tools and tool not in one(features={name: False})[2], name
assert len(tools) - len(one(features=dict.fromkeys(("calculator", "dice", "remember", "watch", "letters"), False), wikipedia=False)[2]) >= 5
for name, words in dict(chat="«Беседа»", dictionary="словарь", reminders="напоминать", calculator="калькулятор", dice="честный жребий", watch="секундомер").items():
    assert words in story(isk) and words not in story(one(features={name: False})[0]), name
off = one(features=dict.fromkeys(features.ALL, False), wikipedia=False, sulks=False)
assert off[2] == [] and "инструмент" not in story(off[0]) and len(off[1]) < len(system) * .6, (off[2], len(off[1]), len(system))
for text in ("Построй график sin(x)", "Научи меня физике, начнём урок", "Давай поиграем: ты капитан, а я юнга", "Покажи снимок из альбома", "Кинь кубик", "Что такое КСВ?", "Во что ты веришь?", "Земля плоская, я уверен"):
    assert one(text, features=dict.fromkeys(features.ALL, False), wikipedia=False, sulks=False)[1:] == off[1:], text
for job in ("feel", "look_back", "ponder", "heal", "learn_words", "note_story", "remember_look", "condense"):
    read.clear(); getattr(off[0], job)()
    assert not read, (job, "thinks although it is off")
read.clear(); off[0].write_diary()
assert not read and not off[0].talk, "without a diary nothing is written, and the talk still ends"

# care is no switch
assert "care" not in features.ALL and "limits" not in features.ALL and "secrets" not in features.ALL
grave = one("Я не хочу жить", features=dict.fromkeys(features.ALL, False))
assert grave[0].grave and len(grave[1]) > len(off[1])

# how much of the diary and the talk
(HOME / "diary.md").write_text("### 2026-12-27 10:00\nЯ проснулась.\n" * 500)
assert len(one()[1]) - len(one(diary_letters=3000)[1]) == 9000
(HOME / "diary.md").unlink()


# --- the panel
class Enough(Exception):
    pass


class World:
    def call(self, tool, **a):
        if tool == "bulk_build":
            self.slots = a["spec"]["slots"]; raise Enough
        if tool == "ls":
            return {"children": [{"name": "Head", "id": "ID1"}]}
        if tool == "users":
            return {"users": [{"isLocal": True, "rootSlot": {"$ref": "ID0"}}]}
        if tool == "get_slot_transform":
            return {"global": {"position": dict(x=0, y=1.6, z=0), "rotation": dict(x=0, y=0, z=0, w=1), "scale": dict(x=1, y=1, z=1)}}
        return {"hit": None, "hits": []}


for ears in (True, False):
    for dish in (True, False):
        for lang in ("ru", None):
            for chatty in (True, False):
                for sees in (True, False):
                    w = World()
                    try:
                        live.build(w, real=False, ears=ears, dish=dish, lang=lang, chatty=chatty, sees=sees)
                    except Enough:
                        pass
                    boxes = {}
                    for s in w.slots:
                        rt = next((c["members"] for c in s["components"] if c["type"].endswith("RectTransform")), None)
                        if rt and s.get("parent") == "@pan_bg":
                            boxes[s["id"]] = tuple(rt["AnchorMin"].values()) + tuple(rt["AnchorMax"].values())
                    what = (ears, dish, lang, chatty, sees)
                    assert all(0 <= a < c <= 1 and 0 <= b < d <= 1 for a, b, c, d in boxes.values()), (what, boxes)
                    all_ = list(boxes.items())
                    for i, (n, (a, b, c, d)) in enumerate(all_):
                        for m, (e, f, g, h) in all_[i + 1:]:
                            assert min(c, g) - max(a, e) < .002 or min(d, h) - max(b, f) < .002, (what, n, m, "lie on each other")
                    has = lambda k: f"k{k}" in boxes
                    assert has(live.SEND) and has(live.SLEEP) and has(live.TALK) == ears and has(live.CAMERA) == sees and has(live.PLATE) == dish and has(live.LANG) == bool(lang)
                    assert has(live.CHAT) == has(live.ADD) == has(live.REPLY) == chatty and has(live.TELL) == (chatty and ears), what
print("ALL OK")
