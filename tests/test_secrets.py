"""Checks without any model that nothing told in confidence reaches others, the diary or (if so set) the log."""
import standin
import json, pathlib, shutil, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character
import mind, people
from test_people import Who

sent = []
def fake(cfg, system, messages, exact=False, trace=None):
    sent.append(system + json.dumps(messages, ensure_ascii=False))
    yield answer

mind.MINDS["ollama"] = fake
home = pathlib.Path(tempfile.mkdtemp())
for f in ("soul.md", "config.json"):
    shutil.copy(character.source(f), home)
(home / "config.json").write_text(json.dumps({**json.loads((home / "config.json").read_text()), "log_messages": True, "log_secrets": True, "host_name": "ValkaTR"}))
i = mind.Soul("ollama", home); i.cfg["log_secrets"] = False
R, K = Who("Rava", "U-R"), Who("Kotofey", "U-K")
def say(who, text, reply, alone=False):
    global answer
    answer = reply; "".join(i.say(f"[x] {text}", who, alone)); return sent[-1]
def learn(reply):
    global answer
    answer = reply
    while i.people.pending: i.learn()

say(R, "по секрету: боюсь высоты", "Никому не скажу про высоту", True); learn("+ Боится высоты")
say(R, "это не секрет, а люблю я чай", "Чай!", True); learn("+ Любит чай")
i.write_diary()
assert "высот" in say(R, "что ты обо мне знаешь?", "Ты боишься высоты и любишь чай", True)  # alone she tells it all
say(R, "и погода хорошая", "Да, дождь", True)
assert "высот" not in say(K, "Привет! Что знаешь про Rava?", "Не скажу")
assert "высот" not in say(R, "а я?", "Потом")[:sent[-1].index('[{"role"')]  # others are near: not in the card
for who in ("U-R", "U-K"): i.people.pending.pop((who, False), None)
learn("встреча: Про высоту"); assert i.people.load("U-R")["meetings"] == []
answer = "запись"; i.write_diary(); assert "высот" not in sent[-1]
assert "высот" not in "".join(f.read_text() for f in (home / "logs").iterdir()).lower()
print("SECRETS OK")

# ordinary talk stays open although a secret picture comes to her mind: the evening with the hangar
import album
(home / "album").mkdir()
def picture(name, message, view, secret):
    (home / "album" / name).write_bytes(b"jpeg")
    i.album.add({"file": name, "others": [], "me": False, "shower": False, "selfie": False}, H, "host", "Мир", message, "Ого", secret); i.album.change({name: {"view": view, "liked": "Красиво."}})
H = Who("ValkaTR", None, True); i = mind.Soul("ollama", home)
picture("a.jpg", "это наша ёлка", "Ночная сцена: ёлка в снегу, звёзды, свет фонаря, серая постройка с окнами в центре.", False)
picture("b.jpg", "наш ангар", "Ночная снежная сцена, в центре большой тёмно-зелёный ангар с изогнутой крышей, слева постройка с окнами.", True)
picture("c.jpg", "что внутри", "Ангар с зелёным каркасом, пол бетонный; в центре летающий диск (НЛО), свет приглушённый, лампы, снег.", True)
def private(text, reply="Как красиво!", talk=()):
    i.talk = list(talk); say(H, text, reply, True); return bool(i.talk[-1]["private"])
real, i.album.recall = i.album.recall, lambda *a: ("", [], [e["view"] for e in i.album.entries() if e["secret"]])  # the worst case: both always come to her mind
for t, r in (("это наш фонтан. но он замерз, потому что зима", "Фонтан стоит тёмный, вокруг лёд под звёздами."), ("теперь я думаю дать тебе слух. люди говорят, а ты читаешь", "Слух! Услышу капли по крыше."),
             ("снег идёт весь вечер", "Белый и тихий, под фонарём."), ("как дела?", "Хорошо!")):
    assert not private(t, r), t
for t, r in (("пойдём к ангару?", "Пойдём."), ("куда пойдём?", "Может, в ангар?"), ("нло взлетит?", "Кто знает."), ("диск починили", "Ура!"), ("помнишь, что я показывал?", "Помню, большую машину."),
             ("покажи альбом", "Вот."), ("что там внутри?", "Тайна."), ("это между нами", "Да."), ("бетон холодный", "Ага.")):
    assert private(t, r), t
private("он летает?", "Диск? Пока нет."); assert i.talk[-1]["touched"]; before = i.talk[:]
assert private("а какого он цвета?", "Серый.", before) and not i.talk[-1]["touched"]  # the next exchange may still be about it, the one after that not
assert not private("пойду пить чай", "Приятного!", i.talk[:])
i.album.recall = real
# a secret in words: every word of it counts, also one she knows from her diary
i.diary.write_text("Мы видели высокую гору, высота огромная."); i.talk = []
i.people.save("host", {**i.people.load("host"), "facts": [{"text": "Боится высоты", "secret": True, "since": "2026-01-01"}]})
assert private("полезли на высоту?", "Полезли!") and not private("чай остыл", "Подогрей.") and private("что ты обо мне знаешь?", "Разное.")
answer = "запись"; i.talk = []; private("чай остыл", "Подогрей."); i.write_diary(); assert "чай остыл" in sent[-1] and "высоты" not in sent[-1]
print("SECRETS IN VIEW OK")

# everyday words do not make ordinary talk a secret: the evening with the radio
import tongue
for lang, m_, p_, fact, note, fine, deep, about in (
    ("ru", mind, people, "Любит, когда его кусают вампиры; также нравится оборотень (секрет)", "Ему нравится, когда его кусает вампир. Если он говорит об этом, так тепло.",
     (("это музыка из интернет радио SomaFM. мне нравится", "Она как тёплый плед. Мне тоже нравится, когда так тихо."), ("привет. как ты?", "Если честно, хорошо!"), ("я люблю чай", "И я люблю.")),
     (("вампир придёт?", "Кто знает."), ("привет", "Привет, друг вампиров!"), ("мне нравятся оборотни", "Ух.")), "что ты обо мне знаешь?"),
    ("en", tongue.family("en").mind, tongue.family("en").people, "Likes it when vampires bite him; also likes the werewolf (secret)", "He likes it when a vampire bites him. When he talks about it, it feels warm.",
     (("this is music from the internet radio SomaFM. I like it", "It is like a warm blanket. I like it too when it is so quiet."), ("hi. how are you?", "Fine, really!"), ("I love tea", "I love it too.")),
     (("will the vampire come?", "Who knows."), ("hello", "Hello, friend of vampires!"), ("I like werewolves", "Oh.")), "what do you know about me?")):
    m_.MINDS["ollama"] = fake; h = pathlib.Path(tempfile.mkdtemp())
    for f in ("soul.md", "config.json"): shutil.copy(character.source(f) if lang == "ru" else character.ALL / "soul_en" / f, h)
    i = m_.Soul("ollama", h); H = Who("ValkaTR", None, True)
    def told(text, reply, talk=()):
        global answer
        i.talk = list(talk); answer = reply; "".join(i.say(f"[x] {text}", H, True)); return bool(i.talk[-1]["private"])
    i.people.save("host", {**i.people.load("host"), "facts": [{"text": fact, "secret": True, "since": "2026-01-01"}], "confided": [{"date": "2026-01-01 10:00", "text": note}]})
    for x in fine: assert not told(*x), x
    for x in deep: assert told(*x), x
    assert told(*fine[0], i.talk[:]) and not told(*fine[2], i.talk[:])  # what follows a secret may still be about it, the next one not
    # "it is not a secret" opens what she only took for one, in the talk and in the notes
    no = {"ru": "это не секрет", "en": "it's not a secret"}[lang]
    i.people.pending.clear(); told(*deep[0]); told(no, "Ok.", i.talk[:])
    assert [t["private"] for t in i.talk] == [False, False] and [k[1] for k in i.people.pending] == [False] and len(i.people.pending["host", False][1]) == 2, i.talk
    told(*deep[0]); told(no + "?", "Hm.", i.talk[:]); assert i.talk[0]["private"]  # only a question
    told(about, "...", ()); told(no, "Ok.", i.talk[:]); assert i.talk[0]["private"]  # her list of all she knows stays closed
    told({"ru": "по секрету: я боюсь пауков", "en": "it's a secret: I am afraid of spiders"}[lang], "Ok."); told(no, "Ok.", i.talk[:]); assert i.talk[0]["private"]  # really confided
    # a secret of everyday words only is still one
    i.people.save("host", {**i.people.load("host"), "facts": [{"text": {"ru": "Любит друга", "en": "Loves a friend"}[lang], "secret": True, "since": "2026-01-01"}], "confided": []})
    assert told({"ru": "я его люблю", "en": "I love him"}[lang], "Oh.") and not told({"ru": "чай остыл", "en": "the tea is cold"}[lang], "Oh.")
print("EVERYDAY WORDS OK")

# a story with a secret place in it confides nothing
for t in ("он работал на секретном объекте", "секретная база в пустыне", "секретарь ушёл", "a secret base", "рассекретили архив"): assert not people.SECRET.search(t), t
for t in ("скажу по секрету", "это секрет", "в нём хранится секрет", "это очень секретно", "секретная информация", "it's a secret", "между нами"): assert people.SECRET.search(t), t

# the secret diary: written for each person apart, read only by them and only alone
home2 = pathlib.Path(tempfile.mkdtemp())
for f in ("soul.md", "config.json"): shutil.copy(character.source(f), home2)
(home2 / "config.json").write_text(json.dumps({**json.loads((home2 / "config.json").read_text()), "log_messages": True, "log_secrets": True, "host_name": "ValkaTR"}))
i = mind.Soul("ollama", home2); i.cfg["log_secrets"] = False
say(R, "привет, как дела", "Хорошо!", True); say(R, "солнце светит", "Ага", True); say(R, "по секрету: под маяком зарыт сундук", "Молчу!", True); say(R, "только не записывай: код 1234", "Не буду", True)
say(K, "привет", "Привет!"); say(K, "по секрету: я боюсь пауков", "Ох!", True)
n = len(sent); answer = "Под маяком лежит сундук с картой."; i.write_diary()
mine, other, open_ = sent[n:]; assert "сундук" in mine and "паук" not in mine and "1234" not in mine and "паук" in other and "сундук" not in other and "сундук" not in open_ + i.diary.read_text().replace(answer, "") and "как дела" in open_ and "тайный" in mine and "тайный" not in open_
i.diary.write_text("Мы болтали."); assert len(i.people.confided(R)) == 1 == len(i.people.confided(K))
i.people.save("U-K", {**i.people.load("U-K"), "confided": []})
card = lambda s: s[:s.rindex('[{"role"')]
assert "сундук с картой" in card(say(R, "привет", "Привет!", True)) and not i.talk[-1]["private"]  # in view, but not touched
assert "сундук с картой" not in card(say(R, "привет", "Привет!")) and "сундук" not in say(K, "что скрывает Rava?", "Не знаю", True)
say(R, "копаем под маяком?", "Копаем!", True); assert i.talk[-1]["private"]
say(R, "что ты обо мне знаешь?", "Многое", True); assert i.talk[-1]["private"]
i.people.save("U-R", {**i.people.load("U-R"), "limits": [{"text": "Ничего о нём не запоминать", "secret": False, "since": "2026-01-01"}]}); i.people.confide("U-R", "ещё"); assert len(i.people.confided(R)) == 1
logged = [json.loads(l) for f in (home2 / "logs").iterdir() for l in f.read_text().splitlines()]
assert [d["kind"] for d in logged if "сундук" in json.dumps(d, ensure_ascii=False)] == ["diary"], logged  # only the stand-in mind, which writes the same into both diaries
i.use("claude"); mind.MINDS["claude"] = fake; assert "сундук с картой" not in say(R, "привет", "Привет!", True)
print("SECRET DIARY OK")

# guessing and asking
import looks
home3 = pathlib.Path(tempfile.mkdtemp())
for f in ("soul.md", "config.json"): shutil.copy(character.source(f), home3)
i = mind.Soul("ollama", home3)
def setting(m): (home3 / "config.json").write_text(json.dumps({**i.cfg, "secret_question_minutes": m}))
def weigh(reply):
    global answer
    answer = reply; return i.weigh()
def noted(): return {s: [m.partition("] ")[2] for m, _ in v[1]] for (k, s), v in i.people.pending.items() if k == "U-R"}
setting(60); n = len(sent)
say(R, "привет", "Привет!", True); say(R, "мне нравится твой хвост", "Спасибо!", True); say(R, "я боюсь идти к врачу", "Обниму.", True); say(R, "думаю уволиться с работы", "Ого.", True); say(R, "у всех на виду говорю", "Слышу.")
assert set(weigh("1: обычное\n2: личное\n3: неясно").values()) == {"личное", "неясно"} and "на виду" not in sent[-1] and "привет" not in sent[-1]
assert [t["private"] for t in i.talk] == [False, False, True, True, False] and noted() == {False: ["привет", "мне нравится твой хвост", "у всех на виду говорю"], True: ["я боюсь идти к врачу"]}  # the unclear one waits
n = len(sent); assert weigh("1: личное") == {} and len(sent) == n  # each only once
assert "Ты не поняла" not in say(R, "как погода?", "Снег.") and "Ты не поняла" not in say(K, "привет", "Привет!", True)
assert "Ты не поняла" in say(R, "как погода сегодня?", "Снег идёт.", True) and i.doubts  # she did not ask after all
assert "Ты не поняла" in say(R, "ясно, понятно, хорошо", "Угу. А про работу это секрет?", True)
assert i.talk[-1]["private"]  # her question itself names it
c = say(R, "да", "Никому!", True); assert "это секрет. Пообещай" in c and not i.doubts and "думаю уволиться с работы" in noted()[True] and i.talk[-1]["private"] and not i.talk[-1]["secret"]
say(R, "пойду пить чай с мёдом", "Приятного!", True); say(R, "вкусный чай с мёдом", "Да!", True); assert not i.talk[-1]["private"]  # one secret does not make the whole evening one
weigh(""); say(R, "думаю переехать в другой город", "Ого.", True); weigh("1: неясно"); assert not i.doubts and i.talk[-1]["private"], i.talk[-1]  # asked not long ago: now she only guesses
# not a secret: everything is as if she had never wondered
i.asked.clear(); i.talk = []; i.people.pending.clear(); say(R, "думаю купить собаку скоро", "Ух!", True); weigh("1: неясно"); say(R, "и назову Рексом", "Это про собаку секрет?", True)
c = say(R, "нет, все знают", "Ясно.", True); assert "это не секрет. Прими" in c and not i.talk[0]["private"] and "думаю купить собаку скоро" in noted()[False]
# a question that can be read both ways: a mere "да" decides nothing, and it stays private
i.asked.clear(); i.talk = []; i.people.pending.clear(); say(R, "думаю завести кота скоро", "Ух!", True); weigh("1: неясно"); say(R, "рыжего такого", "Это секрет или можно рассказать?", True); say(R, "да", "Хорошо.", True)
assert all(t["private"] for t in i.talk)
assert i.talk[0]["private"] and not i.doubts and "думаю завести кота скоро" in noted()[True]
# never asks if so set; sleep settles what is left
setting(0); i.asked.clear(); i.talk = []; i.people.pending.clear(); say(R, "думаю поехать на море", "Ух!", True); weigh("1: неясно"); assert not i.doubts and noted() == {True: ["думаю поехать на море"]}
setting(60); say(R, "думаю учить китайский язык", "Ух!", True); weigh("1: неясно"); assert i.doubts; i.settle_all(); assert not i.doubts and len(noted()[True]) == 2
print("GUESSES OK")
