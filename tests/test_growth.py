"""Growing and shrinking: softly, within limits, never in somebody's hands; what people read keeps its size. No Resonite, no mind."""
import standin
import pathlib, sys, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character
character.choose("soul_ru")
import features, growth, tongue, wakes

V = lambda x, y=0, z=0: {"x": x, "y": y, "z": z}
class World:
    lost = False
    def __init__(self, usual):
        self.slots = {"B": [V(0), usual], "R": [V(0), 1], "side": [V(0), 1 / usual], "little": [V(0), 1 / usual], "tag": [V(0, 1.5), 1], "pan": [V(-.75, 1), 1], "bub": [V(1, 1), 1], "mini": [V(-.4, 1), 1]}
        self.parent, self.steps = {"id": "Root", "name": "Root"}, []
    def call(self, tool, **a):
        match tool:
            case "get_slot_transform": p, s = self.slots[a["id"]]; return {"local": {"position": p, "scale": dict.fromkeys("xyz", s)}}
            case "get_slot": return self.parent if a["id"] == "P" else {"parent": "P"}
            case "run_batch":
                for op in a["ops"]:
                    x, s = op["args"], self.slots[op["args"]["id"]]
                    if "scale" in x: s[1] = x["scale"]["x"]
                    if "position" in x: s[0] = x["position"]
                self.steps.append((time.time(), self.slots["B"][1]))
IDS = {k: k for k in ("side", "little", "tag", "pan", "bub", "mini")} | {"root": "R"}
def made(real, usual): w = World(usual); done = []; return w, growth.Growth(w, IDS, types.SimpleNamespace(id="B", user=real), lambda: done.append(1)), done
def until(done, n=1, s=6):
    end = time.time() + s
    while len(done) < n and time.time() < end: time.sleep(.01)
    assert len(done) == n

# a body of the program: it grows, its panel does not, and gives way; the name stays above the head
for turn in range(5):
    w, g, done = made(False, .01)
    out = g.use({"percent": 200}); assert "Готово" in out and "растёшь" in out and "3,0 м" in out; until(done)
    assert abs(w.slots["B"][1] - .02) < 1e-9 and abs(w.slots["side"][1] * w.slots["B"][1] - 1) < 1e-9 and g.now == 200 and w.slots["tag"][0]["y"] == 3 and abs(w.slots["pan"][0]["x"] + 1.1) < 1e-9 and w.slots["bub"][0]["x"] > 1.3
    sizes = [s for _, s in w.steps]; assert sizes == sorted(sizes)
    smooth = len(sizes) > 15 and max(b / a for a, b in zip(sizes, sizes[1:])) < 1.12
    if smooth: break  # a busy computer may leave out some steps; five times in a row it does not
assert smooth, "it jumps"
assert "уже" not in g.use({"percent": 200}) and "Ничего не изменилось" in g.use({"percent": 200}) and len(done) == 1
assert "200%" in growth.note(g.now) and "200%" in growth.tool(g.now)[1] and growth.note(100) == ""
g.use({"percent": 100}); until(done, 2); assert abs(w.slots["pan"][0]["x"] + .75) < 1e-9 and w.slots["tag"][0]["y"] == 1.5
# neither an ant nor Godzilla, and no nonsense
out = g.use({"percent": 1}); until(done, 3); assert g.now == growth.LEAST and "20%" in out and "дрожать" in out and "30 см" in out and "Дальше нельзя" in g.use({"percent": 2})
assert w.slots["pan"][0]["x"] == -.75, "a small body leaves the panel where it is"
for bad in ({}, {"percent": "big"}, {"percent": 0}, {"percent": -5}, {"percent": True}, {"percent": float("nan")}, {"percent": float("inf")}): assert g.use(bad).startswith("Ошибка") and g.now == 20
assert "300%" in g.use({"percent": 5000}); time.sleep(.5); g.use({"percent": 100}); until(done, 4); time.sleep(.3); assert g.now == 100 and len(done) == 4, "the newer wish wins"
# in somebody's hands
w.parent = {"name": "Holder"}; n = len(w.steps); assert "держат" in g.use({"percent": 50}) and len(w.steps) == n
w.parent = {"name": "Root"}; g.use({"percent": 300}); time.sleep(.4); w.parent = {"name": "x", "components": [{"type": "AvatarAnchor"}]}; until(done, 5); assert 100 < g.now < 300, "picked up on the way"
# a user: the panel stands apart, and a size from before is noticed
w, g, done = made(True, 1); assert g.now == 100 and not g.fronts; g.use({"percent": 50}); until(done); assert w.slots["B"][1] == .5 and w.slots["side"][1] == 1 and w.slots["tag"][0]["y"] == 1.5
assert growth.Growth(w, IDS, g.body).now == 50
w.lost = True; w.call = lambda *a, **k: 1 / 0; g.glide(50, 100, g.turn)  # the world has closed

assert features.state({"features": {"size": "auto"}}, "size") == "auto" and "size" in wakes.called("Стань маленьким!") and "size" in wakes.called("а можешь уменьшиться?") and "size" not in wakes.called("Привет, как дела? Просто так")
en = tongue.family("en"); assert "size" in en.wakes.called("can you shrink a bit") and "size" in en.wakes.called("become huge!") and not tongue.RUSSIAN.search(str(en.growth.tool(50)) + en.growth.note(50) + en.growth.tall(150))
# what a small mind is told, since it overlooks it
for text, now, to in (("Стань вдвое меньше", 100, 50), ("А теперь стань ещё меньше, самым крошечным!", 50, 20), ("Вернись к обычному росту", 50, 100), ("Стань огромным, как дом!", 100, 300), ("Давай в тысячу раз больше!", 100, 100000), ("можешь стать чуть больше?", 100, 130), ("Стань в 3 раза меньше", 150, 50), ("вырасти до 150%", 100, 150), ("Can you shrink to half your size?", 100, 50), ("Back to normal please", 50, 100), ("Now grow twice as big", 100, 200), ("become tiny", 100, 20), ("can you be a bit smaller?", 100, 75),
                      ("Сколько сейчас твой рост?", 50, None), ("Не расти больше!", 100, None), ("Просто расскажи, как прошёл день", 50, None), ("Стань больше похожим на Душу", 100, None), ("Я стал больше есть", 100, None), ("Давай меньше болтать", 100, None), ("Большой дом у тебя", 100, None)):
    assert growth.wish(text, now) == to, (text, growth.wish(text, now), to)
for text, now, to in (("Can you shrink to half your size?", 100, 50), ("Back to normal please", 50, 100), ("Now grow twice as big", 100, 200), ("become tiny", 100, 20), ("grow 3 times bigger", 50, 150), ("grow to 150%", 100, 150), ("Don't grow", 100, None), ("How big are you?", 50, None), ("Tell me about your day", 50, None)):
    assert en.growth.wish(text, now) == to, (text, en.growth.wish(text, now), to)
assert not growth.REFUSES.search("Хорошо, возвращаюсь к обычному росту.") and growth.REFUSES.search("Не хочу, мне и так хорошо.") and en.growth.REFUSES.search("No, I like it here") and growth.HOW.search("Сколько сейчас твой рост?") and en.growth.HOW.search("How big are you now?")
import guards
assert guards.unechoed("[среда 2026-12-30 14:30:46, голосом, ValkaTR] Стань меньше\nЯ стал меньше.", "Стань меньше") == "Я стал меньше." and guards.unechoed("[среда, ValkaTR] Стань", "Стань") == "" and guards.unechoed("Хорошо.", "Стань") == "Хорошо."
assert guards.SHE.search("Теперь я совсем крошечная") and not guards.SHE.search("Я живу. Комната большая")
print("ALL OK")
