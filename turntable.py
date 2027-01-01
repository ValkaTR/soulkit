"""The plate takes a picture by itself. While somebody holds one close enough, the rim glows; let go, and it glides onto the plate, shrinks to its size, stands upright and turns slowly, so that everybody sees which picture is meant. Take it off, and it grows back.

The picture belongs to somebody else, so it must not get lost or stay small. While it lies here it is in a slot of its own in the root of the world, not in hers, and the tag of that slot says how big it was and where it stood: when the plate is put away or she goes to sleep it returns there, and after a crash sweep() does the same at her next start.
Only what somebody has just let go of is taken, never a picture that merely hangs nearby."""
import json, math, re, threading, time
import character

MIDDLE = .4      # so high above the plate is the middle of the space for pictures
REACH = .55      # metres from there to the nearest edge of a picture
WIDE, HIGH = .84, .85  # so large may it be on the plate; a smaller one keeps its size
ABOVE = .03      # between plate and picture
SPEED = 24       # degrees a second
LOOK = .2        # how often the hands are looked at, while the plate is out
FRESH = 1.5      # so long after it was held a thing counts as just let go
GLIDE, GROW = .6, .3  # seconds
DIM, GLOW = .7, 3  # the rim
HELD = re.compile(r"/User ([^/]*)/.*/Holder/")


def times(a, b):
    """One turn after another: b first."""
    ax, ay, az, aw, bx, by, bz, bw = (q[k] for q in (a, b) for k in "xyzw")
    return {"x": aw * bx + ax * bw + ay * bz - az * by, "y": aw * by - ax * bz + ay * bw + az * bx, "z": aw * bz + ax * by - ay * bx + az * bw, "w": aw * bw - ax * bx - ay * by - az * bz}


def turned(q, v):
    r = times(times(q, {**v, "w": 0}), back(q))
    return {k: r[k] for k in "xyz"}


def back(q):
    return {"x": -q["x"], "y": -q["y"], "z": -q["z"], "w": q["w"]}


def between(a, b, k):
    return {i: a[i] + (b[i] - a[i]) * k for i in a}


def turning(a, b, k):
    """The short way from one turn to another."""
    if sum(a[i] * b[i] for i in a) < 0:
        b = {i: -b[i] for i in b}
    q = between(a, b, k)
    n = math.sqrt(sum(x * x for x in q.values())) or 1
    return {i: x / n for i, x in q.items()}


def gap(p, t, size):
    """From a point to the nearest edge of a picture of that size, in metres."""
    d = turned(back(t["rotation"]), {k: p[k] - t["position"][k] for k in "xyz"})
    return math.sqrt(sum(max(0, abs(d[k]) - abs(size.get(k, 0) * t["scale"][k]) / 2) ** 2 for k in "xyz"))


class Turntable:
    def __init__(self, w, plate, rim, out, watch=True):
        """plate: the slot of the plate; rim: its material, or None; out(): whether the plate is there."""
        self.w, self.plate, self.rim, self.out = w, plate, rim, out
        self.lock, self.closed, self.on, self.lit = threading.RLock(), False, None, False
        self.landed = lambda: None  # called when one has come to stand on it
        self.moved = lambda: None  # looks whether the plate itself is carried about, see altar.py
        self.gone = lambda: None  # called when a picture leaves the plate
        self.hands = {}  # {picture: the name of whoever held it last}
        self.held, self.sizes = {}, {}  # held: {picture: when it was last in a hand}; on: {"id", "top", "turn", "was", "by"}
        self.sweep()
        if watch:
            threading.Thread(target=self.run, daemon=True).start()

    @staticmethod
    def name():
        return f"{character.me.stem} Plate Holder"

    def run(self):
        while not self.closed:
            try:
                if self.out():
                    self.moved()
                if self.out() or self.on:
                    self.step()
            except Exception as e:
                print("пьедестал, картинка:", repr(e)[:200], flush=True)
                time.sleep(2)
            time.sleep(LOOK)

    def step(self):
        with self.lock:
            if self.closed:
                return
            if self.on:
                self.taken_off()
            if self.on or not self.out():
                return self.glow(False)
            r, now = self.w.call("find_components", typePattern="^TextureExportable$", limit=500), time.time()
            hands, free = {}, {}
            for c in r["matches"]:
                (hands if HELD.search(c["path"]) else free)[c["slotId"]] = c["path"]
            let_go = [i for i, t in self.held.items() if i in free and now - t < FRESH and "/User " not in free[i]]
            self.hands = {**{i: n for i, n in self.hands.items() if i in self.held}, **{i: re.sub(r" \(\w+\)$", "", re.sub(r"<[^>]*>", "", HELD.search(p)[1])).strip() for i, p in hands.items()}}
            self.held = {**{i: t for i, t in self.held.items() if now - t < FRESH and i not in free}, **{i: now for i in hands}}
            self.sizes = {i: s for i, s in self.sizes.items() if i in self.held or i in let_go}
            if not hands and not let_go:
                return self.glow(False)
            here = self.w.call("get_slot_transform", id=self.plate)["global"]
            self.glow(any(self.near(i, here) for i in hands))
            for i in let_go:
                if self.near(i, here):
                    self.glow(False)
                    return self.take(i, here)

    def size(self, thing):
        """Its box, or None for what is not a picture by itself: a part of an avatar, or a toy."""
        if thing not in self.sizes:
            parts = self.w.call("find_components", rootId=thing, typePattern="^(BoxCollider|Grabbable)$", limit=20)["matches"]
            own = {c["type"]: c["id"] for c in parts if c["slotId"] == thing}
            box = self.w.members(own["BoxCollider"])["Size"] if len(own) == 2 else None
            self.sizes[thing] = box and (box.get("value") or box)
        return self.sizes[thing]

    def near(self, thing, here):
        size, k = self.size(thing), here["scale"]["y"]
        return bool(size) and gap({**here["position"], "y": here["position"]["y"] + MIDDLE * k}, self.w.call("get_slot_transform", id=thing)["global"], size) <= REACH * k

    def glow(self, on):
        if self.rim and on != self.lit:
            self.w.set(self.rim, EmissiveColor={"baseColor": {"r": 1 * (k := GLOW if on else DIM), "g": .54 * k, "b": .16 * k, "a": 1}, "profile": "sRGB"})
            self.lit = on

    def parent(self, thing):
        return self.w.call("get_slot", id=thing, depth=0)["parent"]

    def take(self, thing, here):
        size, t, home = self.size(thing), self.w.call("get_slot_transform", id=thing), self.parent(thing)
        was = {"id": thing, "parent": home, "local": t["local"], "global": t["global"]}
        ids = self.w.call("bulk_build", undoable=False, spec={"slots": [
            {"id": "top", "name": self.name(), "tag": json.dumps(was, separators=(",", ":")), "persistent": True, "position": here["position"], "rotation": here["rotation"], "scale": here["scale"],
             "components": [{"id": "follow", "type": "CopyGlobalTransform", "members": {"Source": {"$ref": self.plate}}}]},
            {"id": "turn", "name": "Turn", "parent": "@top", "components": [{"id": "spin", "type": "Spinner", "members": {"_speed": {"x": 0, "y": SPEED, "z": 0}}}]}]})["ids"]
        self.on = {"id": thing, "top": ids["top"], "turn": ids["turn"], "was": was, "by": self.hands.get(thing)}
        self.w.call("mv", id=thing, parentId=ids["turn"], keepGlobalTransform=True)
        a, big = self.w.call("get_slot_transform", id=thing)["local"], max(size[k] * abs(t["global"]["scale"][k]) / most for k, most in (("x", WIDE), ("y", HIGH))) / here["scale"]["y"]
        f = min(1, 1 / big) if big else 1
        to = {"position": {"x": 0, "y": ABOVE + size["y"] * abs(a["scale"]["y"]) * f / 2, "z": 0}, "rotation": {"x": 0, "y": 0, "z": 0, "w": 1}, "scale": {k: v * f for k, v in a["scale"].items()}}
        begin = time.time()
        while True:
            k = min(1, (time.time() - begin) / GLIDE)
            s = k * k * (3 - 2 * k)
            if self.parent(thing) != ids["turn"]:  # caught in flight
                return self.taken_off()
            self.w.call("update_slot", id=thing, position=between(a["position"], to["position"], s), rotation=turning(a["rotation"], to["rotation"], s), scale=between(a["scale"], to["scale"], s))
            if k == 1:
                return self.landed()
            time.sleep(.025)

    def there(self, slot):
        try:
            return self.w.call("get_slot", id=slot, depth=0)
        except Exception as e:
            if "No element with RefID" in str(e):
                return None
            raise  # no answer is not the same as gone

    def taken_off(self):
        """Look whether somebody has it now; then it grows back in their hand."""
        on = self.on
        s = self.there(on["id"])
        if s and s["parent"] == on["turn"]:
            if self.there(on["top"]):
                return
        self.on = None
        self.gone()
        self.held[on["id"]] = time.time()  # let go at once and close by, it goes back
        if s:
            self.grow(on["id"], on["was"]["global"]["scale"])
        self.clear(on["top"])

    def grow(self, thing, full):
        """Back to its own size, wherever it is now."""
        t = self.w.call("get_slot_transform", id=thing)
        a, now = t["local"]["scale"], t["global"]["scale"]
        to, begin, k = {i: a[i] * (full[i] / now[i] if now[i] else 1) for i in a}, time.time(), 0
        while k < 1:
            k = min(1, (time.time() - begin) / GROW)
            self.w.call("update_slot", id=thing, scale=between(a, to, k))
            time.sleep(.025)

    def clear(self, top):
        """Take the empty holder away. What is still in it for whatever reason goes into the world first."""
        if not self.there(top):
            return
        for turn in self.w.call("ls", id=top)["children"]:
            for s in self.w.call("ls", id=turn["id"])["children"]:
                self.w.call("mv", id=s["id"], parentId="Root", keepGlobalTransform=True)
        self.w.call("destroy", id=top, undoable=False)

    def restore(self, was):
        """Where it stood when it was let go, as large as it was."""
        home = was["parent"] if was["parent"] and self.there(was["parent"]) else "Root"
        t = was["local"] if home != "Root" else was["global"]
        self.w.call("update_slot", id=was["id"], parentId=home, position=t["position"], rotation=t["rotation"], scale=t["scale"])

    def give_back(self):
        """The plate is put away."""
        with self.lock:
            if self.on:
                self.taken_off()
            on, self.on, self.held = self.on, None, {}
            if on:
                self.restore(on["was"])
                self.clear(on["top"])
            self.glow(False)

    def sweep(self):
        """What is left from a time when she broke off."""
        try:
            for s in self.w.call("ls", id="Root")["children"]:
                if s["name"] != self.name():
                    continue
                was = json.loads(self.w.call("get_slot", id=s["id"], depth=0).get("tag") or "{}")
                inside = {c["id"] for turn in self.w.call("ls", id=s["id"])["children"] for c in self.w.call("ls", id=turn["id"])["children"]}
                if inside and was.get("id") not in inside and len(inside) == 1:  # the world was loaded anew, and everything has other numbers
                    was = {**was, "id": next(iter(inside)), "parent": ""}
                if was.get("id") in inside:
                    self.restore(was)
                self.clear(s["id"])
        except Exception as e:
            print("пьедестал, уборка:", repr(e)[:200], flush=True)

    def close(self):
        self.give_back()
        self.closed = True
