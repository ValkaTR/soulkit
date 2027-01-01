"""Checks without Resonite and without a model how she changes the colours of her panels, in both languages: what means something keeps its colour, the night is exactly as before, everything that hangs is painted anew, and the textures close at their edges."""
import standin
import contextlib, io, json, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import hues, mind, paint, player, relief, tongue, wakes

E = tongue.family("en").paint
assert hues.LOOKS.keys() == paint.TELLING.keys() == E.TELLING.keys() and set(hues.TEXTURES) == paint.DRAWN.keys() == E.DRAWN.keys() and {x[6] for x in hues.LOOKS.values()} == set(hues.TEXTURES)
assert all((hues.SIGNS / f"{n}.png").exists() for n in (*hues.TEXTURES, "line", "bolts"))
BLUE, FIRM = ("10163a", "1a2150", "2a3580", "3a4690", "99ccff"), ("d2481c", "b03a44", "2f7f86", "2e6fd6", "ffffff", "fff2e0", "1f7a45")
for look in hues.LOOKS:
    hues.now = look
    assert all(hues.shade(h) == h for h in FIRM) and all((hues.shade(h) == h) == (look == "night") for h in BLUE), look
    for h in (*BLUE, "@line", "@wave", "@texture", "@bar:0.5"):
        c = hues.made(h); assert all(0 <= v <= 1 for v in c["baseColor"].values()) and json.loads(json.dumps(c)) == c
hues.now = "night"; c = hues.made("2a3580", .5)["baseColor"]; assert c == {"r": 42 / 255, "g": 53 / 255, "b": 128 / 255, "a": .5}


class World:
    def __init__(self): self.ops, self.gone = [], set()
    def call(self, tool, **a):
        if tool == "get_slot" and a["id"] in self.gone: raise RuntimeError("gone")
        if tool == "run_batch": self.ops += a["ops"]
        if tool == "reflect_set": self.ops.append(a)
        return {"url": a.get("path")}


w = World(); plan, _ = player.parts("x", 0, None, None, {}, "x", "room", (0, 0, 0), (0, 0, 0, 1), (1, 1, 1), room=True)
n = len(plan["slots"]); relief.Kit(w).detail(plan["slots"], ("back",)); names = [s["id"] for s in plan["slots"]]
assert len(names) == n + 2 and names[names.index("back") + 1:][:2] == ["back_tx", "back_ln"] and {"hue_texture", "hue_sprite"} <= {c["id"] for c in plan["slots"][0]["components"]}, "right above the background and below all else"
ids = {x: x for s in plan["slots"] for x in (s["id"], *(c["id"] for c in s["components"]))}
hues.HANGS.clear(); hues.remember(plan["slots"], ids); hues.remember([{"id": "old", "components": []}], {"old": "old"}); hues.WAVES["top"] = "wave"; w.gone.add("old")
hues.now = "steel"; hues.paint(w); got = {o["args"]["id"]: o["args"]["members"] for o in w.ops if "args" in o}
assert got["back_i"]["Tint"] == hues.made("0c1130") and got["hue_frame"]["URL"].endswith("bolts.png") and got["hue_texture"]["URL"].endswith("brushed.png") and "bar511_i" in got and "shut_i" in got and w.ops[-1]["target"] == "wave" and list(hues.HANGS) == ["top"]

with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
    here, hues.HERE = hues.HERE, pathlib.Path(d) / "program"; hues.HERE.mkdir()
    home = pathlib.Path(d) / "a"; home.mkdir(); hues.load(home); assert hues.now == "night"
    (home / "character.json").write_text('{"colours": "moss"}'); hues.load(home); assert hues.now == "moss"
    (hues.HERE / "paint.json").write_text('{"look": "ember"}'); hues.load(home); assert hues.now == "ember"
    for T in (paint, E):
        worn = []; X = T.Paint(home, lambda: worn.append(hues.now))
        assert "steel" in X.use({"look": "steel"}) and worn == ["steel"] and T.DRAWN["brushed"] in X.card() + X.use({}) + T.DRAWN["brushed"]
        X.use({"texture": "stars"}); assert hues.texture() == "stars" and hues.now == "steel"; hues.load(home); assert (hues.now, hues.pattern) == ("steel", "stars"), "kept"
        X.use({"back": True}); assert hues.texture() == "brushed"; X.use({"look": "honey"}); assert hues.texture() == "honeycomb"; k = len(worn)
        for odd in ({}, {"look": "plaid"}, {"texture": "cats"}, {"look": "honey"}, {"look": 5}): X.use(odd); assert hues.now == "honey" and len(worn) == k, odd
        X.wear = lambda: 1 / 0; assert X.use({"look": "rose"}).startswith(("Ошибка", "Error"))
    (home / "paint.json").write_text("[]"); hues.load(home); assert hues.now == "ember"; hues.HERE = here
hues.now, hues.pattern = "night", None

for t in ("сделай интерфейс зелёным", "поменяй цвет панелей", "хочу стальные панели", "смени фактуру", "верни прежнюю расцветку", "сделай табло тёмно-красным"): assert paint.wanted(t) and "colours" in wakes.__dict__["HINTS"], t
for t in ("какого цвета небо", "я поменял панель на кухне", "зелёный чай", "стань больше", "поменяй шрифт", "открой окно"): assert not paint.wanted(t), t
for t in ("make the panels green", "change the colour scheme", "I want a steel interface"): assert E.wanted(t), t
for t in ("the sky is blue", "how are you?", "get bigger", "open the door"): assert not E.wanted(t), t
assert mind.TOOLS[paint.NAME] == "colours"
import numpy as np
for k in hues.TEXTURES:  # side by side no seam: the jump over the edge is like any other
    a = hues.draw(k); assert a.shape == (hues.SIDE,) * 2 and 0 <= a.min() and a.max() <= 1
    for x in (a, a.T): inner = abs(np.diff(x, axis=0)).mean(1); assert abs(x[0] - x[-1]).mean() <= inner.max() * 1.05 + .01, k

# --- the spinner beside «Думаю...»
import spinner, pages
assert set(spinner.CHOICES) == set(paint.SPINS) == set(E.SPINS)
for k in spinner.CHOICES: row, many, wide, speed = spinner.parts(k); assert len(row) == many * wide and many > 2 and 4 <= speed <= 15 and not set(row) & set("<"), k
with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
    home, turned = pathlib.Path(d), []
    for T in (paint, E):
        X = T.Paint(home, lambda: 1 / 0, turned.append); X.use({"waits": "mouse"}); assert spinner.load(home) == "mouse" and turned == ["mouse"] and "mouse" in X.card(); assert X.use({"waits": "cat"}).startswith(("Ошибка", "Error")) and X.use({"waits": "mouse"}) and len(turned) == 1
        spinner.save(home, "classic"); turned.clear()
    (home / "spinner.json").write_text("[]"); assert spinner.load(home) == "classic"
    ops = []; P = pages.Pages(type("W", (), {"call": lambda self, tool, **a: ops.extend(a.get("ops", []))})(), *"abcdef", spin="s"); turns = lambda: [o["args"]["active"] for o in ops if o["args"]["id"] == "s"]
    import time; P.add("Привет"); assert not turns(); P.add("Думаю...", True, since=time.time()); assert turns() == [True]; P.tick(P.newest, "Думаю..."); P.add("Вот."); assert turns() == [True, False]
    ops.clear(); P.line = "words"; P.add("Думаю...", True, since=time.time()); P.tick(P.newest, "Думаю..."); put = lambda i: [next(iter(o["args"]["members"].values())) for o in ops if o["args"]["id"] == i]
    assert put("words")[-1] == "Думаю... 0 сек. " and put("a") == [""], "the words stand before the spinner and not twice"
    P.add("Вот."); assert "Вот." in put("a")[-1] and turns() == [True, False] and not put("words")[2:]
for t in ("поменяй крутилку", "хочу другую приколюху у «Думаю»", "пусть мышка бежит, пока ты думаешь"): assert paint.wanted(t), t
assert E.wanted("change the spinner") and not paint.wanted("как ты думаешь, мышка умная?" [:14])
print("PAINT OK")
