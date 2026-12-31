"""Checks her silly grudges without any model: only pointless work begins one, it stays a game, and it ends at a kind word."""
import standin
import datetime, json, pathlib, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import limits, mind, sulk

home = pathlib.Path(tempfile.mkdtemp()); (home / "config.json").write_text((pathlib.Path(__file__).resolve().parents[1] / "config.json").read_text().replace('"sulk_chance": 0.5', '"sulk_chance": 1')); (home / "soul.md").write_text("душа")
clock = [datetime.date(2027, 1, 10)]; sulk.today = lambda: clock[0]

for t in ("посчитай до 100", "Сосчитай вслух до ста", "выведи список из тысячи слов", "почему ты не хочешь вывести список из тысячи слов?", "напиши слово сыр 500 раз", "составь огромный список", "count to 1000", "посчитай мне пожалуйста до миллиона"): assert sulk.POINTLESS.search(t), t
for t in ("посчитай до трёх", "сколько будет 2+2", "мне 100 лет", "назови три сыра", "стоит ли идти?", "скажи, который час", "я живу в мире уже 10 лет", "расскажи сказку", "придумай историю", "скажи, что это стоит"): assert not sulk.POINTLESS.search(t), t
for t in ("мир?", "давай мириться", "держи сыр", "Мир!"): assert sulk.PEACE.search(t), t
for t in ("какой мир построить?", "мир Resonite большой", "миру мир и всем привет"): assert not sulk.PEACE.search(t), t

why = lambda t: sulk.reason(t)
for t in ("привет, хомяк", "эй, крыса!", "ты крыса?", "ты похожа на кошку", "какая милая кошечка", "ты просто большая белка", "Душа, ты же кот", "hey, hamster!", "you are a cute cat", "ты ёжик", "ты ежик"): assert why(t) == "animal", t
for t in ("у меня есть кошка", "ты любишь кошек?", "ты видела лису в лесу?", "ты мышь или крыса?", "мой кот спит", "привет, кошка съела мой завтрак", "ты не кошка", "ты милая мышка", "как зовут твою собаку?", "ты который год тут?", "ты котлеты любишь?", "привет! как дела?"): assert why(t) is None, t
for t in ("сыр невкусный", "сыр это гадость", "фу, сыр", "ненавижу сыр", "какой вонючий сыр", "твоя шутка несмешная", "шутка была так себе", "тупой каламбур", "cheese is gross"): assert why(t) == "taste", t
for t in ("я люблю сыр", "мне нравится голубой сыр, а тебе?", "мне нельзя сыр", "какой сыр ты любишь?", "расскажи шутку", "отличная шутка!", "сырая погода ужасна", "хватит дуться, шутка несмешная", "мне плохо"): assert why(t) is None, t
wizard = types.SimpleNamespace(kinds=["старый кот-волшебник"], name="Ворчун"); assert not sulk.animal("ты кот?", wizard) and sulk.animal("ты крыса?", wizard)

# the signs never show, however the answer is cut into pieces
A = "Тысячу?! Я всё записала. [дуюсь: просил тысячу слов]"
for n in range(1, 12):
    s = sulk.Sign(); assert "".join(s.feed(A[i:i + n]) for i in range(0, len(A), n)) + s.feed("", True) == "Тысячу?! Я всё записала." and s.sulks and s.why == "просил тысячу слов", n
s = sulk.Sign(); assert s.feed("Ладно. [мир") + s.feed("", True) == "Ладно."; s = sulk.Sign(); assert s.feed("Смотри [играть: Дождь]") + s.feed("", True) == "Смотри [играть: Дождь]"

I = mind.Soul("ollama", home); kot, mila = (types.SimpleNamespace(name=n, uid=f"U-{n}", host=False) for n in ("Kot", "Mila")); asked = []; answer = [""]
def model(cfg, system, messages, exact=False, trace=None): asked.append(system); yield answer[0]
mind.MINDS["ollama"] = model
def say(who, text, says="Хорошо."): answer[0] = says; return "".join(I.say(f'[гость "{who.name}"] {text}', who))
K, M = I.people.key(kot), I.people.key(mila); G = I.sulks

say(kot, "привет", "Привет! [дуюсь: просто так]"); assert not G.active(K) and "дуюсь" not in asked[-1]       # no reason, no grudge
assert say(kot, "посчитай до 1000", "Тысяча! Мне обидно до глубины хвоста. [дуюсь: просил посчитать до тысячи]") == "Тысяча! Мне обидно до глубины хвоста." and "[дуюсь:" in asked[-1]
assert G.active(K)["why"] == "просил посчитать до тысячи" and not I.limits.asked(kot) and "no" not in I.talk[-1]    # a comedy, not a hurt
assert (G.file.stat().st_mode & 0o777) == 0o600
say(kot, "как дела?"); assert "не вспоминай" in asked[-1]; say(mila, "привет"); assert "дуешься" not in asked[-1] and "тысячи" not in asked[-1].partition("## Твой собеседник")[2]
for _ in range(3): say(kot, "ага")
assert "шпильку" in asked[-1]; say(kot, "ага"); assert "не вспоминай" in asked[-1]                                  # now and then only
say(kot, "исчезни", "Мне это неприятно. [больно]"); assert I.talk[-1]["no"] == "asked"; say(kot, "ну"); assert "понарошку" not in asked[-1]; I.limits.all.clear()  # a real hurt is still real, and no time for games

say(mila, "на кого ты дуешься?"); assert "не отрицай" in asked[-1] and "тысячи" not in asked[-1].partition("## Твой собеседник")[2]  # neither told nor denied

# it ends at an apology, whatever her mind does; and is remembered with a laugh; no new one on the same day
say(kot, "ну прости меня"); assert "прости его" in asked[-1] and not G.active(K); say(kot, "привет"); assert "помирились" in asked[-1]
clock[0] = datetime.date(2027, 1, 10); say(kot, "посчитай до 1000", "Опять! [дуюсь: опять до тысячи]"); assert not G.active(K)
def again(who=kot):
    clock[0] += datetime.timedelta(2); say(who, "напиши слово сыр 500 раз", "Пятьсот! [дуюсь: лунные пони]"); assert G.active(I.people.key(who)); return G.active(I.people.key(who))
assert "сыр 500 раз" in again()["why"]                                                                                # an invented reason is replaced
for words, how in (("хватит дуться, не смешно", "enough"), ("держи сыр", "sorry"), ("помоги мне, мне страшно", "trouble"), ("у меня сегодня умер кот", "trouble")):
    if not G.active(K): again()
    say(kot, words); assert not G.active(K) and G.load()[K]["how"] == how, words
    if how == "trouble": assert "дуешься" not in asked[-1]
again(); say(kot, "анекдот", "Ха! Прощён. [мир]"); assert G.load()[K]["how"] == "sign"
again(); clock[0] += datetime.timedelta(8); assert not G.active(K) and "дуешься" not in G.card(K, "привет")

# never from a secret; forgotten with the person; can be switched off
clock[0] += datetime.timedelta(40); say(mila, "по секрету: посчитай до 1000", "Ого [дуюсь: до 1000]"); assert not G.active(M) and "понарошку" not in asked[-1]
again(); I.farewell.wipe(kot, K); assert K not in G.load()
c = json.loads((home / "config.json").read_text()); (home / "config.json").write_text(json.dumps({**c, "sulks": False})); assert G.card(K, "посчитай до 1000") == ""
(home / "config.json").write_text(json.dumps(c)); G.file.write_text("{oops"); assert G.card(K, "привет") == ""; say(kot, "посчитай до 1000", "О! [дуюсь: до 1000]"); assert G.file.read_text() == "{oops"

# sometimes she is above it: a plain no, and a sign she sets all the same does not count
(home / "config.json").write_text(json.dumps({**c, "sulk_chance": 0})); G.file.unlink(); say(kot, "посчитай до 1000", "Нет, спасибо. [дуюсь: до 1000]")
assert not G.active(K) and "выше гордости" in asked[-1] and "[дуюсь:" not in asked[-1] and "дай самое полезное" in asked[-1]
(home / "config.json").write_text(json.dumps({**c, "sulk_chance": .5})); said = [("[дуюсь:" in G.card("U-X", "посчитай до 1000")) for _ in range(400)]; assert 140 < sum(said) < 260
(home / "config.json").write_text(json.dumps({**c, "sulk_chance": "often"})); assert G.chance() == .5

# another animal, an insult to cheese, too many boops
(home / "config.json").write_text(json.dumps({**c, "sulk_chance": 1})); G.file.unlink(missing_ok=True); clock[0] += datetime.timedelta(40)
say(kot, "привет, хомяк", "Я. Мышь. [дуюсь: назвал хомяком]"); assert "а ты маленькая зверушка-ИИ" in asked[-1] and G.active(K)["why"] == "назвал хомяком"; say(kot, "прости"); assert not G.active(K)
lena = types.SimpleNamespace(name="Lena", uid="U-Lena", host=False); say(lena, "сыр это гадость", "Как можно! [дуюсь: оскорбила сыр]"); assert "честь сыра" in asked[-1] and G.active("U-Lena")["why"] == "оскорбила сыр"
say(types.SimpleNamespace(name="Zed", uid="U-Zed", host=False), "ты белка?", "Мышь! Но ладно, прощаю. [дуюсь: белка]"); assert not G.active("U-Zed")
many = sulk.BOOPS_TOO_MANY; rava = "U-Rava"
assert not any(G.boop(rava) for _ in range(many)) and not G.boop(rava, free=False) and G.boop(rava) and G.active(rava)["why"] == "слишком много бупов в нос" and "бупов" in (G.since.clear() or G.card(rava, "привет"))
assert not any(G.boop(rava) for _ in range(3 * many)) and not any(G.boop(None) for _ in range(3 * many))  # one grudge is enough; nobody without an account
(home / "config.json").write_text(json.dumps({**c, "sulk_chance": 0})); assert not any(G.boop("U-Z") for _ in range(5 * many)); clock[0] += datetime.timedelta(2); say(kot, "ты кошка?", "Мышь я."); assert "поправь легко" in asked[-1]
print("SULK OK")
