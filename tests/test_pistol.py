"""Checks her pistol without Resonite: which words mean it, the shape, where it points, and, with the real Newton if it is built, whole rows of tins, the magazine, and the tin that must not fall."""
import standin
import math, pathlib, random, sys, threading, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import care, physics as F, pistol as G, pistol_model as M, pitch as P
from turntable import times, turned

V = F.xyz; Q = {**V(0, 0, 0), "w": 1}
for t, k in {"постреляй по банкам": "cans", "Камень, стрельни в банку!": "cans", "сбей банки из пистолета": "cans", "расстреляй пирамиду": "pyramid", "пальни по домино": "dominoes", "пиу пиу!": "cans", "стреляй!": "cans", "постреляй из пистолета": "cans", "shoot the cans": "cans", "shoot at the pyramid": "pyramid",
             "жонглируй банкой": "juggle", "подстрели банку на лету": "juggle", "не дай банке упасть, стреляй": "juggle", "juggle a can with your gun": "juggle", "стрельни в небо": "sky", "выстрели в воздух": "sky", "shoot into the air": "sky", "стрельни в меня": "person", "shoot at me": "person",
             "достань пистолет": "take", "возьми ствол": "take", "покажи пистолетик": "take", "take out your gun": "take", "убери пистолет": "away", "спрячь пушку": "away", "put away your gun": "away",
             "застрели меня": None, "застрелись": None, "не стреляй": None, "как стрелять из пистолета?": None, "сбей банки": None, "поставь банки": None, "возьми меч": None, "я хочу застрелиться из пистолета": None, "shoot a photo": None, "он стрелял в людей": None, "привет": None, "": None, "у меня есть пистолет": None, "в школе стреляли": None}.items():
    assert G.asked(t) == k, (t, G.asked(t))
    assert not (k and F.wanted(t)), t

# the shape: real triangles, all normals outwards, a pistol's size, and the muzzle in front
for name, (shape, material, part) in M.shapes().items():
    p, n, f = shape.arrays(); assert len(p) == len(n) and f.max() < len(p) and abs(p).max() < .25 and shape.bytes()[:6] == b"\x05MeshX", name
assert all(set(G.SAYS[l]) == set(G.SAYS["ru"]) and set(G.TOLD[l]) == set(G.TOLD["ru"]) for l in G.SAYS)
for d in (V(0, 0, 1), V(1, 0, 0), V(.48, .6, .64), V(0, -.6, -.8)):
    assert math.dist(turned(G.facing(d), V(0, 0, 1)).values(), d.values()) < 1e-9 and turned(G.facing(d), V(0, 1, 0))["y"] >= 0
assert turned(G.tip(30), V(0, 0, 1))["y"] > .49  # the muzzle goes up with the kick


class World:
    """A floor at height 1; a user with two wrists. Paws turn the wrist, so that the pistol has something to make good for."""
    def __init__(self):
        self.s = {"Root": [None, "Root", V(0, 0, 0), Q], "user": ["Root", "User Soul (1)", V(0, 1, -.8), Q], "wrist": ["user", "Right wrist", V(.25, .9, .3), {"x": .1, "y": .2, "z": -.1, "w": math.sqrt(.94)}], "finger": ["wrist", "Finger", V(0, -.1, 0), Q], "left": ["user", "Left wrist", V(-.25, .9, .3), Q]}
        self.n, self.log, self.ids, self.lock = 0, [], {}, threading.RLock()
    def at(self, i):
        up, _, p, q = self.s[i]
        if not up: return p, q
        o, t = self.at(up); p = turned(t, p); return {k: o[k] + p[k] for k in "xyz"}, times(t, q)
    def call(self, tool, **a):
        if tool == "run_batch": return {"results": [{"result": self.one(o["tool"], **o["args"])} for o in a["ops"]]}
        r = self.one(tool, **a)
        if r is None: raise KeyError(tool)
        return r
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
                    for c in s.get("components", ()): self.n += 1; ids[c["id"]] = f"ID{self.n}"; self.ids[f"ID{self.n}"] = c["id"]
                return {"ids": ids}
            if tool == "user_hold": self.log.append(("hold", a["side"], "stop" if a.get("stop") else "at")); return {}
            if tool == "user_walk":
                if "points" in a: self.s["user"][2] = {**a["points"][-1]}
                return {"state": "there"}
            if tool == "call_method": self.log.append(self.ids[a["target"]]); return {}
            if tool == "set_member": self.log.append((self.ids[a["id"]], a["value"])); return {}
            if tool == "edit_list": return {}
            if a["id"] not in self.s: return None
            s = self.s[a["id"]]
            if tool == "destroy":
                gone = {a["id"]}
                while more := {i for i, x in self.s.items() if x[0] in gone} - gone: gone |= more
                for i in gone: del self.s[i]
                return {}
            kids = [{"id": i, "parent": x[0], "name": x[1], "children": [{"id": k, "children": 0} for k, y in self.s.items() if y[0] == i]} for i, x in self.s.items() if x[0] == a["id"]] if a.get("depth", 1) else []
            if tool == "ls": return {"children": kids}
            if tool == "get_slot": return {"id": a["id"], "parent": s[0], "name": s[1], "active": True, "children": kids}
            if tool == "get_slot_transform": p, q = self.at(a["id"]); return {"global": {"position": p, "rotation": q, "scale": V(1, 1, 1)}}
            if tool == "update_slot": s[0] = a.get("parentId", s[0]); s[2] = a.get("position", s[2]); s[3] = a.get("rotation", s[3]); return {}
            raise AssertionError(tool)


if not F.library().exists():
    print("ok, but no Newton here: nothing was shot at"); raise SystemExit
lib = F.library(); F.make = lambda: lib
w, said, head = World(), [], lambda: V(0, 2.6, -1)
def face(here, there, base=None, still=0): a = math.atan2(there["x"] - here["x"], there["z"] - here["z"]) / 2; w.s["user"][3] = {**V(0, math.sin(a), 0), "w": math.cos(a)}
body = types.SimpleNamespace(user=True, slots={"Right wrist": "wrist", "Left wrist": "left"}, face=face, look_along=lambda *a: None, walk=lambda on: None)
say = lambda k, n=0: said.append((k, n))
things = F.Physics(w, "Soul"); things.set("cans", V(0, 2.6, 0), 0); time.sleep(.5)
gun = G.Pistol(w, things, body, lambda: "user", random.Random(5))
# the barrel really points there, however the wrist is turned
assert gun.draw("right") and gun.there(); goal = V(.7, 2.1, 3); gun.point(goal)
for i in ("muzzle",):
    p, q = w.at(gun.ids[i]); way = turned(q, V(0, 0, 1)); far = math.dist(p.values(), goal.values()); assert math.dist([p[k] + way[k] * far for k in "xyz"], goal.values()) < 1e-3 and math.dist(p.values(), gun.line[0].values()) < 1e-3
# a person gets a flag and no bullet
t0 = {t.slot: dict(t.p) for t in things.things.values()}; sleep, G.time = time.sleep, types.SimpleNamespace(sleep=lambda s: time.sleep(min(s, .3)), monotonic=time.monotonic); gun.act("person", "right", head); assert ("text0", "БАХ!") in w.log and not any(x.startswith("p_shot") for x in w.log if isinstance(x, str)) and all(math.dist(t.p.values(), t0[t.slot].values()) < .05 for t in things.things.values())
# all ten tins, with a new magazine in between; casings and the magazine are things, and no targets
w.log.clear(); n = gun.act("cans", "right", head, say=say); shots = sum(str(x).startswith("p_shot") for x in w.log); assert n >= 8 and shots >= 4, (n, shots)
assert said[-1] == (("all", n) if n == 10 else ("hit", n)) and (n < 10 or "p_eagle" in w.log) and (shots <= 7 or "p_out" in w.log and "p_in" in w.log), (said, w.log)
assert sum(t.stuff == "brass" for t in things.things.values()) == min(shots, G.CASES) and len(gun.targets("cans")) == 10
# a tin that is not to fall
things.clear(); things.set("cans", V(0, 2.6, 0), 0); time.sleep(.5); high = []; on = [1]
def watch():
    while on: high.append(max(t.p["y"] for t in things.things.values() if t.stuff == "tin")); time.sleep(.02)
threading.Thread(target=watch, daemon=True).start(); n = gun.act("juggle", "right", head, say=say); on.clear(); assert n >= 5 and said[-1][0] in ("juggle", "dropped") and max(high) > 2.8, (n, said, max(high))
# into the sky, and «Стоп», and away with it
w.log.clear(); gun.act("sky", "right", head); assert sum(str(x).startswith("p_shot") for x in w.log) == 3
w.log.clear(); gun.act("cans", "right", head, stop=lambda: True, say=say); assert not any(str(x).startswith("p_shot") for x in w.log)
i = gun.ids["gun"]; assert gun.act("away", "right", head) and i not in w.s and not gun.away()
# after a respawn all slots are new: it is built again
gun.draw("right"); w.one("destroy", id=gun.ids["gun"]); assert not gun.there() and gun.draw("left") and w.s[gun.ids["gun"]][0] == "left"; gun.away(); things.close()
print(f"ok, with the real Newton: {shots} shots, {n} times in the air")
