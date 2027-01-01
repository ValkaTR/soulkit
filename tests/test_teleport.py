"""teleport.py and flash.py: which words are a wish to be elsewhere, which place is meant, and how she gets there. No Resonite."""
import standin
import json, math, pathlib, sys, tempfile, threading, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import avatar, character, contact, flash, keeper, live, teleport as T, tongue

E = tongue.family("en").teleport
for t, want in (("телепортируйся на спавн (hub)", "спавн hub"), ("телепортируйся к ёлке", "ёлке"), ("телепортируйся в ангар", "ангар"), ("телепортируйся на спавн старого острова", "спавн старого острова"), ("Камень, телепортируйся на вышку!", "вышку"),
                ("телепортируйся к зеркалу на старом острове", "зеркалу на старом острове"), ("телепортируйся к палаткам", "палаткам"), ("Телепортируйся, пожалуйста, ко мне", T.HERE), ("телепортируйся сюда", T.HERE), ("телепорт ко мне", T.HERE), ("Камень, телепорт ко мне!", T.HERE), ("телепортируй ко мне", T.HERE), ("телепорт на спавн", "спавн"), ("телепорт к новогодней ёлке", "новогодней ёлке"), ("тп ко мне", T.HERE), ("тп к ёлке", "ёлке"), ("можешь телепортироваться к фонтану?", "фонтану"),
                ("Flint, teleport to the Christmas tree please", "Christmas tree"), ("can you teleport to me?", T.HERE), ("teleport to the mirror on the old island", "mirror on the old island"), ("телепортируйся", ""),
                *((t, None) for t in ("телепорт сломался", "какой красивый телепорт", "телепорт на острове сегодня совсем не работает", "не телепортируйся к ёлке", "ты умеешь телепортироваться?", "хочу телепортироваться на остров", "I want to teleport to the tree", "how does teleport work", "don't teleport to the tree", "телепортируй меня к ёлке", "tp", "иди к ёлке", "привет"))):
    assert T.asked(t) == want and (E.asked(t) == want or tongue.RUSSIAN.search(t)), (t, T.asked(t), E.asked(t))
for t, want in (("Да, давай проверим телепортацию. Потелепортируйся туда-сюда.", True), ("телепортируйся туда и обратно", True), ("teleport back and forth", True), ("телепортируйся туда", False), ("не телепортируйся туда-сюда", False), ("телепортируйся к ёлке и обратно", False)):
    assert T.fro(t) == want and (E.fro(t) == want or tongue.RUSSIAN.search(t)), t
assert T.asked("потелепортируйся ко мне") == T.HERE and all(m.ways(w) for m in (T, E) for w in m.ASIDE) and T.asked("не потелепортируйся") is None
# a way instead of a place
for t, want in (("Привет, продемонстрируй, пожалуйста, телепортацию. Телепортируйся влево на пару метров.", [("left", 2)]), ("телепортируйся на 5 метров вправо", [("right", 5)]), ("телепортируйся вперёд", [("ahead", 2)]), ("телепортируйся поближе", [("near", 2)]), ("телепортируйся назад на три шага", [("back", 2.1)]),
                ("телепортируйся влево на два метра и вперёд на метр", [("left", 2), ("ahead", 1)]), ("телепортируйся чуть правее", [("right", 1)]), ("телепортируйся в сторону", [("away", 2)]), ("телепортируйся на 1000 метров вперед", [("ahead", T.FARTHEST)]), ("телепортируйся ещё на полтора метра назад", [("back", 1.5)]),
                ("teleport two meters to the left", [("left", 2)]), ("teleport to the right please", [("right", 2)]), ("teleport a bit closer", [("near", 1)]), ("teleport back half a meter", [("back", .5)]),
                ("телепортируйся на 5 метров на север", [("north", 5)]), ("телепортируйся на северо-восток на три метра", [("north-east", 3)]), ("телепортируйся два метра на юго-запад и метр влево", [("south-west", 2), ("left", 1)]), ("teleport 5 meters north", [("north", 5)]), ("teleport south west by 3 meters", [("south-west", 3)]), ("телепортируйся к северу от ёлки", []), ("телепортируйся на северный полюс", []),
                *((t, []) for t in ("телепортируйся на левый берег", "телепортируйся обратно к ёлке", "телепортируйся прямо к ёлке", "телепортируйся слева от ёлки", "teleport back to the tree", "teleport right now to the tree", "телепортируйся ко мне", "teleport to me"))):
    for m in (T, E) if not tongue.RUSSIAN.search(t) else (T,): got = m.ways(m.asked(t)); assert [(w, round(n, 2)) for w, n in got] == want, (t, got)
assert T.asked("телепортируйся куда-нибудь") == T.asked("teleport somewhere") == E.asked("teleport somewhere") == T.ANY and T.find(T.ANY, []) is T.SPAWN
P = lambda name, about="", at=(0, 0, 0), **m: {"place": name, "phrase": "", "about": about, "world": "Дом", **dict(zip("xyz", at)), "wide": False, "secret": False, **m}
K = [P("новогодняя ёлка"), P("зелёный ангар"), P("Старый остров"), P("спавн старого острова"), P("вышка"), P("зеркало"), P("первые палатки")]
name = lambda goal, among=K: (T.find(goal, among) or {}).get("place")
for goal, want in (("спавн hub", "спавн"), ("хаб", "спавн"), ("ёлке", "новогодняя ёлка"), ("ангар", "зелёный ангар"), ("спавн старого острова", "спавн старого острова"), ("вышку", "вышка"), ("зеркалу на старом острове", "зеркало"), ("палаткам", "первые палатки"), ("старый остров", "Старый остров"), ("церкви на старом острове", None), ("", None)):
    assert name(goal) == want, (goal, name(goal))
assert name("спавн старого острова", [k for k in K if "спавн" not in k["place"]]) is None, "neither the island nor the usual spawn: that would be the wrong place"
assert name("спавн", [P("спавн")]) == "спавн" and T.find("спавн", [P("спавн")]) is not T.SPAWN and T.find("спавн", K) is T.SPAWN
assert E.find("christmas tree", [P("Christmas tree")]) and E.find("spawn", []) is E.SPAWN and "Christmas tree" in E.told("tower", None, [P("Christmas tree")]) and "спавн" in T.told("", None, [])


class World:
    """A floor at height 2, a spawn, and whoever is moved."""
    name, lost, area, floor, wall = "Дом", False, True, 2.0, None  # wall: how far away one stands, whichever way she goes
    def __init__(self): self.at, self.done, self.held = {"me": [5, 2, 5, 0.0], "panel": [6, 3, 5, 0.0], "sp": [1, 2, 1, 0.0], "H": [5, 3.6, 5, 0.0], "R2": [9, 2, 9, 0.0], "H2": [9, 3.6, 9, 90.0]}, [], False
    turned = 0  # the world keeps its visitors in a slot turned so far
    def set(self, i, **m): self.done.append(("set", i, m))
    def call(self, tool, **a):
        a.pop("world", None); self.done.append((tool, a))
        if tool == "run_batch":
            for o in a["ops"]: o["tool"] == "update_slot" and o["args"]["id"] in self.at and self.call("update_slot", **o["args"]); o["tool"] == "reflect_set" and self.globally(**o["args"])
            return {}
        if tool == "get_slot": return {"name": "Holder" if self.held and a["id"] == "parent" else "workspace", "parent": "parent"}
        if tool == "find_components": return {"matches": [{"id": "area", "slot": "sp"}] if self.area else []}
        if tool == "get_component": return {"slot": {"$ref": "sp"}}
        if tool == "reflect_get": return {"value": True}
        if tool == "raycast" and not a["direction"]["y"]: return {"hits": [{"point": {k: a["origin"][k] + a["direction"][k] * self.wall for k in "xyz"}, "normal": {"y": 0}, "path": "Root/wall"}] if self.wall is not None and self.wall <= a["maxDistance"] else []}
        if tool == "raycast": return {"hits": [{"point": {"y": 3.5}, "normal": {"y": 1}, "path": "Root/User X/hat"}] + ([{"point": {"y": self.floor}, "normal": {"y": 1}, "path": "Root/floor"}] if self.floor is not None and a["direction"]["y"] else [])}
        if tool == "ls": return {"children": [{"name": "Head", "id": "H2" if a["id"] == "R2" else "H"}]}
        if tool == "bulk_build": self.spec = a["spec"]; return {"ids": {i: i for s in a["spec"]["slots"] for i in (s["id"], *(c["id"] for c in s.get("components", ())))}}
        if tool == "update_slot":
            assert not (self.turned and a["id"] == "me"), "there these would be places in the slot, and not in the world"
            x = self.at[a["id"]]; x[:3] = [a["position"][k] for k in "xyz"]
            if "rotation" in a: x[3] = avatar.heading(a["rotation"])
            return {}
        if tool == "get_slot_transform":
            x, y, z, r = self.at[a["id"]]; r = math.radians(r) / 2; g = {"position": {"x": x, "y": y, "z": z}, "rotation": {"x": 0, "y": math.sin(r), "z": 0, "w": math.cos(r)}}
            return {"global": g, "local": {**g, "position": {"x": 0, "y": 0, "z": 0}} if self.held or self.turned and a["id"] == "me" else g}
        return {}
    def globally(self, target, path, value):
        if path == "GlobalPosition": self.at[target][:3] = [value[k] for k in "xyz"]
        if path == "GlobalRotation": self.at[target][3] = avatar.heading(value)
w = World(); at = lambda i: [round(v, 2) for v in w.at[i][:3]]
assert T.place(w.call, P("ёлка", at=(3, 3.6, 4))) == {"x": 3, "y": 2.0, "z": 4} and T.place(w.call, T.SPAWN) == {"x": 1, "y": 2.0, "z": 1}, "on the ground, and not on somebody's hat"
w.floor = None; assert T.place(w.call, P("ёлка", at=(3, 3.6, 4)))["y"] == 3.6 - T.HEAD and T.place(w.call, T.SPAWN)["y"] == 2; w.area = False; assert T.place(w.call, T.SPAWN) is None; w.floor, w.area = 2.0, True
# where the floor comes a moment later he is lifted back
T.WATCH = 1; w.at["me"][1] = -4; assert T.hold(w.call, "me", {"x": 5, "y": 2, "z": 5}) == 1 and at("me") == [5, 2.05, 5]; T.WATCH = 0

# --- live.py: what is not known, or in somebody's hands, stays
flash.LEAD, flash.GAP, flash.LASTS = 0, 0, .02; flash.RINGS_OUT = .01; flash.SOUNDS = pathlib.Path(tempfile.mkdtemp())
L = live.Life.__new__(live.Life); L.w, L.ids, L.growth, L.asleep, L.isk = w, {"root": "it"}, None, False, types.SimpleNamespace(cfg={})
A = avatar.Avatar.__new__(avatar.Avatar); A.w, A.id, A.beside, A.due = w, "me", threading.Lock(), False; A.neck = None; L.body = A
w.at["me"] = [5, 2, 5, 0.0]; host = live.Who("Host", "U-H", True); asker = {"rootSlot": {"$ref": "R2"}, "headPosition": {"x": 9, "y": 3.6, "z": 9}}
tree = [P("ёлка", at=(30, 3.6, 40))]; turns = []; L.turn_to = lambda who, exactly=False: turns.append((who, exactly))
out = L.leap("ёлке", host, asker, tree); assert "ёлка" in out and at("me") == [30, 2, 40], (out, w.at)
assert "не показал" in L.leap("вышку", host, asker, tree) and "«ёлка»" in L.leap("вышку", host, asker, tree) and at("me") == [30, 2, 40], (out, w.at)
assert "куда" in L.leap("", host, asker, tree); w.held = True; L.growth = types.SimpleNamespace(held=lambda: True, now=100); assert L.leap("ёлке", host, asker, tree) == T.HELD; w.held, L.growth = False, None
L.leap(T.HERE, host, asker, []); assert at("me") == [9 + live.AHEAD, 2, 9] and abs(abs(w.at["me"][3]) - 90) < .1 and w.at["me"][3] < 0, "in front of whoever calls, and looking at them"
w.at["me"] = [0, 2, 0, 0.0]; L.leap(tree[0]["place"], host, None, [], at=tree[0]); assert at("me") == [30, 2, 40], "a walk by himself: he knows the place already"
assert "спавн" in L.leap("спавн", host, asker, []) and at("me") == [1, 2, 1]
L.flesh = types.SimpleNamespace(home=pathlib.Path(tempfile.mkdtemp())); w.area = False; L.leap("спавн", host, asker, []); assert (L.flesh.home / "keeper_order").read_text() == "respawn"; w.area = True
# a way: left is where the person sees it, who stands north of him here; back is his own; a wall shortens it, and nobody goes where no floor is
A.neck = None; person = {"rootSlot": {"$ref": "R2"}, "headPosition": {"x": 0, "y": 3.6, "z": 10}}
def go(goal, turn=0.0): w.at["me"] = [0, 2, 0, turn]; return L.leap(goal, host, person, tree), at("me")
assert go("влево на пару метров")[1] == [2, 2, 0] and go("вправо на 3 метра", 77.0)[1] == [-3, 2, 0] and go("влево от себя", 0.0)[1] == [-2, 2, 0] and go("вперёд на метр", 90.0)[1] == [1, 2, 0] and go("назад", 90.0)[1] == [-2, 2, 0]
assert go("ближе на 20 метров")[1] == [0, 2, 9] and go("подальше")[1] == [0, 2, -2] and go("влево на два метра и ближе на метр")[1] == [2, 2, 1]
assert go("на 5 метров на север", 77.0)[1] == [0, 2, 5] and go("3 meters east")[1] == [3, 2, 0] and go("на юго-запад на 10 метров")[1] == [-7.07, 2, -7.07], "the same way for everybody, wherever they stand"
A.neck, w.done = "neck", []; turns.clear(); go("влево"); assert abs(w.at["me"][3] - math.degrees(math.atan2(-2, 10))) < .1 and turns == [(host, True)] and [o["args"]["value"] for t, a in w.done if t == "run_batch" for o in a["ops"] if o["tool"] == "reflect_set"] == [0, 0], "he arrives with his face to whoever asked"
turns.clear(); w.at["me"] = [0, 2, 0, 33.0]; L.leap("ёлке", host, person, tree); assert abs(w.at["me"][3] - 33) < .1 and not turns, "too far away to look at each other"; A.neck = None
w.wall = 2; said, there = go("влево на 5 метров"); assert there == [1.55, 2, 0] and "стена" in said and "влево на 5 метров" in said; w.wall = .5; said, there = go("влево"); assert there == [0, 2, 0] and "стена" in said and "остаёшься" in said; w.wall = None
w.floor = None; said, there = go("влево"); assert there == [0, 2, 0] and "пола" in said; w.floor = 2.0
# Soul, with her body and as the simple floating one
w.at["it"] = [0, 2, 0, 0.0]; L.body = types.SimpleNamespace(); L.leap("ёлке", host, asker, tree); assert at("it") == [30, 2, 40]; L.body = None; L.leap("ёлке", host, asker, tree); assert at("it") == [30, 3.5, 40]
# without the flash she goes all the same
real, live.flash.Flash = flash.Flash, lambda *a: 1 / 0; L.leap("спавн", host, asker, []); assert at("it") == [1, 3.5, 1]; live.flash.Flash = real

# --- the flash: every call names a thing that was built, and in the end all is dark
for n in ("teleport_in.wav",): (flash.SOUNDS / n).write_bytes(b"x")
assert flash.sound("out") == flash.sound("in") == flash.SOUNDS / "teleport_in.wav"; (flash.SOUNDS / "teleport_out.ogg").write_bytes(b"x"); assert flash.sound("out").suffix == ".ogg"
spec = flash.spec("x", {"out": (0, 0, 0), "in": (1, 0, 0)}, {"out": "u", "in": None}, 1); ids = {s["id"]: s["id"] for s in spec["slots"]}; parts = {c["id"] for s in spec["slots"] for c in s["components"]}; assert "out_play" in parts and "in_play" not in parts and json.dumps(spec)
flash.LASTS = 1.3; embers = [(1, 1, 1, .1)] * flash.EMBERS
for t in (0, .01, .3, .7, 1.1, 1.29): assert all(o["args"]["id"] in ids and all(v == v and abs(v) < 9 for k in ("position", "scale") for v in o["args"].get(k, {}).values()) for o in flash.frame(ids, "in", t, embers))
dark = flash.frame(ids, "in", 1.3, embers); assert not any(o["args"]["active"] for o in dark) and {o["args"]["id"] for o in dark} == {i for i in ids if i.startswith("in_")}

# --- keeper.py and contact.py: the same from the Contacts tab
home = pathlib.Path(tempfile.mkdtemp()) / "flint_ru"; home.mkdir(); (home.parent / "flint_en").mkdir()
(home / "places.json").write_text(json.dumps([{**P("ёлка", at=(30, 3.6, 40)), "at": "", "by": {"key": "host", "name": "V"}, "was": []}]))
k = keeper.Keeper.__new__(keeper.Keeper); k.pen, k.state, k.home, k.host, k.say, k.thread, there = threading.Lock(), {}, home, "U-H", lambda t: None, lambda f: f(), [{"id": "U-K", "isLocal": True, "rootSlot": {"$ref": "me"}}, {"id": "U-H", **asker}]
k.ask = lambda tool, **a: {"focusedWorld": "Дом"} if tool == "session_info" else {"users": there} if tool == "users" else sent.append(a["text"]) or {"sent": 1} if tool == "contact_send" else came.append(1) or {"joined": 1} if tool == "contact_join" else w.call(tool, **a)
k.asleep = True; sent, came = [], []; C = contact.Chat(k, "U-H", keeper.asked, keeper.YES, lambda: "")
def say(t): sent.clear(); C.obey("Text", t, 0); return sent[-1]
assert say("телепортируйся к ёлке").endswith("ёлка") and at("me") == [30, 2, 40] and say("teleport to spawn").endswith("spawn") and at("me") == [1, 2, 1]
assert "ёлка, спавн" in say("телепортируйся на вышку") and "Куда" in say("телепортируйся") and at("me") == [1, 2, 1]
assert say("телепортируйся ко мне") == contact.SAYS["ru"]["coming"] and at("me") == [10.7, 2, 9] and not came; there.pop(); say("телепортируйся ко мне"); assert came, "in another world: he comes over"
there.append({"id": "U-H", **person}); w.at["me"] = [0, 2, 0, 0.0]; assert say("телепортируйся влево на пару метров").endswith("влево на пару метров") and at("me") == [2, 2, 0]
w.held = True; assert say("телепортируйся на спавн") == contact.SAYS["ru"]["held"]
# a world that keeps its visitors in a turned slot (Morning Café): that is no hand, and he goes to places of the world
w.held, w.turned = False, 90; there[1] = {"id": "U-H", **asker}; assert say("телепорт ко мне") == contact.SAYS["ru"]["coming"] and at("me") == [10.7, 2, 9]
w.floor = None; w.at["R2"][1] = 1.5; assert say("телепорт ко мне") == contact.SAYS["ru"]["coming"] and at("me") == [10.7, 1.5, 9], "no floor is seen: as high as the host"; w.floor, w.at["R2"][1] = 2.0, 2
A.neck, L.body, L.w = None, A, w; out = L.leap("ёлке", host, asker, tree); assert "ёлка" in out and at("me") == [30, 2, 40], (out, w.at)
T.WATCH = 1; w.at["me"][1] = -4; assert T.hold(w.call, "me", {"x": 5, "y": 2, "z": 5}) == 1 and at("me") == [5, 2.05, 5]; T.WATCH = 0
# while his mind is awake it does the jump that was asked for in the Contacts tab, with the show; asleep, or when nobody takes the wish, the keeper does it
w.turned, k.asleep, keeper.PATIENCE = 0, False, 2; w.host = "U-H"; ask = w.call
w.call = lambda tool, **a: {"users": there} if tool == "users" else ask(tool, **a)
H = live.House.__new__(live.House); H.real, H.outside, H.life, H.moving, H.selves = True, True, L, False, {"ru": types.SimpleNamespace(home=home)}
L.w, L.body, A.w, A.neck, wish = w, A, w, None, home / keeper.LEAP; w.at["me"] = [0, 2, 0, 0.0]
assert not k.lend({"world": "Дом", "goal": T.HERE, "among": []}) and not wish.exists(), "nobody took it"
wish.write_text(json.dumps({"world": "Другой", "goal": T.HERE, "among": []})); H.summoned(); assert wish.exists() and at("me") == [0, 2, 0]; wish.unlink()
real_sleep = keeper.time.sleep; keeper.time = types.SimpleNamespace(sleep=lambda s: H.summoned()); turns.clear()
assert say("телепорт ко мне") == contact.SAYS["ru"]["coming"] and at("me") == [9 + live.AHEAD, 2, 9] and abs(abs(w.at["me"][3]) - 90) < .1 and turns and not wish.exists()
assert say("телепортируйся к ёлке").endswith("ёлка") and at("me") == [30, 2, 40] and say("телепорт на спавн").endswith("спавн") and at("me") == [1, 2, 1]

# a world in two parts: each Resonite switches off the one its user is not in. He goes over, as big as he is, before he looks for the ground
class Parts:
    """hub and island, each with a "Space" for its visitors; the floor is only seen in the part that is on."""
    scale = {"hub": 1, "island": .01}
    def __init__(self): self.up, self.size, self.at, self.entered = {"me": "hub space", "V": "island space", "hub space": "hub", "island space": "island", "hub": "zones", "island": "zones", "zones": "Root", "Root": None}, 1, {"x": 0, "y": 0, "z": 0}, []
    def on(self, i): return i not in ("hub space", "island space") or self.up["me"] == i
    def call(self, tool, **a):
        if tool == "get_slot": return {"name": "Space" if "space" in a["id"] else a["id"], "active": self.on(a["id"]), "parent": self.up[a["id"]]}
        if tool == "ls": return {"children": [{"id": k, "name": "Space" if "space" in k else k, "active": self.on(k)} for k, v in self.up.items() if v == a["id"]]}
        if tool == "get_slot_transform": return {"global": {"position": self.at, "rotation": {"w": 1}, "scale": self.size}}
        if tool == "reflect_get": return {"value": self.on(a["target"])}
        if tool == "raycast": return {"hits": [{"point": {"y": 1}, "normal": {"y": 1}}] if (a["origin"]["x"] > 50) == (self.up["me"] == "island space") and a["origin"]["x"] < 500 else []}
        for o in a["ops"]:
            m = o["args"]
            if o["tool"] == "update_slot": self.up["me"] = m["parentId"]; self.size = .01; self.entered.append(m["parentId"])
            elif m["path"] == "GlobalScale": self.size = m["value"]
z = Parts(); assert T.hidden(z.call, "V") == "island space" and T.reach(z.call, "me", "V") and z.up["me"] == "island space" and z.size == 1 and T.hidden(z.call, "V") is None and not T.reach(z.call, "me", "V")
z = Parts(); far, near, none = {"x": 99, "y": 0, "z": 0}, {"x": 1, "y": 0, "z": 0}, {"x": 999, "y": 0, "z": 0}
assert not T.reach(z.call, "me", at=near) and not z.entered and T.reach(z.call, "me", at=far) and z.up["me"] == "island space" and z.size == 1
assert not T.reach(z.call, "me", at=none) and z.up["me"] == "island space", "ground nowhere: he stays in his part"

# Ctrl+C: twice by a slip is once; while the diary is written it asks before it breaks off
import signal, time
def breaks(n, sig=signal.SIGINT):
    try: n(sig, None); return False
    except KeyboardInterrupt: return True
n = live.Night(); assert breaks(n) and not breaks(n) and not breaks(n) and not n.told
n.last -= 5; assert not breaks(n) and n.told and not breaks(n); n.last -= 5; assert not breaks(n, signal.SIGTERM); n.last -= 5; assert breaks(n)
n.told -= 60; n.last -= 60; assert not breaks(n)
print("ALL OK")
