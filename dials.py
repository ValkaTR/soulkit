"""The dials: every number and every choice of a character that people may want to change, in one list. From this list grow all four ways to change them, so that none can know something the others do not:

    in the chat and aloud   «настройка болтовня 15», «поставь настройку сон на 4:30», «шепчитесь каждые 10 минут», "set the setting chatter to 15", «какие у тебя настройки?», «настройка болтовня по умолчанию»
    in the console          /настройка болтовня 15, /настройки
    F4                      «Числа и режимы»: Enter, + and −

The value stands in one file only, config.json of the character as a rule, and is read anew each time. Lists of phrases are changed in words, too: «добавь словечко Сыр мне в уши, когда удивлена», «убери словечко номер 2», «какие у тебя смайлы?»
Skills, paw, gender, status, rights, name and models have words of their own. What costs money is changed in the console only, for an ear may mishear a number; and dark stories by /dark alone, see grim.py. Both languages are here.
A new setting() in live.py needs a line here: tests/test_dials.py looks for it."""
import json, os, pathlib, re

import amounts, catchwords, character, font, herald, hologram, often, presence, rights, smiley

SWITCH = "/настройка", "/настройки", "/setting", "/settings"
MINUTES, PERCENT, CLOCK, CHOICE = "min", "%", "clock", "choice"
LONGEST = 120


class Dial:
    def __init__(self, key, title, en, words, unit="", lo=0, hi=240, usual=0, hint="", hint_en="", step=1, says=None, off=True, typed=False, choices=None):
        """title, en: how it is called; words: a pattern of other names; off: whether 0 means never; typed: in the console only; says: a pattern of a natural sentence that ends before the value; choices: {value: (ru, en, pattern)}"""
        self.__dict__.update({k: v for k, v in locals().items() if k != "self"})

    def name(self, lang="ru"):
        return self.title if lang == "ru" else self.en


NEWS = {herald.RANDOM: ("как выпадет", "at random"), herald.ECHO: ("один рассказывает, остальные поддакивают", "one tells, the others agree"), herald.ROLES: ("по очереди", "in turns"), herald.OPINION: ("с мнениями", "with opinions"), herald.SHORT: ("коротко", "short"), herald.CRIER: ("один глашатай", "one crier")}
ALL = {d.key: d for d in (
    Dial("status", "Статус", "Status", r"статус\w*|status", CHOICE, usual=presence.USUAL, hint="насколько общительна", hint_en="how sociable", choices={m: (presence.NAMES[m], m, presence.WORDS[m]) for m in presence.MODES}),
    Dial("chatter_minutes", "Болтовня", "Chatter", r"болтовн\w+|болтливост\w+|chatter", MINUTES, 0, 240, 8, "как часто заговаривает сама, если тихо и статус «Общительный»", "how often it starts talking by itself", says=r"(?:болтай|заговаривай)(?: сам\w?)?|start talking"),
    Dial("glance_minutes", "Взгляды", "Glances", r"взгляд\w*|осмотр\w*|glances?", MINUTES, 1, 240, 10, "как часто сама осматривается и прислушивается", "how often it looks around by itself", off=False),
    Dial("whisper_minutes", "Шёпот", "Whispers", r"ш[её]пот\w*|телепати\w+|whispers?|whispering|telepathy", MINUTES, 0, 240, 25, "как часто сама шепчется с другим искином", "how often it whispers with another AI by itself", says=r"шепчитесь(?: сами)?|whisper"),
    Dial(often.FACES, "Смайлы", "Faces", r"(?:частот\w+ )?смайл\w*|(?:how often )?(?:faces|smileys?)", CHOICE, usual=often.OWN, hint="как часто ставит смайл; сами смайлы: «Любимые смайлы»", hint_en="how often it puts a face", choices=often.CHOICES),
    Dial(often.WORDS, "Частота словечек", "Catchwords", r"(?:частот\w+ )?словеч\w+|(?:how often )?catch ?words?", CHOICE, usual=often.OWN, hint="как часто говорит коронную фразу; сами фразы: «Словечки»", hint_en="how often it says a catchword", choices=often.CHOICES),
    Dial("whim_chance", "Причуды", "Whims", r"причуд\w*|прихот\w+|whims?", PERCENT, 0, 100, .3, "как часто вместо слов чирикает или играет звук", "how often it chirps or plays a sound instead of words", step=10),
    Dial("joy_chance", "Радость числам", "Joy of numbers", r"радост\w+ числ\w+|числ\w+|joy of numbers|numbers", PERCENT, 0, 100, .4, "как часто рассказывает забавное о числах", "how often it tells funny things about numbers", step=10),
    Dial("sulk_chance", "Обидчивость", "Sulkiness", r"обидчивост\w+|sulkiness", PERCENT, 0, 100, .5, "как часто понарошку дуется на пустые просьбы", "how often it sulks in play", step=10),
    Dial("check_chance", "Сверка", "Checking", r"сверк\w+|checking", PERCENT, 0, 100, .4, "как часто сама заглядывает в Википедию", "how often it looks into Wikipedia by itself", step=10),
    Dial("duet_lines", "Длина беседы", "Length of a talk", r"длин\w+ (?:беседы|спора)|реплик\w*|length of a talk|lines", "реплик|lines", 2, 20, 8, "сколько реплик в беседе двух искинов", "how many lines two characters exchange", off=False),
    Dial("fold_minutes", "Сворачивание", "Folding", r"сворачивани\w+|сворачивать\w*|folding", MINUTES, 0, 240, 3, "через сколько минут без дела окна складываются в кнопку", "after how many idle minutes the panels fold into the button", says=r"(?:сворачивайся|сворачивай окна|складывай окна)|fold (?:your )?(?:panels|windows)"),
    Dial("chat_minutes", "Общая беседа", "Group talk", r"общ\w+ бесед\w+|group talk", MINUTES, 1, 60, 5, "за сколько минут двое говорящих становятся беседой", "within how many minutes two people become a group", off=False),
    Dial("diary_minutes", "Дневник", "Diary", r"дневник\w*|diary", MINUTES, 1, 240, 20, "через сколько минут тишины записывает день", "after how much silence it writes", off=False),
    Dial("sleep_at", "Сон", "Sleep", r"сон|сна|время сна|sleep|bedtime", CLOCK, usual="05:00", hint="во сколько ложится спать", hint_en="when it goes to sleep", says=r"(?:ложись|иди) спать|go to (?:bed|sleep)"),
    Dial("photo_waits", "Фото", "Photos", r"фото|снимк\w+|photos?", MINUTES, 0, 240, 5, "через сколько исчезает снимок из камеры, если его не взяли; 0: остаётся", "when a photo nobody took disappears; 0: it stays", off=False),
    Dial("camera_size", "Размер камеры", "Camera size", r"размер\w* камеры|camera size", "×", .3, 5, 1.67, "1 это 27 см", "1 is 27 cm", step=.1, off=False),
    Dial("still_angle", "Поворот", "Turning", r"поворот\w*|turning", "°", 0, 360, 120, "в каком секторе перед собой не поворачивается; 0: поворачивается всегда", "the sector in which it does not turn; 0: it always turns", step=10, off=False),
    Dial("private_distance", "Дистанция тайн", "Distance for secrets", r"дистанци\w+(?: тайн)?|distance(?: for secrets)?", "м|m", 0, 100, 0, "ближе этого никого не должно быть для разговора наедине; 0: никого в мире", "nobody may be nearer during a private talk; 0: nobody in the world", off=False),
    Dial("secret_question_minutes", "Вопрос о тайне", "Question about secrets", r"вопрос\w* о тайн\w+|question about secrets", MINUTES, 0, 1440, 60, "как часто можно переспросить, тайна ли это", "how often it may ask whether something is a secret", step=5),
    Dial("break_minutes", "Перерыв", "Break", r"перерыв\w*|break", MINUTES, 0, 240, 10, "сколько отдыхает от того, кто обижает", "how long it rests from somebody who hurts it"),
    Dial("news", "Новости", "News", r"новост\w+|news", CHOICE, usual=herald.RANDOM, hint="как рассказывают об обновлении", hint_en="how an update is told", choices={k: (*v, herald.WORDS.get(k, "$^")) for k, v in NEWS.items() if k != herald.CRIER}),
    Dial("holograms", "Голограммы", "Holograms", r"голограмм\w*|holograms?", CHOICE, usual=True, hint="графики и доски светятся или на белой бумаге", hint_en="plots glow, or stand on white paper", choices={True: ("включены", "on", r"вкл\w*|да|on|yes"), False: ("выключены", "off", r"выкл\w*|нет|off|no")}),
    Dial("font", "Шрифт", "Font", r"шрифт\w*|font", CHOICE, usual=font.USUAL, hint="буквы на табло", hint_en="the letters on the board", choices={i: (n, n, rf"(?:номер |number )?{i + 1}|{re.escape(n.casefold())}") for i, (n, _) in enumerate(font.FONTS)}),
    Dial("letters", "Размер букв", "Letter size", r"(?:размер\w* )?букв\w*|letter size|letters", "", font.SMALLEST, font.LARGEST, font.SIZE, "на табло", "on the board", step=2, off=False),
    Dial("claude_daily_usd", "Деньги Claude", "Claude money", r"деньги claude|деньги клода?|claude money", "$", 0, 50, 3, "сколько Claude может стоить в день; меняется только в консоли", "what Claude may cost a day; in the console only", typed=True),
    Dial("claude_guest_jobs", "Гости у Claude", "Guests at Claude", r"гости у claude|гости у клода?|guests at claude", "", 0, 50, 5, "сколько построек в день могут просить гости; меняется только в консоли", "how many jobs a day guests may ask for; in the console only", typed=True),
)}
SAYS = {"ru": {"now": "«{x}»: {v}.", "set": "Готово. «{x}»: {v}.", "same": "Так и есть. «{x}»: {v}.", "never": "никогда", "bad": "Для «{x}» нужно {need}.", "range": "число от {a} до {b}", "clock": "время, например 4:30", "one of": "одно из: {}", "which": "Такой настройки не знаю: «{}». Спроси: какие у тебя настройки?", "typed": "«{x}» это деньги, их меняют только в консоли: F4 или /настройка.",
                "units": {MINUTES: "мин", "реплик|lines": "реплик", "м|m": "м"}, "how": "Сменить: /настройка болтовня 15, /настройка сон 4:30, /настройка шёпот никогда, /настройка причуды по умолчанию", "phrases": "словечки", "faces": "смайлы"},
        "en": {"now": "\"{x}\": {v}.", "set": "Done. \"{x}\": {v}.", "same": "That is how it is. \"{x}\": {v}.", "never": "never", "bad": "\"{x}\" needs {need}.", "range": "a number from {a} to {b}", "clock": "a time, for example 4:30", "one of": "one of: {}", "which": "I do not know this setting: \"{}\". Ask me: what settings do you have?", "typed": "\"{x}\" is money, which is changed in the console only: F4 or /setting.",
                "units": {MINUTES: "min", "реплик|lines": "lines", "м|m": "m"}, "how": "Change: /setting chatter 15, /setting sleep 4:30, /setting whispers never, /setting whims default", "phrases": "catchwords", "faces": "faces"}}


# --- where they stand

def get(home, key):
    d, home = ALL[key], pathlib.Path(home)
    if key == "status":
        return presence.mode(home)
    if key == "news":
        return herald.load(home)["mode"]
    if key == "holograms":
        return hologram.Hologram(home / "holo.json").on()
    if key in ("font", "letters"):
        return font.Font(home / "font.json").load()[key == "letters"]
    try:
        x = character.settings(home).get(key, d.usual)
    except (OSError, ValueError):
        return d.usual
    good = x in d.choices if d.unit == CHOICE else isinstance(x, str) if d.unit == CLOCK else isinstance(x, (int, float)) and not isinstance(x, bool)
    return x if good else d.usual


def files(home, key):
    """Where it stands: for both of her selves, as far as they share nothing."""
    one = {"status": presence.FILE, "news": herald.FILE, "holograms": "holo.json", "font": "font.json", "letters": "font.json"}.get(key)
    return [pathlib.Path(home) / one] if one else [pathlib.Path(h) / "config.json" for h in rights.homes(home)]


def put(home, key, value):
    home = pathlib.Path(home)
    if key == "status":
        return presence.choose(home, value)
    if key == "news":
        return herald.choose(home, value)
    if key == "holograms":
        return hologram.Hologram(home / "holo.json").typed("on" if value else "off")
    if key in ("font", "letters"):
        f = font.Font(home / "font.json")
        which, size = f.load()
        return f.save(*((value, size) if key == "font" else (which, int(value))))
    for file in files(home, key):
        doc = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
        doc[key] = value
        tmp = file.with_suffix(".tmp")
        tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if file.exists():
            tmp.chmod(file.stat().st_mode & 0o777)
        os.replace(tmp, file)


# --- values and words

def shown(key, x, lang="ru"):
    d, s = ALL[key], SAYS[lang]
    if d.unit == CHOICE:
        names = d.choices.get(x) or (NEWS.get(x) if key == "news" else None) or (str(x), str(x))
        return names[lang != "ru"]
    if d.unit == CLOCK:
        return x or s["never"]
    if d.off and not x:
        return s["never"]
    x = round(x * 100) if d.unit == PERCENT else x
    x = int(x) if x == int(x) else round(x, 2)
    return f"{x} {s['units'].get(d.unit, d.unit)}".strip() if d.unit not in ("°", PERCENT) else f"{x}{d.unit}"


def parse(key, words, now=None):
    """The value these words mean, or ValueError. now: how it stands, for «чаще» and «реже»."""
    d, t = ALL[key], re.sub(r"^(?:(?:на|в|до|раз в|кажды[ей]|=|:|to|at|every)\s+)+", "", amounts.digits(words.strip().casefold()).replace("ё", "е")).strip(" .!")
    if re.fullmatch(r"(?:по умолчанию|обычн\w+|как (?:раньше|было)|сброс\w*|default|usual|reset)", t):
        return d.usual
    if key in (often.FACES, often.WORDS) and (m := re.fullmatch(f"({often.MORE})|{often.LESS}", t)):
        return often.step(now or d.usual, bool(m[1]))
    if d.unit == CHOICE:
        for value, (_, _, pattern) in d.choices.items():
            if re.fullmatch(pattern.replace("ё", "е"), t, re.I) or t in (d.choices[value][0].replace("ё", "е"), str(d.choices[value][1]).casefold()):
                return value
        raise ValueError(words)
    never = re.fullmatch(r"никогда|не надо|выкл\w*|нет|never|off|no", t)
    if d.unit == CLOCK:
        if never:
            return ""
        m = re.fullmatch(r"(\d{1,2})(?:[:. ](\d{2}))?(?: час\w*)?(?: (утра|ночи|вечера|дня|am|pm))?", t)
        h, n = (int(m[1]), int(m[2] or 0)) if m else (99, 0)
        if m and m[3] in ("вечера", "дня", "pm") and h < 12:
            h += 12
        if m and m[3] in ("ночи", "am") and h == 12:
            h = 0
        if h > 23 or n > 59:
            raise ValueError(words)
        return f"{h:02}:{n:02}"
    if never:
        if not d.off:
            raise ValueError(words)
        return 0
    m = re.fullmatch(r"(\d+(?:[.,]\d+)?)\s*(?:%|°|×|\$|x|[a-zа-я]+)?", t)
    if not m or not d.lo <= (x := float(m[1].replace(",", "."))) <= d.hi:
        raise ValueError(words)
    return x / 100 if d.unit == PERCENT else int(x) if x == int(x) else x


def need(key, lang="ru"):
    d, s = ALL[key], SAYS[lang]
    return s["one of"].format(", ".join(c[lang != "ru"] for c in d.choices.values())) if d.unit == CHOICE else s["clock"] if d.unit == CLOCK else s["range"].format(a=d.lo, b=d.hi)


def step(home, key, way):
    """The next value for + and −, or for Enter on a choice."""
    d, now = ALL[key], get(home, key)
    if d.unit == CHOICE:
        those = list(d.choices)
        return those[(those.index(now) + way) % len(those)] if now in those else those[0]
    if d.unit == CLOCK:
        h, m = map(int, (now or d.usual).split(":"))
        t = (h * 60 + m + 15 * way) % 1440
        return f"{t // 60:02}:{t % 60:02}"
    x = round(now * 100) if d.unit == PERCENT else now
    x = min(d.hi, max(d.lo, round(x + d.step * way, 2)))
    return x / 100 if d.unit == PERCENT else x


SET = r"(?:поставь|поставить|установи|сделай|измени|поменяй|смени|задай|переключи|set|change|make|put|switch)"
NOUN = r"(?:настройк\w+|параметр\w*|(?:the )?(?:setting|option)s?)"
TO = r"(?:(?:на|в|до|раз в|кажды[ей]|=|:|to|at|every)\s+)*"
LIST = re.compile(r"(?:(?:какие|покажи|перечисли|what|which|show|list)(?: (?:у тебя|твои|сейчас|есть|мне|все|me|your|are|do|you|have|the|all))* (?:настройки|settings)(?: (?:у тебя|есть|сейчас|do you have|are there|have you got))*|настройки|settings)")
PHRASES = ((catchwords, r"(?:словеч\w+|коронн\w+ фраз\w+|catch ?(?:word|phrase)s?)"), (smiley, r"(?:смайл\w*|smileys?)"))


HOW = rf"(?:{often.MORE}|{often.LESS}|часто|редко|иногда|всегда|often|rarely|sometimes|always|never|никогда)"
OFTEN = re.compile(rf"(?:(?P<a>{HOW}) |(?P<no>не |больше не |don't ))?(?:ставь|ставить|используй|пиши|говори|вставляй|use|put|say)(?: (?:мне|свои|your|the))* (?P<what>(?:корон\w+ )?(?:смайл\w*|словеч\w+|faces|smileys|catch ?words))(?(a)|(?(no)| (?P<b>{HOW})))")


def bare(text, names=()):
    """The words without tags, her name and politeness; the marks within stay, for 4:30 and 1.5."""
    t = re.sub(r"<[^>]*>", "", str(text or "")).strip()
    stems = [re.escape(n.casefold()[:max(3, len(n) - 1)]) for n in names if len(n) > 2]
    lead = r"(?:пожалуйста|плиз|а|и|ну|слушай|эй|привет|please|hey|ok|ок" + "".join(f"|{s}\\w*" for s in stems) + r")"
    return re.sub(rf"(?i)[\s,]+(?:пожалуйста|плиз|please)[\s.!]*$", "", re.sub(rf"(?i)^(?:{lead}[\s,!.]+)+", "", t)).strip()


def asked(text, names=()):
    """What these words order: ("list",), ("dial", key or None, the words for the value or None, what it was called), ("phrases" | "faces", what typed() of that list takes), or None. The whole message has to be such an order."""
    raw = bare(text, names)
    t = " ".join(raw.casefold().replace("ё", "е").split())
    if not t or len(t) > LONGEST:
        return None
    for module, noun in PHRASES:
        which = "phrases" if module is catchwords else "faces"
        if re.fullmatch(rf"(?:какие|покажи|перечисли|what|which|show|list)(?: (?:у тебя|твои|свои|есть|мне|все|me|your|are|do|you|have|the))* {noun}(?: (?:у тебя|есть|do you have))*\s*[?.!]*", t):
            return which, ""
        if m := re.fullmatch(rf"(?is)(?:добавь|запиши|запомни|add)(?: (?:себе|тебе|нов\w+|мне|a|new|the))* {noun}\s*[:,]?\s+(.+)", raw):
            phrase, _, when = re.sub(r"[«»\"“”]", "", m[1]).partition("  ")
            if not when and (cut := re.search(r"\s*,\s*(?=(?:когда|если|для|при|when|if|for)\b)|\s+(?=(?:когда|when)\s)", phrase)):
                phrase, when = phrase[:cut.start()], phrase[cut.end():]
            return which, f"+ {phrase.strip()}  {when.strip()}".rstrip()
        if m := re.fullmatch(rf"(?is)(?:убери|удали|забудь|выкинь|remove|delete|drop)(?: (?:the))* {noun}\s*[:,]?\s+(?:номер |number |№ ?)?(.+)", raw):
            return which, "- " + re.sub(r"[«»\"“”]", "", amounts.digits(m[1]) if not re.search(r"\W", m[1].strip(" .")) else m[1]).strip()
    if LIST.fullmatch(t.rstrip("?.! ")):
        return "list",
    question, t = t.endswith("?"), t.rstrip("?.! ")
    if not question and (m := OFTEN.fullmatch(t)):
        how = m["a"] or m["b"] or "никогда"
        k = often.FACES if re.search(r"смайл|face|smiley", m["what"]) else often.WORDS
        return "dial", k, how, ALL[k].title
    for d in ALL.values():
        if d.says and not question and (m := re.fullmatch(rf"(?:{d.says})\s+((?:{TO}).+)", t)) and re.match(r"(?:на|в|раз|кажд|at|every|никогда|never)", m[1]):
            return ("dial", d.key, m[1], d.title) if value(d.key, m[1]) else None
    m = re.fullmatch(rf"(?:как\w+ (?:у тебя )?|(?:what is|show) |покажи )?(?:{SET}\s+)?{NOUN}\s+(.+)", t) or not question and re.fullmatch(rf"{SET}\s+(.+?)\s+{NOUN}(\s+.+)?", t)
    if not m:
        return None
    rest = " ".join(filter(None, m.groups())).strip("«»\" ").replace("«", "").replace("»", "").replace('"', "")
    for d in sorted(ALL.values(), key=lambda d: -len(d.title)):
        if n := re.match(rf"(?:{d.words}|{re.escape(d.title.casefold().replace('ё', 'е'))}|{re.escape(d.en.casefold())})(?![\w-])\s*[:=]?\s*(.*)", rest):
            return "dial", d.key, None if question or not n[1] else n[1], d.title
    return ("dial", None, None, rest[:40]) if not question and re.match(rf"{SET}\s|настройка\s|(?:the )?setting\s", t) and len(rest.split()) < 6 else None


def value(key, words):
    try:
        parse(key, words)
        return True
    except ValueError:
        return False


def listed(home, lang="ru", keys=True):
    return "\n".join(f"{d.name(lang)}: {shown(k, get(home, k), lang)}" + (f"  ({d.hint if lang == 'ru' else d.hint_en})" if keys else "") for k, d in ALL.items())


def phrases(home, which, words, lang="ru"):
    return (catchwords if which == "phrases" else smiley).typed(home, words, lang)


def do(home, one, lang="ru", console=False, put=put):
    """Does it and returns what is said about it. put: who changes it, if more belongs to it than the file."""
    s, (_, key, words, called) = SAYS[lang], one
    if not key:
        return s["which"].format(called)
    d = ALL[key]
    x = {"x": d.name(lang)}
    if words is None:
        return s["now"].format(**x, v=shown(key, get(home, key), lang)) + (f" {d.hint if lang == 'ru' else d.hint_en}".rstrip() if console else "")
    if d.typed and not console:
        return s["typed"].format(**x)
    try:
        new = parse(key, words, get(home, key))
    except ValueError:
        return s["bad"].format(**x, need=need(key, lang))
    was = get(home, key)
    if was == new:
        return s["same"].format(**x, v=shown(key, new, lang))
    put(home, key, new)
    return s["set"].format(**x, v=shown(key, new, lang))
