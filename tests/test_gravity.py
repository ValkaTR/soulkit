"""Checks the fall of her body without Resonite: a small world with a floor, a wall, a hand and an abyss."""
import standin
import math, pathlib, sys, tempfile, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import gravity as G

V = G.xyz


class World:
    """A floor at height 1 for x < 20, a wall at x = 6 up to height 4, nothing beyond."""
    def __init__(self, at): self.p, self.q, self.parent, self.path, self.during = at, {**V(0, 0, 0), "w": 1}, "Root", [], lambda: None
    def call(self, tool, **a):
        if tool == "run_batch": return {"results": [{"result": self.call(o["tool"], **o["args"])} for o in a["ops"]]}
        if tool == "get_slot":
            return {"me": {"parent": self.parent, "name": "Soul"}, "Root": {"parent": None, "name": "Root"}, "hand": {"parent": "user", "name": "Holder"}, "user": {"parent": "Root", "name": "User Kot (1)"}, "box": {"parent": "Root", "name": "Box", "components": [{"type": "Grabbable"}]}, "part": {"parent": "Root", "name": "Part"}}[a["id"]]
        if tool == "get_slot_transform": return {"global": {"position": dict(self.p), "rotation": dict(self.q), "scale": V(1, 1, 1)}}
        if tool == "update_slot": self.p, self.q = dict(a["position"]), dict(a["rotation"]); self.path.append((time.monotonic(), self.p)); self.during(); return {}
        if tool == "raycast":
            o, d, far = a["origin"], a["direction"], a["maxDistance"]
            hit = lambda y, n, path, x=None: {"point": V(o["x"] if x is None else x, y, o["z"]), "normal": n, "path": path}
            if d["y"] < 0: return {"hits": [hit(o["y"], V(0, 1, 0), p) for p in ("Root/Soul/Body/Paw", "Root/Users/User Kot (1)/Head", "Root/Soul: answer")] + ([hit(1, V(0, 1, 0), "Root/Floor")] if o["x"] < 20 and o["y"] >= 1 and o["y"] - far <= 1 else [])}
            if d["y"] > 0: return {"hits": []}
            return {"hits": [hit(o["y"], V(-1, 0, 0), "Root/Wall", 6)] if d["x"] > 0 and o["y"] < 4 and o["x"] <= 6 <= o["x"] + far * d["x"] else []}
home = pathlib.Path(tempfile.mkdtemp())
def new(*at, kind="earth"):
    global w, g, cries, legs
    w, cries, legs = World(V(*at)), [], []; (home / "gravity.json").unlink(missing_ok=True)
    g = G.Gravity(w, "me", "Soul", home, None, lambda: False, legs.append, lambda: cries.append(1)); g.kind = kind
near = lambda a, b, by=.02: abs(a - b) < by

# she hangs in the air and nobody holds her: only when she has been still for a look she falls, as fast as Newton says
new(0, 6, 0); g.step(); assert not w.path; begin = time.monotonic(); g.step(); first = next(t for t, p in w.path if near(p["y"], 1, 1e-9)) - begin
assert near(first, math.sqrt(2 * 5 / 9.81), .12) and w.p == V(0, 1, 0) and g.stood == w.p and near(g.fell["metres"], 5) and not g.fell["thrown"] and cries == [1] and legs == [True, False]
assert max(p["y"] for t, p in w.path if t > begin + first) > 1.2  # she bounces
n = len(w.path); g.step(); g.step(); g.step(); assert len(w.path) == n  # and stands
new(0, 1.11, 0); w.q = {**V(.1, .3, 0), "w": .95}; g.step(); g.step(); assert w.p["y"] == 1 and g.fell is None and not cries and not legs and w.q["x"] == 0  # eleven centimetres: nothing to speak of
# on the Moon it takes 2.5 times as long, and without gravity she hangs
new(0, 3, 0, kind="moon"); g.step(); begin = time.monotonic(); g.step(); assert near(next(t for t, p in w.path if near(p["y"], 1, 1e-9)) - begin, math.sqrt(4 / 1.62), .15)
new(0, 3, 0, kind="none"); g.step(); g.step(); assert not w.path

# in a hand, in a box: she stays. Let go at rest she falls at once; the part of a world is no thing
def carried(vx, vy):
    w.parent = "hand"
    for _ in range(12): g.step(); w.p = {**w.p, "x": w.p["x"] + vx * .01, "y": w.p["y"] + vy * .01}; time.sleep(.01)
    w.parent = "Root"
new(0, 3, 0); w.parent = "box"; g.step(); g.step(); assert not w.path
new(0, 3, 0); w.parent = "part"; g.step(); g.step(); assert w.p["y"] == 1
new(0, 2, 0); carried(0, 0); g.step(); assert w.p == V(0, 1, 0) and not g.fell["thrown"]
# thrown: an arc; the wall throws her back
new(0, 2, 0); g.way = [(0, V(0, 2, 0)), (.1, V(-.3, 2.3, 0))]; g.step(); top = max(p["y"] for _, p in w.path)
assert g.fell["thrown"] and near(top, 2 + 9 / 2 / 9.81, .08) and w.p["x"] < -2 and w.p["y"] == 1
new(4, 2, 0); g.way = [(0, V(3, 2, 0)), (.1, V(3.5, 2, 0))]; g.step(); assert max(p["x"] for _, p in w.path) < 6 and w.p["x"] < 5.8 and w.p["y"] == 1
assert math.hypot(*G.Gravity.thrown([(0, V(0, 0, 0)), (.1, V(9, 0, 0))]).values()) <= G.FASTEST + 1e-9 and not any(G.Gravity.thrown([(0, V(0, 0, 0)), (.1, V(.03, 0, 0))]).values())
# caught in flight; and moved by something else
new(0, 6, 0); g.step(); w.during = lambda: len(w.path) == 9 and setattr(w, "parent", "hand"); g.step(); assert len(w.path) == 9 and w.p["y"] > 1 and legs[-1] is False
new(0, 6, 0); g.step(); w.during = lambda: len(w.path) == 30 and setattr(w, "p", V(9, 9, 9)); g.step(); assert len(w.path) == 30 and w.p == V(9, 9, 9)
# over the edge of the world: back to where she stood; where no ground is, she does not begin to fall
new(0, 1, 0); g.step(); g.step(); assert g.stood == V(0, 1, 0); w.p = V(25, 3, 0); g.was = None; g.step(); g.step(); assert not w.path
G.LOST = 3; g.way = [(0, V(25, 3, 0)), (.1, V(25.3, 3, 0))]; g.step(); assert w.p == V(0, 1, 0) and g.fell["lost"]
# somebody else moves her just now
new(0, 6, 0); lock = threading.Lock(); g.lock = lock; lock.acquire(); g.step(); g.step(); assert not w.path; lock.release(); g.busy = lambda: True; g.step(); g.step(); assert not w.path

# the words
for t, k in {"включи гравитацию": "earth", "Душа, выключи гравитацию": "none", "отключи притяжение пожалуйста": "none", "сделай лунную гравитацию": "moon", "лунная гравитация": "moon", "давай марсианскую гравитацию": "mars", "поставь гравитацию как на Юпитере": "jupiter", "включи невесомость": "none", "выключи невесомость": "earth",
             "верни обычную гравитацию": "earth", "turn off gravity": "none", "turn gravity on": "earth", "set the gravity of the moon": "moon", "zero gravity": "none"}.items(): assert G.wanted(t) == k, (t, G.wanted(t))
for t in ("что такое гравитация?", "как включить гравитацию?", "гравитация это здорово", "включи музыку", "не надо выключать гравитацию", ""): assert G.wanted(t) is None, t
new(0, 1, 0); assert "хост" in g.told("выключи гравитацию", False, "ru") and g.kind == "earth"; assert "1,62" in g.told("лунная гравитация", True, "ru") and G.Gravity(w, "me", "Soul", home).kind == "moon" and g.told("привет", True, "ru") == ""
for lang, word in (("ru", "2,5 м"), ("en", "2.5 m")): g.fell = {"at": time.time(), "metres": 2.5, "thrown": True, "lost": False}; assert word in g.told("привет", False, lang) and g.fell is None
assert "Moon" in g.told("did you fall?", False, "en") and set(G.NAMES["ru"]) == set(G.NAMES["en"]) == set(G.WHERE)
print("ok: gravity")
