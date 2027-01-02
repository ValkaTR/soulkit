"""Checks without a model and without Resonite that nobody can send her anything while she answers, and that «Стоп» ends an answer at once."""
import standin
import datetime, pathlib, sys, tempfile, threading, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character, live, mind, tongue

KOT, MILA = live.Who("Kot", "U-Kot"), live.Who("Mila", "U-Mila")
home = pathlib.Path(tempfile.mkdtemp()); character.me.home = home; (home / "config.json").write_text("{}"); (home / "soul.md").write_text("душа")

# --- the panel: which press counts
E = live.Ears.__new__(live.Ears); E.records = lambda: rec[0]; rec = [None]; E.on, E.since, busy, stopped, bars, noted, speaks = False, 0, [False], [], [], [], []
E.taken, E.halt, E.bar, E.note = lambda: busy[0], lambda who, k: stopped.append(who), bars.append, lambda *a: None
E.both = types.SimpleNamespace(speaking=lambda who: who in speaks); E.eyes = types.SimpleNamespace(quietly=lambda do: do(), note=noted.append)
press = lambda k, who=KOT: E.barred(None, who, k)
E.guard(); assert not any(map(press, (*live.SENDS, live.SNAP_VOICE)))  # she is free
busy[0] = True; E.guard(); assert bars == [False, True] and all(map(press, (*live.SENDS, live.SNAP_VOICE))) and not stopped and noted == [live.eyes.WAIT] * 2  # the second click of a double click stops nobody
assert not any(map(press, (live.CAMERA, live.PLATE, live.CHAT, live.LANG, live.GAZE)))
E.since -= live.TWICE; assert press(live.ADD) and not stopped and press(live.SEND, MILA) and stopped == [MILA]
speaks.append(KOT); assert all(map(press, (live.TALK, live.TELL, live.SHOW, live.SNAP_VOICE)))  # who began before her answer cannot send it now either: first «Стоп»
busy[0] = False; E.guard(); assert press(live.SEND) and not press(live.TALK) and stopped == [MILA]; E.since -= live.LATE; assert not press(live.SEND)  # «Стоп» a moment too late sends nothing

# while she records only the button that ends it is open, and what is written stays; the camera's own shutter is open to the one who speaks alone
rec[0] = {live.TALK}; speaks.clear(); assert all(press(k) for k in (*live.PANEL, live.SNAP_VOICE) if k != live.TALK) and not press(live.TALK) and not press(live.TOUCH) and not press(live.BACK) and noted[-1] == live.eyes.HEARS
rec[0] = {live.TALK, live.SHOW, live.SNAP_VOICE}; speaks.append(KOT); assert not press(live.SHOW) and not press(live.SNAP_VOICE) and press(live.SHOW, MILA) and press(live.LANG)
busy[0] = True; E.guard(); E.since -= live.TWICE; assert press(live.TALK) and press(live.LANG) and press(live.SEND) and stopped == [MILA, KOT]; busy[0], rec[0] = False, None; E.guard()  # both at once: only «Стоп»

# the console is told which press of «Говорить» begins and which one ends
def pressed_(k, before, after):
    X = live.Ears.__new__(live.Ears); got, state = [], [before]; X.events = types.SimpleNamespace(put=lambda e: isinstance(e, Exception) and got.append(repr(e))); X.guard = lambda: None; X.barred = lambda *a: False; X.eyes = None; X.ids = {"choice": 1, "msg": 2}; X.records = lambda: state[0]
    X.talk = lambda who, quiet=False: state.__setitem__(0, after); X.w = types.SimpleNamespace(set=lambda *a, **m: None); X.who = lambda r: KOT; X.note = lambda now, who, action: got.append(action)
    looks = iter([({"members": {"Value": 0}}, {"members": {"Value": k}}, {"members": {"Content": ""}})]); X.look = lambda: (next(looks), {"boops": [], "choice": []}); X.run(); return got[0]
assert [pressed_(live.TALK, None, {live.TALK}), pressed_(live.TALK, {live.TALK}, {live.TALK}), pressed_(live.TALK, {live.TALK}, None), pressed_(live.TELL, None, {live.TELL}), pressed_(live.TALK, None, None)] == ["talk", "talk, done", "talk, done", "talk, no reply", "talk, not now"]

# --- «Стоп» has to be held for three seconds, on the panel and on the small button, while she thinks and while she speaks; let go sooner, and she goes on
def hold(k, lasts, taken=lambda: True):
    X = live.Life.__new__(live.Life); X.quiet, X.touring, X.answering, X.aloud, X.mouth, X.asleep, X.isk, X.halted = threading.RLock(), 0, True, False, None, False, types.SimpleNamespace(halt=False), False
    X.ids, X.mini, drawn, t0 = {"power": "power", "k100_t": "t", "k100_f_rt": "f"}, types.SimpleNamespace(held=0), [], time.time(); X.taken_up = lambda: taken() and not X.halted
    X.w = types.SimpleNamespace(lost=False, members=lambda id: {"Value": {"value": k if time.time() - t0 < lasts else 0}}, call=lambda tool, ops: drawn.append(ops[0]["args"]["members"]["Content"]))
    X.halts(KOT, k); first = X.stopping; X.halts(MILA, k); assert first and X.stopping is first, "one hold at a time"
    while X.stopping: time.sleep(.01)
    time.sleep(.05); return X, drawn
live.bedside.HOLD, live.bedside.STEP = .4, .02
X, drawn = hold(live.SEND, 9); assert X.halted and X.isk.halt and drawn[0].startswith("Держи: ") and drawn[-1] == "Отправить"
X, drawn = hold(live.SEND, .1); assert not X.halted and drawn[-1] == "Держи 3 с"
X, _ = hold(live.MINI, 9); assert X.halted and X.mini.held == 0
X, _ = hold(live.MINI, .1); assert not X.halted
over = time.time() + .15; X, drawn = hold(live.SEND, 9, lambda: time.time() < over); assert not X.halted and drawn[-1] == "Отправить", "she has finished by herself"

# --- how it looks
class W:
    def __init__(self): self.ops = []
    def call(self, tool, ops): self.ops = ops
def life():
    L = live.Life.__new__(live.Life); L.around, L.both, L.w, L.ears, L.eyes, L.barred, L.quiet = None, types.SimpleNamespace(about=lambda: about[0]), W(), None, None, None, threading.RLock(); L.answering = L.counting = L.aloud = L.halted = L.hushed = False
    L.ids = {f"k{k}_{p}": f"k{k}_{p}" for k in live.PANEL for p in "tibv"}; L.mouth = types.SimpleNamespace(busy=0, dead=False, hush=lambda: hushed.append(1)); return L
hushed, about = [], [None]; L = life()
def seen(): return {o["args"]["id"]: o["args"].get("active", o["args"].get("members")) for o in L.w.ops}
L.bar(True); s = seen(); assert s["k100_t"] == {"Content": "Стоп"} and all(s[f"k{k}_v"] is True and s[f"k{k}_b"] == {"Enabled": False} for k in live.SENDS[1:]) and not any(s[f"k{k}_v"] for k in live.PANEL if k not in live.SENDS[1:])
def open_(): s = seen(); assert all(s[f"k{k}_b"]["Enabled"] is not s[f"k{k}_v"] for k in live.PANEL); return {k for k in live.PANEL if not s[f"k{k}_v"]}
L.w.ops = []; L.bar(True); assert not L.w.ops; L.ears = types.SimpleNamespace(who=KOT, quiet=False); L.bar(True); assert open_() == {live.SEND}  # somebody is speaking as well: only «Стоп»
L.bar(False); assert open_() == {live.TALK} and seen()["k100_t"] == {"Content": "Отправить"}; L.ears.quiet = True; L.bar(False); assert open_() == {live.TELL}
L.ears, L.around = None, types.SimpleNamespace(who=KOT, thinks=False); L.bar(False); assert open_() == {live.AROUND}; L.around = None; L.bar(False); assert open_() == set(live.PANEL); L.bar(True)
L.bar(False); s = seen(); assert s["k100_t"] == {"Content": "Отправить"} and s["k100_i"] == {"Tint": live.plate.tint(live.SENDING)} and not any(s[f"k{k}_v"] for k in live.SENDS[1:])
# «Пауза» is there while she speaks, and says what a press would do
L = life(); page = [None]; L.pages = types.SimpleNamespace(current=lambda: page[0], newest={}); L.quiet_at = 0; L.ids |= {f"k{live.HOLD}{x}": f"h{x}" for x in ("", "_t", "_i")}; L.held = 0; L.mouth.held = 0; L.mouth.pause = lambda: L.mouth.busy and (setattr(L.mouth, "held", not L.mouth.held), L.mouth.held)[1] or (None if not L.mouth.busy else False)
L.holding(); assert seen() == {"h": False}; L.mouth.busy = 1; L.holding(); s = seen(); assert s["h"] is True and s["h_t"] == {"Content": "Пауза"}; L.w.ops = []; L.holding(); assert not L.w.ops
L.hold(); assert seen()["h_t"] == {"Content": "Продолжить"}; L.hold(); assert seen()["h_t"] == {"Content": "Пауза"}; L.mouth.busy = 0; L.hold(); assert seen() == {"h": False}
# «Повторить» when she is silent: the page that is shown, a secret only to its person alone
said_ = []; L.mouth.say = lambda t, epic, again: (again and said_.append((t, epic)), setattr(L.mouth, "busy", 1)); L.carry = lambda far: None; L.others = lambda who: []; alone = [True]; L.alone = lambda who: alone[0]
page[0] = {"text": "Раз. Два и три.", "passing": True}; L.holding(); assert L.held is None  # only "Хм..."
page[0] = {"text": "Раз, это я! Два и три.", "passing": False}; L.holding(); assert seen()["h_t"] == {"Content": "Повторить"}; L.hold(); assert said_ == [("Раз, это я!", False), ("Два и три.", False)] or said_ == [("Раз, это я! Два и три.", False)], said_
assert seen()["h_t"] == {"Content": "Пауза"} and L.taken_up() and not L.mouth.held; L.hold(); assert not L.mouth.held; L.repeated = 0; L.hold(); assert L.mouth.held; L.hold(); L.mouth.busy = 0; L.holding()  # the second click of a double click does not pause her
page[0] |= {"said": [("Два", True)], "talk": {"private": True}, "who": KOT}; said_.clear(); alone[0] = False; L.hold(); assert not said_; alone[0] = True; L.holding(); L.hold(); assert said_ == [("Два", True)] and L.secret_for is KOT; L.mouth.busy = 0
L.ears = types.SimpleNamespace(who=KOT, quiet=False); L.holding(); assert L.held is None; L.ears = None; L.answering = True; L.holding(); assert L.held is None  # not into an open microphone, and not while she thinks
# «Сначала» while she speaks or is held: from the first word, with the same sound; what she thinks out meanwhile comes after it
L = life(); L.ids |= {f"k{live.FIRST}": "a", **{f"k{live.HOLD}{x}": f"h{x}" for x in ("", "_t", "_i")}}; L.held = L.mouth.held = 0; L.repeatable = lambda: None; line = []; L.w.call = lambda tool, **a: L.w.ops.append((tool, a)); L.mouth.hush = lambda: (line.clear(), setattr(L.mouth, "busy", 0)); L.mouth.say = lambda t, epic=False, again=False: (line.append((t, epic, again)), setattr(L.mouth, "busy", 1))
L.saying = []; parts = types.SimpleNamespace(of=lambda s: [(s, s == "Два!")]); L.speak("Раз.", parts); L.speak("Два!", parts); L.holding(); assert L.w.ops[-1] == ("update_slot", {"id": "a", "active": True})
line.pop(0); L.anew(); assert line == [("Раз.", False, True), ("Два!", True, True)]; L.speak("Три.", parts); assert line[-1] == ("Три.", False, False) and len(line) == 3; L.anew(); assert len(line) == 3  # the second click of a double click
L.restarted = 0; L.anew(); assert [x[0] for x in line] == ["Раз.", "Два!", "Три."]
L.restarted, L.counting = 0, True; line.clear(); L.anew(); assert not line; L.counting = False; L.ears = types.SimpleNamespace(who=KOT, quiet=False); L.anew(); assert not line; L.ears = None; L.mouth.busy = 0; L.anew(); assert not line; L.holding(); assert L.w.ops[-1][1] == {"id": "a", "active": False}
# a button never takes an answer out of the bubble while she says it or somebody reads it
import pages
drawn = types.SimpleNamespace(call=lambda *a, **k: {}); L = life(); L.pages = pages.Pages(drawn, *"abcdef"); L.quiet_at, L.mouth.held, L.plate, L.gazing, L.asleep = 0, 0, types.SimpleNamespace(switch=lambda: True), False, False; L.w.call = lambda *a, **k: {}
L.eyes = types.SimpleNamespace(on=True, noted=""); L.isk = types.SimpleNamespace(home=pathlib.Path(tempfile.mkdtemp()), state=None, people=types.SimpleNamespace(key=lambda w: w.uid), limits=types.SimpleNamespace(hears=lambda *a: True, left=lambda w: 0)); L.minds = lambda: []; L.hears = lambda: False; L.gesture = L.carry = lambda t: None
HOST = live.Who("ValkaTR", "U-V", True); now_ = lambda: L.pages.current()["text"]; at_ = datetime.datetime.now().astimezone()
def press_all(who):
    out = []
    for do in (lambda: L.handle(at_, who, "camera", True, None), lambda: L.handle(at_, who, "camera", False, None), lambda: L.dish(who), lambda: L.look_switch(who), L.introduce):
        L.pages.clear(); L.pages.add("Мой ответ", asked="Kot: привет"); do(); out.append(now_() != "Мой ответ")
    return out
L.mouth.busy = 1; L.bar(True); assert not any(press_all(HOST)); L.mouth.say = lambda *a, **k: None; assert not any(press_all(KOT))
L.mouth.busy = 0; L.bar(False); assert not any(press_all(HOST))  # she has just finished: it is still being read
L.heard_at -= 60; L.gazing = False; assert press_all(HOST) == [True, False, True, True, True] and not any(press_all(HOST)[:3]) and press_all(MILA)[0]  # read long ago: a hint comes once for each person
L.pages.clear(); L.pages.add("Хм...", passing=True); L.handle(at_, HOST, "camera", False, None); assert now_() == "Закрыла глаза."  # nothing to lose there
# until when: thinking, writing, saying; a countdown and a mere phrase are no answer
L = life(); assert not L.taken_up(); L.mouth.busy = 1; assert not L.taken_up(); L.aloud = True; assert L.taken_up(); L.counting = True; assert not L.taken_up(); L.counting = False; assert not L.taken_up(); L.answering = True; assert L.taken_up()

# --- an answer is stopped: it breaks off, she is silent, and remembers what she has said
I = mind.Soul("ollama", home); asked, no, shown, spoken = [], lambda *a, **k: None, [], []; closed = []
def model(cfg, system, messages, exact=False, trace=None):
    asked.append(system)
    try:
        for n, x in enumerate(words):
            if n == at: L.halt(MILA)
            yield x
    finally: closed.append(1)
mind.MINDS["ollama"] = model
def answer(text, *said, stop=None):
    global words, at
    words, at = said, stop; hushed.clear(); closed.clear(); spoken.clear(); shown.clear()
    return L.answer(datetime.datetime.now().astimezone(), KOT, text)
L = life(); L.isk, L.lang, L.selves, L.hands, L.gallery, L.chat_shown = I, "ru", {"ru": I}, None, None, None
L.turn_to = L.move = L.gesture = L.count = L.music = no; L.company = L.hour = lambda who: ""; L.reminder = lambda who, text: ""; L.alone = L.whisper = lambda who: False; L.round = lambda who: {who.name: (who, ("", ""))}
L.chat = types.SimpleNamespace(on=lambda: False, note=lambda *a: "", spoken_to=lambda *a: None); L.box = types.SimpleNamespace(choose=lambda t: None, tunes={}, named=lambda n: None)
L.bubble = lambda t, **k: shown.append(t); L.pages = types.SimpleNamespace(more=shown.append, about=no, newest={}); L.mouth.say = lambda s, *a, **k: spoken.append(s)
said, _ = answer("привет", "Привет, Кот! ", "Как ты? ", "Я тут. "); assert said == "Привет, Кот! Как ты? Я тут." and not L.halted and "cut" not in I.talk[-1] and not hushed
said, _ = answer("расскажи сказку", "Жила-была мышь. ", "Она пошла в лес. ", "Там был волк. ", "И так далее. ", stop=2)
assert "волк" in said and "далее" not in said and closed and hushed == [1] and not L.answering and shown[-1] == said[:-1] + "…" and I.talk[-1]["cut"] and I.talk[-1]["answer"] == said and not any("волк" in x for x in spoken), (said, spoken, shown)
said, _ = answer("ну?", "Да. "); assert "остановили командой" in asked[-1] and not L.halted and "cut" not in I.talk[-1]; answer("и?", "Нет. "); assert "остановили командой" not in asked[-1]
said, _ = answer("подумай", "", "", "", "Ответ. ", stop=1); assert said == "" and shown[-1] == "Молчу." and I.talk[-1]["message"].endswith("подумай") and I.talk[-1]["answer"] == "…" and not spoken  # still thinking: no word was said
L.halted = I.halt = False; L.halt(KOT); assert not L.halted and not I.halt  # nothing to stop
# --- to another character: to whom she speaks stands in the bubble and on the console, and no voice says it
import duet
L.partner = duet.Peer("c", {"name": "Камень", "full": "KamenAI", "names": ["Камень", "Камня", "Kamen"]}); wrote, was = [], live.console.spoke; live.console.spoke = lambda name, t, **k: wrote.append(t)
said, _ = answer("поговори с Камнем", "Камень", ", привет! ", "Как сыр? "); assert said == "Камень, привет! Как сыр?" and shown[-1].strip() == "КаменьИИ, привет! Как сыр?" == wrote[-1] and spoken == ["привет!", "Как сыр?"] and not any("Камень" in x for x in shown if "КаменьИИ" not in x) and L.pages.newest.pop("bare").strip() == "привет! Как сыр?", (said, shown, spoken)
L.isk.duet, asked_ = True, []; L.bubble = lambda t, **k: (shown.append(t), asked_.append(k.get("asked"))); L.may_show = lambda *a: True
answer("Привет, мышь!", "Сыр отличный. "); assert shown[-1].strip() == "КаменьИИ, Сыр отличный." and spoken == ["Сыр отличный."] and asked_[-1].startswith("КаменьИИ: ") and asked_[-1].endswith(", Привет, мышь!"), (shown, asked_)
said, _ = answer("ну?", "Раз. ", "Два. ", "Три. ", stop=1); assert shown[-1].startswith("КаменьИИ, Раз.") and shown[-1].endswith("…") and not said.startswith("Камень")
L.partner, L.isk.duet = None, False; answer("привет", "Камень, привет! "); assert shown[-1].strip() == "Камень, привет!" and spoken == ["Камень, привет!"]; live.console.spoke = was
# where she appears: straight ahead, unless a wall or a mirror is there; the host's own body is no wall
way = lambda *hits: live.before(types.SimpleNamespace(call=lambda *a, **k: {"hits": [{"path": h} for h in hits]}), {"x": 0, "y": 1, "z": 0}, 0, 1, 2)
assert way() and way("Root/Users/User Kot (ID1)/Head") and not way("Root/Mirror") and not way("Root/User Kot (ID1)/Hand", "Root/Wall")
print("ok")
