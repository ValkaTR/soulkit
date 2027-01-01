"""What the terminal shows while somebody is awake: a welcome, a log in columns, and three fixed lines at the bottom: her present state, the line for typing to her (typed.py), and the keys.

The other modules go on using print(): after start() each printed line comes through here, gets its time, its subject and its colour (SUBJECTS).
What people and she say has functions of its own (heard, spoke, pressed, came, thought), with English words in the calls, because tongue.py asks for a translation of Russian ones outside print().
Where the output is no terminal (a file, a pipe, the tests), or with NO_COLOR set, everything stays as plain as it was printed.

F2 (or Tab) leaves only the conversation: what people and she say, and errors. Pressed again it brings the rest back. The choice is kept in .console.

PgUp and PgDn go through the log without disturbing it: what comes meanwhile waits below. F3 brings her into the world or out of it, see live.py. F4 opens her notes in place of the log, see papers.py.

The log scrolls in a scrolling region above the bottom lines, so the terminal's own scrollback, search and copying work as usual."""
import atexit, collections, datetime, io, json, os, pathlib, re, select, shutil, signal, subprocess, sys, termios, threading, time, unicodedata, urllib.request

import typed

HERE = pathlib.Path(__file__).resolve().parent
NICK = 14      # width of the column that says who or what
WIDEST = 100   # the panels do not grow wider
KEPT = 3000    # entries that can be shown again when F2 is pressed,
AGAIN = 400    # and how many of them are
FOOT = 3       # lines at the bottom
DAYS = "понедельник вторник среда четверг пятница суббота воскресенье".split()
MONTHS = "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split()

# colours of the 256-colour table: they look the same in every terminal
PINK, PURPLE, FRAME, GREY, DIM, WHITE, GREEN, YELLOW, ORANGE, RED, BLUE, CYAN = 212, 141, 97, 245, 240, 255, 114, 221, 215, 203, 111, 80
PEOPLE = 80, 114, 221, 111, 215, 150, 117, 180, 157, 223, 74, 185  # each person keeps one of these; none looks like her pink or an error
STRONG, DULL = "\x1b[1m", "\x1b[2m"
ENEMY = "/враг", "/враги", "/enemy", "/enemies"  # with a name behind it: enemies for a game with rules, see Stories.spawn()
AFAR = "STAY" in os.environ  # somebody looks at this console from elsewhere, see stay.py: Ctrl+C closes only the view
SLEEP = "/спать", "/усни", "/спи", "/sleep"  # typed: good night
HE = False  # whether the character of this console is he
STOP = "/stop", "/стоп"  # typed at the bottom: her answer ends here
WHO = "Консоль"  # the name of whoever types here
PATIENCE = 90  # seconds: for so long other news wait for her answer

# how a printed line begins -> its subject, its colour. The matched words are not shown again. The first that fits
SUBJECTS = [(re.compile(p, re.I), s, c) for p, s, c in (
    (r"claude(?:_jobs\.jsonl)?(?:[,:]| сломался:)\s*", "Claude", ORANGE), (r"protoflux[,:]\s*", "ProtoFlux", ORANGE), (r"(?=без Клода)", "Claude", ORANGE), (r"доска:\s*", "Claude", ORANGE),
    (r"ollama:\s*|mind:\s*", "ум", PURPLE), (r"калькулятор:\s*", "калькулятор", CYAN), (r"(?=сведения о файле|заметки в файле|фото не измер|поиск художника)", "файл", CYAN), (r"график:\s*|(?=график не)", "график", CYAN), (r"инструмент\s+", "инструмент", CYAN), (r"википедия:\s*|wikipedia\.log:\s*", "википедия", CYAN), (r"инвентарь:\s*", "инвентарь", CYAN), (r"гуглит:\s*|web\.log:\s*", "гуглит", CYAN),
    (r"(?=голос |без голоса|не смогла сказать|звук:)", "голос", BLUE), (r"(?=слух |без слуха|не расслышала|тишина от|кнопка «Говорить|запись не сохр)", "слух", BLUE),
    (r"(?=без глаз|камера:)", "глаза", BLUE), (r"(?=огляделась)", "глаза", BLUE), (r"слышу:\s*", "слышу", GREY), (r"мир:\s*|(?=мир не слышу|мир, не вышло|кнопка «Послушать)", "звуки мира", BLUE), (r"пьедестал[,:]\s*", "пьедестал", BLUE), (r"(?=оригинал картинки|звук, без слов|звук не)", "пьедестал", BLUE),
    (r"дневник:\s*", "дневник", PURPLE), (r"(?=без дневника|дневник подождёт|тайный дневник)", "дневник", PURPLE), (r"итог, \s*|(?=итог подождёт)", "итог", PURPLE), (r"опыт:\s*", "опыт", PURPLE), (r"вера:\s*", "убеждения", PURPLE), (r"заживает:\s*", "заживает", PURPLE),
    (r"состояние:\s*|(?=состояние прежнее)", "настроение", PINK), (r"карточка\s+(?!подожд)|(?=карточка|без карточки)", "карточка", GREEN), (r"облик:\s*|(?=облик,)", "облик", GREEN), (r"похоже на личное:\s*|(?=не поняла, личное)", "личное", GREEN), (r"друг\s+", "друг", GREEN),
    (r"игра:\s*|(?=игра,)", "игра", PINK), (r"кубик:\s*", "кубик", YELLOW), (r"кубики:\s*", "кубики", YELLOW), (r"отряд:\s*", "отряд", GREEN), (r"мастер:\s*", "мастер", PINK), (r"добыча:\s*", "добыча", PINK), (r"словарь:\s*|(?=словарь )", "словарь", GREEN), (r"в альбом:\s*|альбом[,:]\s*", "альбом", GREEN), (r"напоминани[ея][,:]\s*", "напоминание", YELLOW), (r"отсчёт:\s*", "отсчёт", YELLOW), (r"подарок:\s*|(?=подарок)", "подарок", PINK),
    (r"(?=шкатулка|мелодия)", "шкатулка", PINK), (r"показ[,:]\s*|(?=показ|включает звук|звук)", "показывает", PINK), (r"(?=перерыв)", "перерыв", YELLOW), (r"тело:\s*|(?=тело|без настоящего тела)", "тело", GREY),
    (r"стоп:\s*", "стоп", YELLOW), (r"истории:\s*", "истории", PINK), (r"шрифт:\s*", "шрифт", CYAN), (r"голограммы:\s*", "голограммы", CYAN), (r"дверь[:,]\s*", "дверь", CYAN), (r"(?=просыпается|живу в мире|живу в консоли|верну(?:лась|лся) в консоль|сплю|выспалась|мир переименовали|мир «[^»]*» закрылся|теперь говорит|вторая|без второй|тише)", "жизнь", PINK), (r"смотритель:\s*", "смотритель", CYAN), (r"связь пропала:\s*", "связь", RED), (r"(?=забыла)", "забвение", YELLOW))]
STAMP = re.compile(r"\[\d\d:\d\d:\d\d\] ")  # some lines bring their own time
TROUBLE = re.compile(r"\w(?:Error|Exception|Timeout|Expired)\b|не вышл|не выш[её]л|\bне смогла|сбился|пропал|не сохранил|не откры(?:лся|лась)|не включился|не качнулось|не расслышала|сломал|молчит:|отцепилось|^без (?!карточки: со)|^log:|\.jsonl?:")
WAITS = re.compile(r"подожд[её]т|запишу потом")
GOOD = re.compile(r"готов\b|Нажми F3|вернулся|выспалась|^живу в мире")

KINDS = {"said": "ответ", "present": "подарок", "glance": "смотрит вокруг", "muse": "хочет поболтать", "translate": "перевод", "profile": "карточка", "state": "настроение", "diary": "дневник", "secret diary": "тайный дневник", "wisdom": "опыт", "beliefs": "убеждения", "words": "словарь", "weighed": "личное ли это", "look": "облик", "story": "игра", "referee": "судья в игре", "hero": "новый герой", "mates": "спутники", "tale": "новое приключение",
         "looked again": "подпись к снимку", "thought about a picture": "мысли о снимке", "month": "итог месяца", "year": "итог года", "hurt": "обиды", "healing": "заживает", "reminder": "напоминание"}
ACTIONS = {"talk": "говорит в микрофон…", "talk, no reply": "говорит в микрофон, ответа не ждёт…", "talk, done": "микрофон выключен", "talk, not now": "кнопка «Говорить», но микрофон не включился", "plate": "кнопка «Пьедестал»", "chat switch": "кнопка «Беседа»", "listen around": "просит послушать мир", "stop": "говорит «Стоп»", "touch": "касается её",
           "boop": "бупает в носик", "show": "показывает снимок", "given": "кладёт на пьедестал", "camera": "кнопка «Камера»", "timer": "кнопка «Таймер» на камере", "show without camera": "хочет снять без камеры", "add": "молча добавляет пустоту", "reply": "просит ответить сейчас", "switch mind": "меняет ум", "forget": "просит забыть разговор",
           "good night": "желает спокойной ночи", "language": "переключает язык", "look switch": "кнопка «Автоглаза»", "hear switch": "кнопка «Автослух»", "claude button": "нажимает кнопку Клода"}
WORDS = {"mood": "настроение", "feeling": "чувство", "thought": "мысль", "interest": "увлечение", "wishes": "желания", "steps": "шаги", "fulfilled": "исполнилось", "let go": "отпустила", "word": "слово", "means": "значит", "by": "от кого", "again": "снова болит", "times": "раз", "stage": "стадия",
         "hurt": "болит", "deep": "глубоко", "view": "взгляд", "leans": "склоняется", "secret": "секрет", "who": "кто", "text": "текст", "size": "размер", "note": "заметка", "title": "название", "keep": "хранить", "new": "новое", "gone": "ушло", "healed": "зажило", "forgiven": "прощено"}
QUIET = 45  # seconds without a sign of life from the mind, before the console says so
DOING = {"sleep": ("спит", PURPLE), "counting": ("ведёт отсчёт", YELLOW), "answering": ("отвечает", GREEN), "listening": ("слушает", BLUE), "speaking": ("говорит", GREEN), "asking": ("Claude ждёт решения", ORANGE), "building": ("Claude работает", ORANGE), "chat": ("беседа", CYAN)}
STATES = {"done": "готово", "failed": "не получилось", "stopped": "остановлено", "declined": "отказ", "expired": "никто не ответил"}

LETTERS = {"А": "╔═╗╠═╣╩ ╩", "Б": "╔══╠═╗╚═╝", "В": "╔╗ ╠╩╗╚═╝", "Г": "╔══║  ╩  ", "Д": "╔═╗║ ║╩═╩", "Е": "╔═╗║╣ ╚═╝", "Ж": "╗║╔╠╬╣╝║╚", "З": "╔═╗ ═╣╚═╝", "И": "╦ ╔╦║╔╝║╩╝ ╩", "Й": "╦~╔╦║╔╝║╩╝ ╩", "К": "╦╔═╠╩╗╩ ╩", "Л": "╔═╗║ ║╝ ╩", "М": "╔╦╗║║║╩ ╩", "Н": "╦ ╦╠═╣╩ ╩", "О": "╔═╗║ ║╚═╝",
           "П": "╔═╗║ ║╩ ╩", "Р": "╔═╗╠═╝╩  ", "С": "╔═╗║  ╚═╝", "Т": "╔╦╗ ║  ╩ ", "У": "╦ ╦╚═╣╚═╝", "Ф": "╔╦╗╚╬╝ ╩ ", "Х": "╗ ╔ ╬ ╝ ╚", "Ц": "╦ ╦║ ║╚═╬", "Ч": "╦ ╦╚═╣  ╩", "Ш": "╦╦╦║║║╚╩╝", "Щ": "╦╦╦║║║╚╩╬", "Ъ": "═╗  ╠╗ ╚╝", "Ы": "╦ ╦╠╗║╚╝╩", "Ь": "╦  ╠═╗╚═╝", "Э": "╔═╗ ═╣╚═╝", "Ю": "╦╔╗╠╣║╩╚╝", "Я": "╔═╗╚═╣╔╝╩"}
MOUSE = "╭──╮   ╭──╮", "│  ╰───╯  │", "╰╮ ●   ● ╭╯", "═╡   ♥   ╞═", " ╰───────╯ "

# what people write may hold codes that would steer the terminal, or turn the direction of the text
CODES = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)?|.)?|[\x00-\x08\x0b-\x1f\x7f-\x9f\u200e\u200f\u202a-\u202e\u2066-\u2069]")


# --- text and its width

def clean(text):
    return CODES.sub("", str(text).replace("\t", "    "))


def width(text):
    """How many cells it takes."""
    return sum(0 if unicodedata.combining(c) or c in "\u200b\u200d\ufe0e\ufe0f" else 2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)


def cut(text, room):
    """At most so many cells, with … where something is missing."""
    if width(text) <= room:
        return text
    out, n = "", 0
    for c in text:
        n += width(c)
        if n > room - 1:
            break
        out += c
    return out + "…" if room > 0 else ""


def fit(text, room):
    """Exactly so many cells."""
    text = cut(text, room)
    return text + " " * (room - width(text))


def wrap(text, room):
    """Lines of at most so many cells. The spaces at the beginning stay, for lists."""
    out = []
    for line in text.split("\n"):
        ahead = line[:len(line) - len(line.lstrip())][:room // 2]
        now, n = ahead, width(ahead)
        for word in re.findall(r"\S+\s*", line):
            bare = width(word.rstrip())
            if n + bare > room and now.strip():
                out.append(now.rstrip())
                now, n = ahead, width(ahead)
            while n + width(word.rstrip()) > room:  # longer than a whole line
                head = ""
                for c in word:
                    if n + width(head + c) > room:
                        break
                    head += c
                if not head:
                    break
                out.append(now + head)
                now, n, word = ahead, width(ahead), word[len(head):]
            now, n = now + word, n + width(word)
        out.append(now.rstrip())
    return out


def paint(text, colour, also=""):
    return f"{also}\x1b[38;5;{colour}m{text}\x1b[0m" if text else ""


def lit(text, colour):
    """A line of an event: names in «» and sums of money stand out, remarks in brackets step back."""
    def one(m):
        return paint(m[0], WHITE if m[0][0] == "«" else GREEN if m[0][0] in "$~" else DIM if colour != YELLOW else colour) + f"\x1b[38;5;{colour}m"
    return f"\x1b[38;5;{colour}m" + re.sub(r"«[^«»]*»|~?\$\d[\d.]*|\([^()]*\)", one, text) + "\x1b[0m"


def ago(seconds):
    h, m = divmod(int(seconds) // 60, 60)
    return f"{h} ч {m:02} мин" if h else f"{m} мин" if m else f"{int(seconds)} с"


def comma(n, digits=1):
    return f"{n:.{digits}f}".replace(".", ",")


def count(n, one, few, many):
    return f"{n} {one if n % 10 == 1 and n % 100 != 11 else few if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else many}"


def gauge(part, cells=8):
    n = round(max(0, min(1, part)) * cells)
    return "█" * n + "░" * (cells - n)


def told(x, deep=0):
    """What her mind noted, as lines instead of JSON."""
    name = lambda k: WORDS.get(k, str(k))
    if isinstance(x, dict):
        out = []
        for k, v in x.items():
            if v in (None, "", [], {}):
                continue
            inner = told(v, deep + 1)
            out += [f"{name(k)}: {inner[0]}"] if len(inner) == 1 else [f"{name(k)}:", *("  " + i for i in inner)]
        return [", ".join(out)] if deep and out and sum(map(len, out)) < 90 and not any(o.startswith("  ") for o in out) else out or ["ничего"]
    if isinstance(x, (list, tuple)):
        return [o for v in x for o in (lambda i: ["• " + i[0], *("  " + r for r in i[1:])])(told(v, deep + 1))] or ["ничего"] if len(x) != 1 else told(x[0], deep + 1)
    return ["да" if x is True else "нет" if x is False else " | ".join(p for p in map(str.strip, str(x).split("|")) if p) or "ничего"]


def hue(name):
    return PEOPLE[sum(ord(c) * (i + 1) for i, c in enumerate(name)) % len(PEOPLE)]


class Raw:
    """Finished lines in the log, such as a panel."""

    def __init__(self, rows):
        self.rows = rows


# --- the terminal

HIS = {"она сама": "он сам", "сама": "сам", "она": "он", "её": "его", "ей": "ему", "научилась": "научился"}


def his(text):
    """A label of the console that speaks of her, for one who is he. Never for what people have written."""
    if not text or not HE:
        return text
    return re.sub(r"\b(?:" + "|".join(HIS) + r")\b", lambda m: (w := HIS[m[0].lower()]) and (w.capitalize() if m[0][0].isupper() else w), text, flags=re.I)


def named(nick, somebody):
    """[Mila] is somebody, *ум* is something the program tells; an arrow stays an arrow."""
    return (f"[{nick}]" if somebody else f"*{nick}*") if re.search(r"\w", nick) else nick


class Screen:
    """Everything goes through here, line by line, under one lock."""

    def __init__(self, out):
        self.out, self.lock, self.size, self.day = out, threading.RLock(), None, None
        self.open, self.later, self.ruled = 0, [], False  # since when an answer is awaited; what does not belong to it and waits until after it; whether the last thing shown was a line across
        self.now, self.source, self.since, self.sums, self.closed = {}, None, time.time(), {}, False
        self.old, self.only = collections.deque(maxlen=KEPT), False  # the entries so far; whether only the conversation is shown
        self.tty = None  # how the keyboard was set before
        self.task = None  # (what her mind is doing, since when)
        self.typing, self.said, self.door = typed.Line(), None, None  # the line at the bottom; said(words) and door(): what live.py does when something was typed, and at F3
        self.notes, self.pane, self.top = None, None, 0  # notes(): what F4 opens; pane: it, while it is open (papers.Desk), and its first line on the screen
        self.lent = False  # an editor has the terminal
        self.view, self.back, self.missed = None, 0, []  # while somebody reads the history: all its lines, how far from the end they are, and what has come since

    # the log

    def room(self):
        return shutil.get_terminal_size((100, 30)).columns

    def raw(self, lines, keep=True):
        """Finished lines, colours and all. keep: they are no entry of the log yet."""
        with self.lock:
            self.frame()  # first, for it may show the whole log anew
            if keep:
                self.old.append(Raw(list(lines)))
            if self.view is not None:  # they wait below
                self.view, self.missed, self.back = [*self.view, *lines], [*self.missed, *lines], self.back + len(lines)
                return
            self.write("".join(f"{x}\x1b[0m\x1b[K\r\n" for x in lines))

    def write(self, text):
        if self.lent:
            return
        try:
            self.out.write(text)
            self.out.flush()
        except (OSError, ValueError):  # the terminal was closed: that is no reason to stop living
            pass

    def line(self, nick, colour, text, ink=GREY, talk=False, mark="│", style=None, always=False):
        """One entry. nick: who or what it is about; an empty one continues the entry before. talk: somebody says it; always: an error, to be seen in any case."""
        with self.lock:
            if nick == "ум" and self.open and time.time() - self.open < PATIENCE and not always:
                self.later.append((nick, colour, text, ink))
                return
            self.frame()
            entry = datetime.datetime.now(), cut(clean(nick), NICK), colour, clean(text).strip("\n"), ink, talk, mark, style, always
            self.old.append(entry)
            if rows := self.drawn(entry):
                self.raw(rows, keep=False)

    def across(self):
        """The line between one exchange and the next: what was asked, how she came to her answer, the answer."""
        self.line("", FRAME, "", FRAME, talk=True, mark="─")

    def exchange(self, begins):
        """An exchange begins, or it is over. Then follows what had to wait."""
        with self.lock:
            if not begins:
                self.across()
            self.open, later, self.later = 0, self.later, []
            for x in later:
                self.line(*x)
            if begins:
                self.across()
                self.open = time.time()

    def drawn(self, entry):
        """The finished lines of an entry, or none if it is hidden just now."""
        if isinstance(entry, Raw):
            return [] if self.only else entry.rows
        at, name, colour, text, ink, talk, mark, style, always = entry
        if self.only and not (talk or always):
            return []
        if mark == "─":
            again, self.ruled = self.ruled, True
            return [] if again else [rule("", self.room())]
        self.ruled = False
        left, out = NICK + 15, []
        if self.day != at.date():
            if self.day:
                out.append(rule(f"{DAYS[at.weekday()]}, {at.day} {MONTHS[at.month - 1]} {at.year}", self.room()))
            self.day = at.date()
        style, bar = style or (lambda t: lit(t, ink)), paint("┃", colour, STRONG) if talk else paint(mark, FRAME)
        name = named(name, talk or mark == "┤")
        head = f" {paint(f'{at:%H:%M:%S}', GREY if talk else DIM) if name else ' ' * 8} {' ' * (NICK + 2 - width(name))}{paint(name, colour, STRONG if talk else DULL)} {bar} "
        more = " " * (left - 2) + (bar if talk or mark == "┃" else paint("│", FRAME)) + " "
        return out + [(more if i else head) + style(r) for i, r in enumerate(wrap(text, max(20, self.room() - left)))]

    def turn(self):
        """F2: only the conversation, or everything. The last entries are shown again accordingly; what was on the screen stays above, in the scrollback."""
        with self.lock:
            self.only, self.view, self.missed, self.pane = not self.only, None, [], None
            try:
                (HERE / ".console").write_text("talk" if self.only else "all")
            except OSError:
                pass
            shown, self.day, self.ruled = [], None, False
            for e in reversed(self.old):
                self.day = None if isinstance(e, Raw) else e[0].date()  # no line for the day yet
                if self.drawn(e):
                    shown.insert(0, e)
                    if len(shown) == AGAIN:
                        break
            self.day, self.ruled = None, False
            rows = [rule("только разговор" if self.only else "всё вместе", self.room()), *(r for e in shown for r in self.drawn(e))]
            size = shutil.get_terminal_size((100, 30)).lines - FOOT
            self.write("\r\n" * size + "\x1b[H" + "\x1b[2K\x1b[B" * (size - 1) + "\x1b[2K\x1b[H")
            self.raw(rows, keep=False)
            self.foot()

    # her notes, in place of the log

    def unfold(self):
        """F4."""
        with self.lock:
            if not self.notes or not self.height():
                return
            if self.view is None:  # the log waits below, as while somebody reads the history
                self.view, self.back, self.missed = self.everything(), 0, []
            self.pane, self.top = self.notes(), 0
            self.foot()

    def shut(self):
        with self.lock:
            self.pane = None
            self.tail()

    def sheet(self, high, room):
        """The notes as lines, one for each, so that nothing moves while one goes through them. Where some do not fit into their line, the chosen one stands in full below the list."""
        p, room_ = self.pane, max(20, room - 4)
        rows, chosen = p.rows, p.here()
        lead = lambda r: (f"{cut(r.label, 24)}: " if r.label else "") + ("[секрет] " if r.secret else "")
        flat = lambda r: " ".join(clean(r.text).split())
        note = lambda r: f"   {clean(r.note)}" if r.note else ""
        below = high // 3 if any(width(lead(r) + flat(r) + note(r)) > room_ or "\n" in r.text for r in rows) else 0
        inner = high - 2 - below
        lines, group = [], ""  # the rows with their headings between them
        for r in rows:
            if (now := getattr(r, "group", "")) != group:
                lines += [None] * bool(lines) + [now]
                group = now
            lines.append(r)
        at = next((i for i, r in enumerate(lines) if r is chosen), 0)
        first = at - 1 if at and isinstance(lines[at - 1], str) else at  # its heading comes into sight with it
        self.top = max(0, min(self.top, first, len(lines) - inner))
        if at >= self.top + inner:
            self.top = at - inner + 1
        out = [rule(cut(clean(p.title()), room - 8), room)]
        for r in lines[self.top:self.top + inner]:
            if r is None or isinstance(r, str):
                out.append(paint(f"  {cut(clean(r), room_ - 2).upper()}", PINK, STRONG) if r else "")
                continue
            one, first = r is chosen, lead(r)
            if one and self.inline():  # it is typed over just here
                typing = p.line
                out.append(paint("▌ ", PINK) + (paint(f"{cut(r.label, 24)}: ", CYAN, STRONG) if r.label else "") + self.cursor(typing.text.replace("\n", "⏎"), typing.at, max(10, room_ - width(f"{cut(r.label, 24)}: " if r.label else "") - 1), "\x1b[48;5;54m"))
                continue
            text = cut(flat(r), max(10, room_ - width(first) - min(width(note(r)), room_ // 3)))
            out.append((paint("▌ ", PINK) if one else "  ") + (paint(f"{cut(r.label, 24)}: ", CYAN, STRONG if one else "") if r.label else "") + (paint("[секрет] ", YELLOW) if r.secret else "")
                       + paint(text, WHITE if one else 250, STRONG if one else "") + paint(cut(note(r), room_ - width(first + text)), GREY if one else DIM))
        if not rows:
            out.append(paint("  пусто", DIM))
        out += [""] * (inner + 1 - len(out))
        more = sum(r is not None and not isinstance(r, str) for r in lines[self.top + inner:])
        out.append(rule(f"ниже ещё {more}" if more else "", room))
        if below:
            text = wrap(clean(chosen.text), room_) + ([""] + wrap(clean(chosen.note), room_) if chosen.note else [])
            out += ["  " + paint(t, WHITE) for t in (text[:below - 1] + ["…"] if len(text) > below else text)]
        return out + [""] * (high - len(out))

    def paper(self):
        """Paints them."""
        high = self.height()
        rows = self.sheet(high, self.size.columns)
        self.write("\x1b7" + "".join(f"\x1b[{i + 1};1H\x1b[0m\x1b[2K{rows[i] if i < len(rows) else ''}" for i in range(high)) + "\x1b[0m\x1b8")

    def lend(self, command):
        """Gives the terminal to an editor until it is closed. What happens meanwhile waits. Returns whether it ran."""
        fd = sys.stdin.fileno()
        now, mine = termios.tcgetattr(fd), os.getpgrp()
        with self.lock:
            self.write("\x1b7\x1b[r\x1b8\x1b[0m\x1b[?25h\x1b[?2004l\x1b[2J\x1b[H")
            self.lent = True
        signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTTOU})
        try:
            if self.tty:
                keyboard(*self.tty)
            p = subprocess.Popen(command, process_group=0, stdin=fd, stdout=self.out.fileno(), stderr=self.out.fileno())  # a group of its own: Ctrl+C there is no good night
            os.tcsetpgrp(fd, p.pid)
            os.kill(p.pid, signal.SIGCONT)  # in case it was quicker than this
            return p.wait() == 0
        except OSError:
            return False
        finally:
            try:
                os.tcsetpgrp(fd, mine)
            finally:
                signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTTOU})
            keyboard(fd, now)
            with self.lock:
                self.lent = False
                self.write("\x1b[0m\x1b[2J\x1b[?25l\x1b[?2004h")
                if self.closed:
                    self.write("\x1b[?25h\x1b[?2004l")
                elif self.height():
                    self.write(f"\x1b[1;{self.size.lines - FOOT}r\x1b[H")
                    self.foot()

    # the history

    def height(self):
        """How many lines the log has on the screen, or 0 if the window is too low for the lines at the bottom."""
        return self.size.lines - FOOT if self.size and self.size.lines >= FOOT + 6 and self.source else 0

    def everything(self):
        """All lines of the log, as wide as the window is now."""
        day, ruled, self.day, self.ruled = self.day, self.ruled, None, False
        rows = [r for e in list(self.old) for r in self.drawn(e)]
        self.day, self.ruled = day, ruled
        return rows

    def scroll(self, way):
        """way: 1 a page back, -1 a page forward, 2 to the very beginning, 0 to the end."""
        with self.lock:
            if not (high := self.height()) or self.pane or self.view is None and way < 1:
                return
            if self.view is None:
                self.view, self.back, self.missed = self.everything(), 0, []
            most = max(0, len(self.view) - high)
            self.back = most if way == 2 else 0 if not way else max(0, min(most, self.back + way * (high - 2)))
            if not self.back:
                return self.tail()
            end = len(self.view) - self.back
            rows = self.view[max(0, end - high):end]
            self.write("\x1b7" + "".join(f"\x1b[{i + 1};1H\x1b[0m\x1b[2K{rows[i] if i < len(rows) else ''}" for i in range(high)) + "\x1b[0m\x1b8")
            self.foot()

    def tail(self):
        """Back at the end: the screen as it was left, and then what has come since, so that nothing is missing in the terminal's own scrollback."""
        with self.lock:
            rows, missed, high = self.view or self.everything(), self.missed, self.height()
            self.view, self.back, self.missed = None, 0, []
            rows = rows[:len(rows) - len(missed)][-(high - 1):]
            self.write("".join(f"\x1b[{i + 1};1H\x1b[0m\x1b[2K" for i in range(high)) + "\x1b[H" + "".join(f"{x}\x1b[0m\x1b[K\r\n" for x in [*rows, *missed]))
            self.foot()

    # the keyboard

    def listen(self):
        """Its own thread: what is typed, and the keys. Ctrl+C goes on working as ever."""
        try:
            fd = sys.stdin.fileno()
            if not os.isatty(fd) or os.tcgetpgrp(fd) != os.getpgrp():
                return
            self.tty = fd, termios.tcgetattr(fd)
            new = termios.tcgetattr(fd)
            new[3] &= ~(termios.ICANON | termios.ECHO)
            new[0] &= ~termios.IXON  # Ctrl+S must not make everything stand still
            new[6][termios.VLNEXT] = new[6][termios.VDISCARD] = new[6][termios.VSUSP] = b"\0"  # Ctrl+Z takes back a change in her notes
            termios.tcsetattr(fd, termios.TCSANOW, new)
            self.write("\x1b[?2004h")  # what is pasted comes marked as such: its line ends send nothing
            while not self.closed and self.source:
                keys = b""
                half = self.typing.rest if not self.pane else (self.pane.line or self.pane.keys).rest
                if select.select([fd], [], [], .1 if half else .5)[0]:
                    keys = os.read(fd, 4096)
                    if not keys:
                        return
                elif not half:
                    continue
                try:
                    if self.pane:
                        if self.pane.feed(keys, not keys):
                            self.foot()
                        else:
                            self.shut()
                    else:
                        self.keyed(self.typing.feed(keys, not keys))
                except (OSError, termios.error):
                    raise
                except Exception as e:  # one odd key must not make the keyboard deaf
                    self.line("клавиши", YELLOW, repr(e)[:200], YELLOW, always=True)
        except (OSError, ValueError, AttributeError, termios.error):
            pass

    def keyed(self, done):
        for what, *words in done:
            if what == "talk":
                self.turn()
            elif what == "door" and self.door:
                self.door()
            elif what == "notes":
                self.unfold()
                return
            elif what == "redraw":
                self.frame(again=True)
            elif what in ("page up", "page down", "oldest", "newest"):
                self.scroll({"page up": 1, "page down": -1, "oldest": 2, "newest": 0}[what])
            elif what == "send" and self.said:
                self.scroll(0)
                self.said(words[0])
        self.foot()

    def printed(self, text, wrong=False):
        """A line some module printed."""
        text = STAMP.sub("", clean(text), count=1).rstrip()
        if not text.strip():
            return
        if wrong:  # the course of an error, line by line
            return self.line("ошибка" if not text.startswith(" ") else "", RED, text, RED, mark="┃", style=lambda t: paint(t, RED), always=True)
        if text.startswith("  "):  # goes with the line before
            return self.line("", GREY, text[2:], {"♥ −": RED, "♥ +": GREEN}.get(text[2:5], GREY))
        bad, late, good = TROUBLE.search(text), WAITS.search(text), GOOD.search(text)
        nick, colour, rest = "", GREY, text
        for pattern, s, c in SUBJECTS:
            if m := pattern.match(text):
                nick, colour, rest = s, c, text[m.end():]
                break
        if nick == "Claude":
            state, _, more = rest.partition(" ")
            if state in STATES:
                bad, good, rest = state == "failed", state == "done", f"{STATES[state]}. {more.strip()}"
            bad = bad or re.match(r"\w+ \{.* → ", rest)
        if (at := min([i for i in (rest.find("{"), rest.find("[")) if i >= 0], default=-1)) >= 0 and nick not in ("Claude", "инструмент"):
            try:
                rest = "\n".join(filter(None, [rest[:at].rstrip(" :"), *told(json.loads(rest[at:]))]))
            except ValueError:
                pass
        if bad and not late:  # something did not work, and she goes on without it
            return self.line("предупреждение", YELLOW, f"{nick}: {rest}" if nick else rest, YELLOW, mark="┃", always=True)
        self.line(nick or "·", colour, rest, 71 if good and not bad else GREY)

    # the lines at the bottom

    def frame(self, again=False):
        """Keeps the bottom lines out of the scrolling, also after the window has changed its size. The cursor always waits where the log goes on. again: the terminal may be another one, or it has forgotten (it does that whenever its size changes)."""
        if self.closed or self.source is None:
            return
        size = shutil.get_terminal_size((100, 30))
        if size == self.size and not again:
            return
        self.size, before = size, self.size
        self.view, self.missed = None, []
        if size.lines < FOOT + 6:  # too low for it
            return self.write("\x1b7\x1b[r\x1b8\x1b[J")
        if before:  # where the old bottom lines are now nobody knows: everything is wiped line by line, for wiping at once would push it into the scrollback
            self.write("\x1b[?25l\x1b[?2004h\x1b[0m\x1b[r" + "".join(f"\x1b[{i + 1};1H\x1b[2K" for i in range(size.lines)) + f"\x1b[1;{size.lines - FOOT}r\x1b[H")
        else:
            self.write("\x1b[?25l\x1b7\x1b[r\x1b8\x1b[J" + "\n" * FOOT + f"\x1b[{FOOT}A\x1b7\x1b[1;{size.lines - FOOT}r\x1b8")
        if self.pane and self.height():
            self.view = self.everything()
            self.foot()
        elif before:
            self.tail()
        else:
            self.foot()

    def foot(self):
        """Paints the bottom lines."""
        with self.lock:
            if self.closed or not self.size or self.size.lines < FOOT + 6:
                return
            n, rows = self.size.columns, self.size.lines
            if self.pane:
                self.paper()
            self.write(f"\x1b7\x1b[{rows - 2};1H{self.state(n) if self.view is None or self.pane else self.reading(n)}\x1b[{rows - 1};1H{self.entry(n)}\x1b[{rows};1H{self.keys(n)}\x1b[0m\x1b8")

    def reading(self, room):
        """Instead of her state, while somebody reads the history."""
        text = f" ▲ История: ниже ещё {count(self.back, 'строка', 'строки', 'строк')}" + (f", из них {count(len(self.missed), 'новая', 'новые', 'новых')}" if self.missed else "") + " · PgDn ближе · Ctrl+End в конец"
        return f"\x1b[0m\x1b[48;5;{YELLOW}m\x1b[38;5;16m{fit(text, room)}\x1b[0m"

    def entry(self, room):
        """The line for typing. The cursor is drawn, because the real one waits where the log goes on."""
        typing, sign = self.pane.line if self.pane else self.typing, "✎ " if self.pane else "❯ "
        if not typing:
            return f"\x1b[0m\x1b[K{paint(cut(' ' + clean(self.pane.said), room - 1), YELLOW)}"
        if self.inline():
            return f"\x1b[0m\x1b[K{paint(cut(' ' + (clean(self.pane.said) or 'Печатай прямо в строке'), room - 1), YELLOW if self.pane.said else DIM)}"
        t, at = typing.text.replace("\n", "⏎"), typing.at
        room -= width(sign) + 1
        if not t:
            hint = self.pane.said if self.pane else "Напиши что-нибудь и нажми Enter" if self.said else ""
            return f"\x1b[0m\x1b[K{paint(sign, PINK, STRONG)}\x1b[7m \x1b[0m{paint(cut(hint, room - 2), DIM)}"
        return f"\x1b[0m\x1b[K{paint(sign, PINK, STRONG)}{self.cursor(t, at, room)}"

    def inline(self):
        """Whether something is being changed in its own line of the notes, and not added."""
        return bool(self.pane and getattr(self.pane, "line", None) and not getattr(self.pane, "adding", False))

    def cursor(self, t, at, room, back=""):
        """What is being typed, with the cursor in it, no wider than this. back: the colour of the ground."""
        here, after = t[at:at + 1] or " ", t[at + 1:]
        before, used = "", width(here) or 1
        most = room - min(width(after), room // 4)  # a little of what follows stays in view
        for c in reversed(t[:at]):
            if used + width(c) > most - 1:
                before = "…" + before
                used += 1
                break
            before, used = c + before, used + width(c)
        ink = lambda t: f"{back}\x1b[38;5;{WHITE}m{t}\x1b[0m" if back and t else paint(t, WHITE)
        return f"{ink(before)}\x1b[7m{here}\x1b[0m{ink(cut(after, room - used))}"

    def state(self, room):
        """Her present state on a purple ground. What does not fit is left out from the end."""
        d, back = self.now, "\x1b[0m\x1b[48;5;54m"
        part = lambda name, text, colour=WHITE: (f"{name} " if name else "") + text and ((f"\x1b[38;5;{PURPLE}m{name} " if name else "") + f"\x1b[38;5;{colour}m{text}", width(clean(f"{name} {text}" if name else text)))
        heat = lambda x: RED if x > .92 else YELLOW if x > .8 else GREEN
        parts = [part("", "♥ " + d.get("name", ""), PINK), part("", *self.doing())]
        if d.get("waiting"):
            parts.append(part("в очереди", str(d["waiting"]), YELLOW))
        if d.get("door"):
            parts.append(part("", *d["door"]))
        if d.get("world"):
            parts.append(part("мир", cut(plain(d["world"]), 26)))
        if d.get("people") is not None:
            parts.append(part("гостей", str(d["people"]), WHITE if d["people"] else GREY))
        if d.get("mood"):
            parts.append(part("", cut(plain(d["mood"]), 24), PINK))
        if d.get("energy") is not None:
            parts.append(part("силы", gauge(d["energy"], 5), YELLOW))
        if d.get("context"):
            parts.append(part("контекст", f"{d['context']:.0%}", heat(d["context"])))
        if d.get("card"):
            parts.append(part("видеопамять", f"{comma(d['card'][0])}/{d['card'][1]:.0f} ГБ", heat(d["card"][0] / d["card"][1] * .96)))
        if d.get("money") is not None:
            parts.append(part("Claude", f"${d['money']:.2f}", GREEN if d["money"] > 2 else YELLOW))
        parts.append(part("бодрствует", ago(time.time() - self.since)))
        line, used = back + " ", 1
        for i, (text, n) in enumerate(parts):
            sep = f" \x1b[38;5;{FRAME}m│ " if i else ""
            if used + n + (3 if i else 0) > room - 1:
                continue
            line, used = line + sep + text, used + n + (3 if i else 0)
        return line + " " * (room - used)

    def doing(self):
        s = self.now.get("doing")
        if self.task:
            what, since = self.task
            bed = self.now.get("bed")
            if bed and bed["still"] > QUIET:
                return f"засыпает: {what}, ум молчит {bed['still']} с", RED
            return f"{'засыпает' if bed else 'думает'}: {what}{bed['page'] if bed else ''}, {int(time.time() - since)} с" + (f", написано {count(bed['letters'], 'знак', 'знака', 'знаков')}" if bed and bed["letters"] else ""), YELLOW
        if self.now.get("bed"):
            return "засыпает", PURPLE
        return s or ("в покое", GREY)

    def keys(self, room):
        """Like the last line of Midnight Commander."""
        if self.pane:
            return f"\x1b[0m\x1b[38;5;16m\x1b[48;5;{CYAN}m{fit(' ' + self.pane.hint(), room)}\x1b[0m"
        out, used = "", 0
        for key, what in (("F2", "Показать всё" if self.only else "Только разговор"), *((("F3", self.now["key"]),) if self.now.get("key") else ()), *((("F4", his("Её записи")),) if self.notes else ()), *((("/stop", "Прервать"),) if self.now.get("doing") in (DOING["answering"], DOING["speaking"]) else ()), ("PgUp PgDn", "История"), ("↑ ↓", "Написанное раньше"), ("Ctrl+C", "Закрыть окно" if AFAR else "Спокойной ночи")):
            n = width(key) + width(what) + 4
            if used + n > room - 9:
                break
            out += f"\x1b[0m\x1b[38;5;250m {key} \x1b[38;5;16m\x1b[48;5;{CYAN}m {what} "
            used += n
        return out + " " * (room - used - 7) + f"{datetime.datetime.now():%H:%M}  "

    def watch(self):
        """Its own thread: asks for news every other second."""
        n = 0
        while not self.closed:
            try:
                if n % 2 == 0 and self.source:
                    self.now.update(self.source())
                if n % 20 == 0:
                    self.now["card"] = card()
                with self.lock:
                    self.frame()
                    self.foot()
            except Exception:  # the world may just be closing; the lines at the bottom are not worth a word
                pass
            n += 1
            time.sleep(1)

    def close(self):
        with self.lock:
            if self.closed:
                return
            self.pane = None
            if self.view is not None:
                self.tail()
            self.closed = True
            if self.size:
                self.write("\x1b7\x1b[r\x1b8\x1b[J")
            self.write("\x1b[0m\x1b[?25h\x1b[?2004l")
            if self.tty:
                keyboard(*self.tty)


class Lines(io.TextIOBase):
    """Stands in for sys.stdout or sys.stderr: collects what each thread prints until its line is complete."""

    def __init__(self, screen, real, wrong=False):
        self.screen, self.real, self.wrong, self.part = screen, real, wrong, threading.local()

    encoding = property(lambda self: "utf-8")

    def writable(self):
        return True

    def isatty(self):
        return True

    def fileno(self):
        return self.real.fileno()

    def flush(self):
        pass

    def write(self, text):
        if self.screen.closed:
            return self.real.write(text)
        *whole, rest = (getattr(self.part, "text", "") + text).split("\n")
        self.part.text = rest
        for x in whole:
            self.screen.printed(x, self.wrong)
        return len(text)


def keyboard(fd, how):
    try:
        termios.tcsetattr(fd, termios.TCSANOW, how)
    except (OSError, ValueError, termios.error):
        pass


screen = None  # while nobody has called start(), or there is no terminal: plain lines


def able(out):
    try:
        return out.isatty() and "NO_COLOR" not in os.environ and os.environ.get("TERM", "dumb") != "dumb"
    except (AttributeError, ValueError):
        return False


def start():
    """From now on everything that is printed is shown in columns. Returns whether there is a terminal for it."""
    global screen
    if screen is None and able(sys.stdout):
        screen = Screen(sys.stdout)
        sys.stdout, errors = Lines(screen, sys.stdout), sys.stderr
        if able(errors):
            sys.stderr = Lines(screen, errors, True)
        atexit.register(screen.close)
    return screen is not None


def remember():
    """For caretaker.py, before it starts the program below it."""
    try:
        screen.tty = sys.stdin.fileno(), termios.tcgetattr(sys.stdin.fileno())
    except (OSError, ValueError, AttributeError, termios.error):
        pass


def restore():
    """For caretaker.py, after the program below it has ended, however that happened."""
    if screen:
        if screen.tty:
            keyboard(*screen.tty)
        screen.write("\x1b7\x1b[r\x1b8\x1b[0m\x1b[?25h\x1b[?2004l")


def able_to_type():
    """Whether somebody can type here at all."""
    try:
        return bool(screen) and os.isatty(sys.stdin.fileno()) and os.tcgetpgrp(sys.stdin.fileno()) == os.getpgrp()
    except (OSError, ValueError, AttributeError):
        return False


def door(outside, ready):
    """For the lines at the bottom: whether she is in the world, or in which one she could be."""
    return {"door": None if outside else (f"F3: войти в «{cut(plain(ready), 20)}»", GREEN) if ready else ("в консоли, Resonite не готов", GREY), "key": "Выйти из мира" if outside else "Войти в мир" if ready else ""}


def news(**now):
    """Something for the lines at the bottom that should not wait."""
    if screen:
        screen.now.update(now)
        screen.foot()


def refresh():
    if screen:
        screen.foot()


def lend(command):
    return bool(screen) and screen.lend(command)


def live(source, said=None, door=None, notes=None, **first):
    """The lines at the bottom. source: called every other second, returns what is new in them. said(words): somebody has typed something; door(): F3 was pressed; notes(): what F4 opens, a papers.Desk."""
    if screen:
        screen.now.update(first)
        screen.said, screen.door, screen.notes = said, door, notes
        screen.source = source
        try:
            screen.only = (HERE / ".console").read_text().strip() == "talk"
        except OSError:
            pass
        threading.Thread(target=screen.listen, daemon=True).start()
        threading.Thread(target=screen.watch, daemon=True).start()


# --- what happens. Without a terminal each of these prints what was printed before there was this file, or nothing

def add(what):
    if screen:
        screen.sums[what] = screen.sums.get(what, 0) + 1


def heard(said, name, text, aloud, quiet=False, friend=None, picture=False):
    """Somebody has said something to her. said: the whole line as her mind gets it."""
    if not screen:
        return print(said, "(молча)", flush=True) if quiet else print(said, flush=True)
    add("messages")
    notes = [*([f"зовут {friend}"] if friend and friend != name else []), "голосом" if aloud else "", "со снимком" if picture else "", "без ответа" if quiet else ""]
    notes = ", ".join(filter(None, notes))
    if not quiet:
        screen.exchange(True)
    screen.line(name, hue(name), text or "(тишина)", WHITE, talk=True, style=lambda t: paint(t, WHITE))
    if notes:
        screen.line("", DIM, f"└ {notes}", DIM)


def spoke(name, text, answer=True):
    """She has said something. answer: from her mind, and not one of the fixed phrases."""
    if not screen:
        return print(f"{name.lower()}:", text, flush=True) if answer else None
    with screen.lock:
        add("answers" if answer else "phrases")
        screen.line(name, PINK, text or "(промолчала)", talk=True, style=lambda t: paint(t, 219 if answer else 182))
        if answer:
            screen.exchange(False)


def pressed(now, who, name, action):
    if not screen:
        return print(f"[{now:%H:%M:%S}, {who}] {action}", flush=True)
    add(action)
    screen.line(name, hue(name), ACTIONS.get(action, action), CYAN, mark="┤")


def crossed(name, inside):
    """Somebody has come into the world, or left it."""
    if screen:
        add("came" if inside else "left")
        screen.line("─▶" if inside else "◀─", GREEN if inside else ORANGE, f"«{name}» " + ("теперь в мире" if inside else "больше не в мире"), GREY)


def thinking(kind):
    if screen:
        screen.task = KINDS.get(kind, kind), time.time()


def thought(kind, seconds, first, trace, error, limit=None):
    """Her mind has finished something: how long it took, and how full its memory was."""
    if not screen:
        return
    screen.task = None
    come, out = trace.get("tokens_in"), trace.get("tokens_out")
    if come and limit:
        screen.now["context"] = (come + (out or 0)) / limit
    parts = [f"{comma(seconds)} с", f"первое слово через {comma(first)} с" if first and kind == "said" else "", f"прочитано {come:,}".replace(",", " ") + f", написано {out or 0} токенов" if come else "",
             f"контекст {(come + (out or 0)) / limit:.0%}" if come and limit else "", "время на раздумья вышло" if trace.get("out_of_time") else "обдумала дважды" if trace.get("asked_again") else ""]
    text = " · ".join(filter(None, parts))
    if error:
        if kind == "said":
            screen.exchange(False)
        return screen.line("ум", PURPLE, f"{KINDS.get(kind, kind)}: " + ("прервана на полуслове" if error == "interrupted" else f"⚠ {error}") + f" · {text}", DIM if error == "interrupted" else YELLOW)
    if kind == "said":  # stands above her answer, which is printed next
        screen.line("инфо", PURPLE, text, DIM)
    else:
        screen.line("ум", PURPLE, f"{KINDS.get(kind, kind)} · {text}", DIM)


# --- the panels

def plain(text):
    """For the lines and frames that must fit exactly: only characters whose width every terminal agrees on, without the marks of Resonite."""
    return " ".join("".join(c for c in re.sub(r"</?[a-z][^<>]*>", "", clean(text), flags=re.I) if c in "ёЁ" or unicodedata.category(c)[0] in "LNPZ" and unicodedata.east_asian_width(c) not in "WF" or c in "+=<>|~$^`°│").split())


def rule(title, room, left="─", right="─", fill="─", colour=FRAME):
    title = f"{'╡' if fill == '═' else '┤'} {title} {'╞' if fill == '═' else '├'}" if title else ""
    return paint(left + fill * 2, colour) + paint(title, PURPLE, STRONG) + paint(fill * max(0, room - 4 - width(title)) + right, colour)


class Panel:
    """A frame, drawn from top to bottom while its lines become known."""

    def __init__(self, title=""):
        self.room = min(WIDEST, screen.room() - 2)
        self.put(rule(title, self.room, "╔", "╗", "═"))

    def put(self, line):
        screen.raw([" " + line])

    def text(self, text, colour=250, show=None, also=""):
        """show: the same text with colours of its own."""
        text = cut(text, self.room - 4)
        self.put(paint("║ ", FRAME) + (show if show is not None else paint(text, colour, also)) + " " * (self.room - 4 - width(text)) + paint(" ║", FRAME))

    def part(self, title):
        self.put(rule(title, self.room, "╟", "╢"))

    def check(self, good, name, text):
        """good: True, False, or None for something that is switched off."""
        sign, colour = ("✓", GREEN) if good else ("○", GREY) if good is None else ("✗", RED)
        name, rows = fit(name, 14), wrap(plain(text), self.room - 23)
        for i, r in enumerate(rows):
            a, b = (f" {sign} ", name) if not i else ("   ", " " * 14)
            self.text(f"{a}{b}  {r}", show=paint(a, colour, STRONG) + paint(b, WHITE) + "  " + paint(r, 250 if good else GREY if good is None else YELLOW))

    def end(self):
        self.put(paint("╚" + "═" * (self.room - 2) + "╝", FRAME))


def big(name):
    """A name in letters three lines high, or None if one of them is missing."""
    if not name or any(c not in LETTERS for c in name.upper()):
        return None
    return [" ".join(LETTERS[c][i * len(LETTERS[c]) // 3:(i + 1) * len(LETTERS[c]) // 3] for c in name.upper()).replace("~", "˘") for i in range(3)]


def hello(now=None):
    h = (now or datetime.datetime.now()).hour
    return "Доброй ночи" if h < 5 else "Доброе утро" if h < 12 else "Добрый день" if h < 18 else "Добрый вечер"


def card():
    """(used, all) gigabytes of the graphics card, or None."""
    try:
        a, b = map(float, subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=5).stdout.splitlines()[0].split(","))
        return a / 1024, b / 1024
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return None


def ollama(cfg):
    """(whether it answers and has the model, words about it)."""
    try:
        host = cfg["host"]
        get = lambda what: json.load(urllib.request.urlopen(host + what, timeout=3))
        version, have = get("/api/version")["version"], [m["name"] for m in get("/api/tags")["models"]]
        if not any(n == cfg["model"] or n == cfg["model"] + ":latest" for n in have):
            return False, f"Ollama {version} отвечает, но модели {cfg['model']} в ней нет"
        return True, f"{cfg.get('called') or cfg['model']} · Ollama {version}"
    except (OSError, ValueError, KeyError, TypeError):
        return False, "Ollama не отвечает, домашний ум не заработает. Попробуй: sudo systemctl start ollama"


def memories(home):
    """Only how much there is. Nothing of it is shown."""
    n = lambda pattern: sum(1 for _ in home.glob(pattern))
    try:
        pages = len(re.findall(r"^### ", (home / "diary.md").read_text(), re.M))
    except (OSError, ValueError):
        pages = 0
    return " · ".join((count(pages, "запись", "записи", "записей") + " в дневнике", count(n("profiles/*.json"), "знакомый", "знакомых", "знакомых"), count(n("album/*.jpg"), "снимок", "снимка", "снимков") + " в альбоме"))


def welcome(me, cfg, ask):
    """me: the character. cfg: the settings. ask(tool): an answer of the mod, or None. Without a terminal only a warning, if Ollama is silent."""
    mind = cfg.get("mind") == "ollama"
    if not screen:
        good, words = ollama(cfg.get("ollama") or {}) if mind else (True, "")
        return None if good else print("Внимание:", words, flush=True)
    now, p = datetime.datetime.now(), None
    screen.day = now.date()
    screen.raw([""])
    p = Panel("Resonite · персонаж-ИИ")
    name, mouse = big(me.name) or [" ".join(me.name.upper()), "", ""], MOUSE if "мыш" in me.kinds[0].lower() else ("",) * 5
    side = ["", *name, f"{me.kinds[0]} · {now:%H:%M}, {DAYS[now.weekday()]}, {now.day} {MONTHS[now.month - 1]}"]
    for i, (a, b) in enumerate(zip(mouse, side)):
        a, gap = (a, "   ") if a else ("", " ")
        b = cut(plain(b) if i == 4 else b, p.room - 6 - width(a + gap))
        p.text(f" {a}{gap}{b}", show=f" {paint(a, PURPLE).replace('♥', paint('♥', PINK) + f'{chr(27)}[38;5;{PURPLE}m')}{gap}" + paint(b, PINK if i < 4 else GREY, STRONG if i < 4 else ""))
    p.text("")
    p.text(f" {hello(now)}, {plain(cfg.get('host_name', ''))}! Рада тебя видеть." if not me.he else f" {hello(now)}, {plain(cfg.get('host_name', ''))}! Рад тебя видеть.", WHITE, also=STRONG)
    p.part("Проверка")
    session = ask("session_info")
    place = (session or {}).get("focusedWorld")
    crowd = len((ask("users", world=place) or {}).get("users") or ()) if place else 0
    p.check(bool(session), "Resonite", f"открыт мир «{plain(place)}», в нём {count(crowd, 'человек', 'человека', 'человек')}" if place else "открыт, но мира пока нет" if session else "не отвечает. Пока поговорим здесь, в консоли")
    if mind:
        p.check(*(lambda r: (r[0], "Ум", r[1]))(ollama(cfg.get("ollama") or {})))
    else:
        p.check(True, "Ум", (cfg.get("claude") or {}).get("model", ""))
    if c := card():
        free = c[1] - c[0]
        p.check(free > 1, "Видеокарта", f"занято {comma(c[0])} из {comma(c[1])} ГБ, свободно {comma(free)} ГБ")
    else:
        p.check(False, "Видеокарта", "nvidia-smi не отвечает")
    for key, title, file, words in (("voice", "Голос", "voice/.venv/bin/python", "включится, когда соберутся мысли"), ("hearing", "Слух", "hearing/.venv/bin/python", "только по кнопке «Говорить»"), ("plate", "Пьедестал", "voice/.venv/bin/python", "для картинок и звуков")):
        p.check(None if not cfg.get(key) else (HERE / file).exists(), title, "выключено в config.json" if not cfg.get(key) else words if (HERE / file).exists() else f"не установлено: нет {file}")
    if cfg.get("claude_builds"):
        try:
            d = json.loads((HERE / "claude_spent.json").read_text())
            today = d.get("day_usd", 0) if d.get("day") == f"{now.date()}" else 0
            p.check(d.get("balance_usd", 0) > 0, "Claude строит", f"на счёте примерно ${d.get('balance_usd', 0):.2f}, сегодня потрачено ${today:.2f} из ${cfg.get('claude_daily_usd', 0):.2f}")
        except (OSError, ValueError, TypeError, AttributeError):
            p.check(None, "Claude строит", "трат ещё не записано")
    else:
        p.check(None, "Claude строит", "выключено в config.json")
    p.check(True, "Память", memories(me.home))
    p.part("Подсказки")
    for a, b in (*((("Ctrl+C", "закрыть это окно, сон не начнётся"), ("/спать", "спокойной ночи: сначала дневник, потом сон")) if AFAR else (("Ctrl+C", "спокойной ночи: сначала запишет дневник, потом уснёт"),)), ("В мире", "то же делает кнопка «Спокойной ночи»"), ("/shutdown", "выключить совсем, как ./stop.sh; разбудить: ./start.sh"), ("F3", "войти в мир Resonite или вернуться в консоль"), ("Enter", "написать отсюда: просто печатай внизу"), ("/stop", his("прервать её ответ")), ("/команды", "все команды; они же в чате, голосом («команда усни») и в F4"), ("/настройки", "числа и режимы: список; /настройка болтовня 15"), ("/dark", "разрешить или запретить мрачные истории в этом мире"), ("/враг", "поставить врага в игру: /враг гоблин 2; без имени покажет всех"), ("/имя", his("дать ей новое имя") + ": /имя Облачко; она переспросит"), ("/лапа", his("какой лапой она машет") + ": /лапа левая, правая, обе"), ("/переводчик", "переводить гостям: /переводчик русский эстонский; /переводчик выкл"), ("/умение", his("что она умеет") + ": список; /умение дневник выкл"), ("/смайлы", his("её любимые смайлы") + ": список; /смайлы + ʕ•ᴥ•ʔ уютно; /смайлы - :D"), ("/шрифт", his("буквы её ответов") + ": список, а с номером и размером сменит, /шрифт 2 60"), ("/голо", "графики и доски: голограммы или белая бумага"), *([("/тело", "его Resonite на этом компьютере: /тело вкл, выкл, заново, обнови, респавн"), ("/перезагрузка", "весь компьютер, на котором он живёт"), ("/автозапуск", "просыпаться вместе с компьютером: /автозапуск вкл, выкл")] if cfg.get("body") == "user" else []), ("/служба", "жить в фоне, без окна: /служба установить, убрать, остановить, перезапустить"), ("/метрики", "нагрузка, память, температуры этого компьютера"), *([("/он, /она", "кем быть персонажу: меняются голос, слова и характер")] if me.either else []), ("F4", his("её записи") + ": читать и править, без всякого JSON"), ("Журнал", f"подробности: characters/{me.id}/logs")):
        p.text(f"    {fit(a, 14)} {b}", show="    " + paint(fit(a, 14), CYAN) + " " + paint(b, 250))
    p.end()
    screen.raw([""])


def goodbye(me):
    """What the time awake was made of."""
    if not screen:
        return
    screen.close()
    screen.closed, screen.size, screen.source = False, None, None  # the bottom lines are gone, the colours stay
    s, p = screen.sums, Panel("Спокойной ночи")
    p.text(f" {me.name} спит. Время бодрствования: {ago(time.time() - screen.since)}", PINK, also=STRONG)
    p.text(" " + " · ".join((count(s.get("messages", 0), "сообщение", "сообщения", "сообщений"), count(s.get("answers", 0), "ответ", "ответа", "ответов"), count(s.get("boop", 0), "буп", "бупа", "бупов"), count(s.get("came", 0), "гость пришёл", "гостя пришли", "гостей пришло"))))
    p.end()
