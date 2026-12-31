"""Checks the photos that come out of her camera against a pretend world: where they slide to, that nobody's photo is taken away, and that one that nobody wants is gone after a while."""
import standin
import math, pathlib, sys, tempfile, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import eyes, prints
from test_people import Who

v = lambda x, y, z: {"x": x, "y": y, "z": z}
prints.LOOK, prints.OUT = .02, .1


class World:
    def __init__(self): self.at, self.up, self.did, self.n, self.gone, self.fails = {}, {}, [], 0, [], ()
    def set(self, i, **m): self.did.append((i, m))
    def call(self, tool, world=True, **a):
        self.did.append((tool, a))
        if tool in self.fails: raise RuntimeError("no")
        if tool == "import_file": assert pathlib.Path(a["path"]).exists(); return {"url": "local://x"}
        if tool == "render_view": pathlib.Path(a["path"]).write_bytes(b"jpeg")
        if tool == "bulk_build":
            self.n += 1; id = f"p{self.n}"; self.at[id], self.up[id] = a["spec"]["slots"][0]["position"], "Root"
            return {"ids": {"print": id, **{c["id"]: f"{id}.{c['id']}" for c in a["spec"]["slots"][0]["components"]}}}
        if tool == "update_slot": self.at[a["id"]] = a["position"]
        if tool == "destroy": self.gone.append(a["id"]); del self.at[a["id"]]
        if a.get("id") == "cam": return {"global": CAM}
        if tool in ("get_slot", "get_slot_transform") and a["id"] in ("Root", "hand"): return {"name": {"Root": "Root", "hand": "Holder"}[a["id"]]}
        if tool in ("get_slot", "get_slot_transform") and a["id"] not in self.at: raise RuntimeError(f"{tool}: No element with RefID {a['id']}")
        if tool == "get_slot": return {"parent": self.up[a["id"]], "name": "photo"}
        if tool == "get_slot_transform": return {"global": {"position": self.at[a["id"]]}}
        return {}


CAM = {"position": v(1, 1.5, 2), "rotation": {"x": 0, "y": math.sqrt(.5), "z": 0, "w": math.sqrt(.5)}, "scale": v(2, 2, 2)}  # turned to +x, twice as large
file = pathlib.Path(tempfile.mkdtemp()) / "a.jpg"; file.write_bytes(b"jpeg")
def give(P, host=True): t = threading.Thread(target=P.give, args=(file, CAM, host), daemon=True); t.start(); time.sleep(.25); return t

w, waits = World(), [5]; P = prints.Prints(w, lambda: waits[0]); a = give(P)
one = w.at["p1"]; assert abs(one["y"] - (1.5 + 2 * prints.DOWN)) < 1e-9 and abs(one["x"] - 1.02) < 1e-6 and abs(one["z"] - 2) < 1e-6 and a.is_alive()  # below the camera, as large, and turned with it
ys = [m["position"]["y"] for t, m in w.did if t == "update_slot"]; assert ys == sorted(ys, reverse=True) and len(ys) > 2 and ("p1.show" in str([m for t, m in w.did if t == "run_batch"]))
b = give(P); two = w.at["p2"]; assert two["x"] < one["x"] - .005 and math.dist(one.values(), two.values()) < .05  # the next one lies before it
w.up["p1"] = "hand"; time.sleep(.06); assert not a.is_alive() and list(P.lying) == ["p2"]; w.at["p2"] = v(0, 0, 0); time.sleep(.06); assert not b.is_alive() and not P.lying and not w.gone  # taken, or moved: theirs for ever
c = give(P); assert w.at["p3"] == one and c.is_alive(); waits[0] = .001; time.sleep(.1); assert w.gone == ["p3"] and not c.is_alive() and not P.lying  # nobody wanted it
waits[0] = 0; d = give(P); time.sleep(.1); assert d.is_alive() and w.gone == ["p3"]; del w.at["p4"]; time.sleep(.06); assert not d.is_alive() and not P.lying  # it stays; and somebody has deleted it
give(P); give(P, False); assert [m for i, m in w.did if i == "p5.facts"][0].get("TakenBy", 1) == 1 and [m for i, m in w.did if i == "p6.facts"][0]["TakenBy"] is None  # not the host's photo if a guest took it

# from the camera: larger than hers, without the camera in it; and if it fails she has seen hers all the same
E = eyes.Eyes.__new__(eyes.Eyes); E.w = w = World(); E.ids = {"cam": "cam", "eye": "eye"}; E.prints = prints.Prints(w); E.develop(Who("ValkaTR", None, True)); time.sleep(.25)
r = next(a for t, a in w.did if t == "render_view"); assert (r["width"], r["height"]) == prints.SIZE and r["exclude"] == ["cam"] and "p1" in w.at
w.fails = "render_view",; E.develop(Who("ValkaTR", None, True)); w.fails = "bulk_build",; E.develop(Who("ValkaTR", None, True)); time.sleep(.1); assert w.n == 1
print("PRINTS OK")
