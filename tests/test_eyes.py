"""Checks her eyes against a pretend world: where the camera appears, who is in the frame, what is kept, and that pictures go only to her own mind."""
import standin
import json, math, pathlib, shutil, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character
import album, eyes, mind
from test_people import Who

v = lambda x, y, z: {"x": x, "y": y, "z": z}
at, turn = eyes.before(v(0, 1.7, 0), v(0, 1.2, 3)); assert abs(at["z"] - .6) < .01 and at["x"] > 0 and abs(turn["w"] - 1) < 1e-6
at, turn = eyes.before(v(5, 1.7, 5), v(9, 1.7, 5)); assert at["x"] > 5.5 and at["z"] < 5 and abs(turn["y"] - math.sin(math.pi / 4)) < 1e-6  # right of someone looking along +x is -z
eyes.before(v(0, 0, 0), v(0, 9, 0)); assert abs(eyes.before(v(0, 1.7, 0), v(0, 1.2, 3), 2)[0]["x"] - .135 - eyes.before(v(0, 1.7, 0), v(0, 1.2, 3))[0]["x"]) < 1e-9  # a large one leaves the panel as free

look = {"x": 0, "y": 0, "z": 0, "w": 1}
assert eyes.in_frame([("front", v(0, 0, 3)), ("behind", v(0, 0, -3)), ("edge", v(2.4, 0, 3)), ("side", v(5, 0, 1)), ("up", v(0, 5, 1)), ("holding", v(0, .1, -.3))], v(0, 0, 0), look) == ["front", "edge", "holding"]
right = {"x": 0, "y": math.sin(math.pi / 4), "z": 0, "w": math.cos(math.pi / 4)}
assert eyes.in_frame([("x", v(3, 0, 0)), ("z", v(0, 0, 3))], v(0, 0, 0), right) == ["x"]
down = {"x": math.sin(math.pi / 4), "y": 0, "z": 0, "w": math.cos(math.pi / 4)}
assert eyes.in_frame([("floor", v(0, -3, 0)), ("sky", v(0, 3, 0))], v(0, 0, 0), down) == ["floor"]


develop, eyes.Eyes.develop = eyes.Eyes.develop, lambda self, who: None  # the photos for people: see test_prints.py
class World:
    def __init__(self): self.did, self.guest, self.selfie, self.mouse = [], v(0, 0, -4), False, v(0, 0, -2)
    def call(self, tool, world=True, **a):
        self.did.append((tool, a))
        if tool == "ls": return {"children": [{"name": eyes.NAME, "id": "old"}, {"name": "House", "id": "h"}]}
        if tool == "bulk_build": return {"ids": {c["id"]: c["id"] for s in a["spec"]["slots"] for c in [s, *s["components"]]}}
        if tool == "users": return {"users": [{"name": "ValkaTR", "id": "U-V", "isLocal": True, "headPosition": v(0, 0, -.6)}, {"name": "Rava", "id": "U-R", "isLocal": False, "headPosition": self.guest}, {"name": "server", "id": "U-S", "isLocal": False}]}
        if tool == "get_slot_transform": return {"global": {"position": self.mouse if a["id"] == "root" else v(0, 0, 0), "rotation": look}}
        if tool == "get_slot": return {"parent": "Root", "name": "Root"}
        if tool == "render_view": pathlib.Path(a["path"]).write_bytes(b"jpeg")
        if tool == "get_component": return {"members": {m: {"id": f"{a['id']}.{m}", "value": self.selfie} for m in ("State", "TextureScale", "TextureOffset", "EmissiveColor")}}
        if tool == "reflect_get": return {"value": {"$ref": "turn field"}}
        return {}

home = pathlib.Path(tempfile.mkdtemp()); w = World(); E = eyes.Eyes(w, "root", home / "album"); H, R = Who("ValkaTR", None, True), Who("Rava", "U-R")
assert ("destroy", {"id": "old", "undoable": False}) in w.did and not any(a.get("id") == "h" for t, a in w.did if t == "destroy") and not E.on
# it can be taken by the ears, too, and nothing that a hand takes lies before a button
S = {s["id"]: s for s in eyes.plan(True)[0]["slots"]}; low = lambda i: S[i]["position"]["z"] - next(c["members"]["Size"]["y" if S[i]["rotation"]["x"] else "z"] / 2 for c in S[i]["components"] if c["type"] == "BoxCollider")  # some lie on their side
assert all(any(c["type"] == "BoxCollider" for c in S[i]["components"]) for i in ("body", "ear-1", "ear1", "hold", "barrel", "head")) and all(low(b) < low(i) - .01 for b in ("snap", "say", "time", "glance", "tab") for i in ("body", "ear-1", "ear1", "hold", "barrel")) and low("bolt") < low("hump") - .01
for spec, dress in map(eyes.plan, (False, True)):  # every name is used once and is there, everything that is seen has its colour
    parts = [c["id"] for s in spec["slots"] for c in s["components"]] + [s["id"] for s in spec["slots"]]; assert len(parts) == len(set(parts))
    assert all(x[1:] in parts for s in spec["slots"] for x in (s.get("parent", ""), *(m for c in s["components"] for m in c["members"].values())) if isinstance(x, str) and x.startswith("@"))
    assert {c["id"] for s in spec["slots"] for c in s["components"] if c["type"] == "MeshRenderer"} == {c for c, _ in dress} and all(m in parts for _, m in dress)
assert E.switch(R) is True and [a for t, a in w.did if t == "update_slot"][-2].get("position") and [a for t, a in w.did if t == "update_slot"][-1]["active"] is True and E.switch(H) is False and w.did[-1][1]["active"] is False
s = E.shoot(H); assert s["others"] == [] and s["selfie"] is False is s["me"] is s["shower"] and pathlib.Path(s["file"]).exists()
w.guest, w.mouse = v(0, 0, 3), v(0, -1, 2); s = E.shoot(R); assert s["me"] is True is s["shower"]; w.selfie = True  # the guest stands before the camera, and so does she
s2 = E.shoot(H); assert s2["others"] == ["Rava"] and s2["selfie"] is True and s2["file"] != s["file"] and E.shoot(R)["others"] == []
assert not any(k == "user" for t, a in w.did if t == "render_view" for k in a)  # never through somebody's eyes

# the button puts it away only from within reach; from afar it comes back, and a deleted one is made anew
class Lost(World):
    cam, alive = v(0, 0, 0), True
    def call(self, tool, **a):
        if tool == "get_slot_transform" and a["id"] == "cam":
            if not self.alive: raise RuntimeError("get_slot_transform: No element with RefID ID1 in world 'x'")
            return {"global": {"position": self.cam, "rotation": look}}
        if tool == "bulk_build": self.alive = True
        return super().call(tool, **a)
w, made = Lost(), []; E3 = eyes.Eyes(w, "root", home / "album", made=lambda: made.append(1)); placed = lambda: [a for t, a in w.did if t == "update_slot" and "position" in a]
assert E3.switch(H) is True and placed()[-1]["parentId"] == "Root" and not made; w.cam = v(1, 0, 0); n = len(placed()); assert placed()[-1]["scale"] == v(1, 1, 1); E3.size = lambda: 1.67; assert E3.switch(H) is False and not E3.on and len(placed()) == n
w.cam = v(40, 0, 0); assert E3.switch(H) is True and E3.switch(H) == "back" and E3.on and len(placed()) == n + 2 and w.did[-1][1].get("active", True)
assert placed()[-1]["scale"] == v(1.67, 1.67, 1.67); w.cam = v(0, 0, 0); w.alive = False; assert E3.switch(H) == "back" and made == [1] and E3.on and E3.switch(H) is False; w.alive = False; assert E3.switch(H) is True and made == [1, 1]; E3.on = False

# taken: it clicks, the screen stands still, flashes, and is as before
eyes.STILL, eyes.FLASH = .1, .06
class Shown(World):
    def set(self, i, **m): self.did.append((i, m))
w = Shown(); E = eyes.Eyes(w, "root", home / "album", voice=True); assert any(i == "click_clip" for i, _ in w.did) is False  # no file, no sound, and she still sees
import io, wave
c = wave.open(io.BytesIO(eyes.click())); assert .1 < c.getnframes() / c.getframerate() < .3 and eyes.click() == eyes.click()
w.did.clear(); E.shot = 1; E.blink(True, 1); at = lambda i, k: [m[k] for j, m in w.did if j == i and k in m]
assert at("eye", "Enabled") == [False, True] and at("note_t", "Text") == [eyes.TAKEN, ""] and at("flash_m", "TintColor")[0]["baseColor"]["a"] == 1 and at("flash_m", "TintColor")[-1]["baseColor"]["a"] < .6 and [a["active"] for t, a in w.did if t == "update_slot" and a["id"] == "flash"] == [True, False] and any(a.get("method") == "Play" for t, a in w.did if t == "call_method")
w.did.clear(); E.blink(False, 1); assert at("eye", "Enabled") == [True] and at("note_t", "Text") == [eyes.FAILED, ""]
w.did.clear(); E.shot = 2; E.blink(True, 1); assert at("eye", "Enabled") == [False]  # the next one is on its way and will end it

w.did.clear(); E.shot = 3; E.blink(False, 3); assert [m["Enabled"] for i, m in w.did if i == "light_l"] == [False]  # a failed one does not flash, and puts out what the one before has lit
w.did.clear(); E.shot = 4; E.blink(True, 4); shine = [(m["Enabled"], m["Intensity"]) for i, m in w.did if i == "light_l"]; assert shine[0] == (True, 3) and shine[-1] == (False, 0)  # those in front see it, and it never stays on

# the lightning: off it folds down and nothing flashes, also with a camera made anew
w.did.clear(); assert E.lightning() is False and at("sign_m", "Texture") == [{"$ref": "sign_off"}] and [a["position"]["y"] for t, a in w.did if t == "update_slot" and a["id"] == "popup"] == [eyes.FOLDED]
w.did.clear(); E.shot = 5; E.blink(True, 5); assert at("note_t", "Text") == [eyes.TAKEN, ""] and at("eye", "Enabled") == [False, True] and not at("flash_m", "TintColor") and at("light_l", "Enabled") == [False] and any(a.get("target") == "click_p" for t, a in w.did if t == "call_method")
w.did.clear(); E.anew(); assert at("sign_m", "Texture") == [{"$ref": "sign_off"}] and E.lightning() is True and at("sign_m", "Texture")[-1] == {"$ref": "sign_on"}
assert all((eyes.SIGNS / f"flash_{n}.png").read_bytes()[:4] == b"\x89PNG" for n in ("on", "off"))

# the timer: counts for those in front, takes one picture, and can be stopped
import time
seen = []; E.stage = seen.append; up = lambda: [a["active"] for t, a in w.did if t == "update_slot" and a["id"] == "wide"]
eyes.COUNT, eyes.SOON, eyes.HURRY, eyes.RESULT = 1, .3, 0, .3; E.on = True; w.did.clear(); assert E.timer(R) is True and E.due() is None and E.timed is R and up() == [True] and seen == [False]; time.sleep(1.2)  # the mirror rises and her panel is gone
assert at("left_t", "Text") == ["1"] and at("note_t", "Text")[-1] == "1" and at("time_t", "Text") == [eyes.CANCEL] == at("start_t", "Text")[1:] and any(a.get("target") == "beep_p" for t, a in w.did if t == "call_method") and at("rt", "Size") == [eyes.FINE]
assert E.due() is R and E.due() is None and seen == [False] and at("left_t", "Text")[-1] == "" == at("note_t", "Text")[-1] and at("time_t", "Text")[-1] == eyes.TIMER  # hidden until it is taken
w.did.clear(); E.done(True); assert seen == [False, True] and E.frozen and at("eye", "Enabled") == [False] and at("wide_m", "TextureScale") == [{"x": 1, "y": 1}] and at("start_t", "Text") == [eyes.REPEAT]
E.shot = 6; E.blink(True, 6); assert True not in at("eye", "Enabled")[:-1]; time.sleep(.3); assert not E.up and up() == [False] and not E.frozen and at("eye", "Enabled")[-1] is True and at("rt", "Size") == [eyes.COARSE]  # nobody wants another one: it goes by itself
# another one, from where they stand: sooner
eyes.SOON, eyes.RESULT = 1, 5; eyes.COUNT = 2; seen.clear(); E.timer(R); E.stop(); E.done(True); w.did.clear(); E.timer(R); assert not E.frozen and at("wide_m", "TextureScale") == [{"x": -1, "y": 1}]; time.sleep(1.15); assert E.due() is R and seen == [False, True, False]; E.done(False); assert seen[-1] is True and not E.frozen
E.mirror(); assert not E.up
# stopped: nothing is taken, all is as before
E.timer(R); time.sleep(.2); assert E.timer(H) is False and E.timed is None and not E.up and seen[-1] is True; w.did.clear(); time.sleep(.5); assert not w.did and E.due() is None
# the mirror alone hides nothing, and stays after a picture
seen.clear(); eyes.RESULT = .1; assert E.mirror() is True; E.done(True); time.sleep(.3); assert E.up and not E.frozen and not seen and E.timer(R) and seen == [False]; E.cancel(); assert E.up and seen == [False, True]
E.timer(R); assert E.mirror() is False and E.timed is None and seen[-1] is True; E.timer(R); E.anew(); assert not E.up and not E.timed and seen[-1] is True
E.timer(R); E.switch(H); assert E.timed is None and not E.on and not E.up and seen[-1] is True

# who picks it up sees whose it is, once for each hand
eyes.RUN = eyes.GLEAM = .08; threads = []; E.heart = "root"; real = E.thread
w.call = lambda tool, **a: ({"parent": w.held} if a["id"] == "cam" else {"name": "Root" if a["id"] == "Root" else "Holder"}) if tool == "get_slot" else {"global": {**World.call(w, tool, **a)["global"], "scale": v(1, 1, 1)}} if tool == "get_slot_transform" else World.call(w, tool, **a)
E.hands, E.thread = {}, lambda: threads.append(w.held)
for w.held in ("Root", "Root", "left", "left", "Root", "left", "right"): E.look()
assert threads == ["left", "right"]; E.hands["left"] -= eyes.AGAIN + 1; w.held = "left"; E.look(); assert len(threads) == 3
w.did.clear(); w.mouse = v(0, -1, 2); real(); path = [a["position"] for t, a in w.did if t == "update_slot" and "position" in a]
assert path[0] == v(0, 0, 0) and path[-1]["z"] > path[1]["z"] >= 0 and at("beam_s", "SlotB") == [{"$ref": "tip"}, {"$ref": "root"}] and [a["active"] for t, a in w.did if t == "update_slot" and a["id"] == "beam"] == [True, False] and at("beam_m", "TintColor")[-1]["baseColor"]["r"] < 1

# her mind: the picture goes with its message, stays for a few turns, never into the log, never to the cloud
for f in ("soul.md", "config.json"): shutil.copy(character.source(f), home)
(home / "config.json").write_text(json.dumps({**json.loads((home / "config.json").read_text()), "log_messages": True, "log_secrets": True, "host_name": "ValkaTR", "host_id": "U-ValkaTR"}))
seen = []
def fake(cfg, system, messages, exact=False, trace=None): seen.append(messages); yield "Вижу"
mind.MINDS["ollama"] = mind.MINDS["claude"] = fake
i = mind.Soul("ollama", home); say = lambda who, t, **k: "".join(i.say(f"[x] {t}", who, **k))
say(H, "смотри", picture="QUJD"); assert seen[-1][-1]["images"] == ["QUJD"]
say(H, "а слева?"); assert seen[-1][0]["images"] == ["QUJD"] and "images" not in seen[-1][-1]
say(H, "ещё", picture="REVG"); assert "images" not in seen[-1][0] or seen[-1][-1]["images"] == ["REVG"]
say(H, "а тут?"); assert [m.get("images") for m in seen[-1] if m["role"] == "user"] == [None, None, ["REVG"], None] and "был снимок" in seen[-1][0]["content"]
for _ in range(3): say(H, "болтаем")
assert not any("images" in m for m in seen[-1])
say(H, "по секрету, смотри", picture="R0hJ"); say(R, "что там?"); assert "R0hJ" not in json.dumps(seen[-1])
# a note replaces a picture that is gone, only for those who may know of it; the cloud never gets one to describe
talk = i.talk; i.talk = []; reply = ["Вижу"]
def fake(cfg, system, messages, exact=False, trace=None): seen.append(messages); yield reply[0]
mind.MINDS["ollama"] = mind.MINDS["claude"] = fake
E2 = {"at": "x", "world": "Мир", "by": "ValkaTR", "message": "ёлка", "in_frame": [], "secret": False}
G = Who("Mila", "U-M"); say(G, "смотри, ёлка", picture="WFla"); reply[0] = "Вид: Высокая ёлка.\nЗапомнилось: Огоньки."
assert i.look_again(E2, "WFla")["view"] == "Высокая ёлка." and seen[-1][0]["images"] == ["WFla"]; reply[0] = "Да"
for _ in range(4): say(G, "болтаем")
assert "Высокая ёлка" in seen[-1][0]["content"] and "images" not in seen[-1][0]
say(R, "по секрету, смотри", picture="U0VD"); reply[0] = "Вид: Клад.\nЗапомнилось: Тайна."; i.look_again({**E2, "secret": True}, "U0VD"); reply[0] = "Да"
say(G, "что показывали?"); assert "Клад" not in json.dumps(seen[-1], ensure_ascii=False)
def stop(): return True
try: i.look_again(E2, "WFla", stop); assert False
except mind.Interrupted: pass
i.write_diary(); assert "Высокая ёлка" in seen[-1][0]["content"] and "Клад" not in seen[-1][0]["content"]
i.use("claude"); k = len(seen); assert i.look_again(E2, "WFla") is None and len(seen) == k
i.talk = talk
i.use("claude"); say(H, "смотри", picture="SktM"); assert "images" not in json.dumps(seen[-1]) and "не видишь" in seen[-1][-1]["content"] and i.senses() == []
assert not any(x in f.read_text() for f in (home / "logs").iterdir() for x in ("QUJD", "REVG", "R0hJ", "SktM"))
# the camera was deleted out of a hand: the watch ends without a word; a hand that vanished is no reason to end; a real trouble is still told
class Gone:
    lost = False
    def __init__(self, cam, error="No element with RefID ID7 in world 'x'"): self.cam, self.error, self.n = cam, error, 0
    def call(self, tool, **a):
        self.n += 1
        if tool == "get_slot_transform" and self.cam: return {"global": {"position": dict.fromkeys("xyz", 0)}}
        raise RuntimeError(self.error)
def watched(w):
    e, told, was = eyes.Eyes.__new__(eyes.Eyes), [], (eyes.trouble, eyes.time.sleep)
    e.w, e.ids, e.on, e.gone, e.turn, e.hands = w, {"cam": "ID7"}, True, False, 1, {}
    eyes.trouble, eyes.time.sleep = lambda *a: told.append(a), lambda s: None
    try: e.watch(1)
    finally: eyes.trouble, eyes.time.sleep = was
    return e.on, len(told)
assert watched(Gone(False)) == (False, 0) and watched(Gone(True)) == (True, 5) and watched(Gone(False, "busy")) == (True, 5)
# where everybody was: the camera, she and all people, also those who are not in the picture
w = World(); w.guest = v(1, 0, -4); E = eyes.Eyes(w, "root", home / "album"); E.facing = lambda: -90; m = E.shoot(H)["map"]
assert m["camera"] == {"pos": v(0, 0, 0), "yaw": 0, "pitch": 0} and m["me"] == {"pos": v(0, 0, -2), "yaw": 270} and [(u["name"], u["pos"]) for u in m["users"]] == [("ValkaTR", v(0, 0, -.6)), ("Rava", v(1, 0, -4))] and m["users"][0]["host"], m
assert E.map({"position": v(0, 0, 0), "rotation": down}, v(0, 0, 0), [])["camera"]["pitch"] == -90
print("EYES OK")
