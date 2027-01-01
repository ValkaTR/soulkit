"""Checks the stone pedestal without Resonite: its meshes, how it comes and goes, and that a copper plate stands in for it."""
import standin
import pathlib, sys, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np
import altar, plate

# the meshes: every direction has length 1, tangents lie in the surface, places on the picture are on the picture, no flat triangle, and faces look outwards
for name, m in {**altar.meshes(), "halo": altar.halo(.74, 26, .011)}.items():
    p, n, t, uv, f = (np.array(x, float) for x in (m.p, m.n, m.t, m.uv, m.f)); f = f.astype(int)
    assert len(p) == len(n) == len(t) == len(uv) and f.max() < len(p), name
    assert np.allclose(np.linalg.norm(n, axis=1), 1) and np.allclose(np.linalg.norm(t[:, :3], axis=1), 1) and np.allclose((n * t[:, :3]).sum(1), 0, atol=1e-6) and set(t[:, 3]) <= {1., -1.}, name
    face = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]); assert (np.linalg.norm(face, axis=1) > 1e-9).all() and ((face * n[f[:, 0]]).sum(1) > 0).all(), name
    assert np.isfinite(uv).all() and uv[:, 1].min() >= 0 and uv[:, 1].max() <= 1, name  # round the middle a picture may go on, upwards it may not
    assert m.bytes()[:6] == b"\x05MeshX"
parts = altar.meshes(); assert abs(sum(x[0] for x in altar.PARTS.values()) - altar.TALL) < 1e-9 and abs(max(q[1] for q in parts["slab"].p)) < 1e-9
assert min(q[1] for q in parts["foot"].p) < -altar.TALL - .2  # also uneven ground hides its lower edge

# how it looks at the beginning and at the end
names = ["altar", "rim_m", "plate", *(f"altar_{k}" for k in (*altar.PARTS, "halo0", "halo1", *altar.HIDDEN))]
ids = {k: k for k in names}
bits, stones = [(1, .5, 1, .1)] * altar.EMBERS, [(1, .3, .2, .5)] * altar.PEBBLES
def state(ops, into=None):
    s = {} if into is None else into
    for o in ops: s.setdefault(o["args"]["id"], {}).update(o["args"])
    return s
s = state(altar.frame(ids, 0, bits, stones)); assert all(s[f"altar_{k}"]["position"]["y"] < -altar.TALL for k in altar.PARTS) and not any(s[f"altar_{k}"]["active"] for k in (*altar.HIDDEN, "halo0", "halo1"))
s = state(altar.frame(ids, altar.LIT + .2, bits, stones)); assert s["altar_ring"]["active"] and s["altar_pillar"]["active"] and s["altar_ember0"]["active"] and s["altar_halo0"]["active"]
up = state(altar.frame(ids, altar.LASTS, bits, stones)); assert all(up[f"altar_{k}"]["position"]["y"] == 0 and up[f"altar_{k}"]["scale"]["x"] == 1 for k in altar.PARTS) and not any(up[f"altar_{k}"]["active"] for k in altar.HIDDEN) and up["altar_halo0"]["active"] and up["altar"]["position"]["x"] == 0
assert abs(up["rim_m"]["members"]["EmissiveColor"]["baseColor"]["r"] - altar.DIM) < 1e-9
s = state(altar.frame(ids, altar.SINKS, bits, stones, True)); assert all(s[f"altar_{k}"]["position"]["y"] < -altar.TALL for k in altar.PARTS) and not any(s[f"altar_{k}"]["active"] for k in (*altar.HIDDEN, "halo0", "halo1"))
for t in np.linspace(0, altar.SINKS, 30): assert len({round(o["args"]["position"]["y"], 9) for o in altar.frame(ids, t, bits, stones, True) if o["args"]["id"][6:] in altar.PARTS}) == 1  # down it goes in one piece


class World:
    broken = False
    def __init__(self): self.s, self.lock = {}, threading.Lock()
    def call(self, tool, **a):
        with self.lock:
            if self.broken and tool == "run_batch": raise OSError("gone")
            if tool == "run_batch": state(a["ops"], self.s)
            elif tool == "update_slot": self.s.setdefault(a["id"], {}).update(a)
        return {}
def until(what):
    end = time.time() + 20
    while not what(): assert time.time() < end; time.sleep(.02)

altar.LASTS, altar.SINKS, altar.LIT = .4, .15, .2
w = World(); a = altar.Altar(w, ids); a.show(True); assert w.s["plate"]["active"]  # at once, not only after the show
until(lambda: w.s["altar_slab"]["position"]["y"] == 0); assert w.s["plate"]["active"] and not w.s["altar_ring"]["active"]
a.land(); until(lambda: w.s["altar_ring"]["active"]); until(lambda: not w.s["altar_ring"]["active"])
a.show(False); until(lambda: not w.s["plate"]["active"])
a.show(False); a.show(True); time.sleep(.8); assert w.s["plate"]["active"] and w.s["altar_slab"]["position"]["y"] == 0  # pressed twice: the last word counts
old = World(); b = altar.Altar(old, {"plate": "plate"}); b.show(True); assert old.s["plate"]["active"]; b.show(False); assert not old.s["plate"]["active"]; b.land()  # a body with the old plate

# somebody takes it in the hand and lets go: it stands up straight, falls on the floor, stays there, and goes home when it is put away
class Hall(World):
    """Slots with a parent and a place; a floor at height 2, and things above it that are none."""
    floor = 2
    def __init__(self): super().__init__(); self.s.update(plate={"parent": "plate_at", "position": v(0, 0, 0), "rotation": v(0, 0, 0, 1), "scale": v(1, 1, 1)}); self.names = {"hand": "Holder", "plate_at": "Plate place", "Root": "Root"}; self.seen = []
    def call(self, tool, **a):
        if tool == "get_slot": return {"parent": self.s["plate"]["parent"], "name": self.names.get(a["id"], a["id"])}
        if tool == "get_slot_transform": return {"global": {k: self.s["plate"][k] for k in ("position", "rotation", "scale")}}
        if tool == "mv": self.s["plate"]["parent"] = a["parentId"]; return {}
        if tool == "raycast": return {"hits": [{"point": {"y": y}, "normal": {"y": n}, "path": p} for y, n, p in ((9, 1, "/User Kot (1)/Head"), (8, 1, "Root/Soul: pedestal/Altar"), (7, .1, "Root/Wall"), *([(self.floor, 1, "Root/Floor")] if self.floor is not None else []))]}
        if tool == "update_slot" and "parentId" in a: a["parent"] = a.pop("parentId")
        r = super().call(tool, **a)
        if tool == "update_slot" and a["id"] == "plate" and "rotation" in a: self.seen.append(a.get("position")); self.during()
        return r
    during = staticmethod(lambda: None)
v = altar.vec
def hall(floor=2, scale=1.):
    global w, a
    w = Hall(); w.floor = floor; a = altar.Altar(w, {**ids, "plate_at": "plate_at"}); a.her = "Soul"
    a.step(); assert not w.seen  # nobody has touched it
    w.s["plate"].update(parent="hand", position=v(5, 6, 7), rotation=v(.5, .5, .5, .5), scale=v(scale, scale, scale)); a.step(); assert not w.seen  # held
hall(); w.s["plate"]["parent"] = "Root"; a.step(); p = w.s["plate"]; assert abs(p["position"]["y"] - 2 - altar.TALL) < 1e-6 and p["position"]["x"] == 5 and abs(p["rotation"]["x"]) < 1e-6 > abs(p["rotation"]["z"])
n = len(w.seen); assert n > 2; a.step(); assert len(w.seen) == n  # it stays
a.show(False); until(lambda: w.s["plate"]["parent"] == "plate_at"); assert w.s["plate"]["position"] == v(0, 0, 0) and not w.s["plate"]["active"]
hall(scale=2.); w.s["plate"]["parent"] = "Root"; a.step(); assert abs(w.s["plate"]["position"]["y"] - 2 - 2 * altar.TALL) < 1e-6  # made larger
hall(None); w.s["plate"]["parent"] = "Root"; a.step(); assert w.s["plate"]["position"]["y"] == 6 and abs(w.s["plate"]["rotation"]["x"]) < 1e-6  # no ground
hall(); w.s["plate"]["parent"] = "Root"; w.during = lambda: w.s["plate"].update(parent="hand"); a.step(); assert len(w.seen) == 1; w.during = lambda: None; a.step(); w.s["plate"]["parent"] = "Root"; a.step(); assert abs(w.s["plate"]["position"]["y"] - 2 - altar.TALL) < 1e-6  # caught in the fall, and dropped again
a.show(True); assert w.s["plate"]["parent"] == "plate_at" and w.s["plate"]["active"]; a.home()
assert altar.name("Soul").startswith("Soul") and altar.name("Soul") != "Soul"  # so Plate.find() takes it for a part of her, wherever it stands

# built with its pictures, or else of copper
def built(call):
    made = []; w.call = call
    plate.build(w, lambda a: altar.vec(*a), lambda *a: a, lambda i, *a, **k: made.append(i) or i, lambda s, i, *a, **k: made.append(i), [], "x", (0, 0, 0)); return made
made = built(lambda tool, **a: {"url": "local://x/" + a["path"]}); assert {f"altar_{k}" for k in (*altar.PARTS, *altar.HIDDEN)} | {"rim_m", "altar"} <= set(made) and "dish" not in made and "plate_grab" in made and "plate_box" in made and len(made) == len(set(made))
def no(tool, **a): raise OSError("no")
made = built(no); assert "dish" in made and "rim_m" in made and not [k for k in made if k.startswith("altar")]
print("ok: the pedestal")
