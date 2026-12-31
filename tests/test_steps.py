"""Groups of people, a free place among them, the way there, waving: crowd.py, steps.py and what the bodies do. No Resonite, no model."""
import standin
import json, math, pathlib, sys, tempfile, threading, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import avatar, body, crowd, live, steps

v = lambda x, z=0, y=1.5: {"x": x, "y": y, "z": z}
def one(id, x, z, yaw=None, **k): return {"id": id, "name": id, "pos": v(x, z), "yaw": yaw, "part": None, "host": False, "here": True, "mood": "", **k}
ids = lambda bs: ["".join(sorted(p["id"] for p in b)) for b in bs]
ring = [one(n, 10 + 1.2 * math.sin(a), 1.2 * math.cos(a), math.degrees(a) + 180) for n, a in zip("ABC", (0, 1.6, 3.1))]
# who stands with whom
folk = [*ring, one("D", 20, 0, 90), one("E", 21.4, 0, 270), one("F", 30, 30), one("G", 10, .5, part="hub")]
assert ids(crowd.blobs(folk)) == ["ABC", "DE", "F", "G"]
assert ids(crowd.blobs([one("A", 0, 0, 270), one("B", 1.2, 0, 90)])) == ["A", "B"] and ids(crowd.blobs([one("A", 0, 0, 270), one("B", .6, 0, 90)])) == ["AB"], "back to back"
assert ids(crowd.blobs([one("A", 0, 0), {**one("B", .5, 0), "pos": v(.5, 0, 5)}])) == ["A", "B"], "another floor"
assert crowd.private(folk[3:5]) and not crowd.private(ring) and not crowd.private([folk[3], {**folk[4], "yaw": 90}])
assert [crowd.size(n) for n in (1, 3, 5, 9)] == ["один", "маленькая группа", "средняя группа", "большая группа"]
t = crowd.listed([*folk, one("H", -9, 0, mood="busy")], v(0)); assert "маленькая группа  3" in t and "H (занят)" in t and "в другой части мира" in t and "говорят вдвоём" in t, t
assert "A, B, C" in crowd.card(folk, v(0), "а кто с кем стоит?") and crowd.card(folk, v(0), "привет") == ""
# a free place: not in anybody's face, not between them, looking at the middle
for blob in (ring, folk[3:5], ring[:2]):
    s, c = crowd.spots(blob, v(0))[0], crowd.middle(blob)
    assert min(crowd.flat(s, p["pos"]) for p in blob) >= crowd.ROOM * .97 and crowd.flat(s, c) < 3 and crowd.apart(s["yaw"], crowd.bearing(s, c)) < 1, (s, ids([blob]))
s = crowd.spots([one("F", 0, 0, 0)], v(0, 9))[0]; assert s["z"] > 1.2 and .3 < abs(s["x"]) < 1.2 and crowd.apart(s["yaw"], crowd.bearing(s, v(0))) < 1, s
row = [one("A", 0, 0, 0), one("B", 1, 0, 5), one("C", 2, 0, -5)]; s = crowd.spots(row, v(9))[0]; assert abs(s["z"]) < .3 and s["x"] > 3 and crowd.apart(s["yaw"], 0) < 1, "before a mirror: at the end of the row"
# whom she is curious about
P = lambda bs, me=v(0), seen={}, nosed={}, now=1e6: crowd.pick(bs, me, seen, nosed, now, lambda: .5)
assert P(crowd.blobs(folk[:5]))[0] == "join" and ids([P(crowd.blobs(folk[:5]))[1]]) == ["ABC"] and P([folk[3:5]]) is None, "two who talk alone"
assert P([ring], v(10)) is None and P([ring], seen={k: 1e6 - 60 for k in "ABC"}) is None and P([ring], seen={k: 1e6 - 60 for k in "AB"})[0] == "join"
assert P([[one("F", 5, 5, mood="busy")]]) is None and P([[one("F", 5, 5, mood="invisible")]]) is None and P([[one("F", 5, 5, mood="away")]]) is None and P([[one("F", 5, 5, mood="away", here=False)]])[0] == "sniff" and P([[one("F", 5, 5, here=False)]], nosed={"F": 1e6 - 60}) is None
assert P([[one("F", 5, 5, here=False, mood="busy")]]) is None
# the way: straight, around a wall, none; people are walked around
def world(walls=(), holes=()):
    """walls: (x, z from, z to); the ground is at 0."""
    def call(tool, **a):
        assert tool == "raycast"; o, d = a["origin"], a["direction"]
        if d["y"] < -.9: return {"hits": [] if any(abs(o["x"] - h) < .5 for h in holes) else [{"point": {"y": 0}, "normal": {"y": 1}, "distance": o["y"], "path": "Root/Floor"}]}
        out = [{"distance": 1, "path": "Root/User Kot/Head"}]
        for x, lo, hi in walls:
            if abs(d["x"]) > 1e-6 and 0 < (n := (x - o["x"]) / d["x"]) < a["maxDistance"] and lo < o["z"] + d["z"] * n < hi: out.append({"distance": n, "path": "Root/Wall"})
        return {"hits": out}
    return call
g = lambda x, z=0: v(x, z, 0)
w = steps.way(world(), g(0), g(6)); assert len(w) == 10 and w[-1]["x"] == 6 and all(abs(p["z"]) < 1e-9 for p in w) and steps.corners(w, g(0)) == [w[-1]]
w = steps.way(world([(3, -1, 1)]), g(0), g(6)); assert w and max(abs(p["z"]) for p in w) > 1 and len(steps.corners(w, g(0))) == 2
assert steps.way(world([(3, -99, 99)]), g(0), g(6)) is None and steps.way(world(holes=[3]), g(0), g(6)) is None and steps.way(world(), g(0), g(60)) is None
w = steps.way(world(), g(0), g(6), [v(3)]); assert w and max(abs(p["z"]) for p in w) > 1 and len(steps.way(world(), g(0), g(6), [v(6.9), v(-.3)])) == 10
# words
for t, a in (("помаши лапкой", "both"), ("Мила, помаши всем левой лапой", "left"), ("wave your right paw", "right"), ("не маши", None), ("а как ты машешь?", None), ("привет", None), ("Хорошо, помахай лапой.", "both"), ("Помахай лапой.", "both"), ("помахай правой", "right"), ("можешь помахать?", "both"), ("махни лапкой", "both"), ("wave paw", "both"), ("ok, now wave paw", "both"), ("can you wave?", "both"),
             ("не махай", None), ("махни на это лапой", None), ("a sound wave is long", None)): assert steps.asked(t) == a, t
for t in ("подойди ко мне", "иди сюда", "come here", "иди к нам пешком"): assert steps.ON_FOOT.search(t), t
for t in ("не подходи ко мне", "телепортируйся ко мне", "мне идти?"): assert not steps.ON_FOOT.search(t), t
assert steps.ACT.search("*машет лапкой* Привет!") and not steps.ACT.search("я машу рукой")
assert steps.deed("Привет! *машет левой лапкой*") == "*машет левой лапкой*" and steps.deed("привет") == "" and steps.side("*машет левой лапкой*") == "left"
# which paw
assert steps.paw("left") == "left" and steps.paw("both", "left", lambda: .1) == "right" and steps.paw("both", "left", lambda: .9) == "left" and {steps.paw("both") for _ in range(60)} == {"left", "right"}
with tempfile.TemporaryDirectory() as d:
    d = pathlib.Path(d); assert steps.handed(d) == "both"
    (d / "character.json").write_text('{"hand": "right"}'); assert steps.handed(d) == "right"
    (d / "config.json").write_text('{"roam": true}'); assert steps.turn(d, "left") == "left" and steps.handed(d) == "left" and json.loads((d / "config.json").read_text())["roam"] is True
# the body: a wave goes before walking and talking, and ends by itself
B = body.Body.__new__(body.Body); B.lock, B.waving, B.walking, B.speaking, did = threading.RLock(), False, False, False, []
B.parts = {k: k for k in ("animator", "idle", "talk", *body.MOVES)}; B.w = types.SimpleNamespace(set=lambda i, Clip: did.append(Clip["$ref"]))
B.talk(True); assert B.wave("left", .1); B.walk(True); time.sleep(.3); B.walk(False); B.talk(False); assert did == ["talk", "wave_left", "walk", "talk", "idle"], did
del B.parts["wave_right"]; assert B.wave("right") is False
A = avatar.Avatar.__new__(avatar.Avatar); A.w = types.SimpleNamespace(lost=False, call=lambda tool, **a: {"waving": True}); assert A.wave("left") is True
def old(*a, **k): raise live.Gone("Unknown tool")
A.w.call = old; assert A.wave("left") is False
# walking there: the program looks after it, and stops when somebody speaks
class W:
    lost = False
    def __init__(self, ends=3): self.n, self.ends, self.did = 0, ends, []
    def call(self, tool, **a):
        if tool == "get_slot_transform": return {"global": {"position": g(self.n), "rotation": {"x": 0, "y": 0, "z": 0, "w": 1}}}
        self.did.append((tool, a)); self.n += not a.get("stop"); return {"state": "there" if self.n > self.ends else "moving"}
doll = types.SimpleNamespace(user=False, look_along=lambda *a: None, walk=lambda on: did.append(on)); way = steps.way(world(), g(0), g(6)); did.clear()
assert steps.go(W(), doll, "s", g(0), way) == "there" and did == [True, False]
w = W(99); assert steps.go(w, doll, "s", g(0), way, stop=lambda: True) == "stopped" and w.did[-1][1].get("stop") and did[-1] is False
w = W(); w.call = lambda tool, **a: W().call(tool) if tool == "get_slot_transform" else old(); assert steps.go(w, doll, "s", g(0), way) is None
# joining: on foot, else with a flash; and not at all when somebody speaks on the way
def life(walls=(), result="there", talk=False):
    L = live.Life.__new__(live.Life); L.did, ray = [], world(walls); L.growth, L.lame = None, False; L.w = types.SimpleNamespace(lost=False, call=lambda tool, **a: ray(tool, **a) if tool == "raycast" else {"global": {"position": g(0), "rotation": {"x": 0, "y": 0, "z": 0, "w": 1}}})
    L.ids = {"root": "r"}; L.body = types.SimpleNamespace(user=False, face=lambda *a: L.did.append("face"), sniff=lambda t: L.did.append("sniff"), id="b"); L.bubble = lambda *a, **k: L.did.append(a[0]); L.leap = lambda goal, *a, **k: L.did.append("leap")
    steps.go = lambda *a: L.did.append("go") or result
    return L
walk = steps.go; u = {"id": "A"}
for kw, did in (({}, ["go", "face"]), ({"result": None}, ["go", "leap", "face"]), ({"walls": [(5, -99, 99)]}, ["leap", "face"]), ({"result": "stuck"}, ["go", "leap", "face"])):
    L = life(**kw); L.isk = types.SimpleNamespace(); assert L.joins(ring, folk[:3], u, None) and L.did == did, (kw, L.did)
L = life(result="stopped"); assert not L.joins(ring, folk[:3], u, None) and L.did == ["go"]
L = life(result=None); L.joins(ring, folk[:3], u, None); L.did.clear(); L.joins(ring, folk[:3], u, None); assert L.did == ["leap", "face"], "an old mod is asked once"
steps.go = walk
print("STEPS OK")
