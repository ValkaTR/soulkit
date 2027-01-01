"""Life in the console: she answers there without a world, knows where she is and that anybody may be typing; F3 leads into the world and back; after a crash she waits."""
import standin
import contextlib, datetime, io, json, pathlib, shutil, sys, tempfile, threading, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import character, console, live, mind, people, remember, tongue

home = pathlib.Path(tempfile.mkdtemp())
for f in ("soul.md", "config.json"): shutil.copy(character.source(f), home)
seen, says = [], ["Привет, консоль!"]
def fake(cfg, system, messages, exact=False, trace=None): seen.append((system, messages)); yield says[0]
mind.MINDS["ollama"] = fake
live.Desk.load_mind = lambda self: True
I = mind.Soul("ollama", home); I.cfg["console_sees_all"] = True
now = lambda: datetime.datetime.now().astimezone()
C, KOT = live.Who(console.WHO, people.CONSOLE), live.Who("Kot", "U-kot")

# she answers, and knows where she is and who may be typing
D = live.Desk(I); D.meet(now(), C, "send", "привет, это я, Валька"); system, m = seen[-1]
assert "НЕ в виртуальном мире" in system and "другой системный администратор" in system and "из консоли, имя неизвестно] привет" in m[-1]["content"] and "твой хост" not in m[-1]["content"] and I.talk[-1]["answer"] == says[0]
assert I.people.key(C) is None and not list((home / "profiles").glob("*console*")) and not I.live and not D.alone(C) and D.shown()["world"] == ""
D.chat.mode = "вкл"; n = len(seen); D.meet(now(), C, "send", "ещё"); assert len(seen) > n and I.talk[-1]["answer"]; D.idle(lambda: False)  # never silent there
D.selves = {"ru": I, "en": I}; D.boxes["en"] = D.box; D.become("en"); assert "NOT in the virtual world" in D.story() and type(D) is tongue.family("en").live.Desk; D.become("ru"); assert "НЕ в виртуальном" in I.note; D.selves = {"ru": I}  # her other self takes over here too

# secrets: the console sees them while it may, and nobody else does then
I.people.met(KOT); I.people.save("U-kot", {**I.people.load("U-kot"), "facts": [{"text": "боится огурцов", "secret": True, "since": "2026-12-01"}, {"text": "любит рыбу", "secret": False, "since": "2026-12-02"}]})
I.talk.append({"at": "2026-12-28 10:00", "who": KOT, "key": "U-kot", "message": "[x] по секрету, я сплю на печи", "answer": "Никому!", "secret": True, "private": True, "alone": True, "picture": None})
said = lambda who: " ".join(x["content"] for x in I.messages(who))
assert "на печи" in said(C) and "на печи" not in said(live.Who("Rava", "U-r")) and "на печи" in said(KOT)
got = remember.look(I, C, {"words": "огурцов рыбу"}); assert "секрет, Kot" in got and "любит рыбу" in got and "огурцов" not in remember.look(I, KOT, {"words": "огурцов"}) and "огурцов" not in remember.look(I, live.Who("ValkaTR", None, True), {"words": "огурцов"})
says[0] = "Kot боится огурцов"; D.meet(now(), C, "send", "что за секреты у Кота?"); assert "Сейчас идёт отладка" in seen[-1][0] and I.talk[-1]["private"] and "огурцов" not in said(KOT) and "огурцов" in said(C)
I.cfg["console_sees_all"] = False; assert "на печи" not in said(C) and "огурцов" not in said(C) and "огурцов" not in remember.look(I, C, {"words": "огурцов"}); D.meet(now(), C, "send", "а теперь?"); assert "отладка, и" not in seen[-1][0]
I.cfg["console_sees_all"] = True

# in the world her answer to the console is neither shown nor said there
L = live.Life.__new__(live.Life); L.__dict__.update(D.__dict__); shown = []; L.bubble = lambda *a, **k: shown.append(a); L.pages = types.SimpleNamespace(more=shown.append, about=shown.append); L.mouth = types.SimpleNamespace(say=shown.append, busy=False, dead=False); L.move = L.turn_to = lambda *a: None
L.company = lambda who=None: "Кто сейчас в этом мире: Rava.\n"
with contextlib.redirect_stdout(io.StringIO()) as out: L.answer(now(), C, "кто там?")
assert not shown and says[0] in out.getvalue() and "Rava" in seen[-1][0]

# the door
steps, worlds = [], ["Кофе"]
def arrive(self, w, isk, others=None):
    self.w, self.isk, self.selves, self.asleep, self.last = types.SimpleNamespace(name="Кофе", call=lambda *a, **k: {}), isk, {"ru": isk}, False, time.time()
    self.events, self.answering, self.quiet_at = live.queue.Queue(), False, 0; steps.append("in"); isk.live = True
    if worlds[0] == "broken": raise live.Gone("closed")
def lives(self):
    self.begun(self.events)
    while True:
        e = self.events.get(timeout=5)
        if e == "crash": raise live.Gone("Resonite")
        if e == "bug": raise ValueError("bug")
        if e == "night": return
        if e[2] == "door": self.leaving = True; return
        steps.append(e[3])
real = live.Life.__init__, live.Life.run, live.Life.leave
live.Life.__init__, live.Life.run, live.World = arrive, lives, lambda: None
live.Life.leave = lambda self, gone=False, moved=False: (steps.append("gone" if gone else "out"), time.sleep(.3), setattr(self, "asleep", True))
live.Desk.run = lambda self: self.go_on()
live.caretaker.world = lambda: worlds[0]; console.able_to_type = lambda: True; sleep, live.time = time.sleep, types.SimpleNamespace(**{**vars(time), "sleep": lambda s: time.sleep(min(s, .05))})
def until(f):
    for _ in range(200):
        if f(): return
        time.sleep(.02)
    raise AssertionError((steps, H.outside, H.ready, out.getvalue()[-600:]))
answered = lambda: [t["message"].rpartition("] ")[2] for t in I.talk]
with contextlib.redirect_stdout(io.StringIO()) as out:
    worlds[0] = None; H = live.House(I, None, "ru"); code = []; T = threading.Thread(target=lambda: code.append(H.run(False))); T.start()
    until(lambda: H.events is not None); H.door(); assert "войти пока некуда" in out.getvalue() and not H.outside
    H.typed("из консоли"); until(lambda: "из консоли" in answered())
    # /stop ends her answer at once and is no message; what waits is answered next
    def slow(cfg, system, messages, exact=False, trace=None):
        for n in range(300): time.sleep(.01); yield f"слово{n} "
    until(lambda: not (H.life.answering or H.life.busy())); n = len(I.talk); H.typed("/stop"); assert "прерывать нечего" in out.getvalue(); mind.MINDS["ollama"] = slow; H.typed("болтай"); until(lambda: "слово3" in "".join(out.getvalue()) or H.life.answering); time.sleep(.2); H.typed("дальше"); mind.MINDS["ollama"] = fake; H.typed(" /СТОП ".strip()); until(lambda: len(I.talk) == n + 2)
    assert "стоп: консоль" in out.getvalue() and I.talk[-2]["cut"] and "слово299" not in I.talk[-2]["answer"] and "cut" not in I.talk[-1] and answered()[-2:] == ["болтай", "дальше"], I.talk[-2:]
    P = H.notes(); P.send(lambda: steps.append("mended")); until(lambda: "mended" in steps); steps.clear(); assert "Душа" in [r.text for r in P.rows] and P.papers.home == I.home  # her notes are mended by her own thread
    worlds[0] = "Кофе"; until(lambda: H.ready); assert "«Кофе» открыт. Нажми F3" in out.getvalue() and steps == [] and "Войти в мир" in H.shown()["key"]
    H.door(); until(lambda: H.outside and H.events is not None); assert steps == ["in"] and I.live; H.typed("в мире"); until(lambda: "в мире" in steps)
    H.life.events.put("crash"); until(lambda: "gone" in steps); H.typed("ты жива?"); until(lambda: "ты жива?" in answered()); until(lambda: H.ready); time.sleep(.3)
    assert "«Кофе», до" in I.note and "оборвалась" in I.note
    assert not H.outside and steps.count("in") == 1 and not I.live and isinstance(H.life, live.Desk)  # the world is open again, and she waits for F3
    worlds[0] = "broken"; H.door(); until(lambda: "не вышло" in out.getvalue()); until(lambda: H.events is not None); assert not H.outside and isinstance(H.life, live.Desk); H.typed("после двери"); until(lambda: "после двери" in answered())
    worlds[0] = "Кофе"; until(lambda: H.ready == "Кофе"); H.door(); until(lambda: H.outside and H.events is not None); H.door(); until(lambda: "out" in steps and not H.outside and H.events is not None)
    until(lambda: H.ready); H.door(); until(lambda: H.outside and H.events is not None); H.life.events.put("bug"); until(lambda: not H.outside and H.events is not None)
    until(lambda: H.ready); H.door(); until(lambda: H.outside and H.events is not None); H.life.events.put("night"); T.join(5); H.done = True
assert code == [0] and "Traceback" not in out.getvalue(), (code, out.getvalue()[-800:])

# where nobody can press a key she goes in by herself, once
console.able_to_type = lambda: False; steps.clear()
with contextlib.redirect_stdout(io.StringIO()):
    H = live.House(I, None, "ru"); code = []; T = threading.Thread(target=lambda: code.append(H.run(False))); T.start(); until(lambda: H.outside and H.events is not None); H.life.events.put("crash"); T.join(5); H.done = True
assert code == [live.LEFT] and steps == ["in", "gone"]
# on her way to sleep everybody sees that she is at work, and what is wrong if her mind says nothing
import types, console
now, shown_ = time.time(), []
D = live.Desk.__new__(live.Desk); D.isk = types.SimpleNamespace(flow={"kind": "diary", "since": now - 23, "last": now, "letters": 120}, page=(1, 2)); D.bubble = lambda t, **k: shown_.append(t)
assert D.bed() is None
with contextlib.redirect_stdout(io.StringIO()) as out, D.drowsy(): time.sleep(3.3); b = D.bed()
assert "Засыпаю... 3 сек." in shown_[0] and "страница 1 из 2" in shown_[0] and "120" in shown_[0] and D.drowsing is None and "день записан" in out.getvalue(), (shown_, out.getvalue())
Q = console.Screen.__new__(console.Screen); Q.task = "дневник", now - 23; Q.now = {"bed": b}
assert "засыпает: дневник 1 из 2, 2" in Q.doing()[0] and "120 знаков" in Q.doing()[0], Q.doing()
D.drowsing = now; D.isk.flow["last"] = now - 90; Q.now = {"bed": D.bed()}; assert "ум молчит 9" in Q.doing()[0] and "Жду ответа" in D.bed()["words"]; Q.task = None; assert Q.doing()[0] == "засыпает"
D.isk.flow = None; D.drowsing = time.time() - 7; assert D.bed()["words"] == "Засыпаю... 7 сек."; D.drowsing = None

# the seconds in her bubble: they name the tool she uses, and they end with the answer
class Paper:
    def call(self, tool, ops):
        for o in ops: now_on[o["args"]["id"]] = o["args"]["members"]["Content"]
now_on = {}; V = live.Life.__new__(live.Life); V.pages = live.pages.Pages(Paper(), "t", "n", "b", "f", "c", "a"); V.answering = True; V.isk = types.SimpleNamespace(flow={"tool": "wikipedia"})
V.waits("Думаю...", asked="Кот: сколько?"); time.sleep(1.3); assert now_on["t"] == "Ищу в Википедии... 1 сек.", now_on
V.bubble("Три", keep=True); time.sleep(1.1); assert now_on["t"].endswith(": Три")
V.isk.flow = {}; V.waits("Думаю..."); time.sleep(1.3); assert now_on["t"] == "Думаю... 1 сек."; V.answering = False; time.sleep(1.1); assert now_on["t"] == "Думаю... 1 сек."
assert set(live.WORKS) >= {m.NAME for m in (live.calculator, live.wiki, live.facts, live.formula, live.plot, live.board, live.growth, live.letters, live.gaze, live.wakes, live.plate)}
print("DESK OK")
