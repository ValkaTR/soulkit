"""What somebody orders and the program does by itself, without the mind: their words stand over the reply and in the console all the same."""
import standin
import datetime, pathlib, sys, time, types

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import console, live

seen, shown = [], []
console.heard = lambda said, name, text, *a, **k: seen.append((name, text))
console.spoke = lambda name, t, **k: seen.append(("Soul", t))
L = live.Life.__new__(live.Life); host, kot, now = live.Who("Host", None, True), live.Who("Kot", "U-1", False), datetime.datetime.now()
L.absences = types.SimpleNamespace(host="host", woke=lambda x: None); L.chat = types.SimpleNamespace(said=lambda who: None, on=lambda: False); L.chat_look = lambda: None
L.isk = types.SimpleNamespace(cfg={}, limits=types.SimpleNamespace(left=lambda who: 0, hears=lambda who, t: True), people=types.SimpleNamespace(label=lambda who: who.name, names=lambda who: []))
L.translates = lambda *a: False; L.board = None; L.busy = lambda: True; L.gesture = lambda t: None; L.mouth = None; L.farewell = L.christen = lambda *a: False; L.from_plate = lambda *a: False
L.answers = lambda who, t: False; L.bubble = lambda t, keep=False, polite=False, asked="", since=None: shown.append((asked, t)); L.may_show = lambda who, t: "секрет" not in t
L.answer = lambda now, who, t, **k: seen.append(("answer", t))
def wants(who, t):
    if "перезапусти" in t: L.tell("Скажи «да»."); L.tell("И ещё.")
    return "перезапусти" in t or t == "молча"
L.wants = wants
do = lambda t, who=host, voice=None: (seen.clear(), shown.clear(), L.handle(now, who, "send", t, voice))[0]
do("перезапусти Resonite", voice={"speech": 1}); assert seen == [("Host", "перезапусти Resonite"), ("Soul", "Скажи «да»."), ("Soul", "И ещё.")], seen
assert shown == [("Host: перезапусти Resonite", "Скажи «да»."), ("Host: перезапусти Resonite", "И ещё.")]
do("молча"); assert seen == [("Host", "молча")] and not shown, "obeyed without a word"
do("перезапусти, это секрет", kot); assert shown[0][0] == "", "a secret is not for the panel"
do("как дела?"); assert seen == [("answer", "как дела?")], "the mind's own way writes it down itself"
L.tell("Напоминаю!"); assert shown[-1] == ("", "Напоминаю!")
do("молча"); L.bidden["at"] -= live.ORDERED + 1; L.tell("Напоминаю!"); assert shown[-1][0] == "", "long after"

print("слова над ответом: всё хорошо")
