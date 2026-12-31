"""Checks her reminders without a model and without Resonite: whose clock counts, what is written down, and that she speaks up only when the person is near."""
import standin
import datetime, json, pathlib, queue, sys, tempfile, threading, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import chat, live, mind, people, reminders, tongue

R, E = reminders, tongue.family("en").reminders
for t in ("напомни мне завтра в 9 позвонить маме", "Напомнишь про чай через час?", "какие у меня напоминания", "поставь таймер на 5 минут", "не дай мне забыть про торт"): assert R.WISH.search(t), t
for t in ("ты напоминаешь мне кота", "он мне напомнил о доме", "привет", "поставь музыку"): assert not R.WISH.search(t), t
for t in ("remind me at nine to call mum", "set a timer for 5 minutes", "what are my reminders?"): assert E.WISH.search(t), t
assert not E.WISH.search("you remind everyone of a cat")

# her line about the time
here = datetime.datetime(2026, 12, 27, 15, 0); D = lambda *a: (None, datetime.datetime(*a))
for t, want in (("2026-12-28 09:00", D(2026, 12, 28, 9, 0)), ("2026-12-27 21:00", D(2026, 12, 27, 21, 0)), ("2026-12-27 09:00", D(2026, 12, 28, 9, 0)), ("2026-12-26 09:00", None), ("2026-02-30 09:00", None), ("2036-01-01 09:00", None),
                ("через 90 минут", (5400, None)), ("через 1 час 30 минут", (5400, None)), ("через 2 дня", (172800, None)), ("через 1,5 часа", (5400, None)), ("через 30 секунд", (30, None)), ("неясно", None), ("через 5 попугаев", None), ("через 0 минут", None)):
    assert R.when(t, here) == want, (t, R.when(t, here))
assert E.when("in 90 minutes", here) == (5400, None) == E.when("in 1 hour 30 min", here) and E.when("in 2 days", here) == (172800, None)

# --- the profile
home = pathlib.Path(tempfile.mkdtemp()); (home / "soul.md").write_text("Ты Душа."); (home / "config.json").write_text(json.dumps({"mind": "ollama", "ollama": {"model": "m", "host": "http://localhost:9", "num_ctx": 1}}))
answers, asked = [], []
def model(cfg, system, messages, exact=False, trace=None):
    asked.append((system, messages[-1]["content"])); a = answers.pop(0)
    if isinstance(a, Exception): raise a
    yield a
mind.MINDS["ollama"] = model; I = mind.Soul("ollama", home); M = I.reminders
KOT, MILA, V = live.Who("Kot", "U-Kot"), live.Who("Mila", "U-Mila"), live.Who("ValkaTR", None, True)
utc = lambda: datetime.datetime.now(datetime.timezone.utc)
def reads(do, when="неясно", about="нет", number="нет", repeat="нет"): return f"Дело: {do}\nНомер: {number}\nКогда: {when}\nПовтор: {repeat}\nО чём: {about}"
def ask(text, answer, key="U-Kot", offset=180, alone=True, secret=False):
    seen.clear(); return M.request(key, text, offset, alone, secret, lambda s, t: (seen.append(t), answer)[1])
seen = []
# midnight and the New Year the program reads by itself, whatever a small mind reckons; a mistake said to be one is moved, and nothing is promised that is not there
eve = datetime.datetime(2026, 12, 31, 22, 13)
for w, a in (("Поставь напоминание на Новый год, поздравь всех с Новым годом.", 1), ("Неправильно, надо поставить напоминание в полночи в 00.", 1), ("напомни в полночь", 1), ("напомни в 00:00", 1), ("напомни в 12 ночи", 1), ("напомни завтра в полночь", 0), ("напомни за час до Нового года", 0), ("напомни в 20:00 поздравить маму с Новым годом", 0), ("напомни вечером купить подарки на новый год", 0), ("напомни через час про новый год", 0), ("напомни в 10 про чай", 0), ("напомни в 0", 1), ("напомни в 05:30", 0)):
    assert (R.plainly(w, eve) == datetime.datetime(2027, 1, 1)) == bool(a), w
assert R.plainly("на Новый год", datetime.datetime(2027, 1, 1, 0, 5)) == datetime.datetime(2028, 1, 1) and R.when("через 3 дня в 23:59", eve) == (None, datetime.datetime(2027, 1, 3, 23, 59))
story = "Дело новое, перенести или отменить последнее.\nНомер один, так как оно одно.\nКогда через два дня, то есть 2027-01-03 00:00.\nО чём поздравить всех."
for wild in (story, reads("новое", "2030-01-03 00:00", "поздравить всех"), reads("перенести", "через 2 дня", number="1"), reads("новое", "через 2 дня", "поздравить", number="1")):
    M.save("U-NY", []); ask("напомни через 3 дня поздравить всех с Новым годом", reads("новое", "через 3 дня", "поздравить всех с Новым годом"), key="U-NY")
    out = ask("Неправильно, надо поставить напоминание в полночи в 00.", wild, key="U-NY"); x = M.of("U-NY"); assert "перенесла" in out and len(x) == 1 and x[0]["local"].endswith(" 00:00") and x[0]["text"] == "поздравить всех с Новым годом", (wild, x, out)
    assert x[0]["local"][:10] == f"{R.clock(180) + datetime.timedelta(1):%Y-%m-%d}"
assert len(seen) == 1; ask("Неправильно, поменяй", story, key="U-NY"); assert len(seen) == 2 and "не по форме" in seen[1], "asked again when it was no answer"
assert "Ничего не записано и не изменено" in ask("напомни мне то самое", story, key="U-NY") and len(M.of("U-NY")) == 1
assert "ко всем, кто рядом" in R.due(M.of("U-NY")) and "Обратись к нему по имени" in R.due([{**M.of("U-NY")[0], "text": "позвонить маме"}])
E = tongue.family("en").reminders; assert E.plainly("remind me at midnight", eve) == E.plainly("set a reminder for the New Year", eve) == datetime.datetime(2027, 1, 1) and E.plainly("remind me tomorrow at midnight", eve) is None and E.plainly("remind me at 9 about the new year", eve) is None and E.TO_ALL.search("wish everyone a happy new year")
M.lately.clear(); M.asked.clear()
# nine o'clock is nine on their wall, not on hers
for offset in (180, -480, 345):
    tomorrow = R.clock(offset) + datetime.timedelta(days=1); out = ask("напомни завтра в 9 позвонить маме", reads("новое", f"{tomorrow:%Y-%m-%d} 09:00", "позвонить маме"), offset=offset); x = M.of("U-Kot")[-1] if offset == 180 else M.of("U-Kot")[0]
    x = next(y for y in M.of("U-Kot") if y["utc"] == offset); at = datetime.datetime.fromisoformat(x["at"]).astimezone(datetime.timezone.utc) + datetime.timedelta(minutes=offset)
    assert abs((at.replace(tzinfo=None) - tomorrow.replace(hour=9, minute=0, second=0, microsecond=0)).total_seconds()) < 90 and x["local"][11:] == "09:00" and "09:00" in out and "позвонить маме" in out and f"{R.clock(offset):%Y-%m-%d %H:%M}"[:15] in seen[0], (offset, x, out)
assert len(M.of("U-Kot")) == 3 and "не видишь" not in out and "не видишь" in ask("напомни завтра", reads("новое", f"{tomorrow:%Y-%m-%d} 12:00", "x"), key="U-Z", offset=None)
# her mind did not say what it is about: their own words are kept, and not «то, о чём он просил»
tomorrow = R.clock(180) + datetime.timedelta(days=1); ask("поставь «чайное» напоминание, чтобы я выпил чай", reads("новое", f"{tomorrow:%Y-%m-%d} 12:00", ""), key="U-Y"); assert M.of("U-Y")[0]["text"] == "просьба была такая: «поставь чайное напоминание, чтобы я выпил чай»", M.of("U-Y")
# on the day their clock counts, wherever they are by then
x = {"text": "x", "at": (utc() + datetime.timedelta(hours=1)).isoformat(), "local": f"{R.clock(120):%Y-%m-%d %H:%M}"}
assert M.ripe(x, 120) and M.ripe(x, 180) and not M.ripe(x, 60) and not M.ripe(x) and not M.ripe({**x, "local": None}, 180) and M.ripe({**x, "local": None, "at": utc().isoformat()}, -480)
# move, cancel, show
M.save("U-Kot", []); ask("напомни через час про чай", reads("новое", "через 1 час", "чай")); ask("напомни через два часа про торт, это секрет", reads("новое", "через 2 часа", "торт"), secret=True)
assert [x["text"] for x in M.of("U-Kot")] == ["чай", "торт"] and M.of("U-Kot")[0]["local"] is None and [x["secret"] for x in M.of("U-Kot")] == [False, True]
out = ask("какие у меня напоминания", reads("показать"), alone=False); assert "чай" in out and "торт" not in out and "торт" not in seen[0] and "по секрету (1)" in out
assert "торт" in ask("какие у меня напоминания", reads("показать")) and "непонятно, какое" in ask("отмени напоминание", reads("отменить", number="2"), alone=False) and len(M.of("U-Kot")) == 2
out = ask("перенеси чай, напомни через 3 часа", reads("перенести", "через 3 часа", "чай", "1")); assert "перенесла" in out and [x["text"] for x in M.of("U-Kot")] == ["торт", "чай"]
assert "программа отменила" in ask("отмени все напоминания", reads("отменить", number="все")) and M.of("U-Kot") == [] and "нет" in ask("какие напоминания", reads("показать"))
# without the word itself: only for somebody who has one, or just after it was spoken of
M.lately.clear(); assert not M.wanted("U-Kot", "отмени чай") and not M.wanted("U-Kot", "нет, в восемь")
ask("напомни через час про чай", reads("новое", "через 1 час", "чай")); assert M.wanted("U-Kot", "отмени чай") and M.wanted("U-Kot", "нет, в восемь") and M.wanted("U-Kot", "перенеси чай") and not M.wanted("U-Kot", "спасибо") and not M.wanted("U-Mila", "отмени чай")
ask("нет, через два часа", reads("перенести", "через 2 часа", number="1")); assert "Только что: записано" in seen[0] and "чай" in seen[0] and len(M.of("U-Kot")) == 1
M.lately.clear(); assert M.wanted("U-Kot", "отмени чай") and not M.wanted("U-Kot", "нет, в восемь")
M.save("U-Kot", []); M.said("U-Kot", [{"text": "чай", "secret": False}]); assert M.wanted("U-Kot", "отложи на 10 минут"); ask("отложи на 10 минут", reads("новое", "через 10 минут", "чай")); assert "ты напомнила ему: «чай»" in seen[0] and M.of("U-Kot")[0]["text"] == "чай"
M.said("U-Kot", [{"text": "торт", "secret": True}]); ask("отложи на час", reads("нет"), alone=False); assert "торт" not in seen[0]
M.save("U-Kot", []); M.lately.clear()
# what cannot be done is said and not written down
assert "не ему" in ask("напомни Миле про чай", reads("другому", "через 1 час", "чай")) and ask("напомни, как тебя зовут", reads("нет")) == "" and "аккаунт" in ask("напомни через час", reads("новое", "через 1 час"), key=None) and not M.of("U-Kot")
out = ask("напомни про чай", reads("новое", "неясно", "чай")); assert "спроси, когда" in out and not M.of("U-Kot") and M.wanted("U-Kot", "в девять") and not M.wanted("U-Mila", "в девять")
out = ask("через десять минут", reads("новое", "через 10 минут", "чай")); assert "Ранее он сказал: напомни про чай" in seen[0] and M.of("U-Kot")[0]["text"] == "чай" and not M.wanted("U-Kot", "привет")
assert "только один раз" in ask("напоминай почаще пить", reads("новое", "через 1 час", "пить", repeat="да"))
# again and again: at most twenty times, and never beyond two years
DT = datetime.datetime; O = R.often
assert [O(t) for t in ("каждый день", "каждые 2 недели", "Каждый месяц", "каждый год", "каждые 30 минут", "каждую 1 минуту", "каждый час", "будни", "выходные", "понедельник, среда", "нет", "да", "неясно")] == [
    {"n": 1, "unit": "day"}, {"n": 2, "unit": "week"}, {"n": 1, "unit": "month"}, {"n": 1, "unit": "year"}, {"n": 30, "unit": "minute"}, {"n": R.SHORTEST, "unit": "minute"}, {"n": 1, "unit": "hour"}, {"days": [0, 1, 2, 3, 4]}, {"days": [5, 6]}, {"days": [0, 2]}, None, None, None]
assert [E.often(t) for t in ("every day", "every 2 weeks", "weekdays", "weekend", "Monday, Wednesday", "every 30 minutes", "none")] == [{"n": 1, "unit": "day"}, {"n": 2, "unit": "week"}, {"days": [0, 1, 2, 3, 4]}, {"days": [5, 6]}, {"days": [0, 2]}, {"n": 30, "unit": "minute"}, None]
L8 = lambda t, how, after, day=None: R.later(DT(*t), O(how), DT(*after), day)
assert L8((2026, 12, 27, 9), "каждый день", (2026, 12, 27, 9, 1)) == DT(2026, 12, 28, 9) and L8((2026, 12, 27, 9), "каждый день", (2027, 1, 3, 12)) == DT(2027, 1, 4, 9)  # days missed are not made up for
assert L8((2026, 12, 25, 9), "будни", (2026, 12, 25, 9, 1)) == DT(2026, 12, 28, 9) and L8((2026, 12, 28, 9), "понедельник, среда", (2026, 12, 28, 9, 1)) == DT(2026, 12, 30, 9)
assert L8((2027, 1, 31, 9), "каждый месяц", (2027, 1, 31, 10)) == DT(2027, 2, 28, 9) and L8((2027, 2, 28, 9), "каждый месяц", (2027, 2, 28, 10), 31) == DT(2027, 3, 31, 9) and L8((2028, 2, 29, 9), "каждый год", (2028, 3, 1, 9)) == DT(2029, 2, 28, 9)
def one(): return M.of("U-Kot")[0]
def rings(n=1):  # its time comes, and she says it
    for _ in range(n):
        x = one(); past = R.clock(180) - datetime.timedelta(minutes=2); M.save("U-Kot", [{**x, "at": (utc() - datetime.timedelta(minutes=2)).isoformat(), "local": x["local"] and f"{past:%Y-%m-%d %H:%M}"}]); M.spent("U-Kot", M.of("U-Kot"), 180)
M.save("U-Kot", []); tom = R.clock(180) + datetime.timedelta(1)
out = ask("каждый день в 9 таблетка", reads("новое", f"{tom:%Y-%m-%d} 09:00", "таблетка", repeat="каждый день")); assert "повторяется: каждый день" in out and "Всего раз: 20" in out and one()["left"] == 20 and "осталось раз: 20" in M.line(one())
rings(); x = one(); assert x["left"] == 19 and x["tries"] == 0 and R.clock(180) < DT.fromisoformat(x["local"]) <= R.clock(180) + datetime.timedelta(1) and not M.ripe(x, 180)
assert abs((DT.fromisoformat(x["at"]) - utc()).total_seconds() / 60 - (DT.fromisoformat(x["local"]) - R.clock(180)).total_seconds() / 60) < 1
out = ask("перенеси таблетку на 10", reads("перенести", f"{tom:%Y-%m-%d} 10:00", "таблетка", "1")); assert one()["left"] == 19 and one()["repeat"] and one()["local"].endswith("10:00")
rings(18); assert one()["left"] == 1 and "последний раз" in R.due([one()]); rings(); assert M.of("U-Kot") == []
ask("каждый час пить, 3 раза", reads("новое", "через 1 час", "пить", repeat="каждый час") + "\nКонец: 3 раза"); assert one()["left"] == 3 and one()["local"] is None; rings(); assert one()["left"] == 2 and 3300 < (DT.fromisoformat(one()["at"]) - utc()).total_seconds() < 3700
M.save("U-Kot", [])
if 3 <= R.clock(180).hour * 60 + R.clock(180).minute < 1437:  # around midnight on this clock "a minute ago" and "in a minute" are different days
    ask("каждый день до завтра", reads("новое", "через 1 минуту", "x", repeat="каждый день") + f"\nКонец: {R.clock(180):%Y-%m-%d}"); rings(); assert M.of("U-Kot") == []
ask("каждый день 500 раз", reads("новое", "через 1 час", "x", repeat="каждый день") + "\nКонец: 500 раз"); assert one()["left"] == R.TIMES
M.save("U-Kot", []); ask("раз в год", reads("новое", "через 1 час", "ёлка", repeat="каждый год")); assert one()["until"] == f"{(R.clock(180) + datetime.timedelta(R.FAR)):%Y-%m-%d}"; M.save("U-Kot", [{**one(), "until": f"{(R.clock(180) + datetime.timedelta(300)):%Y-%m-%d}"}]); rings(); assert M.of("U-Kot") == []  # its next time would be too far away
M.save("U-Kot", []); M.save("U-Kot", []); ask("по будням в 9", reads("новое", f"{R.clock(180) + datetime.timedelta(9):%Y-%m-%d} 09:00", "зарядка", repeat="будни")); assert one()["local"][:10] <= f"{R.clock(180) + datetime.timedelta(3):%Y-%m-%d}" and DT.fromisoformat(one()["local"]).weekday() < 5; M.save("U-Kot", [])  # not a week late
ask("чай", reads("новое", "через 1 час", "чай")); M.spent("U-Kot", M.of("U-Kot")); assert M.of("U-Kot") == []
ask("чай", reads("новое", "через 1 час", "чай"))
M.save("U-Kot", [{**M.of("U-Kot")[0], "text": f"{n}"} for n in range(R.MOST)]); assert "не помещается" in ask("напомни через час", reads("новое", "через 1 час", "x")) and len(M.of("U-Kot")) == R.MOST
# a file edited by hand must not stop her
d = I.people.load("U-Kot"); I.people.save("U-Kot", {**d, "reminders": "ой"}); assert M.of("U-Kot") == [] and M.soon() == {} or "U-Kot" not in M.soon()
M.save("U-Kot", [])

# an hour she got wrong is put right
ask("через час", reads("новое", "через 1 час", "чай"), offset=180); right = f"{R.clock(180) + datetime.timedelta(hours=1):%H:%M}"; wrong = f"{(int(right[:2]) + 1) % 24}:{right[3:]}"
assert M.told in (right, f"{R.clock(180) + datetime.timedelta(minutes=59):%H:%M}") and M.told in M.slip(f"Записала на {wrong}.") and not M.slip(f"Записала на {M.told}.") and not M.slip("Записала.")
M.told = "21:05"; assert not M.slip("at 9:05 pm") and M.slip("at 8:05 pm"); ask("какие напоминания", reads("показать")); assert not M.slip("в 1:11"); M.save("U-Kot", []); M.lately.clear()

# --- in her life
class World:
    name, hosting = "test", True
    def __init__(self): self.users, self.zone = [], {"U-Kot": 180, "U-Mila": -300, "host": 120}
    def call(self, tool, **a):
        if tool == "users": return {"users": self.users}
        if tool == "reflect_get": return {"value": self.zone[a["target"]]}
        if tool == "get_slot_transform": return {"global": {"position": {"x": 0, "y": 0, "z": 0}}}
        return {}
def user(who, x=2, present=True): k = "host" if who.host else who.uid; return {"name": who.name, "id": who.uid or "U-ValkaTR", "isLocal": who.host, "isHost": False, "present": present, "rootSlot": {"$ref": k}, "headPosition": {"x": x, "y": 1, "z": 0}}
no = lambda *a, **k: None
def life():
    global L, shown
    shown = []; L = live.Life.__new__(live.Life); L.isk, L.w, L.selves, L.events, L.chat, L.eyes, L.last = I, World(), {"ru": I}, queue.Queue(), chat.Chat("авто", lambda: 5, I.same), None, 0
    L.ids, L.turn_to, L.move, L.gesture, L.music, L.whisper, L.alone = {"root": "root"}, no, no, no, no, no, lambda w: free[0]
    L.bubble = lambda t, *a, asked="", **k: shown.append((asked, t)); L.pages = types.SimpleNamespace(more=lambda t: shown.append(("", t)), about=no, newest={}); L.mouth, L.hushed, L.quiet, L.reach, L.answering, L.quiet_at = None, False, threading.RLock(), live.VOICE, False, 0
    L.box = types.SimpleNamespace(choose=lambda t: None, named=lambda t: False, tunes={"a": {"name": "Дождь"}}, stop=no); L.tell = lambda t, **k: told.append(t); L.chat_look = no
free, told = [True], []; life()
# asking for it: her clock is mentioned only if it differs, and music is not switched on now
now = datetime.datetime.now().astimezone(); L.w.users = [user(KOT), user(V, 30)]; L.w.zone["host"] = R.own_offset()
answers[:] = [reads("новое", "через 1 час", "включить музыку"), "Хорошо, напомню."]; L.answer(now, KOT, "напомни через час включить музыку")
assert M.of("U-Kot")[0]["text"] == "включить музыку" and "программа записала" in asked[-1][0] and "Тебя просят сыграть" not in asked[-1][0] and ("другой часовой пояс" in asked[-1][0]) == (R.own_offset() != 180) and shown[-1][1] == "Хорошо, напомню."
answers[:] = ["Привет!"]; L.answer(now, V, "привет"); assert "часовой пояс" not in asked[-1][0] and "программа записала" not in asked[-1][0]
answers[:] = [mind.MindError("пусто"), "Не вышло."]; L.answer(now, KOT, "напомни через час про чай"); assert "не получилось" in asked[-1][0] and len(M.of("U-Kot")) == 1
M.save("U-Kot", []); answers[:] = [reads("новое", "через 1 час", "чай"), "Напомню в 99:99."]; L.answer(now, KOT, "напомни через час про чай"); assert shown[-1][1].startswith("Напомню в 99:99. Точнее, в ") and I.talk[-1]["answer"].endswith("по твоим часам.")
# it is time: she waits until they are near, there and not in a break
def over(who=KOT, **k): key = I.people.key(who); M.save(key, [{"text": "полить кактус", "at": (now - datetime.timedelta(minutes=1)).isoformat(), "local": None, "set": now.isoformat(), "secret": False, "tries": 0, **k}])
def look(): L.looked_up = 0; return L.ripe()
over(at=(now + datetime.timedelta(hours=1)).isoformat()); assert not look()
over(); assert look()[1].name == "Kot"
for users in ([user(V)], [user(KOT, 40)], [user(KOT, present=False)], [user(live.Who("Kot", "U-Other"))]): L.w.users = users; assert not look(), users
L.w.users = [user(KOT)]; I.limits.of(KOT)["until"] = time.time() + 60; assert not look(); I.limits.all.clear(); assert look()
over(secret=True); free[0] = False; assert not look(); free[0] = True; assert look()
# their clock, not hers
L.w.zone["U-Kot"] = 60; over(at=(now + datetime.timedelta(hours=2)).isoformat(), local=f"{R.clock(180):%Y-%m-%d %H:%M}"); assert not look(); L.w.zone["U-Kot"] = 180; assert look()
# she says it once, in her own words, and it stands in the conversation
over(); look(); answers[:] = ["Kot, пора полить твой кактус!"]; n = len(I.talk); L.remind(); s, m = asked[-1]
assert "ты заговариваешь первой" in s and "полить кактус" in s and R.DUE in m and I.talk[-1]["answer"].startswith("Kot, пора") and len(I.talk) == n + 1 and not M.of("U-Kot") and not told and shown[0 - 1][1].startswith("Kot, пора") and not look() and not I.talk[-1]["private"]
# late; past the point; her mind fails: they are reminded all the same
over(at=(now - datetime.timedelta(hours=3)).isoformat()); look(); answers[:] = ["Как дела?"]; L.remind(); assert "сейчас уже позже" in asked[-1][0] and "полить кактус" in told[-1] and not M.of("U-Kot")
over(); look(); answers[:] = [mind.MindError("нет")]; L.remind(); assert "полить кактус" in told[-1] and len(told) == 2 and not M.of("U-Kot")
# something breaks in the middle: she tries again, but not for ever
over(); L.answer, real = (lambda *a, **k: 1 / 0), L.answer
for k in range(2):
    look()
    try: L.remind(); raise SystemExit("?")
    except ZeroDivisionError: assert M.of("U-Kot")[0]["tries"] == k + 1
look(); L.remind(); assert not M.of("U-Kot") and len(told) == 3; L.answer = real
# a secret one: nobody else may read it later, and it is none of the diary's business
over(secret=True); look(); answers[:] = ["Kot, кактус!"]; L.remind(); assert I.talk[-1]["secret"] and I.talk[-1]["private"] and not I.in_confidence and not I.messages(MILA)[-1:] == [{"role": "assistant", "content": "Kot, кактус!"}]
# «это секрет» afterwards hides the reminder too
I.talk.clear(); answers[:] = [reads("новое", "через 1 час", "сюрприз"), "Хорошо."]; L.answer(datetime.datetime.now().astimezone(), KOT, "напомни через час про сюрприз"); assert not M.of("U-Kot")[0]["secret"]
answers[:] = ["Никому!"]; L.answer(datetime.datetime.now().astimezone(), KOT, "это секрет"); assert M.of("U-Kot")[0]["secret"]
# the host too; and forgetting somebody forgets their reminders
over(V); L.w.users = [user(V)]; assert look()[1].host
I.farewell.wipe(KOT, "U-Kot"); assert not M.of("U-Kot") and "U-Kot" not in M.soon()
# the loop: she speaks between two messages, never over somebody
class Stop(Exception): pass
class Ears:
    def __init__(self, *a): self.events = queue.Queue()
    def start(self): pass
real, live.Ears = live.Ears, Ears; did = []; L.setting = lambda *a: 20; L.both = None
L.busy = lambda: len(did) < 3 and not did.append("busy"); L.remind = lambda: did.append("remind") or (_ for _ in ()).throw(Stop); L.idle = lambda busy: did.append("idle"); L.looked_up = 0; L.pages.turn = L.pages.close = no
try: L.run()
except Stop: pass
live.Ears = real; assert did[-1] == "remind" and did[0] == "busy" and did.count("remind") == 1
# --- the time zone in the profile
P = people
assert [P.zone(m) for m in (180, -300, 345, 0, -210)] == ["UTC+03:00", "UTC-05:00", "UTC+05:45", "UTC+00:00", "UTC-03:30"] and all(P.minutes(P.zone(m)) == m for m in (180, -300, 345, 0, -210, 720))
assert P.minutes("utc+3") == 180 == P.minutes("+0300") and P.minutes("Asia/Kamchatka") == 720 and [P.minutes(x) for x in ("", None, "Mars/Base", "../../etc/passwd", "UTC+99", 3, "/etc")] == [None] * 7
B = I.people; NEW = live.Who("Newt", "U-Newt"); told_zone = lambda k: B.load(k).get("timezone")
L.w.users = [user(KOT), user(NEW)]; L.w.zone.update({"U-Kot": 180, "U-Newt": 720}); answers[:] = ["Привет!", "Привет!"]; L.answer(now, KOT, "привет"); L.answer(now, NEW, "привет")
assert told_zone("U-Kot") == "UTC+03:00" and told_zone("U-Newt") == "UTC+12:00" and B.load("U-Newt")["messages"] == 1
def write(z): B.save("U-Newt", {**B.load("U-Newt"), "timezone": z})
write("Asia/Kamchatka"); answers[:] = ["Привет!"]; L.answer(now, NEW, "привет"); assert told_zone("U-Newt") == "Asia/Kamchatka"  # it agrees
L.w.zone["U-Newt"] = 60; answers[:] = ["Привет!"]; L.answer(now, NEW, "привет"); assert told_zone("U-Newt") == "UTC+01:00"  # a journey
L.w.zone["U-Newt"] = "?"; write("UTC+05:00"); assert L.offset(NEW) == 300; answers[:] = ["Привет!"]; L.answer(now, NEW, "привет, что ты обо мне знаешь?")
assert told_zone("U-Newt") == "UTC+05:00" and "Его часовой пояс: UTC+05:00" in asked[-1][0]
write("чепуха"); assert L.offset(NEW) is None and L.offset(live.Who("Тень", None)) is None

print("REMINDERS OK")
