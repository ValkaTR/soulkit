"""Checks without a model that the radio exam game asks, understands and judges rightly, and never gives the answer away."""
import standin
import pathlib, random, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import exam as X, ham, tongue, json, tempfile
E = tongue.family("en")
if not X.read("ru"):
    e = X.Exam(home=pathlib.Path(tempfile.mkdtemp())); assert not X.read("en") and "нет" in e.note("k", "погоняй меня по экзамену радиолюбителя", True, "ru", 5) and not e.games; print("no question lists here, see radio/README.md: only an empty game was tried"); sys.exit()

with tempfile.TemporaryDirectory() as d:  # a list with nothing but headings is no exam: she says so and offers nothing
    here, X.HERE = X.HERE, pathlib.Path(d); (X.HERE / "d_ru.txt").write_text("# Пусто (2)\n# Ещё\n"); e = X.Exam()
    assert X.read("ru") == [] and "здесь нет" in e.note("k", "погоняй меня по экзамену радиолюбителя", True, "ru", 5) and not e.games
    X.HERE = here

# --- the questions: the same in three languages, one right answer each
lists = {l: X.read(l) for l in ("ru", "en", "et")}
for l, parts in lists.items():
    assert sum(n for n, _ in parts) == 20 and sum(len(q) for _, q in parts) == 150, l
    for (n, qs), (_, other) in zip(parts, lists["et"]):
        for q, o in zip(qs, other):
            assert q["id"] == o["id"] and len(q["options"]) == 3 == len(set(q["options"])) and q["options"].index(q["right"]) == o["options"].index(o["right"]) and (l == "et" or bool(tongue.RUSSIAN.search(q["text"])) == (l == "ru")), q
text = (X.HERE / "d_ru.txt").read_text(); assert text.count("\n+ ") == 150 and text.count("\n- ") == 300

# --- answers: every option of every question by number and word for word, in every order
for l, chosen in (("ru", X.chosen), ("en", E.exam.chosen)):
    lost = 0
    for _, qs in lists[l]:
        for q in qs:
            for turn in range(3):
                o = q["options"][turn:] + q["options"][:turn]
                for i in range(3):
                    assert chosen(str(i + 1), o) == i, (o, i)
                    got = chosen(o[i], o); assert got in (i, None), (o, i, got); lost += got is None
    assert not lost, (l, lost)
o = ["1000 ватт", "1 ватт", "0,001 ватта"]
for t, want in {"1": 0, "первый": 0, "думаю, второй": 1, "Ответ 3!": 2, "вариант номер два": 1, "1 ватт": 1, "1000 ватт": 0, "это 1000 ватт, конечно": 0, "4": None, "первый или второй": None, "а сколько это?": None, "не знаю": None, "": None}.items(): assert X.chosen(t, o) == want, (t, X.chosen(t, o))
o = ["Полярность напряжения в ней не меняется", "Полярность напряжения в ней меняется", "На её концах всегда +1,5 вольта"]
for t, want in {"не меняется": 0, "меняется": None, "полярность меняется": None, "полтора вольта": None, "всегда 1,5 вольта": 2}.items(): assert X.chosen(t, o) == want, (t, X.chosen(t, o))
o = ["Частоту", "Мощность", "Длину волны"]
for t, want in {"длину волны": 2, "наверное, мощность?": 1, "А что такое длина волны?": None, "мощность или частоту": None, "привет, у меня 2 вопроса про всякое разное и ещё кое-что": None}.items(): assert X.chosen(t, o) == want, (t, X.chosen(t, o))
assert E.exam.chosen("I think it is the third one", ["Power", "Voltage", "Current"]) == 2 and E.exam.chosen("the first one", ["Power", "Voltage", "Current"]) == 0 and E.exam.chosen("one", ["Power", "Voltage", "Current"]) == 0 and E.exam.chosen("I think 2", ["Power", "Voltage", "Current"]) == 1 and E.exam.chosen("power", ["Power", "Voltage", "Current"]) == 0

LONG = "Обычно нормальные люди после этого вместо предохранителя ставят гвоздь, но на самом деле правильный ответ — 2."  # so he answered, and it was not understood
o = ["Поставить предохранитель посильнее", "Выяснить, почему он сгорел", "Соединить проволокой"]
for t, want in {LONG: 1, "ну тут же всё очевидно любому радиолюбителю, я выбираю третий": 2, "точно не вариант 1, это глупость какая-то, мой ответ будет вариант номер три": 2, "точно не 1": None, "ответ 1 или ответ 2": None, "а почему ответ 2 неправильный, расскажи мне, пожалуйста?": None, "правильный ответ 2?": 1}.items(): assert X.chosen(t, o) == want, (t, X.chosen(t, o))
assert E.exam.chosen("Normal people would just put a nail in there, but really the right answer is number two.", ["Stronger", "Find out why", "Wire"]) == 1

# --- a game: note() is what she is told, owed() what the program writes after her words
G = X.Exam(random.Random(1))
def say(t, now=100, k="kot", radio=False):
    told = G.note(k, t, radio, "ru", now); tail = G.owed(k); assert not G.owed(k); return told, tail
for t in ("завтра экзамен по математике, задай вопрос", "привет", ""): assert say(t) == ("", ""), t
n, w = say("я боялся экзамена радиолюбителя"); assert "только по-эстонски" in n and not w and not G.games and not say("я сдал экзамен")[0] and "программа знает" in say("я сдал экзамен", radio=True)[0]
n, w = say("погоняй меня по экзамену радиолюбителя"); g = G.games["kot"]; q = g["q"]; assert q["text"] in w and all(f") {x}" in w for x in q["options"]) and q["text"] not in n and "Верный ответ" not in w and "«хватит»" in n
assert not G.note("anna", "2", True, "ru", 101) and not G.owed("anna"); n, w = say("а можно вопрос?"); assert "не нашла" in n and w == "\n\nВопрос ещё ждёт ответа, назови номер: 1, 2 или 3. Ответов ещё не было." and g["q"] is q
n, w = say("подскажи"); gone = int(re.search(r"вариант (\d) точно неверный", w)[1]); assert g["options"][gone - 1] != q["right"] and q["right"] not in n + w; n, w = say("ещё подсказку"); assert "ещё подсказку" in n and not w
et = next(x for _, qs in lists["et"] for x in qs if x["id"] == q["id"]); n, w = say("а как это по-эстонски?"); assert et["text"] in w and f"{g['options'].index(q['right']) + 1}) {et['right']}" in w
bad = next(i for i, x in enumerate(g["options"], 1) if x != q["right"]); n, w = say(str(bad)); assert "неверно" in n and q["right"] in n and f"Верный ответ: {q['right']}" in w and "верно 0 из 1" in w and g["q"] is not q and g["q"]["text"] in w and g["q"]["text"] not in n and g["line"][X.AGAIN - 1] is q
q = g["q"]; n, w = say(q["right"]); assert "это верно" in n and "Верно!" in w and "верно 1 из 2" in w
q = g["q"]; assert "пропустил" in say("дальше")[0] and g["line"][-1] is q and "не знает" in say("не знаю")[0]
G.note("kot", "дальше", False, "ru", 100); q = g["q"]; n, w = say("1"); assert "не нашла" in n and q["text"] in w and g["q"] is q  # she was interrupted and the question never seen: it is asked again and nothing judged
n, w = say("хватит"); assert "окончена" in n and w.endswith("Счёт: верно 1 из 3.") and say("2") == ("", "")
say("давай экзамен по радио"); assert G.on("kot", 101) and say("2", now=100 + X.KEEP + 1) == ("", "") and not G.games
for luck, word in ((1, "теория сдана"), (0, "нужно 15.")):
    n, w = say("давай настоящий экзамен радиолюбителя"); assert "Вопрос 1 из 20" in w; seen = set()
    while "kot" in G.games:
        g = G.games["kot"]; seen.add(g["q"]["id"]); i = g["options"].index(g["q"]["right"]) + 1; n, w = say(str(i if luck else i % 3 + 1))
    assert len(seen) == 20 and word in w and ("верно 20 из 20" if luck else "верно 0 из 20") in w and ("поздравь" if luck else "подбодри") in n, (n, w)
g2 = E.exam.Exam(random.Random(2)); n = "".join(g2.note("k", t, True, "en", 5) + g2.owed("k") for t in ("quiz me for the ham exam", "hint", "in Estonian?", "what?", "next", "2", "I don't know", "stop")); assert not tongue.RUSSIAN.search(n) and "Score: " in n and "is over" in n, n

# --- questions and scores of her own are cut out, however the stream is cut
def through(text, short=True, size=3, m=X):
    f = m.Words(short); return "".join(f.feed(text[i:i + size]) for i in range(0, len(text), size)) + f.feed("", True)
for size in (1, 3, 7, 999):
    for t, want in {"Точно! Пластмасса — это изоляция, ток бежит внутри. Счёт: верно 3 из 3.\n\nВопрос 4 из 20: Что такое антенна?\n1) Устройство": "Точно! Пластмасса — это изоляция, ток бежит внутри.",
                    "Ой, настоящий? Поехали!\n\n Вопрос первый, вопрос один.": "Ой, настоящий? Поехали!", "Вопрос 2: что такое ток?": "Вот.", "Молодец! Следующий вопрос: что такое ток?": "Молодец!", "Верно!\n\nА что такое антенна?": "Верно!",
                    "Хороший вопрос! Подумай ещё": "Хороший вопрос! Подумай ещё", "Верно! Напряжение — оно и в вольтах.": "Верно! Напряжение — оно и в вольтах.", "Верно": "Верно"}.items(): assert through(t, size=size).strip() == want, (t, size, through(t, size=size))
assert through("Антенна излучает.\n\nПодумай.", short=False) == "Антенна излучает.\n\nПодумай." and through("Right! Score: 3 right out of 3. Question 4: What", m=E.exam).strip() == "Right!"
G = X.Exam(random.Random(1)); assert G.words("kot") is None; G.note("kot", "давай экзамен по радио", True, "ru", 1); assert G.words("kot").short; G.owed("kot"); G.note("kot", "а можно вопрос?", True, "ru", 2); assert not G.words("kot").short

import contextlib, io, live, mind  # and through her whole mind
h = pathlib.Path(tempfile.mkdtemp()); (h / "config.json").write_text("{}"); (h / "soul.md").write_text("душа"); I, late = mind.Soul("ollama", h), []
def fake(cfg, system, messages, exact=False, trace=None):
    for x in ("Точно", "! Вопрос", " 7 из 20: Что", " такое гвоздь?\n1) Да"): yield x
    late.append(1); yield "\n2) Нет"
mind.MINDS["ollama"] = fake; I.aside = I.radio.note(I.people.key(live.Who("Kot", "U-Kot")), "давай настоящий экзамен радиолюбителя", "ru")  # as live.py does
with contextlib.redirect_stdout(io.StringIO()): a = "".join(I.say("[сейчас, текстом, Kot] давай настоящий экзамен радиолюбителя", live.Who("Kot", "U-Kot")))
assert a.startswith("Точно!") and a.count("Вопрос") == 1 and "Вопрос 1 из 20" in a and "гвоздь?" not in a and I.talk[-1]["answer"] == a.strip() and not late, a

# «верно» once: hers or the program's
G = X.Exam(random.Random(1)); i = lambda: str(G.games["kot"]["options"].index(G.games["kot"]["q"]["right"]) + 1); G.note("kot", "давай экзамен по радио", True, "ru", 1); G.owed("kot")
for hers, twice in (("Верно! Молодец.", False), ("Молодец!", True), ("Это неверно!", True), ("Правильно, так и есть", False)): G.note("kot", i(), True, "ru", 2); assert G.owed("kot", hers).strip().startswith("Верно! ") == twice, hers
assert through("Поздравляю! 17 верных ответов из 20 это отлично.", short=False).strip() == "Поздравляю!" and "145,500 МГц" in G.note("kot", "напомни, где короткие волны?", True, "ru", 3) and "145,500 МГц" in ham.Radio().note("k", "мой позывной ES1ABC")

# --- a pause: kept after every answer, for a week, over a restart, in either language
home = pathlib.Path(tempfile.mkdtemp()); G = X.Exam(random.Random(3), home); good = lambda: str(G.games["kot"]["options"].index(G.games["kot"]["q"]["right"]) + 1)
n, w = say("Давай проведём экзамен, настоящий экзамен радиолюбителя."); assert "Экзаменатор здесь ты" in n and "Вопрос 1 из 20" in w; say(good()); say(good()); g = G.games["kot"]; q, order = g["q"], g["options"]
n, w = say("обычно ставят гвоздь"); assert "верно 2 из 2" in w and "ждёт ответа" in w and "счёта не называй" in n and q["text"] in say("повтори вопрос")[1]
n, w = say("давай сделаем паузу"); assert "на паузе" in w and "верно 2 из 2" in w and "kot" not in G.games and say("2") == ("", "") and (home / "exams.json").stat().st_mode & 0o77 == 0
G = X.Exam(random.Random(4), home); n, w = say("продолжим экзамен", 10 ** 6); assert "Вопрос 3 из 20" in w and q["text"] in w and "верно 2 из 2" in w and G.games["kot"]["options"] == order and len(G.games["kot"]["line"]) == 17 and "с того же места" in n
G = X.Exam(random.Random(4), home); n, w = say("давай настоящий экзамен радиолюбителя"); assert "Вопрос 3 из 20" in w  # she slept, nobody said «пауза»; a full exam is not thrown away by chance
say(good()); n, w = say("хватит"); assert "на паузе" in w and "верно 3 из 3" in w; assert "Вопрос 4 из 20" in say("продолжай", 200)[1] and "Вопрос 4" in say("продолжим", 201)[1]; say("отложим до завтра", 202); assert say("продолжай", 202 + X.KEEP) == ("", "")
say("погоняй меня по экзамену радиолюбителя", 5000); assert not G.games["kot"]["real"]; say(good(), 5000); assert "верно 1 из 1" in say("пауза", 5000)[1] and set(G.kept["kot"]) == {"real", "practice"} and "Вопрос 4 из 20" in say("продолжим настоящий экзамен", 5001)[1]
G2 = E.exam.Exam(random.Random(1), home); n = G2.note("kot", "let's continue the exam", True, "en", 9) + G2.owed("kot"); assert "Question 4 of 20" in n and "3 right out of 3" in n and not tongue.RUSSIAN.search(n), n
n, w = say("давай новый настоящий экзамен радиолюбителя", 5002); assert "Вопрос 1 из 20" in w; say(good(), 5002)  # in the middle of the old one
say("пауза", 5003); n, w = say("давай новый настоящий экзамен радиолюбителя", 10 ** 5); assert "Вопрос 1 из 20" in w
while "kot" in G.games: n, w = say(good())
assert "теория сдана" in w and "real" not in G.kept["kot"]  # over is over
G.note("anna", "давай экзамен по радио", True, "ru", 1); G.forget("kot"); assert set(json.loads((home / "exams.json").read_text())) == {"anna"} and say("продолжим экзамен") == ("", "")
G.note(None, "давай настоящий экзамен радио", True, "ru", 1); assert "null" not in (home / "exams.json").read_text()  # the console: who types there is not known
(home / "exams.json").write_text("{oops"); G = X.Exam(home=home); say("давай экзамен по радио"); assert (home / "exams.json").read_text() == "{oops"

# --- inside her radio knowledge
R = ham.Radio(); assert "хочет сыграть" in R.note("k", "погоняй меня по экзамену радиолюбителя", "ru", 0) and R.exam.owed("k") and "терпеливый учитель" not in R.note("k", "а потренируемся ещё?", "ru", 5)
assert "ответил" in R.note("k", "2", "ru", 6) and "окончена" in R.note("k", "всё, пока!", "ru", 7) and "73" in R.note("k", "ну пока", "ru", 8)

# --- channels of small radios
sure = lambda t, h=ham: h.Radio().note("k", t)
n = sure("какая частота у 5 канала на рации?"); assert "канал 5: 446,05625 МГц" in n and "соседние" not in n
for t in ("на рации пятый канал какая частота?", "рация, 5-й канал", "рации на канале номер 5"): assert "канал 5: 446,05625" in sure(t), t
n = sure("на рациях канал 2 мешает каналу 1"); assert "446,01875" in n and "446,00625" in n and "соседние" in n
assert "канал 16: 446,19375" in sure("дай список каналов PMR") and "446.05625 МГц это канал 5" in sure("в рации 446.05625") and "канала 20 нет" in sure("рация, канал 20") and "это канал" not in sure("в PMR 446.100 МГц") and not sure("по телевизору 5 канал")
n = sure("which frequency is channel five on my walkie-talkie?", E.ham); assert "channel 5: 446.05625 MHz" in n and not tongue.RUSSIAN.search(n), n
assert "класс B" in sure("мой позывной ES1ABC") and "класс D" in sure("позывной ES1ABCD") and "класс A" in sure("позывной ES1AB") and "класс" not in sure("позывной ES9AB") + sure("позывной OH2ABC")
print("ok")
