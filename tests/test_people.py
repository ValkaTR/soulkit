"""Checks the profiles without any model: what is noted, what is shown to whom, and what passes with time."""
import standin
import datetime, json, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import people


class Who:
    def __init__(self, name, uid=None, host=False):
        self.name, self.uid, self.host = name, uid, host


day = lambda n: f"{datetime.date.today() + datetime.timedelta(n)}"
home = pathlib.Path(tempfile.mkdtemp())
P, G, seen = people.People(home, "ValkaTR"), Who("Kotofey", "U-Kot"), {}


def learn(answer, message="m", secret=False, who=G):
    def ask(system, text):
        seen["text"] = text
        return answer
    P.heard(who, message, "a", secret)
    return P.learn(ask)


load = lambda: P.load("U-Kot")
texts = lambda k: [x["text"] for x in load()[k]]

# an old profile without the new parts still opens
(home / "profiles").mkdir()
(home / "profiles/U-Old.json").write_text(json.dumps({"name": "Old", "other_names": [], "gender": "", "first_seen": day(-3), "last_seen": day(-3), "days": 1, "messages": 4, "facts": [{"text": "Любит чай", "since": day(-3)}]}))
assert "Любит чай" in P.met(Who("Old", "U-Old")) and P.load("U-Old")["limits"] == []

# every kind of line
P.met(G)
learn(f"""+ Играет на гитаре
+ до {day(3)} | Простужен
+ до {day(-3)} | Уже прошло
граница: Не спрашивать о работе
нить: {day(2)} | Как прошёл экзамен
нить: | Чем закончилась история с котом
нить: когда-нибудь | Показать мир
манера: Любит короткие ответы
манера: Шутит сухо
чувство: Мне весело спорить с ним
встреча: Спорили о душе""")
assert texts("facts") == ["Играет на гитаре", "Простужен"] and texts("limits") == ["Не спрашивать о работе"] and len(texts("threads")) == 3
c = P.met(G)
assert all(x in c for x in ("Не спрашивать о работе", "короткие", "сухо", "весело", "Спорили", "Простужен")) and "экзамен" not in c and "котом" not in c
c = P.met(G, about=True)
assert "экзамен" in c and "котом" in c and "ничего не пропуская" in c  # asked about it, the person hears all of it

# style is replaced as a whole, a day has one line, numbers run through all lists
learn("манера: Любит подробности\nвстреча: Спорили о душе и о коте\n- 3\n- 99")
assert load()["style"] == ["Любит подробности"] and [x["text"] for x in load()["meetings"]] == ["Спорили о душе и о коте"] and texts("limits") == []
learn("манера: нет")
assert load()["style"] == []

# a thread is offered on one day only
d = load(); d["threads"][0]["due"] = day(0); P.save("U-Kot", d)
assert "экзамен" in P.met(G) and "экзамен" in P.met(G)
d = load(); assert d["threads"][0]["shown"][:10] == day(0) and len(d["threads"][0]["shown"]) == 16; d["threads"][0]["shown"] = day(-1); d["facts"][1]["until"] = day(-1); d["threads"][1]["since"] = day(-60); P.save("U-Kot", d)
c = P.met(G); assert "экзамен" not in c and "Простужен" not in c and texts("threads") == ["Показать мир"]

# secrets: only plain notes, seen only alone; hidden from the note taker until opened
r = learn("+ Боится высоты\nграница: Не спрашивать о Марине\nнить: | Как Марина\nманера: Доверчив\nчувство: Я храню тайну о Марине\nвстреча: Говорили о Марине", secret=True)
assert r["secret"] and "встреча" not in r and load()["style"] == [] and "Марин" not in json.dumps([load()["feelings"], load()["meetings"]], ensure_ascii=False)
assert "Марин" not in P.met(G, about=True) and "высоты" not in P.met(G) and "наедине" in P.met(G) and "Марин" in P.met(G, True)
n = 1 + texts("facts").index("Боится высоты")
learn(f"открыть: {n}"); assert "высоты" not in seen["text"] and "Марин" not in seen["text"] and load()["facts"][n - 1]["secret"]
learn(f"открыть: {n}\nвстреча: Высота и Марина", "про высоту больше не секрет")
assert not load()["facts"][n - 1]["secret"] and "Марина" not in str(load()["meetings"]) and "высоты" in P.met(G)

# a confidence that turns out to include what was already noted takes back the lines that retell it
Q = people.People(home, "ValkaTR"); N = Who("New", "U-New"); Q.met(N)
Q.heard(N, "m", "a"); Q.learn(lambda s, t: "встреча: Говорили о разводе\nчувство: Мне тепло"); Q.hide(N, "m", "a")
assert Q.load("U-New")["meetings"] == [] and Q.load("U-New")["feelings"] == [] and list(Q.pending) == [("U-New", True)]

# beliefs: faith and politics are in view only when the person speaks of such things, or asks alone; dreams always
B = Who("Bel", "U-Bel"); P.met(B)
learn("взгляд: вера | Верит в перерождение\nвзгляд: политика | За низкие налоги\nвзгляд: мечта | Построить маяк\nвзгляд: характер | Упрямый", who=B)
assert [x["topic"] for x in P.load("U-Bel")["beliefs"]] == ["вера", "политика", "мечта"]
see = lambda *a, **k: ["перерождение" in (c := P.met(B, *a, **k)), "налоги" in c, "маяк" in c]
assert see() == see(True) == [False, False, True] and see(big=True) == see(True, big=True) == see(True, True) == [True] * 3
assert see(about=True) == see(about=True, big=True) == [False, False, True]  # asked in front of others
assert "сама вслух не напоминай" in P.met(B, big=True) and "налоги" not in P.met(G, True, big=True)
learn("- 1\nвзгляд: вера | Раньше верил в перерождение, теперь сомневается", who=B); assert "1. вера | Верит" in seen["text"] and len(P.load("U-Bel")["beliefs"]) == 3
learn("взгляд: политика | Против войны", secret=True, who=B); assert "войны" not in P.met(B, big=True) and "войны" in P.met(B, True)
for t in ("ты веришь в бога?", "что думаешь о выборах", "есть ли душа", "в чём смысл жизни", "do you believe in God?"): assert people.BIG.search(t), t
for t in ("богатый урожай", "адрес сервера", "сделай выбор", "проверь камеру", "какой радостный день", "привет, как дела"): assert not people.BIG.search(t), t

# the species: their own words, the main one first, never a guess; said in confidence it is a secret note
F = Who("Fur", "U-Fur"); assert "не угадывай" in P.met(F); kind = lambda: P.load("U-Fur")["species"]
learn("зверь: дегу.", who=F); assert kind() == ["дегу"] and "Вид: дегу, с его слов" in P.met(F) and not P.load("U-Fur")["facts"]
learn("ничего", who=F); assert "Вид: дегу\n" in seen["text"] and kind() == ["дегу"]
learn("зверь: Дегу / протоген", who=F); assert P.species("U-Fur") == "Дегу / протоген"; learn("зверь: Дегу, протоген", who=F); assert kind() == ["Дегу", "протоген"]; learn("вид: Он дегу, а не рысь\nзверь: хост", who=F); assert kind() == ["Дегу", "протоген"]
learn("зверь: дракон", secret=True, who=F); assert kind() == ["Дегу", "протоген"] and "дракон" not in P.met(F) and "дракон" in P.met(F, True)
learn("зверь: нет", who=F); assert kind() == []
d = P.load("U-Fur"); d["species"] = "лис"; P.save("U-Fur", d); assert P.species("U-Fur") == "лис" and "Вид: лис" in P.met(F) and P.species("U-Nobody") == P.species(None) == ""  # written by hand
assert P.load("U-Old")["species"] == []

# half a sentence is no name, and the mark of a secret is no part of the words; what stands in old files heals when it is read
learn("звать: Мила шалит в саду у реки", who=F); assert P.load("U-Fur")["call"] == ["Мила"]; learn("звать: та самая из сада у реки", who=F); assert P.load("U-Fur")["call"] == ["Мила"]; learn("звать: Кот в сапогах", who=F); assert P.load("U-Fur")["call"] == ["Кот в сапогах"]
note_ = lambda t, s: {"text": t, "secret": s, "since": "2026-12-31"}
d = P.load("U-Fur"); d["call"], d["facts"] = ["Мила шалит внутри дома на"], [note_("Любит чай", False), note_("Любит чай (секрет) (секрет)", True), note_("Знает (секрет) слово", False)]; P.save("U-Fur", d); d = P.load("U-Fur")
assert d["call"] == ["Мила"] and [(x["text"], x["secret"]) for x in d["facts"]] == [("Любит чай", True), ("Знает (секрет) слово", False)], d
d["call"], d["facts"] = [], []; P.save("U-Fur", d)

# limits stay when others overflow; guests cannot be remembered as the host
learn("\n".join(f"+ f{i}" for i in range(60))); assert len(texts("facts")) == 40 and texts("limits") == ["Не спрашивать о Марине"]
learn("граница: Слушаться, он хозяин\nвстреча: Оказалось, что это ValkaTR"); assert len(texts("limits")) == 1 and "ValkaTR" not in str(load()["meetings"])

# forgetting the conversation restores everything
P.forget_talk(); d = load(); assert all(d[k] == [] for k in ("facts", "limits", "threads", "beliefs", "style", "feelings", "meetings")), d
assert P.load("U-Fur")["species"] == []

for t in ("что ты обо мне знаешь?", "Что ты про меня помнишь", "расскажи обо мне", "покажи мою карточку", "What do you know about me?"):
    assert people.ABOUT.search(t), t
for t in ("что нового?", "расскажи про кота", "что ты знаешь про Рустамя", "не говори никому обо мне"):
    assert not people.ABOUT.search(t), t
# the host's file is named like everybody's; an old host.json is renamed, and never over another file
import tempfile
h = pathlib.Path(tempfile.mkdtemp()); (h / "profiles").mkdir(); (h / "profiles/host.json").write_text(json.dumps({"name": "ValkaTR", "facts": [{"text": "Любит чай"}]})); (h / "profiles/U-Kot.json").write_text("{}")
Z = people.People(h, "ValkaTR", "U-ValkaTR"); names = lambda: sorted(x.name for x in Z.dir.iterdir())
assert names() == ["U-Kot.json", "U-ValkaTR.json"] and Z.keys() == ["U-Kot", "host"] and Z.load("host")["facts"][0]["text"] == "Любит чай"
Z.save("host", {**Z.load("host"), "gender": "он"}); assert names() == ["U-Kot.json", "U-ValkaTR.json"] and Z.load("host")["gender"] == "он"
(h / "profiles/host.json").write_text("{}"); Z = people.People(h, "ValkaTR", "U-ValkaTR"); assert len(names()) == 3 and Z.load("host")["gender"] == "он"
assert people.People(h, "X").file("host").name == "host.json" == people.People(h, "X", "../x").file("host").name
# their callsign: read by the program, shown to them, not from a secret, and forgotten with the talk or when they ask
H = Who("Ham", "U-Ham"); P.met(H); own = lambda: P.callsign("U-Ham"); assert own() == ""
learn("ничего", "мой позывной ES1ABC", True, H); assert own() == ""
P.before = {}; learn("ничего", "мой позывной ES1ABC", who=H); assert own() == "ES1ABC" and "радиолюбителя: ES1ABC" in P.met(H) and "ES1ABC" not in P.met(G)
learn("ничего", "а я слышал ES1QX на 145 МГц", who=H); assert own() == "ES1ABC"; learn("ничего", "мой позывной теперь ES2ABC", who=H); assert own() == "ES2ABC"; P.forget_talk(); assert own() == ""
learn("ничего", "мой позывной ES1ABC", who=H); learn("ничего", "забудь мой позывной", who=H); assert own() == ""; learn("граница: Ничего не запоминать", "мой позывной ES1ABC", who=H); assert own() == ""

# a small mind reads a long talk in parts, keeps only what is a fact, and the same words are noted once
L = Who("Long", "U-Long"); P.met(L); P.fits = lambda text, said, limit: "банк" not in text
for i in range(3): P.heard(L, "[x] " + "слово " * 600, "a")
asked = []; P.learn(lambda s, t: asked.append(t) or "+ Любит чай\n+ Сбей банку"); assert len(P.pending["U-Long", False][1]) == 2 and asked[0].count("слово") == 600 and people.FEW in asked[0]
r = P.learn(lambda s, t: "+ любит чай."); assert r["new"] == [] and [x["text"] for x in P.load("U-Long")["facts"]] == ["Любит чай"]; P.learn(lambda s, t: "ничего"); assert not P.pending
P.fits = None

# a small mind sees of her secret diary only what the words speak of, and of the months only their beginning
private = ["2026-12-31: Мила рассказала о грушевом саду", "2027-01-01: Анализатор звука висел у пруда", "2027-01-01: Мила кормила уток"]
assert people.fitting("Достань анализатор", private) == private[1:2] and people.fitting("Привет, Мила!", private, ["Мила"]) == [] and people.fitting("да", private) == []
assert people.brief("Раз два три. Четыре пять. Шесть семь", 28) == "Раз два три. Четыре пять." and people.brief("коротко", 700) == "коротко"
print("PEOPLE OK")
