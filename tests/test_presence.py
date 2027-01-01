"""presence.py: the five statuses, in words, in Contacts and in the world. slips.py: words in Chinese letters. errand.tour(): a trip with several stops."""
import standin
import contextlib, io, json, pathlib, sys, tempfile, threading, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import character, contact, errand as E, friends, live, mind, presence as P, slips, teleport
with contextlib.redirect_stdout(io.StringIO()):
    import os
    end, os._exit = os._exit, lambda code: None
    from test_friends import Lives, told
    os._exit = end
quiet = lambda: contextlib.redirect_stdout(io.StringIO())

# --- the words
for t, r in {"Перейди в социальный статус.": P.SOCIABLE, "а также переходи в режим невидимки": P.INVISIBLE, "стань невидимым": P.INVISIBLE, "Душа, стань невидимкой пожалуйста": P.INVISIBLE, "поставь статус «Не беспокоить»": P.BUSY, "статус в сети": P.ONLINE, "будь общительнее": P.SOCIABLE, "set your status to away": P.AWAY, "go invisible": P.INVISIBLE, "can you go invisible?": P.INVISIBLE, "перестань быть невидимым": P.SOCIABLE, "перестань быть общительным": P.ONLINE, "switch to online mode": P.ONLINE}.items(): assert P.asked(t, ("Душа",)) == r, (t, P.asked(t, ("Душа",)))
for t in ("go away", "ты занят?", "я занят", "онлайн", "Мила стала невидимой", "будь занят завтра", "статус", "", "you are invisible", "go online and buy cheese"): assert P.asked(t) is None, t
assert [P.typed(t) for t in ("в сети", "не беспокоить", "Невидимый", "x", "")] == [P.ONLINE, P.BUSY, P.INVISIBLE, None, None]
home = pathlib.Path(tempfile.mkdtemp()); assert P.mode(home) == P.SOCIABLE; P.choose(home, P.BUSY); assert P.mode(home) == P.BUSY and P.shown(home, False) == P.BUSY and P.shown(home, True) == P.AWAY; P.choose(home, P.INVISIBLE); assert P.shown(home, True) == P.INVISIBLE
(home / P.FILE).write_text("oops"); assert P.mode(home) == P.SOCIABLE
for lang in ("ru", "en"):
    for m in P.MODES: P.choose(home, m); assert P.says(m, lang) and "{" not in P.card(home, lang)
assert P.listed(home).count("●") == 1

# --- in Contacts: who is invisible reads the host only, and what friends wrote waits; who is busy says so once
home = pathlib.Path(tempfile.mkdtemp()); (home / "profiles").mkdir(); k = Lives(home); asked, ask = [], k.ask
lamp = {"status": "online"}
def heard(tool, **a):
    asked.append(tool)
    if tool == "contact_status": lamp.update(status=a["status"]); return dict(lamp)
    return ask(tool, **a)
k.ask = heard; k.write("стань невидимым"); assert P.mode(home) == P.INVISIBLE; asked.clear()
with quiet(): k.friend("привет"); k.shine()
assert not k.mail() and "contact_news" not in asked and lamp["status"] == P.INVISIBLE; k.write("поставь статус В сети")
with quiet(): k.chat.next = 0; k.chat.look(); k.shine()
assert "contact_news" in asked and lamp["status"] == P.ONLINE; k.asleep = True
with quiet(): k.shine()
assert lamp["status"] == P.AWAY; k.asleep = False; k.chat.theirs = True; lamp["status"] = "the host's"; k.lit = None
with quiet(): k.shine()
assert lamp["status"] == "the host's", "never on the account of the host"

d = pathlib.Path(tempfile.mkdtemp())
for host, text in ((False, "от друга"), (True, "от хоста")): friends.post(d, {"user": "U", "host": host, "kind": "Text", "text": text, "at": time.time()}); time.sleep(.002)
assert [x["text"] for x in friends.take(d, waits=True)] == ["от хоста"] and [x["text"] for x in friends.take(d)] == ["от друга"]

# --- in the world: only who is sociable begins to talk, and once, until somebody answers
class Isk:
    mind, cfg, grave, home, talk = "ollama", {}, "", d, []
    stories = types.SimpleNamespace(now=lambda: None, inside=lambda *a: False); radio = types.SimpleNamespace(exam=types.SimpleNamespace(on=lambda *a: False)); school = types.SimpleNamespace(on=lambda *a: False); sulks = types.SimpleNamespace(active=lambda k: False)
    people = types.SimpleNamespace(key=lambda w: "host", called=lambda k, n, w: n)
    def muse(self, name): return f"Скучаешь, {name}?"
L = object.__new__(live.Life); L.isk, L.flesh, L.last, L.asleep, L.lang, said = Isk(), types.SimpleNamespace(home=d), 0, False, "ru", []; L.chat = types.SimpleNamespace(on=lambda: False)
L.gallery = None; L.near = lambda: live.Who("Host", "U-H", True); L.turn_to = lambda w: None; L.tell = lambda t, **k: said.append(t); L.busy = lambda: False; L.setting = lambda n, u: u; no = lambda: False
with quiet():
    P.choose(d, P.ONLINE); L.chatter(no); assert not said; P.choose(d, P.SOCIABLE); L.chatter(no); assert said == ["Скучаешь, Host?"]; L.chatted = 0; L.chatter(no); assert len(said) == 1
    L.last = time.time(); L.chatter(no); assert len(said) == 1; L.mode(P.INVISIBLE); assert "Невидим" in said[-1] and P.mode(d) == P.INVISIBLE and "аккаунт твой" in said[-1]
assert friends.befriend(L, "", None) == friends.HIDDEN and friends.likes(L, live.Who("Kot", "U-K")) == ""

# --- Chinese letters
S1 = "Цели общие, а не накопление богатства少数."; assert slips.odd(S1, "чем это отличается?") and not slips.odd(S1, "напиши иероглиф кошки") and not slips.odd("Привет — «да»… 5 ℃", "") and slips.without(S1) == "Цели общие, а не накопление богатства."
D = slips.Drop("привет"); assert "".join(D.feed(x) for x in ("богатства", " 少", "数", ". Вот ", "так")) + D.feed("", final=True) == "богатства. Вот так" and D.slip.endswith("少数"); D = slips.Drop("как будет кот по-японски"); assert D.feed("猫") == "猫"
n = slips.note("что?", ["Да.", S1], "Qwen3.5 9B"); assert "少数" in n and "в Китае" in n and "{" not in n and slips.note("что?", ["Да."]) == "" and "Китае" not in slips.note("что за иероглифы?", [], "Gemma") != "" and "characters" in slips.note("x", [S1], "", "en")
def answers(*said):
    left, me = list(said), types.SimpleNamespace(home="/nowhere", growth=None, me=types.SimpleNamespace(he=True), fact="", sums=[], talk=[], toolbox=lambda: [], slip=""); me._ask = lambda *a, **k: iter([left.pop(0)])
    with quiet(): return "".join(mind.Soul.steadied(me, "привет", [], 0, 0, "", [{"role": "user", "content": "привет"}])), me.slip
assert answers(S1, "Хорошо.") == ("Хорошо.", "") and answers(S1, S1, S1) == (slips.without(S1), S1)

# --- a trip with several stops
H = teleport.HERE
for t, r in {"телепортируйся к ёлке, постой там 5 секнд, потом вернись обратно": ["ёлке", 5, H], "Так, давай попробуем: телепортируйся к ёлке, постой там пять секунд, потом вернись обратно.": ["ёлке", 5, H], "телепортируйся к ёлке и через минуту вернись ко мне": ["ёлке", 60, H], "teleport to the tree, wait there for five seconds and come back": ["tree", 5, H],
             "телепортируйся к ёлке, потом к зеркалу, потом вернись": ["ёлке", E.USUAL, "зеркалу", E.USUAL, H], "Душа, телепортируйся на спавн и вернись": ["спавн", E.USUAL, H]}.items(): x = E.tour(t, ("Душа",)); assert x and [next(iter(s.values())) for s in x] == r, (t, x)
for t in ("телепортируйся к ёлке", "телепортируйся к ёлке, там красиво", "подожди 5 секунд", "вернись", "не телепортируйся к ёлке, вернись", "обнови движок и телепортируйся ко мне"): assert E.tour(t) is None, t
assert E.returns("вернись ко мне") and E.returns("Душа, вернись обратно!", ("Душа",)) and not E.returns("вернись к теме") and not E.returns("когда вернёшься?")
went = []; L.w = types.SimpleNamespace(name="W", call=lambda t, **a: {"users": [{"id": "U-H", "isLocal": True, "name": "Host"}]}); L.isk.places = types.SimpleNamespace(known=lambda *a: [])
def leap(goal, *a, **k): went.append(goal); L.jumped += 1
L.leap = leap; said.clear(); L.touring = 7; L.tour([{"wait": .1}, {"go": H}], live.Who("Host", "U-H", True), "host", True, 7); assert went == [H] and "снова с тобой" in said[0]
threading.Timer(.3, lambda: setattr(L, "touring", 8)).start(); L.tour([{"wait": 30}, {"go": H}], live.Who("Host", "U-H", True), "host", True, 7); assert went == [H], "another jump ends the trip"
print("PRESENCE OK", flush=True)
os._exit(0)
