"""Checks what she knows about her world: the topic a message speaks of comes to mind, and nothing else; both languages have the same topics."""
import standin
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import homeworld as h, tongue
ask = lambda t, l="ru": h.about(t, l)
for t in ("Привет, как дела?", "Попроси Клода поставить тут лампу", "Ты умеешь петь?", "", "мне грустно сегодня"): assert ask(t) == "", (t, ask(t))
for t in ("Hi, how are you?", "ask Claude to put a lamp here", "I made a cake"): assert ask(t, "en") == "", (t, ask(t, "en"))
ru, en = h.read("ru"), h.read("en")
assert len(ru[1]) == len(en[1]) > 5 and all(w and what for _, w, what in ru[1] + en[1]) and len(ru[0]) < 400 and len(en[0]) < 400  # her room is small
assert all(len(what) < 480 for *_, what in ru[1] + en[1]) and h.read("xx") == ("", [])
for t, what in (("мы с протогенами", "Протоген"), ("слушаю синт", "Синт"), ("это на LogiX", "ProtoFlux"), ("Это мой OC", "OC")): assert what in ask(t), t
for t in ("датчик сломан", "у меня синий мяч", "логика у тебя есть", "люблю синтезаторы"): assert ask(t) == "", (t, ask(t))
for t, what in (("I'm a protogen", "Protogen"), ("Boop!", "Boop"), ("made in LogiX", "ProtoFlux")): assert what in ask(t, "en"), t
for t in ("read a book", "that is logical", "available now"): assert ask(t, "en") == "", (t, ask(t, "en"))
assert ask("Протоген, авали и сергал").count("Ты знаешь") == h.MOST and tongue.family("en").homeworld.about("a protogen", "en").startswith("You know about your world")
print("all right")
