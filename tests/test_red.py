"""Checks the rules of the dark future and its master without any model, on the made-up numbers of numbers_example.txt: so it says the same on every computer."""
import standin
import collections, copy, json, os, pathlib, random, re, shutil, sys, tempfile, types
os.environ["SOULKIT_OWN_NUMBERS_OFF"] = "1"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import dnd, live, master, mind, papers, red, stories, street, tongue

E = tongue.family("en")
# --- the tables
assert len(red.CLASSES) == 10 and len(red.MONSTERS) == 17 and len(red.WEAPONS) > 20 and len(red.WARE) > 25 and len(red.FORMS) == 13 and set(red.OWN) == set(red.CLASSES)
for c in red.CLASSES.values():
    assert all(w.strip() in red.WEAPONS for w in c["weapons"].split(",")) and c["armour"] in red.ARMOUR and all(w.strip() in red.WARE for w in c["ware"].split(",") if w.strip()) and all(s.split(":")[0].strip() in red.SKILLS for s in c["skills"].split(",")), c
    assert all(len(x.split()) == 10 for x in red.N["stats"][c["id"]][0].split(";")), c
for m in red.MONSTERS.values():
    assert len(m["sp"].split()) == 2 and len(m["mind"].split()) == 4 and all(len(h.split()) == 4 and (h.split()[0] == "melee" or h.split()[0] in red.N["ranges"]) and red.cast(h.split()[2]) for h in m["hits"].split(";")), m
for w in red.WEAPONS.values(): assert w["skill"] in red.SKILLS and (w["group"] == "melee" or red.reach(w["group"], 2)) and int(w["times"]) and int(w["rounds"]) >= 0 and int(w["price"]) >= 0, w
for i in red.INJURIES.values(): assert i["does"] and int(i["dv"]) >= 0
for part in ("body", "head"): assert all(red.N[part][str(n)][0] in red.INJURIES for n in range(2, 13))
for m in (street, E.street):
    t = m.Turn.tales(); assert len(t) == 9 and all(x["title"] and x["hook"] and len(x["scenes"]) >= 2 and x["end"] and x["prize"] and int(re.search(r"\d+", x["prize"])[0]) <= m.Turn.CAP for x in t)
    assert [x["low"] for x in t].count(0) == 1 and all(any(x["low"] <= n <= x["high"] for x in t) for n in range(4, 11))
    r = red.rows("companions_en" if m.red.EN else "companions_ru"); assert len(r) == 9 and all(len(x) == 4 and x[1] in red.CLASSES for x in r) and set(m.red.LESSONS) == set(red.LESSONS) and len(red.LESSONS) == 20
assert red.numbers()["rules"] and red.form("рыжий лис")["id"] == "canine" and red.form("серый волк") and red.form("рысь")["id"] in ("cat", "big cat") and red.form("просто человек") is None and red.form("red fox")["id"] == "canine"
assert red.find("дробовик", red.WEAPONS.values()) and red.find("тяжёлым пистолетом", red.WEAPONS.values())["id"] == "heavy pistol"

# --- fixed dice
def dice(*those):
    line = list(those); dnd.die = lambda n: min(n, line.pop(0) if len(line) > 1 else line[0])
def table(kind="solo", look="", **more):
    g = red.begin(); g["heroes"]["k"] = red.hero("Рыжик", kind, look, **more); return g, g["heroes"]["k"]
def do(g, text, key="k"): T = red.Table(g); T.story = T.do(key, text); T.said = "\n".join(T.out); return T
def foes(g, *those, **more):
    g["foes"] = [{**red.Table(g).new(red.MONSTERS[i], red.MONSTERS[i]["ru"], False, 1), "far": 0, **more} for i in those]; g.update(round=1, acted=[])
    for n, f in enumerate(g["foes"]): f["name"] = f["of"] + (f" {n + 1}" if len(those) > 1 else "")
    return g["foes"][0]
random.seed(5); real = dnd.die
for k in red.CLASSES:
    for look in ("", "лис", "медведь", "дракон"):
        g, h = table(k, look); assert h["hp"] == h["max"] == red.health(h) and h["humanity"] > 0 and red.sheet(h) and h["sp"] and h["luck"] and all(h["skills"][red.WEAPONS[w]["skill"]] >= 4 for w in h["weapons"])
        assert not look or h["form"] and "Биоскульпт" in red.sheet(h)
g, h = table("solo"); assert h["hp"] == h["max"] and not red.Table(g).lone() == False and not h.get("double")

# a roll: ten goes up, one goes down, and one must be higher than the number
T = red.Table(g); dice(10, 7); assert T.roll() == (17, "10+7"); dice(1, 6); assert T.roll() == (-5, "1−6"); dice(5); assert T.roll()[0] == 5
b = red.bonus(h, "perception") if "perception" in red.SKILLS else 0
k = next(iter(h["skills"])); b = red.bonus(h, k); dice(red.DC["medium"] - b if 1 < red.DC["medium"] - b < 10 else 2)
T = do(g, f"проверка: {red.SKILLS[k]['ru']} | средне"); assert T.checked and ("Неудача" in T.said) == (red.DC["medium"] - b > 1)
# luck goes into the next throw and is spent
h["luck"] = 5; dice(5); T = do(g, f"проверка: {red.SKILLS[k]['ru']} | средне\nудача: 3"); assert "+3 удачи" in T.said and h["luck"] == 2; do(g, "удача: 2"); assert h["luck"] == 2
h["luck"] = 0; assert "кончилась" in do(g, "удача: 2").said

# armour: what goes through, and that it wears down
h["weapons"] = ["heavy pistol"]; f = foes(g, "guard"); sp, hp = f["sp"], f["hp"]; dice(5); T = do(g, "атака: тяжёлый пистолет | охранник")
assert f["hp"] < hp and f["sp"] < sp and red.left(h, "heavy pistol") == int(red.WEAPONS["heavy pistol"]["rounds"]) - 2 and g["round"] == 2 and "броня взяла" in T.said, T.said
# in the head twice as much, one shot only, and much harder
g, h = table(); h["weapons"] = ["heavy pistol"]; f = foes(g, "guard"); dice(9); T = do(g, "атака: тяжёлый пистолет | охранник | в голову"); assert "в голову" in T.said and red.left(h, "heavy pistol") == int(red.WEAPONS["heavy pistol"]["rounds"]) - 1 and f"−{red.NUM['aim'][0]}" in T.said, T.said
# two sixes: an injury and more harm; a leg makes him slow
g, h = table(); f = foes(g, "officer"); dice(6); T = do(g, "атака: тяжёлый пистолет | офицер"); assert "тяжёлая травма" in T.said and f.get("injuries") or f["hp"] <= 0 or not g["foes"], T.said
# bursts and suppression
g, h = table(); h["weapons"] = ["assault rifle"]; f = foes(g, "officer", far=1); f["hp"] = f["max"] = 200; dice(9); T = do(g, "атака: штурмовая винтовка | офицер | очередь"); assert "очередь" in T.said and "урон х" in T.said and red.left(h, "assault rifle") == int(red.WEAPONS["assault rifle"]["rounds"]) - red.NUM["burst"][0], T.said
g["acted"] = []; T = do(g, "атака: штурмовая винтовка | офицер") if h["injuries"] else None; assert not T or "двух рук" in T.said; h.update(injuries=[], hp=h["max"], on={}); f["injuries"] = []; h["rounds"].clear(); g["acted"] = []; dice(8, 5); T = do(g, "атака: штурмовая винтовка | офицер | подавление"); assert "прижимает" in T.said and red.left(h, "assault rifle") == int(red.WEAPONS["assault rifle"]["rounds"]) - red.NUM["burst"][0], T.said
h["rounds"]["assault rifle"] = 0; T = do(g, "атака: штурмовая винтовка | офицер"); assert "перезарядку" in T.said and red.left(h, "assault rifle") == int(red.WEAPONS["assault rifle"]["rounds"])
# one move and one action
g, h = table(); h["weapons"] = ["heavy pistol", "sword"]; f = foes(g, "turret", far=1); f["hp"] = f["max"] = 200; dice(4); T = do(g, "умение: укрыться | машина\nатака: тяжёлый пистолет | турель\nатака: катана | турель\nумение: подойти"); assert "прячется" in T.said and T.said.count("тяжёлый пистолет →") == 2 and "катана →" not in T.said and "больше не успевает" in T.said + "".join(T.notes) or "уже потрачено" in T.said, T.said
# cover takes the bullets, and somebody may walk around it
g, h = table(); T = red.Table(g); T.hide(h); c = h["on"]["cover"]["hp"]; f = foes(g, "turret"); T.g = g; dice(9); T.bite(f, red.MONSTERS["turret"], h, ["smg", "11", "3d6", "1"]); assert h["hp"] == h["max"] and (not h["on"].get("cover") or h["on"]["cover"]["hp"] < c)
f = foes(g, "thug", far=1); red.Table.hide(f); dice(5); T = do(g, "умение: обойти укрытие | громила"); assert "больше не за укрытием" in T.said and not f["on"].get("cover") or f["on"].get("cover")
# a blade meets half the armour, and one must come near
g, h = table(); h["weapons"] = ["sword"]; f = foes(g, "guard", far=1); f["hp"] = f["max"] = 90; dice(9, 9, 1, 5); T = do(g, "атака: катана | охранник"); assert f["far"] == 0 and "катана" in T.said, T.said
f["far"] = 2; dice(5); T = do(g, "атака: катана | охранник"); assert "бежит изо всех сил" in T.said and f["far"] <= 1
g, h = table(); f = foes(g, "thug", far=1); dice(4); T = do(g, "умение: пропустить ход"); assert "подбегает" in T.said and f["far"] == 0 or f["far"] == 1 and "бежит" in T.said or f["far"] == 0, T.said  # he does not waste his bullets from afar
# grenades: spent, and everybody near is hit
g, h = table(); h["items"]["grenade"] = 1; foes(g, "thug", "thug"); dice(9, 9, 4); T = do(g, "умение: граната | громила 1"); assert "взрыв" in T.said and T.said.count("Урон") >= 1 and h["items"]["grenade"] == 0; T = do(g, "умение: граната"); assert "гранат не осталось" in T.said, T.said
# the brink: he still acts, then drops; the fight is lost, and nobody dies
g, h = table(); foes(g, "turret"); h["hp"] = 0; dice(10, 4); T = do(g, "атака: тяжёлый пистолет | турель"); assert "Падает без сознания" in T.said and g.get("ended") == "lost" and h["hp"] == h["max"] // 2 and h["gold"] == 0 and not h.get("dead") and not h.get("out"), T.said
g, h = table(); g["deadly"] = True; foes(g, "turret"); h["hp"] = 0; dice(10, 4); T = do(g, "атака: тяжёлый пистолет | турель"); assert h["dead"] and "Погибает" in T.said, T.said
g, h = table(); foes(g, "turret"); h["hp"] = 0; dice(2); T = do(g, "умение: первая помощь"); assert "Держится" in T.said and h.get("edge"), T.said
# healing and rest
g, h = table(); h["hp"] = 5; h["items"]["potion"] = 1; T = do(g, "умение: инъектор"); assert h["hp"] > 5 and not h["items"]["potion"]; assert "не осталось" in do(g, "умение: инъектор").said
h["injuries"] = [{"id": min((k for k, i in red.INJURIES.items() if int(i["dv"])), key=lambda k: int(red.INJURIES[k]["dv"]))}]; dice(10, 9); T = do(g, "умение: первая помощь"); assert h["injuries"][0]["tied"] and "перевязано" in red.sheet(h)
h["sp"], h["rounds"] = 1, {"heavy pistol": 0}; T = do(g, "отдых: короткий"); assert h["sp"] == 1 and not h["rounds"]; T = do(g, "отдых: логово"); assert h["hp"] == h["max"] and h["sp"] == red.stops(h) and not h["injuries"]; assert "не успеть" in do(g, "отдых: логово").said
# every role has something of its own, and nobody else can do it
for k, a in red.OWN.items():
    g, h = table(k); dice(8); T = do(g, f"умение: {red.ABLE[a]}" + (" | урон" if a == "sense" else "")); assert "так не умеет" not in T.said and (T.said or T.notes), (k, T.said)
g, h = table("media"); assert "другая роль" in do(g, "умение: взлом").said and "Выгода" in " ".join(do(g, "умение: слухи").notes) and "уже было" in do(g, "умение: слухи").said
g, h = table("netrunner"); f = foes(g, "drone", far=1); dice(6); T = do(g, "умение: взлом | дрон"); assert "замирает" in T.said and "hacked" in f["on"] and "мигает" in T.said, T.said
T = do(g, "умение: взлом | дрон"); assert "отключается совсем" in T.said and g["ended"] == "won"; f = foes(g, "thug"); assert "только машину" in do(g, "умение: взлом | громила").said
g, h = table("lawman"); f = foes(g, "turret", far=1); dice(5); T = do(g, "умение: подкрепление"); assert "едут" in T.said and "Патрульные" in T.said and "уже вызывали" in do(g, "умение: подкрепление").said, T.said
g, h = table("nomad"); foes(g, "cyberpsycho"); T = do(g, "умение: машина"); assert g["ended"] == "fled" and not g["foes"]
g, h = table("tech"); h["sp"] = 2; dice(9); do(g, "умение: починка"); assert h["sp"] == red.stops(h)
# somebody looks away first; the wounded run
g, h = table(); f = foes(g, "thug", "thug"); dice(9, 2, 5); T = do(g, "умение: взгляд | громила 1"); assert "бросает драку" in T.said and len(g["foes"]) == 1 and g["met"][-1]["fate"] == "gone", T.said
g["foes"][0]["hp"] = 1; g["acted"] = []; dice(9); T = do(g, "умение: пропустить ход"); assert "убегает" in T.said and g["ended"] == "won"
assert "не напугать" in (foes(g, "drone") and do(g, "умение: взгляд | дрон")).said
# talk ends a fight
f = foes(g, "thug"); f["hp"] = 5; dice(9); T = do(g, "проверка: убеждение | средне"); assert g["ended"] == "peace", T.said
# shopping
g, h = table(); h["gold"] = 5000; n = len(h["weapons"]); T = do(g, "купить: дробовик"); assert "дробовик" in T.said and h["gold"] < 5000 and "shotgun" in h["weapons"] and "уже есть" in do(g, "купить: дробовик").said, T.said
hum = h["humanity"]; h["gold"] = 9000; w = next(w for w in red.WARE.values() if w["id"] not in h["ware"] and w["price"] != "0" and w["loss"] not in ("0", "")); dice(1); T = do(g, f"купить: {w['ru']}"); assert w["id"] in h["ware"] and h["humanity"] < hum, T.said
h["humanity"] = 1; w = red.FORMS["bear"]; h["gold"] = 90000; T = do(g, f"купить: {w['ru']}"); assert "Сначала терапия" in T.said or h.get("form"); T = do(g, "купить: терапия"); assert h["humanity"] > 1
h["gold"] = 0; assert "стоит" in do(g, "купить: граната").said; assert any("в продаже нет" in x for x in do(g, "купить: танк").notes)
foes(g, "thug"); assert "магазин подождёт" in do(g, "купить: граната").said
# growing: two skills a job, a rank every second one
g, h = table(); s = dict(h["skills"]); T = red.Table(g); T.grow(); assert sum(h["skills"].values()) == sum(s.values()) + 2 and h["level"] == 4; T.grow(); assert h["level"] == 5
for _ in range(40): T.grow()
assert h["level"] == red.TOP and max(h["skills"].values()) <= 10
# enemies come within measure; one hero meets few
random.seed(3); dnd.die = real
g, h = table(); T = do(g, "враги: киберпсих x4"); assert len(g["foes"]) <= 1; g, h = table(); do(g, "появляется: дрон x2"); assert len(g["waiting"]) == 2 and not g["foes"]; do(g, "замена: дрон 1 | крыса"); assert any(x["id"] == "rat" for x in g["waiting"]); do(g, "бой"); assert g["foes"] or g.get("ended")
# searching
g, h = table(); f = foes(g, "thug"); f["hp"] = 1; f["sp"] = 0; dice(9); T = do(g, "атака: тяжёлый пистолет | громила"); assert g["ended"] == "won"; T = do(g, "обыск: все"); assert "Находит" in T.said or "ничего нет" in T.said, T.said

# --- thousands of fights with honest dice: a hero who keeps his head wins nearly always, but not without a scratch
def fight(mates, jobs):
    g, roles = red.begin(), list(red.CLASSES)
    for i in range(mates + 1): g["heroes"]["k" if not i else f"npc{i}"] = {**red.hero(f"Г{i}", random.choice(roles)), **({"npc": "x"} if i else {})}
    for _ in range(jobs): red.Table(g).grow()
    b, most = red.worth(g); m = random.choice([m for m in red.MONSTERS.values() if int(m["xp"]) <= 2 * b]); text = f"враги: {m['ru']} x{min(most, max(1, b // int(m['xp'])))}"
    for r in range(80):
        do(g, text); h = g["heroes"]["k"]
        if g.get("ended"): return g["ended"], r, min(x["hp"] / x["max"] for x in g["heroes"].values())
        T = red.Table(g); T.left = {"a": 1, "m": 1}
        text = "ничего" if h.get("out") else "умение: инъектор" if h["hp"] * 3 < h["max"] and h["items"].get("potion") else "\n".join(("атака: " if v == "attack" else "умение: ") + x for v, x in T.idea(h))
    return "never", 80, 0
dnd.die = real; random.seed(11); dnd.luck.seed(11) if hasattr(dnd.luck, "seed") else None
for mates in (0, 1, 3):
    those = [fight(mates, j) for j in (0, 8) for _ in range(150)]; won = sum(x[0] == "won" for x in those) / len(those); long = sum(x[1] for x in those) / len(those)
    assert .85 <= won and long < 9 and not any(x[0] == "never" for x in those), (mates, won, long, collections.Counter(x[0] for x in those))
print("RED RULES OK")

# --- when it begins
for m, yes, no in ((master, ("давай поиграем в киберпанк", "хочу в Cyberpunk RED!", "продолжим киберпанк", "новая игра киберпанк", "сыграем в кибер-панк?"), ("ты знаешь киберпанк?", "не хочу играть в киберпанк", "киберпанк это круто", "я вчера играл в киберпанк")),
                   (E.master, ("let's play cyberpunk", "I want to play Cyberpunk RED", "new cyberpunk game"), ("do you know cyberpunk?", "I played cyberpunk yesterday"))):
    for t in yes: assert m.calls(t) and m.which(t) == "red", t
    for t in no: assert not m.calls(t), t
assert master.which("поиграем в D&D") == "dnd" and master.which("поиграем") == "" and set(master.GAMES) == {"dnd", "red"} and E.master.GAMES["red"].R is E.red

# --- the whole way, with a mind made of paper
home, root = pathlib.Path(tempfile.mkdtemp()), pathlib.Path(__file__).resolve().parents[1]
shutil.copy(root / "config.json", home); (home / "soul.md").write_text("Ты мышка.")
I = mind.Soul("ollama", home); kot, mila = (types.SimpleNamespace(name=n, uid=f"U-{n}", host=False) for n in ("Kot", "Mila")); asked, answers = [], {}
def paper(cfg, system, messages, exact, trace):
    kind = "hero" if "создаёт героя" in system else "mates" if "Придумай выдуманных" in system else "who" if "нападает на того" in system else "referee" if "Ты судья" in system else "tale" if "Придумай короткий заказ" in system else "said"
    asked.append((kind, system, messages[-1]["content"])); yield answers.get(kind, "Неон гудит. Что делаешь?")
mind.MINDS["ollama"] = paper
def say(who, text): asked.clear(); return "".join(I.say(f"[2026-12-29 10:00:00, текстом, {who.name}] {text}", who))
now = lambda: I.stories.now()["game"]
def put(**k): g = now(); g.update(k); I.stories.change(I.stories.now()["id"], game=g)
dice(5)
out = say(kot, "ты водишь киберпанк?"); assert not I.stories.now() and "Давай поиграем в киберпанк" in asked[-1][1]
out = say(kot, "давай поиграем в киберпанк!"); assert "• соло:" in out and "Cyberpunk RED" in asked[-1][1] and "Dungeons" not in asked[-1][1] and now()["system"] == "red"
answers["hero"] = "имя: Рыжик\nкласс: соло\nоблик: рыжий лис\nоружие: дробовик\nспутники: 2 искин\nприключение: любое"; answers["mates"] = "спутник: Байт | нетраннер | маленький дрон | учится шутить\nспутник: Мята | медтехник | зайка | ворчит"
out = say(kot, "Рыжик, лис, соло, с дробовиком, возьму искина"); g = now(); assert len(g["heroes"]) == 3 and "соло, ранг 4 (рыжий лис)" in out and "Байт, нетраннер" in out and g["heroes"]["U-Kot"]["weapons"][0] == "shotgun" and g["heroes"]["U-Kot"]["form"] == "canine" and g["tale"], out
s = asked[-1][1]; assert "Найт-Сити" in s and "Киберпсихоз" in s and "Приключение начинается сейчас" in s and "4 ранга" in s and I.stories.now()["title"].startswith("Киберпанк: ") and "{" not in s, s[-900:]
answers["referee"] = "враги: уличный громила x2 | Пончик\nумение: укрыться | машина\nатака: дробовик"; out = say(kot, "прячусь за машину и стреляю в Пончика!"); r = next(a for a in asked if a[0] == "referee")
assert "Инициатива" in out and "дробовик →" in out and "{" not in r[1] and "терапия" in r[1] and "Умения: укрыться" in r[2] and "эдди 100" in r[2] and "Dungeons" not in r[1], out
assert any(x in out for x in ("Байт,", "Мята,")), out  # the crew has acted
put(foes=[], round=0); answers["referee"] = "вопрос: что такое броня"; say(kot, "а что делает броня?"); assert "Правила:" in asked[-1][1] and "Броня отнимает" in asked[-1][1] and "Навыки:" in asked[-1][1]
g = now(); g["heroes"]["U-Kot"]["gold"] = 900; put(**g); answers["referee"] = "купить: граната"; out = say(kot, "куплю гранату"); assert "покупает: граната" in out and now()["heroes"]["U-Kot"]["items"]["grenade"] >= 1
out = say(kot, "покажи мой лист"); assert "Хром:" in out and "человечность" in out
# the other game waits its turn, and comes back
answers["hero"] = "ничего"; answers["referee"] = "ничего"; say(kot, "давай поиграем в D&D"); assert now()["system"] == "dnd" and "Dungeons & Dragons" in asked[-1][1]; say(kot, "продолжим киберпанк"); assert now()["system"] == "red" and now()["heroes"]["U-Kot"]["name"] == "Рыжик"
# the job is done
g = now(); g["scene"] = len(g["tale"]["scenes"]); put(**g); gold = now()["heroes"]["U-Kot"]["gold"]; answers["referee"] = "финал"; out = say(kot, "отдаю кота!"); g = now(); assert g["tale"] is None and "Награда: эдди" in out and g["heroes"]["U-Kot"]["gold"] > gold and "лучше" in out and g["heroes"]["U-Kot"]["jobs"] == 1, out
answers.update(referee="приключение: поезд", tale="название: Ночной поезд\nзавязка: Поезд пропал.\nсцена: вокзал\nсцена: вагон\nсцена: депо\nфинал: находят\nнаграда: 700 эдди и фонарь"); say(kot, "хочу про поезд"); assert now()["tale"]["title"] == "Ночной поезд" and "от 300 до 2000" in next(a[1] for a in asked if a[0] == "tale")
# a note of the story puts finds into the bag, but no money and no weapons
g = now(); assert master.finds(g, "Рыжик", "ржавый ключ") and not master.finds(g, "Рыжик", "300 эдди") and not master.finds(g, "Рыжик", "дробовик") and "Cyberpunk RED" in master.note(g) and "дробовик" in master.note(g)
# a beginner: the small job, hints, two companions, and a turn taken back
for said, deadly in (("я Кот, соло, играю один", False), ("я Кот, соло, один, играем насмерть", True), ("я Кот, соло, один, но чтобы не умереть, не насмерть", False)):
    T = street.Turn({"game": red.begin(), "title": ""}, "k", lambda kind, *a: "имя: Кот\nкласс: соло\nспутники: нет\nнасмерть: да" if kind == "hero" else "", lambda k: k); T.play(said); assert T.g["heroes"] and T.g["deadly"] == deadly, said
T = street.Turn({"game": red.begin()}, "k", lambda *a: "", lambda k: k); T.g["heroes"]["k"] = red.hero("Кот", "solo"); assert sorted(T.hire("2, Рельс и Док Мята")) == ["Док Мята", "Рельс"] and {h["class"] for h in T.g["heroes"].values()} == {"solo", "medtech"}
say(kot, "стоп игра"); answers.update(hero="имя: Мила\nкласс: техник", referee="ничего", mates="ничего"); say(mila, "научи меня играть в киберпанк"); out = say(mila, "Мила, техник"); g = now(); assert g["tale"]["title"] == "Лапша и лампочки" and g["learn"] == ["U-Mila"] and "Подсказка новичку" in out and sum(bool(h.get("npc")) for h in g["heroes"].values()) == 2 and "играет впервые" in asked[-1][1], out
for t in (street, E.street):
    T = t.Turn({"game": copy.deepcopy(g)}, "U-Mila", None, lambda k: "Mila"); f = red.Table(T.g); h = T.g["heroes"]["U-Mila"]
    T.g["taught"] = {"U-Mila": ["shop"]}
    assert all(k in red.LESSONS for k, _ in T.needed(f, h, True)) and set(red.LESSONS) - {k for k, _ in T.needed(f, h, True)} == {"start", "grow", "table"}
before = copy.deepcopy(now()["heroes"]); answers["referee"] = "враги: крыса\nатака: пистолет"; say(mila, "стреляю в крысу"); assert now()["heroes"] != before or now()["foes"] or now().get("met"); out = say(mila, "верни ход"); assert "Ход возвращён" in out and now()["heroes"] == before
# what the console says
import contextlib, io
o = io.StringIO(); g = now(); foes(g, "officer", hp=200, max=200); g["foes"][0]["name"] = "Борис"; put(**g); answers["referee"] = "атака: пистолет | Борис"
with contextlib.redirect_stdout(o): say(mila, "бью Бориса")
assert "броня" in o.getvalue() and "кубики: " in o.getvalue() and "враг, броня" in o.getvalue(), o.getvalue()

# --- the notes (F4) know this game too
file = home / "stories.json"; P = papers.Papers(home); doc = P.read(file); n = next(i for i, x in enumerate(doc) if x.get("on")); K = (n, "game", "heroes", "U-Mila")
def change(path, new): d = P.read(file); P.put(file, path, papers.get(d, path), new); return papers.get(P.read(file), path[:-1])
assert change((*K, "gold"), 777)["gold"] == 777 and change((*K, "level"), 7)["level"] == 7 and change((*K, "humanity"), 20)["humanity"] == 20 and change((*K, "skills", "handgun" if "handgun" in red.SKILLS else next(iter(doc[n]["game"]["heroes"]["U-Mila"]["skills"]))), 9)
h = change((*K, "armour"), next(a["ru"] for a in red.ARMOUR.values() if int(a["sp"]) > 12)); assert h["sp"] == red.stops(h) == h["head"] > 12; change((*K, "class"), "нетраннер"); h = P.read(file)[n]["game"]["heroes"]["U-Mila"]; assert h["class"] == "netrunner" and h["gold"] == 777
for path, new in (((*K, "gold"), -5), ((*K, "level"), 2), ((*K, "class"), "волшебник"), ((*K, "abilities", "ref"), 40)):
    try: change(path, new); raise SystemExit(f"{path} = {new} was let through")
    except papers.Refused: pass
D = papers.Desk([home], lambda job: job(), None, None)
rows = [D.row(file, (*K, k), k, v) for k, v in h.items() if k in papers.RED]; assert any("нетраннер" in r.text for r in rows) and all("None" not in r.text for r in rows)
assert papers.titled("sp", red) == "броня на теле" and papers.titled("gold") == "золото" and papers.titled("gold", red) == "эдди" and papers.titled("first aid", red) == "первая помощь"
print("RED OK")
