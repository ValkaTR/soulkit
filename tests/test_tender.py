"""Nobody meows at somebody who is sad: tender.py. No model."""
import standin
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import tender as T

for t in ("У меня сегодня умер кот", "Бабушка умерла", "вчера похоронили отца. мне плохо", "мне грустно", "мне сегодня очень одиноко", "Мне страшно", "я боюсь темноты", "я сижу и плачу", "она меня бросила", "меня уволили", "мы расстались", "у мамы рак", "папа в больнице", "у меня паническая атака", "зуб очень болит", "Привет. Моей собаки не стало.",
          "My cat died today.", "I'm so sad", "i feel really lonely", "she left me", "my dad is in the hospital", "we broke up", "I am scared"): assert T.sad(t), t
for t in ("привет", "мне не страшно", "мне уже не грустно", "мне совсем не больно", "у меня телефон умер", "вчера сервер умер, чиню", "я умер со смеху", "мой персонаж погиб в игре", "Ленин умер в 1924", "когда умер Пушкин?", "мне страшно интересно", "мне плохо видно", "мне плохо слышно тебя", "мне грустно ахахах", "я боюсь, что опоздаю", "мой кот спит", "мы сегодня убили босса, он погиб",
          "my phone died", "I'm afraid that is wrong", "my battery died today", "i died laughing today", "как дела у кота?", "Я упал, но мне не больно", "мяу", "бросил мяч", "он бросил палку"): assert not T.sad(t), t
# it goes on for a while, for this person alone, and ends with a laugh, with a good word, or when they ask for a meow
x = T.Tender(); h = lambda t, k="a", now=1000, **m: x.hears(k, t, now=now, **m)
assert not h("привет") and h("у меня умер кот") and h("он жил у меня 12 лет") and h("не знаю, что теперь делать") and not h("привет", "b") and x.now(1100) and not x.now(9000)
assert not h("ладно, мне уже легче") and not x.now(1000) and not h("пойдём гулять")
for end in ("ахаха", "мяукни мне пожалуйста", "развесели меня", "I feel better"): assert h("мне грустно") and not h(end), end
assert h("мне грустно") and [h("и вот") for _ in range(6)] == [True] * 4 + [False] * 2 and h("мне грустно") and not h("и вот", now=9000) and h("ну вот", heavy=True)
# the answer, in whatever pieces it comes
def said(t, own=("Сыр мне в уши!", "Пик!"), on=True, lang="ru"):
    out = set()
    for n in (1, 3, 7, 999):
        p = T.Plainly(on, own, lang); out.add("".join(p.feed(t[i:i + n]) for i in range(0, len(t), n)) + p.feed("", final=True))
    assert len(out) == 1, out; return out.pop()
for t, r in {"Мяу. Мне жаль. Садись рядом.": "Мне жаль. Садись рядом.", "Мяу, мне жаль.": "Мне жаль.", "Мяу-мяу... Я тут.": "Я тут.", "Мне жаль. Мяу. Посидим.": "Мне жаль. Посидим.", "Твой кот говорил мяу и мурчал.": "Твой кот говорил мяу и мурчал.", "Пик! Сыр мне в уши! Как же так.": "Как же так.", "Мяу.": "Я рядом.",
             "Пикник отменили.": "Пикник отменили.", "Мурка была хорошая.": "Мурка была хорошая.", "Мне жаль.\nРасскажи о нём.": "Мне жаль.\nРасскажи о нём.", "Стоит 3.5 евро. Мяу": "Стоит 3.5 евро.", "": ""}.items(): assert said(t) == r, (t, said(t))
assert said("Meow. I am sorry.", lang="en") == "I am sorry." and said("Meow.", lang="en") == "I am here." and said("Мяу. Иду.", on=False) == "Мяу. Иду."
print("ok")
