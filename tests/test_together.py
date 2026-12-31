"""Checks that a picture or a sound and the words said to it become one message, in whatever order they are ready. No model, no Resonite, no microphone."""
import standin
import pathlib, queue, sys, tempfile, threading, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character, listen, live, together

KOT, MILA = live.Who("Kot", "U-Kot"), live.Who("Mila", "U-Mila")
V = {"speech": 1}


class Mic:
    """Her ears, without a recording: the test says when it ends."""
    same = staticmethod(listen.Listener.same)
    def __init__(self): self.who, self.closed, self.late, self.pressed, self.level, self.muted, self.missed = None, False, False, 0, .3, False, None
    def press(self, who, quiet=False):
        self.pressed += 1
        if self.closed or self.who: return False
        self.who, self.quiet = who, quiet; return True
    def rests(self, who): return self.late
    def end(self, text=None):
        who, self.who = self.who, None
        if text: T.heard(who, text, V)
        T.over(who)


def new():
    global T, mic, sent
    mic, sent = Mic(), []; T = together.Together(lambda: mic, lambda *a: sent.append(a))
new(); T.press(KOT); mic.end("привет"); assert sent == [(KOT, "said", {"text": "привет", "voice": V})]                       # as before
new(); T.press(KOT); assert T.add(KOT, "show", {"text": "", "file": "a"}) and not sent; mic.end("что это?"); assert sent == [(KOT, "show", {"text": "что это?", "file": "a", "voice": V})]
new(); T.press(KOT); T.add(KOT, "show", {"text": "смотри"}); mic.end("что это?"); assert sent[0][2]["text"] == "смотри (и вслух:) что это?"
new(); T.press(KOT); T.add(KOT, "show", {"text": "смотри"}); mic.end(); assert sent == [(KOT, "show", {"text": "смотри"})]     # nothing understood: without words
new(); T.press(KOT); mic.end(); assert not sent
new(); T.press(KOT); assert T.add(KOT, "show", {"text": ""}) and not T.add(KOT, "show", {"text": ""}) and not T.add(MILA, "show", {"text": ""})  # one thing, and only their own
# «Говорить без ответа»: words alone get no reply, whichever button ends them; with a picture they do
new(); T.press(KOT, True); assert mic.quiet and not T.press(KOT); mic.end("я дома"); assert sent == [(KOT, "said", {"text": "я дома", "voice": V, "quiet": True})]
T.press(KOT); T.press(KOT, True); mic.end("ау"); assert "quiet" not in sent[1][2]
new(); T.press(KOT, True); T.add(KOT, "show", {"text": ""}); mic.end("что это?"); assert sent == [(KOT, "show", {"text": "что это?", "voice": V})]
new(); T.press(KOT); T.add(KOT, "show", {"text": ""}); mic.missed = listen.SILENT; mic.end(); assert sent == [(KOT, "show", {"text": "", "mute": listen.SILENT})]  # and why
# the same button again ends it, but not in the same breath; a late press does nothing; another button or somebody else cannot
C = "camera"
new(); assert not T.done(KOT, C); T.press(KOT); assert not T.done(KOT, C); T.add(KOT, "show", {"text": ""}); n = mic.pressed; assert T.about() == C and T.done(KOT, C) and mic.pressed == n; T.now.at -= 2
assert T.done(KOT, C) and mic.pressed == n + 1 and not T.done(MILA, C) and not T.press(MILA) and T.speaking(KOT) and T.why() == together.BUSY
mic.end(); mic.late = True; assert T.about() is None and T.done(KOT, C) and not T.done(MILA, C); mic.late = False; assert not T.done(KOT, C)
new(); mic.closed = True; assert not T.press(KOT) and T.why() == together.DEAF and not T.add(KOT, "show", {})
assert not together.Together().press(KOT) and together.Together().why() == together.DEAF
# the buttons, one after the other, as the watcher of the panel sees them
character.me.home = pathlib.Path(tempfile.mkdtemp())
class World:
    hosting, name = True, "test"
    def __init__(self): self.choice, self.msg, self.who, self.look = [], None, KOT, {}
    def members(self, i, ids=False): return {"Value": {"id": i}, "Reference": {"id": i}}
    def set(self, i, **m):
        if i == "msg": self.msg = m["Content"]
    def call(self, tool, **a):
        if a["ops"][0]["tool"] == "update_component": return self.look.update({o["args"]["id"]: o["args"]["members"] for o in a["ops"]})
        k = self.choice.pop(0) if self.choice else 0
        if k is None: raise live.Gone("end")
        if isinstance(k, tuple): k, self.who, self.msg = k
        c = lambda v, n="Value": {"result": {"members": {n: {"value": v}}}}
        return {"results": [c(0), c(k), c(self.msg, "Content"), *({"result": {"value": v}} for v in (self.who.name, self.who.uid, False)) , *({"result": {"value": v}} for v in (self.who.name, self.who.uid, False))]}
touches, counted = [], []
def run(*presses, on=True, after=lambda e: None, left=False, taken=lambda: False, due=()):
    """Presses in a row, then what came out: [(who, action, text, mute)]."""
    global T, mic, L, w
    mic, w = Mic(), World(); w.choice = [*presses, None]
    L = live.Life.__new__(live.Life); L.answering = L.counting = False; L.mouth, L.quiet_at = None, 0; L.events, L.turn_to, L.ears, L.bubble, L.eyes, L.w = queue.Queue(), lambda who: None, mic, lambda t, **k: None, None, w; L.ids = {f"k{c}_{p}": f"k{c}_{p}" for c in (live.SHOW,) for p in "ti"}; T = L.both = together.Together(lambda: mic, L.send)
    eyes = types.SimpleNamespace(on=on, shoot=lambda who: {"file": "a"}, quietly=lambda do: do(), taken=lambda well: None, note=lambda t: None, due=lambda due=list(due): due.pop(0) if due else None, stop=lambda: counted.append("stop"), done=lambda well: counted.append(well), mirror=lambda: counted.append("mirror"), timer=lambda who: counted.append(who.name) or True, lightning=lambda: counted.append("flash"))
    E = live.Ears(w, dict.fromkeys(("boops", "choice", "booper", "chooser", "msg"), "x") | {"msg": "msg"}, "ValkaTR", eyes, talk=L.listen, both=T, resting=lambda who: left, touched=lambda who: touches.append(who.name))
    E.events, E.taken = L.events, taken; real, live.time.sleep = live.time.sleep, lambda s: None
    try: E.run()
    finally: live.time.sleep = real
    after(E); out = []
    while not L.events.empty():
        e = L.events.get()
        if isinstance(e, live.Gone): continue
        if isinstance(e, Exception): raise e
        if not e[2].startswith("talk"): out.append((e[1].name, e[2], e[3] and e[3]["text"] if isinstance(e[3], dict) else e[3], isinstance(e[3], dict) and e[3].get("mute")))
    return out
S, T_, N = live.SHOW, live.TALK, live.SNAP_VOICE
assert run((live.TELL, KOT, "")) == [] and mic.who.name == "Kot" and mic.quiet and run((T_, KOT, "")) == [] and not mic.quiet
assert run((S, KOT, "что это?")) == [("Kot", "show", "что это?", None)] and mic.who is None
assert run((N, KOT, "")) == [] and mic.who.name == "Kot"                                       # it waits for the words
assert run((N, KOT, ""), after=lambda e: mic.end("кто это?")) == [("Kot", "show", "кто это?", None)]
assert run((N, KOT, ""), (S, KOT, ""), after=lambda e: mic.end("кто это?")) == [("Kot", "show", "кто это?", None)] and mic.pressed == 1  # a double press
# «Снять + голос»: whoever presses it is heard
assert run((N, MILA, "")) == [] and mic.who.name == "Mila" and run((N, MILA, ""), after=lambda e: mic.end("кто это?")) == [("Mila", "show", "кто это?", None)]
assert run((N, MILA, "")) == [] and mic.who.name == "Mila" and run((N, KOT, ""), (S, KOT, ""), after=lambda e: mic.end("вот")) == [("Kot", "show", "вот", None)] and mic.pressed == 1
assert run((T_, MILA, ""), (N, KOT, "")) == [("Kot", "show", "", together.BUSY)] and run((N, KOT, "эй"), left=True) == [("Kot", "send", "эй", False)] and mic.who is None
assert run((N, KOT, ""), on=False) == [("Kot", "show without camera", "", False)] and mic.who is None
assert run((T_, KOT, ""), (S, KOT, ""), after=lambda e: mic.end("смотри")) == [("Kot", "show", "смотри", None)]        # already speaking
assert run((T_, MILA, ""), (N, KOT, "")) == [("Kot", "show", "", together.BUSY)]
assert run((N, KOT, ""), on=False) == [("Kot", "show without camera", "", False)] and mic.who is None
assert run((N, KOT, "эй"), left=True) == [("Kot", "send", "эй", False)] and mic.who is None  # a break from this person: no picture and no ears

# the timer: its button only counts, even while she answers; then it is as if whoever set it had pressed «Снять», and that is never refused
M_ = live.TIMER; counted.clear()
assert run((M_, KOT, "мы все")) == [("Kot", "timer", True, False)] and counted == ["Kot"] and run((M_, KOT, ""), taken=lambda: True) == [("Kot", "timer", True, False)] and run((M_, KOT, ""), on=False) == [] == run((M_, KOT, ""), left=True)
assert run((None, MILA, "мы все"), due=[KOT]) == [("Kot", "show", "мы все", None)] == run((None, MILA, "мы все"), due=[KOT], taken=lambda: True) and run((None, MILA, ""), due=[KOT], left=True) == [] and counted[-1] is False  # her panel comes back in any case
counted.clear(); assert run((S, KOT, "")) == [("Kot", "show", "", None)] and counted == ["stop", True]  # «Снять» does not wait for it

counted.clear(); assert run((live.FLASH, KOT, ""), taken=lambda: True) == [] == run((live.FLASH, KOT, ""), on=False) == run((live.MIRROR, KOT, "")) and counted == ["flash", "mirror"]

# she answers somebody else meanwhile: the same button does not end the recording then, and nothing is lost
together.TWICE = -1
for b in (S,):
    for busy, n in ((lambda: False, 2), (lambda: len(w.choice) <= 2, 1)):
        assert run((N, KOT, ""), (b, KOT, ""), taken=busy) == [] and mic.pressed == n and T.speaking(KOT)
together.TWICE = 1

# how it looks: the switch in words, never red or green; red only where a press ends the recording
tint, text = lambda c: w.look[f"k{c}_i"]["Tint"], lambda c: w.look[f"k{c}_t"]["Content"]; col = live.plate.tint
run((N, KOT, "")); L.follow(listen.LISTENS, 43); assert f"k{S}_t" not in w.look
L.follow(listen.THINKS); assert f"k{S}_t" not in w.look
run((T_, KOT, "")); L.follow(listen.LISTENS, 43); assert f"k{S}_t" not in w.look    # only talking
mic.closed = True; L.follow(listen.DEAF); assert not w.look
# on the camera: red and with her hint only while she listens to what is said to a picture
class Screen:
    ids, voiced, noted, timed = {k: k for k in ("snap_m", "say_m")}, True, "", None
    def __init__(self): self.said = {}
    quietly = staticmethod(lambda do: do())
    def shutter(self, t): self.said["snap"] = t
    def speak(self, t): self.said["say"] = t
    def note(self, t): self.said["note"] = self.noted = t
run((N, KOT, "")); L.eyes = X = Screen(); mic.level = .3; L.follow(listen.LISTENS, 43); assert "43" in X.said["snap"] and "43" in X.said["say"] and X.said["note"] == "Говори! ●●●○○" and w.look["say_m"]["AlbedoColor"] == w.look["snap_m"]["AlbedoColor"] == col(listen.LISTENS)
mic.muted = True; L.follow(listen.LISTENS, 42); assert X.said["note"] == "Включи микрофон!"; mic.end(); L.follow(listen.IDLE); assert X.said == {"snap": live.eyes.SNAP, "say": live.eyes.SPEAK, "note": ""} and w.look["say_m"]["AlbedoColor"] == col(live.SPEAK)
run((T_, KOT, "")); L.eyes = X = Screen(); L.follow(listen.LISTENS, 43); assert X.said["snap"] == live.eyes.SNAP and not X.said["note"]
X.noted = live.eyes.TAKEN; X.said.clear(); L.follow(listen.IDLE); assert "note" not in X.said; mic.closed = True; L.follow(listen.DEAF); assert X.said["say"] == live.eyes.DEAF
# a touch anywhere on her body: she turns to whoever it was, and it is no message; not to somebody she takes a break from
def twice(*who):
    E = live.Ears.__new__(live.Ears); E.ids, E.pats, E.pat = {}, 0, (None, 0); return [E.double(x) for x in who]
assert twice(MILA, MILA, MILA) == [False, True, False] and twice(MILA, KOT, MILA) == [False] * 3
E = live.Ears.__new__(live.Ears); E.ids, E.pats, E.pat, E.w = {"pats": "p"}, 4, (None, 0), types.SimpleNamespace(members=lambda i: {"Value": {"value": 6}}); assert E.double(MILA) and not E.double(MILA)  # both came at once
V = live.Life.__new__(live.Life); V.body, V.ids, shown = True, {k: k for k in ("side", "tag", "state", "bub", "pan", "mini")}, []; V.w = types.SimpleNamespace(call=lambda tool, ops: shown.append({o["args"]["id"] for o in ops if o["args"]["active"]}))
full, small = {"side", "tag", "bub", "pan"}, {"side", "tag", "mini"}
assert [V.veil(KOT) for _ in range(3)] == ["small", "all", "small"] and shown == [small, full, small]  # everything, or one button; the plate hangs in "side"
V.stage(False); assert shown[-1] == {"tag"}; V.stage(True); assert shown[-1] == small; V.stage(False); V.veil(KOT); assert shown[-1] == {"tag"}; V.stage(True); assert shown[-1] == full  # only her name during a photo, and afterwards as people want it
V.body, V.ids = None, {k: k for k in ("bub", "pan", "plate_at", "tag", "side")}; V.stage(False); assert shown[-1] == {"tag"}; V.stage(True); assert shown[-1] == {"bub", "pan", "plate_at", "tag"}
# her name looks at the lens in a photo, wherever the host stands; it is read from behind its slot
import math
def named(host, lens, at=(3, 0, 5)):
    yaw, did = math.atan2(at[0] - host[0], at[2] - host[2]), []
    q = {"x": 0, "y": math.sin(yaw / 2), "z": 0, "w": math.cos(yaw / 2)}
    V.ids, V.w = {"face": "face", "tag": "tag"}, types.SimpleNamespace(call=lambda tool, **a: did.append(a) if tool == "update_slot" else {"global": {"position": dict(zip("xyz", at)), "rotation": q}})
    V.name_to(lens and dict(zip("xyz", lens))); r = did[0]["rotation"]; return yaw + 2 * math.atan2(r["y"], r["w"])
for host, lens in (((4, 0, 5), (3, 1, 0)), ((2, 0, 5), (9, 1, 7)), ((3, 0, 9), (3, 1, 0))):
    a = named(host, lens); ahead = 3 - lens[0], 5 - lens[2]; assert abs(math.sin(a) - ahead[0] / math.hypot(*ahead)) < 1e-6 and abs(math.cos(a) - ahead[1] / math.hypot(*ahead)) < 1e-6
assert abs(named((4, 0, 5), None) - math.atan2(-1, 0)) < 1e-6  # back: to whoever looks
V.body, V.w = types.SimpleNamespace(user=True), None; V.name_to({"x": 0, "y": 0, "z": 0})  # a user has a name of Resonite's own
# the small button: speaks, ends, and is «Стоп» while she answers; the words on the panel stay where they are
assert run((live.MINI, KOT, "привет")) == [] and mic.who.name == "Kot" and w.msg == "привет" and run((live.MINI, KOT, "привет"), taken=lambda: True) == [] and mic.who is None and w.msg == "привет"
assert run((live.MINI, KOT, ""), (live.MINI, KOT, "")) == [] and mic.pressed == 2
touches.clear(); assert run((live.TOUCH, MILA, "привет")) == [] and touches == ["Mila"] and w.msg == "привет"; run((live.TOUCH, MILA, ""), left=True); assert touches == ["Mila"]
# what a switch does is told only while she is free: it must not take her answer out of the bubble
told = []; L.pages = types.SimpleNamespace(current=lambda: None); L.bubble = lambda s, **k: told.append(s); L.hears = lambda: True; L.plate = types.SimpleNamespace(switch=lambda: True, table=None); L.ears = None
L.answering = True; L.dish(KOT); assert not told; L.answering = False; L.dish(KOT); assert "медная" in told[0] or "тарелка" in told[0]
L.quiet_at = time.time() + 9; L.dish(KOT); assert len(told) == 1  # somebody is still reading it

print("TOGETHER OK")
