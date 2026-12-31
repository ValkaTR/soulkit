"""What a character can take in the paw: a sword, a shield. «Возьми меч», «убери меч», «меч на плечо», «в стойку», and whatever forms the thing has.

Only for a body that is a real user of Resonite (avatar.py), for it is Resonite's own way of equipping: everybody sees it as with any player, and the thing goes when the user goes.
What there is lies in gear/ of the character's folder: gear.json and the .resonitepackage files it names. Without that folder nothing here does anything. The things are other people's work as a rule, so the folder is closed to git.

  [{"name": "меч", "title": "Зангецу", "words": "меч\\\\w*|sword", "file": "sword.resonitepackage", "post": true,
    "forms": [{"name": "Шикай", "words": "шикай"}, {"name": "Банкай", "words": "банкай"}]}]

forms: in the order in which the BooleanSwitcher of the thing counts them; the second button of the tool changes from one to the next. The first button is never pressed: with a weapon nobody knows what it does to people.
post: it is taken out when somebody asks the character to stay and guard. grip: how it lies in the paw, written here when the host has put it right by hand and says «запомни, как держишь меч».
asked() is code and no model, for both languages at once."""
import json, os, pathlib, re, threading, time

import steps
from trouble import trouble

FOLDER, FILE, TAG = "gear", "gear.json", "soulkit gear"
TAKE, AWAY, FORM, POSE, GRIP, SWAP = "take", "away", "form", "pose", "grip", "swap"
SHOULDER, GUARD = "shoulder", "guard"
PATIENCE, ALIGN = 50_000, 1.0  # milliseconds for unpacking; seconds in which Resonite lays the thing into the paw
# where the hand is held, for somebody 1.6 m high: the blade goes along the thumb
POSES = {SHOULDER: {"at": {"aside": .2, "up": -.44, "ahead": .24}, "fingers": {"up": .75, "ahead": .6}, "back": {"aside": 1}},
         GUARD: {"at": {"aside": .1, "up": -.62, "ahead": .36}, "fingers": {"aside": -.1, "up": -.35, "ahead": .94}, "back": {"aside": 1}}}
STANCES = {SHOULDER: r"(?:положи |закинь |держи )?(?:{it} )?на плеч[оеу]|вольно|(?:put |rest )?(?:your |the )?(?:{it} )?on (?:your |the )?shoulder|at ease",
           GUARD: r"(?:встань |стань )?(?:в (?:боевую )?(?:стойку|позицию)|на ?изготовку|к бою|защищайся)|{it} (?:наготове|наизготовку|перед собой)|(?:держи )?{it} (?:наготове|перед собой)|(?:get )?(?:in|into) (?:a )?(?:fighting |battle )?stance|on guard|en garde|ready your {it}"}
TAKES = r"(?:возьми(?:-ка)?|бери|достань|доставай|вытащи|вынь|обнажи|покажи|вооружись|take(?: out)?|draw|grab|get(?: out)?|pull out|unsheathe|show(?: me| us)?|equip)"
PUTS = r"(?:убери|спрячь|положи|опусти|убирай|прячь|отложи|put away|put down|sheathe?|hide|drop|unequip|stow)"
FILL = r"(?: (?:свой|свою|твой|твою|этот|мой|в|лапу|лапы|руку|руки|лапки|обратно|на место|снова|опять|ножны|пока|теперь|плиз|пожалуйста|please|your|the|a|away|now|again|out|back|in|paw|paws|hand|hands|into|to|us|me|down))*"
ABOUT = re.compile(r"\bоруж|\bвооруж|\bснаряжени|\bв лап(?:ах|е|ке|ках)\b|\bweapon|\barmed\b|\bin your (?:paw|hand)s?\b", re.I)
# what people say around it, above all aloud: «Так, ну давай, возьми меч ещё раз»
LEAD = re.compile(r"^(?:(?:так|ну|да|нет|о|ага|вот|а|и|но|окей|ок|хорошо|ладно|отлично|супер|давай(?:те)?|ка|эй|слушай|смотри|теперь|тогда|сейчас|потом|снова|опять|еще раз|попробуй|пробуй|пожалуйста|можешь|сможешь|ты|а ну|тест|проверка|so|well|ok|okay|now|then|alright|all right|right|yes|no|hey|good|great|once more|try to|try|please|can you|could you|will you|would you|let us|lets|let's) )+")
TAIL = re.compile(r"(?: (?:пожалуйста|плиз|а|ну|давай|еще раз|снова|опять|теперь|сейчас|уже|наконец|быстро|скорее|please|now|again|once more|quickly|already))+$")
SAYS = {"ru": {TAKE: "Достаю {name}.", AWAY: "Убираю {name}.", "form": "{form}!", SHOULDER: "На плечо.", GUARD: "Я в стойке.", GRIP: "Запоминаю: {name} держу вот так.", "none": "Сейчас у меня в лапе ничего нет.", "has": "{name} уже у меня в лапе.",
               "fail": "Не получается, {name} не даётся в лапу.", "old": "Мой мод для Resonite ещё старый, он так не умеет. Обнови меня, и получится.", "same": "Это уже {form}.", "host": "Запомнить новый хват может велеть только хост."},
        "en": {TAKE: "Drawing my {name}.", AWAY: "Putting my {name} away.", "form": "{form}!", SHOULDER: "On my shoulder.", GUARD: "I am on guard.", GRIP: "I will remember: this is how I hold my {name}.", "none": "There is nothing in my paw right now.", "has": "My {name} is in my paw already.",
               "fail": "It does not work, my {name} will not come to my paw.", "old": "My Resonite mod is too old for that. Update me, and it will work.", "same": "This is {form} already.", "host": "Only the host can have me remember a new grip."}}


def load(home):
    """What this character has, or nothing."""
    try:
        return [x for x in json.loads((pathlib.Path(home) / FOLDER / FILE).read_text(encoding="utf-8")) if x["name"] and x["file"] and re.compile(x["words"])]
    except FileNotFoundError:
        return []
    except (OSError, ValueError, KeyError, TypeError, re.error) as e:
        trouble("снаряжение:", e, 300)
        return []


def keep(home, all_):
    folder = pathlib.Path(home) / FOLDER
    if not (folder / ".gitignore").exists():
        (folder / ".gitignore").write_text("*\n")
    new = folder / (FILE + ".tmp")
    new.write_text(json.dumps(all_, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(new, folder / FILE)


def asked(text, names, all_):
    """What these words want: (TAKE, thing), (AWAY, thing), (FORM, thing, which), (SWAP, thing), (POSE, which), (GRIP, thing), or None."""
    import settings  # which needs much else
    if not all_ or len(text or "") > 90 or re.search(r"\bне (?!забудь)|\bdon'?t\b|\bdo not\b", text, re.I):
        return None
    said = settings.plain(re.sub(r"[-–—]", " ", text), names)
    said = TAIL.sub("", LEAD.sub("", said + " ").strip()) or said
    short = len(said.split()) <= 9 and not re.search(r"\b(?:как|какой|почему|зачем|что|кто|если|когда|купил\w*|how|why|what|which|who|if|when)\b", said)
    for x in all_:
        it = f"(?:{x['words']})"
        if re.fullmatch(rf"(?:запомни|сохрани|remember)(?: \w+){{0,3}} (?:хват|(?:держишь|держать|лежит|hold|holding)(?: \w+)?(?: {it})?|grip)(?: \w+)?", said):
            return GRIP, x
        for i, f in enumerate(x.get("forms") or []):
            if re.fullmatch(rf"(?:{TAKES} |покажи |сделай |давай |включи |теперь |прими |turn (?:it )?into |go |do |show |use )?(?:форм[уа] )?(?:{f['words']})(?: форм[ау])?{FILL}", said):
                return FORM, x, i
        if x.get("forms") and re.fullmatch(rf"(?:смени|измени|поменяй|переключи|change|switch) (?:форму|вид|form)(?: {it}| меча| of \w+| \w+)?|преврати {it}|{it} превратись|transform(?: your)? {it}", said):
            return SWAP, x
    those = "|".join(x["words"] for x in all_)
    for pose, words in STANCES.items():
        if re.fullmatch(words.replace("{it}", f"(?:{those})") + FILL, said):
            return POSE, pose
    for x in all_:
        it = f"(?:{x['words']})"
        if re.fullmatch(rf"{PUTS}{FILL} {it}{FILL}|{it} (?:убери|спрячь|в ножны){FILL}|put (?:your |the )?{it} (?:away|down|back)", said) or short and re.search(rf"\b{PUTS}(?: \w+){{0,2}} {it}\b", said):
            return AWAY, x
        if re.fullmatch(rf"{TAKES}{FILL} {it}{FILL}|{it} (?:в (?:лапу|руку|лапы|руки)|достань|возьми)|(?:где|а где) (?:твой )?{it}|к оружию|to arms|(?:взять|достать|вытащить) {it}", said) or short and re.search(rf"\b{TAKES}(?: \w+){{0,2}} {it}\b", said):
            return TAKE, x
    return None


def spoken(x, lang):
    return x["name"] if lang != "en" else x.get("name_en") or x["name"]


class Gear:
    def __init__(self, w, home, say=lambda t: None):
        """w: the world; home: the folder of the body; say: what is said aloud."""
        self.w, self.home, self.say, self.lock = w, pathlib.Path(home), say, threading.RLock()
        self.now = None      # {"x": the thing, "id": its slot, "side": the paw, "pose", "world", "guard": taken only for the post}

    def all(self):
        return load(self.home)

    def held(self):
        """What is in the paw in this world, or None."""
        n = self.now
        return n if n and n["world"] == self.w.name else None

    def paw(self):
        return steps.LEFT if steps.handed(self.home) == steps.LEFT else steps.RIGHT

    def free(self, side):
        """The paw for a wave: not the one that holds something."""
        n = self.held()
        return side if not n or n["side"] != side else steps.RIGHT if side == steps.LEFT else steps.LEFT

    def root(self):
        """The slot of the own body, None while just arriving. Never by "isLocal": in the whole program that means the host, and the sword would go into the paw of the host."""
        return (self.w.myself().get("rootSlot") or {}).get("$ref")

    def hand(self, side):
        """The component of Resonite that holds tools on that side."""
        if not (root := self.root()):
            raise KeyError("rootSlot")
        for h in self.w.call("find_components", rootId=root, typePattern="^InteractionHandler$")["matches"]:
            if str(self.w.call("reflect_get", target=h["id"], path="Side.Value").get("value")).casefold() == side:
                return root, h["id"]
        raise KeyError("InteractionHandler")

    def shelf(self):
        """The slot of this world in which Resonite keeps the pictures and meshes of what is unpacked, and what lies there: (id, {id: name})."""
        for s in self.w.call("ls", id="Root")["children"]:
            if s["name"] == "Assets":
                return s["id"], {c["id"]: c["name"] for c in self.w.call("ls", id=s["id"])["children"]}
        return None, {}

    def clear(self):
        """Whatever an earlier life has left in the paws."""
        if not self.all():
            return
        try:
            root = self.root()
            if not root:  # only just arriving: then there is nothing in the paws either
                return
            for place in filter(None, (root, self.shelf()[0])):
                for s in self.w.call("find_slots", rootId=place, tagPattern=f"^{TAG}$")["matches"]:
                    if s.get("tag") == TAG:
                        self.w.call("destroy", id=s["id"], undoable=False)
            for side in (steps.LEFT, steps.RIGHT):
                self.w.call("user_hold", side=side, stop=True)
        except Exception as e:
            if getattr(self.w, "lost", None):
                raise
            if "unknown tool" not in str(e).casefold():  # an older mod, which cannot hold a paw either
                trouble("снаряжение, прибрать лапы:", e, 300)

    def take(self, x, guard=False, pose=SHOULDER):
        """Into the paw. Returns whether it is there."""
        with self.lock:
            if (n := self.held()) and n["x"]["file"] == x["file"]:
                return True
            self.away()
            side, thing, parts, call = self.paw(), None, [], self.w.call
            try:
                root, hand = self.hand(side)
                file = self.home / FOLDER / pathlib.Path(x["file"]).name
                me = call("get_slot_transform", id=root)["global"]["position"]
                before = self.shelf()[1]
                thing = call("import_package", path=str(file), parentId=root, position={**me, "y": me["y"] - 30}, timeoutMs=PATIENCE)["root"]  # out of sight until it is in the paw
                thing = thing["$ref"] if isinstance(thing, dict) else thing
                call("update_slot", id=thing, tag=TAG, persistent=False)
                parts = [i for i, name in self.shelf()[1].items() if i not in before and name.endswith("- Assets")]
                for i in parts:  # they are to go with it, and never to be saved with the world of somebody else
                    call("update_slot", id=i, tag=TAG, persistent=False)
                tool = next(c["id"] for c in call("find_components", rootId=thing, typePattern="Tool$", limit=20)["matches"])
                self.pose(pose, side)
                if call("call_method", target=hand, method="Equip", args=[{"$ref": tool}, True]).get("returned") is not True:
                    raise ValueError("Resonite does not let it be equipped")
                self.now = {"x": x, "id": thing, "parts": parts, "side": side, "hand": hand, "pose": pose, "world": self.w.name, "guard": guard}
                self.hold_fast(thing, tool)
                if g := (x.get("grip") or {}).get(side):
                    time.sleep(ALIGN)
                    call("update_slot", id=thing, position=g["position"], rotation=g["rotation"], scale=g["scale"])
                print("в лапе:", x["name"], f"({'левой' if side == steps.LEFT else 'правой'})", flush=True)
                return True
            except Exception as e:
                if getattr(self.w, "lost", None):
                    raise
                trouble("взять в лапу:", e)
                try:
                    call("user_hold", side=side, stop=True)
                    for i in filter(None, (thing, *parts)):
                        call("destroy", id=i, undoable=False)
                except Exception as e2:
                    trouble("взять в лапу, прибрать:", e2)
                return False

    def hold_fast(self, thing, tool):
        """Whoever only wants to put it right would take it out of the paw, and into the own hand, with the first grab. A gizmo works all the same."""
        try:
            for c in self.w.call("find_components", rootId=thing, typePattern="^Grabbable$", limit=20)["matches"]:
                self.w.call("update_component", id=c["id"], members={"Enabled": False})
            self.w.call("update_component", id=tool, members={"BlockRemoteEquip": True})
        except Exception as e:
            if getattr(self.w, "lost", None):
                raise
            trouble("удержать в лапе:", e)

    def stolen(self):
        """Somebody has it all the same: then the paw is empty. What they hold goes with the next «возьми меч»."""
        n = self.held()
        if not n:
            return
        try:
            i, root = n["id"], self.root()
            for _ in range(60):
                if not i or i == root:
                    break
                i = self.w.call("get_slot", id=i, depth=0).get("parent")
            gone = i != root
        except Exception as e:  # there is no such slot any more
            if getattr(self.w, "lost", None):
                raise
            gone = True
        if gone:
            print("из лапы забрали:", n["x"]["name"], flush=True)
            self.away()

    def away(self):
        """The paw is empty again, and the thing gone from the world."""
        with self.lock:
            n, self.now = self.held(), None
            if not n:
                return False
            for tool, args in (("call_method", {"target": n["hand"], "method": "Dequip", "args": [False]}), *(("destroy", {"id": i, "undoable": False}) for i in (n["id"], *n["parts"])), ("user_hold", {"side": n["side"], "stop": True})):
                try:
                    self.w.call(tool, **args)
                except Exception as e:
                    if getattr(self.w, "lost", None):
                        raise
                    trouble("убрать из лапы:", e)
            return True

    def pose(self, pose, side=None):
        """Returns whether the mod can do that. Without it Resonite holds the thing as somebody at a screen does."""
        n = self.held()
        try:
            self.w.call("user_hold", side=side or n["side"], **{**POSES[pose], **((n["x"].get("poses") or {}).get(pose, {}) if n else {})})
        except Exception as e:
            if getattr(self.w, "lost", None):
                raise
            trouble("поза с вещью, этот мод её ещё не умеет:", e)
            return False
        if n:
            n["pose"] = pose
        return True

    def form(self):
        """Which form the thing has now, as its own switch says, or None."""
        n = self.held()
        if not n or not n["x"].get("forms"):
            return None
        s = self.w.call("find_components", rootId=n["id"], typePattern="^BooleanSwitcher$", limit=5)["matches"]
        i = s and self.w.call("reflect_get", target=s[0]["id"], path="ActiveIndex.Value").get("value")
        return i if isinstance(i, int) and 0 <= i < len(n["x"]["forms"]) else None

    def change(self, to):
        """Into this form, by the button of the thing itself, for then its sounds and sparks come too; or else by hand. Returns whether it has it now."""
        n = self.held()
        try:
            for _ in n["x"]["forms"]:
                if (was := self.form()) == to:
                    return True
                self.w.call("tool_press", side=n["side"], button="secondary")
                if not self.becomes(lambda now: now != was):
                    break
                time.sleep(.3)  # until the button is up again
        except Exception as e:
            if getattr(self.w, "lost", None):
                raise
            trouble("кнопка вещи в лапе:", e)
        return self.form() == to or self.force(to)

    def becomes(self, good, seconds=2):
        end = time.time() + seconds
        while not good(self.form()):
            if time.time() > end:
                return False
            time.sleep(.1)
        return True

    def force(self, to):
        """The number behind the switch is written straight into the flux that drives it: a store, as most makers have it."""
        call, n = self.w.call, self.held()
        find = lambda what: call("find_components", rootId=n["id"], typePattern=what, limit=100)["matches"]
        target = lambda c, m: ((call("get_component", id=c)["members"].get(m) or {}).get("target") or {}).get("$ref")
        try:
            index = call("reflect_get", target=find("^BooleanSwitcher$")[0]["id"], path="ActiveIndex")["value"]["$ref"]
            driver = next(target(p["id"], "Node") for p in find("^Proxy<int>$") if target(p["id"], "Drive") == index)
            node = target(driver, "Value")
            store = next(s["id"] for s in find("^Store<int>$") if target(s["id"], "Node") == node)
            call("update_component", id=store, members={"Value": to})
            print("форма вещи: переключила напрямую, кнопка не помогла", flush=True)
            return self.becomes(lambda now: now == to)
        except (KeyError, IndexError, StopIteration, TypeError) as e:
            trouble("форма вещи:", e)
            return False

    def remember(self):
        """How the thing lies in the paw now, for ever."""
        n = self.held()
        t = self.w.call("get_slot_transform", id=n["id"])["local"]
        all_ = self.all()
        for x in all_:
            if x["file"] == n["x"]["file"]:
                x["grip"] = {**(x.get("grip") or {}), n["side"]: {k: t[k] for k in ("position", "rotation", "scale")}}
                n["x"] = x
        keep(self.home, all_)

    def do(self, one, lang, host):
        """What asked() has understood. It takes seconds."""
        s, what = SAYS["en" if lang == "en" else "ru"], one[0]
        self.stolen()
        n = self.held()
        x = one[1] if what != POSE else n and n["x"]
        name = spoken(x, lang) if x else ""
        try:
            if what == TAKE:
                if n and n["x"]["file"] == x["file"]:
                    n["guard"] = False
                    return self.say(s["has"].format(name=name[:1].upper() + name[1:]))
                self.say(s[TAKE].format(name=name))
                if not self.take(x):
                    self.say(s["fail"].format(name=name))
            elif what == AWAY and n:
                self.say(s[AWAY].format(name=name))
                self.away()
            elif what in (FORM, SWAP):
                if not n and not self.take(x, pose=GUARD):
                    return self.say(s["fail"].format(name=name))
                was = self.form()
                to = one[2] if what == FORM else ((was or 0) + 1) % len(x["forms"])
                form = x["forms"][to]["name" if lang != "en" else "name_en" if "name_en" in x["forms"][to] else "name"]
                if n and was == to:
                    return self.say(s["same"].format(form=form))
                self.pose(GUARD)
                self.say(s["form"].format(form=form))
                if not self.change(to):
                    self.say(s["fail"].format(name=name))
            elif not n:
                self.say(s["none"])
            elif what == POSE:
                self.say(s[one[1]] if self.pose(one[1]) else s["old"])
            elif not host:
                self.say(s["host"])
            else:
                self.remember()
                self.say(s[GRIP].format(name=name))
        except Exception as e:
            if getattr(self.w, "lost", None):
                raise
            trouble("снаряжение:", e)
            self.say(s["old"] if "unknown tool" in str(e).casefold() else s["fail"].format(name=name))

    def post(self, on):
        """Asked to stay and guard: what is meant for that is taken out, and put away when nobody needs a guard any longer."""
        self.stolen()
        n = self.held()
        if on and not n and (x := next((x for x in self.all() if x.get("post")), None)):
            self.take(x, guard=True, pose=GUARD)
        elif not on and n and n["guard"]:
            self.away()

    def card(self, lang, text=""):
        """For the prompt: what it holds, always; what it has put away, only when somebody speaks of it, or a small mind speaks of nothing else."""
        n, all_ = self.held(), self.all()
        if not all_ or not n and not ABOUT.search(text) and not any(re.search(rf"\b(?:{x['words']})\b", text, re.I) for x in all_):
            return ""
        title = lambda x: f"{spoken(x, lang)} «{x['title']}»" if x.get("title") else spoken(x, lang)
        if n:
            i = None
            try:
                i = self.form()
            except Exception as e:
                trouble("снаряжение, форма:", e, 300)
            f = f", {n['x']['forms'][i]['name']}" if i is not None else ""
            return f"In your {n['side']} paw you hold: {title(n['x'])}{f}. Everybody sees it. You hurt nobody with it.\n" if lang == "en" else f"В {'левой' if n['side'] == steps.LEFT else 'правой'} лапе ты держишь: {title(n['x'])}{f}. Это видят все. Никого им не ранишь.\n"
        those = ", ".join(map(title, all_))
        return f"Put away, not in your paws now: {those}. You cannot take it out yourself, so never say that you hold it: the program does it when it hears just these words: take your {spoken(all_[0], lang)}. Ask them to say exactly that.\n" if lang == "en" else f"Есть у тебя, но сейчас убрано, в лапах пусто: {those}. Никогда не говори, что это уже у тебя в лапах. Достаёт программа, и только когда слышит ровно такие слова: возьми {spoken(all_[0], lang)}. Попроси повторить именно так.\n"
