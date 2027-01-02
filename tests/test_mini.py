"""Checks the small interface, one button instead of the panel: what it shows and when, and that it says so if something was only written."""
import standin
import pathlib, sys, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import listen, mini, live, time

did = []
class World:
    def call(self, tool, world=True, **a):
        if tool == "import_file": assert pathlib.Path(a["path"]).exists(); return {"url": a["path"]}
        did.extend((o["args"]["id"], {k: v for k, v in o["args"].items() if k != "id"}) for o in a.get("ops", ())); return {}
    def set(self, i, **m): did.append((i, m))

slots, painted = {}, []
mini.build(lambda a: dict(zip("xyzw", a)), lambda *a: a, lambda i, name, parent, *a, **k: slots.setdefault(i, []) and i or i, lambda s, i, kind, **m: slots[s].append((i, m)) or i, painted, "little")
parts = {i for s in slots.values() for i, _ in s}; ids = {k: k for k in (*parts, *slots)}
assert {"mini_b", "mini_mic", "mini_mic_off", "mini_dots"} <= parts and all(a in parts and b in parts for a, b in painted) and all(m[1:] in parts for s in slots.values() for _, c in s for m in c.values() if isinstance(m, str) and m.startswith("@"))

M = mini.Mini(World(), ids); assert ("mini", {"active": False, "scale": dict.fromkeys("xyz", mini.LARGE)}) in did and ("mini_dot", {"active": False}) in did
ear = lambda who=None, shown=None, muted=False, closed=False: types.SimpleNamespace(who=who, shown=shown, muted=muted, closed=closed)
assert M.state(False, ear(), None) == "idle" and M.state(True, ear(), None) == "busy" and M.state(False, None, None) == M.state(False, ear(closed=True), None) == "deaf" and M.state(False, ear(), types.SimpleNamespace(who="x")) == "around"
assert M.state(True, ear("x", ("", listen.LISTENS)), None) == "listens" and M.state(False, ear("x", ("", listen.LISTENS), True), None) == "muted" and M.state(False, ear("x", ("", listen.THINKS)), None) == "wait"  # red only while the microphone records

assert M.state(True, ear(), None, True) == "wait" == M.state(False, ear(), None, True) and M.state(True, ear("x", ("", listen.LISTENS)), None, True) == "listens" and mini.LOOKS["wait"][1] == "dots"
E = live.Ears.__new__(live.Ears); E.on, E.since = True, time.time(); assert E.calm(); E.since -= 1.5; assert E.calm(); E.since -= mini.CALM; assert not E.calm(); E.on, E.since = False, time.time(); assert E.calm(); E.since -= live.LATE; assert not E.calm()

state = lambda mode, peak: {"voiceMode": mode, "peak": peak, "level": 0, "left": 50, "name": "Kot"}
assert listen.mute(state("Mute", 0)) and not listen.mute(state("Mute", .3)) and not listen.mute(state("Normal", 0)) and "Включи" in listen.words(state("Mute", 0)) and "Слушаю" in listen.words(state("Mute", .3))  # push-to-talk: between two presses of the key nobody is told to switch the microphone on

old = {"text": "Привет", "said": []}; look = lambda state="idle", page=old, level=0, mode=mini.SMALL, voice=True: (did.clear(), M.look(mode, state, level, page, voice), dict(did))[-1]
assert look(mode=mini.ALL) == {} == look(mode=mini.NONE); first = look(); assert first["mini_icon_m"]["members"]["Texture"] == {"$ref": "mini_mic"} and first["mini_dot"] == {"active": False} and look() == {}  # she has only shown what was read before
assert look("listens", level=.5)["mini"]["scale"]["x"] > 1.2 * mini.LARGE and look("listens", level=.5) == {} and look("busy")["mini"]["scale"]["x"] == mini.LARGE == 1.25
said, hint, dice, stopped = {"text": "Ответ", "said": [("Ответ", False)]}, {"text": "Не расслышала"}, {"text": "🎲 12. Ответ", "said": [("Ответ", False)], "part": True}, {"text": mini.QUIET, "said": []}
assert [M.unread(p, True) for p in (None, old, said, hint, dice, stopped)] == [False, False, False, True, True, False] and M.unread(said, False)  # without a voice everything is only written
assert "mini_dot" not in look("busy", hint) and look("idle", hint)["mini_dot"] == {"active": True} and look("busy", hint)["mini_dot"] == {"active": False}; look("idle", hint); look(page=hint, mode=mini.ALL); assert look("idle", hint)["mini_dot"] == {"active": False}  # read on the panel

# the panels fly into the button and out of it, one way after the other, and by themselves when nobody uses them
import threading, panels
wrote, now_ = [], [1000.]; panels.FOLDS, sleep = 0, time.sleep
L = live.Life.__new__(live.Life); L.ids = dict.fromkeys(("fold", "mini", "pan", "bub", "msg")); L.ids = {k: k for k in L.ids}; L.mini, L.unfolding, L.gallery, L.body, L.metrics, L.hands = M, threading.Lock(), None, True, None, None
class W2:
    def call(self, tool, **a): wrote.extend((o["args"]["id"], o["args"].get("active")) for o in a.get("ops", ())); return {}
    def set(self, i, **m): wrote.append((i, m.get("Value")))
    def members(self, i): return {"Content": {"value": text[0]}}
L.w, text = W2(), [""]; panels.settle = lambda w, ids: wrote.append("settled")
def until(f):
    t = time.time()
    while not f(): assert time.time() - t < 5, wrote; sleep(.01)
assert L.veil(None) == mini.SMALL; until(lambda: ("pan", False) in wrote); assert wrote.index(("mini", True)) < wrote.index(("fold", True)) < wrote.index(("pan", False)) and L.folded
wrote.clear(); assert L.veil(None) == mini.ALL; until(lambda: ("mini", False) in wrote); assert wrote.index(("pan", True)) < wrote.index(("fold", False)) < wrote.index("settled") < wrote.index(("mini", False)) and not L.folded
wrote.clear(); L.veil(None); L.veil(None); until(lambda: not L.unfolding.locked()); sleep(.6); assert not L.folded and L.veiled == mini.ALL and wrote[-1] != ("pan", False)
asks, seen, folds = [0.], [((), False)], []; L.setting = lambda k, usual: minutes[0]; minutes = [3]; L.veil = folds.append; L.busy = lambda: busy[0]; busy = [False]; L.records = lambda: None; L.answering = False; L.near = lambda: None; panels.clocks = lambda w, ids: seen[0]
def idle(ago=999): L.used = L.last = L.heard_at = time.time() - ago; L.peeped = 0; L.clocks = ((), ); L.clocks = seen[0][0]; folds.clear(); L.tidies(); return bool(folds)
assert idle() and not idle(60); minutes[0] = 0; assert not idle(); minutes[0] = 3; busy[0] = True; assert not idle() and time.time() - L.used < 5; busy[0] = False
text[0] = "пол сообщ"; assert not idle() and time.time() - L.used < 5; text[0] = ""; seen[0] = ((), True); assert not idle(); seen[0] = ((), False); L.veiled = mini.SMALL; assert not idle(); L.veiled = mini.ALL
L.used = L.last = L.heard_at = 0; L.peeped = 0; L.clocks = "before"; L.tidies(); assert not folds  # somebody has written, scrolled or taken one
L.near = lambda: live.Who("Kot", "U-Kot"); L.isk = types.SimpleNamespace(people=types.SimpleNamespace(key=lambda w: w.uid), radio=types.SimpleNamespace(exam=types.SimpleNamespace(on=lambda k, t: exam[0])), school=types.SimpleNamespace(on=lambda k, t: False)); exam = [True]; assert not idle(); exam[0] = False; assert idle()
print("MINI OK")
