"""Checks without Resonite how the plate takes a picture and gives it back: a small world of slots with places, turns and sizes stands in for the real one."""
import standin
import json, math, pathlib, sys, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import plate, turntable as T

T.GLIDE = T.GROW = .06
ONE, FLAT = {"x": 0, "y": 0, "z": 0, "w": 1}, {"x": 0, "y": 0, "z": 0}
def v(x, y=None, z=None): return {"x": x, "y": x if y is None else y, "z": x if z is None else z}
def about_y(d): return {"x": 0, "y": math.sin(math.radians(d) / 2), "z": 0, "w": math.cos(math.radians(d) / 2)}


class World:
    def __init__(self): self.s, self.c, self.n, self.colour, self.during = {"Root": dict(name="Root", parent=None, tag=None, position=v(0), rotation=ONE, scale=v(1))}, {}, 0, None, None
    def add(self, name, parent="Root", position=v(0), rotation=ONE, scale=v(1), tag=None, comps=()):
        self.n += 1; i = f"ID{self.n}"; self.s[i] = dict(name=name, parent=parent, tag=tag, position=position, rotation=rotation, scale=scale)
        self.c[i] = {t: f"{i}-{t}" for t in comps}; return i
    def path(self, i): return "Root" if i == "Root" else self.path(self.s[i]["parent"]) + "/" + self.s[i]["name"]
    def globe(self, i):
        s = self.s[i]
        if s["parent"] is None: return {k: s[k] for k in ("position", "rotation", "scale")}
        g = self.globe(s["parent"]); p = T.turned(g["rotation"], {k: s["position"][k] * g["scale"][k] for k in "xyz"})
        return {"position": {k: g["position"][k] + p[k] for k in "xyz"}, "rotation": T.times(g["rotation"], s["rotation"]), "scale": {k: s["scale"][k] * g["scale"][k] for k in "xyz"}}
    def move(self, i, to):
        g, h = self.globe(i), self.globe(to); d = T.turned(T.back(h["rotation"]), {k: g["position"][k] - h["position"][k] for k in "xyz"})
        self.s[i].update(parent=to, position={k: d[k] / h["scale"][k] for k in "xyz"}, rotation=T.times(T.back(h["rotation"]), g["rotation"]), scale={k: g["scale"][k] / h["scale"][k] for k in "xyz"})
    def under(self, i, top): return i == top or self.s[i]["parent"] is not None and self.under(self.s[i]["parent"], top)
    def members(self, c): return {"Size": {"value": {"x": 1, "y": 2, "z": 0}}}
    def set(self, c, EmissiveColor): self.colour = EmissiveColor["baseColor"]["r"]
    def call(self, tool, **a):
        i = a.get("id")
        if i is not None and i not in self.s: raise RuntimeError(f'{tool}: {{"message":"No element with RefID {i} in world"}}')
        if tool == "get_slot": return {"id": i, **self.s[i]}
        if tool == "ls": return {"children": [{"id": k, **s} for k, s in self.s.items() if s["parent"] == i]}
        if tool == "get_slot_transform": return {"local": {k: self.s[i][k] for k in ("position", "rotation", "scale")}, "global": self.globe(i)}
        if tool == "find_components": return {"matches": [{"id": c, "type": t, "slotId": k, "path": self.path(k)} for k, x in self.c.items() if k in self.s and self.under(k, a.get("rootId", "Root")) for t, c in x.items() if T.re.search(a["typePattern"], t)]}
        if tool == "mv": return self.move(i, a["parentId"])
        if tool == "destroy":
            for k in [k for k in self.s if self.under(k, i)]: self.s[k]["gone"] = True
            self.s = {k: s for k, s in self.s.items() if not s.get("gone")}; return
        if tool == "update_slot":
            self.s[i].update({k: a[k] for k in ("position", "rotation", "scale") if k in a}, **({"parent": a["parentId"]} if "parentId" in a else {}))
            return self.during and self.during(i)
        if tool == "bulk_build":
            ids = {}
            for s in a["spec"]["slots"]: ids[s["id"]] = self.add(s["name"], ids.get(s.get("parent", "")[1:], "Root"), s.get("position", v(0)), s.get("rotation", ONE), s.get("scale", v(1)), s.get("tag"))
            return {"ids": ids}
        raise AssertionError(tool)


PICTURE = ("TextureExportable", "BoxCollider", "Grabbable")
def close(a, b): return all(abs(a[k] - b[k]) < 1e-6 for k in b)
def whole(i, was): g = w.globe(i); return close(g["position"], was["position"]) and close(g["scale"], was["scale"]) and abs(sum(g["rotation"][k] * was["rotation"][k] for k in "xyzw")) > 1 - 1e-6
def new():
    global w, out, t, spirit, dish, hall, hand
    w, out = World(), [True]; spirit = w.add("Soul Spirit", position=v(5, 1, 5), rotation=about_y(40), scale=v(1.2)); dish = w.add("Plate", spirit, v(.7, .7, 0))
    hall = w.add("Hall", position=v(3, 0, 0), rotation=about_y(100), scale=v(2)); hand = w.add("Holder", w.add("Right Hand", w.add("User Kot (ID9)", w.add("Users")), v(1, 1, 1), about_y(200), v(.4)))
    t = T.Turntable(w, dish, "rim", lambda: out[0], watch=False)
def picture(at, turn=30, scale=1.5, parent="Root", name="cat.png"): return w.add(name, parent, at, about_y(turn), v(scale), comps=PICTURE)
def beside(d=0): g = w.globe(dish)["position"]; return v(g["x"], g["y"] + 1.2, g["z"] + d)
def let_go(i, home="Root"): w.move(i, hand); t.step(); lit = w.colour; w.move(i, home); return lit

# the arithmetic
assert close(T.turned(about_y(90), v(1, 0, 0)), v(0, 0, -1)) and abs(T.gap(v(0, 0, 2), {"position": v(0), "rotation": ONE, "scale": v(1)}, v(1, 1, 0)) - 2) < 1e-9 and T.gap(v(.4, .2, 0), {"position": v(0), "rotation": ONE, "scale": v(1)}, v(1, 1, 0)) == 0

# held near, let go: it is taken, small, upright and in the middle, and turns there; taken off, it is as large as before
new(); home = w.add("Shelf", hall, v(1, 1, 1), about_y(77), v(3)); i = picture(beside()); w.move(i, home); was, local = w.globe(i), dict(w.s[i])
t.step(); assert not t.on and not w.colour  # it only stands there
assert let_go(i, home) == T.GLOW and not t.on; t.step(); g, d = w.globe(i), w.globe(dish)
assert t.on["id"] == i and w.colour == T.DIM and abs(2 * g["scale"]["y"] - T.HIGH * 1.2) < 1e-6 and abs(g["scale"]["x"] - g["scale"]["y"]) < 1e-6
assert abs(g["position"]["x"] - d["position"]["x"]) < 1e-6 and abs(g["position"]["y"] - g["scale"]["y"] - d["position"]["y"] - T.ABOVE * 1.2) < 1e-6 and "/Soul Spirit/" not in w.path(i)
t.step(); assert t.on; top = t.on["top"]
gone = []; t.gone = lambda: gone.append(1); w.move(i, hand); t.step(); assert not t.on and close(w.globe(i)["scale"], was["scale"]) and w.s[i]["parent"] == hand and top not in w.s and gone == [1]
w.move(i, home); w.s[i].update(local); t.step(); assert t.on  # let go close by, it goes back
out[0] = False; t.give_back(); assert not t.on and w.s[i]["parent"] == home and whole(i, was) and all(close(w.s[i][k], local[k]) for k in ("position", "scale"))
assert not [s for s in w.s.values() if s["name"] == t.name()]

# a wide one is as wide as the panel and no wider, and nothing reaches the panel above it, whose lower edge hangs .90 over the floor
new(); w.members = lambda c: {"Size": {"value": {"x": 3, "y": 1, "z": 0}}}; i = picture(beside()); let_go(i); t.step(); assert abs(3 * w.globe(i)["scale"]["x"] - T.WIDE * 1.2) < 1e-6
assert plate.FLOOR + T.ABOVE + T.HIGH + plate.HOP < .9 and T.WIDE <= .0007 * 930

# too far away, a small one, a toy, one that is worn, and a second one
new(); i = picture(beside(3)); assert let_go(i) != T.GLOW; t.step(); assert not t.on
new(); i = picture(w.globe(dish)["position"], scale=.05); let_go(i); t.step(); assert t.on and close(w.globe(i)["scale"], v(.05))
new(); i = w.add("toy", "Root", beside(), comps=("TextureExportable",)); let_go(i); t.step(); assert not t.on
new(); i = picture(beside()); w.move(i, w.s[hand]["parent"]); t.step(); assert not t.held and not w.colour
new(); i, j = picture(beside()), picture(beside(.1)); let_go(i); t.step(); was = w.globe(j); w.move(j, hand); t.step(); w.move(j, "Root"); t.step(); assert t.on["id"] == i and whole(j, was)
i = t.on["id"]; w.call("destroy", id=i); t.step(); assert not t.on and not [s for s in w.s.values() if s["name"] == t.name()]  # somebody has deleted it

# caught in flight
def grab(k): n.append(k); len(n) == 2 and w.move(i, hand)
for _ in range(5):
    new(); i = picture(beside()); was = w.globe(i); let_go(i); n = []
    w.during = grab; t.step()
    if w.s[i]["parent"] == hand: break  # else a busy computer has let the flight end in one leap, before anybody could catch it
assert not t.on and w.s[i]["parent"] == hand and close(w.globe(i)["scale"], was["scale"])

# she broke off: the next start gives it back, also if the world was loaded anew with other numbers, or its old place is gone
for how in ("same", "numbers", "homeless"):
    new(); home = w.add("Shelf", hall, v(1), about_y(5)); i = picture(beside()); w.move(i, home); was = w.globe(i); let_go(i, home); t.step(); assert t.on and w.globe(i)["scale"]["x"] < .5
    if how == "numbers": w.s["ID900"], w.c["ID900"] = w.s.pop(i), w.c.pop(i); i = "ID900"
    if how == "homeless": w.call("destroy", id=home)
    t = T.Turntable(w, dish, "rim", lambda: True, watch=False); assert whole(i, was) and not [s for s in w.s.values() if s["name"] == t.name()] and w.s[i]["parent"] == (home if how == "same" else "Root"), how

# no answer from Resonite is not the same as gone: nothing is forgotten
new(); i = picture(beside()); let_go(i); t.step(); real = w.call
def silent(tool, **a): raise RuntimeError("Resonite does not answer")
w.call = silent
try: t.step(); assert False
except RuntimeError: pass
w.call = real; assert t.on; t.close(); assert t.closed and close(w.globe(i)["scale"], v(1.5))

# the plate asks it first, and gives the picture back before it is hidden
new(); P = plate.Plate(w, {"plate": dish, "root": spirit, "msg": "m"}, "/nonexistent"); P.draw = lambda: None; P.table = t; P.out = True
i = picture(beside()); w.c[i]["StaticTexture2D"] = i + "-tex"; was = w.globe(i); w.find = w.call; let_go(i); t.step()
w.call = lambda tool, **a: {"matches": [], "components": w.find(tool, **a)["matches"]} if tool == "find_components" and "StaticAudioClip" in a["typePattern"] else w.find(tool, **a)
w.call = (lambda f: lambda tool, **a: {"components": f(tool, **a)["components"]} if tool == "find_components" and "StaticAudioClip" in a["typePattern"] else f(tool, **a))(w.call)
assert P.find() == ("cat", "picture", i + "-tex", i); assert P.switch() is False and whole(i, was) and not t.on
print("ALL OK")
