"""The host sets a character up in words: settings.py. No Resonite, no model."""
import standin
import json, pathlib, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import contact, live, settings as S, steps

for t, r in {"ты теперь левша": ("paw", "left"), "Душа, будь правшой!": ("paw", "right"), "стань амбидекстром": ("paw", "both"), "you are left-handed now": ("paw", "left"), "be ambidextrous please": ("paw", "both"), "ты теперь мальчик": ("gender", "he"), "говори о себе в женском роде": ("gender", "she"), "you are a girl now": ("gender", "she"),
             "выключи умение «Дневник»": ("skill", "diary", False, "дневник"), "включи навык гуляет сам": ("skill", "roam", True, "гуляет сам"), "поставь умение графики на авто": ("skill", "plots", "auto", "графики"), "turn off the skill plots": ("skill", "plots", False, "plots"), "turn on the memes skill": ("skill", "memes", True, "memes"),
             "А также переходи в режим свободного перемещения. Делай что хочешь.": ("skill", "roam", True, S.called("roam", "ru")), "выйди из режима свободного перемещения": ("skill", "roam", False, S.called("roam", "ru")), "switch to free roam mode": ("skill", "roam", True, S.called("roam", "ru")), "выключи умение летать": ("skill", None, False, "летать"), "какие у тебя умения?": ("list",), "what skills do you have?": ("list",)}.items(): assert S.asked(t, ("Душа",)) == r, (t, S.asked(t, ("Душа",)))
for t in ("ты левша?", "помаши левой", "Мила левша", "он пришёл", "включи секундомер", "включи музыку", "будь добр", "стань невидимым", "ты теперь мой друг", "you are a genius", "у меня есть умение готовить", "", "ты теперь левша, но только в этой истории про пирата и его корабль, который плывёт за край карты к далёким островам"): assert S.asked(t) is None, (t, S.asked(t))
assert [S.hand(t) for t in ("левая", "правша", "обе", "right", "", "третья")] == ["left", "right", "both", "right", None, None]
assert S.typed("дневник выкл") == ("diary", False, "дневник") and S.typed("вкл мемы")[:2] == ("memes", True) and S.typed("графики авто")[:2] == ("plots", "auto") and S.typed("мемы")[:2] == ("memes", None) and S.typed("") == (None, None, "")
assert all(S.find(x) == k for k, title in S.skills().items() for x in (title, S.called(k, "en"))), [(k, S.find(t), S.find(S.called(k, "en"))) for k, t in S.skills().items()]
assert contact.is_order("ты теперь левша") and contact.is_order("выключи умение дневник")

# it stands in the config.json of both selves, the paw in the one whose body it is; everything else there stays
root = pathlib.Path(tempfile.mkdtemp()); a, b = root / "a_ru", root / "a_en"
for h, d in ((a, {"selves": {"en": "a_en"}}), (b, {"self_of": "a_ru"})): h.mkdir(); (h / "character.json").write_text(json.dumps(d)); (h / "config.json").write_text('{"mine": 1}')
read = lambda h: json.loads((h / "config.json").read_text())
assert S.do(a, ("paw", "left"), "ru") == "Теперь я левша!" and steps.handed(a) == "left" and S.do(a, ("paw", "left"), "en") == S.SAYS["en"]["same"] and read(a)["mine"] == 1
said = S.do(a, ("skill", "diary", False, "дневник"), "ru"); assert "«Дневник» выключено" in said and "посплю" in said and [read(h)["features"]["diary"] for h in (a, b)] == [False, False]
assert "same" and S.do(a, ("skill", "diary", False, ""), "ru") == S.SAYS["ru"]["same"] and "is on" in S.do(a, ("skill", "diary", True, ""), "en") and "летать" in S.do(a, ("skill", None, True, "летать"), "ru")
assert "Включено: " in S.do(a, ("list",), "ru") and "diary" in S.do(a, ("list",), "en")
for l in S.SAYS.values(): assert l.keys() == S.SAYS["ru"].keys()

# in the world: the host only, at once for walks, the list in writing; others hear that it is not for them
def life(**k):
    out = []
    x = types.SimpleNamespace(lang="ru", rover=None, isk=types.SimpleNamespace(cfg={}), flesh=types.SimpleNamespace(home=a, either=k.get("either", False)), tell=lambda t, **k: out.append(("says", t)), bubble=lambda t, **k: out.append(("shows", t)), turn=lambda to: out.append(("turn", to)))
    return x, out
x, out = life(); L = live.Life
L.sets(x, ("paw", "right")); L.sets(x, ("list",)); assert out[0] == ("says", "Теперь я правша!") and out[1][0] == "shows"
L.sets(x, ("skill", "roam", True, "")); assert x.rover and x.isk.cfg["roam"] is True; L.sets(x, ("skill", "roam", False, "")); assert x.rover is None
L.sets(x, ("gender", "he")); assert "один и тот же" in out[-1][1]; x, out = life(either=True); L.sets(x, ("gender", "he")); assert out == [("turn", "he")]
x, out = life(); L.sets(x, ("paw", "left"), False); assert not out and steps.handed(a) == "left", "from the console: not aloud"
print("ok")
