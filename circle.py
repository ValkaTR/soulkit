"""Who belongs to whom, in the words of people: «Мила мой друг», «говори со мной по-английски», «не приглашай Милу к себе домой».

friend    a mark in the profile ("friend"): a friend of the host. Only they hear the real names of the host and of each other. The host sets it, by word or in the console (F4 › Люди).
          It is not the same as a contact in Resonite: a character accepts friend requests by itself, and somebody whom nobody knows must not learn names that way.
language  the language this person likes to talk in ("language" in the profile, "ru" or "en"): noted from what they write, or as they ask for it. The words of a message still decide;
          this one counts where there are none that tell: «ok», a voice message nobody could read, or when she speaks first.
guests    whom a character with a home of its own invites there is its own decision. The host may overrule it, for one person or for all: guests.json.
All of it is code and no model. Both languages at once, as in orders.py."""
import json, os, pathlib, re, urllib.parse

import rights

FILE = "guests.json"
ALL = "*"
LANGUAGES = {"ru": re.compile(r"ru|рус\w*|russian", re.I), "en": re.compile(r"en|англ\w*|инглиш|english", re.I)}
_NAME = r"(?P<which>русск\w+|английск\w+|инглиш|russian|english)"
WISH = [re.compile(x, re.I) for x in (rf"\b(?:говори|разговаривай|общайся|пиши|отвечай|давай|можно|можешь|лучше)\b.{{0,40}}\b(?:по[- ]|на )(?P<which>русск\w+|английск\w+|инглиш)", rf"\b(?:мне|я)\b.{{0,30}}\b(?:удобнее|лучше|предпочитаю|люблю)\b.{{0,20}}\b(?:по[- ]|на )?(?P<which>русск\w+|английск\w+)",
                                      rf"\bмой (?:родной |любимый )?язык\W+(?:это )?(?P<which>русский|английский)", rf"\b(?:speak|talk|write|answer|reply|switch|chat)\b.{{0,30}}\b{_NAME}", rf"\bi prefer (?:to (?:speak|talk|chat) )?(?:in )?{_NAME}", rf"\bmy (?:native |preferred |favou?rite )?language is {_NAME}")]
UNABLE = re.compile(rf"\bя (?:почти |совсем )?не (?:говорю|понимаю|знаю)\b.{{0,15}}?(?:по[- ])?(?P<which>русск\w+|английск\w+)|\bi (?:do not|don'?t|can'?t|cannot) (?:speak|understand|know|read)\b.{{0,10}}?(?P<w2>russian|english)", re.I)
NOT = re.compile(r"\b(?:не (?:надо|нужно|говори|пиши|отвечай|хочу)|don'?t|do not|stop|хватит)\b|\?\s*$", re.I)

FRIEND = re.compile(r"^(?P<who>[^,.!?]{2,40}?)\s*(?:,|это|[-—–]|is|are)?\s*(?:тоже |теперь |also |now )?(?P<no>(?:больше |уже )?не |not |no longer |not .{0,5}any more )?(?:мой|моя|наш|наша|my|our|a)\s+(?:хороший |хорошая |лучший |лучшая |good |best |close )?(?:друг|подруга|дружище|friend)(?: of mine)?$", re.I)

_HOME = r"(?:к себе(?: домой| в гости| в мир)?|к тебе(?: домой| в гости| в мир)?|домой|в гости|в твой (?:мир|дом)|(?:over )?to (?:your|his|her|its) (?:home|place|house|world)|home|over to yours|into your (?:home|world))"
INVITES = [(do, re.compile(x, re.I)) for do, x in (
    ("never", rf"^(?:больше )?(?:не (?:приглашай|зови|пускай|впускай)|запрещаю приглашать|(?:do not|don'?t|never|stop) (?:invite|inviting|let|letting))\s+(?P<who>.{{2,40}}?)(?:\s+(?:больше|any ?more|in))?\s+{_HOME}$"),
    ("never", rf"^(?P<who>никого) (?:больше )?не (?:приглашай|зови|пускай|впускай)\s+{_HOME}$"),
    ("may", rf"^(?:можешь|можно|разрешаю|снова можно|you (?:may|can)|feel free to)\s+(?:снова |опять |again )?(?:приглашать|звать|пускать|invite|let)\s+(?P<who>.{{2,40}}?)\s+{_HOME}(?: again)?$"),
    ("now", rf"^(?:пригласи|позови|invite|call)\s+(?P<who>.{{2,40}}?)\s+{_HOME}$"))]
EVERYONE = re.compile(r"(?:всех|никого|кого (?:хочешь|угодно)|любого|друзей|своих друзей|гостей|everyone|everybody|anyone|anybody|nobody|whoever you (?:like|want)|(?:your )?friends|guests|people)", re.I)
ASKS = re.compile(r"пригла\w*|в гости|к (?:тебе|вам) (?:домой|в мир|можно|зайти|прийти)|(?:можно|хочу|дай) к (?:тебе|вам)|у тебя дома|\binvite?\b|\binvit\w+|\b(?:come|get) (?:over|to (?:your|yours))|\bvisit you|\byour (?:home|place)\b", re.I)

SAYS = {"ru": {"friend": "Хорошо, запомню: {} твой друг.", "no friend": "Хорошо, больше не считаю {} твоим другом. На наше общение это не влияет.", "who": "Не знаю никого по имени «{}», поэтому ничего не меняю.", "many": "Кого ты имеешь в виду: {}? Скажи ещё раз с полным именем.",
               "never": "Хорошо, {} к себе домой не приглашаю.", "never all": "Хорошо, без тебя никого к себе домой не приглашаю.", "may": "Хорошо, приглашать ли {}, снова решаю без подсказок.", "may all": "Хорошо, кого приглашать к себе домой, снова решаю без подсказок.", "sent": "Приглашение отправлено: {}.", "stranger": "Пригласить не получилось: {} ещё не у меня в друзьях в Resonite.", "failed": "Пригласить не получилось, почему, видно в консоли."},
        "en": {"friend": "All right, I will remember: {} is your friend.", "no friend": "All right, I no longer count {} as your friend. It changes nothing between them and me.", "who": "I know nobody called \"{}\", so I change nothing.", "many": "Whom do you mean: {}? Say it again with the whole name.",
               "never": "All right, I do not invite {} to my home.", "never all": "All right, I invite nobody to my home without you.", "may": "All right, whether I invite {} is up to me again.", "may all": "All right, whom I invite to my home is up to me again.", "sent": "The invitation is sent: {}.", "stranger": "I could not invite {}: we are not friends in Resonite yet.", "failed": "The invitation did not work; my console says why."}}
assert SAYS["ru"].keys() == SAYS["en"].keys()


# --- the language somebody likes

def language(x):
    """"ru", "en" or "": what stands in a profile, also written by hand as «английский»."""
    return next((k for k, r in LANGUAGES.items() if r.fullmatch(str(x or "").strip())), "")


def wish(text):
    """The language somebody asks for in earnest, or ""."""
    text = str(text or "")
    if len(text) > 200:
        return ""
    if m := UNABLE.search(text):
        return "en" if language(m["which"] or m["w2"]) == "ru" else "ru"
    if NOT.search(text):
        return ""
    return next((language(m["which"]) for r in WISH if (m := r.search(text))), "")


def prefers(home, uid):
    """What the profiles of both selves say, for keeper.py, which has no mind at hand."""
    for h in rights.homes(home):
        try:
            if x := language(json.loads((h / "profiles" / f"{rights.key(uid)}.json").read_text()).get("language")):
                return x
        except (OSError, ValueError, AttributeError):
            pass
    return ""


# --- what the host says

def asked(text, names=()):
    """(what, the person as they were called, or "*"), or None. what: friend | no friend | never | may | now."""
    if not text or len(text) > 120 or text.rstrip().endswith("?"):
        return None
    bare = rights.cut(text, names)
    for do, x in INVITES:
        if m := x.search(bare):
            who = m["who"].strip()
            if EVERYONE.fullmatch(who):
                return (do, ALL) if do != "now" else None
            return None if rights.NOBODY.fullmatch(who) else (do, who)
    m = FRIEND.search(bare)
    if m and len(m["who"].split()) <= 3 and not rights.NOBODY.fullmatch(m["who"]) and not re.fullmatch(r"(?:он|она|они|кто|вот|he|she|they|who|that|this|here).*", m["who"], re.I):
        return "no friend" if m["no"] else "friend", m["who"].strip()
    return None


def do(home, one, people, lang="ru", invite=None):
    """Does it and says so; None: it was no such order after all, for there is no person of that name. invite(user): sends the invitation, returns "sent", "stranger" or "failed"."""
    (what, name), s = one, SAYS[lang]
    if name == ALL:
        put(home, ALL, "", what == "may")
        return s[what + " all"]
    hits = rights.find(name, people)
    if not hits:
        return None if "friend" in what else s["who"].format(name)
    if len(hits) > 1:
        return s["many"].format(rights.SAYS[lang]["or"].join(n for _, n in hits))
    (key, name), = hits
    if what == "now":
        return s[invite(key)].format(name)
    if what in ("never", "may"):
        put(home, key, name, what == "may")
    else:
        mark(home, key, friend=what == "friend")
    return s[what].format(name)


def mark(home, uid, **new):
    """Writes into the profiles of both selves, where there is one."""
    for h in rights.homes(home):
        file = h / "profiles" / f"{rights.key(uid)}.json"
        try:
            d = json.loads(file.read_text())
            write(file, {**d, **new})
        except (OSError, ValueError, TypeError):
            pass


def write(file, d):
    tmp = file.with_suffix(".tmp")
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        f.write(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
    os.replace(tmp, file)


# --- the home of the character

def barred(home):
    """{account: name} of those the host does not want there; "*" for everybody."""
    try:
        d = json.loads((pathlib.Path(home) / FILE).read_text())
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def welcome(home, uid):
    """Whether the host leaves it to the character."""
    d = barred(home)
    return ALL not in d and uid not in d


def put(home, uid, name, may):
    d = barred(home)
    d.pop(uid, None)
    if not may:
        d[uid] = name
    elif uid == ALL:
        d = {}
    write(pathlib.Path(home) / FILE, d)


# --- trusted.json, which was used until 2026-12-31

def move(home, file):
    """Its people get the mark in their profiles, and it goes. Entries that never belonged to an account say nothing about anybody."""
    try:
        old = json.loads(file.read_text())
        for uid in filter(None, old.values()):
            p = pathlib.Path(home) / "profiles" / f"{urllib.parse.quote(uid, safe='')}.json"
            if p.exists():
                write(p, {**json.loads(p.read_text()), "friend": True})
        file.unlink()
        print("trusted.json больше не нужен: друзья отмечены в своих карточках (F4 › Люди)", flush=True)
    except FileNotFoundError:
        pass
    except (OSError, ValueError, AttributeError, TypeError) as e:
        print("trusted.json:", repr(e)[:200], flush=True)
