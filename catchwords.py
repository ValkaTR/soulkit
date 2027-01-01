"""Catchwords: the little word or phrase by which everybody knows a character, as in the cartoons of Hanna-Barbera. One for joy, one for running away, one for when it all goes wrong.

They stand in catchwords.txt of its folder, one a line: the phrase, two blanks, and when it fits.
In the console: /словечки shows them, /словечки + Мяу!  в начале ответа, /словечки - Мяу! or its number. The file is read anew for each answer. Guards against repetition let them pass, see guards.unstuck()."""
import os, pathlib, re

NAME, MOST, LONG = "catchwords.txt", 30, 80  # phrases in a list, letters in a phrase
SWITCH = "/словечки", "/словечко", "/фразы", "/catchwords", "/catchword", "/catchphrases", "/catchphrase"
SAYS = {"ru": {"head": "# Словечки и коронные фразы, по одной на строку: фраза, два пробела и когда её говорить.\n# Сохрани файл, и новые действуют со следующего ответа. Примеры:\n#   Мяу.  часто в начале ответа, просто так\n#   Сыр мне в уши!  сильное удивление\n#   А вот теперь бежим!  когда всё пошло наперекосяк\n",
               "note": "## Твои словечки\nПо этим фразам тебя все узнают, как героя мультфильма. Говори их дословно и к месту, каждую в своём случае:\n{}\nНе больше одной за ответ, и не объясняй их. Если у человека горе, боль или страх, обходишься без них.\n",
               "list": "{}\nДобавить: /словечки + Сыр мне в уши!  сильное удивление (перед пояснением два пробела). Убрать: /словечки - 1. Файл: {}", "empty": "  пока ни одного", "added": "добавлено «{}»", "gone": "убрано «{}»", "none": "такого нет в списке", "bad": "нужна фраза до 80 знаков, в которой есть буквы", "full": "список полон, сначала убери лишнее"},
        "en": {"head": "# Catchwords, one a line: the phrase, two blanks, and when it is said.\n# Save the file, and the new ones count from the next answer. Examples:\n#   Meow.  often at the start of an answer, for no reason\n#   Cheese in my ears!  great surprise\n#   And now we run!  when everything has gone wrong\n",
               "note": "## Your catchwords\nEverybody knows you by these phrases, like the hero of a cartoon. Say them word for word and where they fit, each in its own case:\n{}\nNot more than one in an answer, and do not explain them. If the person is in grief, pain or fear, you do without them.\n",
               "list": "{}\nAdd: /catchwords + Cheese in my ears!  great surprise (two blanks before the explanation). Remove: /catchwords - 1. File: {}", "empty": "  none yet", "added": "added \"{}\"", "gone": "removed \"{}\"", "none": "there is no such phrase in the list", "bad": "it has to be a phrase of up to 80 signs with letters in it", "full": "the list is full, remove one first"}}


def parsed(text):
    """{phrase: when it fits}"""
    out = {}
    for l in text.lstrip("\ufeff").splitlines():
        if l.startswith("#") or not l.strip():
            continue
        phrase, when = (re.split(r"\t+|[ ]{2,}|\s+[|=—–]\s+", l.strip(), maxsplit=1) + [""])[:2]
        if re.search(r"[^\W\d_]", phrase) and len(phrase) <= LONG and len(out) < MOST:
            out[phrase] = " ".join(when.split())[:160]
    return out


def load(home):
    try:
        return parsed((pathlib.Path(home) / NAME).read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return {}


def note(home, lang="ru"):
    """For the system prompt."""
    own = load(home)
    return SAYS[lang]["note"].replace("{}", "\n".join(f"- «{p}»" + (f": {when}" if when else "") for p, when in own.items())) if own else ""


def theirs(home):
    """The bare words of each: an answer may begin with them as often as it likes."""
    return {" ".join(re.findall(r"\w+", p.casefold())) for p in load(home)}


def keep(home, those, lang="ru"):
    file = pathlib.Path(home) / NAME
    new = file.with_suffix(".new")
    new.write_text(SAYS[lang]["head"] + "".join(f"{p}  {when}".rstrip() + "\n" for p, when in those.items()), encoding="utf-8")
    os.replace(new, file)


def begin(home, lang="ru"):
    """Lays the empty list with its examples into the folder, if there is none yet."""
    if not (pathlib.Path(home) / NAME).exists():
        keep(home, {}, lang)


def typed(home, rest, lang="ru"):
    """What stands after /словечки in the console. Returns what to print."""
    s, rest, own = SAYS[lang], rest.strip(), load(home)
    if not rest:
        begin(home, lang)
        return s["list"].format("\n" + ("\n".join(f"{n:>3}  {p}  {when}" for n, (p, when) in enumerate(own.items(), 1)) or s["empty"]), pathlib.Path(home) / NAME)
    if rest[0] == "-":
        which = rest[1:].strip()
        bare = lambda p: " ".join(re.findall(r"\w+", p.casefold()))
        one = list(own)[int(which) - 1] if which.isdecimal() and 0 < int(which) <= len(own) else next((p for p in own if bare(p) == bare(which)), None)
        if not one:
            return s["none"]
        del own[one]
        keep(home, own, lang)
        return s["gone"].format(one)
    new = parsed(rest.lstrip("+").strip())
    if not new:
        return s["bad"]
    if len({**own, **new}) > MOST:
        return s["full"]
    keep(home, {**own, **new}, lang)
    return s["added"].format(next(iter(new)))
