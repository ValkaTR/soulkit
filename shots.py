"""Guns that people bring along, and the things of physics.py: tins, crates and balls feel their shots.

There are many guns in Resonite, and no two are made alike, but two habits are common to nearly all. What hits something leaves a hole, a dart or a spark in the slot of what was hit: so a thing that suddenly has one more child
has been shot, and the child lies where the shot went in. And what explodes carries a CharacterForceField, which tosses people: where such a field comes to life, things are tossed as well. Nothing in the gun has to be changed, and guests may shoot too.
A gun with a balloon in its name ties a balloon to what it hits, and that flies up. It bursts when it is shot, or high above."""
import math, random, re, time

from trouble import trouble
from turntable import back, turned

LIFT, AIR = 1.08, .13     # newtons for each balloon on earth: a tin of 90 g is just carried by one; how the air holds it back, newtons for each metre a second
STRING, MANY = .45, 4     # metres between a thing and its balloon; balloons on one thing
BURST = 9                 # metres above its place a balloon bursts
WIDE = (2.6, 6)           # metres: how far an explosion reaches, at least and at most
TOSS = 10                 # metres a second for something very light that stands beside it
OFTEN = .12               # seconds between two looks for explosions
FIELD = "^CharacterForceField$"
COLOURS = ((.95, .15, .2), (.15, .5, 1), (1, .8, .1), (.3, .85, .35), (.9, .35, .85))
AIRY = re.compile(r"balloon|баллон|шарик", re.I)


def unit(a, b):
    """The direction from a to b."""
    d = {k: b[k] - a[k] for k in "xyz"}
    far = math.hypot(*d.values()) or 1
    return {k: x / far for k, x in d.items()}


def shooter(users, at):
    """Whoever looks most nearly at this place, out of users as the mod gives them."""
    def off(u):
        ahead = turned(u["headRotation"], {"x": 0, "y": 0, "z": 1}) if u.get("headRotation") else {"x": 0, "y": 0, "z": 0}
        to = unit(u["headPosition"], at)
        return -sum(ahead[k] * to[k] for k in "xyz")
    return min((u for u in users if u.get("present", True) and u.get("headPosition")), key=off, default=None)


class Shots:
    """Belongs to one Physics and dies with its things; what it does to them it does under physics.gate."""
    def __init__(self, physics):
        self.p, self.w = physics, physics.w
        self.seen, self.fuses = None, []     # the slots in the root of the world that have been looked through; [[slots that must all be active, the field, how wide]]
        self.hits = {}                       # user -> how many hits

    # -- holes

    def look(self, frames):
        """frames: the slots of her things with their children. Called with every picture, so it asks nothing unless there is something new."""
        mine = {t.slot: t for t in self.p.things.values() if not t.held}
        for f in frames:
            for c in f["children"]:
                t, n = mine.get(c["id"]), c.get("children") or 0
                if not t or not isinstance(n, int) or n == t.marks:
                    continue
                new, t.marks = n - (t.marks if t.marks is not None else n), n
                if new > 0:
                    self.hit(t, min(new, 3))

    def hit(self, t, n):
        """t has n new holes."""
        kids = (self.p.batch([{"tool": "get_slot", "args": {"id": t.slot, "depth": 0}}])[0] or {}).get("children", ())[-n:]
        holes = [x["global"]["position"] for x in self.p.batch([{"tool": "get_slot_transform", "args": {"id": k["id"]}} for k in kids]) if x]
        user = shooter(self.w.call("users")["users"], t.p)
        eye = user["headPosition"] if user else {**t.p, "y": t.p["y"] - 1}
        airy = bool(user) and self.airy(user)
        for at in holes:
            at = at if math.dist(at.values(), t.p.values()) < max(t.size) * 2 else t.p  # some holes get their place a moment later
            self.p.strike(t, at, unit(eye, at), .08 if airy else 2.5)
        if user:
            self.hits[user["id"]] = self.hits.get(user["id"], 0) + len(holes)
            if airy:
                self.tie(t)
            self.p.shot_by(user["id"], t)

    def airy(self, user):
        root = (user.get("rootSlot") or {}).get("$ref")
        return bool(root) and any(AIRY.search(m.get("path", "")) for m in self.w.call("find_components", rootId=root, typePattern="^RawDataTool$", limit=4)["matches"])

    # -- balloons

    def tie(self, t):
        if len(t.balloons) >= MANY:
            return
        a, r = 2.4 * len(t.balloons), .1 if t.balloons else 0
        up = t.size[-1] / 2 if t.shape != "box" else t.size[1] / 2
        c = random.choice(COLOURS)
        r = self.w.call("bulk_build", undoable=False, spec={"slots": [
            {"id": "b", "name": "Balloon", "parent": t.slot, "position": {"x": r * math.cos(a), "y": up + STRING + .12, "z": r * math.sin(a)}, "components": []},
            {"id": "s", "name": "Skin", "parent": "@b", "scale": {"x": 1, "y": 1.2, "z": 1}, "components": [{"id": "sm", "type": "SphereMesh", "members": {"Radius": .12, "Segments": 24, "Rings": 16}}, {"id": "sc", "type": "PBS_Metallic", "members": {"AlbedoColor": [*c, 1], "Smoothness": .85, "Metallic": .05}},
                                                                                      {"id": "sr", "type": "MeshRenderer", "members": {"Mesh": "@sm"}}]},
            {"id": "l", "name": "String", "parent": "@b", "position": {"x": 0, "y": -STRING / 2 - .12, "z": 0}, "components": [{"id": "lm", "type": "CylinderMesh", "members": {"Radius": .002, "Height": STRING, "Sides": 5}}, {"id": "lr", "type": "MeshRenderer", "members": {"Mesh": "@lm"}}]}]})["ids"]
        self.p.batch([{"tool": "edit_list", "args": {"id": r[k], "member": "Materials", "values": [{"$ref": r["sc"]}], "undoable": False}} for k in ("sr", "lr")])
        t.balloons.append(r["b"])
        t.marks = None  # its own children are no holes

    def burst(self, t):
        gone, t.balloons, t.marks = t.balloons, [], None
        self.p.batch([{"tool": "destroy", "args": {"id": i, "undoable": False}} for i in gone] + self.p.pop(t.p))

    def lift(self, dt):
        """Before every step: what hangs on balloons is pulled upwards, at the end where they are tied."""
        for t in list(self.p.things.values()):
            if not t.balloons or t.held:
                continue
            if t.p["y"] > t.home["y"] + BURST:
                self.burst(t)
                continue
            force = len(t.balloons) * (LIFT * self.p.heavy / 9.81 - AIR * max(-3, min(8, t.v["y"])))
            top = turned(t.q, {"x": 0, "y": max(t.size) * .9, "z": 0})
            self.p.newton.push(t.twin, {k: t.p[k] + top[k] for k in "xyz"}, {"x": random.uniform(-.0006, .0006), "y": force * dt, "z": random.uniform(-.0006, .0006)})

    # -- explosions

    def scan(self):
        """What has come into the world since the last time, and whether any field has come to life. Returns [(where, how wide)]."""
        kids = self.w.call("get_slot", id="Root", depth=0)["children"]
        first, here = self.seen is None, {c["id"] for c in kids}
        new = [c["id"] for c in kids if (first or c["id"] not in self.seen) and not (c.get("name") or "").startswith(("User ", self.p.name))]
        self.seen = here
        booms, keep = [], []
        for top in new:
            try:
                found = self.w.call("find_components", rootId=top, typePattern=FIELD, limit=6)["matches"]
            except KeyError:
                continue  # it was gone again at once
            for f in found:
                chain, i = [], f["slotId"]
                while i and len(chain) < 12:
                    chain.append(i)
                    if i == top:
                        break
                    i = self.batch1("get_slot", id=i, depth=0).get("parent")
                self.fuses.append([chain, first])  # what is alive when she first looks is no explosion but a fan
        for fuse in self.fuses:
            chain, was = fuse
            state = self.p.batch([{"tool": "get_slot", "args": {"id": i, "depth": 0}} for i in chain])
            if None in state or len(state) < len(chain):
                continue
            keep.append(fuse)
            lit = all(s["active"] for s in state)
            if lit and not was:
                at = self.batch1("get_slot_transform", id=chain[0])
                if at:
                    wide = max((float(((c.get("members") or {}).get("Radius") or {}).get("value") or 0) for c in self.batch1("ls_components", id=chain[0], values=True).get("components", ()) if c["type"] == "SphereCollider"), default=0)
                    booms.append((at["global"]["position"], max(WIDE[0], min(WIDE[1], 2 * wide * abs(at["global"]["scale"]["x"])))))
            fuse[1] = lit
        self.fuses = keep
        return booms

    def batch1(self, tool, **a):
        return self.p.batch([{"tool": tool, "args": a}])[0] or {}

    def watch(self, alive):
        """In a thread of its own, as long as alive()."""
        while alive():
            try:
                for at, wide in self.scan():
                    if alive():
                        print(f"физика: взрыв, задело {self.blast(at, wide)}", flush=True)
            except Exception as e:
                if getattr(self.w, "lost", None):
                    return
                trouble("физика, взрывы:", e, 300)
                time.sleep(2)
            time.sleep(OFTEN)

    def blast(self, at, wide):
        """Everything near is tossed away from there, and up. Returns how many things."""
        n = 0
        with self.p.gate:
            if not self.p.newton:
                return 0
            for t in list(self.p.things.values()):
                far = math.dist(at.values(), t.p.values())
                if t.held or far > wide:
                    continue
                way = unit({**at, "y": at["y"] - .35 * wide}, t.p)
                much = TOSS * (1 - far / wide) ** .7 * t.mass / (1 + t.mass / 2)
                spot = {k: t.p[k] + random.uniform(-.25, .25) * min(t.size) for k in "xyz"}  # never quite in the middle, so they spin
                self.p.newton.push(t.twin, spot, {k: way[k] * much for k in "xyz"})
                if t.balloons:
                    self.burst(t)
                n += 1
            self.p.touched = time.monotonic()
        return n
