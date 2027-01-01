"""Who besides the host may restart, update or shut down what: «разреши Миле обновлять тебя и перезагружать компьютер», «запрети Миле …», «что можно Миле?».

Each right stands for itself: whoever may update the engine may not restart the computer because of that. Only the host gives and takes them: in words, in the Contacts tab, or in the console (F4 › Права).
They belong to the account and not to the name, for a name can be copied by anyone. They stand in rights.json of whoever has the body, and both of its selves go by them.
asked() is code and no model, and what was understood is always said back. Both languages at once, as in orders.py."""
import json, os, pathlib, re, urllib.parse

import letters

FILE = "rights.json"
# right: (Russian, English, in the console, whether it needs a Resonite and a computer of the character's own)
ALL = {"engine new": ("обновлять мой движок", "update my engine", "Обновлять движок", False),
       "engine": ("перезапускать мой движок", "restart my engine", "Перезапускать движок", False),
       "sleep": ("усыплять и будить меня", "put me to sleep and wake me", "Усыплять и будить", False),
       "respawn": ("возвращать меня на спавн", "respawn me", "Возвращать на спавн", False),
       "settings": ("менять настройки обновлений", "change how I update", "Менять настройки обновлений", False),
       "senses": ("включать мне автослух и автоглаза", "switch on my auto ears and auto eyes", "Включать автослух и автоглаза", False),
       "update": ("обновлять Resonite", "update Resonite", "Обновлять Resonite", True),
       "restart": ("перезапускать Resonite", "restart Resonite", "Перезапускать Resonite", True),
       "off": ("закрывать Resonite", "close Resonite", "Закрывать Resonite", True),
       "reboot": ("перезагружать компьютер", "restart the computer", "Перезагружать компьютер", True),
       "poweroff": ("выключать компьютер", "shut down the computer", "Выключать компьютер", True)}
NEEDS = {"engine off": {"sleep"}, "wake": {"sleep"}, "both": {"engine new", "update"}, "update all": {"engine new", "update"}, "on": {"restart"}, "engine branch": {"settings"}, "engine auto": {"settings"}, "auto status": {"settings"}}

VERBS = {k: re.compile(x) for k, x in {
    "update": r"обнов[ил]\w*|апдейт\w*|updat\w+|upgrad\w+",
    "restart": r"перезапус[кт]\w*|перезагру[жз]\w*|рестарт\w*|ребут\w*|restart\w*|reboot\w*|relaunch\w*",
    "off": r"выключ\w+|отключ\w+|закры\w+|выруб\w+|гасить|погасить|shutdown|turnoff|close|closing",
    "on": r"включ\w+|запус[кт]\w+|turnon|start|launch",
    "sleep": r"усып\w+|уклад\w+|уложить|спать|будить|разбу\w+|sleep|wake|waking|bed",
    "respawn": r"респавн\w*|respawn\w*",
    "senses": r"авто-?(?:слух|звук)\w*|авто-?глаз\w*|слух\w*|уш(?:и|ей|ам|ами|ах)|глаз\w*|auto-?(?:hear|ears?|eyes?|listen)\w*|ears?|eyes?|hearing",
    "settings": r"настр\w+|настраивать|ветк\w+|автообновлени\w+|автоапдейт\w*|settings?|branch\w*|autoupdates?"}.items()}
THINGS = {k: re.compile(x) for k, x in {
    "engine": r"движ(?:ок|ка|ку|ком)|soulkit[sx]?|соу?л-?ки[тд]\w?|софт|engine|тебя|себя|you|yourself",
    "resonite": r"рез[оа]н[аиеэ]й?т\w{0,2}|resonite",
    "computer": r"компьютер\w?|комп[а]?|пк|тачку|машину|систем[уа]|pc|computer|machine|system",
    "all": r"вс[её]|anything|everything|all"}.items()}
FILLER = re.compile(r"тебе|теперь|себе|прав[оа]|разрешени\w+|доступ\w?|самому|самой|сам[аои]?|тоже|также|ещ[её]|пожалуйста|плиз|тво[йяюеё]\w*|весь|целиком|полностью|иногда|обновлени\w+|что угодно|(?:из)?менять|chang(?:e|ing)|"
                    r"to|the|a|an|your|my|right|permission|also|too|please|put|do|for|of|whole|updates?|from|it|as well|well|again|you", re.I)
TOGETHER = [(re.compile(a), b) for a, b in ((r"\bshut(?:ting)?\b(.{0,24}?)\bdown\b", r"shutdown\1"), (r"\b(?:turn|switch|power)(?:ing)?\b(.{0,24}?)\boff\b", r"turnoff\1"), (r"\b(?:turn|switch|power)(?:ing)?\b(.{0,24}?)\bon\b", r"turnon\1"), (r"\b(авто|auto)[- ](слух|звук|глаз|ear|eye|hear|listen)", r"\1\2"), (r"\bauto[- ]updat(?:e|es|ing)\b", "autoupdates"), (r"\bавто[- ]обновл", "автообновл"),
                                              (r"\bнастройк\w* (?:авто)?обновлени\w*", "настройки"), (r"\bupdate settings\b", "settings"))]
GIVE = re.compile(r"^(?:разреш(?:и|ите|аю|им)|позволь(?:те)?|позволяю|дай(?:те)?(?= .*\b(?:прав|разреш|доступ))|даю(?= .*\b(?:прав|разреш|доступ))|allow|permit|let(?!'?s\b)|give(?= .*\b(?:right|permission))|i (?:allow|permit|let))[\s,:]+", re.I)
TAKE = re.compile(r"^(?:(?:больше )?не (?:разреш(?:ай|айте|аю)|позволяй(?:те)?|позволяю)|запре(?:ти|тите|щаю)|забери(?: у)?|отбери(?: у)?|отними(?: у)?|лиши|forbid|(?:do not|don'?t|never|no longer|stop) (?:allow|let|permit)(?:ting|ing)?|take away from|i forbid)[\s,:]+", re.I)
MAY = re.compile(r"^(?P<who>.{2,40}?) (?:теперь |now |также )?(?:(?P<no>больше нельзя|нельзя|запрещено|больше не разрешено|may not|may no longer|is not allowed to|is no longer allowed to|isn'?t allowed to|must not)|(?P<yes>можно|разрешено|may|is (?:now )?allowed to)) (?P<what>.+)$", re.I)
SHOW = [re.compile(x, re.I) for x in (r"^(?:а )?(?:что|чего) (?:же |сейчас |теперь )?(?:можно|разрешено|нельзя) (?P<who>.{2,40})$", r"^(?:а )?(?:что|чего) (?P<who>.{2,40}?) (?:можно|разрешено)$", r"^(?:а )?(?:кому )(?:и )?(?:что|чего) (?:можно|разрешено)$", r"^(?:а )?у кого (?:какие )?права(?: есть)?$",
                                      r"^(?:покажи |какие |список )?(?:все )?прав[а]? (?:есть )?у (?P<who>.{2,40})$", r"^(?:покажи |какие |перечисли |список )(?:все )?права?(?: (?P<who>[^\W\d_]\w{1,39}))?$", r"^(?:а )?(?:можно|разрешено) ли (?P<who>\S{2,40}) .+$",
                                      r"^(?:and )?what (?:may|can) (?P<who>.{2,40}?) do$", r"^what is (?P<who>.{2,40}?) allowed to do$", r"^who (?:may|can|is allowed to) do what$", r"^(?:show |list )(?:me )?(?:all )?(?:the )?(?:permissions|rights)(?: (?:of|for) (?P<who>.{2,40}))?$", r"^(?:the )?permissions (?:of|for) (?P<who>.{2,40})$")]
NOBODY = re.compile(r"(?:мне|меня|мы|нам|себе|себя|ты|тебе|тебя|вы|вам|me|us|you|yourself|i|we|it|this|that|это|этому|его|самому|\W|\d)*", re.I)  # no other person
LONGEST = 300


def cut(text, names):
    """The bare words, without the name of the character in front."""
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]*>|,?\s*\b(?:пожалуйста|плиз|please)\b,?", "", str(text or ""))).strip()
    stems = [n.casefold()[:max(3, len(n) - 1)] for n in names if len(n) > 2]
    if (m := re.match(r"([\w-]+)[\s,!.]+(?=\S)", text)) and any(m[1].casefold().startswith(s) for s in stems):
        text = text[m.end():]
    return re.sub(r"^(?:(?:пожалуйста|плиз|слушай|так|ну|а|и|хорошо|окей|ок|please|ok|okay|hey|now|теперь|я|и)[\s,]+)+", "", text, flags=re.I).strip(" .!")


def kind(word, table):
    return next((k for k, x in table.items() if x.fullmatch(word)), None)


def right(verb, thing):
    if verb in ("sleep", "respawn", "settings", "senses"):
        return verb
    if verb == "on":
        return "restart" if thing == "resonite" else None
    if verb == "off":
        return {"computer": "poweroff", "resonite": "off"}.get(thing, "sleep")
    if verb == "restart":
        return {"computer": "reboot", "resonite": "restart"}.get(thing, "engine")
    return "update" if thing == "resonite" else "engine new"


def meant(text):
    """Which rights these words name: (set, words that were not understood)."""
    text, out, odd = text.casefold(), set(), []
    for a, b in TOGETHER:
        text = a.sub(b, text)
    if m := re.search(r",?\s*\b(?:кроме|за исключением|но не|except(?: for)?|but not)\b", text):
        first, o1 = meant(text[:m.start()])
        without, o2 = meant(text[m.end():])
        return first - without, o1 + o2 + ([] if without else [text[m.start():].strip(" ,")])
    pieces = []
    for piece in re.split(r"[,;.]|\b(?:и|а также|или|and|or)\b", text):
        verbs, things = [], []
        for w in re.findall(r"[\w'-]+", piece):
            if v := kind(w, VERBS):
                verbs.append(v)
            elif t := kind(w, THINGS):
                things.append(t)
            elif not FILLER.fullmatch(w):
                odd.append(w)
        if verbs or things:
            pieces.append((verbs, [t for t in things if t != "engine"] or things))  # «перезапускать твой компьютер», "restart your computer for you"
    last = None
    for i, (verbs, things) in enumerate(pieces):
        if not verbs and not last and "all" in things:
            return set(ALL), odd
        if not things and verbs:  # «перезапускать и выключать компьютер»
            things = next((t for v, t in pieces[i + 1:] if t), [])
        if "all" in things:
            things = ["engine", "resonite", "computer"]
        verbs = verbs or ([last] if last else [])
        out |= {r for v in verbs for t in things or [None] if (r := right(v, t))}
        last = verbs[-1] if verbs else last
    return out, odd


def split(text):
    """«Миле и Коту обновлять тебя» as (the people, the rest)."""
    who, rest = [], text.split(" ")
    while rest:
        w = re.sub(r"[^\w'-]", "", rest[0]).casefold()
        if w and (kind(w, VERBS) or kind(w, THINGS) or re.fullmatch(r"to|the|прав[оа]|разрешени\w+|доступ|right|permission|turn|shut|switch|power|put|делать|не", w)):
            break
        who.append(rest.pop(0))
    return [x for x in (p.strip(" ,.:") for p in re.split(r",|\b(?:и|and)\b", " ".join(who))) if x], " ".join(rest)


ORDER = re.compile(r"(?:(?<=[,.:;!?] )|(?<=\bпрошу )|(?<=\bпрошу тебя )|(?<=\bпросто )|(?<=\bхочу ))(?=(?:не |больше не )?(?:разреш(?:и|ите|аю|ай)|позволь|позволяю|запрети|запрещаю|allow|permit|forbid|i allow|don't allow)\b)", re.I)
NEAR = re.compile(r"\b(?:разреш|позвол|запре[тщ]|allow|permit|forbid)\w*", re.I)
MISSED = {"ru": ("Речь, похоже, о том, что разрешить или запретить другому человеку: {}. Такие права даёт только программа, и сейчас она ничего не изменила, потому что не узнала команду. Не говори, что разрешила или запретила. "
          "Скажи честно, что не сработало, и попроси хоста сказать коротко, например: «разреши Миле включать автослух».\n"),
          "en": ("This seems to be about allowing or forbidding another person something: {}. Only the program gives such rights, and it has changed nothing just now, for it did not recognise the order. Do not say that you have allowed or forbidden it. "
                 "Say honestly that it did not work, and ask the host to say it briefly, like \"allow Mila to switch on your auto ears\".\n")}


def asked(text, names=()):
    """Like understood(), and if that finds nothing, the order may stand within the sentence, as people speak and as a recogniser of speech hears them: «Я просто прошу: разреши Миле …»."""
    if (found := understood(text, names)) or not text or len(text) > LONGEST:
        return found
    for m in ORDER.finditer(re.sub(r"\s+", " ", text)):
        if (found := understood(re.sub(r"\s+", " ", text)[m.start():], names)) and found[0] != "show":
            return found
    return None


def missed(text, lang="ru"):
    """For the card of her mind, when the host seems to give a right and the program has not understood: so that she promises nothing."""
    if not text or len(text) > LONGEST or not NEAR.search(text):
        return ""
    text = text.casefold()
    for a, b in TOGETHER:
        text = a.sub(b, text)
    those = {r for w in re.findall(r"[\w'-]+", text) if (v := kind(w, VERBS)) and v != "on" and (r := right(v, None))}
    return MISSED[lang].format(words(those, lang)) if those else ""


def understood(text, names=()):
    """(give | take | show, the people as they were called, the rights, what was not understood), or None: it is about something else."""
    if not text or len(text) > LONGEST:
        return None
    bare = cut(text, names)
    question = bare.endswith("?")
    bare = bare.rstrip(" ?")
    for x in SHOW:
        if m := x.search(bare):
            who = (m.groupdict().get("who") or "").strip()
            return None if who and NOBODY.fullmatch(who) else ("show", [who] if who else [], set(), [])
    if question:
        return None
    do, rest = next(((d, bare[m.end():]) for d, x in (("take", TAKE), ("give", GIVE)) if (m := x.search(bare))), (None, ""))
    if do:
        who, rest = split(rest)
    elif m := MAY.search(bare):
        do, (who, more), rest = "take" if m["no"] else "give", split(m["who"]), m["what"]
        if more:  # «компьютер нельзя перезагружать»
            return None
    else:
        return None
    if not who or any(NOBODY.fullmatch(w) for w in who):
        return None
    what, odd = meant(rest)
    if {"не", "not", "don't"} & set(odd):  # «разреши Миле не обновляться»
        return None
    if not what and do == "take" and not rest.strip():
        what = set(ALL)
    return (do, who, what, odd) if what else None


# --- the file

def key(uid):
    """The account as people.py writes it."""
    return urllib.parse.quote(uid or "", safe="")


def home_of(home):
    return pathlib.Path(home) / FILE


def load(home):
    try:
        d = json.loads(home_of(home).read_text())
        return {k: {"name": str(x.get("name") or k), "may": [r for r in ALL if r in x["may"]]} for k, x in d.items() if k.startswith("U-")}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def put(home, key, name, rights, on):
    """Gives or takes, and returns what this person may do now."""
    d = load(home)
    may = set(d.get(key, {}).get("may", ()))
    may = may | set(rights) if on else may - set(rights)
    d.pop(key, None)
    if may:
        d[key] = {"name": name, "may": [r for r in ALL if r in may]}
    file = home_of(home)
    tmp = file.with_suffix(".tmp")
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, file)
    return may


def of(home, key):
    return set(load(home).get(key, {}).get("may", ())) if key and key != "host" else set()


def may(home, key, order):
    """Whether this account may give this order of orders.py."""
    has = of(home, key)
    if not has or not order:
        return False
    if order == "which":
        return bool(has & {"engine new", "update"})
    return NEEDS.get(order, {"settings"} if order.split()[0] in ("auto", "branch") else {order}) <= has


# --- people

def homes(home):
    """The folders of both selves, this one first."""
    home = pathlib.Path(home)
    try:
        others = [home.parent / i for i in (json.loads((home / "character.json").read_text()).get("selves") or {}).values()]
    except (OSError, ValueError, AttributeError):
        others = []
    return [home, *(h for h in others if h != home and h.is_dir())]


def known(home, near=()):
    """{account: (username, all names)} of everybody either self has met. near: [(account, username)] in the world now."""
    out = {}
    for h in homes(home):
        for f in sorted((h / "profiles").glob("U-*.json"), key=lambda f: f.stat().st_mtime, reverse=True):  # the last one met first
            try:
                d = json.loads(f.read_text())
                key = urllib.parse.unquote(f.stem)
                name, all_ = out.get(key, (d["name"], set()))
                out[key] = name, all_ | {x for x in (d["name"], *d.get("other_names", ()), *d.get("call", ())) if x}
            except (OSError, ValueError, KeyError, TypeError):
                pass
    for key, x in load(home).items():
        out.setdefault(key, (x["name"], {x["name"]}))
    for key, name in near:
        if key.startswith("U-"):
            out[key] = name, out.get(key, (0, set()))[1] | {name}
    return out


def find(name, people):
    """Whom they mean, by sound and in any case: [(account, username)]. The whole name first, so that Kot is not Kota."""
    return ([(k, n) for k, (n, names) in people.items() if letters.plain(name) and any(letters.plain(x) == letters.plain(name) for x in names)]
            or [(k, n) for k, (n, names) in people.items() if any(letters.alike(x, name) for x in names)]
            or [(k, n) for k, (n, names) in people.items() if any(len(w) > 3 and letters.alike(w, name) for x in names for w in x.split())])  # «Котте», of «Мистер Котта»


# --- what is said

SAYS = {"ru": {"give": "Хорошо. {} теперь может: {}.", "take": "Хорошо. {} больше не может: {}.", "left": " Осталось: {}.", "nothing": " Больше ничего не разрешено.", "all": " Всего можно: {}.", "may": "{} может: {}.", "may not": "{}: ничего из этого не разрешено.", "none": "Кроме тебя, никому ничего не разрешено.",
               "who": "Не знаю никого по имени «{}», поэтому ничего не меняю. Назови имя, как в Resonite.", "many": "Кого ты имеешь в виду: {}? Скажи ещё раз с полным именем. Пока ничего не меняю.", "odd": "Непонятное место: «{}». Поэтому ничего не меняю. Условий я не умею, скажи просто, например: «разреши Миле обновлять тебя».", "cannot": " Этого я не умею, у меня нет своего компьютера: {}.", "yours": "Тебе можно: {}. Остальное решает мой хост.", "or": " или "},
        "en": {"give": "All right. {} may now: {}.", "take": "All right. {} may no longer: {}.", "left": " Still allowed: {}.", "nothing": " Nothing else is allowed.", "all": " Allowed in all: {}.", "may": "{} may: {}.", "may not": "{}: none of this is allowed.", "none": "Nobody but you is allowed any of this.",
               "who": "I know nobody called \"{}\", so I change nothing. Tell me the name as it is in Resonite.", "many": "Whom do you mean: {}? Say it again with the whole name. I change nothing for now.", "odd": "I did not understand this: \"{}\", so I change nothing. I know no conditions; say it simply, like \"allow Mila to update you\".", "cannot": " I cannot do that myself, I have no computer of my own: {}.", "yours": "You may: {}. My host decides about the rest.", "or": " or "}}


def words(rights, lang):
    return ", ".join(x[lang == "en"] for r, x in ALL.items() if r in rights)


def do(home, wish, people, lang="ru", own=True):
    """Does what asked() has found and says so. own: whether the character has a computer of its own. None: it was no question about a person after all, «что можно построить»."""
    what, who, those, odd = wish
    s = SAYS[lang]
    if not who:
        d = load(home)
        return " ".join(s["may"].format(x["name"], words(x["may"], lang)) for x in d.values()) or s["none"]
    if odd and what == "give":  # «только завтра»: better nothing than more than was meant
        return s["odd"].format(" ".join(odd))
    found = []
    for name in who:  # all or nobody
        hits = find(name, people)
        if not hits and what == "show":
            return None
        if len(hits) != 1:
            return s["many"].format(s["or"].join(n for _, n in hits)) if hits else s["who"].format(name)
        found += hits
    out, cannot = [], set() if own else {r for r in those if ALL[r][3]}
    for key, name in dict(found).items():
        if what == "show":
            has = of(home, key)
            out.append(s["may"].format(name, words(has, lang)) if has else s["may not"].format(name))
            continue
        if what == "give" and not those - cannot:
            continue
        has = put(home, key, name, those - cannot if what == "give" else those, what == "give")
        print(f"права: {name} ({key}): {', '.join(r for r in ALL if r in has) or 'ничего'}", flush=True)
        text = s[what].format(name, words(those - cannot, lang))
        if what == "take":
            text += s["left"].format(words(has, lang)) if has else s["nothing"]
        elif has != those - cannot:
            text += s["all"].format(words(has, lang))
        out.append(text)
    if cannot and what == "give" and those != set(ALL):
        out.append(s["cannot"].format(words(cannot, lang)).strip())
    return " ".join(out)
