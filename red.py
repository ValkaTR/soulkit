"""The rules of the dark future, for games in the manner of Cyberpunk RED: counted by the program with honest dice. Nothing here knows how to tell a story; see street.py for that, and dnd.py, whose table this one is built upon.

Table(g) plays with g, a plain dict that lives in stories.json. do(key, text) carries out what the referee understood, line by line; what happened stands in out, ready to be shown.
What people and things are called stands in games/red/*.txt. The numbers stand in games/red/numbers.txt, copied by the owner from his own book, which git ignores; without that file the made-up ones of numbers_example.txt are used. This work is not approved by the makers of the game, see games/README.md.

There is no map: an enemy is near (0), farther (1) or far away (2). One message of a player is a whole turn: one move and one action. When everybody has acted, the enemies do.
At no health a hero is on the brink: he still acts, but every turn he may drop. Only in a deadly game that is the end of him.
A hero dodges by himself whenever that is better for him, and so do the enemies."""
import os, pathlib, re

import dnd
from dnd import find, name, plain, players, same, shared, signed, words, written

DATA, EN = pathlib.Path(__file__).resolve().parent / "games" / "red", dnd.EN
ABILITIES = "int", "ref", "dex", "tech", "cool", "will", "luck", "move", "body", "emp"
SHORT = {"int": "ИНТ", "ref": "РЕА", "dex": "ЛОВ", "tech": "ТЕХ", "cool": "ХЛД", "will": "ВОЛЯ", "luck": "УДЧ", "move": "СКОР", "body": "ТЕЛО", "emp": "ЭМП"}
TOP, FIRST_RANK = 10, 4
WHERE = "рядом", "поодаль", "далеко"
ABLE = {"cover": "укрыться", "closer": "подойти", "back": "отойти", "flank": "обойти укрытие", "reload": "перезарядить", "potion": "инъектор", "aid": "первая помощь", "grenade": "граната", "stare": "взгляд", "flee": "бегство", "wait": "пропустить ход", "help": "помощь",
        "sense": "боевое чутьё", "breach": "взлом", "repair": "починка", "charm": "обаяние", "rumour": "слухи", "backup": "подкрепление", "resources": "ресурсы", "contacts": "связи", "wheels": "машина"}
OWN = {"solo": "sense", "netrunner": "breach", "tech": "repair", "medtech": "potion", "rockerboy": "charm", "media": "rumour", "lawman": "backup", "exec": "resources", "fixer": "contacts", "nomad": "wheels"}  # what each role can do and the others cannot
SENSE = {"aim": "точность", "harm": "урон", "guard": "защита", "start": "быстрота"}  # how a solo spends his awareness
VERBS = {"проверка": "check", "атака": "attack", "умение": "able", "враги": "foes", "отдых": "rest", "предмет": "item", "деньги": "gold", "золото": "gold", "дальше": "next", "финал": "end", "приключение": "tale", "заказ": "tale", "мир": "peace", "спутник": "mate", "позвать": "hire", "отпустить": "dismiss", "вопрос": "ask", "появляется": "place", "бой": "fight", "обыск": "search", "замена": "swap", "удача": "luck", "купить": "buy"}
FIRST = {"luck": -1, "place": 0, "foes": 0, "fight": 0}
MOVES = "cover", "closer", "back", "flank"
TALK = "persuasion", "interrogation", "conversation", "bribery"
MARKS = {"pinned": "прижат огнём", "shaken": "дрогнул", "hacked": "взломан"}
INSIGHT = "human perception", "interrogation"
MONEY = "эдди"


def rows(file):
    return [[p.strip() for p in l.split("|")] for l in (DATA / f"{file}.txt").read_text().splitlines() if l.strip() and not l.startswith("#")]


def ids(file, keys):
    return {r[0]: dict(zip(("id", *keys), r + [""] * (len(keys) + 1 - len(r)))) for r in rows(file)}


def numbers():
    """{section: {first field: [the other fields]}}"""
    own = DATA / "numbers.txt"
    out, now = {}, {}
    for l in (own if own.exists() and not os.environ.get("SOULKIT_OWN_NUMBERS_OFF") else DATA / "numbers_example.txt").read_text().splitlines():
        if l.startswith("== "):
            now = out.setdefault(l[3:].strip(), {})
        elif l.strip() and not l.startswith("#"):
            first, *rest = [p.strip() for p in l.split("|")]
            now[first] = rest
    return out


N = numbers()
RULE = {k: v[0] for k, v in N["rules"].items()}
NUM = {k: [int(x) for x in v.split() if x.isdigit()] for k, v in RULE.items()}


def table(file, keys, section, more):
    """The names out of one file and the numbers out of the other, together."""
    return {k: {**x, **dict(zip(more, N[section][k] + [""] * len(more)))} for k, x in ids(file, keys).items() if k in N[section]}


SKILLS = ids("skills", ("of", "en", "ru"))
WEAPONS = table("weapons", ("en", "ru"), "weapons", ("skill", "dice", "times", "rounds", "hands", "group", "burst", "price"))
ARMOUR = table("armour", ("en", "ru"), "armour", ("sp", "hinders", "price"))
COVERS = table("covers", ("en", "ru"), "covers", ("hp",))
CLASSES = table("roles", ("en", "ru", "about_en", "about_ru"), "roles", ("weapons", "armour", "injectors", "grenades", "ware", "skills"))
WARE = table("ware", ("en", "ru", "about_en", "about_ru"), "ware", ("price", "loss", "set", "does"))
FORMS = table("forms", ("en", "ru", "words"), "forms", ("price", "loss", "ware"))
INJURIES = table("injuries", ("en", "ru", "about_en", "about_ru"), "injuries", ("does", "dv"))
MONSTERS = table("enemies", ("en", "ru", "sort"), "enemies", ("hp", "sp", "mind", "xp", "hits", "traits"))
LESSONS = {r[0]: r[1] for r in rows(f"lessons_{'en' if EN else 'ru'}")}
DC = dict(zip(("easy", "medium", "hard", "very"), NUM["dv"]))
STUFF = {"grenade": {"id": "grenade", "en": "grenade", "ru": "граната", "price": RULE["grenade price"]}, "potion": {"id": "potion", "en": "injector", "ru": "инъектор", "price": RULE["injector"]}, "therapy": {"id": "therapy", "en": "therapy", "ru": "терапия", "price": str(NUM["therapy"][0])}}


def die(n):
    return dnd.die(n)


def goods():
    """Everything that can be bought."""
    return [x for those in (STUFF, WEAPONS, ARMOUR, WARE, FORMS) for x in those.values() if x["price"] != "0"]


def reach(group, far, of="ranges"):
    """What must be beaten to hit somebody so far away with this kind of weapon."""
    return int(N[of][group][0].split()[min(int(far), 2)])


def cast(dice):
    """(how much, how many sixes)"""
    many, sides, add = re.match(r"(\d+)d(\d+)([+-]\d+)?", dice).groups()
    those = [die(int(sides)) for _ in range(int(many))]
    return max(0, sum(those) + int(add or 0)), those.count(6)


def worth(g):
    """How much the enemies of one fight may be worth, and how many they may be. Tried out in thousands of fights, see tests/test_red.py."""
    those = [h for h in g["heroes"].values() if not h.get("dead") and not h.get("away")]
    each = WORTH[min(len(those), 4)]
    return round(sum(each * (1 + (h["level"] - FIRST_RANK) * .12) for h in those) * (.6 if g.get("learn") else 1)) or each, 3 if len(those) < 2 else len(those) + 1


TOUGH = .6  # of the health in the book: a fight at a table of people takes an evening, and here it should take some minutes
LONG = 5  # rounds, after which the enemies begin to lose interest
WORTH = {0: 160, 1: 160, 2: 220, 3: 230, 4: 230}  # for each hero, by how many they are


def begin():
    return {**dnd.begin(), "system": "red"}


def form(look):
    """The kind of biosculpting these words speak of, or None."""
    said = plain(look).split()
    return next((f for f in FORMS.values() for w in plain(f["words"]).split() if any(x.startswith(w) if len(w) > 3 else x.startswith(w) and len(x) <= len(w) + 1 for x in said)), None)


def hero(called, kind, look="", arms=""):
    """A new hero. arms: weapons and chrome the player has asked for."""
    c = CLASSES[kind]
    h = {"name": called, "look": look, "class": kind, "level": FIRST_RANK, "abilities": dict(zip(ABILITIES, map(int, dnd.luck.choice(N["stats"][kind][0].split(";")).split()))), "skills": {k.strip(): int(n) for k, n in (x.split(":") for x in c["skills"].split(","))},
         "weapons": [w.strip() for w in c["weapons"].split(",")], "armour": c["armour"], "ware": [], "injuries": [], "on": {}, "used": {}, "items": {"potion": int(c["injectors"]), "grenade": int(c["grenades"])}, "things": [], "gold": 100, "temp": 0, "rounds": {}}
    h["humanity"] = h["abilities"]["emp"] * NUM["humanity"][0]
    wish = [p for p in re.split(r"[,;]| и | and ", arms) if p.strip()]
    shape = form(look)
    for w in [*(shape["ware"].split(",") if shape else []), *([] if shape and int(shape["loss"]) > 12 else c["ware"].split(",")), *(x["id"] for p in wish if (x := find(p, WARE.values())))]:
        put_in(h, w.strip(), 0 if shape and w in shape["ware"] else None)
    if shape:
        h["form"] = shape["id"]
        h["humanity"] = max(NUM["humanity"][0], h["humanity"] - int(shape["loss"]))
    asked = [w["id"] for p in wish if (w := find(p, WEAPONS.values())) and w["price"] != "0" and w["id"] != "grenade launcher"]
    h["weapons"] = list(dict.fromkeys([*asked, *h["weapons"]]))[:6]
    for w in h["weapons"]:  # whoever carries it can also use it
        h["skills"][WEAPONS[w]["skill"]] = max(4, h["skills"].get(WEAPONS[w]["skill"], 0))
    h["sp"], h["head"] = [stops(h)] * 2
    h["luck"] = h["abilities"]["luck"]
    h["max"] = h["hp"] = health(h)
    return h


def put_in(h, ware, loss=None):
    """One piece of chrome goes into the hero. loss: of humanity; None: what is usual for a new hero."""
    if ware not in WARE or ware in h["ware"]:
        return
    x = WARE[ware]
    h["ware"].append(ware)
    h["humanity"] = max(1, h["humanity"] - (int(x["set"] or 0) if loss is None else loss))
    if x["does"].startswith("arm "):
        h["weapons"].append(x["does"][4:])
    if n := effect(h, "body", ware):
        h["abilities"]["body"] += n


def effect(h, what, only=None):
    """What the chrome of a hero adds to something: 2 for "perception2"."""
    those = [int(m[1] or 1) for w in ([only] if only else h["ware"]) for d in WARE.get(w, {"does": ""})["does"].split() if (m := re.fullmatch(what + r"(\d*)", d)) and not WARE[w]["does"].startswith("arm ")]
    return sum(those) if what != "sp" else max(those, default=0)


def health(h):
    a = h["abilities"]
    return NUM["hp"][0] + NUM["hp"][1] * ((a["body"] + a["will"] + 1) // 2)


def stops(h):
    """How much the armour of a hero takes off a blow while it is whole."""
    return max(int(ARMOUR[h["armour"]]["sp"]), effect(h, "sp"))


def ability(h, a):
    """With what hinders: heavy armour, and little humanity for empathy."""
    n = h["abilities"][a]
    if a in ("ref", "dex", "move"):
        n -= int(ARMOUR[h["armour"]]["hinders"])
    if a == "emp":
        n = min(n, h["humanity"] // NUM["humanity"][0])
    return max(0, n)


def armour(h):
    return h["sp"]


def slots(h):
    return []


def known(h):
    return []


def hurts(h, what):
    """What the injuries of somebody do that are not bandaged: a number for "all2", True for "arm"."""
    n = 0
    for x in h.get("injuries", []):
        for d in INJURIES[x["id"]]["does"].split() if not x.get("tied") else []:
            if m := re.fullmatch(what + r"(\d*)", d):
                n += int(m[1] or 1)
    return n


def can(h):
    """What a hero can do besides shooting."""
    return [k for k in ("cover", "closer", "back", "flank", "reload", "aid", "stare", "help", "flee", "wait") if k] + (["grenade"] if h["items"].get("grenade") else []) + list(dict.fromkeys((["potion"] if h["items"].get("potion") else []) + [OWN[h["class"]]]))


def state(f):
    """How an enemy looks. His numbers stay with the program, as at any table."""
    how = "вне боя" if f["hp"] <= 0 else "без царапины" if f["hp"] >= f["max"] else "едва на ногах" if f["hp"] * 2 < f["max"] else "есть раны"
    on = f["on"]
    return ", ".join([how, *([] if f["hp"] <= 0 else ([f"за укрытием: {name(COVERS[on['cover']['id']])}"] if on.get("cover") else []) + [w for k, w in MARKS.items() if k in on])])


def where(f):
    return WHERE[min(int(f["far"]), 2)]


def about(m):
    """One line about a kind of enemies."""
    return f"броня {m['sp'].split()[0]}, " + "; ".join(("2 раза по " if h.split()[3] == "2" else "") + written(h.split()[2]) + ("" if h.split()[0] == "melee" else " издали") for h in m["hits"].split(";"))


def become(f, m, others=()):
    """An enemy is another kind from now on."""
    whole, old = round(int(m["hp"]) * TOUGH), f.get("max") or 1
    if f["of"] in (MONSTERS[f["id"]]["en"], MONSTERS[f["id"]]["ru"]):
        taken = {x["name"] for x in others if x is not f}
        f["of"] = name(m)
        f["name"] = next(n for i in range(99) if (n := name(m) + (f" {i + 1}" if i else "")) not in taken)
    f.update(id=m["id"], max=whole, hp=0 if f["hp"] <= 0 else max(1, round(whole * f["hp"] / old)), sp=int(m["sp"].split()[0]), head=int(m["sp"].split()[1]))
    f.pop("weak", None)


def bonus(h, skill):
    x = SKILLS[skill]
    n = ability(h, x["of"]) + h["skills"].get(skill, 0) + (effect(h, "tech") if x["of"] == "tech" else 0) + effect(h, skill)
    if skill in INSIGHT:
        n += effect(h, "insight")
    if h["class"] == "tech" and skill in ("basic tech", "cybertech", "electronics", "weaponstech"):
        n += h["level"] // 2
    return n


def best(h, *skills):
    return max(skills, key=lambda s: bonus(h, s))


def sheet(h):
    c = CLASSES[h["class"]]
    arms = lambda w: f"{name(WEAPONS[w])} ({written(WEAPONS[w]['dice'])}{', 2 раза' if WEAPONS[w]['times'] == '2' else ''}{f', патронов {left(h, w)}' if WEAPONS[w]['rounds'] != '0' else ''})"
    top = sorted((s for s in h["skills"] if h["skills"][s] > 2), key=lambda s: -bonus(h, s))[:12]
    out = [f"{h['name']}: {name(c)}, ранг {h['level']}" + (f" ({h['look']})" if h["look"] else ""),
           f"Здоровье {h['hp']} из {h['max']}, броня {h['sp']} ({name(ARMOUR[h['armour']])}), на голове {h['head']}",
           ", ".join(f"{SHORT[a]} {ability(h, a)}" for a in ABILITIES),
           "Навыки: " + ", ".join(f"{name(SKILLS[s])} {bonus(h, s)}" for s in top),
           "Оружие: " + ", ".join(map(arms, h["weapons"]))]
    if h["ware"]:
        out.append("Хром: " + ", ".join(name(WARE[w]) for w in h["ware"]) + (f". Биоскульпт: {name(FORMS[h['form']])}" if h.get("form") else ""))
    if h["injuries"]:
        out.append("Травмы: " + ", ".join(f"{name(INJURIES[x['id']])} ({'перевязано' if x.get('tied') else INJURIES[x['id']]['about_en' if EN else 'about_ru']})" for x in h["injuries"]))
    out.append(f"Удача {h['luck']} из {h['abilities']['luck']}, человечность {h['humanity']}")
    out.append("Умеет: " + ", ".join(ABLE[a] for a in can(h)))
    out.append(f"С собой: инъекторов {h['items'].get('potion', 0)}, гранат {h['items'].get('grenade', 0)}, {MONEY} {h['gold']}" + "".join(f", {t}" for t in h["things"]))
    return "\n".join(out)


def left(h, w):
    """Rounds in this weapon."""
    return h["rounds"].get(w, int(WEAPONS[w]["rounds"]))


def brief(h):
    """For the console."""
    w = h["weapons"][0]
    return f"броня {h['sp']}/{h['head']}" + (f", патронов {left(h, w)}" if WEAPONS[w]["rounds"] != "0" else "") + f", удачи {h['luck']}" + (f", травм {len(h['injuries'])}" if h["injuries"] else "") + (", НА КРАЮ" if h["hp"] <= 0 else "")


def brief_foe(f):
    return f"враг, броня {f['sp']}/{f['head']}, {where(f)}" + (f", укрытие ещё {f['on']['cover']['hp']}" if f["on"].get("cover") else "")


class Table(dnd.Table):
    monsters, able, verbs, first, file, money = MONSTERS, ABLE, VERBS, FIRST, staticmethod(rows), MONEY
    become = staticmethod(become)

    def __init__(self, g):
        super().__init__(g)
        self.bet = 0  # luck that goes into the next throw
        self.crowd = None  # enemies hit by one and the same thing

    # --- who is there

    def up(self):
        """On the brink one still acts. "out": he has dropped."""
        return {k: h for k, h in self.g["heroes"].items() if not h.get("out") and not h.get("dead") and not h.get("away")}

    def lone(self):
        """Health stands as in the book, also for one alone: the enemies are fewer instead."""
        return sum(not h.get("dead") and not h.get("away") for h in self.g["heroes"].values()) == 1

    def active(self, f):
        return f["hp"] > 0 and "hacked" not in f["on"]

    @staticmethod
    def loot(m):
        mine = [r[1] for r in rows(f"loot_{'en' if EN else 'ru'}") if r[0] in (m["sort"], "any")]
        return {"gold": 0 if m["sort"] != "human" else die(10) * 5 + int(m["xp"]) // 4, "things": [dnd.luck.choice(mine)] if mine and die(10) > 3 else []}

    # --- one throw

    def roll(self):
        """A ten: one more is added. A one: one more is taken away. Returns (sum, how it is written)."""
        a = die(10)
        if a not in (1, 10):
            return a, f"{a}"
        b = die(10)
        return (a + b, f"{a}+{b}") if a == 10 else (a - b, f"{a}−{b}")

    def weak(self, x, ranged=False, melee=False, hands=False):
        """What makes everything harder for somebody who is hurt."""
        serious = x["hp"] * 2 < x["max"] and not (x.get("ware") and effect(x, "painless"))
        n = NUM["mortal"][0] if x["hp"] <= 0 else NUM["serious"][0] if serious else 0
        n += hurts(x, "all") + (hurts(x, "ranged") if ranged else 0) + (hurts(x, "melee") if melee else 0) + (hurts(x, "hands") if hands else 0) + (2 if x["on"].get("shaken") else 0)
        return n

    def throw(self, h, base, less=0):
        """(total, how it is written) of a hero, with the luck he has put into it."""
        n, how = self.roll()
        bet, self.bet = min(self.bet, h["luck"]), 0
        h["luck"] -= bet
        return n + base - less + bet, f"{how} {signed(base)}" + (f" −{less}" if less else "") + (f" +{bet} удачи" if bet else "")

    def check(self, key, skill, dc, good=0, bad=0):
        h = self.g["heroes"][key]
        more = (2 if good else 0) - (2 if bad else 0) + (2 if h["on"].pop("helped", None) else 0)
        total, how = self.throw(h, bonus(h, skill) + more, self.weak(h) + (hurts(h, "mute") if skill in TALK else 0))
        won = total > dc
        self.tell(f"{h['name']}, {name(SKILLS[skill])}: {how} = {total}, нужно больше {dc}. {'Удача!' if won else 'Неудача.'}")
        return won, total

    # --- harm

    def pierce(self, x, n, sixes, sort, spot, half=False, hero=False):
        """A blow meets armour. Returns the words about it. Everything that hurts passes here."""
        where_ = "head" if spot == "head" else "sp"
        sp, before, said = x[where_], x["hp"], []
        stopped = (sp + 1) // 2 if half else sp
        through = max(0, n - stopped)
        if hero and through and x["class"] == "solo" and x["used"].get("sense") == "guard" and ("guard", x["name"]) not in self.once:
            self.once.add(("guard", x["name"]))
            through = max(0, through - x["level"] // 2)
        if spot == "head":
            through *= 3 if hurts(x, "head") else 2
        if through:
            x[where_] = max(0, sp - 1)
        brink = x["hp"] <= 0
        extra = 0
        if sixes >= 2 or hero and brink and through:
            extra = NUM["crit"][0]
        x["hp"] = max(0, x["hp"] - through - extra)
        said.append(f"урон {n}, броня взяла {min(n, stopped)}" + (", в голову вдвое" if spot == "head" and through else "") + f", прошло {through + extra}")
        self.count(x, before, sort, min(n, stopped))
        if through and (hero or x["hp"] > 0):
            said.append(f"броня теперь {x[where_]}")
        if extra:
            said.append(self.injure(x, spot, hero))
        if hero and brink and through:
            x["edge"] = x.get("edge", 0) + 1
        return "; ".join(filter(None, said))

    def injure(self, x, spot, hero):
        """Two sixes: something is badly hurt."""
        if not hero and (MONSTERS[x["id"]]["sort"] != "human" or x["hp"] <= 0):
            return "попадание в самое уязвимое место"
        have = {i["id"] for i in x.setdefault("injuries", [])}
        those = N["head" if spot == "head" else "body"]
        for _ in range(30):
            i = those[str(die(6) + die(6))][0]
            if i not in have:
                break
        else:
            return ""
        x["injuries"].append({"id": i})
        if hurts(x, "skip"):
            x["on"]["stunned"] = {}
        return f"тяжёлая травма: {name(INJURIES[i])} ({INJURIES[i]['about_en' if EN else 'about_ru']})"

    def drop(self, h):
        """The line about a hero whose health has just run out."""
        if h["hp"] <= 0 and not h.get("edge_told"):
            h["edge_told"] = True
            h["on"].pop("cover", None)
            self.tell(f"{h['name']} на краю: ещё держится, но каждый ход может упасть. Нужна первая помощь.")

    def hang(self, h):
        """The throw at the brink, at the beginning of a turn. Returns whether he can act."""
        n, edge = die(10), h.get("edge", 0) + hurts(h, "save")
        ok = n != 10 and n + edge < h["abilities"]["body"]
        h["edge"] = h.get("edge", 0) + 1
        self.tell(f"{h['name']} на краю: {n}{f' +{edge}' if edge else ''}, нужно меньше {h['abilities']['body']}. " + ("Держится!" if ok else "Погибает." if self.g["deadly"] else "Падает без сознания."))
        if not ok:
            h["dead" if self.g["deadly"] else "out"] = True
        return ok

    def heal(self, h, n):
        n = super().heal(h, n)
        if h["hp"] > 0:
            for k in ("edge", "edge_told", "out"):
                h.pop(k, None)
        return n

    def over(self, how):
        """The fight has ended: "won", "peace", "fled" or "lost"."""
        self.g["met"] = [*self.g.get("met", []), *({**f, "on": {}, "loot": f.get("loot") or {"gold": 0, "things": []}, "fate": "won" if f["hp"] <= 0 else how} for f in self.g["foes"])][-12:]
        self.g.update(foes=[], round=0, acted=[], ended=how)
        for h in self.g["heroes"].values():
            h["on"] = {}
            h["used"].pop("backup", None)
            if h["hp"] <= 0 and not h.get("dead"):
                self.heal(h, 1)
                if how != "lost":
                    self.tell(f"{h['name']} приходит в себя: здоровье 1.")
        self.tell({"won": "Бой выигран.", "peace": "Бой окончен миром.", "fled": "Бой окончен: герои ушли.", "lost": "Бой проигран."}[how])

    def lost(self):
        self.over("lost")
        those = [h for h in players(self.g).values() if not h.get("dead")]
        for h in those:  # somebody has paid the ripperdoc
            h["gold"] -= min(h["gold"], 100)
            self.heal(h, h["max"] // 2 - h["hp"])
        if those:
            self.tell("Кто-то вытащил героев к риппердоку. Счёт: до 100 эдди с каждого, здоровья вернулась половина.")

    # --- a hero acts

    def spend(self, h, what):
        if not self.alive():
            return True
        if self.left.get(what, 0) <= 0:
            self.tell(f"{h['name']} больше не успевает в этот ход: " + ("действие уже потрачено." if what == "a" else "перемещение уже потрачено."))
            return False
        if what == "m" and hurts(h, "slow") and h["on"].get("slow"):
            self.tell(f"{h['name']} не может бежать второй ход подряд: травма.")
            return False
        self.left[what] -= 1
        self.moved = True
        if what == "m":
            if hurts(h, "slow"):
                h["on"]["slow"] = {}
            if hurts(h, "bleed"):
                before = h["hp"]
                h["hp"] = max(0, h["hp"] - NUM["crit"][0])
                self.count(h, before, "травма")
                self.tell(f"{h['name']}: рывок бередит травму, −{before - h['hp']}.")
                self.drop(h)
        return True

    def luck(self, key, text):
        h = self.g["heroes"][key]
        n = int((re.search(r"\d+", text) or ["1"])[0])
        if not h["luck"]:
            return self.tell(f"{h['name']}: удача на этот заказ кончилась.")
        self.bet = min(n, h["luck"])

    def weapon(self, h, arm, f=None):
        """What is meant, or the best one in his hands."""
        two = hurts(h, "arm")
        own = [WEAPONS[w] for w in h["weapons"] if not (two and WEAPONS[w]["hands"] == "2")]
        if arm and (w := find(arm, own)):
            return w
        if arm and two and (w := find(arm, [WEAPONS[w] for w in h["weapons"]])):
            self.tell(f"{h['name']}: {name(w)} требует двух рук, а рука повреждена.")
        if arm and re.search(r"кулак|кулач|рукопаш|голыми|ногой|пин[аок]|fist|punch|kick|bare", arm, re.I) or not own:
            return FISTS
        far = f["far"] if f else 0
        guess = lambda w: min(1, max(.05, (10 + bonus(h, w["skill"]) - (11 if w["group"] == "melee" else reach(w["group"], far))) / 10)) * int(w["times"]) * max(1, int(w["dice"][0]) * 3.5 - (4 if w["group"] == "melee" else 8))
        return max([w for w in own if (w["group"] != "melee" or not far) and (w["rounds"] == "0" or left(h, w["id"]) > 0)], key=guess, default=own[0])

    def attack(self, key, text):
        h = self.g["heroes"][key]
        arm, whom, how = [p.strip() for p in (text + "||").split("|")[:3]]
        if not self.alive() and self.lies(whom):
            return self.notes.append(f"{self.lies(whom)['name']}: побеждён раньше и лежит. Удар по нему ничего не меняет, он не встаёт и не отвечает. Нового врага не выводи.")
        if not self.alive() and (m := find(whom, MONSTERS.values())):  # the referee has overlooked that a fight begins
            self.meet(name(m))
            if not self.up() or not self.alive():
                return
        f = self.foe(whom)
        if not f:
            return self.notes.append("Боя нет, поэтому выстрел или удар ничего не решает: опиши, что вышло.")
        if find(arm, [STUFF["grenade"]]) and "лаун" not in arm.casefold() and "мёт" not in arm.casefold():
            return self.grenade(key, whom)
        mode = plain(f"{how} {arm}")
        spot = "head" if re.search(r"голов|висок|head", mode) else "leg" if re.search(r"\bног|колен|\bleg|knee", mode) else "hand" if re.search(r"\bрук[аеуи]\b|кист|\bhand\b|\barm\b", plain(how)) else ""
        if m := re.match(r"\W*(?:подручн\w*|improvised)\W*(.*)", arm, re.I):  # a bottle, a chair
            what = m[1].strip(" ()")[:30] or "то, что под рукой"
            w = {**FISTS, "en": what, "ru": what, "dice": "1d6", "times": "1"}
        else:
            w = self.weapon(h, arm, f)
        if w["group"] == "melee":
            return self.fight(h, w, f, spot)
        if re.search(r"подав|прижа|приж[мать]|suppress|pin", mode):
            return self.pin(h, w)
        if re.search(r"очеред|burst|autofire|full auto", mode) and not int(w["burst"]):
            self.tell(f"{name(w)[0].upper()}{name(w)[1:]} очередями не стреляет: обычный выстрел.")
        self.shoot(h, w, f, spot, "burst" if re.search(r"очеред|автомат\b|burst|autofire|full auto", mode) and int(w["burst"]) else "shells" if re.search(r"дроб|картеч|shells?|buckshot", plain(how)) and w["group"] == "shotgun" else "")

    def loaded(self, h, w, n):
        """Whether so many rounds are there. If not, the action goes into a new magazine."""
        if w["rounds"] == "0":
            return True
        if left(h, w["id"]) >= n:
            h["rounds"][w["id"]] = left(h, w["id"]) - n
            return True
        h["rounds"][w["id"]] = int(w["rounds"])
        self.tell(f"{h['name']}, {name(w)}: патронов не хватило, ход ушёл на перезарядку.")
        return False

    def shoot(self, h, w, f, spot, mode):
        if not self.spend(h, "a"):
            return
        need = NUM["burst"][0] if mode == "burst" else 1
        if not self.loaded(h, w, min(need, int(w["rounds"]) or need)):
            return
        times = 1 if mode or spot else int(w["times"])
        for i in range(times):
            if f["hp"] <= 0:
                f = self.foe("")
                if not f:
                    return
            if i and w["rounds"] != "0":
                if left(h, w["id"]) <= 0:
                    return
                h["rounds"][w["id"]] = left(h, w["id"]) - 1
            self.shot(h, w, f, spot, mode)

    def shot(self, h, w, f, spot, mode):
        skill = "autofire" if mode == "burst" else w["skill"]
        base = bonus(h, skill) + self.sharp(h) + (effect(h, "aim") if spot else 0)
        less = self.weak(h, ranged=True, hands=True) + (NUM["aim"][0] if spot else 0)
        dv, dodge = reach(w["group"], f["far"], "bursts" if mode == "burst" else "ranges"), ""
        if mode == "shells":
            dv = NUM["shells"][0]
        total, how = self.throw(h, base, less)
        if (n := self.dodges(f, dv)) is not None:
            dv, dodge = n[0], f" (уворот {n[1]})"
        line = f"{h['name']}, {name(w)}{MODES.get(mode, '')}{SPOTS.get(spot, '')} → {f['name']}: {how} = {total} против {dv}{dodge}, "
        if total <= dv:
            return self.tell(line + "мимо.")
        if mode == "shells":
            harm, sixes = cast(RULE["shells"].split()[1])
            self.tell(line + "дробь накрывает всех рядом.")
            for x in [x for x in self.alive() if not x["far"]]:
                self.tell(f"{x['name']}: {self.land(h, x, harm, sixes, 'пуля')}.")
            return
        harm, sixes = cast(RULE["burst dice"] if mode == "burst" else w["dice"])
        if mode == "burst":
            times = min(total - dv, int(w["burst"]))
            line += f"попадание, урон х{times}. "
            harm *= times
        else:
            line += "попадание. "
        self.tell(line + self.land(h, f, harm, sixes, "пуля", spot) + ".")

    def land(self, h, f, harm, sixes, sort, spot="", half=False):
        """Something that hits: first the cover, then the armour."""
        if (c := f["on"].get("cover")) and sort != "удар":
            took = min(harm, c["hp"])
            c["hp"] -= took
            if c["hp"] <= 0:
                f["on"].pop("cover")
            return f"но пулю принимает укрытие: {name(COVERS[c['id']])}, " + (f"ещё держит {c['hp']}" if c["hp"] > 0 else "разбито")
        if h["class"] == "solo" and h["used"].get("sense") == "harm" and ("harm", h["name"]) not in self.once:
            self.once.add(("harm", h["name"]))
            harm += h["level"]
        before = f["hp"]
        said = self.pierce(f, harm, sixes, sort, spot, half)
        if f["hp"] < before and f["hp"] > 0 and MONSTERS[f["id"]]["sort"] == "human":
            if spot == "leg":
                f["injuries"] = [*f.get("injuries", []), *([] if any(i["id"] == "leg" for i in f.get("injuries", [])) else [{"id": "leg"}])]
                said += "; нога сломана"
            elif spot == "hand":
                f["disarmed"] = True
                said += "; оружие выпало"
        return f"{said[0].upper()}{said[1:]}: {state(f)}"

    @staticmethod
    def sharp(h):
        """What the awareness of a solo adds to every attack."""
        return h["level"] // 3 if h["class"] == "solo" and h["used"].get("sense", "aim") == "aim" else 0

    def dodges(self, f, dv):
        """(what he throws, how it is written) if this enemy can dodge bullets and is better off so."""
        ref, evasion, *_ = map(int, MONSTERS[f["id"]]["mind"].split())
        if ref < NUM["dodges"][0] or evasion + 5 <= dv or f["on"].get("cover") or hurts(f, "stiff") or "hacked" in f["on"]:
            return None
        n, how = self.roll()
        less = self.weak(f)
        return n + evasion - less, f"{how} {signed(evasion - less)}"

    def fight(self, h, w, f, spot=""):
        """With a blade or bare hands."""
        if f["far"]:
            if self.left.get("m", 0) <= 0:
                return self.tell(f"{h['name']} не дотягивается: {f['name']} {where(f)}, а перемещение уже потрачено.")
            if not self.spend(h, "m"):
                return
            f["far"] -= 1
            h["on"].pop("cover", None)
            if f["far"]:
                self.spend(h, "a")
                return self.tell(f"{h['name']} бежит изо всех сил: {f['name']} теперь {where(f)}.")
        if not self.spend(h, "a"):
            return
        h["on"].pop("cover", None)
        f["on"].pop("cover", None)
        fists = w["group"] == "melee" and w["skill"] == "brawling" and w["id"] == "fists"
        skill = w["skill"]
        for _ in range(1 if spot else int(w["times"])):
            if f["hp"] <= 0:
                return
            total, how = self.throw(h, bonus(h, skill) + self.sharp(h) + (effect(h, "aim") if spot else 0), self.weak(h, melee=True, hands=True) + (NUM["aim"][0] if spot else 0))
            n, his = self.roll()
            add = int(MONSTERS[f["id"]]["mind"].split()[1]) - self.weak(f)
            dv = -99 if "hacked" in f["on"] or hurts(f, "stiff") else n + add
            line = f"{h['name']}, {name(w)}{SPOTS.get(spot, '')} → {f['name']}: {how} = {total} против " + (f"{dv} (уворот {his} {signed(add)}), " if dv > -99 else "неподвижного, ")
            if total <= dv:
                self.tell(line + "мимо.")
                continue
            harm, sixes = cast(by_body(h) if fists else w["dice"])
            self.tell(line + "попадание. " + self.land(h, f, harm, sixes, "удар", spot, half=not fists and w["id"] != "improvised") + ".")

    def pin(self, h, w):
        """Fire over their heads."""
        if not int(w["burst"]):
            return self.tell(f"{h['name']}: {name(w)} не стреляет очередями, прижать огнём не выйдет.")
        if not self.spend(h, "a") or not self.loaded(h, w, NUM["burst"][0]):
            return
        total, how = self.throw(h, bonus(h, "autofire") + self.sharp(h), self.weak(h, ranged=True, hands=True))
        said = []
        for f in self.alive():
            m = MONSTERS[f["id"]]
            n, his = self.roll()
            will = n + int(m["mind"].split()[2])
            if f["far"] < 2 and will < total and "fearless" not in m["traits"] and "still" not in m["traits"]:
                f["on"]["pinned"] = {}
                self.hide(f)
                said.append(f"{f['name']} прячется ({will})")
            else:
                said.append(f"{f['name']} не дрогнул ({will})")
        self.tell(f"{h['name']} прижимает врагов огнём: {how} = {total}. {', '.join(said)}.")

    def grenade(self, key, whom, launcher=None):
        h = self.g["heroes"][key]
        if not h["items"].get("grenade"):
            return self.tell(f"{h['name']}: гранат не осталось.")
        f = self.foe(whom)
        if not f:
            return self.notes.append("Боя нет: граната не потрачена.")
        if not self.spend(h, "a"):
            return
        h["items"]["grenade"] -= 1
        dv, dice = NUM["grenade"][min(int(f["far"]), 2)], RULE["grenade"].split()[-1]
        total, how = self.throw(h, bonus(h, "athletics"), self.weak(h, hands=True))
        line = f"{h['name']} бросает гранату → {f['name']}: {how} = {total} против {dv}, "
        if total <= dv:
            return self.tell(line + "она взрывается в стороне.")
        self.tell(line + "взрыв!")
        harm, sixes = cast(dice)
        for x in [x for x in self.alive() if x["far"] == f["far"]][:4]:
            if (d := self.dodges(x, total)) and d[0] > total:
                self.tell(f"{x['name']} отпрыгивает ({d[0]}).")
                continue
            c = x["on"].get("cover")
            if c and c["hp"] > harm:
                c["hp"] -= harm
                self.tell(f"{x['name']}: взрыв принимает укрытие, {name(COVERS[c['id']])}.")
                continue
            x["on"].pop("cover", None)
            self.tell(f"{x['name']}: {self.land(h, x, harm, sixes, 'взрыв')}.")

    @staticmethod
    def hide(x, id=None):
        if not x["on"].get("cover"):
            id = id or dnd.luck.choice(list(COVERS))
            x["on"]["cover"] = {"id": id, "hp": int(COVERS[id]["hp"])}

    def use(self, key, text):
        """An ability: «перезарядить», «укрыться | машина»."""
        h = self.g["heroes"][key]
        what, _, whom = text.partition("|")
        whom = whom.split("|")[0].strip() if "|" in whom else whom.strip()
        a = find(what, [{"id": k, "name": v} for k, v in ABLE.items()])
        k = a["id"] if a else ""
        if not k:
            return
        if k not in can(h):
            return self.tell(f"{h['name']}: гранат не осталось." if k == "grenade" else f"{h['name']}: инъекторов не осталось." if k == "potion" else f"{h['name']} так не умеет: «{ABLE[k]}» это другая роль.")
        if k in MOVES:
            return self.move(h, k, whom)
        if k == "grenade":
            return self.grenade(key, whom)
        if k == "reload":
            w = find(whom, [WEAPONS[w] for w in h["weapons"]]) or next((WEAPONS[w] for w in h["weapons"] if left(h, w) < int(WEAPONS[w]["rounds"])), None)
            if not w or left(h, w["id"]) >= int(w["rounds"]):
                return self.tell(f"{h['name']}: всё уже заряжено.")
            if self.spend(h, "a"):
                h["rounds"][w["id"]] = int(w["rounds"])
                self.tell(f"{h['name']} меняет магазин: {name(w)}, патронов {w['rounds']}.")
        elif k == "potion":
            x = self.friend(key, whom)
            if self.whole([x]) or not self.spend(h, "a"):
                return
            h["items"]["potion"] -= 1
            n = self.heal(x, (x["abilities"]["body"] + x["abilities"]["will"]))
            self.tell(f"{h['name']} делает укол: {x['name']}, здоровье +{n}, теперь {x['hp']} из {x['max']}.")
        elif k == "aid":
            self.aid(key, self.friend(key, whom))
        elif k == "stare":
            self.stare(h, self.foe(whom))
        elif k == "flee":
            self.flee(key)
        elif k == "wait":
            if self.alive() and self.spend(h, "a"):
                self.tell(f"{h['name']} пропускает ход.")
        elif k == "help":
            x = self.friend(key, whom)
            if x is not h and self.spend(h, "a"):
                x["on"]["helped"] = {}
                self.tell(f"{h['name']} помогает: {x['name']}, следующая проверка +2.")
        elif k == "sense":
            s = find(whom, [{"id": i, "name": v} for i, v in SENSE.items()])
            if s and self.spend(h, "a"):
                h["used"]["sense"] = s["id"]
                self.tell(f"{h['name']}, боевое чутьё: теперь {SENSE[s['id']]}.")
            elif not s:
                self.tell(f"Боевое чутьё можно направить на одно из четырёх: {', '.join(SENSE.values())}.")
        elif k == "repair":
            x = self.friend(key, whom)
            if x["sp"] >= stops(x) and x["head"] >= stops(x):
                return self.tell(f"{x['name']}: броня цела.")
            if self.spend(h, "a") and self.check(key, "weaponstech" if "weaponstech" in h["skills"] else "basic tech", DC["medium"])[0]:
                x["sp"], x["head"] = [stops(x)] * 2
                self.tell(f"{x['name']}: броня снова {x['sp']}.")
        elif k == "breach":
            self.breach(key, whom)
        elif k == "backup":
            self.backup(h)
        elif k == "wheels":
            self.tell(f"{h['name']} зовёт семейную машину.") if not self.alive() else self.flee(key, True)
        else:
            self.pull(h, k)

    def move(self, h, k, whom):
        if not self.alive():
            return self.notes.append("Боя нет: перемещение ничего не решает, просто опиши.")
        f = self.foe(whom)
        if k == "cover":
            if h["on"].get("cover") and h["on"]["cover"]["hp"] > 0:
                return self.tell(f"{h['name']} уже за укрытием: {name(COVERS[h['on']['cover']['id']])}, ещё держит {h['on']['cover']['hp']}.")
            if self.spend(h, "m"):
                c = find(whom, COVERS.values()) if whom else None
                self.hide(h, c["id"] if c else None)
                c = h["on"]["cover"]
                self.tell(f"{h['name']} прячется: {name(COVERS[c['id']])}, держит {c['hp']} урона.")
        elif k == "closer":
            if not f["far"]:
                return self.tell(f"{f['name']} и так рядом.")
            if self.spend(h, "m"):
                f["far"] -= 1
                h["on"].pop("cover", None)
                self.tell(f"{h['name']} подбирается ближе: {f['name']} теперь {where(f)}.")
        elif k == "back":
            if self.spend(h, "m"):
                h["on"].pop("cover", None)
                for x in self.alive():
                    x["far"] = min(2, x["far"] + 1)
                self.tell(f"{h['name']} отходит: {', '.join(f'{x['name']} {where(x)}' for x in self.alive())}.")
        elif not f["on"].get("cover"):
            self.tell(f"{f['name']} и так на виду.")
        elif self.spend(h, "m"):
            f["on"].pop("cover")
            f["far"] = max(0, f["far"] - 1)
            h["on"].pop("cover", None)
            self.tell(f"{h['name']} обходит сбоку: {f['name']} больше не за укрытием.")

    def aid(self, key, x):
        """First aid: brings back from the brink, ties up an injury, or stops the bleeding once between two rests."""
        h = self.g["heroes"][key]
        skill, hurt_ = best(h, "first aid", "paramedic"), next((i for i in x["injuries"] if not i.get("tied") and int(INJURIES[i["id"]]["dv"])), None)
        if x["hp"] > 0 and not hurt_ and (x["hp"] >= x["max"] or x["used"].get("aid")):
            return self.tell(f"{x['name']}: перевязывать больше нечего." if x["hp"] < x["max"] else f"{x['name']}: здоровье полное.")
        if not self.spend(h, "a"):
            return
        a, b, c = NUM["stabilize"]
        if x["hp"] <= 0:
            if self.check(key, skill, c)[0]:
                self.heal(x, 1)
                self.tell(f"{x['name']} больше не на краю: здоровье 1.")
        elif hurt_:
            if self.check(key, skill, int(INJURIES[hurt_["id"]]["dv"]))[0]:
                hurt_["tied"] = True
                self.tell(f"{x['name']}: {name(INJURIES[hurt_['id']])}, перевязано до логова.")
        elif self.check(key, skill, b if x["hp"] * 2 < x["max"] else a)[0]:
            x["used"]["aid"] = 1
            self.tell(f"{x['name']}: здоровье +{self.heal(x, x['abilities']['body'] )}, теперь {x['hp']} из {x['max']}.")

    def stare(self, h, f):
        """Who looks away first."""
        if not f:
            return self.notes.append("Врагов тут нет: опиши, как это выглядит.")
        m = MONSTERS[f["id"]]
        if m["sort"] != "human" or "fearless" in m["traits"]:
            return self.tell(f"{f['name']}: взглядом не напугать.")
        if not self.spend(h, "a"):
            return
        total, how = self.throw(h, ability(h, "cool") + h["level"] // 2, self.weak(h))
        n, his = self.roll()
        cool = int(m["mind"].split()[3])
        line = f"{h['name']} смотрит в глаза: {how} = {total} против {n + cool} ({his} {signed(cool)}). "
        if total <= n + cool:
            h["on"]["shaken"] = {}
            return self.tell(line + f"{h['name']} отводит взгляд первым: до конца боя −2.")
        if total - n - cool >= 5 or f["hp"] * 2 < f["max"]:
            return self.quits(f, line + f"{f['name']} бросает драку и уходит.")
        f["on"]["shaken"] = {}
        self.tell(line + f"{f['name']} дрогнул: до конца боя −2.")

    def quits(self, f, line):
        """An enemy has had enough."""
        self.g["foes"].remove(f)
        self.g["met"] = [*self.g.get("met", []), {**f, "on": {}, "fate": "gone"}][-12:]
        self.tell(line)
        if not self.alive():
            self.over("won")

    def flee(self, key, wheels=False):
        h = self.g["heroes"][key]
        if not self.alive():
            return
        if wheels and h["used"].get("wheels"):
            return self.tell(f"{h['name']}: машина в этот заказ уже приезжала.")
        if not self.spend(h, "a"):
            return
        if wheels:
            h["used"]["wheels"] = 1
            self.tell(f"{h['name']} зовёт семейную машину, она влетает прямо в гущу.")
            return self.over("fled")
        near = min(f["far"] for f in self.alive())
        if near == 2 or self.check(key, "athletics", DC["medium"] - 2 * near)[0]:
            return self.over("fled")

    def breach(self, key, whom):
        """A netrunner reaches into a machine. Deeper hacking has its own step."""
        h, f = self.g["heroes"][key], self.foe(whom)
        if not f:
            total, how = self.throw(h, h["level"], self.weak(h))
            good = sum(total > n for n in NUM["psyche"])
            self.tell(f"{h['name']} входит в систему: {how} = {total}. " + ("Защита не пускает." if not good else "Поверхность открыта." if good == 1 else "Доступ есть." if good == 2 else "Полный доступ."))
            self.failed, self.checked = not good, True
            return self.notes.append("Взлом: " + ("не вышел, система насторожилась." if not good else "видно только простое: камеры, свет." if good == 1 else "можно открыть двери и посмотреть одну запись." if good == 2 else "система слушается, и в ней нашлось то, чего не искали."))
        if MONSTERS[f["id"]]["sort"] != "machine":
            return self.tell(f"{f['name']}: взломать можно только машину.")
        if f["far"] > 1:
            return self.tell(f"{f['name']} слишком далеко для взлома.")
        if not self.spend(h, "a"):
            return
        total, how = self.throw(h, h["level"] + (2 if "plugs" in h["ware"] else 0), self.weak(h))
        dv = NUM["psyche"][1]
        line = f"{h['name']} взламывает: {f['name']}, {how} = {total}, нужно больше {dv}. "
        if total <= dv:
            return self.tell(line + "Не вышло.")
        if f.get("opened") or total > dv + 5:  # the second time it gives up for good
            f["hp"] = 0
            return self.tell(line + "Машина отключается совсем.")
        f["opened"] = True
        f["on"]["hacked"] = {"n": 2}
        self.tell(line + "Машина замирает на два хода.")

    def backup(self, h):
        if not self.alive():
            return self.notes.append("Подкрепление приедет, когда начнётся бой: сейчас незачем.")
        if h["used"].get("backup_done"):
            return self.tell(f"{h['name']}: подкрепление в этот заказ уже вызывали.")
        if not self.spend(h, "a"):
            return
        h["used"]["backup_done"] = 1
        n = die(10)
        if n > h["level"] + 3:
            return self.tell(f"{h['name']} вызывает подкрепление: {n}, нужно не больше {h['level'] + 3}. Все машины заняты.")
        h["used"]["backup"] = 1
        self.tell(f"{h['name']} вызывает подкрепление: {n}, нужно не больше {h['level'] + 3}. Двое патрульных уже едут.")

    def pull(self, h, k):
        """What a role gets out of people: fans, rumours, a corporation, contacts. Once in a scene."""
        if self.alive():
            return self.tell(f"{h['name']}: сейчас не до того, идёт бой.")
        if h["used"].get(k):
            return self.tell(f"{h['name']}, {ABLE[k]}: в этой сцене уже было.")
        h["used"][k] = 1
        total, how = self.throw(h, h["level"], self.weak(h))
        good = sum(total > n for n in NUM["psyche"])
        self.failed, self.checked = not good, True
        self.tell(f"{h['name']}, {ABLE[k]}: {how} = {total}. " + ("Не вышло." if not good else "Кое-что есть." if good == 1 else "Хороший результат." if good == 2 else "Лучше некуда!"))
        what = {"charm": "человек перед ним становится поклонником и оказывает услугу", "rumour": "до него доходит правдивый слух о нынешнем деле", "resources": "корпорация помогает: человеком, машиной или пропуском", "contacts": "знакомый знакомого достаёт нужную вещь или сводит с нужным человеком"}[k]
        self.notes.append(f"{h['name']}: {what}. " + ("Сейчас не вышло, скажи, почему." if not good else "Выгода маленькая." if good == 1 else "Выгода настоящая." if good == 2 else "Выгода больше, чем он просил."))

    # --- the crew acts

    def act(self, key, verb, rest):
        if verb in ("attack", "able", "check"):
            {"attack": self.attack, "able": self.use, "check": self.try_}[verb](key, rest)

    def mates(self):
        for key, h in list(self.g["heroes"].items()):
            if not h.get("npc") or h.get("dead") or h.get("out") or h.get("away") or not self.alive():
                continue
            moved = self.moved
            self.left = {"a": 1, "m": 1}
            if self.fresh(h):
                order = h.pop("order", None)
                for verb, rest in ([order] if order else []) + self.idea(h):
                    if self.alive() and self.left["a"] > 0:
                        self.act(key, verb, rest)
            self.moved = moved

    def idea(self, h):
        """What a companion does by himself: helps who is on the brink, then fights. Simple, but not foolish."""
        out, all_ = [], [x for x in self.g["heroes"].values() if not x.get("dead") and not x.get("away")]
        low = min(all_, key=lambda x: x["hp"] / x["max"])
        if low["hp"] <= 0 and (h["items"].get("potion") or low is not h):
            return [("able", f"{ABLE['potion' if h['items'].get('potion') else 'aid']} | {low['name']}")]
        if low["hp"] * 3 < low["max"] and h["class"] == "medtech" and h["items"].get("potion"):
            return [("able", f"{ABLE['potion']} | {low['name']}")]
        f = self.foe("")
        if h["class"] == "netrunner" and (m := next((x for x in self.alive() if MONSTERS[x["id"]]["sort"] == "machine" and x["far"] < 2 and "hacked" not in x["on"]), None)):
            return [("able", f"{ABLE['breach']} | {m['name']}")]
        w = self.weapon(h, "", f)
        near = w["group"] != "melee" and f["far"] and reach(w["group"], f["far"] - 1) < reach(w["group"], f["far"]) - 3
        if near and h["on"].get("cover"):
            out.append(("able", f"{ABLE['closer']} | {f['name']}"))
        elif f["on"].get("cover") and die(2) == 1:
            out.append(("able", f"{ABLE['flank']} | {f['name']}"))
        elif not h["on"].get("cover") and w["group"] != "melee":
            out.append(("able", ABLE["cover"]))
        mode = " | очередь" if int(w["burst"]) and f["far"] == 1 and left(h, w["id"]) >= NUM["burst"][0] and h["skills"].get("autofire", 0) > 3 and die(3) == 1 else ""
        return [*out, ("attack", f"{name(w)} | {f['name']}{mode}")]

    # --- the enemies act

    def new(self, m, called, far, share):
        """One enemy as he comes."""
        hp = max(1, round(int(m["hp"]) * TOUGH * share))
        body, head = map(int, m["sp"].split())
        kinds = [h.split()[0] for h in m["hits"].split(";")]
        return {"id": m["id"], "of": called, "hp": hp, "max": hp, "far": 2 if far else 0 if kinds == ["melee"] else dnd.luck.choice([0, 1, 1]), "on": {}, "sp": body, "head": head, "injuries": [], "loot": self.loot(m), **({"weak": True} if share < .75 else {})}

    def worth(self):
        return worth(self.g)

    def start(self, heroes, new, surprise, hidden):
        """Who is faster. Returns the enemies who act before the heroes."""
        ours = max(self.roll()[0] + ability(h, "ref") + effect(h, "init") + (h["level"] if h["class"] == "solo" and h["used"].get("sense") == "start" else 0) for h in heroes.values()) - (5 if surprise else 0)
        theirs = {}
        for f in new:
            theirs.setdefault(f["id"], self.roll()[0] + int(MONSTERS[f["id"]]["mind"].split()[0]) - (5 if hidden else 0))
        self.tell(f"Инициатива: {'герой' if len(heroes) == 1 else 'герои'} {ours}, враги {max(theirs.values())}." + (" Враги успевают первыми." if max(theirs.values()) > ours else ""))
        return [f for f in new if theirs[f["id"]] > ours]

    def foes_act(self, those=None, one=False):
        for f in those if those is not None else list(self.g["foes"]):
            up = self.up()
            if f["hp"] <= 0 or not up or not self.alive():
                continue
            m, on = MONSTERS[f["id"]], f["on"]
            if "hacked" in on:
                on["hacked"]["n"] -= 1
                if on["hacked"]["n"] <= 0:
                    on.pop("hacked")
                self.tell(f"{f['name']} стоит и мигает лампочками.")
                continue
            if on.pop("stunned", None) is not None:
                self.tell(f"{f['name']} не может опомниться от удара.")
                continue
            if f["hp"] * 2 < f["max"] and m["sort"] == "human" and "fearless" not in m["traits"] and not f.get("brave"):
                f["brave"] = True
                if die(10) > int(m["mind"].split()[3]):
                    self.quits(f, f"{f['name']} ранен и решает, что с него хватит: он убегает.")
                    continue
            if self.g["round"] > LONG * (2 if "fearless" in m["traits"] else 1) and die(4) == 1:
                self.quits(f, f"Бой затянулся, {f['name']} отступает и скрывается." if m["sort"] == "human" else f"{f['name']} выбивается из сил и уходит из боя.")
                continue
            pinned = on.pop("pinned", None) is not None
            if pinned and die(2) == 1:
                self.tell(f"{f['name']} вжимается в укрытие и не стреляет.")
                continue
            h = up[dnd.luck.choice(list(up))]
            hits = [x.split() for x in m["hits"].split(";")]
            if f.get("disarmed"):
                hits = [x for x in hits if x[0] == "melee"] or [["melee", hits[0][1], "1d6", "1"]]
            close, shot = next((x for x in hits if x[0] == "melee"), None), next((x for x in hits if x[0] != "melee"), None)
            hit = close if close and (not shot or not f["far"] and die(2) == 1) else shot
            if hit is close and f["far"]:
                if "still" in m["traits"] or pinned:
                    continue
                if hurts(f, "slow"):
                    self.tell(f"{f['name']} хромает и не успевает подойти.")
                    f["far"] -= die(2) - 1
                    continue
                f["far"] -= 1
                on.pop("cover", None)
                if f["far"]:
                    self.tell(f"{f['name']} бежит сюда и теперь {where(f)}.")
                    continue
            elif hit is shot and f["far"] and "still" not in m["traits"] and not on.get("cover") and not f.get("hid") and die(3) == 1:
                f["hid"] = True
                self.hide(f)
                self.tell(f"{f['name']} прячется: {name(COVERS[on['cover']['id']])}.")
            elif hit is shot and f["far"] and "still" not in m["traits"] and not pinned and not hurts(f, "slow") and int(hit[1]) + 7 <= reach(hit[0], f["far"]) > reach(hit[0], f["far"] - 1):
                f["far"] -= 1  # from here he would only waste his bullets
                on.pop("cover", None)
                self.tell(f"{f['name']} подбегает: теперь {where(f)}.")
            for _ in range(int(hit[3])):
                if not h.get("dead") and not h.get("out"):
                    self.bite(f, m, h, hit)
        if self.alive() and self.g["heroes"] and not self.up():
            self.lost()

    def bite(self, f, m, h, hit):
        """One attack of an enemy."""
        melee, base = hit[0] == "melee", int(hit[1])
        base -= self.weak(f, ranged=not melee, melee=melee, hands=True) + (4 if hurts(f, "arm") else 0)
        evade = bonus(h, "evasion") - self.weak(h)
        dodge = melee or ability(h, "ref") >= NUM["dodges"][0]
        if not melee:
            dv = reach(hit[0], f["far"])
            dodge = dodge and evade + 5 > dv
        if hurts(h, "stiff"):
            dodge = False
            dv = 0 if melee else dv
        how_ = ""
        if dodge:
            n, his = self.roll()
            dv, how_ = n + evade, f" (уворот {his} {signed(evade)})"
        n, how = self.roll()
        total = n + base
        line = f"{f['name']} {'бьёт' if melee else 'стреляет'} → {h['name']}: {how} {signed(base)} = {total} против {dv}{how_}, "
        if total <= dv:
            return self.tell(line + "мимо.")
        harm, sixes = cast(hit[2])
        harm = max(1, harm // (2 if f.get("weak") else 1))
        c = h["on"].get("cover")
        if c and not melee and die(3) == 1 and "still" not in m["traits"]:
            h["on"].pop("cover")
            line += "обходит укрытие, "
        elif c and not melee:
            c["hp"] -= harm
            if c["hp"] <= 0:
                h["on"].pop("cover")
            return self.tell(line + f"но пулю принимает укрытие: {name(COVERS[c['id']])}, " + (f"ещё держит {c['hp']}." if c["hp"] > 0 else "разбито."))
        said = self.pierce(h, harm, sixes, "удар" if melee else "пуля", "", melee, hero=True)
        self.tell(line + f"попадание. {said[0].upper()}{said[1:]}. {h['name']}: здоровье {h['hp']} из {h['max']}.")
        self.drop(h)

    # --- rest, things, growing

    def rest(self, long):
        if self.alive():
            return self.tell("Во время боя не отдохнуть.")
        what = "long" if long else "short"
        if what in self.g["rested"]:
            return self.tell("В логово за этот заказ больше не успеть: время не ждёт." if long else "Привал тут уже был.")
        self.g["rested"].append(what)
        those = [h for h in self.g["heroes"].values() if not h.get("dead")]
        tech = any(h["class"] == "tech" for h in those)
        for h in those:
            h["rounds"] = {}
            for k in ("aid", "charm", "rumour", "resources", "contacts"):
                h["used"].pop(k, None)
            if long or tech:
                h["sp"], h["head"] = [stops(h)] * 2
            self.heal(h, h["max"] if long else h["abilities"]["body"] * (2 if effect(h, "mend") else 1))
            if long:
                h["injuries"] = []
        self.tell(("Логово. Раны залечены, броня цела, магазины полные. " if long else "Привал, магазины снова полные. " + ("Техник подлатал броню. " if tech else "")) + ", ".join(f"{h['name']}: здоровье {h['hp']} из {h['max']}" for h in those) + ".")

    def buy(self, key, text):
        h, x = self.g["heroes"][key], find(text, goods())
        if self.alive():
            return self.tell("Идёт бой: магазин подождёт.")
        if not x:
            return self.notes.append(f"Такого в продаже нет: {text}. Есть оружие, броня, инъекторы, гранаты, импланты, биоскульпт и терапия.")
        price = round(int(x["price"]) * (.8 if h["class"] == "fixer" else 1))
        if x["id"] in h["ware"] or x["id"] == h["armour"] or x is FORMS.get(h.get("form")) or x["id"] in h["weapons"]:
            return self.tell(f"{h['name']}: {name(x)} уже есть.")
        if x["id"] in ARMOUR and ARMOUR[x["id"]] is x and int(x["sp"]) <= int(ARMOUR[h["armour"]]["sp"]):
            return self.tell(f"{h['name']}: {name(x)} хуже той брони, что уже надета.")
        if h["gold"] < price:
            return self.tell(f"{name(x)[0].upper()}{name(x)[1:]} стоит {price} {MONEY}, а у героя {h['gold']}.")
        chrome = x["id"] in WARE and WARE[x["id"]] is x or x["id"] in FORMS and FORMS[x["id"]] is x
        tail = ""
        if chrome:
            form_ = x["id"] in FORMS and FORMS[x["id"]] is x
            loss = int(x["loss"]) if form_ else cast(x["loss"])[0]
            if loss >= h["humanity"]:
                return self.tell(f"Риппердок отказывается: человечности осталось {h['humanity']}, а «{name(x)}» отнимет {loss}. Сначала терапия.")
            size = h["abilities"]["body"]
            for w in x["ware"].split(",") if form_ else [x["id"]]:
                put_in(h, w.strip(), 0)
            h["humanity"] -= loss
            if form_:
                h["form"] = x["id"]
            if h["abilities"]["body"] != size:
                more = health(h) - h["max"]
                h["max"] += more
                h["hp"] += more
            if effect(h, "sp"):
                h["sp"], h["head"] = max(h["sp"], stops(h)), max(h["head"], stops(h))
            tail = f" Человечность −{loss}, теперь {h['humanity']}."
        elif x["id"] == "therapy":
            most = h["abilities"]["emp"] * NUM["humanity"][0] - 2 * len(h["ware"])
            if h["humanity"] >= most:
                return self.tell(f"{h['name']}: терапия сейчас ничего не добавит, человечность {h['humanity']}.")
            h["humanity"] = min(most, h["humanity"] + cast(RULE["therapy"].split()[1])[0])
            tail = f" Человечность теперь {h['humanity']}."
        elif x["id"] in ("grenade", "potion"):
            if h["items"].get(x["id"], 0) >= 5:
                return self.tell(f"{h['name']}: больше пяти с собой не унести.")
            h["items"][x["id"]] = h["items"].get(x["id"], 0) + 1
        elif x["id"] in ARMOUR:
            h["armour"] = x["id"]
            h["sp"], h["head"] = [stops(h)] * 2
        else:
            h["weapons"] = [x["id"], *h["weapons"]][:8]
        h["gold"] -= price
        self.tell(f"{h['name']} покупает: {name(x)}, {price} {MONEY}. Осталось {h['gold']}.{tail}")

    def thing(self, key, text, quiet=False):
        h, t = self.g["heroes"][key], text.strip()
        less, t = t.startswith(("-", "−")), t.lstrip("+-− ")[:40]
        if not t:
            return
        if (x := next((x for x in STUFF.values() if plain(t) in (plain(x["en"]), plain(x["ru"]))), None)) and x["id"] != "therapy":
            if not less and h["items"].get(x["id"], 0) < 5:
                h["items"][x["id"]] = h["items"].get(x["id"], 0) + 1
                self.tell(f"{h['name']} получает: {name(x)}.")
            return
        arm = next((w for w in WEAPONS.values() if w["price"] != "0" and plain(t) in (plain(w["en"]), plain(w["ru"]))), None)
        if arm and (not less or arm["id"] in h["weapons"] and len(h["weapons"]) > 1):
            h["weapons"] = [*([] if less else [arm["id"]]), *(w for w in h["weapons"] if w != arm["id"])][:8]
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
            h, n = self.g["heroes"][key], min(int(m[2]), 2000)
            if m[1] in ("-", "−"):
                if n > h["gold"]:
                    return self.tell(f"Не хватает: есть только {h['gold']} {MONEY}.")
                n = -n
            h["gold"] += n
            self.tell(f"{h['name']}: {MONEY} {signed(n)}, теперь {h['gold']}.")

    def grow(self):
        """A job is done: two skills are better, and after every second one the role."""
        for h in self.g["heroes"].values():
            if h.get("dead"):
                continue
            h["jobs"] = h.get("jobs", 0) + 1
            able = sorted((s for s in h["skills"] if 4 <= h["skills"][s] < 10), key=lambda s: -h["skills"][s] - h["abilities"][SKILLS[s]["of"]] / 100)
            main = [*able[:1], *able[1:][-1:]]  # what he does best, and what he does worst
            for s in main:
                h["skills"][s] += 1
            rank = h["jobs"] % 2 == 0 and h["level"] < TOP
            h["level"] += rank
            self.tell(f"{h['name']}: лучше {', '.join(f'{name(SKILLS[s])} ({bonus(h, s)})' for s in main)}." + (f" Ранг теперь {h['level']}!" if rank else ""))
            h.update(luck=h["abilities"]["luck"], used={k: v for k, v in h["used"].items() if k == "sense"}, rounds={}, injuries=[], temp=0)
            self.heal(h, h["max"])
            h["sp"], h["head"] = [stops(h)] * 2
            h["items"]["potion"] = max(h["items"].get("potion", 0), 1)

    # --- one message of a player

    @staticmethod
    def harms(text):
        return False

    def fresh(self, h):
        """The turn of a hero begins. Returns whether he can act."""
        self.once = set()
        h["on"].pop("slow", None) if not hurts(h, "slow") else None
        if h["hp"] <= 0 and not self.hang(h):
            return False
        if h["on"].pop("stunned", None) is not None:
            self.left["a"] = 0
            self.tell(f"{h['name']} приходит в себя после удара: действия в этот ход нет, только перемещение.")
        return True

    def do(self, key, text):
        """Carry out the referee's lines for one message. Returns the verbs that belong to the story."""
        g, story = self.g, []
        g.pop("ended", None)
        h = g["heroes"][key]
        self.lone()
        if not self.up():
            self.lost() if self.alive() else self.heal(h, 1)
        lines = self.lines(text)
        acts = lambda: [x for x in lines if x[0] in ("check", "attack", "able")]
        if self.alive() and acts() and key in g["acted"]:
            self.close()
        self.left, awake = {"a": 1, "m": 1}, True
        if h.get("out") and self.alive():  # whatever he says, the others go on
            self.tell(f"{h['name']} лежит без сознания и ничего не может.")
            g["acted"].append(key)
            lines = []
        elif self.alive() and acts():
            awake = self.fresh(h)
        if g.get("waiting") and not self.alive() and any(v in ("fight", "attack") for v, r in lines) and not any(v == "place" for v, r in lines):
            self.begin_(h["name"])
            self.fresh(h)
        n = 0
        for verb, rest in lines if awake else []:
            if verb == "mate":
                self.order(rest)
            elif verb == "luck":
                self.luck(key, rest)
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
                self.left = {"a": 1, "m": 1} if not before else self.left
                self.once = set() if not before else self.once
                if h.get("out") or h.get("dead") or g.get("ended"):
                    break
            elif verb == "check" and n < 2:
                n += 1
                self.try_(key, rest)
            elif verb in ("attack", "able"):
                self.act(key, verb, rest)
            elif verb == "buy":
                self.buy(key, rest)
            elif verb == "rest":
                self.rest(bool(re.search(r"долг|длин|ноч|логов|long|night|hideout", rest, re.I)))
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
        if self.alive() and (self.moved or not awake or h.get("out") or h.get("dead")):
            if key not in g["acted"]:
                g["acted"].append(key)
            if all(k in g["acted"] for k in self.up() if not g["heroes"][k].get("npc")):
                self.close()
        if g["foes"] and not self.alive():
            self.over("won")
        return story

    def close(self):
        """The round is over: the crew, the patrol, and then the enemies."""
        self.mates()
        for h in self.g["heroes"].values():
            if h["used"].get("backup") and self.alive():
                f = self.foe("")
                total = self.roll()[0] + 11
                dv = reach("rifle", f["far"])
                if total > dv:
                    harm, sixes = cast(WEAPONS["heavy pistol"]["dice"])
                    self.tell(f"Патрульные стреляют → {f['name']}: {total} против {dv}, попадание. {self.land({'class': '', 'used': {}, 'name': ''}, f, harm, sixes, 'пуля')}.")
                else:
                    self.tell(f"Патрульные стреляют → {f['name']}: {total} против {dv}, мимо.")
        self.once = set()
        self.foes_act()
        if self.alive():
            self.g.update(round=self.g["round"] + 1, acted=[])
        elif self.g["foes"]:
            self.over("won")

    def try_(self, key, text):
        h = self.g["heroes"][key]
        parts = [p.strip() for p in text.split("|")] + ["", ""]
        skill = find(parts[0], SKILLS.values())
        if not skill:
            return
        t = plain(" ".join(parts[1:]))
        dc = DC["very"] if re.search(r"очень|very", t) else DC["hard"] if re.search(r"труд|слож|hard", t) else DC["easy"] if re.search(r"легк|прост|easy", t) else DC["medium"]
        if self.alive() and not self.spend(h, "a"):
            return
        won, total = self.check(key, skill["id"], dc, bool(re.search(r"\bпреимущ", t)), "помех" in t)
        self.failed, self.checked = not won, True
        there = self.alive()
        if won and there and skill["id"] in TALK and all(MONSTERS[f["id"]]["sort"] == "human" and "fearless" not in MONSTERS[f["id"]]["traits"] for f in there):
            if total > DC["hard"] or any(f["hp"] * 2 < f["max"] for f in self.g["foes"]):
                self.over("peace")
            else:
                self.notes.append("Враги слушают, но ещё не сдаются.")
        elif won and there and skill["id"] == "stealth":
            self.hide(h)
            self.tell(f"{h['name']} исчезает из виду: {name(COVERS[h['on']['cover']['id']])}.")

    # --- for the eyes

    def exactly(self):
        return "; ".join(f"{f['name']}: здоровье {f['hp']} из {f['max']}, броня {f['sp']}, {where(f)}" for f in self.g["foes"])

    def status(self):
        if not self.alive():
            return ""
        return "; ".join([f"{h['name']}: " + ("без сознания" if h.get("out") else "на краю" if h["hp"] <= 0 else f"здоровье {h['hp']} из {h['max']}") + (", за укрытием" if h["on"].get("cover") else "") for h in self.g["heroes"].values() if not h.get("away") and not h.get("dead")] + [f"{f['name']}: {state(f)}, {where(f)}" for f in self.g["foes"]]) + "."


def by_body(h):
    """How hard the bare hand of this hero is."""
    return next(d for n, d in (x.split(":") for x in RULE["fists"].split()) if ability(h, "body") <= int(n))


FISTS = {"id": "fists", "en": "bare hands", "ru": "голые руки", "skill": "brawling", "dice": "1d6", "times": "2", "rounds": "0", "hands": "0", "group": "melee", "burst": "0", "price": "0"}
MODES = {"burst": ", очередь", "shells": ", дробь"}
SPOTS = {"head": ", в голову", "leg": ", в ногу", "hand": ", в руку"}
