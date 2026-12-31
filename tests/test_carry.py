"""Checks that her body returns under the part people grab, and that the shutter of the camera is wired alone. No Resonite needed."""
import standin
import pathlib, sys, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import live


class World:
    def __init__(self): self.parent, self.moved, self.built = "root", [], []
    def call(self, tool, **a):
        if tool == "get_slot": return {"parent": self.parent}
        if tool == "history": return {"undoStack": [{"description": "Grab Objects"}]}
        if tool == "update_slot": self.moved.append(a); self.parent = a["parentId"]
        if tool == "flux_build": return {"connections": [], "ids": {n["id"]: n["id"] for n in a["nodes"]}}
        if tool == "attach_component": self.built.append(a["members"]["Reference"]); return {"$ref": "r"}
    def set(self, *a, **k): pass


w = World(); L = live.Life.__new__(live.Life)
L.w, L.ids, L.body = w, {"root": "root"}, types.SimpleNamespace(id="body")
L.together(); assert not w.moved  # in place: nothing is touched
w.parent = "world"; L.together(); assert [(a["id"], a["parentId"]) for a in w.moved] == [("body", "root")]
L.together(); assert len(w.moved) == 1

live.wire(w, {"root": "root", "state": "state", "touch": "nose", "k100_b": "send"}, lambda c, m: f"{c}.{m}", [(live.SHOW, "shutter")])
assert "shutter" in w.built and not {"nose", "send"} & set(w.built), w.built
w.built.clear(); live.wire(w, {"root": "root", "state": "state", "touch": "nose", "skin_b": "skin", "back_b": "b", "forth_b": "f", "close_b": "c"}, lambda c, m: f"{c}.{m}"); assert {"nose", "skin"} <= set(w.built), w.built
print("CARRY OK")
