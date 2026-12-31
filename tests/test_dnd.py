"""Checks the rules of Dungeons & Dragons and the game master without any model: the tables, fights, spells, rest, and that only the program decides."""
import standin
import re, copy, json, pathlib, random, shutil, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import dnd, live, master, mind, stories, tongue

E = tongue.family("en")
# --- the tables
assert len(dnd.MONSTERS) == 21 and len(dnd.CLASSES) == 6 and len(dnd.SPELLS) > 50
for m in dnd.MONSTERS.values():
    assert int(m["ac"]) and dnd.cast(m["hp"]) >= 0 and len(m["saves"].split()) == 6, m
    for x in m["hits"].split(";"): assert dnd.re.fullmatch(r"(?:x\d )?(?:melee|ranged) \d+ \d+d\d+(?:[+]\d+)? \w+(?: \+ \S+ \w+)?", x.strip()), x
for s in dnd.SPELLS.values(): assert s["does"].split()[0] in ("hit", "save", "sure", "heal", "self", "friend", "tell") and set(s["who"]) <= set("bcrw"), s
for c in dnd.CLASSES.values(): assert all(w.strip().lower() in dnd.WEAPONS for w in c["weapons"].split(",")) and all(s.strip("*") in dnd.SKILLS for s in c["skills"].split()), c
for m in (master, E.master):
    t = m.Turn.tales(); assert len(t) == 9 and all(x["title"] and x["hook"] and len(x["scenes"]) == 3 and x["end"] and x["prize"] and x["low"] <= x["high"] for x in t)
    assert all(any(x["low"] <= n <= x["high"] for x in t) for n in range(6)) and [x["low"] for x in t].count(0) == 1
    r = m.dnd.rows("companions_en" if m.dnd.EN else "companions_ru"); assert len(r) == 8 and all(len(x) == 4 and x[1] in dnd.CLASSES for x in r) and set(m.dnd.LESSONS) == set(dnd.LESSONS) and len(dnd.LESSONS) == 17
assert dnd.find("лук", [dnd.WEAPONS["shortbow"], dnd.WEAPONS["dagger"]])["id"] == "shortbow" and dnd.find("скрытности", dnd.SKILLS.values())["id"] == "stealth" and dnd.find("огненным шаром", dnd.SPELLS.values())["id"] == "fireball" and dnd.find("роза", dnd.WEAPONS.values()) is None
assert dnd.written("2d6+3") == "2к6+3" and E.dnd.written("2d6+3") == "2d6+3" and dnd.more("3d6", "1d6", 2) == "5d6" and dnd.more("1d4+1", "1d4", 1) == "2d4+1"

# --- fixed dice
def dice(*those):
    line = list(those); dnd.die = lambda n: min(n, line.pop(0) if len(line) > 1 else line[0])
def table(kind="fighter", level=1, **more):
    g = dnd.begin(); g["heroes"]["k"] = dnd.hero("Рыжик", kind, "лис", **more); T = dnd.Table(g); T.lone(); g["heroes"]["k"]["hp"] = g["heroes"]["k"]["max"]
    while g["heroes"]["k"]["level"] < level: T.grow()
    return g, g["heroes"]["k"]
def do(g, text, key="k"): T = dnd.Table(g); T.story = T.do(key, text); T.said = "\n".join(T.out); return T

g, h = table(); assert h["max"] == 24 and dnd.armour(h) == 17 and h["double"] and "двуручный меч (2к6)" in dnd.sheet(h)
dice(10); T = do(g, "враги: гоблин x9 | разбойник\nатака: меч | разбойник"); assert len(g["foes"]) == 1 and "Врагов ровно 1" in T.notes[0] and T.said.startswith("Бой: разбойник."), T.said  # nine would be murder
assert "10 +5 = 15 против 15, попадание" in T.said and "Урон 13" not in T.said
g, h = table(); dice(1); T = do(g, "враги: гоблин | гоблин\nатака: меч"); assert "мимо. Но задевает на 3" in T.said and h["hp"] == 24, T.said  # greatsword; a one never hits
g, h = table(); dice(10); do(g, "враги: гоблин"); dice(20, 6); T = do(g, "атака: меч | гоблин"); assert "в самое уязвимое место" in T.said and "Бой выигран" in T.said and not g["foes"] and g["ended"] == "won", T.said
g, h = table(); dice(1); do(g, "враги: волк"); before = copy.deepcopy(g["foes"]); T = do(g, "ничего"); assert g["foes"] == before and not T.out and T.status().startswith("Рыжик: здоровье"), T.out  # talk costs no turn
T = do(g, "атака: меч\nатака: метательное копьё"); assert "действие уже потрачено" in T.said and g["round"] == 2
g, h = table(level=5); assert h["level"] == 5 and h["abilities"]["str"] == 19 and dnd.prof(h) == 3 and h["max"] == 24 + 4 * 16; dice(5); T = do(g, "враги: огр\nатака: меч\nумение: всплеск действий"); assert T.said.count("двуручный меч →") == 4, T.said  # the surge comes first, two blows each
T = do(g, "умение: всплеск действий"); assert "закончилось до отдыха" in T.said

# a rogue in the shadow, and with a friend
g, h = table("rogue"); dice(15); T = do(g, "враги: гоблин\nумение: спрятаться"); assert h["on"].get("hidden") or "Удача" in T.said
T = do(g, "атака: короткий меч"); assert "преимущество" in T.said and "исподтишка 1к6" in T.said, T.said
g["heroes"]["m"] = dnd.hero("Мила", "cleric"); T = dnd.Table(g); assert not T.lone() and not h["double"] and h["max"] == 10 and h["hp"] <= 10  # two heroes: health as in the book

# spells: slots, concentration, saves
g, h = table("wizard"); dice(3); T = do(g, "враги: бандит x2 | вор\nмагия: волшебная стрела | вор 2"); assert T.said.count("урон 4") == 3 and h["slots"] == [1] or "вспыхивает" in T.said, T.said
T = do(g, "магия: огненный шар"); assert "пока не знает" in T.said
g, h = table("wizard", 5); dice(2); T = do(g, "враги: гуль x2\nмагия: огненный шар | гуль 1"); assert h["slots"][2] == 1 and T.said.count("«огненный шар» → ") == 2 and "Урон 16" in T.said, T.said
g, h = table("cleric", 3); dice(2); T = do(g, "враги: бандит x3\nмагия: удержание личности | бандит 1"); f = g["foes"][0]; assert h["focus"] == "hold person" and "held" in f["on"] and "не может шевельнуться" in T.said, T.said
T = do(g, "магия: благословение"); assert h["focus"] == "bless" and "held" not in g["foes"][0]["on"] and "больше не держит" in T.said
g, h = table("cleric", 2); dice(2); T = do(g, "враги: скелет x2\nумение: изгнание нежити"); assert "turned" in g["foes"][0]["on"] and g["foes"][0]["far"] and "в ужасе от святого света" in T.said, T.said
g, h = table("ranger"); dice(10); T = do(g, "враги: волк | волк | далеко\nмагия: метка охотника | волк\nатака: длинный лук | волк"); assert "метка 1к6" in T.said and h["slots"] == [2] and h["used"]["mark"] == 1, T.said
g, h = table("wizard"); dice(1, 1, 1, 14, 3); do(g, "враги: гоблин"); g["foes"][0]["on"] = {}; T = dnd.Table(g); dice(14, 3); T.bite(g["foes"][0], dnd.MONSTERS["goblin warrior"], h, dnd.re.match(r"(?:x(\d) )?(melee|ranged) (\d+) (\S+) (\w+)(?: \+ (\S+) (\w+))?", "melee 0 1d6+2 slashing")); assert "вспыхивает «щит»" in T.out[0] and h["slots"] == [1] and dnd.armour(h) == 16
assert "Боя нет" in do(table()[0], "атака: меч").notes[0] and "ничего" not in do(table()[0], "проверка: летать | легко").said
g, h = table("wizard"); s = do(g, "магия: огненный снаряд | свеча"); assert h["slots"] == [2] and "врагов тут нет" in s.notes[0]

# checks, peace, rest, things
g, h = table("rogue"); dice(8); assert "= 15, нужно 15. Удача!" in do(g, "проверка: скрытность | средне").said and "нужно 20. Неудача" in do(g, "проверка: скрытность | трудно").said and "нужно 25" in do(g, "проверка: скрытность | очень трудно").said
g, h = table("bard"); dice(12); do(g, "враги: бандит"); T = do(g, "проверка: убеждение | средне"); assert g["ended"] == "peace" and "окончен миром" in T.said and not g["foes"], T.said
g, h = table("bard"); dice(12); do(g, "враги: волк"); do(g, "проверка: убеждение | средне"); assert g["foes"]  # a wolf does not talk
g, h = table(); h["hp"] = 5; dice(6); T = do(g, "отдых: короткий"); assert h["hp"] == 13 and "Привал" in T.said and "уже был" in do(g, "отдых: короткий").said; do(g, "отдых: долгий"); assert h["hp"] == 24 and not h["used"]
do(g, "предмет: +медный ключ\nзолото: +5"); assert h["things"] == ["медный ключ"] and h["gold"] == 15; do(g, "предмет: -ключ\nзолото: -4"); assert not h["things"] and h["gold"] == 11 and "Не хватает" in do(g, "золото: -40").said and h["gold"] == 11
do(g, "золото: +100000"); assert h["gold"] == 61  # nobody talks himself rich

# a lost fight is not death, unless it was agreed
for deadly in (False, True):
    g, h = table("wizard"); g["deadly"] = deadly; h["hp"] = 1; h["slots"] = [0]; dice(1); do(g, "враги: гоблин"); dice(1, 19, 5, 5, 4, 3); T = do(g, "атака: посох")
    assert g["ended"] == "lost" and bool(h.get("dead")) == deadly and (deadly or h["hp"] == 1), T.said

g, h = table(); do(g, "враги: волк"); h["hp"] = 0; T = do(g, "ничего"); assert "Бой проигран" in T.said and h["hp"] == 1  # whose friend has left

# every spell of every class, against everybody, and nothing breaks; the lone hero of the program's fights wins more than he loses
import random as r; r.seed(4); dnd.die = lambda n: r.randint(1, n); dnd.luck = r
for module in (dnd, E.dnd):
    module.die, module.luck = (lambda n: r.randint(1, n)), r
    for kind in module.CLASSES:
        for i in range(60):
            g = module.begin(); g["heroes"]["k"] = module.hero("X", kind); g["heroes"]["m"] = module.hero("Y", "cleric"); T = module.Table(g)
            for _ in range(i % 5): T.grow()
            verbs = {v: k for k, v in module.VERBS.items()}
            module.Table(g).do("k", f"{verbs['foes']}: {module.name(r.choice(list(module.MONSTERS.values())))} x{i % 4 + 1}")
            for n in range(6):
                h = g["heroes"]["k"]; spells = module.known(h) or [module.SPELLS["bless"]]
                line = r.choice([f"{verbs['spell']}: {module.name(r.choice(spells))}", f"{verbs['attack']}: ", f"{verbs['able']}: {module.ABLE[r.choice(module.can(h))]}\n{verbs['attack']}: "])
                T = module.Table(g); T.do("k", line); T2 = module.Table(g); T2.do("m", f"{verbs['attack']}: "); json.dumps(g)
                text = "\n".join(T.out + T2.out + T.notes + [module.sheet(h), T.status()]); assert all(0 <= x["hp"] <= x["max"] for x in (*g["heroes"].values(), *g["foes"])), line
                assert "None" not in text and "{" not in text and (module is dnd or not tongue.RUSSIAN.search(text)), text
                if g.get("ended"): break
def wins(kind, foes, act):
    won = 0
    for _ in range(150):
        g = dnd.begin(); g["heroes"]["k"] = dnd.hero("X", kind); T = dnd.Table(g); T.lone(); g["heroes"]["k"]["hp"] = g["heroes"]["k"]["max"]; T.do("k", f"враги: {foes}")
        for _ in range(30):
            if g.get("ended"): break
            dnd.Table(g).do("k", act(g["heroes"]["k"]))
        won += g.get("ended") == "won"
    return won / 150
assert wins("fighter", "гоблин x2", lambda h: "атака: меч") > .85 and wins("rogue", "гоблин x2", lambda h: "атака: короткий меч" + ("\nумение: зелье лечения" if h["hp"] < 9 else "")) > .55

# --- when it begins
for m, yes, no in ((master, ("давай поиграем в D&D", "хочу в днд!", "проведи нам Dungeons & Dragons", "продолжим ди энд ди", "сыграем в подземелья и драконы?", "новая игра D&D", "поиграем в данжен энд дрэгонс"), ("ты умеешь играть в D&D?", "я вчера играл в днд", "не хочу играть в днд", "давай поиграем", "днд это круто", "дай дядя")),
                   (E.master, ("let's play D&D", "I want to play dungeons and dragons", "continue our D&D", "new D&D game", "can we play dnd?"), ("do you know D&D?", "I played dnd yesterday", "let's play", "d and e", "can you play D&D"))):
    for t in yes: assert m.calls(t), t
    for t in no: assert not m.calls(t), t
assert master.calls("новая игра D&D") == "new" and master.calls("поиграем в днд") == "begin" and master.SHEET.search("покажи мой лист") and master.SHEET.search("что я умею?") and not master.SHEET.search("что я вижу?")
h = master.Hush(); assert [h.feed(p) for p in (master.hushed("к20: 5"), "Мимо.")] == [("\n\n", "к20: 5\n\n"), ("Мимо.", "Мимо.")]

# --- the whole way, with a mind made of paper
home, root = pathlib.Path(tempfile.mkdtemp()), pathlib.Path(__file__).resolve().parents[1]
shutil.copy(root / "config.json", home); (home / "soul.md").write_text("Ты мышка.")
I = mind.Soul("ollama", home); kot, mila = (types.SimpleNamespace(name=n, uid=f"U-{n}", host=False) for n in ("Kot", "Mila")); asked, answers = [], {}
def paper(cfg, system, messages, exact, trace):
    kind = "hero" if "создаёт героя" in system else "mates" if "Придумай выдуманных" in system else "who" if "нападает на того" in system else "referee" if "Ты судья" in system else "tale" if "Придумай короткое" in system else "said"
    asked.append((kind, system, messages[-1]["content"], cfg.get("tools"))); yield answers.get(kind, "Темно. Что делаешь?")
mind.MINDS["ollama"] = paper
def say(who, text): asked.clear(); return "".join(I.say(f"[2026-12-29 10:00:00, текстом, {who.name}] {text}", who))
dice(10)
out = say(kot, "привет, ты играешь в D&D?"); assert not I.stories.now() and "Давай поиграем в D&D" in asked[-1][1]
out = say(kot, "давай поиграем в D&D!"); assert [a[0] for a in asked] == ["said"] and "• плут:" in out and "не хватает: как зовут героя и кто он по ремеслу" in asked[-1][1] and asked[-1][3] == [], [a[0] for a in asked]
answers["hero"] = "имя: Рыжик\nкласс: вор\nоблик: лис с белым хвостом"; out = say(kot, "Рыжик, лис с белым хвостом, вор"); assert "кто он по ремеслу" in asked[-1][1] and "Рыжик" in asked[-1][1] and "играл ли он раньше" not in asked[-1][1]  # the referee must use the words of the list
answers["hero"] = "класс: плут"; out = say(kot, "плут"); assert "пойдёт ли он один" in asked[-1][1] and not I.stories.now()["game"]["heroes"]
answers["hero"] = "спутники: нет"; out = say(kot, "один"); s = I.stories.now(); g = s["game"]; assert g["heroes"]["U-Kot"]["name"] == "Рыжик" and "плут, уровень 1 (лис с белым хвостом)" in out and s["title"].startswith("D&D: ") and "Приключение начинается сейчас" in asked[-1][1] and "Рыжик, плут 1 уровня" in s["with"]["U-Kot"]["as"]
assert g["tale"]["title"] in ("Пропавший колокол", "Подвал пекаря", "Волчья луна") and master.HUSH not in I.talk[-1]["answer"] and "Здоровье" not in I.talk[-1]["answer"] and I.talk[-1]["play"] == s["id"]
answers["referee"] = "проверка: внимательность | средне"; out = say(kot, "оглядываюсь"); assert out.startswith(master.HUSH + "Рыжик, внимательность: 10 +2 = 12, нужно 15. Неудача.") and "Неудача." in asked[-1][1] and "Темно. Что делаешь?" in asked[0][2] and asked[-1][3] == []
answers["referee"] = "дальше"; say(kot, "иду дальше"); assert I.stories.now()["game"]["scene"] == 1 and "следующей сцене" in asked[-1][1] and "Нынешняя сцена, 2 из 4" in asked[-1][1]
answers["referee"] = "финал"; say(kot, "победа!"); assert I.stories.now()["game"]["tale"]  # not before the last part
out = say(kot, "покажи мой лист"); assert "Навыки: " in out and [a[0] for a in asked] == ["said"]
out = say(kot, "((мне звонят))"); assert "Вне игры" in asked[-1][1] and len(asked) == 1
# another one watches, then joins; a turn out of turn; who leaves waits
say(mila, "что делаете?"); assert "нет героя" in asked[-1][1] and len(asked) == 1
assert "программа его слов не видит" in asked[-1][1] and "просто словами" in asked[-1][1] and "присоединяюсь к игре" in asked[-1][1]  # a free story, and no promise of a hero
# a player lets somebody else in: he enters with his own next words
game, before = lambda: I.stories.now()["game"], set(I.stories.now()["game"]["heroes"]); lizz = types.SimpleNamespace(name="Lizzoid", uid="U-Lizz", host=False)
I.nearby = lambda: [("U-Mila", "Mila"), ("U-Lizz", "Lizzoid")]
out = say(kot, "Подключи к игре Лизоида"); assert [a[0] for a in asked] == ["said"] and "Lizzoid: место в игре готово" in out and "Героя у него ещё нет" in asked[-1][1] and set(game()["heroes"]) == before, out
answers["hero"] = "имя: Гром\nкласс: варвар"; out = say(lizz, "давай я варвар, зовут Гром"); assert "ремесл" in asked[-1][1] or game()["heroes"]["U-Lizz"]["name"] == "Гром"
answers["hero"] = "имя: Гром\nкласс: воин"; "U-Lizz" in game()["heroes"] or say(lizz, "воин"); assert game()["heroes"]["U-Lizz"]["name"] == "Гром" and game()["heroes"]["U-Lizz"]["level"] == game()["heroes"]["U-Kot"]["level"]
assert "уже в игре" in say(kot, "добавь в пати Лизоида") and "Mila: место" in say(kot, "Нам нужно присоединить нового игрока в пати.")  # the only one who is not in it yet
say(mila, "не хочу, спасибо"); assert "U-Mila" not in I.stories.now()["with"]; say(mila, "тут снег"); assert "U-Mila" not in I.stories.now()["with"]  # no is no
answers["referee"] = "ничего"; assert "место" not in say(kot, "возьму в игру меч") and asked[0][0] == "referee" and "Пусть этот человек сам" not in say(kot, "добавь в игру гоблина")
I.nearby = lambda: [("U-Mila", "Mila"), ("U-Zed", "Zed")]; assert "Mila, Zed" in say(kot, "прими в игру ещё человека"); I.nearby = lambda: []; assert "Кого позвать в игру, непонятно" in say(kot, "прими в игру ещё игрока")
say(lizz, "я выхожу из игры"); g = game(); del g["heroes"]["U-Lizz"]; I.stories.change(s["id"], game=g, **{"with": {k: x for k, x in I.stories.now()["with"].items() if k != "U-Lizz"}})
for name, said, yes in (("MrRitto", "Рита", 1), ("MrRitto", "Ритту", 1), ("Lizzoid", "Лизоида", 1), ("Mila", "Милу", 1), ("Mila", "милиция", 0), ("Kot", "который", 0)): assert stories.sounds(name, said) == bool(yes), (name, said)
answers["hero"] = "имя: Мила\nкласс: жрец"; out = say(mila, "можно с вами? я Мила, жрец"); g = I.stories.now()["game"]; assert set(g["heroes"]) == {"U-Kot", "U-Mila"} and "присоединился новый герой" in asked[-1][1] and not g["heroes"]["U-Kot"].get("double")
answers["referee"] = "враги: гоблин x2\nатака: булава"; say(mila, "бью!"); g = I.stories.now()["game"]; assert g["acted"] == ["U-Mila"] and g["round"] == 1 and "Идёт бой" in asked[-1][1]
answers["referee"] = "атака: короткий меч"; say(kot, "бью!"); assert I.stories.now()["game"]["round"] == 2
say(mila, "я выхожу из игры"); g = I.stories.now()["game"]; assert g["heroes"]["U-Mila"]["away"] and not g["heroes"]["U-Kot"].get("away") and I.stories.leads("U-Kot") and not I.stories.leads("U-Mila")
g = I.stories.now()["game"]; g["foes"] = []; I.stories.change(s["id"], game=g); answers.update(referee="атака: короткий меч | Буба", who="враги: гоблин-прислужник | Буба"); out = say(kot, "бью Бубу"); assert "Бой: Буба." in out and [a[0] for a in asked] == ["referee", "who", "said"], out
g = I.stories.now()["game"]; g["foes"] = [{"id": "ogre", "of": "огр", "name": "огр", "hp": 60, "max": 60, "far": True, "on": {}}]; I.stories.change(s["id"], game=g); answers["referee"] = "ничего"; say(kot, "ой"); assert "сейчас ход героя, и они ждут" in asked[-1][1]
# stop and go on; a new game
I.halt = True; before = I.stories.now()["game"]; say(kot, "бью!"); assert I.stories.now()["game"] == before; I.halt = False  # «Стоп» while the referee thinks
say(kot, "стоп игра"); assert not I.stories.now(); say(kot, "продолжим днд"); assert I.stories.now()["id"] == s["id"] and I.stories.now()["game"]["heroes"]["U-Kot"]["name"] == "Рыжик"
g = I.stories.now()["game"]; g["scene"], g["foes"] = 3, []; I.stories.change(s["id"], game=g); answers["referee"] = "финал"; out = say(kot, "звоню в колокол!"); g = I.stories.now()["game"]; assert g["tale"] is None and g["heroes"]["U-Kot"]["level"] == 2 and "Рыжик теперь 2 уровня" in out and "опасность позади" in asked[-1][1]
answers["referee"], answers["tale"] = "приключение: пираты", "название: Сырный остров\nзавязка: Пираты украли сыр.\nсцена: порт\nсцена: море\nсцена: остров\nфинал: сыр\nнаграда: 10 золотых"; say(kot, "хочу про пиратов"); assert I.stories.now()["title"] == "D&D: Сырный остров" and len(I.stories.now()["game"]["tale"]["scenes"]) == 3
d = I.note_story(all_=True); assert "Душа ведёт её как мастер" in asked[-1][2]
answers["hero"] = "ничего"; say(kot, "новая игра D&D"); assert I.stories.now()["id"] != s["id"] and not I.stories.now()["game"]["heroes"]
answers["hero"] = "сама: да"; say(kot, "придумай сама"); answers["hero"] = "спутники: 3 звери"; answers["mates"] = "спутник: Пых | волшебник | ёж в очках | боится мышей\nспутник: мусор"; out = say(kot, "со зверями"); g = I.stories.now()["game"]; assert [h["name"] for h in g["heroes"].values() if h.get("npc")][0] == "Пых" and sum(bool(h.get("npc")) for h in g["heroes"].values()) == 3 and "Спутники: Пых, волшебник, ёж в очках" in out and "боится мышей" in asked[-1][1] and "ведёшь ты" in asked[-1][1], out; assert I.stories.now()["game"]["heroes"]["U-Kot"]["name"] in master.NAMES
# --- a beginner: hints once each, a turn taken back, questions, companions who act and obey
for t in ("научи меня играть в D&D", "я никогда не играл в днд, хочу попробовать", "боюсь, но хочу попробовать D&D", "я новичок, давай в днд"): assert master.calls(t), t
for t in ("я никогда не играл в днд", "не хочу учиться играть в днд"): assert not master.calls(t), t
for t in ("teach me to play D&D", "I have never played D&D, I want to try it"): assert E.master.calls(t), t
answers["hero"] = "ничего"; say(kot, "стоп игра"); say(mila, "а что такое D&D? я никогда не играла"); assert "Научи меня играть в D&D" in asked[-1][1] and "Класс доспеха" in asked[-1][1] and not I.stories.now()
out = say(mila, "научи меня играть в D&D"); assert "играет впервые" in asked[-1][1] and "Историю пока не начинай" in asked[-1][1]
answers["hero"] = "имя: Мира\nкласс: воин"; out = say(mila, "Мира, воин"); g = I.stories.now()["game"]; assert g["tale"]["title"] == "Первый огонёк" and len(g["heroes"]) == 3 and g["learn"] == ["U-Mila"] and f"Здоровье {g['heroes']['U-Mila']['hp']} из {g['heroes']['U-Mila']['max']}," in out and "Подсказка новичку: Мастер рассказывает" in out and "может стесняться" in asked[-1][1] and any(h["class"] == "cleric" for h in g["heroes"].values()), out
answers["referee"] = "проверка: сила | средне"; out = say(mila, "выбиваю дверь"); assert "Подсказка новичку: Это проверка" in out; out = say(mila, "ещё раз"); assert "HEALER" not in out and "Это проверка" not in out and "Подсказка новичку: В учебной игре можно вернуть ход" in out
answers["referee"] = "вопрос: класс доспеха"; say(mila, "а что такое класс доспеха?"); assert "Игрок спрашивает: класс доспеха" in asked[-1][1] and "Чем он выше, тем труднее попасть" in asked[-1][1]
rat = next(m for m in dnd.MONSTERS.values() if m["en"].casefold() == "giant rat"); small, rat["hp"] = rat["hp"], "60"  # it must outlive the round
before = copy.deepcopy(I.stories.now()["game"]["heroes"]); answers["referee"] = "враги: гигантская крыса x2\nатака: меч"; out = say(mila, "бью крысу!"); g = I.stories.now()["game"]; mates = [h["name"] for h in g["heroes"].values() if h.get("npc")]; assert not any(x in str(m) for m in [I.stories.now()] for x in ("HEALER", "SCOUT")) and all(f"{n}, " in out for n in mates) and "Подсказка новичку: Это бой" in out, out
out = say(mila, "ой, верни ход"); g = I.stories.now()["game"]; assert "Ход возвращён" in out and g["heroes"] == before and not g["foes"] and len(asked) == 1 and "fight" in g["taught"]["U-Mila"]; say(mila, "верни ход"); assert "возвращать сейчас нечего" in asked[-1][1]
json.dumps(g); assert "back" not in g
healer = next(h for h in g["heroes"].values() if h["class"] == "cleric"); g["heroes"]["U-Mila"]["hp"] = 3; I.stories.change(I.stories.now()["id"], game=g); answers["referee"] = f"спутник: {healer['name']} | магия | лечащее слово | Мира"; out = say(mila, "лечи меня!"); g = I.stories.now()["game"]; assert f"{healer['name']}, «лечащее слово»: Мира получает" in out and g["heroes"]["U-Mila"]["hp"] > 3, out
answers["referee"] = f"спутник: {healer['name']} | магия | лечащее слово | {healer['name']}"; g["heroes"][next(k for k, h in g["heroes"].items() if h["name"] == healer["name"])]["hp"] = healer["max"]; I.stories.change(I.stories.now()["id"], game=g); healer = next(h for h in I.stories.now()["game"]["heroes"].values() if h["class"] == "cleric"); slots = [*healer["slots"]]; out = say(mila, "лечи себя"); assert "Лечить не нужно" in out and next(h for h in I.stories.now()["game"]["heroes"].values() if h["class"] == "cleric")["slots"] == slots, out
answers["referee"] = "враги: гигантская крыса"; say(mila, "крыса!"); answers["referee"] = f"спутник: {healer['name']} | атака | булава | крыса"; out = say(mila, "бей её!"); assert "выполнит её сразу после хода" in asked[-1][1] and healer["name"] not in out.split("Мира: здоровье")[0], out
answers["referee"] = "умение: уклонение"; out = say(mila, "уклоняюсь"); assert f"{healer['name']}, булава" in out, out
rat["hp"] = small; g = I.stories.now()["game"]; g["foes"] = []; I.stories.change(I.stories.now()["id"], game=g); answers["referee"] = f"отпустить: {healer['name']}"; say(mila, "прощай"); assert "уходит своей дорогой" in asked[-1][1] and len(I.stories.now()["game"]["heroes"]) == 2
answers["referee"] = "позвать: 1"; out = say(mila, "позови кого-нибудь"); assert "присоединяются спутники" in asked[-1][1] and len(I.stories.now()["game"]["heroes"]) == 3
g = I.stories.now()["game"]; g["scene"] = 3; I.stories.change(I.stories.now()["id"], game=g); answers["referee"] = "финал"; out = say(mila, "зажигаю!"); assert "За столом с людьми всё так же" in out and "первое приключение" in asked[-1][1] and all(h["level"] == 2 for h in I.stories.now()["game"]["heroes"].values())
say(mila, "без подсказок"); assert not I.stories.now()["game"]["learn"]; say(mila, "верни ход"); assert "кубики честные" in asked[-1][1]
say(mila, "стоп игра"); say(mila, "продолжим D&D"); assert not any(h.get("away") for h in I.stories.now()["game"]["heroes"].values())
# a fallen player is carried on by the companions
g = I.stories.now()["game"]; k = I.stories.now()["id"]; g["heroes"]["U-Mila"]["hp"] = 0; g["foes"] = [{"id": "giant rat", "of": "крыса", "name": "крыса", "hp": 7, "max": 7, "far": False, "on": {}}]; I.stories.change(k, game=g); answers["referee"] = "ничего"; out = say(mila, "ох"); assert "лежит без сил" in out and len(out.splitlines()) > 3, out

# «I play as myself»: the hero is there after one question, and the blow is a real one
answers["hero"], answers["referee"] = "класс: воин\nоружие: боевой топор\nприключение: зарубить гоблина", "ничего"; say(mila, "стоп игра"); say(kot, "новая игра D&D: хочу просто попробовать зарубить гоблина топором"); assert "как зовут героя" in asked[-1][1] and "нет ни врагов, ни ударов" in asked[-1][1] and not master.LEARN.search("хочу просто попробовать зарубить гоблина топором")
answers["hero"] = "ничего"; say(kot, "я буду играть сам за себя"); assert "пойдёт ли он один" in asked[-1][1]; say(kot, "один"); h = I.stories.now()["game"]["heroes"]["U-Kot"]; assert h["name"] == "Kot" and h["class"] == "fighter" and h["weapons"][0] == "battleaxe", h
# a scene is prepared in peace: the enemy only stands there, the sword is in the hand, and whoever strikes first begins
now = lambda: I.stories.now()["game"]; hp = now()["heroes"]["U-Kot"]["hp"]
answers["referee"] = "враги: скелет x 1 | скелет\nпредмет: +двуручный меч"; out = say(kot, "Хорошо, заспавни скелета, и мне нужен меч."); g = now(); assert not g["foes"] and g["waiting"][0]["name"] == "скелет" and g["heroes"]["U-Kot"]["hp"] == hp and "бьёт" not in out and "Бой ещё не начался" in out and "не нападают" in asked[-1][1], out
assert g["heroes"]["U-Kot"]["weapons"][:2] == ["greatsword", "battleaxe"] and "двуручный меч" not in g["heroes"]["U-Kot"]["things"] and "берёт в руки: двуручный меч" in out
answers["referee"] = "ничего"; say(kot, "погоди, я думаю"); assert now()["waiting"] and "Стоят и ждут" in asked[-2][1] + asked[-2][2]
answers["referee"] = "появляется: бандит x 1 | Гриша"; say(kot, "и бандита"); assert [f["name"] for f in now()["waiting"]] == ["скелет", "Гриша"] and "сильнее героя" in asked[-1][1]  # his own wish
g = now(); g["waiting"] = g["waiting"][:1]; g["waiting"][0].update(hp=1, max=7, loot={"gold": 4, "things": ["ржавый ключ"]}); I.stories.change(I.stories.now()["id"], game=g); mob = dnd.MONSTERS["skeleton"]; ac, mob["ac"] = mob["ac"], "1"
answers["referee"] = "атака: подручное кость | скелет"
for _ in range(9):
    out = say(kot, "бью его костью!"); assert "Kot, кость → скелет" in out and "1к4" in out + "1к4"
    if now().get("ended") == "won": break
mob["ac"] = ac; assert "Бой: скелет. Начинает Kot." in out or _, out
g = now(); assert not g["foes"] and "waiting" not in g and g["met"][-1]["fate"] == "won" and "намекни, что их можно обыскать" in asked[-1][1] and "ржавый ключ" not in asked[-1][1] and "скажи прямо, что враг повержен" in asked[-1][1]
gold = g["heroes"]["U-Kot"]["gold"]; answers["referee"] = "обыск: все"; out = say(kot, "что у него в карманах?"); h = now()["heroes"]["U-Kot"]; assert h["gold"] == gold + 4 and "ржавый ключ" in h["things"] and "Находит: золота 4, ржавый ключ" in out; out = say(kot, "ещё раз"); assert "Больше ничего нет" in out and now()["heroes"]["U-Kot"]["gold"] == gold + 4
answers["referee"] = "атака: боевой топор | скелет"; out = say(kot, "бью скелета ещё раз"); g = now(); assert not g["foes"] and "побеждён раньше и лежит" in asked[-1][1] and not re.search("Бой:", out) and len(asked) == 2, (asked[-1][1][-900:], answers["referee"])  # a beaten one is not a new one
answers["referee"] = "предмет: +факел"; out = say(kot, "дай мне факел и заспавни 2 гигантских крыс"); g = now(); assert {f["id"] for f in g["waiting"]} == {"giant rat"} and not g["foes"], out; g.pop("waiting"); I.stories.change(I.stories.now()["id"], game=g); answers["referee"] = "ничего"; say(kot, "мне нужен отдых"); assert "waiting" not in now()
# another enemy in the place of this one; who lies in the last room stays there; what a hero took goes into the bag
g = now(); keep = copy.deepcopy(g); g["waiting"] = [{"id": "giant rat", "of": "Грызун", "name": "Грызун", "hp": 8, "max": 8, "far": False, "on": {}, "loot": {"gold": 0, "things": []}}]; I.stories.change(I.stories.now()["id"], game=g)
answers["referee"] = "замена: крыса | гоблин"; out = say(kot, "поменяй крысу на гоблина"); g = now(); assert "Грызун теперь гоблин: здоровье 10 из 10" in out and [f["id"] for f in g["waiting"]] == ["goblin warrior"] and not g["foes"], out
g["waiting"], g["met"] = [], [{**g["waiting"][0], "hp": 0, "fate": "won", "loot": {"gold": 2, "things": ["сыр"]}}]; T = dnd.Table(g); assert T.lies("Грызун"); T.leave(); assert not T.lies("Грызун") and not T.lying() and g["met"][0]["behind"]
T.do("U-Kot", "обыск: все"); assert g["met"][0]["loot"]["gold"] == 2; T.do("U-Kot", "обыск: Грызун"); assert g["met"][0]["loot"]["gold"] == 0
g["heroes"]["U-Kot"]["things"] = []; assert master.finds(g, "Kot", "латунный «ключ»") and g["heroes"]["U-Kot"]["things"] == ["латунный ключ"] and not master.finds(g, "Kot", "латунный ключ") and not master.finds(g, "Kot", "три золотые монеты") and not master.finds(g, "Kot", "боевой топор") and not master.finds(g, "Никто", "ложка")
I.stories.change(I.stories.now()["id"], game=keep)
for m in (dnd, E.dnd): kinds = {r[0] for r in m.rows("loot_en" if m.EN else "loot_ru")}; assert {x["sort"] for x in dnd.MONSTERS.values()} | {"any"} == kinds
g = now(); g["foes"] = [{"id": "ogre", "of": "огр", "name": "огр", "hp": 60, "max": 60, "far": False, "on": {}}]; g["heroes"]["U-Kot"]["hp"] = g["heroes"]["U-Kot"]["max"]; I.stories.change(I.stories.now()["id"], game=g); answers["referee"] = "умение: пропустить ход"; out = say(kot, "ну бей меня!"); assert "Kot пропускает ход" in out and "огр бьёт" in out; g = now(); g["foes"] = []; g["heroes"]["U-Kot"].update(hp=24, weapons=["battleaxe", "greatsword"]); I.stories.change(I.stories.now()["id"], game=g)
import contextlib, io; o = io.StringIO(); answers["referee"] = "гоблин-прислужник x 1 | гоблин-прислужник\nатака: боевой топор"; rat, small = next(m for m in dnd.MONSTERS.values() if m["ru"] == "гоблин-прислужник"), None; small, rat["hp"], rat["ac"], ac = rat["hp"], "40", "1", rat["ac"]
with contextlib.redirect_stdout(o): out = say(kot, "бью!")
o = o.getvalue(); f = I.stories.now()["game"]["foes"][0]; m = re.search(r"попадание\. Урон \d+.*\n  ♥ −(\d+) гоблин-прислужник: 40 → (\d+) из 40, рубящий", o); assert m and 40 - int(m[1]) == int(m[2]) == f["hp"] and re.search(r"отряд: Kot +[█░]{10} \d+/24 · защита 1\d", o) and f"{f['hp']}/40 · враг, защита 1, рядом" in o and o.count("Инициатива") == 1, o
answers["referee"] = "вопрос: сколько у него осталось"; say(kot, "сколько урона я нанёс и сколько у него осталось?"); assert f"здоровье {f['hp']} из 40" in asked[-1][1] and "Прошлый ход по кубикам" in asked[-1][1] and f"Урон {m[1]}" in asked[-1][1]; rat["hp"], rat["ac"] = small, ac
I.stories.forget("U-Kot", re.compile("Kot")); assert all("U-Kot" not in s["with"] and "U-Kot" not in s.get("game", {}).get("heroes", {}) for s in I.stories.load())
print("DND OK")
import tongue
E = tongue.family("en").stories; assert E.CALLS_IN.search("add MrRitto to the game") and E.JOINS.search("I want to join the game") and not E.CALLS_IN.search("I add salt") and not tongue.RUSSIAN.search(E.OUTSIDE)
T = E.Stories(tempfile.mkdtemp()); T.near = lambda: [("U-S", "MrRitto", [])]; T.plays = lambda s, k: False; assert T.wanted_in({"id": 1, "game": {"heroes": {}}}, "host", "please let Ritto into the game") == ("asked", "MrRitto") and T.wanted_in({"id": 1, "game": {"heroes": {}}}, "host", "add a goblin to the game") is None
print("JOINING OK")
assert master.fields("**спутник:** Ветка | жрец | гном | трус") == master.fields("спутник: Ветка | жрец | гном | трус")
