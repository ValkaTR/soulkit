"""Soul and amateur radio: whose country a callsign is, spelling it aloud and back, Q-codes, whether a locator fits a callsign, and lessons for beginners.
What must be exact is worked out here or stands in radio/, and she only tells it. Locators themselves: locator.py. Nothing is sent by radio or asked on the internet."""
import functools, itertools, pathlib, re, time

import exam, geo, locator

HERE = pathlib.Path(__file__).resolve().parent / "radio"
KEEP, LESSON, NEVER = 30 * 60, 60 * 60, float("-inf")  # seconds a talk stays one about radio; a lesson
SPELL = {"en": dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", "Alfa Bravo Charlie Delta Echo Foxtrot Golf Hotel India Juliett Kilo Lima Mike November Oscar Papa Quebec Romeo Sierra Tango Uniform Victor Whiskey X-ray Yankee Zulu Zero One Two Three Four Five Six Seven Eight Nine".split())),
         "ru": dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", "Альфа Браво Чарли Дельта Эко Фокстрот Гольф Хотел Индия Джульетт Кило Лима Майк Новембер Оскар Папа Квебек Ромео Сьерра Танго Юниформ Виктор Виски Эксрей Янки Зулу Зиро Уан Ту Три Фор Файв Сикс Севен Эйт Найн".split())),
         "names": dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", "Анна,Борис,Центр,Дмитрий,Елена,Фёдор,Галина,Харитон,Иван,Йот,Константин,Леонид,Михаил,Николай,Ольга,Павел,Щука,Роман,Сергей,Татьяна,Ульяна,Жук,Василий,Знак,Игрек,Зинаида,ноль,один,два,три,четыре,пять,шесть,семь,восемь,девять".split(",")))}
# other ways to write or say the same; the voice recogniser writes English words as it hears them
MORE = {"A": "alpha антон альфа", "C": "цапля чарльз", "E": "экко эхо", "F": "федор", "G": "гольф", "H": "хотэл отель", "I": "индиа", "J": "juliet джульет джульетта", "K": "киловатт", "L": "лимма", "M": "мария", "N": "ноябрь новэмбер", "Q": "кебек", "R": "радио", "S": "сиерра сьера", "T": "тамара",
        "U": "униформ", "W": "whisky виски", "X": "xray экс-рей икс-рей икс", "Y": "янкии", "Z": "зоя", "0": "зироу нуль", "1": "ван", "2": "тоо", "3": "tree сри", "4": "фо", "5": "fife", "6": "", "7": "сэвен", "8": "", "9": "niner найнер"}
BACK = {w.casefold(): c for table in SPELL.values() for c, w in table.items()} | {w: c for c, ws in MORE.items() for w in ws.split()}
CALL = re.compile(r"(?<![^\W_])(?:([A-Z0-9]{1,3})/)?((?:[A-Z]{1,2}|\d[A-Z]|[A-Z]\d)\d[A-Z]{1,4})(?:/([A-Z0-9]{1,3}))?(?![^\W_])")
STRONG = re.compile(r"радиолюб|радиосвяз|позывн|локатор|\bраци[июейя]|\bcq\b|\bqso\b|\bqth\b|\bмгц\b|ham radio|\bham\b|amateur radio|call ?sign|walkie|\bmhz\b|\bpmr", re.I)
TEACH = re.compile(r"науч|\bучить|\bучиться|урок|потрениру|тренировк|попракти|новичок|новичк|начинающ|с чего начать|как (?:мне )?(?:правильно )?(?:вызыва|вызвать|звать|дать|делать|сделать|сказать|отвеча|ответить|прощ|провести)|\bteach|\blearn|lesson|practi[cs]|beginner|newbie|how (?:do i|to|can i|should i) (?:call|answer|make|start|say)", re.I)
ENOUGH = re.compile(r"(?:хватит|конец|законч\w+|стоп|прекрат\w+)[^.!?]{0,15}(?:урок|трениров|уч[её]б|радио)|урок (?:оконч|законч)|(?:stop|end|finish|enough)[^.!?]{0,15}(?:lesson|practi|teach|radio)|lesson (?:is )?over", re.I)
CQ = re.compile(r"\bcq\b|(?:всем[\s,!.]+){2,}|\bсикью\b|си[ -]?кью", re.I)
TRY = re.compile(r"\bcq\b.*\bcq\b|(?:\bcq\b|всем).*(?:\bthis is\b|здесь|говорит|на при[её]ме)|(?:всем[\s,!.]+){2,}|сикью.*сикью", re.I | re.S)
TRAIN = re.compile(r"потрениру|тренировк|урок|practi[cs]|lesson|\btrain", re.I)
MINE = re.compile(r"(?:мой позывной|здесь|говорит|\bя|this is|my call ?sign(?: is)?|\bi am|\bi'm)[\s:,.!-]*(?=([A-Z0-9/]{4,}))", re.I)
OWN = re.compile(r"(?:(?P<sure>мой (?:новый |личный )?позывной|мо[ий]м позывным|позывной у меня|у меня (?:есть )?(?:новый )?позывной|мне (?:дали|выдали|присвоили) (?:новый )?позывной|my (?:new )?(?:ham )?call ?sign(?: is| now is|'s)?|my call is)|\bя|\bi am|\bi'm)(?:\s+(?:это|теперь|now))?[\s:,.«\x22—–-]*(?=[^\W_])", re.I)
NONE = re.compile(r"(?:забудь|удали|сотри)\s+(?:пожалуйста,? )?мой позывной|(?:у меня )?(?:больше )?нет (?:у меня )?(?:больше )?позывного|(?:forget|delete) my call ?sign|(?:no longer have|don't have|have no) (?:a )?call ?sign", re.I)
BYE = re.compile(r"\b73\b|\bпока\b|до (?:свидан|связи|встречи|завтра)|спокойной ночи|\bbye\b|good ?night|see you", re.I)
GADGET = re.compile(r"PS\dPRO|RTX|GTX|MP\d")  # looks like a callsign but is none
PMR = [446.00625 + .0125 * n for n in range(16)]  # MHz, the channels of small licence-free radios in Europe
HEARD = [(re.compile(rf"(?<![^\W_])(?:{a})(?![^\W_])", re.I), b) for a, b in ((r"к[ую]\s?[еэ]с\s?о", "QSO"), (r"к[ую]\s?т[еэ]\s?(?:аш|ха?)", "QTH"), (r"к[ую]\s?[еэ]с\s?[еэ]л[ь]?", "QSL"), (r"к[ую]\s?[еэ]р\s?[еэ]м", "QRM"), (r"си[ -]?к[ьъ]?ю", "CQ"),
    (r"5[ -]9[ -]9", "599"), (r"5[ -]9", "59"), (r"7[ -]3", "73"), (r"8[ -]8", "88"))]  # what the voice recogniser makes of it when it is said clearly, one by one
REPORT = re.compile(r"((?:рапорт|сигнал|слыш|приним|report|signal|copy|read)[^\d.!?]{0,25})([1-5])[ -]([1-9])(?![\d.,]\d|[ -]?\d)", re.I)
BANDS = [(1.81, 2, "160 метров"), (3.5, 3.8, "80 метров"), (7, 7.2, "40 метров"), (10.1, 10.15, "30 метров"), (14, 14.35, "20 метров"), (18.068, 18.168, "17 метров"), (21, 21.45, "15 метров"), (24.89, 24.99, "12 метров"),
         (28, 29.7, "10 метров"), (50, 52, "6 метров"), (70, 70.5, "4 метра"), (144, 146, "2 метра"), (430, 440, "70 сантиметров"), (1240, 1300, "23 сантиметра")]  # MHz, amateur bands in Europe
CHANNEL = re.compile(r"канал|channel", re.I)
COUNT = {w: n for n, names in enumerate("один первый первом первого первому one first,два второй втором второго второму two second,три третий третьем третьего третьему three third,четыре четвертый четвертом четвертого четвертому four fourth,пять пятый пятом пятого пятому five fifth,шесть шестой шестом шестого шестому six sixth,семь седьмой седьмом седьмого седьмому seven seventh,восемь восьмой восьмом восьмого восьмому eight eighth".split(","), 1) for w in names.split()}
LINKS = set("и на до в с от номер канал канала каналу канале каналом каналы каналов and to from on number channel channels".split())
# about where the Estonian districts are: the middle and how far they reach, km
ESTONIA = {"0": (58.6, 22.7, 80), "1": (59.43, 24.75, 25), "2": (59.3, 24.9, 80), "3": (58.95, 24.7, 100), "4": (59.2, 26.8, 85), "5": (58.55, 26.6, 70), "6": (57.85, 26.7, 65), "7": (58.35, 25.6, 50), "8": (58.4, 24.6, 65)}


@functools.lru_cache(8)
def _book(lang, changed):
    out = {}
    for part in re.split(r"^## ", (HERE / f"{lang}.md").read_text(), flags=re.M)[1:]:
        head, _, text = part.partition("\n")
        out[len(out)] = text.strip()
    return out


def book(lang):
    """(words [(names, only in talk about radio, meaning)], Estonian districts, the lesson), read anew when the file changes."""
    try:
        parts = _book(lang, (HERE / f"{lang}.md").stat().st_mtime)
        words = []
        for line in parts[0].splitlines():
            names, _, means = line.partition(": ")
            for sure in (True, False):
                if of := [n.strip(" *") for n in names.split(", ") if n.strip() and n.strip().endswith("*") != sure]:
                    words.append((of, not sure, means))
        return words, dict(l.split(": ", 1) for l in parts[1].splitlines() if ": " in l), parts[2]
    except (OSError, ValueError, KeyError):
        return [], {}, ""


@functools.cache
def prefixes():
    try:
        return [tuple(l.split("\t")) for l in (HERE / "prefixes.tsv").read_text().splitlines()]
    except OSError:
        return []


def country(call):
    """Two letters of the country, or None if no country has such callsigns."""
    for n in (3, 2, 1):
        for a, b, cc in prefixes():
            if len(a) == n and a <= call[:n] <= b:
                return cc


def district(call, after=""):
    """Estonia's digit; ES1ABC/8 works from district 8."""
    return after if after in ESTONIA else call[2]


def calls(text, radio):
    """[(callsign, what stands after the slash, whether in front: another country)] of a message. Without talk of radio only long ones in capitals."""
    text = (text or "").translate(locator.ALIKE)
    if radio:
        text = re.sub(r"[A-Za-z0-9]+", lambda m: m[0].upper(), text)
    out = []
    for m in CALL.finditer(text):
        abroad = m[1] if m[1] and country(m[1] + "0") else ""
        if country(m[2]) and (radio or len(m[2]) >= 6 and not GADGET.match(m[2])):
            out.append((m[2], m[3] or "", abroad))
    return list(dict.fromkeys(out))


def heard(text):
    """What somebody spelled: «Эко Сьерра один Альфа Браво Чарли» is ES1ABC. At least four words in a row and a number among them, so that Роман, Анна and Сергей may stay people."""
    out, run = [], ""
    those = [x for w in re.findall(r"[^\W\d_]+(?:-[^\W\d_]+)?|\d", (text or "").casefold()) for x in ([w] if w in BACK or "-" not in w or not all(p in BACK for p in w.split("-")) else w.split("-"))]
    for w in [*those, ""]:
        if c := BACK.get(w) or (w if w.isdigit() else None):
            run += c
        else:
            if len(run) >= 4 and re.search(r"\d", run) and re.search(r"[A-Z]", run):
                out.append(run)
            run = ""
    return out


def own(text):
    """The callsign somebody says is theirs; "" if they have none any more; None if they say nothing of it. «Я» alone counts only in a talk about radio."""
    text, out = text or "", None
    for m in OWN.finditer(text):
        rest = text[m.end():m.end() + 160]
        if not m["sure"] and not STRONG.search(text):
            continue
        first = re.match(r"[\w/]+", rest)[0]
        found = [c for c, _, _ in calls(first, True)] if first.isascii() else []  # ЕС1АВС in Russian letters may be ES or EC
        if not found and re.match(r"[^\W_]+", rest)[0].casefold() in BACK:
            found = [c for x in heard(rest)[:1] for c, _, _ in calls(x, True)]
        if found and not GADGET.match(found[0]) and found[0] != "N0CALL":
            out = found[0]
    return "" if out is None and NONE.search(text) else out


def unclear(text):
    """Whether they tell their callsign, but not so that every letter is sure: spoken, or in Russian letters."""
    return own(text) is None and any(m["sure"] and re.match(r"(?:[^\W_]+[\s-]+){0,4}?[^\W_]*(?:\d|\b(?:ноль|один|два|три|четыре|пять|шесть|семь|восемь|девять|zero|one|two|three|four|five|six|seven|eight|nine)\b)", text[m.end():], re.I) for m in OWN.finditer(text))


def band(text):
    """The amateur band of a frequency: she would guess it, and wrongly."""
    out = []
    for m in re.finditer(r"(?<![\d.,])(\d{1,4}(?:[.,]\d+)?)(\s?(?:мгц|мегагерц\w*|mhz|megahertz))?(?![\d]|[.,]\d)", text or "", re.I):
        f = float(m[1].replace(",", "."))
        if m[2] or re.fullmatch(r"\d{3}[.,]\d+", m[1]):
            out += [f"{m[1]} МГц это любительский диапазон {name}" for a, b, name in BANDS if a <= f <= b]
    return list(dict.fromkeys(out))[:2]


def channels(text):
    """What is exact about channels of PMR446 radios in a message: on another radio one has to type the frequency."""
    words = re.findall(r"\d+(?:[.,]\d+)?|[^\W\d_]+", re.sub(r"(\d)-?(?:й|м|го|му|th|st|nd|rd)\b", r"\1", (text or "").casefold().replace("ё", "е")))
    known, near = [], set()
    for i, w in enumerate(words):
        if CHANNEL.match(w):
            near |= {i - 1}
            j = i + 1
            while j < len(words) and (words[j] in LINKS or words[j].isdigit() or words[j] in COUNT):
                near.add(j); j += 1
    for i in sorted(near):
        n = None if i < 0 else int(words[i]) if words[i].isdigit() and len(words[i]) < 3 else COUNT.get(words[i])
        if n and n not in known:
            known.append(n)
    show = lambda n: f"{PMR[n - 1]:.5f}".replace(".", "," if locator.language() == "ru" else ".")
    out = [f"канал {n}: {show(n)} МГц" if n <= 16 else f"канала {n} нет, их шестнадцать" for n in known[:4]]
    if not known and re.search(r"(?:все|всех|список|таблиц\w*|\ball|\blist|\btable)\b.{0,15}(?:канал|channel)", text or "", re.I):
        out = [f"канал {n}: {show(n)}" for n in range(1, 17)]
    for m in re.findall(r"\b446[.,]\d{2,5}\b", text or ""):
        f = float(m.replace(",", ".")); n = min(range(16), key=lambda k: abs(PMR[k] - f))
        if abs(PMR[n] - f) < .003 and n + 1 not in known:
            out.append(f"{m} МГц это канал {n + 1}")
    if not out:
        return []
    if any(abs(a - b) == 1 for a in known for b in known):
        out.append("соседние каналы всего в 12,5 кГц друг от друга, и рации, стоящие рядом, могут мешать соседнему каналу, лучше взять через несколько")
    return ["для раций PMR446, у других раций каналы другие, " + "; ".join(out) + ". На любительской рации эту частоту набирают вручную; технически она может там и слушать, и передавать, но по правилам передавать там положено только рациями PMR446: до половины ватта и с несъёмной антенной"]


def spelled(call):
    lang = locator.language()
    return " ".join(SPELL[lang][c] for c in call if c in SPELL[lang])


def spelling(call):
    out = f"{call} по буквам: {spelled(call)}"
    return out + (f", или по-русски: {' '.join(SPELL['names'][c] for c in call)}" if locator.language() == "ru" else "")


def words_for(sign):
    return " или ".join(dict.fromkeys(SPELL[t][sign] for t in ([locator.language()] + ["names"] * (locator.language() == "ru"))))


def about(call, after, abroad, districts):
    cc = country(call)
    out = f"{call}: позывной, {geo.country(cc, locator.language())}"
    if cc == "EE" and (d := districts.get(district(call, after))):
        out += f", округ {district(call, after)}: {d}"
    if cc == "EE" and call[2] != "9" and not abroad:
        out += {4: ", четыре буквы в конце: обычно класс D, начинающий", 3: ", три буквы в конце: обычно класс B", 2: ", две буквы в конце: обычно класс A или клуб", 1: ", одна буква в конце: обычно клуб"}.get(len(call) - 3, "")
    if abroad:
        out += f", сейчас работает из другой страны: {geo.country(country(abroad + '0'), locator.language())}"
    if after in ("P", "M", "MM"):
        out += {"P": ", /P значит переносная станция, не дома", "M": ", /M значит станция в движении, например в машине", "MM": ", /MM значит станция на корабле в море"}[after]
    return out


def fits(call, after, loc):
    """Whether this callsign's home is where the locator is; None if nobody can tell."""
    cc, (a, b) = country(call), locator.middle(loc)
    if cc == "EE" and (at := ESTONIA.get(district(call, after))):
        return geo.apart(a, b, at[0], at[1]) <= at[2] + (0 if len(loc) == 6 else 90)
    t = geo.nearest(a, b)
    return None if not t or t["border"] else t["country"] == cc


def doubt(known, locs):
    """A locator where none of the callsigns is at home, and what it could have been: over the air a digit is easily misheard."""
    home = [(c, a) for c, a, abroad in known if not abroad and a not in ("P", "M", "MM")]
    out = []
    for loc in locs:
        if not home or len(home) < len(known) or any(fits(c, a, loc) is not False for c, a in home):
            continue
        said = f"{loc} не там, где дома {' и '.join(c for c, _ in home)}"
        for n in (3, 2):
            other = {"8": "9", "9": "8"}.get(loc[n])
            if other and any(fits(c, a, maybe := loc[:n] + other + loc[n + 1:]) for c, a in home):
                said += f". Если вместо {loc[n]} было {other}, то всё сходится: {locator.place(maybe)}. Восемь и девять легко перепутать на слух, особенно по-эстонски: kaheksa и üheksa"
                break
        out.append(said + ". Это не точно ошибка, человек мог куда-то поехать, поэтому только спроси, верно ли расслышали")
    return out


def checked(text, own, said):
    """What is right and wrong in a call somebody tries: the program compares, she only tells."""
    out = []
    if CQ.search(text):
        out.append("общий вызов CQ есть")
    if own and said:
        out.append(f"по буквам {said[0]} сказано верно, исправлять нечего" if said[0] in own else f"по буквам получилось {said[0]}, а позывной {own[0]}: " + "; ".join(f"вместо {a} ({words_for(a)}) сказано {b} ({words_for(b)})" for a, b in itertools.zip_longest(own[0], said[0], fillvalue="") if a != b and a and b) if len(said[0]) == len(own[0]) else f"по буквам получилось {said[0]}, а позывной {own[0]}, число знаков не совпадает")
    elif own:
        out.append("позывной назван, но не сказан по буквам")
    elif said:
        out.append(f"по буквам сказан {said[0]}")
    else:
        out.append("своего позывного или имени в вызове нет")
    return "Программа проверила вызов человека, начни с этого: " + ", ".join(out) + ". Других ошибок программа не нашла, не выискивай их сама"


class Radio:
    """What she should know for one answer. Everybody has their own talk about radio."""

    def __init__(self, home=None, known=lambda key: "", hers="", meaning=""):
        """known: the callsign in somebody's profile; hers: her own one, made up."""
        self.known, self.hers, self.meaning = known, hers, meaning
        self.places, self.of, self.at, self.lesson, self.mine, self.exam = locator.Heard(), {}, {}, {}, {}, exam.Exam(home=home)

    def tidy(self, key, text, now=None):
        """Spoken words as they were meant: in a talk about radio «5 9» is the report 59, and «куесо» is QSO."""
        if text and (STRONG.search(text) or CQ.search(text) or heard(text) or (now or time.time()) - self.at.get(key, NEVER) < KEEP):
            for a, b in HEARD:
                text = a.sub(b, text)
            text = REPORT.sub(r"\1\2\3", text)
        return text

    def note(self, key, text, lang=None, now=None):
        now, text = now or time.time(), text or ""
        lang = lang or locator.language()
        spoken, new = heard(text), locator.find(text)[0]
        radio = bool(STRONG.search(text) or new or CQ.search(text)) or now - self.at.get(key, NEVER) < KEEP
        if game := self.exam.note(key, text, radio, lang, now):
            self.at[key] = now
            self.lesson.pop(key, None)
            return game
        written = found = calls(text, radio)
        if m := MINE.search(text.translate(locator.ALIKE)) or MINE.search(text):
            for c, a, b in written:
                if c in m[1].upper():
                    self.mine[key] = c
        found = found + [] if written else [x for w in spoken for x in calls(w, True)]
        strong = bool(STRONG.search(text) or new or found or spoken or CQ.search(text))
        words, districts, lesson = book(lang)
        out = [self.places.note(key, text, now)]
        if spoken and not locator.find(text)[0]:  # a locator, too, may be spelled
            out[0] = out[0] or self.places.note(key, " ".join(spoken), now)
        old = [x for t, x in self.of.get(key, []) if now - t < KEEP and x not in found]
        if found:
            self.of[key] = [(now, x) for x in [*old, *found][-3:]]
        facts = [about(c, a, b, districts) + ". " + spelling(c) for c, a, b in found[:2]]
        if new or found:
            facts += doubt(found or old, new or [x for t, x in self.places.of.get(key, []) if now - t < KEEP][-1:])
        if call := own(text):
            self.mine[key] = call
            facts.insert(0, f"{call} это позывной самого человека" + ("; программа впишет его в карточку, так что обещай запомнить смело" if key else ""))
        elif unclear(text):
            facts.insert(0, "человек назвал свой позывной, но расслышать его точно не удалось. Не угадывай его: попроси сказать по буквам, Эко Сьерра один и так далее, или написать латинскими буквами")
        if not key and (call or unclear(text)):
            facts.insert(0, "у этого собеседника нет карточки, и его позывной у тебя не сохранится. Не обещай запомнить, а скажи честно: записать его можно в консоли, F4, «Люди», строка «позывной», или назвать тебе в мире")
        if self.hers and (strong or key in self.lesson):
            facts.append(f"у тебя самой позывной {self.hers}, {spelling(self.hers)}. {self.meaning}Он выдуманный, для игры: настоящие на Q не начинаются, и в настоящий эфир с ним нельзя")
        facts += channels(text) + band(text) if radio else []
        facts += [f"{' или '.join(names[:1])}: {means}" for names, only, means in words if (radio or not only) and any(re.search(rf"(?<![\w.,]){re.escape(n)}(?!\w)", text, re.I) for n in names)][:4]
        if strong:
            self.at[key] = now
        if ENOUGH.search(text):
            self.lesson.pop(key, None)
        elif strong and TEACH.search(text) or radio and TRAIN.search(text) or now - self.lesson.get(key, NEVER) < LESSON:
            self.lesson[key] = self.lesson.get(key, now) if not strong else now
        teaching = key in self.lesson and now - self.lesson[key] < LESSON and radio
        if TRY.search(text) or spoken and (teaching or written):
            facts.insert(0, checked(text, [c for c, _, _ in written], spoken))
        if facts:
            out.append("О радио программа точно знает: " + ". ".join(facts) + ". Верь этому, а не своей памяти, и скажи своими словами только то, что сейчас к месту. Чего о радио не знаешь точно, не придумывай.\n")
        if teaching:
            mine = self.mine.get(key) or self.known(key) or "N0CALL"
            for name, w in (("{call}", mine), ("{spelled}", spelled(mine)), ("{english}", " ".join(SPELL["en"][c] for c in mine))):
                lesson = lesson.replace(name, w)
            out.append(lesson + ("\nN0CALL это выдуманный позывной для примеров, своего человек ещё не назвал. Если ты знаешь его позывной, возьми его.\n" if mine == "N0CALL" else "\n"))
        elif radio and BYE.search(text):
            out.append("Вы говорили о радио, и человек прощается: ответь по-радиолюбительски, «73!».\n")
        return "".join(out) + (exam.HERTZ if radio and "".join(out) else "")
