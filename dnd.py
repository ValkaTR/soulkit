"""The rules of Dungeons & Dragons (2024, levels 1 to 5), counted by the program: honest dice, health, spells, fights. Nothing here knows how to tell a story; see master.py for that.

Table(g) plays with g, a plain dict that lives in stories.json. do(key, text) carries out what the referee understood, line by line; what happened stands in out, ready to be shown.
The numbers live in games/dnd/*.txt. They come from the System Reference Document 5.2.1, see games/README.md.

There is no map: an enemy is near or far. One message of a player is his whole turn: an action and a bonus action. When everybody has acted, the enemies do.
The rules are made for four heroes. One alone has twice the health and lighter fights, and a lone rogue needs no friend to strike from the shadow: without that he would lose every second fight (tried out, see tests/test_dnd.py).
Imagined companions are heroes like the others, with "npc": what they are like. They act by themselves after the players, as mates() decides, or as they were asked to.
What helps by itself does so without a question: the spell Shield, the rogue's dodge, the spare hit dice of a short rest."""
import pathlib, random, re

DATA, EN = pathlib.Path(__file__).resolve().parent / "games" / "dnd", "страна".isascii()
ABILITIES = "str", "dex", "con", "int", "wis", "cha"
SHORT = {"str": "СИЛ", "dex": "ЛОВ", "con": "ТЕЛ", "int": "ИНТ", "wis": "МДР", "cha": "ХАР"}
KINDS = {"piercing": "колющий", "slashing": "рубящий", "bludgeoning": "дробящий", "fire": "огонь", "cold": "холод", "lightning": "молния", "thunder": "звук", "acid": "кислота", "poison": "яд",
         "necrotic": "тьма", "radiant": "свет", "psychic": "разум", "force": "магия"}
DC = {"easy": 10, "medium": 15, "hard": 20, "very": 25}
FULL = {1: [2], 2: [3], 3: [4, 2], 4: [4, 3], 5: [4, 3, 2]}  # spell slots
HALF = {1: [2], 2: [2], 3: [3], 4: [3], 5: [4, 2]}
ALONE, PARTY = [0, 50, 100, 150, 250, 500], [0, 100, 200, 400, 500, 1100]  # experience worth of one fight for each hero, by level: "low" for one hero, "high" for several
TOP = 5
MONEY = "золота"
SKIPS = {"held": "не может шевельнуться", "asleep": "спит", "drowsy": "засыпает на ходу", "laughing": "хохочет и не может встать", "charmed": "стоит и смотрит на узор", "fleeing": "в страхе бежит прочь", "turned": "в ужасе от святого света", "stopped": "подчиняется приказу"}
MARKS = {"webbed": "в путах", "lit": "светится", "prone": "лежит", "marked": "в луче света"}
WAKES = "asleep", "drowsy", "charmed", "turned"  # damage ends these
AGAIN = "held", "laughing", "fleeing"  # these are saved against every turn
BUFFS = {"guidance": "указание", "mage_armor": "доспехи мага", "heroism": "героизм", "bless": "благословение", "faith": "щит веры", "mark": "метка охотника", "mirror": "двойники", "invisible": "невидимость", "weapon": "духовное оружие",
         "aid": "подмога", "traceless": "бесследность", "fly": "полёт", "haste": "ускорение", "guardians": "духовные стражи", "shield": "щит", "hidden": "спрятался", "dodge": "уклоняется", "webbed": "в паутине", "prone": "сбит с ног", "inspired": "воодушевление"}
STAY = "mage_armor", "aid", "invisible", "traceless", "fly", "inspired"  # the others end with the fight
ABLE = {"second_wind": "второе дыхание", "surge": "всплеск действий", "aim": "прицелиться", "hide": "спрятаться", "disengage": "отход", "dodge": "уклонение", "flee": "бегство", "inspire": "воодушевление", "spark": "божественная искра",
        "turn": "изгнание нежити", "preserve": "сохранение жизни", "potion": "зелье лечения", "free": "вырваться", "help": "помощь", "wait": "пропустить ход"}
VERBS = {"проверка": "check", "атака": "attack", "магия": "spell", "умение": "able", "враги": "foes", "отдых": "rest", "предмет": "item", "золото": "gold", "дальше": "next", "финал": "end", "приключение": "tale", "мир": "peace", "спутник": "mate", "позвать": "hire", "отпустить": "dismiss", "вопрос": "ask", "появляется": "place", "бой": "fight", "обыск": "search", "замена": "swap"}
FIRST = {"place": 0, "foes": 0, "fight": 0, "surge": 1, "aim": 2}
TALK = "persuasion", "intimidation", "deception", "performance", "animals"
luck = random.SystemRandom()


def die(n):
    return luck.randint(1, n)


def rows(name):
    return [[x.strip() for x in l.split("|")] for l in (DATA / f"{name}.txt").read_text().splitlines() if l.strip() and not l.startswith(("#", "=="))]


def ids(name, keys):
    out = {}
    for r in rows(name):
        r = dict(zip(keys, r))
        out[r.get("id") or r["en"].lower()] = {**r, "id": r.get("id") or r["en"].lower()}
    return out


SKILLS = ids("skills", ("id", "of", "en", "ru"))
WEAPONS = ids("weapons", ("en", "ru", "dice", "kind", "props", "mastery", "sort"))
MONSTERS = ids("monsters", ("en", "ru", "sort", "ac", "hp", "init", "xp", "saves", "hits", "traits"))
SPELLS = ids("spells", ("en", "ru", "level", "who", "time", "does", "about_en", "about_ru"))
CLASSES = ids("classes", ("id", "en", "ru", "die", "saves", "abilities", "skills", "armour", "weapons", "able", "about_en", "about_ru"))
LESSONS = {r[0]: r[1] for r in rows(f"lessons_{'en' if EN else 'ru'}")}
CASTS = {"wizard": "int", "cleric": "wis", "ranger": "wis", "bard": "cha"}
MAIN = {"fighter": "str", "rogue": "dex", "ranger": "dex", **{k: v for k, v in CASTS.items() if k != "ranger"}}


def name(x):
    return x["en"] if EN else x["ru"]


def plain(t):
    return re.sub(r"[^\w']+", " ", str(t).casefold().replace("ё", "е").replace("’", "'")).strip()


def words(t):
    return [w for w in plain(t).split() if len(w) > 2 or w.isdigit()]


def same(a, b):
    """Whether two words differ only by their endings."""
    n, less = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b))), min(len(a), len(b))
    return a == b or n >= 5 or n >= max(3, less - (0 if a.isascii() and less < 5 else 1))


def shared(own, said):
    """How many words of the first are also in the second."""
    return sum(any(same(a, b) for b in said) for a in own)


def find(text, items):
    """The one of these things that is meant, or None. In either language, whatever the ending."""
    said, best = plain(text), (0, None)
    for x in items:
        for n in (x.get("en", ""), x.get("ru", ""), x.get("name", "")):
            if n and plain(n) == said:
                return x
            if n and (own := words(n)) and (met := shared(own, words(said))):
                score = met / len(own) + met / 10
                if score > best[0] and met * 2 >= len(own):
                    best = score, x
    return best[1]


def named(text, monsters=None):
    """The kinds of enemies that are called by their full name in these words, as «скелет x 1»."""
    said, out = re.findall(r"[\w-]+", text.casefold()), []
    split = lambda m: re.findall(r"[\w-]+", name(m).casefold())
    like = lambda own, w: w.startswith(own[:-2] if len(own) > 7 else own[:-1] if len(own) > 4 or own[-1] == "ь" else own) and len(w) <= len(own) + 2
    for m in sorted((monsters or MONSTERS).values(), key=lambda m: -len(name(m))):
        if all(any(like(own, w) for w in said) for own in split(m)) and not any(like(a, b) for o in out for a in split(m) for b in split(o)):
            out.append(m)
    n = next((n for p, n in ((r"\b(?:2|дв\w{1,2}|two)\b", 2), (r"\b(?:3|тр[иёе]\w?|three)\b", 3), (r"\b(?:4|четыр\w+|four)\b", 4)) if re.search(p, text, re.I)), 1)
    return ", ".join(f"{name(m)} x {n}" for m in out[:2])


def cast(dice, crit=False):
    """Roll "2d6+3", or a plain number. A critical hit doubles the dice, not what is added."""
    n = 0
    for sign, many, sides, flat in re.findall(r"([+-]?)(?:(\d+)d(\d+)|(\d+))", str(dice)):
        x = sum(die(int(sides)) for _ in range(int(many) * (2 if crit else 1))) if sides else int(flat)
        n += -x if sign == "-" else x
    return max(n, 0)


def more(dice, add, times):
    """2d6 with 1d6 more, so many times."""
    if not times or not add:
        return dice
    a, b = re.match(r"(\d+)d(\d+)", dice), re.match(r"(\d+)d(\d+)", add)
    return f"{int(a[1]) + times * int(b[1])}d{a[2]}{dice[a.end():]}" if a and b else dice


def written(dice):
    return re.sub(r"(?<=\d)d(?=\d)", "к", str(dice))


def signed(n):
    return f"+{n}" if n >= 0 else f"−{-n}"


def usual(dice):
    """What such a throw gives on the average: the health of an ordinary one."""
    a, b, add = re.match(r"(\d+)d(\d+)([+-]\d+)?", dice).groups()
    return max(1, int(a) * (int(b) + 1) // 2 + int(add or 0))


def become(f, m, others=()):
    """An enemy is another kind from now on. He stays as wounded as he was, and keeps a name of his own and what he carries."""
    whole, old = usual(m["hp"]), f.get("max") or 1
    if f["of"] in (MONSTERS[f["id"]]["en"], MONSTERS[f["id"]]["ru"]):
        taken = {x["name"] for x in others if x is not f}
        f["of"] = name(m)
        f["name"] = next(n for i in range(99) if (n := name(m) + (f" {i + 1}" if i else "")) not in taken)
    f.update(id=m["id"], max=whole, hp=0 if f["hp"] <= 0 else max(1, round(whole * f["hp"] / old)))
    f.pop("weak", None)


def about(m):
    """One line about a kind of enemies."""
    return f"защита {m['ac']}, удар " + "; ".join(("2 раза по " if "x2" in h else "") + written(dice[0]) + (" издали" if "ranged" in h else "") for h in m["hits"].split(";") if (dice := re.search(r"\d+d\d+(?:[+-]\d+)?", h)))


def players(g):
    return {k: h for k, h in g["heroes"].items() if not h.get("npc")}


def worth(g):
    """How much experience the enemies of one fight may be worth, and how many they may be. With companions the fights stay easy to follow."""
    those = [h for h in g["heroes"].values() if not h.get("dead") and not h.get("away")]
    level, easy = max((h["level"] for h in those), default=1), len(those) == 1 or any(h.get("npc") for h in those)
    return sum((ALONE if easy else PARTY)[h["level"]] for h in those), 1 + level if len(those) == 1 else len(those) + 1 if easy else 2 * len(those) + 1


def begin():
    return {"system": "dnd", "heroes": {}, "foes": [], "round": 0, "acted": [], "deadly": False, "scene": 0, "tale": None, "played": [], "rested": []}


def hero(called, kind, look="", arms=""):
    """A new hero of the first level. arms: weapons and shield the player has asked for."""
    c = CLASSES[kind]
    h = {"name": called, "look": look, "class": kind, "level": 1, "abilities": dict(zip(ABILITIES, map(int, c["abilities"].split()))), "skills": c["skills"].split(), "weapons": [w.strip().lower() for w in c["weapons"].split(",")],
         "armour": c["armour"], "on": {}, "used": {}, "items": {"potion": 1}, "things": [], "gold": 10, "temp": 0}
    asked = [w for part in re.split(r"[,;]| и ", arms) if (w := find(part, WEAPONS.values()))]
    if asked := [w["id"] for w in asked if w["sort"] == "simple" and kind != "wizard" or kind in ("fighter", "ranger") or w["id"] in h["weapons"] or kind == "wizard" and w["sort"] == "simple" or kind == "rogue" and re.search("finesse|light", w["props"])]:
        h["weapons"] = list(dict.fromkeys([*asked, *h["weapons"]]))[:4]
    if re.search(r"\bщит", arms, re.I) and kind in ("fighter", "ranger", "cleric"):
        h["shield"] = True
        if "two" in WEAPONS[h["weapons"][0]]["props"] and kind == "fighter":
            h["weapons"] = ["longsword", *h["weapons"][1:]]
    if "shield" in c["armour"]:
        h["shield"], h["armour"] = True, c["armour"].replace(" shield", "")
    h["max"] = h["hp"] = int(c["die"]) + mod(h, "con")
    h["slots"] = list(slots(h))
    return h


def mod(h, a):
    return (h["abilities"][a] - 10) // 2


def prof(h):
    return 3 if h["level"] >= 5 else 2


def slots(h):
    return (HALF if h["class"] == "ranger" else FULL).get(h["level"], []) if h["class"] in CASTS else []


def able(h, what):
    return any(a == what and h["level"] >= int(l) for a, l in (x.split(":") for x in CLASSES[h["class"]]["able"].split()))


def armour(h):
    _, base, most = h["armour"].rsplit(" ", 2)
    base, most = int(base), int(most)
    if h["on"].get("mage_armor") and h["class"] == "wizard":
        base = 13
    return base + min(mod(h, "dex"), most) + (2 if h.get("shield") else 0) + (1 if able(h, "defense") else 0) + (2 if h["on"].get("faith") else 0) + (2 if h["on"].get("haste") else 0) + (5 if h["on"].get("shield") else 0)


def known(h):
    """The spells a hero can cast. The program does not ask him to prepare them."""
    return [s for s in SPELLS.values() if h["class"] in CASTS and h["class"][0] in s["who"] and (s["level"] == "0" or int(s["level"]) <= len(slots(h)))]


def can(h):
    """What a hero can do besides hitting and spells."""
    out = [k for k in ("second_wind", "surge", "aim") if able(h, k)] + ["hide", "disengage", "dodge", "flee", "help", "wait"]
    out += ["inspire"] if able(h, "inspire") else []
    out += ["spark", "turn"] if able(h, "channel") else []
    out += ["preserve"] if able(h, "life") else []
    return out + (["free"] if h["on"].get("webbed") else []) + (["potion"] if h["items"].get("potion") else [])


def state(f):
    """How an enemy looks. His numbers stay with the program, as at any table."""
    how = "вне боя" if f["hp"] <= 0 else "без царапины" if f["hp"] >= f["max"] else "едва на ногах" if f["hp"] * 2 <= f["max"] else "есть раны"  # words that fit he, she and it
    return ", ".join([how, *([] if f["hp"] <= 0 else [w for k, w in {**SKIPS, **MARKS}.items() if k in f["on"]])])


def bonus(h, skill):
    x = SKILLS[skill]
    own = {s.strip("*"): s for s in h["skills"]}
    twice = skill in own and ("*" in own[skill] or able(h, "expert") and skill in ("persuasion", "performance") or able(h, "scholar") and skill == "arcana")
    return mod(h, x["of"]) + (prof(h) * (2 if twice else 1) if skill in own else 0)


def sheet(h):
    c = CLASSES[h["class"]]
    out = [f"{h['name']}: {name(c)}, уровень {h['level']}" + (f" ({h['look']})" if h["look"] else ""),
           f"Здоровье {h['hp']} из {h['max']}" + (f" и ещё {h['temp']} временных" if h["temp"] else "") + f", класс доспеха {armour(h)}",
           ", ".join(f"{SHORT[a]} {signed(mod(h, a))}" for a in ABILITIES),
           "Навыки: " + ", ".join(f"{name(SKILLS[s.strip('*')])} {signed(bonus(h, s.strip('*')))}" for s in h["skills"]),
           "Оружие: " + ", ".join(f"{name(WEAPONS[w])} ({written(WEAPONS[w]['dice'])})" for w in h["weapons"])]
    if h["class"] in CASTS:
        out.append("Заклинания без ячеек: " + (", ".join(name(s) for s in known(h) if s["level"] == "0") or "нет"))
        for i, n in enumerate(slots(h), 1):
            out.append(f"Круг {i}, ячеек {h['slots'][i - 1]} из {n}: " + ", ".join(name(s) for s in known(h) if s["level"] == str(i)))
    out.append("Умеет: " + ", ".join(ABLE[a] for a in can(h)))
    out.append(f"С собой: зелий лечения {h['items'].get('potion', 0)}, золота {h['gold']}" + "".join(f", {t}" for t in h["things"]))
    return "\n".join(out)


def where(f):
    return "поодаль" if f["far"] else "рядом"


def brief(h):
    """For the console."""
    return f"защита {armour(h)}, зелий {h['items'].get('potion', 0)}" + (f", ячейки {'/'.join(map(str, h['slots']))}" if h.get("slots") else "")


def brief_foe(f):
    return f"враг, защита {MONSTERS[f['id']]['ac']}, {where(f)}"


class Table:
    monsters, able, verbs, first, money = MONSTERS, ABLE, VERBS, FIRST, MONEY  # another game with rules has its own, see red.py
    become = staticmethod(become)

    def __init__(self, g):
        self.g, self.out, self.notes = g, [], []  # notes: only for the master
        self.late = []  # changes whose line is still to come
        self.log = []  # for the console: every line, and every change of somebody's health as (name, before, after, most, what, how much a shield took)
        self.left = {}  # what is left of this turn: "a", "b"
        self.failed = False  # the last check
        self.checked = self.twice = False  # for the lessons of a beginner
        self.paid = False  # the reward of the adventure comes by itself in this turn
        self.cast_one, self.moved = False, False  # whether a spell slot, and whether anything of the turn, is spent
        self.calm = False  # whether enemies who come now only stand there, because the player is still preparing the scene
        self.once, self.struck = set(), False  # what has helped already in this round; whether the harm comes from a blow that can be dodged

    def tell(self, line):
        self.out.append(line)
        self.log += [line, *self.late]
        self.late = []

    def count(self, x, before, what, soaked=0, told=False):
        """told: the line about it is there already."""
        if x["hp"] != before or soaked:
            (self.log if told else self.late).append((x["name"], before, x["hp"], x["max"], KINDS.get(what, what), soaked))

    # --- who is there

    def up(self):
        return {k: h for k, h in self.g["heroes"].items() if h["hp"] > 0 and not h.get("dead") and not h.get("away")}

    def lone(self):
        """Whether there is one hero only. The health of a single player is doubled while he is alone or has one companion."""
        those = [h for h in self.g["heroes"].values() if not h.get("dead") and not h.get("away")]
        twice = sum(not h.get("npc") for h in those) == 1 and len(those) < 3
        for h in those:
            if bool(h.get("double")) != (twice and not h.get("npc")):
                h["double"] = twice and not h.get("npc")
                h["max"], h["hp"] = (h["max"] * 2, h["hp"] * 2) if h["double"] else ((h["max"] + 1) // 2, (h["hp"] + 1) // 2)
        return len(those) == 1

    def alive(self):
        return [f for f in self.g["foes"] if f["hp"] > 0]

    def active(self, f):
        return f["hp"] > 0 and not any(k in f["on"] for k in SKIPS)

    def foe(self, text, near=False):
        """The enemy that is meant; without a word the one nearest, and best of all one already hurt."""
        there = self.alive()
        n = re.search(r"\d+", text or "")
        if text and n and (f := next((f for f in there if f["name"].endswith(" " + n[0])), None)):
            return f
        same = [f for f in there if text and find(text, [f, {**self.monsters[f["id"]], "name": ""}])]
        return min(same or there, key=lambda f: (f["far"], "friendly" in f["on"], f["hp"] / f["max"]), default=None)

    def friend(self, key, text):
        others = [h for h in self.g["heroes"].values() if not h.get("dead")]
        return find(text or "", [{"name": h["name"], "h": h} for h in others]) and find(text, [{"name": h["name"], "h": h} for h in others])["h"] or self.g["heroes"][key]

    # --- one roll of twenty

    def d20(self, good=0, bad=0):
        a = die(20)
        if bool(good) == bool(bad):
            return a, f"{a}"
        self.twice = True
        b = die(20)
        n = max(a, b) if good else min(a, b)
        return n, f"{n} (из {a} и {b}, {'преимущество' if good else 'помеха'})"

    def check(self, key, skill, dc, good=0, bad=0):
        h = self.g["heroes"][key]
        n, how = self.d20(good, bad)
        add = bonus(h, skill) + (10 if skill == "stealth" and h["on"].get("traceless") else 0)
        total, extra = n + add, ""
        for b in ("guidance", "inspired"):
            if h["on"].get(b) and (b == "guidance" or total < dc <= total + 6):
                x = die(4 if b == "guidance" else 6)
                total, extra = total + x, extra + f" + {BUFFS[b]} {x}"
                self.ends(h, b)
        won = total >= dc
        self.tell(f"{h['name']}, {name(SKILLS[skill])}: {how} {signed(add)}{extra} = {total}, нужно {dc}. " + ("Удача!" if won else "Неудача."))
        return won, total

    def save(self, f, a, dc, good=0):
        n, _ = self.d20(good)
        add = int(MONSTERS[f["id"]]["saves"].split()[ABILITIES.index(a)])
        return n + add >= dc, f"спасбросок {SHORT[a]} {n} {signed(add)} = {n + add} против {dc}"

    def own_save(self, h, a, dc, good=0):
        n, _ = self.d20(good or a == "dex" and (h["on"].get("haste") or h["on"].get("dodge")), h["on"].get("webbed") and a == "dex")
        add = mod(h, a) + (prof(h) if a in CLASSES[h["class"]]["saves"].split() else 0) + (die(4) if h["on"].get("bless") else 0)
        return n + add >= dc, f"спасбросок {SHORT[a]} {n} {signed(add)} = {n + add} против {dc}"

    # --- a fight begins and ends

    @staticmethod
    def loot(m):
        """What somebody has on him, thrown when he comes: gold, and often one thing."""
        gold = {"beast": 0, "construct": 0, "monstrosity": 0, "undead": max(0, die(6) - 3)}.get(m["sort"], die(6) + int(m["xp"]) // 25)
        mine = [r[1] for r in rows(f"loot_{'en' if EN else 'ru'}") if r[0] in (m["sort"], "any")]
        return {"gold": gold, "things": [luck.choice(mine)] if mine and die(10) > 3 else []}

    def begin_(self, by):
        """The enemies who stood there waiting now fight. Whoever begins it acts first."""
        self.g.update(foes=self.g.pop("waiting"), round=1, acted=[])
        self.tell(f"Бой: {', '.join(f['name'] for f in self.g['foes'])}. Начинает {by}.")

    def search(self, key, text):
        """The hero takes what the beaten have on them."""
        h, lie = self.g["heroes"][key], self.lying()
        if text and not find(text, lie) and (old := find(text, [f for f in self.g.get("met", []) if f["fate"] == "won"])):
            lie = [old]  # he goes back for this one
        one = find(text, lie) if text and not re.search(r"\bвсе|\ball\b", text, re.I) else None
        for f in [f for f in lie if f["of"] == one["of"]] if one else lie:
            loot = f["loot"]
            if not loot["gold"] and not loot["things"]:
                self.tell(f"{h['name']} обыскивает: {f['name']}. Больше ничего нет.")
                continue
            self.tell(f"{h['name']} обыскивает: {f['name']}. Находит: {', '.join([f'{self.money} {loot["gold"]}'] * bool(loot['gold']) + loot['things'])}.")
            h["gold"] += loot["gold"]
            for t in loot["things"]:
                self.thing(key, "+" + t, quiet=True)
            f["loot"] = {"gold": 0, "things": []}
        if not lie:
            self.notes.append("Обыскивать некого: побеждённых тут нет.")

    def leave(self):
        """The heroes go on: whoever stood or lay here stays behind."""
        self.g.pop("waiting", None)
        for f in self.g.get("met", []):
            f["behind"] = True

    def lying(self):
        """The beaten who are in this very place."""
        return [f for f in self.g.get("met", []) if f["fate"] == "won" and not f.get("behind")]

    def swap(self, text):
        """"whom | the new kind": the player wants another enemy in the place of this one."""
        whom, _, kind = text.partition("|")
        there = self.alive() + self.g.get("waiting", [])
        m, f = find(kind, self.monsters.values()), find(whom, [{**f, **{k: x for k, x in self.monsters[f["id"]].items() if k in ("en", "ru")}, "is": f} for f in there]) or (len(there) == 1 and {"is": there[0]})
        if not m or not f:
            return self.notes.append("Заменить не вышло: " + ("такого врага в списке нет." if not m else "непонятно, кого менять."))
        was = f["is"]["name"]
        self.become(f["is"], m, there)
        self.tell(f"{was} теперь {name(m)}: здоровье {f['is']['hp']} из {f['is']['max']}.")

    def meet(self, text, calm=False, free=False):
        """"goblin x2 | how they are called | far". calm: they come into sight, and the fight has not begun. free: whoever sends them decides alone how many a hero can take."""
        calm = calm and not self.alive()
        kinds, _, more_ = text.partition("|")
        called, far = more_.split("|")[0].strip(), re.search(r"\bдалек|\bвдал|\bfar\b", more_, re.I)
        surprise = bool(re.search(r"засад|врасплох|ambush", text, re.I))
        heroes = self.up()
        if not heroes:
            return
        budget, most = self.worth()
        there = self.alive() + self.g.get("waiting", [])
        budget, most = budget - sum(int(self.monsters[f["id"]]["xp"]) for f in there), most - len(there)
        fair = budget
        if calm or free:  # the player has asked for them himself: his wish goes before what is good for him
            budget, most = 10 ** 6, 6 - len(there)
        fresh, wanted = not self.alive(), 0
        if fresh:
            self.g["foes"] = []
        new = []
        for part in re.split(r"[,;+]", kinds):
            m = find(re.sub(r"[xх×*]?\s*\d+", "", part), self.monsters.values())
            if not m:
                if part.strip():
                    self.notes.append(f"Врага «{part.strip()}» в списке нет, поэтому в бою его нет.")
                continue
            n = int((re.search(r"\d+", part) or ["1"])[0])
            wanted += n
            for _ in range(n):
                share = 1
                if int(m["xp"]) > budget:
                    if new or not fresh or budget <= 0:
                        break
                    share = max(.4, budget / int(m["xp"]))  # one strong enemy, made to fit
                if len(new) >= most:
                    break
                budget -= int(m["xp"])
                new.append(self.new(m, called if called and len(called) < 30 and not shared(words(name(m)), words(called)) else name(m), far, share))
        if not new:
            wanted and self.notes.append("Новых врагов нет: больше герою не по силам. Никого не выводи и скажи об этом.")
            return
        if calm and sum(int(self.monsters[f["id"]]["xp"]) for f in new) > fair:
            self.notes.append("Вместе они сильнее героя: предупреди об этом одним добрым словом, но выбор за ним.")
        if len(new) < wanted:
            self.notes.append(f"Врагов ровно {len(new)}: столько герою по силам.")
        all_ = self.g["foes"] + self.g.get("waiting", []) + new
        for f in new:
            same = [x for x in all_ if x["of"] == f["of"]]
            f["name"] = f["of"] + (f" {next(i for i in range(1, 99) if f'{f['of']} {i}' not in [x.get('name') for x in all_])}" if len(same) > 1 else "")
        if calm:
            self.g["waiting"] = all_
            return self.tell(f"Появляется: {', '.join(f['name'] for f in new)}. Бой ещё не начался.")
        self.g["foes"] = all_
        self.g.pop("waiting", None)
        self.tell("Бой: " + ", ".join(f["name"] for f in new) + (" вдалеке." if far else "."))
        if fresh:
            self.g.update(round=1, acted=[])
            hidden = any(h["on"].get("hidden") for h in heroes.values())
            self.foes_act(self.start(heroes, new, surprise, hidden))

    def worth(self):
        return worth(self.g)

    def new(self, m, called, far, share):
        """One enemy as he comes."""
        hp = max(1, round(cast(m["hp"]) * share))
        return {"id": m["id"], "of": called, "hp": hp, "max": hp, "far": bool(far), "on": {}, "loot": self.loot(m), **({"weak": True} if share < .75 else {})}

    def start(self, heroes, new, surprise, hidden):
        """Who is faster. Returns the enemies who act before the heroes."""
        ours = max(self.d20(0, surprise)[0] + mod(h, "dex") for h in heroes.values())
        theirs = {}
        for f in new:
            theirs.setdefault(f["id"], self.d20(0, hidden)[0] + int(MONSTERS[f["id"]]["init"]))
        self.tell(f"Инициатива: {'герой' if len(heroes) == 1 else 'герои'} {ours}, враги {max(theirs.values())}." + (" Враги успевают первыми." if max(theirs.values()) > ours else ""))
        return [f for f in new if theirs[f["id"]] > ours]

    def over(self, how):
        """The fight has ended: "won", "peace", "fled" or "lost"."""
        self.g["met"] = [*self.g.get("met", []), *({**f, "on": {}, "loot": f.get("loot") or {"gold": 0, "things": []}, "fate": "won" if f["hp"] <= 0 else how} for f in self.g["foes"])][-12:]
        self.g.update(foes=[], round=0, acted=[], ended=how)
        for h in self.g["heroes"].values():
            for b in [b for b in h["on"] if b not in STAY]:
                self.ends(h, b)
            h["temp"] = 0
            if h["hp"] <= 0 and not h.get("dead") and how != "lost":
                h["hp"] = 1
                h.pop("dying", None)
                self.tell(f"{h['name']} приходит в себя: здоровье 1.")
        self.tell({"won": "Бой выигран.", "peace": "Бой окончен миром.", "fled": "Бой окончен: герои ушли.", "lost": "Бой проигран."}[how])

    def lost(self):
        if self.g["deadly"]:
            for h in self.g["heroes"].values():
                if h["hp"] <= 0 and not h.get("dead"):
                    while self.dying(h):
                        pass
        for h in self.g["heroes"].values():
            if not h.get("dead"):
                h["hp"] = max(h["hp"], 1)
                h.pop("dying", None)
        self.over("lost")

    def dying(self, h):
        """One death saving throw. Returns whether more are needed."""
        d, n = h.setdefault("dying", [0, 0]), die(20)
        d[0 if n >= 10 else 1] += 2 if n == 1 else 1
        if n == 20:
            h["hp"] = 1
        self.tell(f"{h['name']} на грани смерти: {n}, {'успех' if n >= 10 else 'провал'} (успехов {min(d[0], 3)}, провалов {min(d[1], 3)}).")
        if d[1] >= 3:
            h["dead"] = True
            self.tell(f"{h['name']} погибает.")
        elif d[0] >= 3 or n == 20:
            h["hp"] = max(h["hp"], 1)
        else:
            return True
        h.pop("dying", None)
        return False

    # --- harm

    def hurt(self, f, n, kind, crit=False, by=None):
        """Harm to an enemy. Returns how much it was."""
        m, before = MONSTERS[f["id"]], f["hp"]
        if f"immune {kind}" in m["traits"]:
            n = 0
        elif f"half {kind}" in m["traits"]:
            n //= 2
        elif f"weak {kind}" in m["traits"]:
            n *= 2
        f["hp"] -= n
        if n and f["hp"] > 0:
            for k in WAKES:
                f["on"].pop(k, None)
            if x := f["on"].get("laughing"):
                if self.save(f, "wis", x["dc"], good=1)[0]:
                    f["on"].pop("laughing")
            f["on"].pop("friendly", None)
        if kind in ("fire", "acid") and n:
            f["burnt"] = True
        if f["hp"] <= 0 and "fort" in m["traits"] and kind != "radiant" and not crit and before > 0:
            ok, how = self.save(f, "con", 5 + n)
            if ok:
                f["hp"] = 1
                self.tell(f"{f['name']} держится на ногах: {how}.")
        f["hp"] = max(f["hp"], 0)
        self.count(f, before, kind)
        if not f["hp"] and before > 0:
            for h in self.g["heroes"].values():
                if h.get("vex") == f["name"]:
                    h.pop("vex")
        return n

    def wound(self, h, n, kind):
        """Harm to a hero."""
        if able(h, "dodge") and ("dodge", h["name"]) not in self.once and self.struck and n > 1:
            self.once.add(("dodge", h["name"]))
            n //= 2
            self.tell(f"{h['name']} уворачивается: только половина урона, {n}.")
        soaked, before = min(h["temp"], n), h["hp"]
        h["temp"] -= soaked
        h["hp"] = max(0, h["hp"] - (n - soaked))
        self.count(h, before, kind, soaked, told=True)
        if h["hp"] <= 0:
            for b in list(h["on"]):
                self.ends(h, b)
            self.tell(f"{h['name']} падает без сил.")
        elif h.get("focus") and n:
            dc = max(10, n // 2)
            ok, how = self.own_save(h, "con", dc)
            if not ok:
                self.tell(f"{h['name']} теряет сосредоточение ({how}): «{name(SPELLS[h['focus']])}» развеивается.")
                self.unfocus(h)

    def unfocus(self, h):
        spell = h.pop("focus", None)
        if not spell:
            return
        for f in self.g["foes"]:
            f["on"] = {k: x for k, x in f["on"].items() if not (x.get("spell") == spell and x.get("by") == h["name"])}
        for x in self.g["heroes"].values():
            x["on"] = {k: v for k, v in x["on"].items() if not (isinstance(v, dict) and v.get("spell") == spell and v.get("by") == h["name"])}

    def ends(self, h, b):
        x = h["on"].pop(b, None)
        if b == "aid" and x:
            h["max"] -= 5
            h["hp"] = min(h["hp"], h["max"])
        if isinstance(x, dict) and x.get("spell"):
            for owner in self.g["heroes"].values():
                if owner["name"] == x.get("by") and owner.get("focus") == x["spell"]:
                    owner.pop("focus")

    def whole(self, those):
        """Whether nobody of them needs healing. Then nothing is spent."""
        if ok := all(x["hp"] >= x["max"] for x in those):
            self.tell(f"Лечить не нужно: {', '.join(x['name'] for x in those)}, здоровье полное.")
        return ok

    def heal(self, h, n):
        n = min(n, h["max"] - h["hp"])
        h["hp"] += n
        self.count(h, h["hp"] - n, "")
        h.pop("dying", None)
        return n

    # --- a hero acts

    def spend(self, h, what):
        """An action or a bonus action. Outside of a fight there is time enough."""
        if not self.alive():
            return True
        if self.left.get(what, 0) <= 0:
            self.tell(f"{h['name']} больше не успевает в этот ход: " + ("действие уже потрачено." if what == "a" else "бонусное действие уже потрачено."))
            return False
        self.left[what] -= 1
        self.moved = True
        return True

    def strikes(self, h, f, near):
        """What helps and hinders a hero who attacks: (good, bad), as words."""
        on = h["on"]
        good = [w for w in ("aim", "hidden", "invisible") if on.get(w)] + [k for k in ("held", "asleep", "lit", "webbed", "marked") if k in f["on"]]
        good += ["vex"] if h.get("vex") == f["name"] else []
        good += ["prone"] if near and ("prone" in f["on"] or "laughing" in f["on"]) else []
        bad = ["prone"] if not near and "prone" in f["on"] else []
        bad += ["near"] if not near and any(not x["far"] and self.active(x) and "friendly" not in x["on"] for x in self.alive()) else []
        bad += ["webbed"] if on.get("webbed") else []
        return good, bad

    def lies(self, whom):
        """Whether this one is beaten already and lies here."""
        return bool(whom.strip()) and find(whom, self.lying())

    def attack(self, key, text):
        h = self.g["heroes"][key]
        arm, _, whom = text.partition("|")
        if not self.alive() and self.lies(whom):
            return self.notes.append(f"{self.lies(whom)['name']}: побеждён раньше и лежит. Удар по нему ничего не меняет, он не встаёт и не отвечает. Нового врага не выводи.")
        w = find(arm, [WEAPONS[i] for i in h["weapons"]]) or WEAPONS[h["weapons"][0]]
        if m := re.match(r"\W*(?:подручн\w*|improvised)\W*(.*)", arm, re.I):  # a bone, a chair, a bottle
            what = m[1].strip(" ()")[:30] or "то, что под рукой"
            w = {"en": what, "ru": what, "dice": "1d4", "kind": "bludgeoning", "props": "", "mastery": "", "sort": "improvised"}
        if not self.alive() and (m := find(whom, MONSTERS.values())):  # the referee has overlooked that a fight begins
            self.meet(name(m))
            if not self.up() or not self.alive():
                return
        if not self.foe(whom):
            return self.notes.append("Боя нет, поэтому удар ничего не решает: опиши, что вышло.")
        if h["on"].get("webbed"):
            self.tell(f"{h['name']} в паутине: бить трудно.")
        if not self.spend(h, "a"):
            return
        actions = 1 + (self.left.get("a", 0) if self.alive() else 0)  # a surge goes into the same attack
        self.left["a"] = 0
        for i in range((2 if able(h, "extra") else 1) * actions + (1 if h["on"].get("haste") and "haste" not in self.once and not self.once.add("haste") else 0)):
            if f := self.foe(whom if i == 0 or (self.foe(whom) or {}).get("hp") else ""):
                self.strike(h, w, f)

    def strike(self, h, w, f):
        far = "ranged" in w["props"] or "thrown" in w["props"] and f["far"]
        if not far and f["far"]:
            f["far"] = False
        good, bad = self.strikes(h, f, not far)
        n, how = self.d20(len(good), len(bad))
        a = "dex" if "ranged" in w["props"] or "finesse" in w["props"] and mod(h, "dex") > mod(h, "str") else "str"
        add = mod(h, a) + (prof(h) if w["sort"] != "improvised" else 0) + (2 if able(h, "archery") and "ranged" in w["props"] else 0)
        extra = die(4) if h["on"].get("bless") else 0
        total, m = n + add + extra, MONSTERS[f["id"]]
        ac = int(m["ac"])
        crit = n >= (19 if able(h, "crit") else 20)
        parry = "parry" in m["traits"] and not far and not crit and ac <= total < ac + 2 and self.active(f)
        hit = n != 1 and (crit or total >= ac + (2 if parry else 0))
        for x in ("aim", "hidden", "invisible"):
            self.ends(h, x)
        if h.get("vex") == f["name"]:
            h.pop("vex")
        f["on"].pop("marked", None)
        line = f"{h['name']}, {name(w)} → {f['name']}: {how} {signed(add)}{f' + {extra}' if extra else ''} = {total} против {ac + (2 if parry else 0)}, "
        if not hit:
            graze = mod(h, a) if w["mastery"] == "graze" and h["class"] == "fighter" else 0
            self.tell(line + ("но удар отбит." if parry else "мимо.") + (f" Но задевает на {graze}: {self.after(f, self.hurt(f, graze, w['kind']))}." if graze else ""))
            return
        crit = crit or not far and any(k in f["on"] for k in ("held", "asleep"))
        dice = next((d for d in w["props"].split() if "d" in d and d[0].isdigit()), w["dice"]) if not h.get("shield") else w["dice"]
        harm, words = cast(dice, crit) + mod(h, a), [f"{written(dice)}{signed(mod(h, a))}"]
        ally = any(x is not h and x["hp"] > 0 for x in self.g["heroes"].values()) and not f["far"]
        if able(h, "sneak") and "sneak" not in self.once and re.search("finesse|ranged", w["props"]) and not bad and (good or ally or self.lone()):
            self.once.add("sneak")
            harm += cast(d := f"{(h['level'] + 1) // 2}d6", crit)
            words.append(f"исподтишка {written(d)}")
        if h["on"].get("mark") and h["on"]["mark"].get("on") == f["name"]:
            harm += cast("1d6", crit)
            words.append(f"метка {written('1d6')}")
        if able(h, "slayer") and "slayer" not in self.once and f["hp"] < f["max"]:
            self.once.add("slayer")
            harm += cast("1d8", crit)
            words.append(f"по раненому {written('1d8')}")
        done = self.hurt(f, max(harm, 1), w["kind"], crit)
        skilled = h["class"] in ("fighter", "rogue", "ranger") and f["hp"] > 0
        if skilled and w["mastery"] == "vex":
            h["vex"] = f["name"]
        elif skilled and w["mastery"] == "sap":
            f["on"]["clumsy"] = {}
        elif skilled and w["mastery"] == "topple" and not self.save(f, "con", 8 + mod(h, a) + prof(h))[0]:
            f["on"]["prone"] = {}
        self.tell(line + ("в самое уязвимое место! " if crit else "попадание. ") + f"Урон {done} ({', '.join(words)}): {self.after(f, done)}.")
        self.settle_mark(h)

    def after(self, f, done):
        return state(f)

    def settle_mark(self, h):
        """The hunter's mark moves on by itself."""
        x = h["on"].get("mark")
        if x and not any(f["name"] == x.get("on") for f in self.alive()):
            x["on"] = (self.foe("") or {}).get("name", "")

    def spell(self, key, text):
        h = self.g["heroes"][key]
        parts = [p.strip() for p in text.split("|")] + ["", ""]
        what = find(parts[0], SPELLS.values())  # among all of them: «огненный шар» is not «огненный снаряд»
        s = what if what in known(h) else None
        if not s:
            return self.tell(f"{h['name']} не владеет магией." if h["class"] not in CASTS else f"Заклинания «{name(what) if what else parts[0]}» {h['name']} пока не знает.")
        if s["id"] == "shield":
            return self.tell(f"«{name(s)}» срабатывает сам, когда по герою попадают.")
        level, circle = int(s["level"]), 0
        free = s["id"] == "hunter's mark" and h["used"].get("mark", 0) < 2
        if level and not free:
            asked = int((re.search(r"\d", " ".join(parts[2:])) or ["0"])[0])
            circle = next((i for i in range(max(level, asked), len(h["slots"]) + 1) if h["slots"][i - 1] > 0), 0) or next((i for i in range(level, len(h["slots"]) + 1) if h["slots"][i - 1] > 0), 0)
            if not circle:
                return self.tell(f"На «{name(s)}» не осталось ячеек: нужен отдых.")
            if self.cast_one and self.alive():
                return self.tell("За ход можно потратить только одну ячейку заклинаний.")
        words, dc = s["does"].split(), 8 + prof(h) + mod(h, CASTS[h["class"]])
        fights = words[0] in ("hit", "save", "sure")
        if fights and not self.foe(parts[1]) and s["id"] not in ("charm person", "suggestion", "command", "sleep", "hold person"):
            return self.notes.append(f"{h['name']} колдует «{name(s)}», но врагов тут нет: опиши, как это выглядит. Ячейка не потрачена.")
        if words[0] == "heal" and self.whole([x for x in self.g["heroes"].values() if not x.get("dead")] if "all" in words else [self.friend(key, parts[1])]):
            return
        if not self.spend(h, "b" if "b" in s["time"] else "a"):
            return
        if free:
            h["used"]["mark"] = h["used"].get("mark", 0) + 1
        elif level:
            h["slots"][circle - 1] -= 1
            self.cast_one = True
        if "c" in s["time"]:
            if h.get("focus"):
                self.tell(f"{h['name']} больше не держит «{name(SPELLS[h['focus']])}».")
                self.unfocus(h)
            h["focus"] = s["id"]
        up = max(0, circle - level)
        get = lambda w, d="": words[words.index(w) + 1] if w in words else d
        add = get("more")
        if fights or words[0] == "heal":
            self.ends(h, "invisible")
        self.ends(h, "hidden")
        title = f"{h['name']}, «{name(s)}»" + (f", круг {circle}" if up else "")
        if words[0] == "hit":
            self.bolts(h, s, title, parts[1], words, more(get("hit"), add, up) if level else more(get("hit"), get("hit"), h["level"] >= 5), int(get("times", 1)) + (up if add.isdigit() else 0))
        elif words[0] == "sure":
            n = int(get("times", 1)) + up
            f, total = self.foe(parts[1]), 0
            for _ in range(n):
                f = f if f and f["hp"] > 0 else self.foe("")
                if f:
                    done = self.hurt(f, cast(words[1]), words[4])
                    total += done
                    self.tell(f"{title} → {f['name']}: урон {done}, {state(f)}.")
        elif words[0] == "save":
            self.blast(h, s, title, parts[1], words, dc, up, get, add)
        elif words[0] == "heal":
            whom = [x for x in self.g["heroes"].values() if not x.get("dead")] if "all" in words else [self.friend(key, parts[1])]
            for x in whom:
                n = cast(more(get("heal"), add, up)) + mod(h, CASTS[h["class"]]) + (2 + circle if able(h, "life") else 0)
                got = self.heal(x, n)
                self.tell(f"{title}: {x['name']} получает {got} здоровья, теперь {x['hp']} из {x['max']}.")
        elif words[0] in ("self", "friend"):
            whom = [x for x in self.g["heroes"].values() if not x.get("dead")][:3] if "all" in words else [h if words[0] == "self" else self.friend(key, parts[1])]
            self.help(h, s, title, words[1], whom, parts[1])
        else:
            self.tell(f"{title}: получается.")
        self.settle_mark(h)

    def bolts(self, h, s, title, whom, words, dice, times):
        kind = words[2]
        if kind == "choice":
            kind = next((k for k in ("fire", "cold", "lightning", "acid") for f in [self.foe(whom)] if f"weak {k}" in MONSTERS[f["id"]]["traits"]), "fire")
        for _ in range(times):
            if not (f := self.foe(whom) or self.foe("")):
                return
            near = "near" in words
            if near:
                f["far"] = False
            good, bad = self.strikes(h, f, near)
            n, how = self.d20(len(good), len(bad))
            add = mod(h, CASTS[h["class"]]) + prof(h)
            extra = die(4) if h["on"].get("bless") else 0
            total, ac = n + add + extra, int(MONSTERS[f["id"]]["ac"])
            f["on"].pop("marked", None)
            line = f"{title} → {f['name']}: {how} {signed(add)}{f' + {extra}' if extra else ''} = {total} против {ac}, "
            if n == 1 or n < 20 and total < ac:
                half = self.hurt(f, cast(dice) // 2, kind) if s["level"] == "0" and able(h, "potent") else 0
                self.tell(line + "мимо." + (f" Но искры задевают на {half}: {state(f)}." if half else ""))
                continue
            done = self.hurt(f, cast(dice, n == 20), kind, n == 20)
            if "then" in words and f["hp"] > 0:
                f["on"][words[words.index("then") + 1]] = {}
            self.tell(line + ("в самое уязвимое место! " if n == 20 else "попадание. ") + f"Урон {done} ({written(dice)}, {KINDS[kind]}): {state(f)}.")

    def blast(self, h, s, title, whom, words, dc, up, get, add):
        first = self.foe(whom)
        if not first:  # charm and the like outside of a fight
            n = die(20)
            won = n < dc - 1
            return self.tell(f"{title}: спасбросок цели {n} {signed(1)} = {n + 1} против {dc}. " + ("Подействовало." if won else "Не подействовало."))
        there = [first] + sorted((f for f in self.alive() if f is not first and "friendly" not in f["on"]), key=lambda f: f["far"] != first["far"])
        dice = words[2] if len(words) > 2 and "d" in words[2] and words[2][0].isdigit() else ""
        kind = words[3] if dice else ""
        if dice:
            dice = more(dice, add, up) if s["level"] != "0" else more(dice, dice, h["level"] >= 5)
        harm = cast(dice) if dice else 0
        effect = get("then")
        for f in there[:int(get("area", 1))]:
            m = MONSTERS[f["id"]]
            if "near" in words:
                f["far"] = False
            no = "humanoid" in words and m["sort"] != "humanoid" or effect == "held" and "nohold" in m["traits"] or effect in ("friendly", "charmed") and "nocharm" in m["traits"] or effect == "fleeing" and "nofear" in m["traits"] or effect in ("drowsy", "laughing") and m["sort"] in ("undead", "construct")
            if no and not dice:
                self.tell(f"{title}: на «{f['name']}» это не действует.")
                continue
            ok, how = self.save(f, words[1], dc, good=1 if effect == "friendly" else 0)
            n = harm if not ok else harm // 2 if "half" in words or s["level"] == "0" and able(h, "potent") else 0
            done = self.hurt(f, n, kind) if n else 0
            held = not ok and effect and not no and f["hp"] > 0
            if held:
                if effect == "away":
                    f["far"] = True
                else:
                    f["on"][effect] = {"dc": dc, "by": h["name"], "spell": s["id"]}
            self.tell(f"{title} → {f['name']}: {how}, {'успех' if ok else 'провал'}" + (f". Урон {done} ({written(dice)}, {KINDS[kind]})" if n else "") + f": {state(f)}" + (", отлетает назад" if held and effect == "away" else "") + (", больше не хочет драться" if held and effect == "friendly" else "") + ".")
        if self.alive() and all("friendly" in f["on"] for f in self.alive()):
            self.over("peace")

    def help(self, h, s, title, what, whom, target):
        mark = {"spell": s["id"], "by": h["name"]} if "c" in s["time"] else {}
        for x in whom:
            if what == "step":
                for f in self.alive():
                    f["far"] = True
            elif what == "cured":
                self.ends(x, "webbed")
            elif what == "aid":
                if not x["on"].get("aid"):
                    x["on"]["aid"] = {"n": 1}
                    x["max"] += 5
                    x["hp"] += 5
            elif what == "mark":
                x["on"]["mark"] = {**mark, "on": (self.foe(target) or {}).get("name", "")}
            elif what == "mirror":
                x["on"]["mirror"] = {"n": 3}
            else:
                x["on"][what] = {**mark, "n": 1}
        self.tell(f"{title}: действует" + (f" на {', '.join(x['name'] for x in whom)}." if whom != [h] else f", цель «{h['on']['mark']['on']}»." if what == "mark" and h["on"]["mark"]["on"] else "."))
        if what == "weapon" and self.alive():
            self.ghost(h)

    def ghost(self, h):
        """The blow of a spiritual weapon."""
        if not (f := self.foe("")):
            return
        n, how = self.d20()
        add = mod(h, CASTS[h["class"]])
        hit = n == 20 or n > 1 and n + add + prof(h) >= int(MONSTERS[f["id"]]["ac"])
        done = self.hurt(f, cast("1d8", n == 20) + add, "force", n == 20) if hit else 0
        self.tell(f"Духовное оружие → {f['name']}: {how} {signed(add + prof(h))} = {n + add + prof(h)}, " + (f"попадание. Урон {done}: {state(f)}." if hit else "мимо."))

    def use(self, key, text):
        h = self.g["heroes"][key]
        what, _, whom = text.partition("|")
        k = (find(what, [{"name": w, "k": k} for k, w in ABLE.items()]) or {}).get("k")
        if not k:
            return
        if k not in can(h):
            return self.tell(f"«{ABLE[k]}»: этого {h['name']} пока не умеет." if k != "potion" else "Зелий лечения больше нет.")
        quick = able(h, "cunning")
        cost = {"second_wind": "b", "surge": "", "aim": "b", "inspire": "b", "potion": "b", "hide": "b" if quick else "a", "disengage": "b" if quick else "a", "flee": ""}.get(k, "a")
        limit = {"second_wind": 2, "surge": 1, "inspire": max(1, mod(h, "cha")), "spark": 2, "turn": 2, "preserve": 2}.get(k)
        used = "channel" if k in ("spark", "turn", "preserve") else k
        if limit is not None and h["used"].get(used, 0) >= limit:
            return self.tell(f"«{ABLE[k]}» закончилось до отдыха.")
        if k in ("second_wind", "potion") and self.whole([self.friend(key, whom) if k == "potion" else h]):
            return
        if cost and not self.spend(h, cost):
            return
        if limit is not None:
            h["used"][used] = h["used"].get(used, 0) + 1
        if k in ("second_wind", "potion"):
            x = self.friend(key, whom) if k == "potion" else h
            n = cast("2d4+2") if k == "potion" else cast("1d10") + h["level"]
            if k == "potion":
                h["items"]["potion"] -= 1
            got = self.heal(x, n)
            self.tell(f"{h['name']}, {ABLE[k]}: {x['name']} получает {got} здоровья, теперь {x['hp']} из {x['max']}.")
        elif k == "surge":
            self.left["a"] = self.left.get("a", 0) + 1
            self.tell(f"{h['name']}, {ABLE[k]}: ещё одно действие в этот ход.")
        elif k == "hide":
            if self.check(key, "stealth", 15)[0]:
                h["on"]["hidden"] = {"n": 1}
        elif k == "wait":
            self.tell(f"{h['name']} пропускает ход.")
        elif k in ("dodge", "aim", "disengage"):
            h["on"][k] = {"n": 1}
            if k == "disengage":
                for f in self.alive():
                    f["far"] = True
            self.tell(f"{h['name']}, {ABLE[k]}: " + {"dodge": "врагам труднее попасть до следующего хода.", "aim": "следующий выстрел или удар с преимуществом.", "disengage": "враги теперь поодаль."}[k])
        elif k == "flee":
            if not self.alive():
                return self.notes.append("Боя нет, герой просто уходит.")
            if not h["on"].get("disengage"):
                self.foes_act([f for f in self.alive() if not f["far"]], one=True)
            if self.up() and self.alive():
                self.over("fled")
        elif k == "inspire":
            x = self.friend(key, whom)
            if x is h:
                h["used"][used] -= 1
                return self.tell("Воодушевить можно только друга.")
            x["on"]["inspired"] = {"n": 1}
            self.tell(f"{h['name']} воодушевляет: {x['name']} однажды добавит {written('1d6')} к неудачной проверке.")
        elif k == "spark":
            n = cast("1d8") + mod(h, "wis")
            f = self.foe(whom) if whom and self.alive() and not find(whom, [{"name": x["name"]} for x in self.g["heroes"].values()]) else None
            if f:
                ok, how = self.save(f, "con", 8 + prof(h) + mod(h, "wis"))
                done = self.hurt(f, n // 2 if ok else n, "radiant")
                self.tell(f"{h['name']}, {ABLE[k]} → {f['name']}: {how}. Урон {done}: {state(f)}.")
            else:
                x = self.friend(key, whom)
                got = self.heal(x, n)
                self.tell(f"{h['name']}, {ABLE[k]}: {x['name']} получает {got} здоровья, теперь {x['hp']} из {x['max']}.")
        elif k == "turn":
            for f in [f for f in self.alive() if MONSTERS[f["id"]]["sort"] == "undead"]:
                ok, how = self.save(f, "wis", 8 + prof(h) + mod(h, "wis"))
                if not ok:
                    f["on"]["turned"], f["far"] = {}, True
                    if h["level"] >= 5:
                        self.hurt(f, cast(f"{max(1, mod(h, 'wis'))}d8"), "radiant")
                        f["hp"] > 0 and f["on"].update(turned={})
                self.tell(f"{h['name']}, {ABLE[k]} → {f['name']}: {how}, {state(f)}.")
        elif k == "preserve":
            left = 5 * h["level"]
            for x in sorted((x for x in self.g["heroes"].values() if not x.get("dead") and x["hp"] * 2 < x["max"]), key=lambda x: x["hp"]):
                got = self.heal(x, min(left, x["max"] // 2 - x["hp"]))
                left -= got
                self.tell(f"{h['name']}, {ABLE[k]}: {x['name']} получает {got} здоровья, теперь {x['hp']} из {x['max']}.")
        elif k == "free":
            if self.check(key, "athletics", 13)[0]:
                self.ends(h, "webbed")
        elif k == "help":
            x = self.friend(key, whom)
            if x is not h and x["hp"] <= 0 and self.check(key, "medicine", 10)[0]:
                x["hp"] = 1
                x.pop("dying", None)
                self.tell(f"{x['name']} приходит в себя: здоровье 1.")

    # --- the companions act

    def act(self, key, verb, rest):
        {"attack": self.attack, "spell": self.spell, "able": self.use, "check": self.try_}[verb](key, rest)

    def order(self, text):
        """Somebody asks a companion for something: "Bruno | magic | cure wounds | Red"."""
        who, _, rest = text.partition("|")
        what, _, rest = rest.strip().partition("|")
        verb = self.verbs.get(what.strip().casefold())
        x = find(who, [{"name": h["name"], "k": k} for k, h in self.g["heroes"].items() if h.get("npc") and not h.get("dead")])
        if not x or verb not in ("attack", "spell", "able", "check"):
            return
        if self.alive():
            self.g["heroes"][x["k"]]["order"] = [verb, rest.strip()]  # he does it when his turn comes
            self.notes.append(f"{x['name']} слышит просьбу и выполнит её сразу после хода героя.")
        elif verb != "attack" and self.g["heroes"][x["k"]]["hp"] > 0:
            self.act(x["k"], verb, rest.strip())

    def mates(self):
        """The companions act, one after another."""
        for key, h in self.g["heroes"].items():
            if not h.get("npc") or h.get("dead") or not self.alive():
                continue
            if h["hp"] <= 0:
                if self.g["deadly"]:
                    self.dying(h)
                continue
            self.left, self.cast_one, moved = {"a": 1, "b": 1}, False, self.moved
            self.fresh(h)
            order = h.pop("order", None)
            for verb, rest in ([order] if order else []) + self.idea(h):
                if self.alive() and (self.left["a"] > 0 or verb != "attack") and (not order or [verb, rest] == order or self.left["a"] > 0):
                    self.act(key, verb, rest)
            if self.alive() and h["on"].get("weapon") and self.left["b"] > 0:
                self.ghost(h)
            self.moved = moved

    def idea(self, h):
        """What a companion does by himself: first those who are down, then the fight. Simple, but not foolish."""
        out, slots_, all_ = [], sum(h["slots"]), [x for x in self.g["heroes"].values() if not x.get("dead") and not x.get("away")]
        spell = lambda id, whom="": ("spell", f"{name(SPELLS[id])} | {whom}")
        can_ = {s["id"] for s in known(h)}
        weak = min(all_, key=lambda x: x["hp"] / x["max"])
        if weak["hp"] <= 0 or weak["hp"] * 5 <= weak["max"] * 2:
            if slots_ and "healing word" in can_:
                out.append(spell("healing word", weak["name"]))
            elif weak["hp"] <= 0 and h["items"].get("potion"):
                out.append(("able", f"{ABLE['potion']} | {weak['name']}"))
            elif slots_ and "cure wounds" in can_:
                return [spell("cure wounds", weak["name"])]
        many, spare = len(self.alive()), slots_ > (1 if h["class"] in ("cleric", "bard") else 0) and not out  # healers keep a slot
        if able(h, "second_wind") and h["hp"] * 2 < h["max"] and h["used"].get("second_wind", 0) < 2:
            out.append(("able", ABLE["second_wind"]))
        if h["on"].get("webbed"):
            return [*out, ("able", ABLE["free"])]
        if h["class"] == "wizard":
            out.append(spell("fireball" if spare and "fireball" in can_ and h["slots"][2] and many > 2 else "scorching ray" if spare and "scorching ray" in can_ and h["slots"][1] else "burning hands" if spare and many > 2 else "magic missile" if spare else "fire bolt"))
        elif h["class"] == "cleric":
            out.append(spell("guiding bolt" if spare else "sacred flame"))
        elif h["class"] == "bard":
            out.append(spell("dissonant whispers" if spare else "vicious mockery"))
        else:
            if h["class"] == "ranger" and not h.get("focus") and (h["used"].get("mark", 0) < 2):
                out.append(spell("hunter's mark"))
            close = any(not f["far"] for f in self.alive())
            arm = next((w for w in h["weapons"] if ("ranged" in WEAPONS[w]["props"]) != close or not close and "thrown" in WEAPONS[w]["props"]), h["weapons"][0])
            out.append(("attack", f"{name(WEAPONS[arm])} | "))
        return out

    # --- the enemies act

    def foes_act(self, those=None, one=False):
        """one: only a blow at somebody who runs."""
        for f in those if those is not None else list(self.g["foes"]):
            up = self.up()
            if f["hp"] <= 0 or not up or not self.alive():
                continue
            m, on = MONSTERS[f["id"]], f["on"]
            if "regen" in m["traits"] and not one and f["hp"] < f["max"]:
                if not f.pop("burnt", None):
                    f["hp"] = min(f["max"], f["hp"] + 15)
                    self.tell(f"Раны затягиваются на глазах: {f['name']} снова {state(f)}.")
            for h in up.values():
                if h["on"].get("guardians") and not f["far"] and "friendly" not in on:
                    ok, how = self.save(f, "wis", 8 + prof(h) + mod(h, "wis"))
                    n = cast("3d8")
                    done = self.hurt(f, n // 2 if ok else n, "radiant")
                    self.tell(f"Духовные стражи жгут: {f['name']}, {how}. Урон {done}: {state(f)}.")
            if f["hp"] <= 0 or "friendly" in on:
                continue
            if bad := next((k for k in SKIPS if k in on), None):
                self.tell(f"{f['name']} {SKIPS[bad]}.")
                if bad == "stopped" or bad == "turned" and die(6) == 6:
                    on.pop(bad)
                elif bad == "drowsy":
                    dc = on.pop(bad)
                    if not self.save(f, "wis", dc["dc"])[0]:
                        on["asleep"] = dc
                elif bad in AGAIN and self.save(f, "wis", on[bad]["dc"])[0]:
                    on.pop(bad)
                    self.tell(f"{f['name']} приходит в себя.")
                continue
            if "webbed" in on:
                if self.save(f, "str", on["webbed"]["dc"])[0]:
                    on.pop("webbed")
                    self.tell(f"{f['name']} вырывается из пут.")
                else:
                    self.tell(f"{f['name']} бьётся в путах и не может вырваться.")
                continue
            on.pop("prone", None)
            on.pop("lit", None) if on.get("lit") == {} else None
            key = luck.choice(list(up))
            h = up[key]
            if not one and (b := re.search(r"breath (\S+) (\w+) (\w+) (\d+)", m["traits"])) and die(6) >= 5:
                n = cast(b[1]) // (2 if f.get("weak") else 1)
                self.tell(f"{f['name']} выдыхает пламя!")
                for x in list(up.values())[:3]:
                    ok, how = self.own_save(x, b[3], int(b[4]))
                    self.tell(f"{x['name']}: {how}. Урон {n // 2 if ok else n}.")
                    self.struck = False
                    self.wound(x, n // 2 if ok else n, b[2])
                continue
            if not one and (b := re.search(r"web (\d+)", m["traits"])) and not h["on"].get("webbed") and die(6) >= 5:
                ok, how = self.own_save(h, "dex", int(b[1]))
                if not ok:
                    h["on"]["webbed"] = {"n": 1}
                self.tell(f"{f['name']} плюёт паутиной: {h['name']}, {how}, " + ("успех." if ok else "провал. Чтобы вырваться, нужно действие."))
                continue
            hits = [re.match(r"(?:x(\d) )?(melee|ranged) (\d+) (\S+) (\w+)(?: \+ (\S+) (\w+))?", x.strip()) for x in m["hits"].split(";")]
            hit = next((x for x in hits if x[2] == ("ranged" if f["far"] else "melee")), hits[0])
            if hit[2] == "melee":
                f["far"] = False
            for _ in range(1 if one else int(hit[1] or 1)):
                if h["hp"] > 0:
                    self.bite(f, m, h, hit)
        if self.alive() and self.g["heroes"] and not self.up():
            self.lost()

    def bite(self, f, m, h, hit):
        """One attack of an enemy."""
        on = h["on"]
        good = ("pack" in m["traits"] and any(x is not f and not x["far"] and self.active(x) for x in self.alive())) + bool(on.get("webbed")) + bool(on.get("prone") and hit[2] == "melee")
        bad = bool(on.get("dodge")) + bool(on.get("hidden")) + bool(on.get("invisible")) + ("clumsy" in f["on"])
        f["on"].pop("clumsy", None)
        n, how = self.d20(good, bad)
        total, ac, crit = n + int(hit[3]), armour(h), n == 20
        line = f"{f['name']} {'бьёт' if hit[2] == 'melee' else 'стреляет'}: {how} +{hit[3]} = {total} против {ac}, "
        strikes = crit or n > 1 and total >= ac
        if strikes and on.get("mirror"):
            if any(die(6) >= 3 for _ in range(on["mirror"]["n"])):
                on["mirror"]["n"] -= 1
                if not on["mirror"]["n"]:
                    on.pop("mirror")
                return self.tell(line + "но попадает в двойника.")
        if strikes and not crit and h["class"] == "wizard" and not on.get("shield") and total < ac + 5 and ("shield", h["name"]) not in self.once and (i := next((i for i, x in enumerate(h["slots"]) if x), None)) is not None:
            self.once.add(("shield", h["name"]))
            h["slots"][i] -= 1
            on["shield"] = {"n": 1}
            return self.tell(line + f"но вспыхивает «{name(SPELLS['shield'])}» (ячейка круга {i + 1}), мимо.")
        if strikes and not crit and able(h, "cutting") and ("cutting", h["name"]) not in self.once and total - ac < 5 and h["used"].get("inspire", 0) < max(1, mod(h, "cha")):
            self.once.add(("cutting", h["name"]))
            h["used"]["inspire"] = h["used"].get("inspire", 0) + 1
            x = die(8 if h["level"] >= 5 else 6)
            if total - x < ac:
                return self.tell(line + f"но острое слово сбивает его на {x}, мимо.")
            line += f"острое слово отнимает {x}, но мало, "
        if not strikes:
            return self.tell(line + "мимо.")
        harm = cast(hit[4], crit) + (cast(hit[6], crit) if hit[6] else 0) + (cast(x[1], crit) if good and not bad and (x := re.search(r"adv (\S+)", m["traits"])) else 0)
        harm = max(1, harm // (2 if f.get("weak") else 1))
        self.struck = True
        before = len(self.out)
        self.tell(line + ("сильнейшее попадание! " if crit else "попадание. ") + f"Урон {harm}.")
        self.wound(h, harm, hit[5])
        self.out[before] += f" {h['name']}: здоровье {h['hp']} из {h['max']}."
        if "prone" in m["traits"] and hit[2] == "melee" and h["hp"] > 0:
            on["prone"] = {"n": 1}

    # --- rest, things, growing

    def rest(self, long):
        if self.alive():
            return self.tell("Во время боя не отдохнуть.")
        what = "long" if long else "short"
        if what in self.g["rested"]:
            return self.tell("Долго отдыхать здесь больше нельзя: время не ждёт." if long else "Привал тут уже был.")
        self.g["rested"].append(what)
        for h in self.g["heroes"].values():
            if h.get("dead"):
                continue
            if long:
                for b in list(h["on"]):
                    self.ends(h, b)
                h.pop("focus", None)
                h.update(hp=h["max"], slots=list(slots(h)), used={}, temp=0)
                continue
            u = h["used"]
            while h["hp"] < h["max"] and u.get("dice", 0) < h["level"]:
                u["dice"] = u.get("dice", 0) + 1
                h["hp"] = min(h["max"], h["hp"] + max(1, die(int(CLASSES[h["class"]]["die"])) + mod(h, "con")))
            u.pop("surge", None)
            for k in ("second_wind", "channel"):
                if u.get(k):
                    u[k] -= 1
            if h["level"] >= 5:
                u.pop("inspire", None)
            if able(h, "recovery") and not u.get("recovery"):
                left = (h["level"] + 1) // 2
                for i in range(len(h["slots"]), 0, -1):
                    while h["slots"][i - 1] < slots(h)[i - 1] and left >= i:
                        h["slots"][i - 1] += 1
                        left -= i
                        u["recovery"] = 1
        self.tell(("Долгий отдых, все силы вернулись. " if long else "Привал. ") + ", ".join(f"{h['name']}: здоровье {h['hp']} из {h['max']}" for h in self.g["heroes"].values() if not h.get("dead")) + ".")

    def thing(self, key, text, quiet=False):
        h, t = self.g["heroes"][key], text.strip()
        less, t = t.startswith(("-", "−")), t.lstrip("+-− ")[:40]
        if not t:
            return
        if find(t, [{"name": ABLE["potion"]}]):
            if not less and h["items"].get("potion", 0) < 5:
                h["items"]["potion"] = h["items"].get("potion", 0) + 1
                self.tell(f"{h['name']} получает: {ABLE['potion']}.")
            return
        arm = next((w for w in WEAPONS.values() if plain(t) in (plain(w["en"]), plain(w["ru"]))), None)
        if arm and (not less or arm["id"] in h["weapons"] and len(h["weapons"]) > 1):  # what is taken now is in his hands from now on
            h["weapons"] = [*([] if less else [arm["id"]]), *(w for w in h["weapons"] if w != arm["id"])][:6]
            return self.tell(f"{h['name']} больше не имеет: {name(arm)}." if less else f"{h['name']} берёт в руки: {name(arm)}.")
        there = find(t, [{"name": x} for x in h["things"]])
        if less and there:
            h["things"].remove(there["name"])
            self.tell(f"{h['name']} больше не имеет: {there['name']}.")
        elif not less and not there:
            h["things"] = [*h["things"], t][-12:]
            quiet or self.tell(f"{h['name']} получает: {t}.")

    def gold(self, key, text):
        if m := re.search(r"([+-−]?)\s*(\d+)", text):
            h, n = self.g["heroes"][key], min(int(m[2]), 50 * self.g["heroes"][key]["level"])
            if m[1] in ("-", "−"):
                if n > h["gold"]:
                    return self.tell(f"Не хватает золота: есть только {h['gold']}.")
                n = -n
            h["gold"] += n
            self.tell(f"{h['name']}: золота {signed(n)}, теперь {h['gold']}.")

    def grow(self):
        """An adventure is over: everybody is a level higher."""
        for h in self.g["heroes"].values():
            if h.get("dead"):
                continue
            for b in list(h["on"]):
                self.ends(h, b)
            if h["level"] < TOP:
                h["level"] += 1
                a = MAIN[h["class"]]
                if h["level"] == 4:
                    h["abilities"][a] = min(20, h["abilities"][a] + 2)
                h["max"] += (int(CLASSES[h["class"]]["die"]) // 2 + 1 + mod(h, "con")) * (2 if h.get("double") else 1)
                self.tell(f"{h['name']} теперь {h['level']} уровня! Здоровье {h['max']}." + (f" Новые заклинания: круг {len(slots(h))}." if h["class"] in CASTS and h["level"] in (3, 5) else ""))
            h.update(hp=h["max"], slots=list(slots(h)), used={}, temp=0)
            h["items"]["potion"] = max(h["items"].get("potion", 0), 1)

    # --- one message of a player

    @staticmethod
    def harms(text):
        """Whether this spell needs an enemy."""
        s = find(text.partition("|")[0], SPELLS.values())
        return bool(s and s["does"].split()[0] in ("hit", "save", "sure"))

    def lines(self, text):
        """What the referee has written, as [(verb, the rest)]."""
        out = []
        for l in text.splitlines():
            if (m := re.match(r"[\s•*-]*([^:|]+?)\s*[xх×]\s*\d+\s*(?:\||$)", l)) and find(m[1], self.monsters.values()):
                l = "враги: " + l.strip(" -•*")  # the referee has forgotten the word; without it there would be no fight
            head, sep, rest = l.strip(" -•*").partition(":")
            if verb := self.verbs.get(head.strip().casefold()) if sep else self.verbs.get(l.strip(" -•*.").casefold()):
                once = verb, plain(rest.partition("|")[0])
                if not (verb in ("spell", "attack") and any((v, plain(r.partition("|")[0])) == once for v, r in out)):  # one spell upon three enemies is still one spell
                    out.append((verb, rest.strip()))
        return sorted(out[:5], key=lambda x: self.first.get(x[0], 3 if x[0] != "able" else next((self.first[k] for k in ("surge", "aim") if k in self.first and shared(words(self.able[k]), words(x[1])) == len(words(self.able[k]))), 3)))

    def do(self, key, text):
        """Carry out the referee's lines for one message. Returns the verbs that belong to the story: "next", "end", "tale"."""
        g, story = self.g, []
        g.pop("ended", None)
        h = g["heroes"][key]
        self.lone()
        if not self.up():  # nobody was left standing, for instance because a friend has gone home
            self.lost() if self.alive() else h.update(hp=max(h["hp"], 0 if h.get("dead") else 1))
        lines = self.lines(text)
        fighting = [x for x in lines if x[0] in ("check", "attack", "spell", "able")]
        if self.alive() and fighting and key in g["acted"]:  # the others had their time
            self.close()
        if self.alive() and h["hp"] <= 0:  # whatever he says, the others go on
            self.tell(f"{h['name']} лежит без сил и ничего не может.")
            if g["deadly"]:
                self.dying(h)
            g["acted"].append(key)
            fighting = lines = []
        self.left = {"a": 1, "b": 1}
        if self.alive() and fighting:
            self.fresh(h)
        n = 0
        if g.get("waiting") and not self.alive() and h["hp"] > 0 and any(v in ("fight", "attack") or v == "spell" and self.harms(r) for v, r in lines) and not any(v == "place" for v, r in lines):
            self.begin_(h["name"])
            self.fresh(h)
        for verb, rest in lines:
            if verb == "mate":
                self.order(rest)
            elif verb == "place" or verb == "foes" and self.calm and not self.alive():
                self.meet(rest, calm=True)
            elif verb == "swap":
                self.swap(rest)
            elif verb == "search":
                self.search(key, rest) if not self.alive() else self.notes.append("Идёт бой: обыскивать некогда.")
            elif verb == "foes" and g.get("waiting") and not self.alive():
                self.begin_(h["name"])
            elif verb == "foes":
                before = bool(self.alive())
                self.meet(rest)
                self.left = {"a": 1, "b": 1} if not before else self.left
                self.once = set() if not before else self.once
                if h["hp"] <= 0 or g.get("ended"):
                    break
            elif verb == "check" and n < 2:
                n += 1
                self.try_(key, rest)
            elif verb in ("attack", "spell", "able"):
                self.act(key, verb, rest)
            elif verb == "rest":
                self.rest(bool(re.search(r"долг|длин|ноч|long|night", rest, re.I)))
            elif verb in ("item", "gold") and self.paid:
                continue
            elif verb == "item":
                self.thing(key, rest)
            elif verb == "gold":
                self.gold(key, rest)
            elif verb in ("next", "end", "tale", "peace", "hire", "dismiss", "ask"):
                story.append((verb, rest))
            if g["foes"] and not self.alive():
                self.over("won")
        if self.alive() and (self.moved or h["hp"] <= 0):
            if h["on"].get("weapon") and self.left["b"] > 0:
                self.ghost(h)
                if not self.alive():
                    self.over("won")
            for b in ("disengage", "aim"):
                h["on"].pop(b, None)
            if key not in g["acted"]:
                g["acted"].append(key)
            if self.alive() and all(k in g["acted"] for k in self.up() if not g["heroes"][k].get("npc")):
                self.close()
        if g["foes"] and not self.alive():
            self.over("won")
        return story

    def fresh(self, h):
        """The turn of a hero begins."""
        self.once = set()
        for b in ("dodge", "shield", "prone"):
            h["on"].pop(b, None)
        if h["on"].get("heroism"):
            h["temp"] = max(h["temp"], mod(h, CASTS[h["class"]]) if h["class"] in CASTS else 3)

    def close(self):
        """The round is over: the enemies act."""
        self.mates()
        self.once = set()
        self.foes_act()
        if self.alive():
            self.g.update(round=self.g["round"] + 1, acted=[])
        elif self.g["foes"]:
            self.over("won")

    def try_(self, key, text):
        parts = [p.strip() for p in text.split("|")] + ["", ""]
        skill = find(parts[0], SKILLS.values())
        if not skill:
            return
        t = plain(" ".join(parts[1:]))
        dc = DC["very"] if re.search(r"очень|very", t) else DC["hard"] if re.search(r"труд|слож|hard", t) else DC["easy"] if re.search(r"легк|прост|easy", t) else DC["medium"]
        if skill["id"] == "stealth" and self.alive():
            return self.use(key, ABLE["hide"])  # quick for a rogue
        if self.alive() and not self.spend(self.g["heroes"][key], "a"):
            return
        won, total = self.check(key, skill["id"], dc, "преимущ" in t, "помех" in t)
        self.failed, self.checked = not won, True
        talks = [f for f in self.alive() if MONSTERS[f["id"]]["sort"] not in (("beast",) if skill["id"] != "animals" else ()) + ("undead", "construct")]
        if won and self.alive() and skill["id"] in TALK and len(talks) == len(self.alive()):
            if total >= (10 if any(f["hp"] * 2 <= f["max"] for f in self.g["foes"]) else 15):
                self.over("peace")
            else:
                self.notes.append("Враги слушают, но ещё не сдаются.")

    # --- for the eyes

    def exactly(self):
        """All the enemies with their numbers, for one who asks."""
        return "; ".join(f"{f['name']}: здоровье {f['hp']} из {f['max']}, класс доспеха {MONSTERS[f['id']]['ac']}" for f in self.g["foes"])

    def status(self):
        """One line: who stands how."""
        if not self.alive():
            return ""
        return "; ".join([f"{h['name']}: здоровье {h['hp']} из {h['max']}" for h in self.g["heroes"].values() if not h.get("away") and not h.get("dead")] + [f"{f['name']}: {state(f)}{', поодаль' if f['far'] else ''}" for f in self.g["foes"]]) + "."
