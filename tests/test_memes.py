"""Her memes: what is learned from a talk, when one comes to mind, how a picture is known again, and that she jokes seldom. No model needed."""
import standin
import datetime, json, pathlib, shutil, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character, features, forget, live, memes, mind, papers, tongue, wakes

home = pathlib.Path(tempfile.mkdtemp())
for f in ("soul.md", "config.json"): shutil.copy(character.source(f), home)
kot, mila, out, asked = live.Who("Kotofey", "U-Kot"), live.Who("Mila", "U-Mila"), [""], []
def ollama(cfg, system, messages, exact=False, trace=None):
    words = "коллекцию мемов" in system; asked.append((words, system, messages[-1]["content"], messages[-1].get("images"))); yield out[0] if words else reply[0]
reply = ["Забавно!"]
mind.MINDS["ollama"] = ollama; I = mind.Soul("ollama", home); M = I.memes
say = lambda who, t, **k: "".join(I.say(f"[x, текстом, гость \"{who.name}\"] {t}", who, **k))
def learn(answer): out[0] = answer; return I.learn_memes()
def form(**k): return "\n".join(f"{v}: {k.get(n, 'нет')}" for n, v in memes.FIELDS.items())

# words that are and are not about memes
for t in ("это мем", "смотри, какой мемчик", "мемы"): assert memes.MEME.search(t), t
for t in ("мемориал", "мемуары", "мембрана"): assert not memes.MEME.search(t) and "memes" not in wakes.called(t), t
for t in ("какие мемы ты знаешь?", "расскажи мем", "любимый мем есть?"): assert memes.ALL.search(t), t
assert not memes.ALL.search("смотри, это мем про кота")
for t in ("ахахаха", "хаха", "лол", "смешно", "😂", "xD", ")))", "ору"): assert memes.LAUGH.search(t), t
for t in ("хорошо", "нет", "а она пришла", "плохо", "город"): assert not memes.LAUGH.search(t), t

# a talk without memes does not even reach her mind
say(kot, "привет, как дела?"); n = len(asked); assert learn("x") == {} and len(asked) == n
# a line: she guesses, the person agrees
say(kot, "есть такой мем: у нас нет времени на объяснения, полезай в машину"); assert "Тебе показывают мем" in asked[-1][1]
say(kot, "ага, всё верно, говорят когда всё срочно и странно")
d = learn(form(meme="Нет времени объяснять", words="У нас нет времени на объяснения, полезай в машину", means="торопят человека в безумное приключение", fits="когда зовут куда-то внезапно", confirmed="да", taste="Мне смешно, я бы полезла", **{"from": "комикс Степана Выдумкина"}, who="1"))
assert d == {"Нет времени объяснять": "торопят человека в безумное приключение"}; x = M.load()[0]
assert x["by"] == {"key": "U-Kot", "name": "Kotofey"} and x["confirmed"] and x["sees"] == x["from"] == "" and M.file.stat().st_mode & 0o77 == 0 and "Kotofey" not in asked[-1][2] and learn("x") == {}

# caught in talk, in nearly the same words, and not in others
card = lambda t, **k: M.card(t, called=lambda key, name: name, **k)
for t in ("у нас нет времени на объяснения, полезай в машину!", "Нет времени на объяснения, полезай в машину"): assert "Это мем" in card(t) and "Kotofey" in card(t), t
for t in ("у нас нет времени", "полезай в машину", "объяснения были длинные, машина сломалась", "доброе утро"): assert card(t) == "", t
assert "только что шла речь" in card("и что?", lately=["нет времени на объяснения, полезай в машину"])
assert "Мемов, которые ты знаешь: 1" in card("какие мемы ты знаешь?") and "Мемов" not in card("смотри, новый мем") and "Тебе показывают" in card("Знаешь мем «превед медвед»? Это старый")
occurs = lambda a, b: memes.occurs(memes.lines(a)[0], [memes.plain(w) for w in memes.tokens(b)])
assert occurs("Это норма", "ну, это норма!") and not occurs("Это норма", "это нормально") and not occurs("Да", "да") and occurs("Нельзя просто так взять и …", "нельзя просто так взять и построить мост")

# what nobody said stays out, and so do private talk and signs
say(mila, "ещё один мем расскажу потом"); assert learn(form(meme="Выдумка", words="чего никто не говорил никогда", means="это выдумано", who="1")) == {}
say(mila, "по секрету: мем про пароль такой: пароль это рыба меч"); n = len(asked); assert learn(form(meme="Рыба", words="пароль это рыба меч", means="пароль", who="1")) == {} and len(asked) == n
say(mila, "это не секрет")

# a picture: her guess first, and the word of a person counts more
A = f"{int('10' * 128, 2):064x}"; flip = lambda p, bits: f"{int(p, 16) ^ sum(1 << b for b in bits):064x}"
(home / "album").mkdir(exist_ok=True)
def shown(who, t, file, print_, secret=False):
    (home / "album" / file).write_bytes(b"jpg"); s = {"file": str(home / "album" / file), "others": [], "me": None, "shower": None, "selfie": False, "people": [], "given": "", "print": print_}
    a = say(who, t, picture="anBn", shot=s); I.album.add(s, who, I.people.key(who), "Мир", t, a, secret); I.talk[-1].update(file=file, print=print_)
shown(mila, "это мем", "a.jpg", A); assert "Тебе показывают мем" in asked[-1][1]
assert learn(form(meme="Мудрый кот", words="Я знаю, что ничего не знаю", sees="Рыжий кот в очках читает газету", means="кот притворяется умным", fits="когда умничают", confirmed="нет", taste="Кот милый", who="1")) and asked[-1][3]
x = M.load()[-1]; assert x["files"] == ["a.jpg"] and x["prints"] == [A] and not x["confirmed"] and "только твоя догадка" in card("я знаю, что ничего не знаю")
say(mila, "не совсем: он насмехается над теми, кто читает только заголовки")
assert "1. «Мудрый кот»" not in asked[-1][2] and learn(form(meme="Мудрый кот", words="Я знаю, что ничего не знаю", means="смеются над теми, кто читает только заголовки", confirmed="да", known="1", who="1"))
x = M.load()[-1]; assert len(M.load()) == 2 and x["confirmed"] and "заголовки" in x["means"] and x["sees"] and x["files"] == ["a.jpg"] and "1. «Мудрый кот»" in asked[-1][2]
# known again: a worse copy, and the same picture with other words above and below; a strange one is not
assert "Этот мем ты знаешь" in card("смотри", print_=flip(A, range(0, 24)), shot=True) and "Знакомый мем" in card("смотри", print_=flip(A, [*range(0, 60), *range(200, 250)]), shot=True)
assert card("смотри", print_=flip(A, range(0, 256, 2)), shot=True) == "" and card("смотри", print_="0" * 64, shot=True) == "" and "Картинки из мемов" in card("вот мем", print_="0" * 64, shot=True)
assert "на картинке" not in card("я знаю, что ничего не знаю", own=False) and card("я знаю, что ничего не знаю", closed=["a.jpg"]) == ""
assert "[показать: №7]" in card("я знаю, что ничего не знаю", numbers={"a.jpg": 7})

# everyday words under a picture are no quote, and the same picture with other words adds none
shown(mila, "и ещё мем", "c.jpg", f"{int('0011' * 64, 2):064x}"); learn(form(meme="Пёс в огне", words="Всё в порядке", sees="Пёс в горящем доме", means="притворяются спокойными, когда всё рушится", who="1"))
assert card("у меня всё в порядке") == "" and "Это мем" in card("помнишь мем, где всё в порядке?") and M.load()[-1]["meme"] == "Пёс в огне"
shown(mila, "опять он, мем", "d.jpg", f"{int('0011' * 64, 2):064x}"); learn(form(meme="Пёс в огне", words="Дедлайн уже завтра", means="притворяются спокойными, когда всё рушится", known="1", who="1"))
x = M.load()[-1]; assert x["words"] == "Всё в порядке" and x["files"] == ["c.jpg", "d.jpg"] and not x["last"]
M.offered = (); assert not M.spoke("Всё в порядке, спасибо", "как ты?"); M.offered = ["Пёс в огне"]; assert M.spoke("Всё в порядке!", "сервер упал") == ["Пёс в огне"]; M.told, M.offered = None, (); M.save(M.load()[:-1])

# several pictures in a row: each card belongs to its own
keep, n = M.load(), len(asked); B, C = f"{int('01' * 128, 2):064x}", f"{int('0110' * 64, 2):064x}"
shown(kot, "вот мем", "e.jpg", B); say(kot, "да, верно"); shown(kot, "и ещё один", "f.jpg", C)
old, turns = ollama, iter((form(meme="Первый", words="раз", sees="кот", means="шутка про кота", confirmed="да", who="1"), form(meme="Второй", words="два", sees="пёс", means="шутка про пса", who="1")))
def two(cfg, system, messages, exact=False, trace=None): asked.append((True, system, messages[-1]["content"], messages[-1].get("images"))); yield next(turns)
mind.MINDS["ollama"] = two; assert set(I.learn_memes()) == {"Первый", "Второй"}; mind.MINDS["ollama"] = old
x = {x["meme"]: (x["files"], x["prints"], x["confirmed"]) for x in M.load()}; assert x["Первый"] == (["e.jpg"], [B], True) and x["Второй"] == (["f.jpg"], [C], False), x
assert I.learn_memes() == {}; M.save(keep)

# her own jokes: seldom, only what is confirmed, and one that falls flat rests
offers = lambda: "которые к слову" in card("я опять опаздываю", offer=True)
assert offers() and not "которые к слову" in card("я опять опаздываю")
reply[0] = "Нет времени на объяснения, полезай в машину!"; say(kot, "куда поедем сегодня?")
x = M.load()[0]; assert x["last"] and x["rests"] > f"{datetime.datetime.now() + datetime.timedelta(days=6):%Y-%m-%d}" and not offers()
reply[0] = "Да!"; say(kot, "ахахаха"); x = M.load()[0]; assert x["laughs"] == 1 and x["rests"] < f"{datetime.datetime.now() + datetime.timedelta(days=2):%Y-%m-%d}"
say(kot, "хаха ещё раз"); assert M.load()[0]["laughs"] == 1
later = datetime.datetime.now() + datetime.timedelta(hours=1); names = [x["meme"] for x in M.ready(M.load(), later)]; assert names == ["Мудрый кот"], names
assert [x["meme"] for x in M.ready(M.load(), later + datetime.timedelta(days=2))] == ["Мудрый кот", "Нет времени объяснять"]
reply[0] = "Это мем «нет времени на объяснения, полезай в машину»"; before = M.file.read_text(); say(kot, "а помнишь мем про машину?"); assert M.file.read_text() == before  # speaking about one is no joke

# reading and mending them without JSON, forgetting a person, forgetting a talk, a mistake by hand
assert papers.head(M.load()[0]).startswith("Нет времени объяснять: ") and all(papers.name(k) != k for k in M.load()[0])
assert "memes" in features.ALL and features.state({"features": {"memes": "auto"}}, "memes") == "auto" and "memes" in wakes.called("вот мем")
forget.Forget(I).wipe(kot, "U-Kot"); assert "Kotofey" not in M.file.read_text() and len(M.load()) == 2
I.forget(); assert M.load() == []
M.file.write_text("[{"); assert M.load() == [] and card("какие мемы ты знаешь?") and (M.save([]) or M.file.read_text() == "[{")

# the English one: the same, in English, and no Russian word on the way
tongue.family("en").character.choose("soul_en"); E = tongue.family("en").memes; h2 = pathlib.Path(tempfile.mkdtemp()); m = E.Memes(h2)
a = "Meme: Distracted boyfriend\nWords: none\nLooks: A man turns to look at another woman\nOrigin: a stock photo\nJoke: somebody is tempted by a new thing\nUsed: when somebody drops an old hobby\nAgreed: yes\nOpinion: It made me giggle\nKnown: none\nSpeaker: 1"
assert m.learn(lambda s, t: seen.append(s + t) or a, [{"who": ("U-A", "Ann"), "message": "[x] this is a meme", "answer": "Ha!", "file": "b.jpg", "print": A}], ["Ann"]) if (seen := []) is not None else 0
c = lambda t, **k: m.card(t, **k); all_ = c("what memes do you know?", numbers={"b.jpg": 3}) + c("look", print_=A, shot=True) + c("this is a meme", shot=True) + c("hi", offer=True)
assert "tempted" in all_ and "Say that you recognise it" in all_ and "may fit" in all_ and not tongue.RUSSIAN.search(all_.replace("[показать", "") + seen[0]) and m.load()[0]["confirmed"], all_
shutil.rmtree(home); shutil.rmtree(h2); print("MEMES OK")
