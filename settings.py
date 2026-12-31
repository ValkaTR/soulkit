"""The host sets a character up in words, aloud, in writing or in Contacts, as F4 does it with keys: which paw, he or she, and every switch of F4 › «Умения». In the console also `/лапа левая`, `/умение дневник выкл`; without a word behind them they show what there is.

    «ты теперь левша», «будь правшой», "be left-handed", "you are ambidextrous now"
    «ты теперь мальчик», «говори о себе в женском роде», "you are a girl now"
    «выключи умение Дневник», «поставь навык мемы на авто», "turn off the skill plots", «какие у тебя умения?»

asked() is strict, like orders.py: the whole message has to be such an order. A skill needs the word «умение», for «включи секундомер» starts a stopwatch. Names, models, status and rights have their own words: names.py, models.py, presence.py, rights.py. Both languages are here."""
import pathlib, re

import rights, steps

PAW, SKILL = ("/лапа", "/paw", "/hand"), ("/умение", "/умения", "/навык", "/навыки", "/skill", "/skills")
LONGEST = 90
HANDS = {steps.BOTH: r"амбидекстр\w*|ambidext\w*|(?:владе\w+ |работа\w+ )?(?:обе(?:ими)?|обеим) (?:лап|рук)\w*(?: одинаково)?|both (?:paws|hands)|(?:either|both)[- ]handed", steps.LEFT: r"левш\w+|леворук\w+|left[- ]?(?:handed|pawed)|a lefty", steps.RIGHT: r"правш\w+|праворук\w+|right[- ]?(?:handed|pawed)|a righty"}
GENDERS = {"she": r"она|девочк\w+|девушк\w+|женск\w+(?: (?:род\w*|пол\w*))?|she|(?:a )?(?:girl|female)", "he": r"он|мальчик\w*|пар(?:ень|нем)|мужск\w+(?: (?:род\w*|пол\w*))?|he|(?:a )?(?:boy|male)"}
BE = r"(?:ты (?:теперь|отныне|с этого дня|будешь|станешь)|(?:с этого дня|отныне|теперь) ты|теперь будь|будь|стань|сделайся|побудь|говори о себе(?: в| как)?|(?:from now on )?(?:you are|you're|you will be)(?: now)?|(?:now )?(?:be|become)|speak of yourself as)"
AFTER = r"(?: (?:теперь|пожалуйста|отныне|с этого дня|навсегда|снова|опять|now|please|from now on|again))*"
WORD = r"(?:умени[еяй]|навыки?|способност[ьи]|функци[юя]|skills?|abilit(?:y|ies)|features?)"
ON, OFF, AUTO = r"включи(?:ть)?|верни|turn on|switch on|enable", r"выключи(?:ть)?|отключи(?:ть)?|убери|turn off|switch off|disable", r"авто|автоматически|auto|automatic"
LIST = re.compile(rf"(?:какие|покажи|перечисли|назови|what|which|show|list)(?: (?:у тебя|твои|сейчас|есть|включены|выключены|мне|me|your|are|do|you|have|the|on|off|all|все))* {WORD}(?: (?:у тебя|есть|сейчас|включены|выключены|do you have|are on|are off|you have))*", re.I)
ENGLISH = {"claude_builds": "building", "roam": "roaming", "sulks": "sulking", "jokes": "numbers", "size": "changing size", "web": "googling", "manual": "manual"}  # where the word in config.json is not what people would say
SAYS = {"ru": {steps.LEFT: "Теперь я левша!", steps.RIGHT: "Теперь я правша!", steps.BOTH: "Теперь обе лапы у меня одинаково ловкие!", "same": "Так и есть!", "host": "Настраивать меня может только {host}.", True: "Умение «{x}» включено.", False: "Умение «{x}» выключено.", "auto": "Умение «{x}» теперь на авто: спит, пока не понадобится.",
               "wake": " Подействует, когда я посплю и снова проснусь.", "which": "Какое умение? Такого я не знаю: «{x}». Спроси: какие у тебя умения?", "list": "Включено: {on}.", "autos": " На авто: {auto}.", "offs": " Выключено: {off}.", "always": "Этот персонаж всегда один и тот же: сменить тут нельзя.", "awake": "Это скажи мне, пожалуйста, в мире, а не в Контактах: вместе со словами меняется и голос."},
        "en": {steps.LEFT: "I am left-handed now!", steps.RIGHT: "I am right-handed now!", steps.BOTH: "Both my paws are equally skilful now!", "same": "That is how it is already!", "host": "Only {host} can set me up.", True: "The skill \"{x}\" is on.", False: "The skill \"{x}\" is off.", "auto": "The skill \"{x}\" is on auto now: it sleeps until it is needed.",
               "wake": " It takes effect when I have slept.", "which": "Which skill? I do not know this one: \"{x}\". Ask me: what skills do you have?", "list": "On: {on}.", "autos": " On auto: {auto}.", "offs": " Off: {off}.", "always": "This character is always the same: that cannot be changed.", "awake": "Please tell me that in the world and not in Contacts: my voice changes together with the words."}}


FREE = r"(?:режим(?:а|е)? )?(?:свободн\w+ (?:перемещени|передвижени|движени|прогул|полет)\w+|свободы)|свободн\w+ режим\w*|(?:режим(?:а|е)? )(?:прогул\w+|гуляни\w+)|free[- ]?(?:roam(?:ing)?|movement|walking)(?: mode)?|(?:free|roaming) mode"
FREELY = r"(?: (?:делай|иди|гуляй|ходи) (?:что|куда|где) (?:хочешь|угодно)| (?:do|go) (?:what|where)ever you (?:want|like)| do what you want)*"


def plain(text, names=()):
    """The bare words, without her name and politeness around them."""
    text = re.sub(r"<[^>]*>", "", str(text or "")).casefold().replace("ё", "е")
    stems = [n.casefold().replace("ё", "е")[:max(3, len(n) - 1)] for n in names if len(n) > 2]
    those = [w for w in re.findall(r"[\w'-]+", text) if not any(w.startswith(s) for s in stems)]
    return re.sub(r"^(?:(?:пожалуйста|также|тоже|also|а|и|ну|слушай|эй|привет|please|hey|ok|ок) )+", "", " ".join(those))


def skills():
    """{key: how people read it}: the switches of F4."""
    import papers
    return {k: title for those in papers.SKILLS.values() for k, title, _ in those}


def called(k, lang):
    return skills()[k] if lang == "ru" else ENGLISH.get(k, k.replace("_", " "))


def find(words):
    """The skill people mean by these words, or None: its name in either language, any ending."""
    words = plain(words)
    stem = lambda w: w[:max(4, len(w) - 2)] if len(w) > 4 else w
    if not words:
        return None
    for k, title in skills().items():
        if words in (k, k.replace("_", " "), ENGLISH.get(k), plain(title)):
            return k
    those = words.split()
    found = [k for k, title in skills().items() for name in (plain(title), k.replace("_", " "), ENGLISH.get(k, "")) if name and len(those) == len(name.split()) and all(a[:len(stem(b))] == stem(b) for a, b in zip(those, name.split()))]
    return found[0] if len(set(found)) == 1 else None


def asked(text, names=()):
    """What these words order: ("paw", hand), ("gender", "he" | "she"), ("skill", key or None, True | False | "auto", the words), ("list",), or None."""
    if len(str(text or "")) > LONGEST:
        return None
    question, t = str(text or "").rstrip().endswith("?"), plain(text, names)
    if LIST.fullmatch(t):
        return "list",
    if question or not t:
        return None
    for kind, those in (("paw", HANDS), ("gender", GENDERS)):
        for one, words in those.items():
            if re.fullmatch(rf"{BE}(?: (?:теперь|now|снова|again|a|the|with))* (?:{words}){AFTER}", t):
                return kind, one
    for to, verb in ((False, OFF + r"|выйди из|хватит|leave|exit|stop"), (True, ON + r"|перейди в|переходи в|переключись в|переключи(?:сь|ся)? на|войди в|go into|go to|switch to|enter|start")):  # to go where it wants
        if re.fullmatch(rf"(?:{verb}) (?:the |свой )?(?:{FREE}){AFTER}{FREELY}", t):
            return "skill", "roam", to, called("roam", "ru")
    for to, verb in ((False, OFF), (True, ON)):
        if m := re.fullmatch(rf"(?:{verb}) (?:свое |свой |мне |себе |твое |the |your )*{WORD} (.+?){AFTER}", t) or re.fullmatch(rf"(?:{verb}) (?:the |your )*(.+?) {WORD}{AFTER}", t):
            return "skill", find(m[1]), to, m[1]
    if m := re.fullmatch(rf"(?:поставь|переведи|включи|переключи|set|put|switch) (?:the |your )*{WORD} (.+?) (?:на |в |to |on )?(?:{AUTO}){AFTER}", t):
        return "skill", find(m[1]), "auto", m[1]


def typed(words):
    """What stands behind /умение: (key, True | False | "auto" | None, what was not understood)."""
    t = plain(words)
    for to, end in ((False, r"выкл\w*|нет|off|no"), (True, r"вкл\w*|да|on|yes"), ("auto", AUTO)):
        if m := re.fullmatch(rf"(.+?) (?:{end})", t) or re.fullmatch(rf"(?:{end}) (.+)", t):
            return find(m[1]), to, m[1]
    return find(t), None, t


def hand(words):
    """What stands behind /лапа, or None."""
    t = plain(words)
    return next((h for h, x in ((steps.BOTH, r"об[еа]\w*|both|любая|" + HANDS[steps.BOTH]), (steps.LEFT, r"лев\w+|left|" + HANDS[steps.LEFT]), (steps.RIGHT, r"прав\w+|right|" + HANDS[steps.RIGHT])) if re.fullmatch(x, t)), None)


def switch(home, key, on):
    import papers
    for h in rights.homes(home):
        papers.Papers(h).switch(key, on)


def stands(home):
    """{key: True | False | "auto"}"""
    import papers
    p = papers.Papers(pathlib.Path(home))
    return {k: p.able(k) for k in skills()}


def do(home, one, lang):
    """Does it and returns what she says. The gender is not done here: see Life.turn()."""
    s = SAYS[lang]
    if one[0] == "paw":
        if steps.handed(pathlib.Path(home)) == one[1]:
            return s["same"]
        steps.turn(pathlib.Path(home), one[1])
        return s[one[1]]
    if one[0] == "list":
        now = stands(home)
        those = lambda x: ", ".join(called(k, lang) for k, v in now.items() if v == x and type(v) is type(x))
        return "".join(s[a].format(**{b: t}) for a, b, x in (("list", "on", True), ("autos", "auto", "auto"), ("offs", "off", False)) if (t := those(x)))
    _, key, to, words = one
    if not key:
        return s["which"].format(x=words)
    if stands(home)[key] == to and type(stands(home)[key]) is type(to):
        return s["same"]
    switch(home, key, to)
    now = stands(home)[key]  # not every skill can be on auto
    return s[now].format(x=called(key, lang)) + ("" if key == "roam" else s["wake"])
