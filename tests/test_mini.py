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
print("MINI OK")
