"""Checks her newer powers without a model and without Resonite: fair lots, searching her memory, stopwatch and countdown, messages for others, who is around, and looking by herself."""
import standin
import base64, datetime, json, pathlib, queue, sys, tempfile, threading, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import chance, character, chat, forget, gaze, letters, live, mind, remember, tongue, watch

# --- fair lots
for _ in range(50):
    assert chance.roll({"from": 1, "to": 6}).removeprefix("Выпало: ") in "123456" and chance.roll({"options": ["орёл", "решка"]}).removeprefix("Выпало: ") in ("орёл", "решка")
assert {chance.roll({"from": 1, "to": 6})[-1] for _ in range(300)} == set("123456") and sorted(chance.roll({"options": list("abcd"), "count": 4})[8:].split(", ")) == list("abcd") and ", вместе " in chance.roll({"from": 1, "to": 6, "count": 2})
for bad in ({}, {"from": 6, "to": 1}, {"from": 1, "to": 6, "count": 999}, {"options": ["a"]}, {"options": "орёл"}, {"options": ["a", "b", "c"], "count": 4}, {"from": "1", "to": 6}, {"from": 1, "to": 6, "count": "x"}): assert chance.roll(bad).startswith("Ошибка"), bad

# --- her mind and her memory
home = pathlib.Path(tempfile.mkdtemp()); (home / "soul.md").write_text("Ты Душа."); (home / "config.json").write_text(json.dumps({"mind": "ollama", "host_name": "ValkaTR", "log_messages": True, "ollama": {"model": "m", "host": "http://localhost:9", "num_ctx": 1}}))
plan, seen = [], []
def model(cfg, system, messages, exact=False, trace=None):
    seen.append((cfg, system, messages)); step = plan.pop(0)
    if isinstance(step, Exception): raise step
    if isinstance(step, str): yield step; return
    trace["calls"], trace["back"] = step, lambda results: [{"role": "assistant", "content": ""}, *({"role": "tool", "content": r if isinstance(r, str) else r[0], **({} if isinstance(r, str) else {"images": [r[1]]})} for r in results)]
    yield ""
mind.MINDS["ollama"] = model; I = mind.Soul("ollama", home)
KOT, MILA, V, X = live.Who("Kot", "U-Kot"), live.Who("Mila", "U-Mila"), live.Who("ValkaTR", None, True), live.Who("Тень", None)
(home / "diary.md").write_text("\n### 2026-10-03 12:00\nMila строила маяк на берегу и подарила мне фонарик.\n\n### 2026-10-20 12:00\nKot рассказывал про поезда.\n\n### 2026-12-26 14:00\nМы с Kot пили чай и смотрели на снег.\n")
(home / "album").mkdir(); (home / "album/album.jsonl").write_text("".join(json.dumps({"file": f"{n}.jpg", "at": "2026-11-05 10:00", "by": "Mila", "key": "U-Mila", "message": "", "title": t, "view": v, "liked": "", "secret": s}, ensure_ascii=False) + "\n" for n, (t, v, s) in enumerate((("Старый мост", "Каменный мост над рекой.", False), ("Тайник", "Каменный сундук с кладом.", True)))))
find = lambda **g: remember.look(I, KOT, g)
assert "фонарик" in (r := find(words="маяк")) and "поезд" not in r and "2026-10-03" in r and "фонарик" in find(words="маяком на берегу")
assert "поезд" in (r := find(**{"from": "2026-10", "to": "2026-10"})) and "маяк" in r and "снег" not in r and "поезд" in find(words="Kot", to="2026-11")
assert "мост" in find(words="каменное") and "сундук" not in find(words="каменное") and "сундук" not in find(words="клад сундук") and "ничего не нашлось" in find(words="динозавр") and "По этим словам ничего" in find(words="динозавр", **{"from": "2026-10-03", "to": "2026-10-03"})
assert find().startswith("Ошибка") and "ничего не нашлось" in find(**{"from": "2020", "to": "2021"}) and [remember.day(*a) for a in (("2026-02", True), ("2026", True), ("2026-12", True), ("2026-12",), ("2026-13",), ("вчера",), (None,))] == ["2026-02-28", "2026-12-31", "2026-12-31", "2026-12-01", None, None, None]
I.talk = [{"who": KOT, "key": "U-Kot", "message": "[x] у меня есть дирижабль", "answer": "Ого", "private": p, "secret": p, "at": "2026-12-27 10:00"} for p in (True, False)] + [{"who": KOT, "key": "U-Kot", "message": "[x] да", "answer": "нет", "private": False, "secret": False}] * 4
assert find(words="дирижабль").count("дирижабль") == 1; I.talk = []
(home / "diary.md").write_text("".join(f"\n### 2026-10-{n:02} 12:00\nМаяк {n}. {'Длинная история. ' * 60}\n" for n in range(1, 29))); assert len(find(words="маяк")) < remember.ROOM + 600 and "Нашлось записей: 28" in find(words="маяк")
names = lambda: [t[0] for t in I.toolbox()]
assert "roll" in names() and "remember" in names() and "pass_on" not in names() and "look_around" not in names()

# --- stopwatch and countdown
W = watch.Watch(); assert "не запущен" in W.use({"do": "stop"}, "a", 1) and "запущен," in W.use({"do": "start"}, "a", 100) and "5.5 с" in W.use({"do": "check"}, "a", 105.5) and "не запущен" in W.use({"do": "check"}, "b", 105) and "1 мин 1.0 с" in W.use({"do": "stop"}, "a", 161) and "не запущен" in W.use({"do": "stop"}, "a", 162)
assert watch.span(3725) == "1 ч 2 мин 5 с" and all(W.use(g, "a", 1).startswith("Ошибка") for g in ({"do": "countdown", "seconds": 600}, {"do": "countdown", "seconds": "3"}, {}))
real = time.sleep; watch.time = types.SimpleNamespace(monotonic=time.monotonic, time=time.time, sleep=lambda s: real(s / 50))
shown, said, over = [], [], threading.Event()
assert not W.go(lambda: None, shown.append, said.append); W.use({"do": "countdown", "seconds": 12, "timing": True}, "a", 1); assert W.go(lambda: None, shown.append, said.append, over.set) and over.wait(5)
assert shown == [*map(str, range(12, 0, -1)), "Старт!"] and said == [*reversed(watch.WORDS), "Старт!"] and "Прошло 0." in W.use({"do": "check"}, "a", time.time())
over.clear(); shown.clear(); W.use({"do": "countdown", "seconds": 60}, "a", 1); W.go(lambda: None, shown.append, said.append, over.set); real(.1); W.drop(); assert over.wait(5) and len(shown) < 40 and "Старт!" not in shown  # somebody speaks: it ends
W.use({"do": "countdown"}, "a", 1); W.drop(); assert not W.go(lambda: None, shown.append, said.append)

# --- messages for others
P, B = I.letters, I.people
for who, call in ((KOT, ["Митя"]), (MILA, [])): B.met(who); B.save(B.key(who), {**B.load(B.key(who)), "call": call})
(home / "trusted.json").write_text(json.dumps({"farfriend": ""}))
leave = lambda to, text="зайду завтра", who=MILA, secret=False, **k: P.use({"do": "leave", "to": to, "text": text}, who, secret, **k)
assert all(letters.alike(*x) for x in (("Мите", "Митя"), ("Антону", "Антон"), ("Вале", "Валя"), ("Рито", "Ритто"), ("Кот", "Kot"), ("Коту", "Kot"), ("Мистер Ритто", "Mister_Ritto"), ("Демонлисе", "demonlisa"), ("Юля", "Yulya"))) and not any(letters.alike(*x) for x in (("Кот", "Кит"), ("Митя", "Мила"), ("Kot", "Kotofey"), ("", "")))
assert "Записано для «Мите»" in leave("Мите") and P.waiting()[0]["to"] == "U-Kot" and "уже записано" in leave("Kot") and (P.file.stat().st_mode & 0o777) == 0o600
assert "уже записано" in leave("Kot", "Mila говорит: зайду завтра") and "уже записано" in leave("Kot", "зайду завтра!") and len(P.waiting()) == 1 and letters.same("я зайду завтра в шесть", "зайду завтра в шесть") and not letters.same("зайду завтра в шесть", "зайду завтра в восемь") and not letters.same("да", "нет")
assert P.find("ValkaTR") == {"host": "ValkaTR"} and "не знаешь" in leave("Зорро") and "это он сам" in leave("Mila") and "Ошибка" in leave("") and "Ошибка" in leave("Kot", "") and "не определился" in leave("Kot", who=X) and len(P.waiting()) == 1
assert "ни разу не видела" in leave("farfriend") and P.waiting()[-1]["to"] == "new_farfriend" and "Записано" in leave("Newt", others=[("U-Newt", "Newt")]) and P.waiting()[-1]["to"] == "U-Newt"
B.met(live.Who("Kotik", "U-Kotik")); B.save("U-Kotik", {**B.load("U-Kotik"), "call": ["Митя"]}); assert "знаешь нескольких" in leave("Митя", "x") and "Kotik" in leave("Митя", "x"); B.file("U-Kotik").unlink()
leave("Kot", "а", secret=True); leave("Kot", "б"); assert "слишком много" in leave("Kot", "в")
out = P.use({"do": "list"}, MILA, False); assert "зайду завтра" in out and "«а»" not in out and "«а»" in P.use({"do": "list"}, MILA, False, alone=True) and "Сообщений от этого" in P.use({"do": "list"}, KOT, False)
assert "Отменено" in P.use({"do": "cancel", "to": "farfriend"}, MILA, False) and "ничего не отменено" in P.use({"do": "cancel", "to": "Kot"}, V, False) and len(P.waiting()) == 4
P.forget("U-Newt", live.Who("Newt", "U-Newt")); assert len(P.waiting()) == 3; P.save([{**P.waiting()[0], "at": "2020-01-01 00:00"}]); assert P.waiting() == []
P.save([]); P.seen = None, []

# --- in her life
class World:
    name, hosting = "test", True
    def __init__(self): self.users, self.shots, self.drawn = [], [], []
    def call(self, tool, **a):
        if tool == "users": return {"users": self.users}
        if tool == "reflect_get": return {"value": 180}
        if tool == "get_slot_transform": return {"global": {"position": {"x": 0, "y": 0, "z": 0}}}
        if tool == "render_view": self.shots.append(a); pathlib.Path(a["path"]).write_bytes(b"jpeg")
        if tool == "run_batch": self.drawn.append(a)
        return {}
def user(who, x=2, present=True): return {"name": who.name, "id": who.uid or "U-ValkaTR", "isLocal": who.host, "isHost": False, "present": present, "rootSlot": {"$ref": who.name}, "headPosition": {"x": x, "y": 1, "z": 0}}
SERVER = {"name": "Box", "id": "U-Box", "isHost": True, "isLocal": False, "present": False}
no, free, told = lambda *a, **k: None, [True], []
L = live.Life.__new__(live.Life); L.isk, L.w, L.selves, L.events, L.eyes, L.last = I, World(), {"ru": I}, queue.Queue(), None, 0; L.chat = chat.Chat("авто", lambda: 5, I.same); L.came, L.gone = {}, {}
L.ids, L.turn_to, L.move, L.gesture, L.music, L.whisper, L.alone = {"root": "root", "k16_t": "t", "k16_i": "i"}, no, no, no, no, no, lambda w: free[0]
bubbles = []; L.bubble = lambda t, *a, asked="", **k: bubbles.append((asked, t)); L.pages = types.SimpleNamespace(more=lambda t: bubbles.append(("", t)), about=no, newest={}, current=lambda: None); L.mouth, L.hushed, L.quiet, L.answering, L.quiet_at, L.body = None, False, threading.RLock(), False, 0, None
L.box = types.SimpleNamespace(choose=lambda t: None, named=lambda t: False, tunes={}, stop=no); L.tell = lambda t, **k: told.append(t); L.chat_look = no
I.live, I.others = True, L.others_known; now = datetime.datetime.now().astimezone()
say = lambda who, text, *steps: (plan.__setitem__(slice(None), steps), seen.clear(), L.answer(now, who, text)[0])[2]
def ripe(): L.looked_up = 0; return L.ripe()

# who is around
L.w.users = [SERVER, user(V, 3), user(MILA)]; L.census(); L.w.users.append(user(KOT, 40)); L.census(); say(MILA, "привет", "Привет!")
assert "ValkaTR (в 3 м от тебя); Kot (в 40 м от тебя)" in seen[0][1] and "Недавно пришли: Kot" in seen[0][1] and "Box" not in seen[0][1] and "Mila (в" not in seen[0][1].partition("Кто сейчас в этом")[2]
say(V, "привет", "Привет!"); assert "Митя (в 40 м" in seen[0][1]  # real names only for the host and his friends
L.w.users = [SERVER, user(MILA)]; L.census(); say(MILA, "ты тут?", "Да!"); assert "больше никого" in seen[0][1] and "Недавно ушли: ValkaTR, Kot" in seen[0][1] or "Недавно ушли: Kot, ValkaTR" in seen[0][1] or "Недавно ушли: Kot" in seen[0][1]
L.w.users = [user(MILA), user(KOT, 5, present=False)]; assert "Kot (отошёл от шлема)" in L.company(MILA)

# a message, from the tool to the ear
L.w.users = [user(MILA)]; assert say(MILA, "передай Мите, что я зайду завтра", [("pass_on", {"do": "leave", "to": "Митя", "text": "я зайду завтра"})], "Передам!") == "Передам!" and P.waiting()[0]["from"] == "U-Mila" and {"watch", "pass_on"} <= set(names())
assert not ripe(); L.w.users.append(user(KOT, 40)); assert not ripe(); L.w.users[-1] = user(KOT, 2, present=False); assert not ripe(); L.w.users[-1] = user(KOT, 2)
assert (c := ripe()) and c[1].uid == "U-Kot" and c[3]; plan[:], seen[:] = ["Митя, Mila просила передать: зайдёт завтра!"], []; L.remind()
assert "- от Mila, " in seen[0][1] and "«я зайду завтра»" in seen[0][1] and bubbles[-1][1].startswith("Митя, Mila") and not told and not ripe() and P.load()[0]["given"] and "передано" in P.use({"do": "list"}, MILA, False)
# a secret one waits; if her mind fails, the plain words are said, and only once
P.save([]); say(MILA, "по секрету: передай Мите, что будет сюрприз", [("pass_on", {"do": "leave", "to": "Kot", "text": "будет сюрприз"})], "Никому!"); assert P.waiting()[0]["secret"]
free[0] = False; assert not ripe(); free[0] = True; assert ripe(); plan[:] = [mind.MindError("нет")]; L.remind(); assert "Mila: «будет сюрприз»" in told[-1] and not ripe() and len(told) == 1
P.save([{"to": "U-Kot", "name": "Kot", "from": "U-Mila", "by": "Mila", "text": "x", "at": letters.stamp(), "secret": False, "tries": 2, "given": ""}]); assert ripe(); L.remind(); assert not ripe() and "«x»" in told[-1]
# a friend on the list whom she had never met
P.save([{"to": "new_farfriend", "name": "друг", "from": "U-Mila", "by": "Mila", "text": "привет", "at": letters.stamp(), "secret": False, "tries": 0, "given": ""}]); L.w.users = [user(live.Who("FarFriend", "U-Far"))]; assert ripe() and ripe()[1].uid == "U-Far"
P.save([{**P.load()[0], "to": "U-Kot"}]); I.farewell.wipe(MILA, "U-Mila"); assert P.load() == []; B.met(MILA); B.met(KOT)

# the stopwatch counts from when they asked
L.w.users = [user(MILA)]; I.watch = W2 = watch.Watch(); t0 = now - datetime.timedelta(seconds=30); plan[:] = [[("watch", {"do": "start"})], "Пошло!"]; L.answer(t0, MILA, "засеки время"); say(MILA, "стоп", [("watch", {"do": "stop"})], "Полминуты!"); assert "30.0 с" in seen[1][2][-1]["content"]
live.time = types.SimpleNamespace(time=time.time, sleep=lambda s: real(s / 50)); bubbles.clear(); say(MILA, "отсчитай от трёх", [("watch", {"do": "countdown", "seconds": 3})], "На старт!"); assert L.counting and L.busy()
say(KOT, "ой", "Тсс!"); assert [t for _, t in bubbles if t in ("3", "2", "1", "Старт!")] == ["3", "2", "1", "Старт!"]  # another one's words wait until the race has begun
for _ in range(100):
    if not L.counting: break
    real(.05)
assert not L.busy(); live.time = time

# --- looking by herself
v = gaze.toward({"x": 0, "y": 0, "z": 0}, {"x": 0, "y": 1.7, "z": 2}, "right"); assert abs(v["x"] - 2) < 1e-6 and abs(v["z"]) < 1e-6 and v["y"] == 1 and gaze.toward({"x": 0, "y": 0, "z": 0}, {"x": 0, "y": 1.7, "z": 2}, "person") == {"x": 0, "y": 1.7, "z": 2}
L.look_switch(V); assert "Глаз у меня пока нет" in bubbles[-1][1] and not L.gazing; L.eyes = types.SimpleNamespace(ids={"cam": "cam"}, on=False, folder=None)
L.look_switch(KOT); assert not L.gazing and f"только {character.HOST}" in told[-1] and "look_around" not in names() and "Ошибка: такого инструмента нет." == I.use_tool("look_around", {"where": "left"})
L.look_switch(V); assert L.gazing and "look_around" in names() and "глаза у меня красные" in bubbles[-1][1] and "вкл" in json.dumps(L.w.drawn[-1], ensure_ascii=False)
say(MILA, "что справа?", [("look_around", {"where": "right"})], "Там дерево!"); assert base64.b64decode(seen[1][2][-1]["images"][0]) == b"jpeg" and L.w.shots[-1]["exclude"] == ["root", "cam"] and not pathlib.Path(L.w.shots[-1]["path"]).exists() and I.talk[-1]["picture"] is None and "jpeg" not in (home / "talk.jsonl").read_text()
log = "".join(f.read_text() for f in (home / "logs").glob("*.jsonl")); assert '"look_around"' in log and base64.b64encode(b"jpeg").decode() not in log
# for no reason: only when it is quiet, somebody is near, and it is worth a word
told.clear(); n = len(L.w.shots); L.last = time.time(); L.peek(); assert len(L.w.shots) == n; L.last = L.glanced = 0; plan[:] = ["Ой, снежинка на окне!"]; L.peek(); assert told == ["Ой, снежинка на окне!"] and I.talk[-1]["who"] is None and not I.talk[-1]["private"]
L.peek(); L.glanced = 0; L.peek(); assert len(L.w.shots) == n + 1; L.remarked = 0; plan[:] = ["[молчу]"]; k = len(I.talk); L.peek(); assert len(told) == 1 and len(I.talk) == k; L.glanced = 0; L.w.users = [user(MILA, 50)]; L.peek(); assert len(L.w.shots) == n + 2
say(MILA, "ты видела?", "Да!"); I.day(); L.look_switch(KOT); assert not L.gazing and I.gaze is None and "look_around" not in names()  # anybody may switch it off
I.mind = "claude"; I.gaze = no; assert "look_around" not in names(); I.mind, I.gaze = "ollama", None

# --- not a word of Russian for her other self
E = tongue.family("en")
for m in ("chance", "gaze", "letters", "remember", "watch"): assert not tongue.RUSSIAN.search(str(getattr(E, m).tool())), m
print("POWERS OK")
