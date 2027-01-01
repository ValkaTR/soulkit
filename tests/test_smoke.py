"""smoke.py: what the words mean, that the flame lights the cigarette, that it can be put out at any moment, and that nothing is left behind."""
import standin  # first of all: a character of its own, and the way to the engine
import json, math, pathlib, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import smoke
from physics import xyz

X = {"cigarette": {"file": "c.resonitepackage", "size": 2.5, "start": 0, "burns": "root", "tip": "fire", "breath": "breath"}, "lighter": {"file": "l.resonitepackage", "size": 2, "flick": 0, "lid": 1, "flame": "pivot", "at": "flame"},
     "forbidden": {"words": "(?:здесь|тут) не курят|no smoking", "says": "Ну и что?", "music": "m.wav"}, "lines": ["Дым."]}
for text, want in {"закури": "on", "Камень, покури со мной": "on", "достань сигарету": "on", "light a cigarette": "on", "потуши сигарету": "off", "не кури": "off", "хватит курить": "off", "stop smoking": "off",
                   "здесь не курят!": "forbidden", "Тут не курят, молодой человек": "forbidden", "no smoking": "forbidden", "почему ты куришь?": None, "я вчера курил": None, "как закурить сигарету?": None, "мой дед курит трубку": None, "не закуривай": None, "убери меч": None, "зажги свет": None}.items():
    assert smoke.asked(text, X) == want, (text, smoke.asked(text, X), want)
assert smoke.asked("закури", {}) is None

for d in (xyz(0, 1, 0), xyz(0, -1, 0), smoke.unit(xyz(0, 0, 0), xyz(.3, .5, -.8))):  # the turn brings one direction to the other
    got = smoke.turned(smoke.along(d), xyz(0, 1, 0))
    assert math.dist(got.values(), d.values()) < 1e-6, (d, got)

home = pathlib.Path(tempfile.mkdtemp())
assert smoke.load(home) == {}
(home / "smoke").mkdir()
(home / "smoke/smoke.json").write_text(json.dumps(X))
assert smoke.load(home) == {}, "the things themselves are missing"
for f in "cl":
    (home / f"smoke/{f}.resonitepackage").write_bytes(b"x")
assert smoke.load(home) == X


class World:
    """Just so much of Resonite: a slot has a parent, a name and a place."""
    lost, lit = None, False

    def __init__(self, flicks):
        self.slots, self.n, self.log, self.flicks, self.lid, self.flame, self.burns, self.held = {}, 0, [], flicks, False, False, False, {}
        self.assets = self.add("Assets", None)

    def add(self, name, parent, p=(0, 0, 0)):
        self.n += 1
        self.slots[f"S{self.n}"] = {"name": name, "parent": parent, "position": xyz(*p), "rotation": {**xyz(0, 0, 0), "w": 1}, "scale": xyz(1, 1, 1), "tag": None}
        return f"S{self.n}"

    def sub(self, i):
        return [i] + [x for k, s in self.slots.items() if s["parent"] == i for x in self.sub(k)]

    def world(self, i):
        p, k = xyz(0, 0, 0), 1
        while i:
            s = self.slots[i]
            p = {c: s["position"][c] + s["scale"]["x"] * p[c] for c in "xyz"}
            k, i = k * s["scale"]["x"], s["parent"]
        return {"position": p, "rotation": {**xyz(0, 0, 0), "w": 1}, "scale": xyz(k, k, k)}

    def call(self, tool, **a):
        self.log.append((tool, a))
        i = a.get("id") or a.get("rootId")
        a = {k: None if k == "parentId" and v == "Root" else v for k, v in a.items()}
        i = None if i == "Root" and tool == "get_slot_transform" else i
        if tool == "get_slot_transform":
            return {"global": self.world(i)}
        if tool == "ls":
            return {"children": [{"id": k, "name": s["name"]} for k, s in self.slots.items() if s["parent"] == (None if i == "Root" else i)]}
        if tool == "find_slots":
            return {"matches": [{"id": k} for k in self.sub(i) if a.get("namePattern") == f"^{self.slots[k]['name']}$" or "tagPattern" in a and self.slots[k]["tag"] == smoke.TAG]}
        if tool == "import_package":
            t = self.add("thing", a["parentId"])
            self.slots[t]["position"] = a["position"]
            self.add("thing - Assets", self.assets)
            for name, p in (("root", (0, 0, 0)), ("fire", (0, 0, .1)), ("breath", (0, 0, 0))) if "/c." in a["path"] else (("pivot", (0, .05, 0)), ("flame", (0, .06, 0))):
                self.add(name, t, p)
            return {"root": {"$ref": t}}
        if tool == "cp":
            return {"$ref": self.add(a["name"], a["parentId"])}
        if tool == "find_components":
            lighter = any(self.slots[k]["name"] == "pivot" for k in self.sub(i))
            if "PBS_Metallic" in a["typePattern"]:
                return {"matches": [{"id": "skin", "type": "PBS_Metallic"}]}
            kinds = {"^CallInput$": ["flick", "lid"] if lighter else ["start", "stop"], "^ValueField<bool>$": ["burns"], "Emitter$": ["breathes"]}
            return {"matches": [{"id": x} for x in kinds.get(a["typePattern"], [])]}
        if tool == "get_component":
            return {"members": {"Target": {"target": {"$ref": f"op {i}"}}, "AlbedoColor": {"value": {"baseColor": {"r": 1, "g": 1, "b": 1, "a": 1}}}, "Value": {"value": self.burns}}}
        if tool == "raycast":
            return {"hits": [{"point": xyz(0, y, 0), "normal": xyz(0, n, 0), "path": path} for y, n, path in ((1, 1, "Root/Paw"), (.5, 0, "Root/Wall"), (.02, 1, "Root/Rug"), (0, 1, "Root/Ground"))]}
        if tool == "fire":
            if i == "op lid":
                self.lid = not self.lid
                self.flame = self.flame and self.lid
            elif i == "op flick":
                self.flicks -= 1
                self.flame = self.lid and self.flicks <= 0
            elif i == "op start":
                self.burns = True
        if tool == "get_slot":
            return {**self.slots[i], "active": self.flame}
        if tool == "update_slot":
            s = self.slots[i]
            s.update({k: a[k] for k in ("position", "rotation", "scale", "tag") if k in a}, parent=a.get("parentId", s["parent"]))
            at = {self.slots[k]["name"]: self.world(k)["position"] for k in self.slots}
            if self.flame and "fire" in at and "flame" in at and math.dist(at["fire"].values(), at["flame"].values()) < .02:
                self.burns = True
                self.lit = True
        if tool == "destroy":
            for k in self.sub(i):
                del self.slots[k]
        if tool == "user_hold":
            self.held[a["side"]] = not a.get("stop")
        return {}


class Body:
    def __init__(self, w):
        self.id = w.add("Body", None)
        self.slots = {n: w.add(n, self.id, p) for n, p in (("Head", (0, 1.5, 0)), ("Left wrist", (-.3, 1, .3)), ("Right wrist", (.3, 1, .3)))}


now = [0.]
class Clock:  # no test waits for a cigarette to burn down
    sleep = staticmethod(lambda s: (now.__setitem__(0, now[0] + s), time.sleep(.0002)))
    monotonic = staticmethod(lambda: now[0])
smoke.time = Clock

def run(flicks, **more):
    w = World(flicks)
    b = Body(w)
    was = set(w.slots)
    said = []
    s = smoke.Smoke(w, home, b, lambda: b.id, said.append, **more)
    assert s.light("right") and not s.light("right"), "one at a time"
    s.was = was
    return w, b, s, was, said

def ended(s):
    end = time.time() + 20
    while s.busy and time.time() < end:
        time.sleep(.01)
    assert not s.busy
    while s.w.slots.keys() - s.was and time.time() < end:  # the stub has still to fall and to fade
        time.sleep(.01)

w, b, s, was, said = run(3)
ended(s)
assert w.lit and not w.flame, "the flame has lit it, and the lid is shut again"
assert set(w.slots) == was and not any(w.held.values()), "nothing is left, and the paws hang"
moves = [a["parentId"] for t, a in w.log if t == "update_slot" and "parentId" in a]
assert moves.count(b.slots["Head"]) > 5 and b.slots["Left wrist"] in moves, "he draws at it again and again"
assert sum(t == "update_component" and a["id"] == "breathes" and a["members"]["Enabled"] for t, a in w.log) > 5
assert now[0] > smoke.LASTS and len(said) <= 1

w, b, s, was, said = run(10 ** 6)  # a lighter without fuel: then it is the program that lights it
ended(s)
assert w.burns and set(w.slots) == was

w, b, s, was, said = run(1, free=lambda side: side == "right")  # a sword in the other paw
ended(s)
assert w.burns and "left" not in w.held and set(w.slots) == was

shades = [a["members"]["AlbedoColor"][3] for t, a in w.log if t == "update_component" and "AlbedoColor" in a["members"]]
assert len(shades) > 10 and shades == sorted(shades, reverse=True) and shades[-1] < .1, "the stub fades evenly"
lay = [a for t, a in w.log if t == "update_slot" and a.get("parentId", 0) is None or t == "update_slot" and a.get("parentId") == "Root"]
assert len(lay) > 10 and abs(lay[-1]["position"]["y"] - .02 - smoke.THIN * 2.5) < 1e-6, "it lies on what is highest there"

for neat in (False, True):  # put out in the middle; and when he leaves, nothing flies
    w, b, s, was, said = run(1)
    while not any(t == "update_component" and a["id"] == "breathes" for t, a in w.log):
        time.sleep(.001)
    assert s.away(30, neat) and not s.busy and not s.away() and s.sides == ()
    ended(s)
    assert set(w.slots) == was and any(a.get("parentId") == "Root" for t, a in w.log if t == "update_slot") != neat

# a stub with weight: whoever takes it and throws it at him, hits him; whoever throws it elsewhere, does not
import threading, types
for to, hits in (((.1, 1.2, .1), 1), ((3, 1.2, 0), 0)):
    w = World(1)
    b = Body(w)
    fast, said = [], []
    thing = types.SimpleNamespace(twin=7, held=None, carried=None, p=xyz(1, 0, 1), v=xyz(-4, 0, 0))
    things = types.SimpleNamespace(things={7: thing}, gate=threading.RLock(), newton=types.SimpleNamespace(speed=lambda *a: fast.append(a)))
    (home / "smoke/smoke.json").write_text(json.dumps({**X, "hit": ["Эй!"]}))
    s = smoke.Smoke(w, home, b, lambda: b.id, said.append, things=lambda: things)
    left = w.add("picture", None)
    job = threading.Thread(target=s.watch, args=({"ids": [left]}, thing))
    job.start()
    time.sleep(.05)
    thing.held, thing.p = "hand", xyz(0, 1.2, 0)  # somebody has it, quite near him: that is no hit
    time.sleep(.05)
    assert not said
    thing.held, thing.p = None, xyz(*to)
    time.sleep(.02)
    things.things.clear()
    job.join(5)
    assert len(said) == hits == len(fast) and (s.struck > 0) == bool(hits) and left not in w.slots, (to, said)
print("ok")
