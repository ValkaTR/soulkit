"""Checks her own throws without Resonite: which words mean one, how the ball flies, and the whole way: walk, take, step back, swing, let go. With the real Newton, if it is built, the tins really fall."""
import standin
import math, pathlib, random, sys, threading, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import physics as F, pitch as P

V = F.xyz
Q = {**V(0, 0, 0), "w": 1}
for t, k in {"сбей банки": "cans", "Камень, сбей банки!": "cans", "кинь мяч в банки": "cans", "попади в банку": "cans", "разнеси пирамиду": "pyramid", "брось шар в пирамиду": "pyramid", "урони домино": "dominoes", "кинь мне мяч": "me", "брось мячик, я поймаю": "me",
             "knock down the cans": "cans", "smash the pyramid": "pyramid", "throw me the ball": "me", "hit the cans": "cans",
             "поставь банки": None, "дай мяч": None, "не сбивай банки": None, "как сбить банки?": None, "кинь мне ссылку": None, "брось эту затею": None, "убери банки": None, "why break the cans": None, "": None, "бросай курить": None}.items():
    assert P.asked(t) == k, (t, P.asked(t))
    assert not (k and F.wanted(t)), t  # one of both, never both

for p, q, fast, g in ((V(0, 1.4, 0), V(1, .9, 3), 9.5, 9.81), (V(0, 1, 0), V(0, 2.5, 6), 5, 1.62), (V(0, 1, 0), V(3, 1, 0), 9, 0)):
    v = P.flight(p, q, fast, g); T = math.hypot(q["x"], q["z"]) / fast
    assert all(abs(p[k] + v[k] * T - (g * T * T / 2 if k == "y" else 0) - q[k]) < 1e-9 for k in "xyz")


class World:
    """A floor at height 1; a user with a body whose paw hangs at its side."""
    def __init__(self):
        self.s = {"Root": [None, "Root", V(0, 0, 0)], "user": ["Root", "User Soul (1)", V(0, 1, .5)], "wrist": ["user", "Right wrist", V(.25, .7, .2)], "finger": ["wrist", "Finger", V(0, -.1, 0)]}
        self.n, self.log, self.lock = 0, [], threading.RLock()
    def at(self, i):
        up, _, p = self.s[i][:3]; o = self.at(up) if up else V(0, 0, 0)
        return {k: o[k] + p[k] for k in "xyz"}
    def call(self, tool, **a):
        if tool == "run_batch": return {"results": [{"result": self.one(o["tool"], **o["args"])} for o in a["ops"]]}
        return self.one(tool, **a)
    def one(self, tool, **a):
        with self.lock:
            if tool == "import_file": return {"url": "x"}
            if tool == "users": return {"users": []}
            if tool == "find_components": return {"matches": []}
            if tool == "raycast":
                o, d = a["origin"], a["direction"]
                return {"hits": [{"point": V(o["x"], 1, o["z"]), "normal": V(0, 1, 0), "path": "Root/Floor", "distance": o["y"] - 1}] if d["y"] < -.9 and o["y"] > 1 else []}
            if tool == "bulk_build":
                ids = {}
                for s in a["spec"]["slots"]:
                    self.n += 1; ids[s["id"]] = i = f"ID{self.n}"; up = s.get("parent", "Root"); self.s[i] = [ids[up[1:]] if up[0] == "@" else up, s["name"], s.get("position", V(0, 0, 0)), s.get("rotation", Q)]
                    for c in s.get("components", ()): self.n += 1; ids[c["id"]] = f"ID{self.n}"
                return {"ids": ids}
            if tool == "user_hold": self.log.append("rest" if a.get("stop") else next(n for n in ("DOWN", "CARRY", "BACK", "FORTH") if getattr(P, n)["at"] == a["at"])); self.s["wrist"][2] = V(.2, 1.6 + a["at"]["up"], a["at"]["ahead"]) if "at" in a else V(.25, .7, .2); return {}
            if tool == "user_walk":
                if "points" in a: self.log.append("walk"); self.s["user"][2] = dict(a["points"][-1])
                return {"state": "there"}
            if tool in ("edit_list", "set_member", "call_method"): return {}
            if a["id"] not in self.s: return None
            s = self.s[a["id"]]
            if tool == "destroy":
                for i in [i for i in self.s if i == a["id"] or self.s[i][0] == a["id"]]: del self.s[i]
                return {}
            kids = [{"id": i, "parent": x[0], "name": x[1], "position": x[2], "rotation": x[3] if len(x) > 3 else Q, "children": [{"id": k} for k, y in self.s.items() if y[0] == i]} for i, x in self.s.items() if x[0] == a["id"]]
            if tool == "ls": return {"children": kids}
            if tool == "get_slot": return {"id": a["id"], "parent": s[0], "name": s[1], "position": s[2], "children": kids if a["depth"] else []}
            if tool == "get_slot_transform": return {"global": {"position": self.at(a["id"]), "rotation": s[3] if len(s) > 3 else Q, "scale": V(1, 1, 1)}}
            if tool == "update_slot": s[0] = a.get("parentId", s[0]); s[2] = a.get("position", s[2]); s[3:] = [a.get("rotation", s[3] if len(s) > 3 else Q)]; return {}
            raise AssertionError(tool)


if not F.library().exists():
    print("ok, but no Newton here: nothing was thrown"); raise SystemExit
lib = F.library(); F.make = lambda: lib
w, said, looked = World(), [], []
body = types.SimpleNamespace(user=True, slots={"Right wrist": "wrist"}, face=lambda here, there, base=None, still=0: looked.append(there), look_along=lambda *a: None, walk=lambda on: None)
things = F.Physics(w, "Soul"); things.set("cans", V(0, 2.6, 0), 0)
time.sleep(.6)
arm = P.Pitch(w, things, body, lambda: "user", random.Random(3)); tins = arm.targets("cans"); assert len(tins) == 10
n = arm.throw("cans", "right", lambda: V(0, 2.6, 0), say=lambda k, n=0: said.append((k, n)))
assert n and n >= 3 and said[-1][0] in ("hit", "all") and said[-1][1] == n, (n, said)
assert [x for x in w.log if x != "walk"] == ["DOWN", "CARRY", "BACK", "FORTH", "rest", "rest"] and w.log.index("walk") < w.log.index("DOWN") and "walk" in w.log[w.log.index("CARRY"):w.log.index("BACK")], w.log
assert not any(t.carried or t.held for t in things.things.values()) and all(w.s[t.slot][0] == t.frame and w.s[t.frame][0] == things.root for t in things.things.values())
# what lies on the floor is no target while a tin still stands, and nobody boasts of it
stands = next((t for t in tins if t.p["y"] > 1.5), None)
if not stands: things.clear(); things.set("cans", V(0, 2.6, 0), 0); time.sleep(.5); tins = arm.targets("cans"); stands = tins[-1]
with things.gate:
    for k, t in enumerate(x for x in tins if x is not stands): things.newton.move(t.twin, V(2 + .3 * k, 1.1, -3), Q); things.newton.speed(t.twin, V(0, 0, 0))
time.sleep(.4); assert arm.aims("cans") == [stands], [t.p for t in arm.aims("cans")]
was, said[:] = dict(stands.p), []; n = arm.throw("cans", "right", lambda: V(0, 2.6, 0), say=lambda k, n=0: said.append((k, n)))
assert said[-1][0] == ("all" if math.dist(stands.p.values(), was.values()) > P.MOVED else "miss") and n in (0, 1), (said, was, stands.p)
w.log.clear()
# to a person: softly, and it comes to them
w.log.clear(); face = V(0, 2.6, -2); got = []
def watch():
    while not got:
        for t in list(things.things.values()):
            if t.shape == "ball" and not t.carried and math.dist(t.p.values(), (0, 2.25, -2)) < .35: got.append(t)
        time.sleep(.004)
th = threading.Thread(target=watch, daemon=True); th.start()
assert arm.throw("me", "right", lambda: face, say=lambda k, n=0: said.append((k, n))) == 0 and said[-1] == ("catch", 0); th.join(2); assert got
# «Стоп» with the ball in the paw: it is put down, and nothing flies
w.log.clear(); assert arm.throw("cans", "right", lambda: face, stop=lambda: "CARRY" in w.log) is None and "FORTH" not in w.log and not any(t.carried for t in things.things.values())
# no ball anywhere
for t in list(things.things.values()):
    if t.shape == "ball": w.one("destroy", id=t.slot)
time.sleep(.4); assert arm.throw("cans", "right", lambda: face, say=lambda k, n=0: said.append((k, n))) is None and said[-1][0] == "no"; things.close()
print("ok, with the real Newton:", n, "tins down")
