"""Checks the game «Ам!» without any model: that it needs a plain yes, that «стоп» always ends it, and that nobody stays inside."""
import standin
import pathlib, shutil, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character, gulp, mind, tongue

en = tongue.family("en").gulp
for g, yes, no in ((gulp, ("давай поиграем в «Ам!»", "хочу в Ам", "поиграем в Ам?", "сыграем в хищника и добычу", "ам?  ", "ам, только ты хищник"), ("дай мяч вам", "там!", "я дам тебе сыр", "поиграем в сказку")),
                   (en, ("let's play Gulp!", "want to play \"Gulp\"?", "a round of gulp", "gulp, but you're the predator"), ("a gulp of tea", "gulp, that's scary", "let's play a story", "hi"))):
    for t in yes: assert g.NAMED.search(t), t
    for t in no: assert not g.NAMED.search(t), t
for g, yes, no in ((gulp, ("да", "Да, согласен!", "давай"), ("да, но потом", "нет", "не хочу", "да?", "привет")), (en, ("yes", "sure, let's go"), ("yes, but later", "no", "yes?", "hi"))):
    for t in yes: assert g.agrees(t), t
    for t in no: assert not g.agrees(t), t
for t in ("стоп", "Стоп! выпусти меня", "stop", "STOP IT"): assert gulp.halts(t) and en.halts(t), t
assert gulp.hunter("съешь меня") == "she" and gulp.hunter("я тебя съем") == "they" == gulp.hunter("я съем тебя!") and en.hunter("eat me") == "she" and en.hunter("I'll eat you") == "they"

for t in ("я возбуждён", "прижмись голенькой", "I'm aroused", "get naked"): assert gulp.hot(t) and en.hot(t), t
for t in ("голова болит", "голодный кот", "огромный голубь", "раздели со мной сыр", "I'm a hungry cat", "*hug* you're funny"): assert not gulp.hot(t) and not en.hot(t), t
assert gulp.moved(gulp.begin(""), "", "Всё, игра окончена!") is None and en.moved(en.begin(""), "", "The game ends right here.") is None
def shown(text, by):  # in pieces of any length
    s = gulp.Sign(); return "".join(s.feed(text[i:i + by]) for i in range(0, len(text), by)) + s.feed("", final=True), s.seen
for by in (1, 3, 100): assert shown("*Тихо крадусь* Ам! Я *очень* рада *прыг* [внутри]", by) == ("Тихо крадусь. Ам! Я очень рада прыг", "внутри"), shown("*Тихо крадусь* Ам! Я *очень* рада *прыг* [внутри]", by)
gulp.random.randint = lambda a, b: 1  # the worst luck there is
g, seen = {**gulp.begin("съешь меня")}, []
for n in range(4): seen.append(gulp.card({"gulp": g, "past": []}, "Кот")); g = gulp.moved(g, "", "Мимо.") if n < 3 else gulp.moved(g, "", "Ам! Попался.")
assert ["срывается" in x for x in seen] == [True, True, False, False] and "наловчилась" in seen[3] and "наловчилась" not in seen[2] and g["spot"] == gulp.IN and g["tries"] == 0
g = gulp.begin("я тебя съем")
for n in range(5): assert "наловчилась" not in gulp.card({"gulp": g, "past": []}, "Кот"); g = gulp.moved(g, "", "Мимо.")
assert "в животе у Души" in gulp.note({"hunter": "she"}) and "в животе у собеседника" in gulp.note({"hunter": "they"})
assert gulp.owed("Я хищник? Ам! Словом «стоп» закончим.") and not gulp.owed("«Стоп» всё кончает. Играем? ")
for g, no, yes in ((gulp, "Ам! Ой, это был воздух.", "Ам! Попался."), (en, "Gulp — oops, just the air.", "Gulp! Got you.")):
    x = {**g.begin(""), "lucky": True}; assert g.moved(x, "", no)["spot"] == g.FREE and g.moved(x, "", yes)["spot"] == g.IN
x = gulp.begin(""); assert "попросил комнату" not in gulp.card({"gulp": x, "past": []}, "Кот", "ем картошку в комнате"); assert "попросил комнату" in gulp.card({"gulp": x, "past": []}, "Кот", "а можно мне тут комнату с диваном?")
assert "попросил комнату" in gulp.card({"gulp": gulp.moved(x, "", "Готово."), "past": []}, "Кот", "сижу") and en.ROOM.search("can I have a room with a sofa in here?") and not en.ROOM.search("I hide behind the sofa")
first, pip = character.me, object.__new__(character.Character)
pip.id, pip.he, pip.name, pip.latin, pip.tag, pip.cases, pip.kinds, pip.data = "pip", True, "Пип", "Pip", "Pip (AI)", ["Пип", "Пипа", "Пипу", "Пипа", "Пипом"], ["выдра"] * 5, {}
def texts(m): return [m.told(x) for x in (m.OFFER, m.BUSY, m.NO, m.HOT_CARD)] + [m.note({"hunter": h}) for h in ("she", "they")] + [m.card({"gulp": {"hunter": h, "spot": p, "turns": 0, "tries": n}, "past": []}, "Душа Петрова") for h in ("she", "they") for p in (m.FREE, m.CAUGHT, m.IN) for n in (0, 9)]
hers = "".join(texts(gulp)); assert "ещё не поймала" in hers and "у Души" in hers and "маленькая, но хитрая" in hers
character.me = pip; his = "".join(texts(gulp)); character.me = first
for a, b in gulp.HIS.items(): assert a in hers and a not in his, a
assert "у Пипа" in his and "Проглоченный Пип" in his and "Собеседник: Душа Петрова" in his and "Душ" not in his.replace("Душа Петрова", "")
for t in ("играем ам! начинай охоту :3", "лови меня", "съешь меня", "- что-то у тебя не ловиться опять", "ты охотишься", "ешь меня"): assert gulp.hunter(t) == "she", t
for t in ("я начинаю охоту", "поиграем в ам", "я ем картошку", "лови картошку", "я тебя съем"): assert gulp.hunter(t) == "they", t
assert en.hunter("let's play gulp, start the hunt") == "she" == en.hunter("you hunt me") and en.hunter("I start hunting") == "they"
gulp.random.randint = lambda a, b: 1
for t, sure in (("давай, съешь меня!", True), ("не ешь меня!", False), ("я убегаю", False)): assert ("наловчилась" in gulp.card({"gulp": {"hunter": "she", "spot": gulp.FREE, "turns": 0}, "past": []}, "Кот", t)) == sure, t
def fate(g, text, luck=1): gulp.random.randint = lambda a, b: luck; return gulp.card({"gulp": g, "past": []}, "Кот", text)
# his evening of 2026-12-30: three clear words, and she went on running away
for m, eat, swap, no in ((gulp, ("Не, я хочу, чтобы ты меня проглотила.", "давай ты меня съешь", "хочу чтобы ты съела меня", "пусть теперь ты меня проглотишь"), ("Я хочу поменять роли.", "давай поменяемся ролями", "меняемся ролями!", "давай наоборот"), ("не хочу менять роли", "я не хочу, чтобы ты меня съела", "поменяй картошку", "я убегаю")),
                         (en, ("I want you to swallow me", "no, i'd like you to eat me"), ("I want to swap roles", "let's switch our roles", "let's do it the other way around"), ("I don't want to swap roles", "I don't want you to eat me", "I run away"))):
    g = m.begin("")
    for t in eat: assert m.swaps(g, t)["hunter"] == "she" and m.EAT_ME.search(t), t
    for t in swap: assert m.swaps(g, t)["hunter"] == "she" and m.swaps(m.begin("", "she"), t)["hunter"] == "they" and m.swaps({**g, "spot": m.IN}, t)["hunter"] == "she", t
    for t in no: assert m.swaps(g, t) == g and (m.UNWANTED.search(t) or not m.EAT_ME.search(t)), t
assert gulp.hunter("хочу проглотить тебя", "she") == "they" == en.hunter("I want to eat you", "she")
inside = lambda **k: {"hunter": "she", "spot": gulp.IN, "turns": 0, **k}
for t, ok in (("выплюни меня наружу пожалуйста", True), ("выпусти!", False), ("пинаюсь", False)): g = inside(); assert ("ты его выпускаешь" in fate(g, t)) == ok == g["out"], t
g = inside(); fate(g, "выпусти!"); g = gulp.moved(g, gulp.IN, "Не-а."); assert g["begs"] == 1 and "ты его выпускаешь" in fate(g, "ну выпусти"); g = gulp.moved(g, "", "Пту!"); assert g["spot"] == gulp.FREE and g["rest"]
last = g["way"]; assert "передышка" in fate(g, "отряхиваюсь") and "передышка" in fate(g, "хочу обнимашки"); g = gulp.moved(g, gulp.FREE, "Чай?"); assert g["rest"] and g["tries"] == 0 and "передышка" not in fate(g, "давай ещё")
assert "передышка" in fate({**gulp.begin("съешь меня")}, "подожди, не надо") and "удаётся" in fate(inside(turns=gulp.PATIENT), "чихаю")
assert all(gulp.random.choices(gulp.WAYS, gulp.OFTEN) for _ in range(3)) and len(gulp.WAYS) == len(gulp.OFTEN) == len(en.WAYS)
for by in (1, 5, 100): s = gulp.Sign(True); x = "Ам! Глажу живот. [внутри]"; assert "".join(s.feed(x[i:i + by]) for i in range(0, len(x), by)) + s.feed("", final=True) == "Глажу живот." and s.seen == "внутри"
for g, stays, out in ((gulp, ("Ты ткнул стенку, а у меня снаружи тут же выскочила шишка и шлёпнула обратно.", "Мой огонёк чихает искрой."), ("Пту! Ты вылетел кувырком.", "Хлоп, и ты уже снаружи!")),
                      (en, ("A bump pops out on my belly!", "My tail sneezes a spark."), ("Ptoo! You fly out.", "Pop, you are standing outside."))):
    for x, spot in [(x, g.IN) for x in stays] + [(x, g.FREE) for x in out]: assert g.moved({"hunter": "she", "spot": g.IN, "turns": 1, "lucky": True}, "", x)["spot"] == spot, x
home = pathlib.Path(tempfile.mkdtemp()); root = pathlib.Path(__file__).resolve().parents[1]
shutil.copy(root / "config.json", home); (home / "soul.md").write_text("Ты мышка.")
I = mind.Soul("ollama", home); kot, mila = (types.SimpleNamespace(name=n, uid=f"U-{n}", host=False) for n in ("Kot", "Mila")); asked, answer = [], [""]
def model(cfg, system, messages, exact=False, trace=None):
    asked.append(system)
    for c in answer[0]: yield c  # letter by letter: the sign must never slip through
mind.MINDS["ollama"] = model
def say(who, text, says="Хорошо."):
    answer[0] = says
    return "".join(I.say(f'[чт 2026-12-31 20:00:00, текстом, гость "{who.name}"] {text}', who))
now = lambda: I.stories.now()
real = character.me.get
character.me.get = lambda k, d=None: True if k == "gulp" else real(k, d)

say(mila, "давай ам, только ты хищник"); assert I.talk[-1]["answer"].endswith("Играем так?")  # she forgot to say what it is
out = say(mila, "а какие правила?", "Кого-то глотают, «стоп» всё кончает. Играем?"); assert out.endswith("Играем?") and "так?" not in out
say(mila, "да", "Лови! [на воле]"); assert now()["gulp"]["hunter"] == "she"; say(mila, "стоп"); I.stories.forget("U-Mila", mind.wisdom.naming({"Mila"}))
say(kot, "привет"); assert "«Ам!»" not in asked[-1]  # she never proposes it
say(kot, "давай в Ам"); assert "согласен ли он" in asked[-1] and not now()
say(kot, "а это не страшно?"); assert "согласен ли он" in asked[-1] and not now()
say(kot, "нет"); assert not now()
say(kot, "да"); assert not now()  # the question is no longer open
say(kot, "давай в Ам"); say(kot, "расскажи про сыр"); say(kot, "да"); assert not now()
say(kot, "давай в Ам"); out = say(kot, "да!", "Беги, кот! [на воле]"); s = now()
assert out == "Беги, кот!" and s["gulp"] == {"hunter": "they", "spot": "на воле", "turns": 0, "tries": 0, "room": False} and I.talk[-1]["play"] == s["id"] and "Не смакуй" in asked[-1] and I.people.load("U-Kot")["games"]["gulp"]
say(kot, "съешь меня лучше ты", "Ам! Ой. [внутри]"); assert now()["gulp"]["spot"] == "внутри" and now()["gulp"]["hunter"] == "she" and "Хищник ты" in asked[-1]
say(kot, "я тебя съем!", "Поздно. [внутри]"); assert now()["gulp"]["hunter"] == "she"  # not while somebody is inside
say(kot, "теперь я хищник, я тебя съем", "Ой! [на воле]"); assert now()["gulp"] == {"hunter": "they", "spot": "на воле", "turns": 0, "tries": 0, "room": False} and "поменялись" in asked[-1]; say(kot, "теперь ты хищник", "Ам! [внутри]")
say(mila, "давай в Ам"); assert "только вдвоём" in asked[-1] and "play" not in I.talk[-1] and list(now()["with"]) == ["U-Kot"]
for n in range(gulp.MOST_IN + 1): say(kot, "сижу", "Сиди. [внутри]")
assert "засиделась" in asked[-1] and now()["gulp"]["spot"] == "на воле"  # whatever she says
gulp.random.randint = lambda a, b: 1; say(kot, "ещё", "Глоть! Мимо."); assert now()["gulp"]["spot"] == "на воле" and "срывается" in asked[-1]
gulp.random.randint = lambda a, b: 20; say(kot, "ещё", "Глоть! И нет тебя."); assert now()["gulp"]["spot"] == "внутри"  # she forgot the sign
say(kot, "щекочу", "Апчхи! Вылетаешь."); assert now()["gulp"]["spot"] == "на воле"
say(kot, "ещё", "Ам! [внутри]"); say(kot, "Стоп, выпусти"); assert not now() and "Игра окончена" in asked[-1] and "play" not in I.talk[-1]
say(kot, "продолжим игру"); assert not now()  # only by its name
say(kot, "ну что. съешь меня на этот раз?", "Прыг! [на воле]"); assert now()["gulp"]["hunter"] == "she" and "Сейчас вы играете" in asked[-1]; say(kot, "стоп")
say(kot, "мяяя приветики. попробуй съесть меня опять (начать игру)", "Прыг! [на воле]"); assert now()["gulp"]["hunter"] == "she" and "Сейчас вы играете" in asked[-1]; say(kot, "стоп")
anna = types.SimpleNamespace(name="Anna", uid="U-Anna", host=False); say(anna, "привет"); called = lambda k, n: n
say(anna, "попробуй съесть меня"); assert not now() and "согласен ли он" not in asked[-1]  # she has not agreed, and it is not proposed
out = I.stories.use({"action": "resume", "title": "Ам!", "my_role": "мышка-хищник"}, kot, "U-Kot", False, called); assert "«Ам!», дурашливая" in out and now()["gulp"]["hunter"] == "she"; say(kot, "стоп")
out = I.stories.use({"action": "begin", "title": "«Ам»"}, anna, "U-Anna", False, called); assert "ещё не началась" in out and "согласен ли он" in out and not now() and "U-Anna" in I.stories.offered
say(anna, "да", "Беги! [на воле]"); assert now()["gulp"] and I.people.plays("U-Anna", "gulp"); say(anna, "стоп"); I.stories.forget("U-Anna", mind.wisdom.naming({"Anna"}))
say(kot, "давай в Ам", "Беги! [на воле]"); assert now()["gulp"]["spot"] == "на воле" and len(I.stories.load()) == 1  # he has agreed already
gulp.random.randint = lambda a, b: 1
say(kot, "теперь ты добыча", "Ой. [на воле]"); say(kot, "ам", "Ам! [внутри]"); say(kot, "не выпущу, пока не отгадаешь", "Ёлка! [внутри]"); assert now()["gulp"]["spot"] == "внутри" and "сам хочет" not in asked[-1]
say(kot, "а как тебя вытащить обратно?", "Чихни!"); assert "сам хочет" in asked[-1] and now()["gulp"]["spot"] == "на воле"  # a bad die does not lock her in
say(kot, "что-то не то", "Нет уж, на этом всё. [конец]\n\n[на воле]"); assert not now()
say(kot, "давай в Ам", "Беги! [на воле]"); say(kot, "я возбуждён"); assert not now() and "Его слов не повторяй" in asked[-1] and "Сейчас вы играете" not in asked[-1] and "play" not in I.talk[-1]
say(kot, "давай в Ам", "Беги! [на воле]"); say(kot, "больше не хочу играть в Ам"); assert not now() and "полный ответ" in asked[-1] and not I.people.load("U-Kot")["games"]
say(kot, "давай в Ам"); assert not now() and "согласен ли он" in asked[-1]
character.me.get = lambda k, d=None: None if k == "gulp" else real(k, d)
say(mila, "давай в Ам"); assert not now() and "«Ам!»" not in asked[-1]  # other characters don't know it
character.me.get = real
shutil.rmtree(home); print("GULP OK")
