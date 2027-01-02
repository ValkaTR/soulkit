"""Checks the two panels that people take away one by one, and the zoom of the analyser, without Resonite: every wire of the plans ends somewhere, the number of letters is a good format, they are brought home before she goes, and the analyser comes when it is asked for."""
import pathlib, re, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent), str(pathlib.Path(__file__).resolve().parent)]
import standin
import panels as P, player, showing, tongue

assert P.count("Букв: 0 из 2000") == "'Букв: '0' из 2000'" and P.count(tongue.family("en").panels.COUNT) == "'Letters: '0' of 2000'"


class World:
    def __init__(self): self.n, self.calls, self.up = 0, [], {"pan": "side", "bub": "side", "metrics": "side"}

    def call(self, tool, **a):
        self.calls.append((tool, a))
        if tool == "attach_component": self.n += 1; return {"$ref": f"new{self.n}"}
        if tool == "get_slot_transform": return {"local": {"position": {"x": 1}, "rotation": {"w": 1}, "scale": {"x": .5}}}
        if tool == "get_slot": return {"parent": self.up[a["id"]]}
        if tool == "reflect_get": return {"value": {"$ref": f"{a['target']}.{a['path']}"}}

    def members(self, c, ids=False): return {"Value": {"id": f"{c}.Value", "value": {"x": 9}}}
    def set(self, c, **m): self.calls.append(("set", {"id": c, **m}))


w = World(); ids = {k: k for k in ("state", "pan", "bub", "pan_grab", "bub_grab", "msg", "bubble", "asked_t", "typed_v", "sheet_v", "count_w")}
p = P.plan(w, ids, lambda c, m: f"{c}.{m}"); have = [n["id"] for n in p.nodes]
assert len(have) == len(set(have)) and all(j["node"] in have and j["to"] in have for j in p.joins) and all(l[0] in have for l in p.links) and {"home_pan", "home_bub"} <= set(ids)
assert ("pan_w0", "Source", "IValue<string>", "msg.Content") in p.links and [s for _, s in p.slots] == ["pan", "side", "bub", "side"]

# before she goes: only what is away comes home
w.calls.clear(); P.home(w, ids); assert not any(t in ("update_slot", "set") for t, _ in w.calls)
w.up["bub"] = "Root"; P.home(w, ids); moved = [a for t, a in w.calls if t == "update_slot"]
assert len(moved) == 1 and moved[0]["id"] == "bub" and moved[0]["parentId"] == "side" and moved[0]["position"] == {"x": 9} and moved[0]["scale"] == {"x": .5} and any(t == "set" and a.get("Value") is False for t, a in w.calls)
# the board, as large as ValkaTR likes it, ends where the message begins, and the pedestal stands beyond it
import math, metrics, pathlib
put = {}; metrics.build(lambda sid, name, parent=None, pos=(0, 0, 0), scale=(1, 1, 1), turn=0, tip=0: put.update({sid: (pos, scale, turn)}), lambda *a: "bg", lambda *a: None, lambda *a, **k: None, lambda c: c, lambda *a: None, lambda *a, **k: None, True, [("Сон", [(1, "ночь")])], "Soul")
(x, y, z), (k, *_), turn = put["metrics"]; half = 900 * .0007 * k / 2; c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
near, far = (x + half * c, z - half * s), (x - half * c, z + half * s); assert 1.2 < 2 * half < 1.4 and math.dist(near, (-1.69, -.57)) < .15, near
at = re.search(r"\((-[\d.]+), plate\.FLOOR, (-[\d.]+)\)", pathlib.Path(P.__file__).with_name("live.py").read_text()); assert .7 < math.dist(far, (float(at[1]), float(at[2]))) < 1.1, far
P.home(w, {}); those = P.names("Soul"); assert len(set(those)) == len(P.ALL) == 3 and all("Soul" in x for x in those)

# the board with the numbers has a handle of its own, too, and nothing that scrolls
w.up["bub"] = "side"; ids |= {"metrics": "metrics", "metrics_grab": "metrics_grab"}; p = P.plan(w, ids, lambda c, m: f"{c}.{m}"); have = [n["id"] for n in p.nodes]
assert len(have) == len(set(have)) and all(j["node"] in have and j["to"] in have for j in p.joins) and ("metrics_grip", "Source", "FrooxEngine.IGrabbable", "metrics_grab") in p.links and "metrics_at" not in have
w.up["metrics"] = "Root"; w.calls.clear(); P.home(w, ids, ("metrics",)); assert [a["id"] for t, a in w.calls if t == "update_slot"] == ["metrics"]

# and both fly into the small button, if there is one
ids["mini"] = "mini"; ids.pop("fold", None); p = P.plan(w, ids, lambda c, m: f"{c}.{m}"); have = [n["id"] for n in p.nodes]; value = {n["id"]: n.get("value") for n in p.nodes}
assert ids["fold"] and len(have) == len(set(have)) and all(j["node"] in have and j["to"] in have for j in p.joins) and all(l[0] in have for l in p.links) and value["pan_tiny"] == {"x": .5 * P.TINY}
assert {("pan_shut_Scale_f", "Source", "IField<float3>", "pan.Scale_Field"), ("mini_open_Scale_f", "Source", "IField<float3>", "mini.Scale_Field")} <= set(p.links) and sum(j["port"] == "TaskStart" and "_shut_" in j["node"] for j in p.joins) == 5
# the zoom of the analyser: each number at its axis fits its step, and the bars touch each other
plan, wires = player.parts("x", 0, None, None, {}, "x", "room", (0, 0, 0), (0, 0, 0, 1), (1, 1, 1), room=True)
c = {x["id"]: x for s in plan["slots"] for x in s["components"]}
for n in (-2, -1, 1, 2):
    for k, v in enumerate(player.LADDER): assert float(c[f"w{n}_{k}"]["members"]["Value"].replace("−", "-")) == round(v * n / 2, 6)
assert all(abs(c[f"e{k}"]["members"]["Value"] * v - .5) < 1e-9 for k, v in enumerate(player.LADDER)) and list(player.LADDER) == sorted(player.LADDER)
assert all(c[f"bar{b}_rt"]["members"]["AnchorMax"]["x"] == c[f"bar{b + 1}_rt"]["members"]["AnchorMin"]["x"] == c[f"x{b}"]["members"]["Value"] for b in range(player.ALL - 1))

# what is stored is read by drives only through a relay, else they never hear of a change; the beat runs through all bars and ends with its stamp
stored = {"@" + i for i, x in c.items() if "StoredValue<" in x["type"]}
assert all(c[k]["members"].get("Index") not in stored for k in ("half", "gap", "dots", "word", "which1")) and not any(x["members"].get("V") in stored for i, x in c.items() if i.startswith("un"))
at, n = c["if"]["members"]["OnTrue"], 0
while at != "@stamp": at, n = c[at[1:]]["members"]["OnWritten"], n + 1
assert n == player.ALL // 4 and [x[0] for x in player.PACES] == ["HIGH", "MEDIUM", "LOW"] and player.DOTS == 1920

for words in ("Доставай анализатор.", "Нет, включи анализатор.", "вытащи анализатор", "анализатор доставай"): assert showing.WATCH.search(words), words
assert not showing.WATCH.search("Анализатор мне понравился") and tongue.family("en").showing.WATCH.search("bring the analyzer")
print("PANELS OK")
