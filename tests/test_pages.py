"""Checks the pages with her last answers, and that boops leave an answer alone. No model and no Resonite needed."""
import standin
import datetime, pathlib, queue, re, sys, time, threading, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import limits, live, pages


class World:
    def __init__(self):
        self.now, self.calls = {}, 0

    def call(self, tool, ops):
        self.calls += 1
        for o in ops:
            self.now[o["args"]["id"]] = o["args"]["members"]


w = World()
P = pages.Pages(w, "text", "number", "back", "forth", "close")
bare = lambda s: re.sub(r"^\[(?:\d{4}-\d\d-\d\d )?\d\d:\d\d:\d\d\] (?:" + re.escape(pages.character.me.tag) + ": )?", "", s)  # without the time, which has its own checks below
sees = lambda: (bare(w.now["text"]["Content"]), w.now["number"]["Content"])
P.turn(-1)  # nothing there yet
assert not w.calls

# passing words make room, answers stay
P.add("Хм...", True)
P.add("один")
assert sees() == ("один", "1/1 · последнее")
P.add("Ай!", True)
assert sees() == ("Ай!", "2/2 · последнее")
P.turn(-1)
assert sees() == ("один", "1/2") and w.now["text"]["Color"] == pages.colour(pages.FADED)
P.turn(-1)
assert sees()[1] == "1/2" and w.now["back"]["Color"] == pages.colour(pages.OFF)

# a reader is not disturbed by a boop, only by an answer; a growing answer does not pull them back
P.add("Бип!", True, polite=True)
assert sees() == ("один", "1/2")
P.add("два")
assert sees() == ("два", "2/2 · последнее")
P.turn(-1)
P.more("два слова")
assert sees() == ("один", "1/2")
P.turned -= pages.READING + 1
P.add("Бип!", True, polite=True)
assert sees() == ("Бип!", "3/3 · последнее")

# only the last ten, and the page being read stays the same one
P.clear()
for i in range(12):
    P.add(f"<b>{i}")
assert sees() == ("‹b›11", "10/10 · последнее") and P.pages[0]["text"] == "<b>2"
P.turn(-3)
P.add("Ай!", True, polite=True)
assert sees() == ("‹b›8", "6/10")
n = w.calls
P.show()
assert w.calls == n  # nothing changed, nothing sent

# closing: the newer one takes its place, or the one before; at the end the greeting
P.clear(); P.default = "Привет! Я Душа."
for t in ("один", "два", "три"): P.add(t)
P.turn(-1); P.close(); assert sees() == ("три", "2/2 · последнее")
P.close(); assert sees() == ("один", "1/1 · последнее") and w.now["close"]["Color"] == pages.colour(pages.NEW)
P.close(); assert sees() == ("Привет! Я Душа.", "1/1 · последнее") and w.now["close"]["Color"] == pages.colour(pages.OFF)
P.close(); assert sees()[0] == "Привет! Я Душа."
P.add("новое"); assert sees() == ("новое", "1/1 · последнее")
# closed while it grows: the rest of it does not come back, nor into another page
P.add("отв"); P.close(); P.more("ответ целиком"); P.about({"private": True}, "я", True); assert sees() == ("новое", "1/1 · последнее") and not P.pages[0].get("talk")
P.replace("Тсс"); assert sees() == ("Тсс", "2/2 · последнее")  # and hushing her takes no other page away
P.default = "..."

# while people wait the seconds count up, and the answer remembers how long it took; a tick that comes too late touches nothing
T = pages.Pages(w, "text", "number", "back", "forth", "close"); start = __import__("time").time(); T.add("Думаю...", True, since=start - 3.5); p = T.newest
assert T.tick(p, "Думаю...") and sees()[0] == "Думаю... 3 сек." and T.tick(p, "Ищу в Википедии...") and sees()[0] == "Ищу в Википедии... 3 сек."
T.add("Смотрю...", True, since=start); assert not T.tick(p, "Думаю...") and T.tick(T.newest, "Смотрю...") and sees()[0] == "Смотрю... 3 сек."; p = T.newest  # the same wait goes on
T.add("Ответ"); assert sees() == ("Ответ", "1/1 · последнее · 3 сек.") and not T.tick(p, "Смотрю...") and sees()[0] == "Ответ"
T.add("Бип!", True); T.add("Ещё"); assert sees() == ("Ещё", "2/2 · последнее")

# what she was asked stands with her answer, also when the pages are turned; a secret message is not left there for others
Q = pages.Pages(w, "text", "number", "back", "forth", "close", "asked"); q = lambda: (bare(w.now["asked"]["Content"]), bare(w.now["text"]["Content"]))
Q.add("Хм...", True, asked="Кот: ты <b>кто?\nа?"); assert q() == ("Кот: ты ‹b›кто? а?", "Хм...")
Q.add("Я Душа", asked="Кот: ты кто?"); Q.more("Я Душа, мышка"); Q.about({"private": False}, "я", False); assert q() == ("Кот: ты кто?", "Я Душа, мышка")
Q.add("Бип!", True); assert q() == ("", "Бип!"); Q.turn(-1); assert q() == ("Кот: ты кто?", "Я Душа, мышка") and w.now["asked"]["Color"] == pages.colour(pages.ASKED_OLD)
Q.add("Никому не скажу", asked="Кот: я боюсь высоты"); t = {"private": True}; Q.about(t, "я", True); assert q()[0]; Q.guard(lambda who: False); assert "высоты" not in str(Q.pages)
Q.add("Никому не скажу", asked="Кот: я боюсь высоты"); Q.about(t, "я", False); assert q() == ("", "Никому не скажу")
# when it was: of the message the moment it came, of her answer the moment it began; with the date only if it was not today
T2 = pages.Pages(w, "text", "number", "back", "forth", "close", "asked"); both = lambda: (w.now["asked"]["Content"], w.now["text"]["Content"]); tag = pages.character.me.tag
T2.add("Думаю...", True, asked="Кот: мяя", since=time.time()); assert re.fullmatch(r"\[\d\d:\d\d:\d\d\] Кот: мяя", both()[0]) and both()[1] == "Думаю..."
T2.newest["sent"] = datetime.datetime.combine(datetime.date.today(), datetime.time(7, 6, 15)).timestamp(); T2.add("мрмрмрм", asked="Кот: мяя"); T2.newest["at"] = T2.newest["sent"] + 29; T2.more("мрмрмрм")
assert both() == ("[07:06:15] Кот: мяя", f"[07:06:44] {tag}: мрмрмрм"); T2.add("снова", asked="Кот: мяя"); assert T2.newest["sent"] > T2.pages[0]["sent"] or T2.newest["at"] - T2.newest["sent"] < 1; T2.turn(-1)
day = datetime.datetime(2027, 1, 1, 7, 6, 15).timestamp(); T2.pages[0].update(sent=day, at=day + 29); T2.day = datetime.date(2000, 1, 1); T2.guard(lambda who: True)
assert both() == ("[2027-01-01 07:06:15] Кот: мяя", f"[2027-01-01 07:06:44] {tag}: мрмрмрм") or datetime.date.today() == datetime.date(2027, 1, 1); assert pages.clock(0).startswith("[19") and T2.day == datetime.date.today()
Q.add("Ого", asked="Кот: " + "а" * 999); assert len(q()[0]) == pages.ROOM + 3

# secrets
P.clear()
open_, private = {"private": False}, {"private": True}
P.add("обычный"); P.about(open_, "я", True)
P.add("тайна"); P.about(private, "я", True)
P.guard(lambda who: True)
assert sees() == ("тайна", "2/2 · последнее")
P.guard(lambda who: False)
assert sees() == ("обычный", "1/1 · последнее")
P.add("тайна при всех"); P.about(private, "я", False)
P.guard(lambda who: False)
assert sees()[0] == "тайна при всех"  # it can be read
P.add("дальше"); P.about(open_, "я", False)
assert [p["text"] for p in P.pages] == ["обычный", "дальше"]  # but it does not stay
open_["private"] = True  # "that was a secret"
P.guard(lambda who: False)
assert sees() == ("...", "1/1 · последнее")

# boops: a reply only when she is not busy with somebody
told, felt = [], []


class Stop(Exception):
    pass


def boops(quiet=False, busy=False, answered=-5, many=False):
    told.clear(), felt.clear()
    now = datetime.datetime.now().astimezone()
    events = queue.Queue()
    for e in ((now, live.Who("Кот", "U-Kot"), "boop", (3, quiet)), Stop()):
        events.put(e)
    L = live.Life.__new__(live.Life)
    L.w, L.ids, L.eyes, L.pages = types.SimpleNamespace(name="test"), {}, None, P
    L.isk = types.SimpleNamespace(cfg={}, limits=limits.Limits("/nowhere"), state=types.SimpleNamespace(boop=lambda: felt.append(1)), log=lambda *a, **k: None,
                                  people=types.SimpleNamespace(key=lambda who: who.uid), reminders=types.SimpleNamespace(soon=dict), letters=types.SimpleNamespace(waiting=list), sulks=types.SimpleNamespace(boop=lambda key, free: many and free))
    L.busy, L.turn_to, L.answered = lambda: busy, lambda who: None, now + datetime.timedelta(seconds=answered)
    L.tell = lambda t, **k: told.append(t)
    old, live.Ears = live.Ears, lambda *a: types.SimpleNamespace(start=lambda: None, events=events)
    try:
        L.run()
    except Stop:
        pass
    finally:
        live.Ears = old
    return len(told), len(felt)


assert boops() == (1, 1)
assert boops(many=True) == (1, 1) and boops(many=True, busy=True) == (0, 1)  # a silly grudge is one reply too, and waits as well
assert boops(quiet=True) == boops(busy=True) == boops(answered=5) == (0, 1)  # it waited in the queue behind her answer
print("ok")
