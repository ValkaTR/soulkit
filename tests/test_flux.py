"""Checks the order in Claude's ProtoFlux without Resonite: the drawing, and that moving it never changes the logic."""
import standin
import pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import fluxkit, fluxlay

# --- the drawing: nothing lies on anything, wires run over no node, the same scheme always looks the same
def box(i, o, w, more):
    n = max(i, o, 1); body = 32 * n + more; top = body / 2 - 4
    return {"w": w, "h": body + 40, "ins": [top - body * (k + .5) / i for k in range(i)], "outs": [top - body * (k + .5) / o for k in range(o)]}
dice, total, over = random.Random(5), 0, 0
for _ in range(40):
    n, parts = dice.choice([1, 4, 9, 20, 32]), dice.choice([1, 2, 4]); B, W, G = {}, [], {}
    for i in range(n):
        lone = dice.random() < .4; B[i] = box(0 if lone else dice.randint(1, 4), dice.choice([1, 1, 2, 3]), dice.choice([128, 192, 320]) if lone else 128, dice.choice([0, 64]) if lone else 0); G.setdefault(i * parts // n, []).append(i)
        for q in range(len(B[i]["ins"]) if i else 0): a = dice.randrange(max(0, i - 8), i); W.append((a, dice.randrange(len(B[a]["outs"])), i, q))
    s = fluxlay.scheme(B, W, G); P = s["places"]; total += len(W); over += len(s["over"]); assert set(P) == set(B) and s["places"] == fluxlay.scheme(B, W, G)["places"]
    for a in B:
        for b in range(a): assert abs(P[a][0] - P[b][0]) >= (B[a]["w"] + B[b]["w"]) / 2 - .1 or abs(P[a][1] - P[b][1]) >= (B[a]["h"] + B[b]["h"]) / 2 - .1, "two nodes in one place"
    if parts == 1: assert all(P[a][0] < P[b][0] for a, _, b, _ in W), "signals run to the right"
assert total > 500 and over <= total * .01, (over, total)
loop = fluxlay.scheme({1: box(1, 1, 128, 0), 2: box(1, 1, 128, 0)}, [(1, 0, 2, 0), (2, 0, 1, 0)], {"g": [1, 2]}); assert len(loop["places"]) == 2  # a circle is no trouble

# --- in the world
KINDS = {"In<float>": ([], [], ["(self)"], 0), "Add": (["A", "B"], [], ["(self)"], 0), "Two": (["N"], [], ["X", "Y"], 0), "Do": (["V"], ["Next"], [], 1), "Seq": ([], [], [], 1), "ValueRelay<float>": (["Input"], [], ["(self)"], 0), "ContinuationRelay": ([], ["Next"], [], 1), "CallRelay": ([], ["OnTriggered"], [], 1), "ValueObjectInput<string>": ([], [], ["(self)"], 0)}
class World:
    def __init__(self): self.n, self.s, self.k, self.t, self.at, self.said, self.bad = 0, {}, {}, {}, {}, {}, None
    def slot(self, up=None): self.n += 1; i = f"IDA{self.n}"; self.s[i] = up; self.at[i] = {"position": {"x": 1, "y": 2, "z": 3}, "rotation": {"x": 0, "y": 0, "z": 0, "w": 1}, "scale": {"x": 1, "y": 1, "z": 1}}; return i
    def node(self, up, kind): s = self.slot(up); i = s.replace("A", "B"); self.k[i] = (s, kind); ins, imp, _, _ = KINDS[kind]; self.t[i] = {p: None for p in (*ins, *imp)}; return i
    def call(self, t, **a):
        i = a.get("id")
        if t == "get_slot": return {"children": [{"id": k} for k, up in self.s.items() if up == i], "components": [{"id": k, "type": "X"} for k, (s, _) in self.k.items() if s == i]}
        if t == "get_component": return {"slot": {"$ref": self.k[i][0]}}
        if t == "get_slot_transform": return {"global": self.at[i]}
        if t == "flux_ports":
            kind = self.k[i][1]; ins, imp, outs, op = KINDS[kind]
            def end(p):
                x = self.t[i].get(p)
                while x and a.get("resolveRelays") and "Relay" in self.k[x[0]][1]: x = next(iter(self.t[x[0]].values()))
                return x and {"$ref": x[0], "node": x[0], **({"member": x[1]} if x[1] else {})}
            lists = sorted(p for p in self.t[i] if "[" in p)
            return {"node": {"$ref": i, "type": kind}, "inputs": [{"port": p, "refType": "INodeValueOutput<float>", "valueType": "float", "target": end(p)} for p in ins], "impulses": [{"port": p, "refType": "INodeOperation", "target": end(p)} for p in (*imp, *lists)], "references": [], "globalRefs": [], "operations": [{}] * op, "outputs": [{"port": p} for p in outs]}
        if t == "flux_build": r = self.node(a["parentSlotId"], a["nodes"][0]["type"]); self.said[r] = a["nodes"][0].get("value"); return {"ids": {a["nodes"][0]["id"]: r}}
        if t == "flux_connect":
            if self.bad and self.bad(a): self.bad = None; raise RuntimeError("no")
            assert a["port"] in self.t[a["nodeId"]], a; self.t[a["nodeId"]][a["port"]] = (a["toId"], a.get("toMember"))
        if t == "edit_list": k = [p for p in self.t[i] if p.startswith(a["member"])]; self.t[i].update({f"{a['member']}[{len(k) + n}]": None for n in range(len(a["ops"]))})
        if t == "update_slot": self.at[i] = {k: a[k] for k in ("position", "rotation", "scale")}
        if t == "destroy": self.s.pop(i); self.k = {k: v for k, v in self.k.items() if v[0] != i}
        return {}
def built():
    w = World(); g, h = w.slot(), w.slot(); far = w.node(g, "In<float>"); last = far; ids = [far]
    for _ in range(5): n = w.node(g, "Add"); w.t[n]["A"] = (last, None); w.t[n]["B"] = (w.node(g, "In<float>"), None); last = n; ids.append(n)
    two = w.node(g, "Two"); w.t[two]["N"] = (last, None); do = [w.node(h, "Do") for _ in range(3)]; seq = w.node(h, "Seq")
    end = w.node(g, "Add"); w.t[end]["A"] = (two, "Y"); w.t[end]["B"] = (far, None)
    for n, d in enumerate(do): fluxkit.grow(w, seq, f"Calls[{n}]"); w.t[seq][f"Calls[{n}]"] = (d, None); w.t[d]["V"] = (two, "XY"[n % 2])
    w.t[do[0]]["Next"] = (do[2], None); assert list(w.t[seq]) == ["Calls[0]", "Calls[1]", "Calls[2]"]
    return w, g, h
w, g, h = built(); before = fluxkit.logic(w, (g, h)); assert len(before) == 20, len(before)
r = fluxkit.arrange(w, {g: "Счёт", h: ""}, {"x": 0, "y": 1, "z": 5}, {"x": 0, "y": 1.6, "z": 0})
assert r["same"] and r["relays"] and fluxkit.logic(w, (g, h)) == before and sorted(filter(None, w.said.values())) == ["Счёт"] and r["high"] > .3
spots = [w.at[s]["position"] for s, _ in r["have"].values()]; assert all(abs(p["z"] - 2) < 1e-6 for p in spots) and min(p["y"] for p in spots) > -1.01  # flat, upright, above the given edge; seen from the parent
# something breaks on the way: everything as before, no relay stays
for k in range(3):
    w, g, h = built(); count = [0]
    def bad(a): count[0] += 1; return count[0] == k + 1
    w.bad = bad; r = fluxkit.arrange(w, {g: "", h: ""}, {"x": 0, "y": 1, "z": 5}); assert r["same"] and r["relays"] == 0 and not any("Relay" in v[1] for v in w.k.values()) and fluxkit.logic(w, (g, h)) == before
assert fluxkit.arrange(World(), {}, {"x": 0, "y": 0, "z": 0}) is None and fluxkit.full("ValueFieldDrive<float3>").startswith("FrooxEngine.") and fluxkit.full("If") == "If"
print("all right")

# --- in the world of somebody else a drive node may get two proxies, and may take the empty one
class Twins:
    """Drive nodes a and b: a has twins, b has not."""
    hosting = False

    def __init__(self): self.have, self.field, self.value, self.joined = {"a": ["p1", "p2"], "b": ["p3"]}, {"p1": None, "p2": "f1", "p3": "f2"}, {"na": "v", "nb": "u"}, []
    def call(self, tool, **a):
        if tool == "run_batch": return {"results": [{"result": self.call(o["tool"], **o["args"])} for o in a["ops"]]}
        if tool == "get_slot": return {"id": a["id"], "components": [{"id": "n" + a["id"], "type": "ValueFieldDrive<int>"}, *({"id": p, "type": "Proxy<int>"} for p in self.have[a["id"]])]}
        if tool == "get_component": i = a["id"]; return {"members": {"Drive": {"target": self.field[i] and {"$ref": self.field[i]}}} if i in self.field else {"Value": {"target": {"$ref": self.value[i]}}}}
        if tool == "destroy": self.have["a"].remove(a["id"]); return {}
        if tool == "update_component": self.joined.append((a["id"], a["members"]["Value"])); return {}
w_ = Twins(); assert fluxkit.untwin(w_, ["a", "b"]) == 1 and w_.have["a"] == ["p2"] and w_.joined == [("na", None), ("na", {"$ref": "v"})] and fluxkit.untwin(w_, ["a", "b"]) == 0
w_ = Twins(); fluxkit.LATER = .1, .2; fluxkit.settle(w_, ["a"]); fluxkit.settle(w_, ["b"])
import time
time.sleep(1.5); assert w_.have["a"] == ["p2"] and not fluxkit.waiting
w_ = Twins(); w_.hosting = True; fluxkit.settle(w_, ["a"]); time.sleep(1.5); assert w_.have["a"] == ["p2"]  # at home too: the twin is the guest's
print("TWINS OK")
