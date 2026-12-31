"""«Стой здесь и никуда не уходи», somebody carries it off, «ты где был?»: see trail.py. No Resonite, no model."""
import standin
import json, pathlib, sys, tempfile, time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import live, roam, teleport, tongue, trail

for t in ("ты где был?", "Где ты был?", "где ты пропадал", "куда ты делся?", "как ты здесь оказался?", "кто тебя унёс?", "почему ты ушёл?", "я же просил тебя стоять там", "я же говорил никуда не уходить", "where were you?", "where have you been", "how did you get here?", "who took you?", "I told you to stay"): assert trail.ASKS.search(t), t
for t in ("где ты?", "где ёлка?", "ты был у ёлки?", "стой здесь и никуда не уходи", "кто тебя сделал?", "куда ты идёшь?", "where are you?", "where is Mila?"): assert not trail.ASKS.search(t), t
T, W = time.time() - 3600, "Дом"
v = lambda x, z=0: {"x": x, "y": 0, "z": z}
host, kot = {"key": "host", "name": "Host"}, {"key": "U-1", "name": "Kot"}
name, at = (lambda x: x["name"]), (lambda s: lambda: s)
home = pathlib.Path(tempfile.mkdtemp())
new = lambda: ([f.unlink() for f in (home / "logs").glob("trail.json")], trail.Trail(home))[1]

# asked to stay, carried off, put down
r = new(); r.add(trail.STAY, W, host, v(0), "у ёлки", T)
for i in range(60): assert r.see(kot, v(i), at("у ёлки" if not i else "у фонтана"), W, T + 60 + i) is None
assert r.see(None, v(59), at("у фонтана"), W, T + 120) is None  # only changing hands, perhaps
x = r.see(None, v(59), at("у фонтана"), W, T + 124); assert x["kind"] == trail.TAKEN and x["metres"] == 59 and x["was"] == "у ёлки" and x["spot"] == "у фонтана"
c = r.card("ты где был?", W, name, T + 900); assert all(s in c for s in ("Host просит тебя стоять у ёлки", "унесли", "Вот кто это сделал: Kot", "поставили у фонтана", "59 м", "это тебя унесли")) and c.index("просит") < c.index("Kot"), c
assert r.card("как дела?", W, name) == "" and "в другом мире, «Дом»" in r.card("ты где был?", "Кафе", name, T + 900)
# taken once more by the same one at once: still one way; by somebody else: another
r.see(kot, v(59), at(""), W, T + 130); r.see(kot, v(80), at(""), W, T + 140); r.see(None, v(80), at("у моста"), W, T + 150)
assert [x["kind"] for x in r.all] == [trail.STAY, trail.TAKEN] and r.all[-1]["metres"] == 80 and r.all[-1]["spot"] == "у моста"
r.see(kot, v(80), at(""), W, T + 500); r.see(host, v(95), at(""), W, T + 510); assert len(r.all) == 3; assert "держат до сих пор: Host" in r.card("ты где был?", W, name, T + 511)
# it is still known after a restart, and not when Kot wants to be forgotten
assert len(trail.Trail(home).all) == 3; trail.Trail(home).forget("U-1"); assert "Kot" not in r.card("ты где был?", W, name, T + 900) and "Kot" not in (home / "logs/trail.json").read_text()
# lifted and put back is nothing; and nothing has happened at all
r = new(); r.see(kot, v(0), at(""), W, T); r.see(kot, v(2), at(""), W, T + 5); assert r.see(None, v(1), at(""), W, T + 20) is None and not r.all
c = r.card("ты где был?", W, name); assert "никто тебя не уносил" in c
# by itself, and for somebody: then nobody says it was carried off against its will
r.add(trail.WENT, W, None, v(9), "в ангаре", T + 30); r.add(trail.SENT, W, kot, v(9), "", T + 60); c = r.card("ты где был?", W, name, T + 99); assert "в ангаре" in c and "просил вот кто: Kot" in c and "это тебя унесли" not in c
# old things and too many
assert "никто тебя не уносил" in r.card("ты где был?", W, name, T + trail.KEEPS + 99)
for i in range(60): r.add(trail.WENT, W, None, v(i), "", T + i)
assert len(r.all) == trail.MOST and r.card("ты где был?", W, name, T + 99).count("\n- ") == trail.SHOWN
# English
E = tongue.family("en").trail; e = E.Trail(home); e.all = []; (home / "logs/trail.json").unlink(); e.add(trail.STAY, W, host, v(0), "by the tree", T); e.see(kot, v(0), at("by the tree"), W, T + 9); e.see(kot, v(50), at(""), W, T + 20); e.see(None, v(50), at("by the lake"), W, T + 30)
c = e.card("where were you?", W, name, T + 99); assert "asks you to stay by the tree" in c and "who did it: Kot" in c and "by the lake" in c and not tongue.RUSSIAN.search(c), c

# in her life: whose hand it is, seen from what she hangs in
L = live.Life.__new__(live.Life); L.trail, L.bearer, L.body, L.ids = new(), (None, None), None, {"root": "ME"}
up, where = {"ME": "Root"}, [0]
class World:
    name = W
    def call(self, tool, **a):
        if tool == "get_slot": return {"name": a["id"], "parent": {"Holder": "KOT", "KOT": "Root", **up}.get(a["id"])}
        if tool == "get_slot_transform": return {"global": {"position": v(where[0])}}
        if tool == "users": return {"users": [{"id": "U-1", "name": "Kot", "isLocal": False, "rootSlot": {"$ref": "KOT"}}]}
L.w = World(); L.spotted = lambda pos: "у ёлки" if pos["x"] < 5 else ""
L.isk = type("I", (), {"people": type("P", (), {"key": staticmethod(lambda w: w.uid)})})
L.trace(); up["ME"] = "Holder"; L.trace(); assert L.trail.hold["who"] == {"key": "U-1", "name": "Kot"}
where[0] = 40; L.trace(); up["ME"] = "Root"; L.trail.hold["last"] -= 9; L.trace(); assert L.trail.all[-1]["metres"] == 40 and L.trail.all[-1]["was"] == "у ёлки"
L.notes(trail.STAY, live.Who("Kot", "U-1", False)); assert L.trail.all[-1]["kind"] == trail.STAY
print("TRAIL OK")
