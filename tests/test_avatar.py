"""The other kind of body: she is a real user of Resonite. The host is a guest there, known by the id; the panel stands beside her; her voice goes into the sound device. No Resonite, no sound."""
import standin
import json, math, pathlib, queue, sys, tempfile, threading, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import avatar, caretaker, character, listen, live, mouth, trouble

character.choose("soul_ru")
P = lambda x, y, z: {"x": x, "y": y, "z": z}
HOST, ME = "U-Host", "U-Me"
user = lambda name, id, root, head, local=False: {"name": name, "id": id, "isHost": local, "isLocal": local, "present": True, "rootSlot": {"$ref": root}, "headPosition": head}


class World(live.World):
    """The real World over a stand-in for the mod."""
    name, hosting = "Me Home", True

    def __init__(self, host=HOST):
        self.finding, self.host, self.done, self.root, self.angles = threading.Lock(), host, [], "R1", [0.0, 40.0]
        self.people = [user("Host", HOST, "R2", P(3, 1.6, 1)), user("Guest", "U-Guest", "R3", P(-9, 1.6, 1))]
        self.fields = {"AccessLevel": "Private", "Engine.Cloud.Contacts.contacts": [{"key": HOST}, {"key": "U-Resonite"}]}

    def ask(self, tool, **a):
        a.pop("world", None)
        self.done.append((tool, a))
        match tool:
            case "users": return {"users": [user("Me", ME, self.root, P(1, 1.6, 1), True), *self.people]}
            case "ls": return {"children": [{"name": "Head", "id": "H"}]}
            case "find_slots": return {"matches": [{"name": n, "id": f"{self.root}{n}{d}", "path": "a/" * d + n} for n in avatar.PARTS for d in ((5, 1) if n == "Head" else (4,))]}
            case "find_components": return {"matches": [{"id": "neck"}]}
            case "get_slot": return {"id": a["id"], "name": "x", "components": [{"type": "TouchButton", "id": "nose"}]}
            case "get_slot_transform": return {"global": {"position": P(1, .5, 1), "rotation": dict(x=0, y=1, z=0, w=0), "scale": P(1, 1, 1)}}
            case "raycast": return {"hits": []}
            case "bulk_build":
                self.slots = a["spec"]["slots"]
                return {"ids": {k: k for s in self.slots for k in (s["id"], *(c["id"] for c in s["components"]))}}
            case "flux_build": self.nodes = a["nodes"]; return {"ids": {n["id"]: n["id"] for n in a["nodes"]}, "connections": [{"connected": True}]}
            case "get_component": return {"members": {k: {"id": f"{a['id']}.{k}", "$ref": "editor"} for k in ("Value", "Reference", "Editor")}}
            case "attach_component": return {"$ref": "new"}
            case "reflect_get": return {"value": self.angles["vertical" in a["path"]] if a["target"] == "neck" else self.fields[a["path"][6:]]}
            case "reflect_set": self.fields[a["path"][6:]] = a["value"]
            case "run_batch":
                for op in a["ops"]:
                    if op["tool"] == "reflect_set":
                        self.angles["vertical" in op["args"]["path"]] = op["args"]["value"]
                return {"results": []}
        return {}


# --- who is who: she is nobody in the list, and the host is a guest whom Resonite knows by the id
w = World()
us = w.call("users")["users"]
assert [(u["id"], u["isLocal"]) for u in us] == [(HOST, True), ("U-Guest", False)] and w.myself()["id"] == ME and w.myself()["isLocal"]
assert not any(u["isLocal"] for u in World("").call("users")["users"]), "without host_id nobody is the host"
old = World(None); assert [u["isLocal"] for u in old.call("users")["users"]] == [True, False, False] and old.myself()["id"] == ME
E = live.Ears.__new__(live.Ears); E.w, E.host_name = w, "ValkaTR"
who = lambda name, uid, local=False: E.who([{"value": v} for v in (name, uid, local)])
assert who("Host", HOST).host and not who("ValkaTR", "U-Fake").host and who("ValkaTR", "U-Fake").uid == "U-Fake" and not who("Me", ME, True).host and who("Me", ME, True).uid is None and not who(None, None).host
E.w = old; assert who("x", ME, True).host and who(None, None).host and not who("Host", HOST).host

# --- her head
A = avatar.Avatar(w); assert A.user and A.id == "R1" and A.slots["Head"] == "R1Head5" and A.nose() == "nose"
A.face(P(0, 0, 0), P(3, 1.6, 1))
for _ in range(100):
    if not A.turning: break
    time.sleep(.02)
assert abs((w.angles[0] + 180 - 90 + 180) % 360 - 180) < .1 and abs(w.angles[1]) < .1, w.angles  # to the east, though her body stands to the south
assert avatar.way(P(0, 1, 0), P(0, 1, .1)) is None and avatar.way(P(0, 1, 0), P(0, 9, 1))[1] == -50
n = len(w.done); A.fresh(); assert [t for t, _ in w.done[n:]] == ["users"]; w.root = "R9"; A.fresh(); assert A.id == "R9" and A.slots["Hips"] == "R9Hips4"; w.root = "R1"; A.fresh()

# --- the panel stands beside her, towards the host; nothing sounds from it, and nothing of hers is moved or removed
ids, own = live.build(w, ears=True, dish=True, user=A)
slot = {s["id"]: s for s in w.slots}
assert own is A and slot["root"]["position"] == P(1, .5, 1) and abs(slot["root"]["rotation"]["y"] - math.sin(math.radians(45))) < 1e-6 and slot["side"]["parent"] == "@root" and slot["side"]["scale"] == P(1, 1, 1) and slot["little"]["parent"] == "@root"
assert not any(k.startswith(("player", "clip", "sound")) for k in ids) and slot["tag"]["parent"] == "@side" and slot["pan"]["position"]["x"] * slot["bub"]["position"]["x"] < 0 and ids["touch"] == "nose" and any(n["id"] == "boop_ev" for n in w.nodes)
assert not any(t in ("destroy", "update_slot") and a.get("id") in ("R1", "R2", "R3") for t, a in w.done)
A.nose = lambda: None; ids, _ = live.build(w, ears=True, user=A); assert "touch" not in ids and not any(n["id"] == "boop_ev" for n in w.nodes); del A.nose

# --- his whole body can be pressed, twice for the small button, and is the handle to carry him by; the seat is that of the avatar
A.fresh(); w.done.clear(); w.seat = [{"type": "AvatarAnchor", "id": "anchor"}]
ask = w.ask
def seated(tool, **a):
    if tool == "call_method" and a["method"] == "Duplicate": w.done.append((tool, a)); return {"returned": {"$ref": "own"}}
    if tool != "get_slot" or "Booper" in a["id"]: return ask(tool, **a)
    w.done.append((tool, a))
    kids = {"own": [{"id": "ownAnchor", "name": "Anchor"}], w.root: [{"id": "stale", "name": avatar.HANDLE}, {"id": "x", "name": "Avatar"}]} if a["depth"] else {}
    return {"id": a["id"], "name": "x", "children": kids.get(a["id"], []), "components": [{"type": "AvatarAnchor", "id": "copied"}] if a["id"] == "ownAnchor" else w.seat if "Anchor" in a["id"] else [{"type": "Grabbable", "id": "g"}]}
w.ask = seated; ids, _ = live.build(w, ears=True, user=A); did = [(t, a) for t, a in w.done if t in ("attach_component", "update_slot", "update_component")]
added = {(a["type"], a["slotId"]) for t, a in did if t == "attach_component"}
assert {a["id"] for t, a in did if t == "update_component" and a["members"].get("ActiveUserFilter") == "ExcludeActiveUser"} == {"nose", "new"}, "he cannot press himself"
assert {("TouchButton", "R1CenteredRoot4"), ("GrabInstancer", "R1CenteredRoot4"), ("ButtonValueShift<int>", "R1CenteredRoot4")} <= added and ids["skin_b"] == "new" and "pats" in ids and any(n["id"] == f"k{live.TOUCH}_ev" for n in w.nodes), added
assert any(t == "update_component" and str(a["members"].get("Template")) in ("own", "{'$ref': 'own'}") and a["members"]["Physical"] is False for t, a in did) and ("update_slot", {"id": "R1Collider - Grab Proxy4", "active": False}) in did
assert any(t == "call_method" and a["target"] == "R1Grabbable4" and a["args"] == [{"$ref": "R1"}, False] for t, a in w.done) and ("destroy", {"id": "stale", "undoable": False}) in w.done
seat = next(a["members"] for t, a in did if t == "update_component" and a["id"] == "copied"); assert seat["PositionNode"] == seat["RotationNode"] == seat["RestoreNode"] == "Root" and seat["MinScale"] == seat["MaxScale"] == 1 and seat["TransformRestoreMode"] == "Reference", seat
assert all(any(t == "update_slot" and a["id"] == i and a["position"] == P(0, 0, 0) and a["scale"] == P(1, 1, 1) and a["rotation"]["w"] == 1 for t, a in did) for i in ("own", "ownAnchor")) and not any(a.get("id") == "anchor" for t, a in did), "that of the avatar stays as it is"
keep = A.slots; A.slots = {k: v for k, v in keep.items() if k != "Anchor"}; assert not A.handle()
A.slots = {"Hips": "x", "Booper": "R1"}; assert A.skin() is None and not A.handle(); ids2 = {}; A.nose = lambda: None; assert live.senses(w, ids2, A) == [] and not ids2; del A.nose; A.slots = keep
# a new avatar after a respawn is wired once, into the same counters
F = live.Life.__new__(live.Life); F.w, F.body, F.ids, F.felt = w, A, ids, "R1CenteredRoot4"; A.follow = lambda thing: None; turns = []; F.turn_to = turns.append; w.nodes = None; F.together(); assert w.nodes is None
w.root = "R7"; pats = ids["pats"]; F.together(); assert A.due and len(turns) == 1 and turns[0].host and F.felt == "R7CenteredRoot4" and ids["pats"] == pats and {"boop_ev", f"k{live.TOUCH}_1_ev"} <= {n["id"] for n in w.nodes} and not any("get_slot" == t and "R1Center" in a["id"] for t, a in w.done[-30:]), [n["id"] for n in w.nodes]
w.nodes = None; F.together(); assert w.nodes is None; w.root = "R1"; A.fresh(); del A.follow; w.ask = ask
# --- some time after he was picked up or set down his size is looked at, and not before
class Held:
    """He was looking down at himself, ten times around, when somebody took him."""
    lost, parent, hand, root, look = False, "Users", 0, 30.0, {"_horizontalAngle": 3690.0, "_verticalAngle": 89.0}
    def call(self, tool, **a):
        if tool == "reflect_get": return {"value": {"$ref": self.parent} if a["path"] == "Parent" else self.look[a["path"]]}
        if tool == "get_slot_transform": h = math.radians(self.root) / 2; return {"local": {"position": P(0, 0, 0)}, "global": {"position": P(self.hand, 0, 0), "rotation": {"x": 0, "y": math.sin(h), "z": 0, "w": math.cos(h)}}}
        if tool == "get_slot": return {"name": "Holder" if a["id"] == "seat" else "x", "parent": {"R1": self.parent, "seat": "seat"}.get(a["id"])}
        if tool == "users": return {"users": []}
        assert tool == "run_batch", tool
        for o in a["ops"]:
            if o["tool"] == "update_slot": self.root = avatar.heading(o["args"]["rotation"])
            else: self.look = {**self.look, o["args"]["path"]: o["args"]["value"]}
C = avatar.Avatar.__new__(avatar.Avatar); C.id, C.neck, C.due, C.turning, C.lock, C.w, on, mended = "R1", "neck", False, False, threading.Lock(), Held(), [True], []; C.mend = lambda: mended.append(1)
T = threading.Thread(target=C.steady, args=(lambda: on[0],), daemon=True); T.start(); time.sleep(.7); assert not mended and C.w.look["_verticalAngle"] == 89
C.w.parent, C.w.hand = "seat", 2; time.sleep(1); assert not mended; time.sleep(1.8); assert len(mended) == 1 and C.w.root == 30 and C.due, "in the hand nothing turns"
C.turning, C.w.parent, C.w.hand = True, "Users", 0; time.sleep(.8); assert C.w.root == 30 and C.due; C.turning = False
for _ in range(80):  # a busy computer may need longer
    if abs(C.w.root - 120) < .1 and not C.w.look["_verticalAngle"] and not C.due: break
    time.sleep(.05)
assert abs(C.w.root - 120) < .1 and C.w.look == {"_horizontalAngle": 0.0, "_verticalAngle": 0.0} and not C.due, "he looks the same way as before, but with the whole body and not down"
on[0] = False; T.join(2); assert not T.is_alive()
# --- carried to another part of the world he is set down in the old one, which is switched off there: he goes into the part of who has carried him
class Parts:
    """Two islands, each with a list of its visitors; only the one he hangs in himself is on."""
    lost = False
    up = {"R1": "list1", "list1": "isle", "isle": "Root", "V": "list2", "list2": "hub", "hub": "Root", "seat": "hand", "hand": "V", "Root": None}
    def __init__(self): self.up, self.moved, self.gone = dict(self.up), [], False
    def on(self, i): return i not in ("isle", "hub") or i in self.over("R1")
    def over(self, i): return [i, *self.over(self.up[i])] if self.up.get(i) else [i]
    def call(self, tool, **a):
        if tool == "users": return {"users": [{"rootSlot": {"$ref": i}} for i in ("R1", "V") if i != "V" or not self.gone]}
        if tool == "get_slot":
            if self.gone and a["id"] == "V": raise RuntimeError("no such slot")
            return {"name": "Holder" if a["id"] == "hand" else a["id"], "parent": self.up[a["id"]], "active": self.on(a["id"]), "components": [{"type": "AvatarAnchor"}] if a["id"] == "seat" else []}
        if tool == "reflect_get": return {"value": {"$ref": self.up["R1"]} if a["path"] == "Parent" else self.on(a["target"])}
        if tool == "get_slot_transform": return {"global": {"scale": 1, "position": P(5, 0, 5), "rotation": 0}}
        assert tool == "run_batch", tool
        for o in a["ops"]:
            if o["tool"] == "update_slot": self.up["R1"] = o["args"]["parentId"]; self.moved.append(self.up["R1"])
            else: assert o["args"]["value"] == {"GlobalScale": 1, "GlobalPosition": P(5, 0, 5), "GlobalRotation": 0}[o["args"]["path"]]
def taken_to(to, gone=False):
    """Who carries him goes to that island with him, lets him go, and Resonite hangs him where he was."""
    w = Parts(); D = avatar.Avatar.__new__(avatar.Avatar); D.id, D.due, D.w, D.mend, D.straighten, D.carried, on = "R1", False, w, lambda: None, lambda: True, lambda: w.up["R1"] == "seat", [True]
    t = threading.Thread(target=D.steady, args=(lambda: on[0],), daemon=True); w.up["V"] = "list1"; t.start(); time.sleep(.2)
    w.up["R1"] = "seat"; time.sleep(.3); assert D.bearer() == "V"; w.up["V"] = to; time.sleep(.2); assert not w.moved, "not while he is held"
    w.gone, w.up["R1"] = gone, "list1"; assert D.bearer() is None; time.sleep(.5); on[0] = False; t.join(8); return w.moved
was, avatar.LOOK, avatar.trouble = avatar.LOOK, .05, lambda *a: None
assert taken_to("list2") == ["hub"] and taken_to("list1") == [] and taken_to("list2", gone=True) == []; avatar.LOOK = was
# --- his panel comes after him once he is set down, on the same side of him as before; it stays where people put it
places = {"R1": [P(0, 0, 0), 0.0], "panel": [P(1, 0, 0), 0.0]}; held, moved, sat, aims = [False], [], [], []
avatar.SWING = avatar.SETTLE = .02; table, taken, look = [], [False], {"_horizontalAngle": 0.0, "_verticalAngle": 0.0}
def put(tool, **a):
    if tool == "get_slot": return {"name": "Panel", "parent": "hand" if taken[0] else "T" if table else "Root"}
    if tool == "add_slot": assert not table and a["parentId"] == "Root" and a["name"] == "Panel"; table.append(a); return {"$ref": "T"}
    if tool == "attach_component": assert a["slotId"] == "T" and a["type"] == "SmoothTransform"; return {"$ref": "smooth"}
    if tool == "destroy": assert a["id"] == "T"; table.clear(); return {}
    if tool == "reflect_get": return {"value": look[a["path"]]}
    if tool == "run_batch":
        for o in a["ops"]:
            if o["tool"] == "reflect_set": look[o["args"]["path"]] = o["args"]["value"]
            else: places["R1"][1] = avatar.heading(o["args"]["rotation"])
        return {}
    if tool == "update_slot" and a.get("parentId") == "T": sat.append(a); return {}
    if tool == "update_slot": moved.append(a); places[a["id"]] = [a["position"], avatar.heading(a["rotation"])]; return {}
    at, r = places[a["id"]]; g = {"position": at, "rotation": {"x": 0, "y": math.sin(math.radians(r) / 2), "z": 0, "w": math.cos(math.radians(r) / 2)}}
    return {"global": g, "local": {**g, "position": P(9, 9, 9)} if held[0] and a["id"] == "panel" else g}
B = avatar.Avatar.__new__(avatar.Avatar); B.id, B.seen, B.spot, B.laid, B.due, B.w = "R1", None, None, None, False, types.SimpleNamespace(call=put, set=lambda i, **m: aims.append(m)); B.neck, B.beside, B.thing, B.wide, B.lock = "neck", threading.Lock(), None, 0, threading.Lock()
near = lambda a, b: math.dist([a[k] for k in "xyz"], [b[k] for k in "xyz"]) < 1e-6
B.follow("panel"); B.follow("panel"); places["R1"][0] = P(.1, 0, 0); B.follow("panel"); places["R1"][0] = P(0, 0, 0); B.follow("panel"); assert not moved
for x in (1, 2, 3): places["R1"] = [P(x, 1, 0), 90.0]; B.follow("panel"); assert not moved  # in somebody's hands
places["R1"] = [P(5, 0, 5), 90.0]; B.follow("panel"); assert not moved; held[0] = True; B.follow("panel"); assert not moved; held[0] = False
B.follow("panel"); assert len(moved) == 1 and near(places["panel"][0], P(5, 0, 4)) and abs(places["panel"][1] - 90) % 360 < 1e-6, places  # what was on his right still is
B.follow("panel"); places["panel"][0] = P(5, 0, 8); B.follow("panel"); assert len(moved) == 1
places["R1"] = [P(0, 0, 0), 0.0]; B.follow("panel"); B.follow("panel"); assert len(moved) == 2 and near(places["panel"][0], P(-3, 0, 0)), places
places["R1"][1] = 90.0; B.due = True; B.follow("panel"); B.follow("panel"); assert len(moved) == 2, "he is about to turn"; B.due = False; B.follow("panel"); assert len(moved) == 3 and near(places["panel"][0], P(0, 0, 3)), places  # turned on the spot
assert len(sat) == len(aims) and not table and near(aims[-1]["TargetPosition"], P(0, 0, 0)) and abs(avatar.heading(aims[-1]["TargetRotation"]) - 90) < 1e-6, "in a bow around him"
# he turns to somebody: far enough aside all of him and the panel, otherwise his head alone; never while somebody holds one of them; one that was taken on the way stays in the hand
near_ = lambda: near(places["panel"][0], {k: places["R1"][0][k] + v for k, v in avatar.turned(P(-3, 0, 0), places["R1"][1]).items()})
B.wide = 120; B.swing(130.0, 20); assert len(moved) == 3 and places["R1"][1] == 90 and abs(look["_horizontalAngle"] - 40) < .1 and look["_verticalAngle"] == 20
B.wide = 0; B.swing(130.0, 20); assert len(moved) == 4 and abs(places["R1"][1] - 130) < .1 and look == {"_horizontalAngle": 0.0, "_verticalAngle": 20} and near_() and not table, (places, look)
B.follow("panel"); B.follow("panel"); assert len(moved) == 4, "the watch finds everything in its place"
B.wide = 120; B.swing(-60.0, 0); assert len(moved) == 5 and abs(places["R1"][1] + 60) < .1 and near_()
B.wide = 0; held[0] = True; B.swing(0.0, 0); assert len(moved) == 5 and abs(places["R1"][1] + 60) < .1; held[0] = False; B.due = True; B.swing(10.0, 0); assert len(moved) == 5; B.due = False
taken[0] = True; B.swing(90.0, 0); assert len(moved) == 5 and not table; taken[0] = False
n = len(sat); B.spot = ((P(0, 0, 0), 0.0), P(-3, 0, 0), 0.0); B.glide(B.spot[0], (P(50, 0, 0), 0.0)); assert len(sat) == n and near(places["panel"][0], P(47, 0, 0)), "from far away it is simply there"
# he wakes up with his back to the host, towards whom the panel is made: that is no place to keep, it comes round to his front
places.update(R1=[P(0, 0, 0), 180.0], panel=[P(1, 0, 0), 0.0]); B.spot = B.laid = B.seen = None; B.follow("panel"); B.follow("panel"); assert near(places["panel"][0], P(-1, 0, 0)) and avatar.apart(places["panel"][1], 180) < 1e-6, places
# many small turns do not wear it off; turned by a hand it stays so, and he carries that along
for a in range(189, 360, 9): places["R1"][1] = float(a); B.follow("panel"); B.follow("panel")
places["R1"][1] = 360.0; B.follow("panel"); places["R1"][1] = 380.0; B.follow("panel"); B.follow("panel"); assert avatar.apart(places["panel"][1], 20) < 1e-6 and near(places["panel"][0], avatar.turned(P(1, 0, 0), 20)), places
held[0] = True; places["panel"] = [P(0, 0, 2), 50.0]; B.follow("panel"); held[0] = False; B.follow("panel"); assert near(places["panel"][0], P(0, 0, 2)); B.wide = 0; B.swing(110.0, 0); assert avatar.apart(places["panel"][1], 140) < .1, places
assert avatar.Avatar(w).due, "he begins by standing the way he looks"

# --- private talk: how far a microphone carries nobody knows, so nobody else may be there
L = live.Life.__new__(live.Life); L.w, L.body, L.ids, L.isk, L.flesh = w, A, ids, types.SimpleNamespace(home=character.me.home), character.me; L.views = {f"R{n}": f"V{n}" for n in range(1, 4)}
host, guest = live.Who("Host", HOST, True), live.Who("Guest", "U-Guest")
assert L.real and L.stand == "R1" and L.private() == 0 and not L.alone(host) and L.alone(guest); n = len(w.done); L.carry(3); assert len(w.done) == n
w.people.pop(); assert L.alone(host); w.people.append(user("Guest", "U-Guest", "R3", P(-9, 1.6, 1))); assert L.user(host)["id"] == HOST and "R1" in L.untouchable()

# --- she hears the host by the id, never her own microphone
class Heard(Exception): pass
def start(tool, **a): raise Heard(a["user"])
for world, person, wanted in ((w, host, HOST), (w, guest, "U-Guest"), (old, host, "local")):
    x = types.SimpleNamespace(w=types.SimpleNamespace(call=start, host=world.host))
    try: listen.Listener.record(x, person, None); assert False
    except Heard as e: assert str(e) == wanted, (str(e), wanted)

# --- her voice: the same mouth, another way out
tmp = pathlib.Path(tempfile.mkdtemp()); (tmp / "bin").mkdir(); play = tmp / "bin/paplay"; play.write_text(f'#!/bin/sh\necho "$@" >> {tmp}/heard\nexec sleep "$(cat "$4")"\n'); play.chmod(0o755)
import os; os.environ["PATH"] = f"{tmp / 'bin'}:{os.environ['PATH']}"
M = avatar.Microphone("dev"); f = tmp / "1.ogg"; f.write_text("5"); c = M.bring(str(f)); f.unlink(); kept = c.file; assert kept.exists(); M.lay(0, c); assert M.ready(0) and M.player(0) is None; M.play(0); time.sleep(.4)
said = (tmp / "heard").read_text(); assert "--device=dev" in said and "--volume=65536" in said and str(kept) in said, said
state = lambda p: pathlib.Path(f"/proc/{p.pid}/stat").read_text().rsplit(")", 1)[1].split()[0]; p = M.on[0]; M.pause(0); time.sleep(.05); assert state(p) == "T"; M.resume(0); time.sleep(.05); assert state(p) == "S"; M.pause(0); M.stop(0); assert p.poll() is not None and not M.on; M.stop(0)
f.write_text("x"); M.lay(0, M.bring(f)); M.play(0); M.on[0].wait(); del c
try: M.stop(0); assert False, "a broken sound device goes unnoticed"
except RuntimeError: pass
M.clips.clear(); assert not kept.exists() and not list(tmp.glob("kept_*")); M.close(); assert not avatar.Microphone.there("") and issubclass(mouth.Players, object) and {k for k in vars(mouth.Players) if k[0] != "_"} <= {k for k in vars(avatar.Microphone) if k[0] != "_"}

# --- her Home opens only while the host is her only friend
assert avatar.open_home(w, HOST) and w.fields["AccessLevel"] == "Contacts" and not avatar.open_home(w, HOST)
for change in ({"Engine.Cloud.Contacts.contacts": [{"key": HOST}, {"key": "U-Other"}]}, {"AccessLevel": "Anyone"}):
    x = World(); x.fields.update(change); assert not avatar.open_home(x, HOST) and "HideFromListing" not in x.fields
x = World(); assert not avatar.open_home(x, ""); x.hosting = False; assert not avatar.open_home(x, HOST)

# --- she goes only into a world of her own
caretaker.ask = lambda tool, **a: {"focusedWorld": "W", "worlds": [{"name": "W", "isAuthority": own_}]} if tool == "session_info" else {"users": [{"isLocal": True, "headPosition": P(0, 1, 0)}]}
own_ = False; assert caretaker.world() == "W" and caretaker.world(own=True) is None; own_ = True; assert caretaker.world(own=True) == "W"
print("ALL OK")

# he goes into his world by himself; F3 calls him back and he stays; when the world closed, he goes into the next one
import queue, threading, time
import caretaker, console, live
def house(real):
    h = live.House.__new__(live.House)
    h.real, h.keys, h.done, h.outside, h.ready, h.stayed, h.tried, h.life, h.waiting, h.lock = real, True, False, False, None, False, 0, None, [], threading.Lock()
    h.events = queue.Queue(); h.selves = {"ru": types.SimpleNamespace(cfg={"resonite": {"command": "true"}})}
    return h
import caretaker as keeping; keeping.dressed, really = lambda name: True, keeping.dressed
def watched(h, open_, turns=3):
    """How often he goes to the door while the watch looks this many times."""
    left = [turns]
    def sleep(_):
        left[0] -= 1; h.done = left[0] <= 0
    olds = live.time, caretaker.world
    live.time = types.SimpleNamespace(**{**vars(time), "sleep": sleep}); caretaker.world = lambda own=False, host=None: open_ if own == h.real else None
    try: h.done = False; h.watch()
    finally: live.time, caretaker.world = olds
    n = 0
    while not h.events.empty(): n += h.events.get()[2] == "door"
    return n
h = house(True); assert watched(h, "Дом", 6) == 1 and h.ready == "Дом"  # once, not again and again
h.tried = time.time() - 61; assert watched(h, "Дом") == 1  # it did not work out: he tries again a minute later
h.stayed, h.tried = True, 0; assert watched(h, "Дом") == 0
h = house(True); assert watched(h, None) == 0
keeping.dressed = lambda name: False; h = house(True); assert watched(h, "Дом", 6) == 0, "his body is still on its way"; keeping.BARE = -1; assert watched(h, "Дом", 6) == 1, "but not for ever"; keeping.BARE, keeping.dressed = 90, lambda name: True
h = house(False); assert watched(h, "Дом") == 0 and h.ready == "Дом"  # Soul waits for F3
# an invitation brought another world to the front: he goes over once; the same world, a closed one, or none is no reason
def outside(real, name="Дом", lost=False):
    h = house(real); h.outside, h.moving, h.told, h.warned = True, False, time.time(), 0; h.life = types.SimpleNamespace(w=types.SimpleNamespace(name=name, lost=lost), busy=lambda: False)
    h.selves["ru"].home = pathlib.Path(tempfile.mkdtemp()); return h
h = outside(True); assert watched(h, "Гости", 6) == 1 and h.moving
assert watched(outside(True), "Дом", 6) == 0 and watched(outside(True), "Гости", 1) == 0 and watched(outside(True, lost=True), "Гости", 6) == 0 and watched(outside(True), None, 6) == 0 and watched(outside(False), "Гости", 6) == 0
def asks(world, users): return lambda tool, **a: {"focusedWorld": world, "worlds": [{"name": "Дом", "isAuthority": True}, {"name": "Гости", "isAuthority": False}, {"name": "Local", "isAuthority": True}]} if tool == "session_info" else {"users": [{"id": "me", "isLocal": True, "headPosition": {"x": 0}}, *({"id": u} for u in users)]}
old = caretaker.ask
for world, users, want in (("Дом", [], "Дом"), ("Гости", ["U-Host"], "Гости"), ("Гости", ["U-Other"], None), ("Local", ["U-Host"], None)): caretaker.ask = asks(world, users); assert caretaker.world(own=True, host="U-Host") == want, world
caretaker.ask = asks("Гости", ["U-Host"]); assert caretaker.world(own=True) is None; caretaker.ask = old
caretaker.dressed = really
for found, want in (([{"name": "Hips"}], True), ([], False)):
    caretaker.ask = lambda tool, **a: {"users": [{"isLocal": True, "rootSlot": {"$ref": "R"}}]} if tool == "users" else {"matches": found}
    assert caretaker.dressed("W") is want
caretaker.ask = lambda tool, **a: None; assert caretaker.dressed("W") is False; caretaker.ask = old
import keeper, service as avatar_service
did, tmp = [], pathlib.Path(tempfile.mkdtemp()); keeper.order = lambda home, how: did.append(how)
H = lambda real: (lambda h: h.selves["ru"].__dict__.update(home=tmp) or h)(house(real))
h = H(True)
for t in ("/тело вкл", "/body off", "/тело заново", "/тело", "/перезагрузка", "/reboot да"): h.typed(t)
h.door(); assert did == ["on", "off", "restart", "reboot", "on"] and h.events.empty(), did
h = H(False); h.door(); assert len(did) == 5
ended, real_off = [], avatar_service.off; avatar_service.off = lambda cfg, who: ended.append(who) or "done"
for t in ("/shutdown", " /Выключить ", "shutdown", "/shutdown that game"): h.give = lambda e: None; h.queued = lambda: 0; h.typed(t)
assert ended == [tmp.name] * 2, ended  # only the command alone
avatar_service.off = real_off
assert "нет строки" in avatar.resonite({})
caretaker.ask = lambda tool, **a: {"focusedWorld": "Local", "worlds": [{"name": "Local", "isAuthority": True}]} if tool == "session_info" else {"users": [{"isLocal": True, "headPosition": P(0, 1, 0)}]}
assert caretaker.world() == "Local" and caretaker.world(own=True) is None  # his Home still loads
print("DOOR OK")
