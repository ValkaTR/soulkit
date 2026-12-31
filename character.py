"""Who wakes up. Each character lives in characters/<id>/ with everything that is theirs, so nothing gets from one to another:

  soul.md          character and rules
  character.json   name ("full_name": for the name tag, "ShorohAI" for example), looks, fixed phrases: see characters/_template and tools/new_character.py
  config.json      only what differs from the shared config.json (another mind, no debug log ...); optional
  voice.wav        whose voice to speak with, or voice_she.wav and voice_he.wav; voice.txt (voice_she.txt, voice_he.txt), or else "voice_text" in character.json, says what is heard in it, word for word; optional
  body/, music/    the avatar and the melodies; optional
  and the private part: diary.md, state.json, wisdom.json, beliefs.json, profiles/, album/, logs/, clicks.jsonl, forgotten.jsonl

A character may have a second self who speaks another language ("selves": {"en": id} here, "self_of" and "tongue" there): she shares the body and the voice, and nothing of the private part. See tongue.py.
"character" in the shared config.json says who wakes up by default, --who <id> somebody else. One at a time.
The prompts in the code speak of Soul («Душа»), a small AI critter, a she; nobody has that name. retell() turns them into those of the character who is awake:
by "cases", "kinds", "looks", "manner" and, for single phrases, "words" in character.json.
"""
import datetime, fcntl, json, os, pathlib, re, sys

import models
import names as namebook

HERE = pathlib.Path(__file__).resolve().parent
ALL = pathlib.Path(os.environ.get("SOULKIT_CHARACTERS") or HERE / "characters")  # the tests bring characters of their own
PRIVATE = ("diary.md", "state.json", "wisdom.json", "beliefs.json", "profiles", "album", "logs", "clicks.jsonl", "forgotten.jsonl", "letters.json")
CASES = ("Душа", "Души", "Душе", "Душу", "Душой")  # who, of, to, whom, by
KINDS = ("маленькая зверушка-ИИ", "маленькой зверушки-ИИ", "маленькой зверушке-ИИ", "маленькую зверушку-ИИ", "маленькой зверушкой-ИИ")
LOOKS = "Ты зверушка."
MANNER = "любопытной, игривой, нежной."
HE = {"родилась": "родился", "появилась": "появился", "свободна": "свободен", "погуляла": "погулял", "телепортировалась": "телепортировался", "сама": "сам", "научилась": "научился", "самой": "самого", "рада": "рад", "получила": "получил", "забыла": "забыл", "видела": "видел", "слушала": "слушал", "заметила": "заметил", "закрыла": "закрыл", "попробовала": "попробовал", "разглядела": "разглядел", "она": "он",
      "сказала": "сказал", "слышала": "слышал", "услышала": "услышал", "разобрала": "разобрал", "смогла": "смог", "нашла": "нашёл", "передала": "передал", "ждала": "ждал",
      "русская": "русский", "английская": "английский", "английской": "английского", "другая": "другой", "каждой": "каждого", "ей": "ему"}
SELF = {"Ты она.": "Ты он.", "Душа она:": "Душа он:", "она «она»": "он «он»", "Она «она»": "Он «он»", "«рада», «немного растеряна»": "«рад», «немного растерян»", "немного обижена |": "немного обижен |"}  # in the prompts


def host():
    """Whose program this is, from the shared config.json: the name in Resonite, and what friends say."""
    cfg = json.loads((HERE / "config.json").read_text())
    called = cfg.get("host_called") or {}
    return cfg.get("host_name") or "Host", called.get("язык ru"[-2:]) or [], cfg.get("host_is", "he") != "she", [n for some in called.values() for n in some]


HOST, _names, HOST_HE, NAMES = host()
CALLED = (_names or [HOST])[0]  # as a friend would say it
NAMED = "|".join(re.escape(re.sub(r"(?<=\w\w)[\u0430\u044f\u0439\u044c]$", "", n.lower())) for n in NAMES or [HOST])  # the beginning of each, for patterns



def mine(text, he=None):
    """What is written in a file of a character, in world/ or in claude_rules.md: {host} is the host's name in Resonite, {host_called} what friends say; of {she|he} the word that fits the character."""
    he = me.he if he is None else he
    return re.sub(r"\{([^{}|\n]*)\|([^{}|\n]*)\}", lambda m: m[1 + he], text).replace("{host}", HOST).replace("{host_called}", CALLED)


def settings(home):
    """The shared config.json with the character's own on top. Read anew each time, so both can be tuned while somebody is awake."""
    cfg, home = json.loads((HERE / "config.json").read_text()), pathlib.Path(home)
    try:  # a second self has the settings of the first one, too: they share the body and the computer
        first = json.loads((home / "character.json").read_text()).get("self_of")
    except (OSError, ValueError, AttributeError):
        first = None
    for own in ([home.parent / first / "config.json"] if first else []) + [home / "config.json"]:
        if own.exists():
            for k, v in json.loads(own.read_text()).items():
                cfg[k] = {**cfg[k], **v} if isinstance(v, dict) and isinstance(cfg.get(k), dict) else v
    models.lay(cfg)
    cfg.update(ACCOUNTS.get(os.environ.get("SOULKIT_AS"), {}))
    return cfg


ACCOUNTS = {"host": {"body": "object", "resonite": {}}, "own": {"body": "user"}}  # start.sh --as: a thing in the world of the host, or a user of Resonite
TURNS = {"/он": "he", "/она": "she", "/he": "he", "/she": "she"}  # typed in the console, for a character who can be either
EITHER = "she|he"  # "gender" of a character who can be either: "character_is" in config.json says which (the own one before the shared one, see turn()), and the files hold {she|he} for every word that differs


def male(gender):
    """он or he, or a word like male and мужской, in either language: by length and first letter, for this module is translated too."""
    g = gender.strip().lower()
    return len(g) == 2 or g[:1] in (chr(0x6d), chr(0x43c))


def everyone():
    """The ids of all characters. A name with _ in front is a template."""
    return sorted(p.parent.name for p in ALL.glob("*/character.json") if re.fullmatch(r"[a-z0-9][a-z0-9_-]*", p.parent.name))


def usual():
    """Who wakes up if nobody is named, from the shared config.json."""
    id = json.loads((HERE / "config.json").read_text()).get("character")
    return id if id in everyone() else next((i for i in everyone() if not Character(i).get("self_of")), None) or sys.exit(f"{ALL}: никого нет")


def source(name):
    """The soul.md of the usual character or the shared config.json, for tests and tools."""
    return ALL / usual() / name if name == "soul.md" else HERE / name


def called():
    """The names of all characters in all their forms, small letters: words that say nothing about a picture, a person or an answer."""
    out = set()
    for i in everyone():
        try:
            c = Character(i)
            out |= {w.casefold() for w in (*c.cases, c.latin, c.get("full_name") or c.latin, *c.get("also", ()))}
        except ValueError:
            continue
    return sorted(out)


class Character:
    def __init__(self, id):
        if id not in everyone():
            raise ValueError(f"нет такого персонажа: {id}. Есть: {', '.join(everyone())}")
        self.id, self.home = id, ALL / id
        try:
            text = (self.home / "character.json").read_text()
            gender = json.loads(text)["gender"]
            self.either = gender == EITHER
            if self.either:
                gender = "он" if male(settings(self.home).get("character_is") or "she") else "она"
            self.he = male(gender)
            d = {**json.loads(mine(text, self.he)), "gender": gender}
            self.stem = d["latin"]  # what her things in the world are called, whatever she is called
            kin = self.kin()
            self.first = ALL / (d.get("self_of") or kin.get("self_of") or id)  # where the settings of both selves stand
            self.renamed = self.given()
            d, self.swap = namebook.lay({**kin, **d}, self.renamed)
            self.name, self.latin = d["name"], d["latin"]
            self.cases, self.kinds = ([d[k]] * 5 if isinstance(d[k], str) else d[k] for k in ("cases", "kinds"))
            if len(self.cases) != 5 or len(self.kinds) != 5:
                raise ValueError("в cases и kinds нужно по пять форм")
            if not (self.home / "soul.md").exists():
                raise ValueError("нет soul.md")
        except (OSError, ValueError, KeyError, TypeError) as e:
            raise ValueError(f"characters/{id}: {e!r}") from e
        self.data = d
        self.tag = d.get("full_name") or f"{self.latin} (AI)"  # above the head, like the name of a user

    def turn(self, to):
        """From now on "she" or "he", also while awake: everybody who knows this character looks here."""
        file = self.home / "config.json"
        own = json.loads(file.read_text()) if file.exists() else {}
        new = file.with_name(file.name + ".tmp")
        new.write_text(json.dumps({**own, "character_is": to}, ensure_ascii=False, indent=2) + "\n")
        new.replace(file)
        self.__init__(self.id)

    def given(self):
        """The name the host has given her, as names.new() makes it, or {}."""
        try:
            return json.loads((self.first / "config.json").read_text()).get("renamed") or {}
        except (OSError, ValueError, AttributeError):
            return {}

    def first_name(self):
        """The name she was made with, for names.new() again."""
        d = json.loads((self.first / "character.json").read_text())
        return {**namebook.new(d["name"], self.he, d["latin"], [d["cases"]] * 5 if isinstance(d["cases"], str) else d["cases"]), "first": True}

    def made(self, id=None):
        """The name in the file of this self, or of the other one."""
        return json.loads((ALL / (id or self.id) / "character.json").read_text())["name"]

    def other_name(self):
        """What the other self is called: her name in the other language."""
        other = self.get("self_of") or next(iter((self.get("selves") or {}).values()), None)
        if self.swap:
            return self.renamed["name" if self.get("tongue") == "en" else "latin"]
        try:
            return self.made(other) if other else self.latin
        except (OSError, ValueError, KeyError):
            return self.latin

    def rename(self, new):
        """Another name from now on, also while awake. new: see names.new(). Her other self has to be made anew by the caller."""
        file = self.first / "config.json"
        own = json.loads(file.read_text()) if file.exists() else {}
        made = json.loads((self.first / "character.json").read_text())
        was = [w for w in dict.fromkeys([*(self.renamed.get("was") or ()), *((self.renamed["name"], self.renamed["latin"]) if self.renamed.get("name") else (made["name"], made["latin"]))]) if w not in (new["name"], new["latin"])]
        put = file.with_name(file.name + ".tmp")
        put.write_text(json.dumps({**own, "renamed": {**new, "at": str(datetime.date.today()), "was": was}}, ensure_ascii=False, indent=2) + "\n")
        put.replace(file)
        self.__init__(self.id)

    def soul(self, home=None):
        """Her soul.md, with the name she has now: {name}, {full_name}, {latin} and {other_name}, that in the other language. A name that stands there in letters is exchanged, too."""
        text = mine(((home or self.home) / "soul.md").read_text(), self.he)
        for k, v in (("{name}", self.name), ("{full_name}", self.get("full_name") or self.latin), ("{latin}", self.latin), ("{other_name}", self.other_name())):
            text = text.replace(k, v)
        text = namebook.exchange(text, self.swap)
        was = [w for w in self.renamed.get("was") or () if w.isascii() == self.name.isascii()] or self.renamed.get("was")
        if was and self.swap and self.made() not in was:  # one who has another name in this language, not only other letters
            was = [self.made(), *(w for w in was if w != self.stem)]
        if not was or not self.renamed.get("at"):
            return text
        return text.rstrip("\n") + f"\n\nС {self.renamed['at']} тебя зовут {self.name}, имя выбрал твой хост. Раньше тебя звали {', '.join(was)}: в старых записях и в чужих словах это тоже ты, но себя называй только новым именем.\n"

    def kin(self):
        """What the other self says about this one: whose second self it is, in which language, and the name it is also called by."""
        for p in sorted(ALL.glob("*/character.json")):
            try:
                other = json.loads(p.read_text())
                for tongue, id in (other.get("selves") or {}).items():
                    if id == self.id != p.parent.name:
                        return {"self_of": p.parent.name, "tongue": tongue, "also": [other["name"]]}
            except (OSError, ValueError, KeyError, AttributeError):  # a broken character does not concern the others
                continue
        return {}

    def line(self, key, default):
        """One of the fixed phrases, or a list of them."""
        return self.data.get("lines", {}).get(key) or self.gender(default)

    def born(self, today=None):
        """Her age, from "born" in character.json: the mind has no sense of time, and an old "this morning" in the diary would make every day her birthday."""
        try:
            day, today = datetime.date.fromisoformat(self.data["born"]), today or datetime.date.today()
        except (KeyError, ValueError, TypeError):
            return ""
        n = (today - day).days
        if n < 0:
            return ""
        if n == 0:
            return self.gender("Сегодня твой первый день: ты родилась сегодня.\n")
        told = f"Ты родилась и получила своё тело {day}, а сегодня {today}: тебе уже {n} дн. "
        return self.gender(told + ("Сегодня твой день рождения!\n" if (day.month, day.day) == (today.month, today.day) else "Сегодня не твой день рождения, и появилась ты не сегодня, даже если в старых записях стоит «сегодня» или «утром».\n"))

    def get(self, key, default=None):
        return self.data.get(key, default)

    def gender(self, text):
        """A fixed phrase as he would say it. Never for the words of people or of the mind."""
        if not self.he or not isinstance(text, str):
            return text
        words = {k.lower(): v for k, v in HE.items()}
        return re.sub(r"\b(" + "|".join(HE) + r")\b", lambda m: words[m[0].lower()][:1].upper() + words[m[0].lower()][1:] if m[0][0].isupper() else words[m[0].lower()], text, flags=re.I)

    @property
    def voice(self):
        """The file with the voice: voice_he.wav or voice_she.wav for a character who can be either, or just voice.wav."""
        own = self.home / ("voice_he.wav" if self.he else "voice_she.wav")
        return own if own.exists() else self.home / "voice.wav"

    @property
    def voice_text(self):
        """What is heard in it."""
        file = self.voice.with_suffix(".txt")
        return file.read_text().strip() if file.exists() else self.get("voice_text")

    def retell(self, text):
        """A prompt or note from the code, about this character instead of Soul. All at once: what was put in is not looked at again, for somebody else may be a critter too."""
        text = text.replace(LOOKS, self.data.get("looks", "")).replace(MANNER, self.data.get("manner", ""))
        for a, b in self.data.get("words", {}).items():
            text = text.replace(a, b)
        if self.he:
            text = text.replace("Нет такой зверушки на снимке", "Нет такого существа на снимке")
        text = text.replace("Soul (AI)", self.tag)
        small = lambda x: re.sub(r"^маленьк\w+ ", "", x)
        bare = lambda x: re.sub(r"-ИИ\b", "", small(x))
        words = {}
        for a, b in [*zip(KINDS, self.kinds), *((f(x), f(y)) for f in (small, bare) for x, y in zip(KINDS, self.kinds)), ("Soul", self.latin), *zip(CASES, self.cases)]:
            words.setdefault(a, b)
        return re.sub(r"\b(?:" + "|".join(sorted(map(re.escape, words), key=len, reverse=True)) + r")\b", lambda m: words[m[0]], text)

    def prompt(self, system):
        """A prompt for one of the quiet tasks: diary, notes, mood."""
        if self.he:
            for a, b in SELF.items():
                system = system.replace(a, b)
        return (f"{self.name} это он. Пиши от его лица в мужском роде («я рад», «я спросил»), даже если ниже говорится «она», а примеры в женском роде.\n\n" if self.he else "") + self.retell(system)


def choose(id=None):
    """Whose turn it is, for the whole program: call it once, before anything wakes."""
    global me
    id = id or usual()
    me = Character(f"{id}_ru" if id not in everyone() and f"{id}_ru" in everyone() else id)  # "name" is enough for name_ru
    return me


def move_in(root=HERE, home=None):
    """Before there were several characters, the private files lay in the project folder. Move them to the usual one. Call it only while the lock is held.
    Never overwrites anything. Returns what was moved."""
    home, moved = home or ALL / usual(), []
    olds = [root / n for n in PRIVATE] + sorted(p for p in root.glob("diary*.md") if p.name != "diary.md") + [*(root / "music").glob("*.ogg"), root / "music/opened.json"]
    for old in olds:
        new = home / old.relative_to(root)
        if not old.exists():
            continue
        if new.exists():
            print(f"не переношу {old.name}: в {home.name} такой уже есть. Посмотри сам, какой из них нужен.", flush=True)
            continue
        new.parent.mkdir(parents=True, exist_ok=True)
        old.rename(new)
        moved.append(str(old.relative_to(root)))
    return moved


def lock():
    """Only one character at a time. Returns the open lock, or None if somebody is awake."""
    f = open(HERE / ".lock", "w")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except BlockingIOError:
        f.close()


def names():
    """People address them by name."""
    out = set()
    for i in everyone():
        try:
            out.add(re.escape(Character(i).name.casefold()))
        except ValueError as e:  # one broken character must not keep the others asleep
            print(e, flush=True)
    return sorted(out)


me = Character(usual())
