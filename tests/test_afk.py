"""Who is only there with their body, see afk.py, and what she does about it. No Resonite, no model."""
import standin
import math, pathlib, sys, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import afk, crowd, live, steps

def turn(yaw=0, roll=0):
    """Rolled over the shoulder, then turned."""
    a, b = math.radians(yaw) / 2, math.radians(roll) / 2
    return {"x": math.sin(a) * math.sin(b), "y": math.sin(a) * math.cos(b), "z": math.cos(a) * math.sin(b), "w": math.cos(a) * math.cos(b)}
def user(id="A", at=(0, 1.6, 0), yaw=0, roll=0, vr=False, **k):
    return {"id": id, "name": id, "isLocal": False, "present": True, "vr": vr, "headset": True, "headPosition": dict(zip("xyz", at)), "headRotation": turn(yaw, roll), "headTilt": abs(roll), "scale": 1, **k}
def lives(w, seconds, how, start=0):
    for t in range(start, start + seconds + 1, 2):
        w.see([how(t)], 1e6 + t)
    return start + seconds
def now(w, t, mood=""): return w.state("A", mood, 1e6 + t)
breath = lambda t, **k: user(vr=True, at=(0, .3 + .006 * math.sin(t * 1.4), 0), roll=85 + math.sin(t * 1.4), **k)

# at a screen: only the mouse and the keys move the head
w = afk.Watch(); t = lives(w, 280, lambda t: user()); assert now(w, t) is None and now(w, t, "away") == (afk.STILL, 4)
t = lives(w, 400, lambda t: user(), t); assert now(w, t) == (afk.STILL, 11) == now(w, t, "online")
t = lives(w, 4, lambda t: user(yaw=5), t); assert now(w, t) is None, "looked around: is back"
t = lives(w, 400, lambda t: user(yaw=5), t); assert now(w, t); w.woke("A", 1e6 + t); assert now(w, t) is None, "has said something"
w = afk.Watch(); t = lives(w, 900, lambda t: user(yaw=t % 40)); assert now(w, t, "away") is None, "«Away», but moving"
# in a headset: a living head never holds still
w = afk.Watch(); t = lives(w, 2000, lambda t: user(vr=True, at=(.05 * math.sin(t / 9), 1.6, 0), yaw=20 * math.sin(t / 7))); assert now(w, t) is None
w = afk.Watch(); t = lives(w, 2000, lambda t: user(vr=True, at=(.05 * math.sin(t / 9), .3, 0), yaw=20 * math.sin(t / 7), roll=85)); assert now(w, t) is None, "lies and looks around"
# asleep: lies and breathes, slips a little, turns over
w = afk.Watch(); t = lives(w, 400, breath); assert now(w, t) is None; t = lives(w, 200, breath, t); assert now(w, t) == (afk.ASLEEP, 10), now(w, t)
slip = lambda t: {**breath(t), "headPosition": {"x": t / 20000, "y": .3, "z": 0}}
w = afk.Watch(); t = lives(w, 6000, slip); assert now(w, t) == (afk.ASLEEP, 100), "slips by 30 cm in the end"
t = lives(w, 6, lambda t: breath(t, yaw=t * 10), t); assert now(w, t) is None
t = lives(w, 140, lambda t: breath(t, yaw=90), t); assert now(w, t)[0] == afk.ASLEEP, "has turned over"
# sits and moves little: not asleep, perhaps a film
w = afk.Watch(); sits = lambda t: user(vr=True, at=(0, 1.1 + .006 * math.sin(t), 0), yaw=2 * math.sin(t / 5)); t = lives(w, 500, sits); assert now(w, t) is None; t = lives(w, 200, sits, t); assert now(w, t)[0] == afk.STILL
# the headset is off: its sensor says so, or it is like a stone, even if it lies on its side
w = afk.Watch(); t = lives(w, 30, lambda t: user(vr=True, headset=False)); assert now(w, t)[0] == afk.OFF
w = afk.Watch(); t = lives(w, 200, lambda t: user(vr=True, roll=90)); assert now(w, t) == (afk.OFF, 3)
w = afk.Watch(); t = lives(w, 60, lambda t: user(vr=True, headset=False, yaw=t * 3)); assert now(w, t) is None, "a sensor that is wrong"
# small people move less; another world; an older mod; who leaves is forgotten
w = afk.Watch(); t = lives(w, 700, lambda t: user(vr=True, scale=.1, at=(.02 * math.sin(t / 5), .1, 0))); assert now(w, t) is None
w = afk.Watch(); t = lives(w, 130, lambda t: user(present=False)); assert now(w, t) == (afk.ELSEWHERE, 2)
old = lambda t, **k: {k_: v for k_, v in user(**k).items() if k_ not in ("vr", "headset", "headRotation", "headTilt", "scale")}
w = afk.Watch(); t = lives(w, 4000, old); assert now(w, t) is None; w.see([old(0, present=False)], 1e6 + t); assert now(w, t)[0] == afk.ELSEWHERE; w.see([], 1e6 + t); assert now(w, t) is None and not w.those
assert afk.said((afk.ASLEEP, 25)) == "похоже, спит прямо в шлеме, 25 мин" and afk.said((afk.ELSEWHERE, 0)) == "сейчас в другом мире"

# whoever talks is there, and whoever snores sleeps on
def sounds(w, seconds, how, loud, start):
    for t in range(start, start + seconds + 1): w.see([how(t)], 1e6 + t); w.hear({"A": .2 if loud(t) else .001, "nobody": 1}, 1e6 + t)
    return start + seconds
talk = lambda t: t % 10 not in (3, 7, 8)
w = afk.Watch(); t = sounds(w, 900, lambda t: user(), talk, 0); assert now(w, t) is None, "talks like a statue"
t = sounds(w, 340, lambda t: user(), lambda t: False, t); assert now(w, t)[0] == afk.STILL
w = afk.Watch(); t = sounds(w, 900, breath, talk, 0); assert now(w, t) is None, "lies and talks"
w = afk.Watch(); t = sounds(w, 900, breath, lambda t: t % 4 < 1.5, 0); assert now(w, t)[0] == afk.ASLEEP, "snores"
w = afk.Watch(); t = sounds(w, 900, lambda t: user(), lambda t: t % 60 == 0, 0); assert now(w, t)[0] == afk.STILL, "a chair creaks"

# whom she sniffs at: who is really gone, whatever the status says; two who sleep side by side as well
v = lambda x, z=0, y=1.5: {"x": x, "y": y, "z": z}
def one(id, x, z=0, **k): return {"id": id, "name": id, "pos": v(x, z), "yaw": None, "part": None, "host": False, "here": not k.get("afk"), "mood": "", **k}
P = lambda blob, **k: crowd.pick([blob], v(0), {}, k.get("nosed", {}), 1e6, lambda: .5)
sleeps = (afk.ASLEEP, 30)
assert P([one("F", 5, mood="online", afk=sleeps)])[0] == "sniff" and P([one("F", 5, mood="away")]) is None and P([one("F", 5, mood="busy", afk=sleeps)]) is None
assert P([one("F", 5, afk=sleeps), one("G", 6, afk=sleeps)])[1]["id"] == "F" and P([one("F", 5, afk=sleeps), one("G", 6, afk=sleeps)], nosed={"F": 1e6 - 9})[1]["id"] == "G"
assert P([one("F", 5, afk=sleeps), one("G", 6)])[0] == "join", "somebody there is awake"
s = crowd.sniffing(one("F", 5, crown=90), v(0)); assert s["x"] > 5.7 and crowd.apart(s["yaw"], 270) < 1, "beyond the head, not on the belly"
assert "F (общительный, похоже, спит прямо в шлеме, 30 мин)" in crowd.listed([one("F", 5, mood="sociable", afk=sleeps)], v(0))
L = live.Life; assert L.crown(user()) is None
assert crowd.apart(L.crown(user(roll=90)), 270) < 1 and crowd.apart(L.crown(user(roll=90, yaw=90)), 0) < 1, "where the top of the head points"

# the joke: in writing, about somebody who sleeps, for somebody who does not, once in a while
def life(folk, **k):
    said = []
    isk = types.SimpleNamespace(mind="ollama", grave=False, stories=types.SimpleNamespace(now=lambda: None), radio=types.SimpleNamespace(exam=types.SimpleNamespace(on=lambda *a: False)), school=types.SimpleNamespace(on=lambda *a: False),
                                people=types.SimpleNamespace(key=lambda w: w.uid), sleeper=lambda name, minutes, company: k.get("words", f"{name} {minutes}"))
    x = types.SimpleNamespace(dozed=0, last=0, glanced=0, chatted=0, asleep=False, isk=isk, chat=types.SimpleNamespace(on=lambda: False), absences=afk.Watch(), w=types.SimpleNamespace(lost=None), sociable=lambda: k.get("sociable", True), busy=lambda: False,
                              near=lambda: k.get("near", live.Who("Kot", "U-Kot")), folk=lambda: folk, feet=lambda: v(0, 0, 0), company=lambda who: "", gazes=lambda at: said.append("looks"), bubble=lambda t, **k: said.append(t), tell=lambda *a, **k: 1 / 0)
    return x, said
x, said = life([one("Mila", 3, afk=sleeps)]); L.nudge(x, lambda: False); assert said == ["looks", "Mila 30"], said
x.dozed = x.chatted = 0; L.nudge(x, lambda: False); assert len(said) == 2, "once in three hours"
for folk, k in (([one("Mila", 3, afk=sleeps)], {"sociable": False}), ([one("Mila", 3, afk=sleeps)], {"near": None}), ([one("Mila", 3, afk=(afk.STILL, 30))], {}), ([one("Mila", 30, afk=sleeps)], {}), ([one("Mila", 3, afk=sleeps, mood="busy")], {}), ([one("Mila", 3, afk=sleeps)], {"words": ""})):
    x, said = life(folk, **k); L.nudge(x, lambda: False); assert not said, (folk, k, said)
assert "похоже, спит прямо в шлеме" in afk.joke("Mila", 30, "") and "без голоса" in afk.joke("Mila", 30, "")
print("ok")
