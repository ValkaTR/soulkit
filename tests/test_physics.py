"""Checks the things with weight without Resonite: which words ask for them, what the sets look like, and, with a plain engine in place of Newton, how hands, throws and the ground are followed.
If the real library is built on this computer, or SOULKIT_NEWTON names it, the tins are really shot at."""
import standin
import math, pathlib, sys, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import physics as P

V = P.xyz
Q = {**V(0, 0, 0), "w": 1}
for t, k in {"Душа, поставь банки!": "cans", "дай мне пару баночек": "cans", "построй пирамиду": "pyramid", "сделай пирамиду из ящиков": "pyramid", "расставь домино": "dominoes", "дай мяч": "balls", "Заспавни банки.": "cans", "Привет, мне нужны банки.": "cans", "можно мне домино?": "dominoes", "spawn some cans": "cans", "I need a ball": "balls", "мне не нужны банки": None, "телепортируйся на спавн к ящикам": None, "принеси мячики": "balls", "убери банки": "away", "убери пирамиду, пожалуйста": "away",
             "put up some cans": "cans", "build a pyramid": "pyramid", "set up dominoes": "dominoes", "give me a ball": "balls", "clear the boxes": "away", "убери физику": "away",
             "как построить пирамиду?": None, "не надо банки": None, "я люблю банки": None, "расскажи про пирамиду Хеопса": None, "сделай пирамиду Маслоу": None, "поставь музыку": None, "убери панель": None, "открой банку пива": None, "в банке дали кредит": None, "": None, "why are there cans": None, "дай " + "мяч " * 40: None}.items():
    assert P.wanted(t) == k, (t, P.wanted(t))

assert P.named("банки где?") and not P.named("не надо банки") and not P.named("привет"), "then she is told that nothing was done"
for t, k in {"выключи физику": "stop", "останови физику!": "stop", "запаузи физику": "stop", "поставь физику на паузу": "stop", "харэ физику, братан": "stop", "Слышь, тормозни физику": "stop", "стопэ физика": "stop", "вырубай физику нахрен": "stop", "физику глуши, э": "stop", "заморозь банки": "stop", "stop the physics": "stop", "turn the physics off": "stop", "pause physics": "stop",
             "включи физику": "go", "сними физику с паузы": "go", "вруби физику обратно": "go", "погнали, физика!": "go", "заводи физику": "go", "разморозь банки": "go", "turn on the physics": "go", "resume physics": "go",
             "убери физику": None, "хватит учить физику": None, "продолжай урок по физике": None, "не останавливай физику": None, "почему физика остановилась?": None, "как выключить физику": None, "выключи музыку": None, "стоп": None, "я люблю физику": None, "поставь банки": None, "сбей банки": None, "": None}.items():
    assert P.brake(t) == k, (t, P.brake(t))

# the sets: nothing stands inside of something else, and nothing hangs in the air
def half(t): return {"box": lambda s: [x / 2 for x in s], "tin": lambda s: [s[0], s[1] / 2, s[0]], "ball": lambda s: [s[0]] * 3}[t[0]](t[1])
for kind, n in {"cans": 14, "pyramid": 31, "dominoes": 26, "balls": 3}.items():
    things = P.plan(kind); assert len(things) == n <= P.MOST and set(t[3] for t in things) <= set(P.STUFF)
    for i, a in enumerate(things):
        low = a[4][1] - half(a)[1]
        assert abs(low) < .005 or any(abs(b[4][1] + half(b)[1] - low) < .005 and math.hypot(a[4][0] - b[4][0], a[4][2] - b[4][2]) < .5 for b in things), (kind, a)
        for b in things[i + 1:]:
            if kind != "dominoes": assert any(abs(a[4][k] - b[4][k]) > half(a)[k] + half(b)[k] - .006 for k in range(3)), (kind, a, b)
d = P.plan("dominoes"); gaps = [math.dist(a[4], b[4]) for a, b in zip(d, d[1:])]; assert max(gaps) - min(gaps) < .012 and max(gaps) < .2
assert P.Physics.thrown([(0, V(0, 0, 0)), (.1, V(0, .2, .5))]) == V(0, 2, 5) and abs(P.Physics.thrown([(0, V(0, 0, 0)), (.1, V(9, 0, 0))])["x"] - P.FASTEST) < 1e-9


# what a bullet meets: really the box, the tin, the ball, however they are turned, and not the air beside them
def body(shape, size, p=V(0, 0, 5), q=Q): t = P.Thing("s", "f", 1, "wood", shape, size, p); t.q = q; return t
ahead, diag = V(0, 0, 1), {**V(0, math.sin(math.pi / 8), 0), "w": math.cos(math.pi / 8)}
for t, o, far in ((body("box", (1, 1, 1)), V(0, 0, 0), 4.5), (body("box", (1, 1, 1)), V(.6, 0, 0), None), (body("box", (1, 1, 1), q=diag), V(.6, 0, 0), 4.9), (body("box", (1.1, .75, .5)), V(0, .45, 0), None), (body("tin", (.06, .17)), V(0, .08, 0), 4.94), (body("tin", (.06, .17)), V(.08, 0, 0), None),
                  (body("ball", (.1,)), V(0, .09, 0), 4.96), (body("ball", (.1,)), V(0, .12, 0), None), (body("ball", (.1,)), V(0, 0, 9), None), (body("box", (1, 1, 1)), V(0, 0, 9), None)):
    d = P.meets(t, o, ahead); assert (d is None) == (far is None) and (d is None or abs(d - far) < .05), (t.shape, o, d)

# a casing is thinner than its way between two pictures: it does not fall through the floor, and what is thick, or above it, is left alone
ph, done = P.Physics(None, "Soul"), []
ph.newton = type("N", (), {"move": lambda s, *a: done.append(a), "speed": lambda s, *a: done.append(a)})()
n = round(P.TILE / P.CELL) + 1; ph.tiles[0, 0] = [1, 0, 0, [1 + .1 * i * P.CELL for k in range(n) for i in range(n)]]  # it rises by a tenth along x
assert abs(ph.under(V(2.1, 0, 3.3)) - 1.21) < 1e-9 and ph.under(V(-1, 0, 0)) is None
for shape, size, was, now, caught in (("tin", (.009, .03), 1.3, 1.1, True), ("tin", (.009, .03), 1.3, 1.25, False), ("tin", (.009, .03), 1.0, .9, False), ("tin", (.06, .17), 1.3, 1.1, False), ("tin", (.009, .03), 1.1, 1.15, False)):
    t_ = body(shape, size, V(2, now, 2)); t_.v = V(1, -5, 0); done.clear()
    assert ph.caught(t_, V(2, was, 2)) == caught == bool(done), (size, was, now)
    if caught: assert 1.2 < t_.p["y"] < 1.23 and done[1][1]["y"] > 0
ph.newton = None

# what goes when: nothing that stands, is held, moves, or hangs on a balloon
import fading as D
def lot(kind, down=(), calm=0, **more):
    g = []
    for i, (shape, size, mass, stuff, at, _) in enumerate(P.plan(kind)):
        t = P.Thing("s", "f", i, stuff, shape, size, V(*at), mass); t.p = {**t.p, "x": t.p["x"] + (1 if i in down else 0)}; t.calm = calm; vars(t).update(more); g.append(t)
    return g
tins, far = range(1, 11), [V(50, 0, 0)]
assert D.due([lot("cans")], [], far, 800) == [], "what stands, stays"
g = lot("cans", (1, 2)); assert D.due([g], [], far, 40) == [] and D.due([g], [], far, 50) == [g[1], g[2]]
assert D.due([g], [], [V(1, 1, 0)], 50) == [] and D.due([g], [], [V(1, 1, 0)], 95) == [g[1], g[2]], "at somebody's feet it lies longer"
g = lot("cans", tins); assert D.due([g], [], far, 20) == [] and D.due([g], [], far, 30) == g, "nothing stands any more: all of it goes, with crate and balls"
g[3].calm = 20; assert D.due([g], [], far, 30) == []; g[3].calm = 0; g[12].held = "hand"; assert D.due([g], [], far, 800) == []; g[12].held = None; g[3].balloons = ["b"]; assert D.due([g], [], far, 800) == []
g = lot("balls"); assert D.due([g], [], far, 100) == [] and D.due([g], [], far, 200) == g
case = P.Thing("s", "f", 1, "brass", "tin", (.0085, .034), V(0, 0, 0), .02); case.calm = 0; assert D.due([], [case], far, 10) == [] and D.due([], [case], far, 13) == [case]; case.fading = True; assert D.due([], [case], far, 99) == []

class World:
    """A floor at height 1, an abyss beyond x = 20, and one person."""
    def __init__(self): self.shades = []; self.s, self.sounds, self.n, self.rays, self.people, self.lock = {"Root": {"parent": None, "name": "Root"}, "hand": {"parent": "user", "name": "Holder"}, "user": {"parent": "Root", "name": "User Kot (1)"}}, 0, 0, 0, [], threading.Lock()
    def at(self, i):
        """(place, turn) in the world."""
        s = self.s[i]; p, q = s.get("position", V(0, 0, 0)), s.get("rotation", Q)
        if s["parent"] is None: return p, q
        o, t = self.at(s["parent"]); p = P.turned(t, p); return {k: o[k] + p[k] for k in "xyz"}, P.times(t, q)
    def inside(self, i, top):
        while i and i != top: i = self.s[i]["parent"]
        return bool(i)
    def put(self, i, **s): self.s[i] = {"parent": "Root", "name": i, **s}
    def kids(self, i, deep): return [{**x, "id": k, "children": self.kids(k, deep - 1) if deep else sum(y["parent"] == k for y in self.s.values())} for k, x in self.s.items() if x["parent"] == i]
    def call(self, tool, **a):
        if tool == "run_batch": return {"results": [{"result": self.one(o["tool"], **o["args"])} for o in a["ops"]]}
        r = self.one(tool, **a)
        if r is None: raise KeyError(tool)
        return r
    def one(self, tool, **a):
        with self.lock:
            if tool == "import_file": return {"url": "local://" + a["path"]}
            if tool == "find_components": return {"matches": [{"slotId": i, "path": s["name"]} for i, s in self.s.items() if (s.get("field") if "Field" in a["typePattern"] else s.get("tool")) and self.inside(i, a["rootId"])]}
            if tool == "ls_components": return {"components": [{"type": "SphereCollider", "members": {"Radius": {"value": 2}}}]}
            if tool == "users": return {"users": self.people}
            if tool == "raycast":
                self.rays += 1; o = a["origin"]
                hit = lambda y, path, ny=1: {"point": V(o["x"], y, o["z"]), "normal": V(0, ny, 0), "path": path}
                return {"hits": [hit(3, "Root/Soul: things/Crate"), hit(2, "Root/User Kot (1)/Head")] + ([hit(1, "Root/Floor")] if o["x"] < 20 and o["y"] > 1 else [])}
            if tool == "bulk_build":
                ids = {}
                for s in a["spec"]["slots"]:
                    self.n += 1; ids[s["id"]] = i = f"ID{self.n}"; up = s.get("parent", "Root")
                    self.s[i] = {"parent": ids[up[1:]] if up[0] == "@" else up, "name": s["name"], "position": s.get("position", V(0, 0, 0)), "rotation": s.get("rotation", {**V(0, 0, 0), "w": 1})}
                    for c in s.get("components", ()): self.n += 1; ids[c["id"]] = f"ID{self.n}"
                return {"ids": ids}
            if tool in ("edit_list", "set_member"): return {}
            if tool == "update_component": self.shades += [a["members"]["AlbedoColor"][3]] if "AlbedoColor" in a["members"] else []; return {}
            if tool == "call_method": self.sounds += 1; return {}
            s = self.s.get(a["id"])
            if s is None: return None
            if tool == "destroy":
                gone = {a["id"]}
                while more := {i for i, x in self.s.items() if x["parent"] in gone} - gone: gone |= more
                for i in gone: del self.s[i]
                return {}
            if tool == "get_slot": return {**s, "id": a["id"], "children": self.kids(a["id"], a["depth"]), "active": s.get("active", True)}
            if tool == "get_slot_transform": p, q = self.at(a["id"]); return {"global": {"position": p, "rotation": q, "scale": V(1, 1, 1)}}
            if tool == "update_slot": s.update({k: a[k] for k in ("position", "rotation") if k in a}, **({"parent": a["parentId"]} if "parentId" in a else {})); return {}
            raise AssertionError(tool)


class Plain:
    """Falls and lands, nothing else."""
    def __init__(self, file): self.b, self.n, self.g, self.grounds, self.closed = {}, 0, 0, 0, False
    def gravity(self, g): self.g = g
    def put(self, kind, size, mass, p, q, bounce, rub): self.n += 1; self.b[self.n] = [dict(p), dict(q), V(0, 0, 0), mass, size]; return self.n
    def ground(self, n, heights, corner): self.n += 1; self.grounds += 1; self.heights = heights; return self.n
    def take(self, i): self.b.pop(i, None)
    def move(self, i, p, q): self.b[i][:2] = [dict(p), dict(q)]
    def wake(self): pass
    def speed(self, i, v, spin=(0, 0, 0)): self.b[i][2] = dict(v)
    def push(self, i, at, much): self.b[i][2] = {k: much[k] / self.b[i][3] for k in "xyz"}
    def step(self, dt):
        for b in self.b.values():
            if b[3]:
                b[2]["y"] -= self.g * dt
                for k in "xyz": b[0][k] += b[2][k] * dt
                if b[0]["y"] < 1 + b[4][-1] / 2 and b[0]["x"] < 20: b[0]["y"], b[2] = 1 + b[4][-1] / 2, V(0, 0, 0)
    def read(self): return {i: (dict(b[0]), dict(b[1]), math.hypot(*b[2].values()), b[2] == V(0, 0, 0)) for i, b in self.b.items() if b[3]}
    def hits(self): return [(next(iter(self.b)), 0, 3, V(0, 0, 0))] if self.b else []
    def close(self): self.closed = True


def until(f, s=6):
    end = time.monotonic() + s
    while not f():
        assert time.monotonic() < end, f
        time.sleep(.005)

real, lib = P.Newton, P.library()
P.Newton, P.make = Plain, lambda: "plain"
P.library = lambda: pathlib.Path(__file__)
eye = V(0, 2.6, 0)
w = World(); ph = P.Physics(w, "Soul"); assert ph.told("привет", eye, 0, "ru") == "" and ph.told("убери банки", eye, 0, "ru") == "" and not ph.newton
assert "нет места" in ph.told("дай мяч", None, None, "ru") and "no room" in ph.told("give me a ball", V(50, 2.6, 0), 0, "en") and not ph.things
assert "три мяча" in ph.told("дай мяч", eye, 90, "ru") and len(ph.things) == 3; b = list(ph.things.values())[1]
assert all(t.p["x"] > .5 and abs(t.p["y"] - 1.11) < .01 for t in ph.things.values())  # on the ground in front of whoever looks along x; the hits on people and on her own things do not count
# taken into a hand it stays there and its twin follows; let go in a swing it flies on
w.one("update_slot", id=b.slot, parentId="hand", position=V(5, 3, 5)); until(lambda: b.held)
for k in range(12): w.one("update_slot", id=b.slot, position=V(5, 3, 5 + .05 * k)); time.sleep(.02)
where = w.s[b.slot]["position"]["z"]; assert w.s[b.slot]["position"]["y"] == 3
w.one("update_slot", id=b.slot, parentId=b.frame); w.s[b.slot].update(position=V(0, 0, 0)); w.s[b.frame].update(position=V(5, 3, where), rotation=Q); until(lambda: not b.held); until(lambda: abs(w.at(b.slot)[0]["y"] - 1.055) < .07); assert w.at(b.slot)[0]["z"] > where + .5
# a hand closes on it in the middle of its flight: pictures that are still on their way move its empty frame, and it stays just so in the hand
w.s["hand"]["position"] = V(1, 2, 3)
with ph.gate: ph.newton.move(b.twin, V(2, 8, 2), Q); ph.newton.speed(b.twin, V(1, 0, 0))
until(lambda: 2 < b.p["y"] < 7); mine = V(.1, .2, .3); w.one("update_slot", id=b.slot, parentId="hand", position=mine, rotation=Q)
w.one("update_slot", id=b.frame, position=V(7, 7, 7)); until(lambda: b.held); time.sleep(.1); assert w.s[b.slot]["position"] == mine and abs(b.p["y"] - 2.2) < 1e-9
# let go into the root of the world instead: it comes back to the others
w.one("update_slot", id=b.slot, parentId="hand"); until(lambda: b.held); w.one("update_slot", id=b.slot, parentId="Root"); until(lambda: w.s[b.slot]["parent"] == b.frame and not b.held); assert w.s[b.slot]["position"] == V(0, 0, 0)
# the brake: in the middle of its fall it stands still, a hand can still move it, and then it falls on
assert "нет" in P.Physics(w, "Soul").halts("stop", "ru")
with ph.gate: ph.newton.move(b.twin, V(0, 9, 0), {**V(0, 0, 0), "w": 1}); ph.newton.speed(b.twin, V(0, 0, 0))
until(lambda: 3 < b.p["y"] < 8.9); assert "замерли" in ph.halts("stop", "ru") and "и так" in ph.halts("stop", "ru"); high = b.p["y"]; time.sleep(.3); assert b.p["y"] == high > 2
w.one("update_slot", id=b.slot, parentId="hand"); until(lambda: b.held); w.one("update_slot", id=b.slot, position=V(0, 5, 0)); until(lambda: b.p["y"] == 7); w.one("update_slot", id=b.slot, parentId="Root", position=V(0, 5, 0)); until(lambda: not b.held); time.sleep(.3); assert w.at(b.slot)[0]["y"] == 5
assert "снова" in ph.halts("go", "ru") and "и так" in ph.halts("go", "ru"); until(lambda: b.p["y"] < 3)
# thrown over the edge of the world it returns to its place
with ph.gate: ph.newton.move(b.twin, V(30, 2, 0), {**V(0, 0, 0), "w": 1})
until(lambda: b.p["y"] < -5, 8); until(lambda: math.dist(b.p.values(), b.home.values()) < 1)
# a person who comes near gets a body there, and loses it when they go
w.people = [{"id": "U-kot", "present": True, "headPosition": V(1, 2.6, 0), "scale": 1}]; until(lambda: ph.people); w.people = []; until(lambda: not ph.people)
assert w.sounds  # knocks are heard
# put into an inventory: forgotten; the rest goes with «убери»
w.one("destroy", id=b.slot); until(lambda: len(ph.things) == 2); until(lambda: b.frame not in w.s)
n = ph.newton; assert "убрала" in ph.told("убери мячи", eye, 0, "ru"); assert not n.closed; until(lambda: n.closed); assert w.shades[0] > .9 and w.shades[-1] < .1 and w.shades == sorted(w.shades, reverse=True) and not any(s["name"].startswith("Soul: ") for s in w.s.values())
# the oldest sets make room
for k in range(5): ph.set("pyramid", eye, 0)
assert sum(not t.fading for t in ph.things.values()) <= P.MOST; until(lambda: not any(t.fading for t in ph.things.values())); assert sum(s["name"] in ("Crate", "Ball") for s in w.s.values()) == len(ph.things)
assert ph.shot(V(0, 1.15, 0), V(0, 0, 1)) and not ph.shot(V(0, 1.15, 0), V(0, 1, 0)); ph.close()
try: ph.set("balls", eye, 0); raise SystemExit("closed")
except P.Missing: pass
# the first time it has to be built: she says so, and sets it up afterwards
there = []; P.library = lambda: pathlib.Path("/nowhere"); ph = P.Physics(w, "Soul", later=there.append)
assert "впервые" in ph.told("дай мяч", eye, 0, "ru"); until(lambda: there == ["made"]); assert ph.things; ph.close()
def broken(): raise P.Missing("tools")
P.make = broken; there = []; ph = P.Physics(w, "Soul", later=there.append); ph.told("give me a ball", eye, 0, "en"); until(lambda: there == ["failed"]); assert not ph.building and not ph.newton
P.library = lambda: pathlib.Path(__file__); assert "git, cmake" in ph.told("дай мяч", eye, 0, "ru")

if lib.exists():
    P.Newton, P.make, P.library = real, lambda: lib, lambda: lib
    w = World(); ph = P.Physics(w, "Soul"); ph.set("cans", eye, 0); tins = [t for t in ph.things.values() if t.shape == "tin"]
    time.sleep(1); tops = sorted(t.p["y"] for t in tins); assert abs(tops[-1] - (1 + .75 + 3.5 * .17)) < .02 and abs(tops[0] - 1.835) < .02, tops  # they stand
    top = max(tins, key=lambda t: t.p["y"]); was = dict(top.p); assert ph.shot(V(0, was["y"], 0), V(0, 0, 1)); time.sleep(.8); assert math.dist(top.p.values(), was.values()) > 1, top.p; assert sum(t.p["y"] > 1.8 for t in tins) >= 6
    ball = next(t for t in ph.things.values() if t.shape == "ball")
    with ph.gate: ph.newton.move(ball.twin, V(3, 6, 0), {**V(0, 0, 0), "w": 1}); ph.newton.speed(ball.twin, V(0, 0, 0))
    time.sleep(.2); ph.halts("stop", "ru"); high = ball.p["y"]; time.sleep(.5); assert ball.p["y"] == high > 2; ph.halts("go", "ru"); until(lambda: ball.p["y"] < 2)  # the brake
    with ph.gate: ph.newton.move(ball.twin, V(-3, 1.09, -4), Q); ph.newton.speed(ball.twin, V(-1, 0, 0))
    time.sleep(.5); assert ball.p["x"] < -3.2; until(lambda: ph.newton.read()[ball.twin][3]); assert ball.p["x"] > -5  # it rolls, and comes to rest by itself
    # knocked over and forgotten: they fade one by one, and when none stands the rest goes too
    ph.clear(); ph.set("cans", eye, 0); D.FALLEN, D.SPENT = 1, 1; time.sleep(1.6); assert len(ph.things) == 14; tins = [t for t in ph.things.values() if t.shape == "tin"]; top = max(tins, key=lambda t: t.p["y"])
    with ph.gate: ph.newton.move(top.twin, V(2, 1.1, 0), Q)
    until(lambda: len(ph.things) == 13); n = ph.newton
    with ph.gate:
        for k, t in enumerate(t for t in tins if t is not top): ph.newton.move(t.twin, V(3, 1.1, .4 * k - 2), Q)
    until(lambda: not n.w, 9); D.FALLEN, D.SPENT = 45, 25
    # a gun of somebody else leaves a hole in a tin: the tin flies off, away from whoever shot; a hole that goes away, and a friend who comes, do nothing
    ph.clear(); ph.set("cans", eye, 0); time.sleep(.7); who = []; ph.shot_by = lambda user, t: who.append((user, t)); tins = [t for t in ph.things.values() if t.shape == "tin"]
    w.people = [{"id": "U-kot", "present": True, "headPosition": V(0, 2.6, 0), "headRotation": Q, "scale": 1, "rootSlot": {"$ref": "user"}}, {"id": "U-pes", "present": True, "headPosition": V(0, 2.6, -1), "headRotation": {**V(0, 1, 0), "w": 0}, "scale": 1}]
    top = max(tins, key=lambda t: t.p["y"]); was = dict(top.p); w.put("hole", parent=top.slot, position=V(0, 0, 0)); until(lambda: who); assert who == [("U-kot", top)] and ph.shots.hits == {"U-kot": 1}
    until(lambda: top.p["z"] > was["z"] + 1); w.one("destroy", id="hole"); time.sleep(.2); assert len(who) == 1
    # a balloon gun: the tin goes up on its balloon, which bursts when it is shot
    w.put("gun", parent="user", name="balloon blaster gun", tool=True); tin = next(t for t in tins if t is not top and t.p["y"] > 1.8); w.put("dart", parent=tin.slot, position=V(0, 0, 0)); until(lambda: tin.balloons); w.people = []; w.one("destroy", id="gun")
    until(lambda: tin.p["y"] > 4.5, 12); assert len(who) == 2; sky = tin.balloons[0]; ph.strike(tin, tin.p, V(0, 0, 1)); assert not tin.balloons and sky not in w.s; until(lambda: tin.p["y"] < 1.3)
    # a rocket bursts beside them: the field that was asleep in the gun does nothing, the one that comes to life tosses everything near it
    w.put("launcher"); w.put("template", parent="launcher", active=False, field=True); time.sleep(.5); assert len(ph.shots.fuses) == 1
    ball = next(t for t in ph.things.values() if t.shape == "ball"); was = dict(ball.p); w.put("boom", position=V(was["x"] - .5, was["y"], was["z"])); w.put("effect", parent="boom", field=True); until(lambda: ball.p["x"] > was["x"] + .8); assert ball.p["y"] > 1
    ph.clear(); ph.set("dominoes", eye, 0); d = list(ph.things.values()); time.sleep(.3)
    with ph.gate: ph.newton.push(d[0].twin, {**d[0].p, "y": d[0].p["y"] + .13}, V(.16, 0, 0))
    until(lambda: all(t.p["y"] < 1.14 for t in d), 8)  # one pushes the next, to the last
    ph.clear(); ph.set("pyramid", eye, 0); crates = [t for t in ph.things.values() if t.shape == "box"]; time.sleep(.6); was = {t.slot: dict(t.p) for t in crates}
    for k in range(70): w.people = [{"id": "U-kot", "present": True, "headPosition": V(0, 2.6, .5 + k * .05), "scale": 1}]; time.sleep(.02)
    assert sum(math.dist(t.p.values(), was[t.slot].values()) > .2 for t in crates) > 10; w.people = []; ph.close()  # somebody has walked through it
    print("with the real Newton: tins stand and fly, 26 dominoes fall, nobody walks through a pyramid unnoticed")
print("ok")
