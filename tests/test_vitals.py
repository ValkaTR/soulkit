"""metrics.Vitals: she feels her computer, and complains when it is bad for a while. The numbers are played."""
import standin
import collections, pathlib, re, sys, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import live, metrics, tongue

V = metrics.Vitals()
assert metrics.feeling(None) == "" and metrics.feeling(V) == "" and V.trouble() is None
real = V.measure(); assert real["memory"] and 0 <= V.measure()["load"] <= 1 and real["space"] > 0
def be(n=4, **x): V.said = 0; V.last = collections.deque([{"cpu": 60, "gpu": 45, "disk": 40, "load": .3, "memory": .4, "space": 100, **x}] * n, maxlen=metrics.STAYS)

for x, word in (({}, "тепло"), ({"cpu": 40, "gpu": 30, "disk": 30}, "прохладно"), ({"cpu": 79}, "жарковато"), ({"cpu": 95}, "очень жарко"), ({"load": .95}, "тяжело"), ({"memory": .95}, "тесно"), ({"cpu": None, "gpu": None, "disk": None}, "легко")):
    be(**x); assert word in metrics.feeling(V), x
    assert not re.search(r"\d+ ?(?:°|%)", metrics.feeling(V)), "a feeling has no numbers"
be(); V.last[-1] = {**V.last[-1], "cpu": 99}; assert "тепло" in metrics.feeling(V), "a short peak is nothing"

# complaints: only when it lasts, and then an hour of silence
be(cpu=95); assert V.trouble() == ("cpu", 95); V.said = time.time(); assert V.trouble() is None; V.said -= 3601; assert V.trouble()
be(3, cpu=95); assert V.trouble() is None; be(cpu=95); V.last[1] = {**V.last[1], "cpu": 80}; assert V.trouble() is None
for x in ({"gpu": 90}, {"disk": 80}, {"memory": .98}, {"space": 2}): be(**x); assert V.trouble()[0] == [*x][0]
be(cpu=88, memory=.9); assert V.trouble() is None
en = tongue.family("en").metrics
for k in ("cpu", "gpu", "disk", "memory", "space"): assert "95" in metrics.complaint(k, 95) and not re.search("[а-я]", en.complaint(k, 95), re.I)
be(cpu=95); assert "very hot" in en.feeling(V) and not re.search("[а-я]", en.feeling(V), re.I)

# which words bring the numbers
for t in ("Тебе не жарко?", "Ты не устал?", "Как ты себя чувствуешь?", "На каком компьютере ты живёшь?", "Какая у тебя температура?"): assert metrics.note(t, {}), t
for t in ("Are you hot?", "How do you feel?", "What computer do you run on?"): assert en.note(t, {}), t
for t in ("Как ты?", "Мне жарко", "Я устал", "На улице тепло", "Расскажи о себе"): assert not metrics.note(t, {}), t

# to whom and when it is said
def house(present=True, host=True, **life):
    h = live.House.__new__(live.House); h.vitals, h.moving, h.given = V, False, []
    h.give = h.given.append
    h.life = types.SimpleNamespace(**{"asleep": False, "busy": lambda: False, "isk": types.SimpleNamespace(grave=False), "w": types.SimpleNamespace(call=lambda tool: {"users": [{"isLocal": host, "present": present}]}), **life})
    be(cpu=95); h.ails(); return h.given
assert len(house()) == 1 and V.said and house()[0][2] == "paper"
assert not house(present=False) and not house(host=False) and not house(asleep=True) and not house(busy=lambda: True) and not house(isk=types.SimpleNamespace(grave=True))
print("VITALS OK")
