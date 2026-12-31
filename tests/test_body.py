"""Checks her body against a pretend world: what her state looks like, that only changes are sent, hands and lips with her voice, turning, the ground, and the animation files."""
import standin
import math, pathlib, queue, struct, sys, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import body, live, mouth

rgb = lambda c: tuple(c["baseColor"][k] for k in "rgb")
cold, usual, warm = (rgb(body.look(.7, w, False)["lamp"]) for w in (.1, .6, 1))
assert cold[2] > cold[0] and usual == (1, .45, .12) and warm[1] > usual[1] and body.hue(-5) == body.hue(0) and body.hue(9) == body.hue(1)
low, high = body.look(.1, .6, False), body.look(1, .6, False)
assert rgb(high["glow"])[0] > 2 * rgb(low["glow"])[0] and high["size"]["x"] > low["size"]["x"] and not low["misty"] and body.look(.5, .6, True)["misty"] and body.look(.5, .95, False)["misty"]

v = lambda x, z: {"x": x, "y": 0, "z": z}
turn = lambda q: round(math.degrees(2 * math.atan2(q["y"], q["w"])))
assert turn(body.yaw(v(0, 0), v(0, 5))) == 0 and turn(body.yaw(v(0, 0), v(5, 0))) == 90 and turn(body.yaw(v(1, 1), v(-4, 1))) == -90
assert turn(body.yaw(v(0, 0), v(5, 0), body.yaw(v(0, 0), v(5, 0)))) == 0  # somebody has turned her whole place


class World:
    def __init__(self, broken=False): self.did, self.broken = [], broken
    def call(self, tool, world=True, **a):
        self.did.append((tool, a))
        if tool == "load_object": return {"root": {"$ref": "BODY"}}
        if tool == "import_file": return {"url": "local://" + pathlib.Path(a["path"]).name}
        if tool == "reflect_get": return {"value": {"$ref": "ME"}}
        if tool == "get_slot":
            kind = lambda t, n=1: [{"id": f"{t}{k}", "type": t} for k in range(n)]
            part = lambda name, *c: {"name": name, "id": name, "components": [x for y in c for x in y], "children": "..."}
            kids = [part("Motion", kind("Animator"), kind("StaticAnimationProvider", 2), kind("SmoothValue<floatQ>", 3)), part("Skin", kind("StaticTexture2D", 6)),
                    part("Mood", kind("SmoothValue<colorX>", 6), kind("SmoothValue<float3>"), [{"id": "turn", "type": "SmoothValue<floatQ>"}]),
                    part("Eye Manager", kind("EyeManager")), part("Mist emitter", kind("SphereEmitter")), part("Ring", kind("CircleEmitter")), part("Lips", kind("VisemeAnalyzer")), part("Mouth"), part("Booper"), part("DeguBody", kind("SkinnedMeshRenderer"))]
            return {**part("Soul Body"), "children": kids[1:] if self.broken else kids}
        if tool == "attach_component": return {"$ref": "MESH"}
        return {}
    def members(self, c, ids=False): return {"Value": {"target": {"$ref": "bone of " + c}}}
    def set(self, c, **m): self.did.append(("set", {"id": c, **m}))

if not body.FILE.exists():
    print("body: only the colours were tried, there is no saved avatar here"); sys.exit()
w = World(); B = body.Body(w)
assert ("set", {"id": "SkinnedMeshRenderer0", "Mesh": {"$ref": "MESH"}}) in w.did and (body.FILE.parent / "coat.meshx").exists()
# people can touch her anywhere: the shapes on her bones are switched on, ears and tail get some, and one button serves them all
real, w.call = w.call, lambda tool, **a: {"count": 2, "components": [{"id": "arm"}, {"id": "head"}]} if tool == "find_components" else World.call(w, tool, **a)
B.slots.update({k: k for k in ("CenteredRoot", "Ear2_L", "tail3.001", "tail1", "tailroot", "Tail fire")}); n = len(w.did); assert B.skin() == "MESH"
ops = next(a["ops"] for t, a in w.did[n:] if t == "run_batch"); assert {o["args"]["id"] for o in ops if o["tool"] == "update_component"} == {"arm", "head"} and {o["args"]["slotId"] for o in ops if o["tool"] == "attach_component"} == {"Ear2_L", "tail3.001", "tail1", "Tail fire"}
assert [a["slotId"] for t, a in w.did[n:] if t == "attach_component" and a["type"] == "TouchButton"] == ["CenteredRoot"]; w.call = real; del w.did[n:]
urls = {a["id"]: a["URL"] for t, a in w.did if t == "set" and "URL" in a}
assert urls["StaticAnimationProvider1"] == "local://talk.animx" and urls["StaticTexture2D1"] == "local://freckles.png" and "StaticTexture2D0" not in urls and len(urls) == 7
for u in urls.values(): assert (body.FILE.parent / u[8:]).exists(), u
binds = [[o["args"]["members"]["Value"] for o in a["ops"]] for t, a in w.did if t == "run_batch"]
assert binds == [[None] * 3, [{"$ref": f"bone of SmoothValue<floatQ>{k}"} for k in range(3)]]  # let go, then bind: in two steps
try: body.Body(b := World(True)); assert False
except KeyError: assert ("destroy", {"id": "BODY", "undoable": False}) in b.did  # nothing half-made stays behind

sent = lambda: [o["args"] for t, a in w.did if t == "run_batch" for o in a["ops"]]
state = {"energy": .7, "warmth": .6, "feeling": {"at": "old"}}
w.did.clear(); B.show(state, 100); assert len(sent()) == 7 and not B.shown["misty"]  # an old feeling makes no mist when she wakes up
w.did.clear(); B.show({**state, "energy": .7004}, 101); assert not sent()
B.show({**state, "feeling": {"at": "new"}}, 200); assert B.shown["misty"]; B.show({**state, "feeling": {"at": "new"}}, 200 + body.MIST_SECONDS + 1); assert not B.shown["misty"]
B.camera(True); assert rgb(B.shown["iris"])[0] > 1 > .1 > rgb(B.shown["iris"])[1]; B.camera(False); assert rgb(B.shown["iris"]) == body.AMBER
body.LOOK = {"home": body.FILE.parent, "fade": True}; B.show({**state, "warmth": .1}, 900); B.camera(False); assert rgb(B.shown["iris"])[0] < body.AMBER[0] / 4  # the sparks in his eyes go out while he feels bad
B.camera(True); assert rgb(B.shown["iris"]) == body.RED; B.show(state, 901); B.camera(False); assert rgb(B.shown["iris"]) == body.AMBER; body.LOOK = {}
w.did.clear(); B.talk(True, "p1"); B.talk(True, "p2"); B.talk(False); B.talk(False)
assert [a.get("Source", a.get("Clip"))["$ref"] for t, a in w.did] == ["p1", "StaticAnimationProvider1", "p2", "StaticAnimationProvider0"]

# the ground: not a head, not a wall
hit = lambda y, n, path: {"point": {"y": y}, "normal": {"y": n}, "path": path}
W = types.SimpleNamespace(call=lambda *a, **k: {"hits": [hit(1.5, 1, "Root/User Rava (ID1)/Head"), hit(1.1, .1, "Root/Wall"), hit(.22, .97, "Root/Snow"), hit(-.2, 1, "Root/Floor")]})
assert live.ground(W, 0, 2, 0, -.17) == .22 and live.ground(types.SimpleNamespace(call=lambda *a, **k: {"hits": []}), 0, 2, 0, -.17) == -.17

# somebody in front of her does not make her turn, somebody beside or behind her does, and then she faces them
B = body.Body.__new__(body.Body); B.shown, B.lock, B.parts = {}, __import__("threading").RLock(), {"turn": "t"}; B.w = types.SimpleNamespace(call=lambda *a, **k: None); at = lambda deg, base=None, still=120: (B.face(v(0, 0), v(2 * math.sin(math.radians(deg)), 2 * math.cos(math.radians(deg))), base, still), turn(B.shown["turn"]))[1]
assert at(20) == 20 and at(75) == 20 and at(-35) == 20 and at(85) == 85 and at(30) == 85 and at(-170) == -170 and at(140) == -170 and at(20) == 20  # the first time she turns in any case; over the back, too
assert at(40, still=0) == 40 and at(75, body.yaw(v(0, 0), v(5, 0))) == 40 and at(0, body.yaw(v(0, 0), v(5, 0))) == -90  # a touch; and when somebody has turned her whole place

# her voice moves her: on with the first sentence, off only after the last
moves, M = [], mouth.Mouth.__new__(mouth.Mouth)
M.w = types.SimpleNamespace(set=lambda *a, **k: None, call=lambda *a, **k: {"value": True})
M.rings, M.words = {}, {}; M.talk, M.ids, M.ready, M.busy, M.dead, M.moves = 0, {f"{k}{i}": f"{k}{i}" for k in ("clip", "player") for i in range(3)}, queue.Queue(), 2, False, lambda on, player=None: moves.append((on, player))
M.out = mouth.Players(M.w, M.ids); M.lock, M.closed = __import__("threading").Lock(), False
for i in range(2): M.ready.put((0, i, "u", .05))
__import__("threading").Thread(target=M.play, daemon=True).start(); time.sleep(1.4)
assert moves[:3] == [(True, "player0"), (True, "player1"), (False, None)], moves

for f in ("idle", "talk"):
    d = (body.FILE.parent / f"{f}.animx").read_bytes(); assert d[1:6] == b"AnimX" and struct.unpack_from("<i", d, 6)[0] == 1
print("body: ALL OK")
