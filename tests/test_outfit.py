"""outfit.py: the sign above the head and the watch on the paw, without Resonite."""
import standin
import json, pathlib, re, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import outfit

C = "#111111", "#222222"
assert outfit.coloured("PipAI", C) == "<color=#111111>Pip</color><color=#222222>AI</color>" and outfit.coloured("Pip (AI)", C).endswith("<color=#222222> (AI)</color>")
assert outfit.coloured("<noparse=8>PipAI", C) == outfit.coloured("PipAI", C) and outfit.coloured("Кот", C) == "<color=#111111>Кот</color>" and outfit.COLOURS[0] in outfit.coloured("Pip", ["red"]) and outfit.coloured("AI", C).count("<color") == 1

home = pathlib.Path(tempfile.mkdtemp()); (home / "worn").mkdir(); assert outfit.load(home) == []
T = [1, 2, 3]
(home / "worn/worn.json").write_text(json.dumps([{"name": "часы", "file": "../watch.resonitepackage", "bone": "Left elbow", "position": T, "rotation": [0, 0, 0, 1], "scale": [4, 4, 4], "without": ["Mute (big)"]}]))


class World:
    """slots: {id: {"name", "up", "tag", "c": {type: id}}}"""
    def __init__(self): self.n, self.s, self.sets, self.lost = 0, {"Root": dict(name="Root", up=None, tag="", c={}), "Assets": dict(name="Assets", up="Root", tag="", c={})}, [], None
    def add(self, name, up, tag="", **c): self.n += 1; i = f"ID{self.n}"; self.s[i] = dict(name=name, up=up, tag=tag, c={t: f"{i}-{t}" for t in c}); return i
    def under(self, i, top): return i == top or i is not None and i in self.s and self.under(self.s[i]["up"], top)
    def set(self, i, **m): self.sets.append((i, m))
    def members(self, i): return {"Text": {"value": "<noparse=5>PipAI"}}
    def call(self, tool, **a):
        if tool == "ls": return {"children": [{"id": k, "name": s["name"]} for k, s in self.s.items() if s["up"] == a["id"]]}
        if tool == "find_slots": return {"matches": [{"id": k, "name": s["name"], "tag": s["tag"], "path": ""} for k, s in self.s.items() if self.under(k, a["rootId"]) and re.search(a.get("namePattern", "."), s["name"]) and re.search(a.get("tagPattern", ""), s["tag"])]}
        if tool == "find_components": return {"matches": [{"id": c, "type": t, "slotId": k} for k, s in self.s.items() if self.under(k, a["rootId"]) for t, c in s["c"].items() if re.search(a["typePattern"], t)]}
        if tool == "get_slot": return {"components": [{"id": c, "type": t} for t, c in self.s[a["id"]]["c"].items()]}
        if tool == "get_slot_transform": return {"global": {"position": dict.fromkeys("xyz", 0)}}
        if tool == "import_file": return {"url": "local://font"}
        if tool == "attach_component": self.s[a["slotId"]]["c"][a["type"]] = i = f"{a['slotId']}-{a['type']}"; return {"$ref": i}
        if tool == "import_package":
            assert pathlib.Path(a["path"]).parent == home / "worn", "only from her own folder"
            i = self.add("Watch", a["parentId"], Grabbable=1); self.add("Mute (big)", i); self.add("Time", i, UserTime=1, GetActiveUserSelf=1); self.add("Watch - Assets", "Assets"); return {"root": {"$ref": i}}
        if tool == "destroy": self.s = {k: s for k, s in self.s.items() if not self.under(k, a["id"])}; return {}
        if tool == "update_slot": self.s[a["id"]].update({k: a[k] for k in ("tag", "position", "persistent") if k in a}); return {}
        if tool in ("update_component", "edit_list"): self.sets.append((a["id"], a.get("members") or a["values"])); return {}
        raise AssertionError(tool)
named = lambda n: [k for k, s in w.s.items() if s["name"] == n]
me = types.SimpleNamespace(home=home, stem="Pip", tag="Pip (AI)", get=lambda k, d=None: list(C) if k == "tag_colors" else d)

# a body without an account: the watch sits on the paw, cannot be taken off, and asks whoever looks at it for the time
w = World(); root = w.add("Body", "Root"); bone = w.add("Left elbow", root); other = w.add("x", "Assets", tag="soulkit worn Kot"); old = w.add("x", "Assets", tag="soulkit worn Pip")
O = outfit.Outfit(w, types.SimpleNamespace(id=root), me, False, lambda: True); O.run(); i, = named("Watch")
assert O.on == root and w.s[i]["up"] == bone and w.s[i]["position"] == {"x": 1, "y": 2, "z": 3} and w.s[i]["persistent"] is False and not named("Mute (big)") and w.s[named("Watch - Assets")[0]]["tag"] == "soulkit worn Pip"
assert other in w.s and old not in w.s and any(m == {"Enabled": False} for _, m in w.sets) and any(m == {"User": {"$ref": f"{i}-LocalUser"}} for _, m in w.sets)

# a user of Resonite: waits for the avatar, paints the sign, asks nobody else for the time, and dresses again after a respawn
w = World(); root = w.add("User", "Root"); B = types.SimpleNamespace(id=root); O = outfit.Outfit(w, B, me, True, lambda: True); O.look(); assert O.on is None and not named("Watch")
sign = w.add("Name Badge", root, TextRenderer=1); w.add("Left elbow", root); O.look(); assert O.on == root and len(named("Watch")) == 1 and "LocalUser" not in w.s[named("Watch")[0]]["c"]
assert next(m for c, m in w.sets if c == f"{sign}-TextRenderer" and "Text" in m)["Text"] == outfit.coloured("PipAI", C); n = len(w.sets); O.look(); assert len(w.sets) == n
w.call("destroy", id=root); B.id = w.add("User", "Root"); w.add("Name Badge", B.id, TextRenderer=1); w.add("Left elbow", B.id); O.look(); assert O.on == B.id and len(named("Watch")) == len(named("Watch - Assets")) == 1
# an avatar without that bone: no watch, but the name all the same
w = World(); B.id = w.add("User", "Root"); w.add("Name Badge", B.id, TextRenderer=1); O = outfit.Outfit(w, B, me, True, lambda: True); [O.look() for _ in range(20)]; assert O.on == B.id and not named("Watch") and w.sets
print("OUTFIT OK")
