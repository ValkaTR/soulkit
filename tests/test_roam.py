"""Freedom, see roam.py: when there is a reason to go, when it would be rude, what the mind says to it, and how it is done. No Resonite, no model."""
import standin
import math, pathlib, queue, sys, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import live, places, presence, roam, teleport, tongue

E = tongue.family("en").roam
T = 100000
v = lambda x, z=0, y=0: {"x": x, "y": y, "z": z}
def soul(id, pos, part=None, came=0, host=False, here=True, cruel=False): return {"id": id, "name": id, "pos": pos, "part": part, "host": host, "here": here, "came": came, "cruel": cruel}
P = [{"place": "ёлка", **v(100)}, {"place": "ангар", **v(0, 60)}, {"place": "рядом", **v(3)}]
def new(company=0, **k): r = roam.Roam(); r.company = T - company; [setattr(r, a, b) for a, b in k.items()]; return r
def pick(r, folk, talked=T - 100, now=T, me=v(0), places=P): return r.choose(me, folk, places, talked, now)

# somebody new, alone and far away or in another part of the world: greeted once
kot = soul("Kot", v(40), came=T - 30); hub = soul("Kot", v(1), part="hub", came=T - 30); host = soul("Host", v(2), host=True)
for f in (kot, hub): x = pick(new(), [host, f]); assert x["kind"] == "meet" and x["to"] is f
assert pick(new(), [host, {**kot, "came": T - 5}]) is None and pick(new(), [host, {**kot, "came": T - 900}]) is None and pick(new(), [host, {**kot, "came": 0}]) is None and pick(new(), [host, {**kot, "here": False}]) is None and pick(new(), [host, {**kot, "pos": v(5)}]) is None
assert pick(new(greeted={"Kot"}), [host, kot]) is None and pick(new(), [host, kot, soul("Mila", v(42))]) is None and pick(new(), [host, {**kot, "cruel": True}]) is None and pick(new(), [host, {**kot, "pos": None}]) is None
assert pick(new(), [host, kot], talked=T - 20) is None  # in the middle of a talk
# the way back by itself: the guest has left, has gone elsewhere, or nothing is said any more
def visit(folk, talked=T - 100, now=T + 60, me=v(40)): r = new(); r.went("meet", "Kot", {"place": "home", **v(0)}, T); return pick(r, folk, talked, now, me), r
x, r = visit([host]); assert x["kind"] == "back" and x["to"]["id"] == "Host" and x["gone"] and x["met"] and r.greeted == {"Kot"}
x, _ = visit([]); assert x["kind"] == "back" and x["to"]["place"] == "home" and x["with"] == 0
assert visit([host, soul("Kot", v(42))])[0] is None and visit([host, soul("Kot", v(90))])[0]["kind"] == "back" and visit([host, soul("Kot", v(42), part="hub")])[0]["kind"] == "back"
assert visit([host, soul("Kot", v(42))], now=T + 300)[0]["kind"] == "back" and visit([host, soul("Kot", v(42))], talked=T + 200, now=T + 300)[0] is None
x, r = visit([{**host, "pos": v(41)}]); assert x is None and r.trip is None, "they have come to it"
x, _ = visit([host, soul("A", v(-90)), soul("B", v(-91)), soul("C", v(-92))]); assert x["to"]["id"] == "A" and x["with"] == 3, "where most people are"
for w, a in (("хочу", 1), ("подойду.", 1), ("хочу подойти", 1), ("пойду", 1), ("иду", 1), ("да", 1), ("не хочу", 0), ("не пойду", 0), ("не подойду", 0), ("останусь", 0), ("нет", 0)): assert bool(roam.WANTS.search(w)) == bool(a), w
# what it says in a talk that it will do, it does within half a minute
find = places.Places.called
Q = [{"about": "", "phrase": "", **p} for p in P]
for s, a in (("Хорошо. Прогуляюсь по ангару. Тишина приятна.", "ангар"), ("Я иду гулять по ангару.", "ангар"), ("Пойду к ёлке!", "ёлка"), ("Пойду погуляю.", "any"), ("Я не пойду в ангар.", None), ("Потом пойду к ёлке.", None), ("Иду к тебе!", None), ("Ухожу спать.", None), ("Пойду к ёлке?", None), ("Я люблю ангар.", None), ("Если хочешь, пойду к ёлке.", None)):
    x = roam.vow(s, Q, find); assert (x["place"] if isinstance(x, dict) else x) == a, (s, x)
assert E.vow("Fine. I'll go for a walk.", Q, find) == "any" and E.vow("I will not go for a walk", Q, find) is None and E.vow("Later I'll go for a walk.", Q, find) is None
r = new(); r.says("Прогуляюсь по ангару.", Q, find, T, lambda: .5); assert r.next <= T + 15 and pick(r, [host], T - 1, T + 10, places=Q) is None
x = pick(r, [host], T + 14, T + 16, places=Q); assert x["kind"] == "stroll" and x["vowed"] and x["to"]["place"] == "ангар" and r.vowed is None, "also while they still talk"
r = new(); r.says("Прогуляюсь по ангару.", Q, find, T, lambda: 0); assert r.heard("никуда не уходи", False, T) and pick(r, [host], T, T + 1, places=Q) is None
r = new(); r.put(T); assert not r.says("Прогуляюсь по ангару.", Q, find, T), "it has been called here"
r = new(); r.says("Прогуляюсь по ангару.", Q, find, T, lambda: 0); assert pick(r, [host], T, T + 1, v(1, 60), Q) is None, "it is there already"
r = new(); r.says("Прогуляюсь по ангару.", Q, find, T, lambda: 0); assert not (pick(r, [host], T + 998, T + 999, places=Q) or r.vowed), "too late"

# alone for a while: to the others, not to a single stranger; else for a walk
far2 = [soul("A", v(50)), soul("B", v(52))]
assert pick(new(300), far2)["kind"] == "join" and pick(new(10), far2) is None and pick(new(300, last={"join": T - 60, "stroll": T}), far2) is None and pick(new(300), [{**host, "pos": v(70)}])["kind"] == "join"
x = pick(new(300), []); assert x["kind"] == "stroll" and {p["place"] for p in x["places"]} == {"ёлка", "ангар"} and pick(new(300), [soul("A", v(50))])["kind"] == "stroll" and pick(new(300), [], places=[]) is None
assert pick(new(), [host], talked=T - 1000)["kind"] == "stroll" and pick(new(), [host], talked=T - 1000, places=P[2:]) is None
r = new(); r.went("stroll", None, {"place": "home", **v(0)}, T); assert pick(r, [host], now=T + 60, me=v(100)) is None and pick(r, [host], now=T + 200, me=v(100))["to"]["id"] == "Host"
# away from somebody cruel, whatever else: to people who are not with them, else to a place; not for ever
bad = soul("Bad", v(3), cruel=True)
x = pick(new(until=math.inf), [bad, *far2], talked=T); assert x["kind"] == "flee" and x["to"]["id"] == "A" and x["id"] == "Bad"
x = pick(new(), [bad, soul("C", v(4))], talked=T); assert x["kind"] == "flee" and x["to"]["place"] == "ёлка" and pick(new(hops={"Bad": roam.HOPS}), [bad], talked=T) is None and pick(new(), [{**bad, "pos": v(30)}], talked=T) is None and pick(new(), [bad], talked=T, places=[]) is None
# «никуда не уходи»
r = new(); assert r.heard("никуда не уходи", True, T) is True and r.until == math.inf and pick(r, [host, kot]) is None and r.heard("можешь гулять", False, T) is None and r.heard("можешь гулять", True, T) is False and pick(r, [host, kot])
assert r.heard("побудь тут", False, T) is True and pick(r, [host, kot]) is None and pick(r, [host, {**kot, "came": T + 700}], now=T + 730); r.put(T); assert r.until == T + roam.STAYS and r.trip is None
for t in ("Стой здесь!", "останься со мной", "не уходи", "жди меня здесь", "не исчезай отсюда"): assert roam.STAY.search(t), t
for t in ("привет", "не стой здесь", "я стою здесь", "не уходи от темы разговора"): assert not roam.STAY.search(t) and not roam.FREE.search(t), t
assert roam.FREE.search("иди погуляй") and E.STAY.search("please stay here") and not E.STAY.search("don't stay here") and E.STAY.search("don't go away") and E.FREE.search("you can go now")
# what the mind says
x = {"kind": "stroll", "places": P[:2], "with": 0}; a = roam.answer("Решение: хочу\nКуда: ангар\nЗдесь: нет\nТам: Тихо тут.", x); assert a == {"here": "", "there": "Тихо тут.", "to": P[1]} and roam.answer("Решение: не хочу\nЗдесь: Мне и тут хорошо.", x) is None and roam.answer("не знаю", x) is None
assert roam.answer("Я вернулся. Тихо. И снег.\nЕщё строка", {"kind": "back", "to": host})["there"] == "Я вернулся. Тихо."
assert roam.answer("Решение: иду к Вальке. Там: привет, Валя.\nВетер.", {"kind": "join", "to": host}) == {"here": "", "there": "привет, Валя.", "to": host}
q = "".join(E.asks({"kind": k, "to": {"name": "Kot"}, "places": P[:0], "with": n, "gone": g, "met": m}, "Garnet hub", g, ["Mila"] * n) for k, n, g, m in (("meet", 1, 0, 0), ("meet", 1, 1, 0), ("join", 1, 0, 0), ("join", 3, 0, 0), ("back", 2, 1, 1), ("back", 0, 0, 1), ("back", 1, 0, 0), ("stroll", 0, 0, 0))) + E.CARD + E.told(True, True) + E.told(True, False) + E.told(False, True)
assert not tongue.RUSSIAN.search(q), q; assert E.answer("Decision: want to\nHere: none\nThere: Hi there!", {"kind": "meet", "to": kot})["there"] == "Hi there!"

assert roam.answer("Решение: хочу", {"kind": "meet", "to": kot})["there"].startswith("Привет, Kot.")  # a guest is never met in silence

# how it is done: it says goodbye, jumps, greets; and stays when somebody speaks meanwhile, or when it is needed here
def life(wish={"here": "Я сейчас.", "there": "Добро пожаловать."}, **k):
    L = live.Life.__new__(live.Life); L.did = []; L.notes = lambda *a: None; now = time.time(); L.flesh = types.SimpleNamespace(home="/nowhere")
    us = [{"id": "U-H", "name": "Host", "isLocal": True, "present": True, "headPosition": v(2), "rootSlot": {"$ref": "h"}}, {"id": "U-K", "name": "Kot", "isLocal": False, "present": True, "headPosition": v(40), "rootSlot": {"$ref": "k"}}]
    def call(tool, **a): return {"users": us} if tool == "users" else {"global": {"position": v(0)}} if tool == "get_slot_transform" else {"name": "s", "active": True}
    idle = types.SimpleNamespace(on=lambda *a: False)
    pe = types.SimpleNamespace(key=lambda w: w.uid, called=lambda key, name, to: name, keys=lambda: [])
    L.isk = types.SimpleNamespace(grave=k.get("grave"), stories=types.SimpleNamespace(now=lambda: None), people=pe, limits=types.SimpleNamespace(left=lambda w: 0), radio=types.SimpleNamespace(exam=idle), school=types.SimpleNamespace(on=lambda key, now: k.get("lesson", False)), places=types.SimpleNamespace(known=lambda w: []),
                                  roam=lambda x, part, known, near: L.did.append(x["kind"]) or (wish and {**wish, "to": x["to"]}))
    L.w = types.SimpleNamespace(call=call, name="Home", me={"headPosition": v(0)}); L.asleep, L.growth, L.chat = False, None, idle; L.body = types.SimpleNamespace(user=True, slots={}, id="s", carried=lambda: k.get("held", False)); L.busy = lambda: False
    L.last, L.came, L.rover = now - 100, {"U-K": ("Kot", now - 30)}, roam.Roam(); L.tell = lambda t, **a: L.did.append(t); L.leap = lambda goal, who, asker, among, at=None, ahead=0: L.did.append((goal, asker and asker["id"], ahead))
    L.joins = lambda blob, folk, u, who, stop, sniffs=False: L.did.append(("joins", u["id"])) or not k.get("cut"); L.wave = lambda: L.did.append("wave")
    L.wander(k.get("busy", lambda: False)); return L
L = life(); assert L.did == ["meet", "Я сейчас.", ("joins", "U-K"), "wave", "Добро пожаловать."] and L.rover.trip["home"]["x"] == 0 and L.rover.greeted == {"U-K"}, L.did
L = life(None); assert L.did == ["meet"] and L.rover.trip is None and L.rover.greeted == {"U-K"}
for k in ({"grave": True}, {"lesson": True}, {"held": True}, {"busy": lambda: True}): assert life(**k).did == [], k
n = []; L = life(busy=lambda: n.append(1) or len(n) > 1); assert L.did == ["meet"] and L.rover.trip is None  # somebody has spoken while it thought
L = life(cut=True); assert L.did == ["meet", "Я сейчас.", ("joins", "U-K")] and L.rover.trip is None  # spoken to on the way: no wave and no greeting
# «В сети»: she comes and waves, and says nothing; busy: she stays
real = presence.mode
for m, did in ((presence.ONLINE, [("joins", "U-K"), "wave"]), (presence.BUSY, []), (presence.AWAY, []), (presence.INVISIBLE, [])): presence.mode = lambda home, m=m: m; assert life().did == did, m
presence.mode = real
# visits: after some silence to people nearby, not to the same ones again, not to busy ones; those who are away are sniffed at
near = [soul("A", v(8)), soul("B", v(8, 1.5))]; x = pick(new(), near, talked=T - 400); assert x["kind"] == "visit" and x["with"] == 2 and pick(new(), near, talked=T - 100) is None
r = new(); r.went("visit", now=T - 500, blob=near); assert pick(r, near, talked=T - 400) is None and pick(r, near, talked=T + 1600, now=T + 2000)["kind"] == "visit"
assert pick(new(), [{**p, "mood": "busy"} for p in near], talked=T - 400) is None and pick(new(), [near[0], {**near[1], "mood": "busy"}], talked=T - 400)["to"]["id"] == "A"
x = pick(new(), [{**near[0], "here": False}], talked=T - 400); assert x["kind"] == "sniff"; r = new(); r.went("sniff", now=T, blob=x["blob"]); assert pick(r, [{**near[0], "here": False}], talked=T, now=T + 500, places=[]) is None
assert pick(new(), [host, *near], talked=T - 400) is None and pick(new(), [host, *near], talked=T - 800)["kind"] == "visit"  # with the host she stays longer
q = E.asks({"kind": "visit", "to": {"name": "A"}, "blob": near, "with": 2}, "", False, ["Mila"]); assert not tongue.RUSSIAN.search(q) and "A, B" in q and "goodbye" not in q, q
print("ROAM OK")
