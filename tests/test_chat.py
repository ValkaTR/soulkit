"""Checks «Беседа»: when it is on, when she may keep silent, and that what she only hears stays in the conversation. No model, no Resonite."""
import standin
import datetime, json, pathlib, queue, sys, tempfile, threading, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character, chat, live, mind, musicbox, plate

V, R, M = live.Who("ValkaTR", None, True), live.Who("rava", "U-R"), live.Who("mila", "U-M")
same = lambda a, b: a.name == b.name

# by itself with two, by hand, or never
C = chat.Chat("авто", lambda: 5, same); assert not C.on() and C.label() == "Беседа\nавто"
C.said(V); C.said(V); assert not C.on(); C.said(R); assert C.on() and C.label() == "Беседа\nавто, идёт" and [w.name for w in C.people()] == ["ValkaTR", "rava"]
C.seen = [(w, at - 400) for w, at in C.seen]; assert not C.on() and C.people() == []
assert C.turn() == "вкл" and C.on(); assert C.turn() == "выкл" and not C.on(); C.said(V); C.said(R); assert not C.on() and C.turn() == "авто" and C.on()
assert chat.Chat("ерунда").mode == "авто"
# her name
for t in ("Душа, а ты?", "спроси у Души", "душенька!", "soul?"): assert C.called(t, character.me), t
for t in ("искренне", "искал", "да ну"): assert not C.called(t, character.me), t
assert C.spoken_to("Хорошо сказано! Рустам, а ты?", ["Аркадий", "Рустам"]) == "Рустам" and C.spoken_to("Я согласна с тем, что сказал Рустам.", ["Рустам"]) is None and C.spoken_to("А Аркадий, что скажет Рустам?", ["Рустам", "Аркадий"]) == "Аркадий"
n = C.note({"Рустам": ("он", "дракон"), "Мила": ("она", "")}, True); assert "Рустам (он, по виду дракон); Мила (она)" in n and "[молчу]" in n
assert C.note({"Мила": ("она", "")}, False) == "" and "[молчу]" not in C.note({}, True, True)

# her side, with a pretend world and a pretend mind
home = pathlib.Path(tempfile.mkdtemp()); (home / "config.json").write_text('{"host_name": "ValkaTR"}'); (home / "soul.md").write_text("душа"); character.me.home = home
says, asked = [], []
def model(cfg, system, messages, exact=False, trace=None):
    asked.append((system, messages)); yield from says.pop(0)
mind.MINDS["ollama"] = model; I = mind.Soul("ollama", home); no = lambda *a, **k: None
class World:
    look, name = {}, "test"
    def call(self, tool, **a): [self.look.setdefault(o["args"]["id"], {}).update(o["args"]["members"]) for o in a["ops"]]
def new(mode="авто"):
    global L, shown, turned
    I.forget(); asked.clear(); says.clear(); shown, turned = [], []
    L = live.Life.__new__(live.Life); L.isk, L.w, L.events, L.chat, L.eyes, L.last = I, World(), queue.Queue(), chat.Chat(mode, lambda: 5, I.same), None, 0
    L.ids = {f"k{c}_{p}": f"{c}{p}" for c in (live.CHAT, live.REPLY) for p in "ti"}
    L.turn_to, L.move, L.gesture, L.music, L.whisper, L.alone = lambda w: turned.append(w.name), no, no, no, lambda w: False, lambda w: False
    L.bubble = lambda t, *a, **k: shown.append(t); L.pages = types.SimpleNamespace(more=no, about=no, newest={}, current=lambda: None); L.mouth, L.hushed, L.quiet, L.reach = None, False, threading.RLock(), live.VOICE
    L.box = types.SimpleNamespace(choose=lambda t: None, tunes={}, stop=no); L.answered = datetime.datetime.now().astimezone()
class Stop(Exception): pass
def run(*events):
    """Events as from the panel, all waiting at once: (who, action, text)."""
    at = datetime.datetime.now().astimezone() + datetime.timedelta(seconds=5)
    class E:
        def __init__(self, *a): self.events = queue.Queue(); [self.events.put((at, *e)) for e in events]; self.events.put(Stop())
        def start(self): pass
    real, live.Ears = live.Ears, E
    try: L.run()
    except Stop: pass
    finally: live.Ears = real
said = lambda: [(t["who"].name, t["message"].partition("] ")[2], t["answer"]) for t in I.talk]
L_ = lambda: World.look.get(f"{live.CHAT}t", {}).get("Content")

def ready(mode="авто"):
    new(mode); L.pages.turn = L.pages.close = no; L.busy = lambda: False; L.both = None

# one person: she answers as always, and is not told that she may be silent
ready(); says[:] = [["Привет!"]]; run((V, "send", "привет")); assert said() == [("ValkaTR", "привет", "Привет!")] and "[молчу]" not in asked[0][0]
# two: she may be silent, and the words stay in the conversation
says[:] = [["[мол", "чу]"], ["Рустам сказал это."]]; run((R, "send", "я не согласен")); assert "[молчу]" in asked[1][0] and said()[-1] == ("rava", "я не согласен", chat.SILENT) and shown[-1] == "Слушаю..." and L_() == "Беседа\nавто, идёт"
run((V, "send", "Душа, что скажешь?")); s, m = asked[-1]; assert "[молчу]" not in s and "rava (он); ValkaTR (он)" in s  # called by name
assert [x["role"] for x in m] == ["user", "assistant", "user", "user"] and "не согласен" in m[2]["content"] and said()[-1][2] == "Рустам сказал это."
# a sign beside words is no silence
says[:] = [["Ну да. [молчу]"]]; run((R, "send", "вот")); assert said()[-1][2] == "Ну да."
# when more words wait, she hears the first ones out without thinking
ready("вкл"); says[:] = [["Ого."]]; run((V, "send", "раз"), (R, "said", {"text": "два", "voice": {}}), (V, "send", "три")); assert len(asked) == 1 and [x[2] for x in said()] == [chat.SILENT, chat.SILENT, "Ого."] and I.talk[1]["aloud"]
# switched off: every message gets an answer
ready("выкл"); says[:] = [["а"], ["б"]]; run((V, "send", "раз"), (R, "send", "два")); assert [x[2] for x in said()] == ["а", "б"] and "[молчу]" not in asked[1][0] and "несколько человек" in asked[1][0]
# «Отправить без ответа» works alone too, and is learned from
ready(); run((M, "add", "я люблю чай")); assert not asked and said() == [("mila", "я люблю чай", chat.SILENT)] and I.people.pending[("U-M", False)][1][0][1] == chat.SILENT and I.people.load("U-M")["messages"] == 1
# «Говорить без ответа» does the same with spoken words, also when she is called by name; without the mark she answers
ready(); run((M, "said", {"text": "Душа, я дома", "voice": {}, "quiet": True})); assert not asked and said() == [("mila", "Душа, я дома", chat.SILENT)] and I.talk[0]["aloud"]
says[:] = [["Привет!"]]; run((M, "said", {"text": "Душа, ты тут?", "voice": {}})); assert len(asked) == 1 and said()[-1][2] == "Привет!"
ready(); run((M, "add", "я люблю чай"))
run((V, "add", "")); assert "Сначала напиши" in shown[-1] and len(I.talk) == 1
# «Ответь сейчас»: three times, then only after new words; what is written goes along
says[:] = [["1"], ["2"], ["3"], ["4"], ["5"]]
for k in range(4): run((R, "reply", ""))
assert len(asked) == 3 and "высказаться сейчас" in asked[0][0] and "уже всё сказала" in shown[-1] and World.look[f"{live.REPLY}i"]["Tint"] == plate.tint(live.VOICE_OFF)
run((V, "add", "ещё")); assert World.look[f"{live.REPLY}i"]["Tint"] == plate.tint(live.REPLY_ON); run((R, "reply", "")); assert len(asked) == 4
run((R, "reply", "а это?")); assert said()[-1] == ("rava", "а это?", "5") and "[молчу]" not in asked[-1][0] and L.chat.asked == 0
L.answered = datetime.datetime.now().astimezone() + datetime.timedelta(minutes=1); run((R, "reply", "")); assert len(asked) == 5  # pressed while she was answering
# a secret she only heard stays one
ready(); run((R, "add", "по секрету: я боюсь грозы")); assert I.talk[0]["private"] and I.talk[0]["secret"] and ("U-R", True) in I.people.pending and not I.messages(V) and I.messages(R)
# her answer turns to the one she speaks to
ready("вкл"); says[:] = [["Да. ", "rava, а ты?"]]; run((R, "add", "ух"), (V, "send", "Душа, ну?")); assert turned == ["rava", "ValkaTR", "rava"]
# a break counts here as well
ready(); I.limits.of(R)["until"] = time.time() + 60; run((R, "add", "эй"), (R, "reply", "")); assert not I.talk and not asked and not L.chat.people(); I.limits.all.clear()
# the button
ready(); L.chat_mode(V); assert L_() == "Беседа\nвкл" and "больше слушаю" in shown[-1]; L.chat_mode(V); assert L_() == "Беседа\nвыкл"
print("CHAT OK")
