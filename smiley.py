"""Faces of signs at the end of an answer: :3 =^.^= ~(__^>. They stand in the bubble and are never spoken: drop() takes them out of what goes to the voice.

Which ones a character likes stands in smileys.txt of its folder, a face a line, then two blanks and when it fits; typed signs, kaomoji and drawn emoji alike. Whoever has no such file has the USUAL ones.
In the console: /смайлы shows them, /смайлы + ʕ•ᴥ•ʔ cosy, /смайлы - :D, /смайлы заново. The file is read anew when it has changed. config.json, "features": {"smileys": false} switches them off."""
import os, pathlib, re

NAME, MOST, LONG = "smileys.txt", 60, 30  # faces in a list, signs in a face
SWITCH = "/смайлы", "/смайл", "/smileys", "/smiley", "/faces"  # typed in the console
USUAL = {"ru": """:3  радость или поддразнивание
=^.^=  нежность
:>  хитришь
:D  смешно
=o.o=  удивление
=O.O=  сильное удивление
:<  досада
:'(  грусть
._.  неловко или нечего сказать
>.>  подозрительно косишься
<.<  подозрительно косишься в другую сторону
>.<  зажмуриваешься от стыда
><  зажмуриваешься от досады
~(__^>  мышка бежит
<^__)~  мышка бежит обратно
~(##3>  мышка спит или смущается
""", "en": """:3  joy or teasing
=^.^=  tenderness
:>  up to something
:D  funny
=o.o=  surprise
=O.O=  great surprise
:<  a pity
:'(  sadness
._.  awkward or lost for words
>.>  a suspicious sideways look
<.<  the same to the other side
>.<  eyes shut tight from shame
><  eyes shut tight from annoyance
~(__^>  a mouse that runs
<^__)~  a mouse that runs back
~(##3>  a mouse that sleeps or is shy
"""}
SAYS = {"ru": {"head": "# Любимые смайлы, по одному на строку: смайл, два пробела и когда его ставить.\n# Можно знаки, юникод и рисованные эмодзи. Сохрани файл, и новые смайлы действуют со следующего ответа.\n",
               "note": "Ты любишь смайлы и часто ставишь один в самый конец ответа, каждый раз подходящий, а не один и тот же. Твои любимые: {}. Других смайлов и эмодзи не пишешь. Вслух их никто не произносит, их видно только на табличке. Если у человека горе или разговор о жизни и смерти, обходишься без них.\n",
               "list": "{}\nДобавить: /смайлы + ʕ•ᴥ•ʔ уютно. Убрать: /смайлы - :D или номер. Вернуть обычные: /смайлы заново. Файл: {}", "added": "добавлен {}", "gone": "убран {}", "none": "такого нет в списке", "usual": "снова обычный список",
               "bad": "это не похоже на смайл: до 30 знаков, и не просто слово", "full": "список полон, сначала убери лишний"},
        "en": {"head": "# Favourite faces, one a line: the face, two blanks, and when it fits.\n# Typed signs, unicode and drawn emoji. Save the file, and the new ones count from the next answer.\n",
               "note": "You like faces and often put one at the very end of an answer, a fitting one each time and not always the same. Your favourites: {}. You write no other faces or emoji. Nobody speaks them aloud, they are only seen on the board. If the person is grieving, or the talk is about life and death, you do without them.\n",
               "list": "{}\nAdd: /smileys + ʕ•ᴥ•ʔ cosy. Remove: /smileys - :D or its number. The usual ones again: /smileys reset. File: {}", "added": "added {}", "gone": "removed {}", "none": "there is no such face in the list", "usual": "the usual list again",
               "bad": "that does not look like a face: up to 30 signs, and not just a word", "full": "the list is full, remove one first"}}
DRAWN = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]+")
MORE = "^_^", "o_O", ";)", ":)", ":(", ":P", "xD", "XD"  # nobody has asked for them, but they are not to be spoken either


def good(face):
    """Whether it can be told from words and marks."""
    return 0 < len(face) <= LONG and not re.fullmatch(r"[\w\s]+|[.,!?…\-–—:;()\"'*#]", face) and face[:1] != "["


def parsed(text):
    """{face: when it fits}"""
    out = {}
    for l in text.lstrip("\ufeff").splitlines():
        if l.startswith("# ") or not l.strip():
            continue
        face, when = (re.split(r"\t+|[ ]{2,}", l.strip(), maxsplit=1) + [""])[:2]
        if " " in face and not when and good(face.split(" ")[0]) and re.match(r"\w", face.split(" ", 1)[1]):  # one blank only
            face, when = face.split(" ", 1)
        if good(face) and len(out) < MOST:
            out[face] = " ".join(when.split())[:80]
    return out


def _pattern(faces):
    one = lambda f: (r"(?<![\w:])" if f[0].isascii() else "") + re.escape(f) + (r"(?!\w)" if f[-1].isascii() else "")
    return re.compile("|".join(one(f) for f in sorted(faces, key=len, reverse=True)))


BOOKS = {}  # {file: (when it was changed, {face: when it fits})}, of both selves: one voice speaks for both
FACE = BOXED = None


def _learn():
    global FACE, BOXED
    FACE = _pattern({*MORE, *parsed(USUAL["ru"]), *(f for _, faces in BOOKS.values() for f in faces)})
    BOXED = re.compile(r"\[\s*(" + FACE.pattern + r")\s*\]?")  # a small mind takes them for one of its signs


_learn()


def faces(home, lang="ru"):
    """{face: when it fits} of this character, as the file says now."""
    file = pathlib.Path(home) / NAME
    try:
        at = file.stat().st_mtime_ns
        if (BOOKS.get(file) or (0,))[0] != at:
            BOOKS[file] = at, parsed(file.read_text(encoding="utf-8", errors="replace"))
            _learn()
        return BOOKS[file][1]
    except OSError:
        return parsed(USUAL[lang])


def note(home, lang="ru"):
    """For the system prompt."""
    own = faces(home, lang)
    return SAYS[lang]["note"].format(", ".join(f"{f} {when}".strip() for f, when in own.items())) if own else ""


def keep(home, those, lang="ru"):
    file = pathlib.Path(home) / NAME
    new = file.with_suffix(".new")
    new.write_text(SAYS[lang]["head"] + "".join(f"{f}  {when}".rstrip() + "\n" for f, when in those.items()), encoding="utf-8")
    os.replace(new, file)


def begin(home, lang="ru"):
    """Lays the list into the folder, if there is none yet."""
    if not (pathlib.Path(home) / NAME).exists():
        keep(home, parsed(USUAL[lang]), lang)


def typed(home, rest, lang="ru"):
    """What stands after /смайлы in the console. Returns what to print."""
    s, rest, own, file = SAYS[lang], rest.strip(), dict(faces(home, lang)), pathlib.Path(home) / NAME
    if rest.casefold() in ("заново", "сброс", "обычные", "reset", "usual"):
        keep(home, parsed(USUAL[lang]), lang)
        return s["usual"]
    if not rest:
        begin(home, lang)
        return s["list"].format("\n".join(f"{n:>3}  {f}  {when}" for n, (f, when) in enumerate(own.items(), 1)), file)
    if rest[0] == "-" and rest[1:2] in ("", " "):
        which = rest[1:].strip()
        face = which if which in own else list(own)[int(which) - 1] if which.isdecimal() and 0 < int(which) <= len(own) else None
        if not face:
            return s["none"]
        del own[face]
        keep(home, own, lang)
        return s["gone"].format(face)
    line = rest[1:].strip() if rest[0] == "+" and rest[1:2] == " " else rest
    new = parsed(line)
    if not new:
        return s["bad"]
    if len({**own, **new}) > MOST:
        return s["full"]
    keep(home, {**own, **new}, lang)
    return s["added"].format(next(iter(new)))


def drop(text):
    """What is left for the voice."""
    if not FACE.search(text):
        return text
    return re.sub(r"[ \t]{2,}", " ", FACE.sub(" ", text)).strip()


GLUED = re.compile(r"(?<![\d:]):[3ЗзDdPpРр)(]+(?=[\s.,!?]|$)")  # «Привет:3», and with a Cyrillic letter in place of the 3


def spoken(text):
    """What a voice says of it: no faces and no emoji, whoever has written them. "" if nothing is left."""
    text = plain(GLUED.sub(" ", drop(text))).strip()
    return text if re.search(r"\w", text) else ""


def kept(text, change):
    """change(text) for everything but the faces: marks in them are no formatting."""
    text, out, at = BOXED.sub(r"\1", text), [], 0
    for m in FACE.finditer(text):
        out += [change(text[at:m.start()]), m[0]]
        at = m.end()
    return "".join([*out, change(text[at:])])


def plain(text):
    """Without drawn emoji, for the voice."""
    return re.sub(r"[ \t]{2,}", " ", DRAWN.sub("", text)) if DRAWN.search(text) else text
