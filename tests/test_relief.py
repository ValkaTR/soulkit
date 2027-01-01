"""Checks without Resonite the relief of the panels: the mesh of a board is closed and looks outwards, every button gets its picture, and without pictures everything stays flat but works."""
import standin
import collections, contextlib, io, pathlib, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np
import relief

p, n, f = relief.slab(930, 400, 44, 46, 14)
assert np.allclose(p.max(0), (465, 200, 22)) and np.allclose(p.min(0), (-465, -200, -22)) and np.allclose(np.linalg.norm(n, axis=1), 1)
a, b, c = (p[f[:, k]] for k in range(3)); out = np.cross(b - a, c - a)
assert (out * n[f].sum(1)).sum(1).min() >= 0 and (out * (a + b + c)).sum(1).min() > -1e-6, "it looks outwards"
one = np.unique(p.round(4), axis=0, return_inverse=True)[1].ravel(); sides = collections.Counter((int(one[t[i]]), int(one[t[(i + 1) % 3]])) for t in f for i in range(3)); assert all(sides[y, x] == 1 == m for (x, y), m in sides.items()), "closed"
volume = (a * np.cross(b, c)).sum() / 6; assert .96 < volume / (930 * 400 * 44) < 1
data = relief.meshx(p, n, f); assert data.startswith(b"\x05MeshX\x08\0\0\0\x01\0\0\0") and len(data) < 30000 and data.endswith(f.astype("<i4").tobytes())

with tempfile.TemporaryDirectory() as d:
    for kind in ("raised", "sunk", "plain", "rim"):
        x = pathlib.Path(d) / f"{kind}.png"; relief.save(kind, x); assert x.read_bytes() == (relief.SIGNS / f"{kind}.png").read_bytes(), "python relief.py was forgotten"
mid = relief.SIDE // 2; g = {k: relief.draw(k)[0][:, mid] for k in ("raised", "sunk")}
rim = relief.draw("rim"); assert rim[1][mid, mid] == 0 and rim[1][10, mid] == 1 and rim[0][10, mid] < rim[0][-10, mid] and rim[1][40, mid] > .3 > rim[1][-40, mid], "the middle is open, the upper wall is dark and throws a shadow"
assert g["raised"][8] > g["raised"][mid] > g["raised"][-8] and g["sunk"][8] < g["sunk"][-8] <= g["sunk"][mid] and relief.draw("plain")[1][0, 0] == 0

I = relief.UIX + "Image"; brought = []
def plan(): return [{"id": "root", "components": []}] + [{"id": i, "components": [{"id": i + "_i", "type": I, "members": {"Tint": 1}}, *([{"id": i + "_b", "type": relief.UIX + "Button"}] if i == "press" else [])]} for i in ("press", "window", "other")]
def call(tool, world=None, path=None): assert pathlib.Path(path).stat().st_size; brought.append(path); return {"url": "local://" + pathlib.Path(path).name}
K = relief.Kit(types.SimpleNamespace(call=call)); s = plan(); K.dress(s, {"window_i": relief.SUNK}); look = lambda k: s[k]["components"][0]["members"].get("Sprite")
assert [look(1), look(2), look(3)] == ["@relief_raised", "@relief_sunk", None] and len(s[0]["components"]) == 4 and len({c["id"] for c in s[0]["components"]}) == 4
ids = {c["id"] for c in s[0]["components"]}; assert all(c["members"]["Texture"][1:] in ids for c in s[0]["components"] if c["type"] == "SpriteProvider")
kind, m = K.board(900, 300, 44); assert kind == "StaticMesh" and m["URL"].endswith(".meshx") and not pathlib.Path(brought[-1]).exists()
def broken(*a, **k): raise OSError("no")
with contextlib.redirect_stdout(io.StringIO()): K = relief.Kit(types.SimpleNamespace(call=broken)); s = plan(); K.dress(s, {}); kind, m = K.board(9, 3, 1)
assert s == plan() and (kind, m) == ("BoxMesh", {"Size": {"x": 9, "y": 3, "z": 1}})
print("RELIEF OK")
