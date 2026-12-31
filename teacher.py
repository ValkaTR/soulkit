"""Soul as a teacher. The lessons are in lessons/<subject>/*.txt, both languages side by side, to be edited by hand: see lessons/README.md.

The program picks the topic, makes up the numbers of every task, understands the answer, judges it, writes hints and solutions and remembers how far somebody has come. She explains in her own words, answers questions and cheers up. She is never told the right answer, so she can neither give it away nor judge wrongly.
A way through: a check of the level (its tasks halve the list of topics each time), then for each topic an explanation, tasks until two are right at once or three in all, and the topic comes back after 1, 3, 7, 21 and 60 days.
How far everybody is: school.json in her folder, {key: {subject: {"now": topic, "topics": {id: {"right", "wrong", "step", "again"}}}}}."""
import datetime, functools, json, math, os, pathlib, random, re, time

import amounts, character, exam, formula, master

HERE = pathlib.Path(__file__).resolve().parent / "lessons"
KEEP, ENOUGH, CLEAN, NEAR, REVIEWS = 30 * 60, 3, 2, .02, 3  # seconds without a word until a lesson is over; right answers for a topic, or so many at the first try in a row; how exact an answer must be; topics repeated before a lesson goes on
DAYS = 1, 3, 7, 21, 60
SUBJECTS = {"maths": re.compile(r"математи|\bматан\w*|алгебр|тригонометр|электротехник|\bmath|algebra|trigonometr|electrical engineering", re.I)}
CALLED = "(?:" + "|".join(map(re.escape, character.called())) + ")"
LEARN = re.compile(r"(?<!не )(?:\b(?:на|об|по)учи(?:ть|шь|те)?\b|\bучи меня|позаним|займ[её]мся|подтян)|(?<!не )\b(?:хочу|хотел\w*|давай\w*|можно|нуж[ен]\w*|начн\w*|начать|начинай|проведи|устрой|продолж\w*|хватит отдыхать)\b.{0,40}(?:\bурок|\bуроки\b|\bучить|заня(?:ти|ть)|заним|\bкурс\b|репетитор)|^\W*(?:NAME\W+)?урок\b|\bteach\b|\b(?:want|like|let'?s|let us|start|begin|give me|have|continue|resume|need)\b.{0,40}(?:\blesson|\blearn|\bstudy|\bcourse|\bclass\b|tutor)|^\W*(?:NAME\W+)?lesson\b".replace("NAME", CALLED), re.I)
EXPLAIN = re.compile(r"объясн|расскажи (?:мне )?(?:про|о)\b|что такое|как (?:считать|найти|посчитать|решать|решить)|\bexplain|what is|what are|how (?:do|to|can)", re.I)
AGAIN = re.compile(r"продолж|вернёмся|вернемся|\bcontinue|\bresume|carry on|go on with", re.I)
SCRATCH = re.compile(r"с нуля|с начала|сначала|с самого начала|from scratch|from the (?:beginning|start)", re.I)
CHECK = re.compile(r"(?:провер\w*|определи|узнай|оцени|\bcheck|\btest|\bfind out).{0,30}(?:уров\w*|знани\w*|\blevel|what i know)", re.I)
PROGRESS = re.compile(r"прогресс|мои успехи|как мои дела|чему я (?:уже )?научил|сколько тем|\bprogress|how (?:far|well) am i|how am i doing", re.I)
TOPICS = re.compile(r"(?:список|какие|покажи|перечисли|другую|выбрать|\blist|\bwhat|\bwhich|\bshow|\bother|\bchoose).{0,25}(?:\bтем|\btopic)", re.I)
STOP = re.compile(r"хватит|стоп|законч|заканчив|прекрат|прекращ|\bпауз|перерыв|потом продолж|устал|надоел|перестан|в другой раз|\bstop|enough|finish|\bquit|\bpause|\bbye\b|that'?s all|\btired|next time|take a break", re.I)
LOST = re.compile(r"не ?понят|не поня(?:л|ла|тно)|не понимаю|непонятно|запутал|сложно|ещ[её] раз|проще|по-другому|иначе|don'?t understand|didn'?t (?:get|understand)|confus|once more|simpler|another way|too hard|\bagain\b", re.I)
HINT = re.compile(r"подсказ|подскаж|намекн|\bhint|\bclue", re.I)
GIVE_UP = re.compile(r"не знаю|не помню|не могу|сда(?:юсь|мся)|без понятия|(?:покажи|скажи|напиши|дай).{0,15}(?:решени|ответ)|как (?:это )?решать|don'?t know|no idea|give up|can'?t (?:do|solve)|(?:show|tell).{0,15}(?:solution|answer)", re.I)
SKIP = re.compile(r"пропусти|следующ\w+ тем|друг\w+ тем|дальше по темам|\bskip|next topic|another topic", re.I)
OTHER = re.compile(r"друг\w+ задач|ещ[её] задач|нов\w+ задач|another (?:task|problem|one)|new (?:task|problem)|one more", re.I)
GO = re.compile(r"дальше|понятно|понял|поняла|ясно|\bда\b|давай|готов|поехали|\bок(?:ей)?\b|\bугу\b|\bага\b|задач|продолж|следующ|хорошо|начн|начинай|вперёд|вперед|\bnext\b|\byes\b|\byeah|\byep|\bok(?:ay)?\b|got it|\bready|\bsure|\btask|\bgo\b|understood|i see|continue|let'?s", re.I)
REPEAT = re.compile(r"повтори|какая (?:была )?задач|напомни|\brepeat|what was the (?:task|problem|question)|remind", re.I)
ASKS = re.compile(r"\b(?:почему|зачем|что|как|чем|откуда|куда|где|какой|какая|какие|сколько|можно|why|what|how|where|which|when|who|can|could)\b", re.I)
MEANT = re.compile(r"ответ|получ|выш(?:ло|ел)|равн|будет|итого|\banswer|\bget\b|\bgot\b|equals|=", re.I)
FILLER = set("ну а и или так это этот там наверное наверно кажется думаю может быть по-моему примерно около где-то ровно будет значит ответ мой получается получилось вышло равно равен равна икс игрек x y х у корни корень и ток напряжение мощность сопротивление угол i think it is it's its the answer my about roughly maybe and or so that's that equals is are roots root".split()) | {*character.called()}
TOKEN = re.compile(r"<([^<>\s][^<>]*)>|\[([A-Za-z0-9/%]+)\]")
TEACHER = "Идёт урок, и учишь ты: "
UNKNOWN = "Верного ответа ты не знаешь, программа его скрывает. Не решай задачу сама, не называй никаких чисел в ответ и своих задач не придумывай. "
SPEAK = "Говори просто и коротко, как хороший друг за чаем, без списков и без LaTeX: формулы называй словами. "


# --- the lessons

LINE = re.compile(r"(words|idea|life|formula|note|curve|arrows|such|let|ask|show|answer|roots|near|trap|hint|solve)(?: (ru|en))?:\s*(.*)")


def fields(file):
    """The lines of a file as (key, language or None, text); any other line goes on with the last one."""
    out = []
    for line in file.read_text().splitlines():
        if not line.strip() or line.startswith("//"):
            continue
        if m := re.match(r"(##?|\?)\s*(.*)", line):
            out.append([m[1], None, m[2]])
        elif m := LINE.match(line.strip()):
            out.append([m[1], m[2], m[3]])
        elif out:
            out[-1][2] += " " + line.strip()
        else:
            raise ValueError(f"{file.name}: {line[:60]}")
    return out


@functools.lru_cache(4)
def _read(subject, stamp):
    topics, block, topic, task = [], None, None, None
    for file in sorted((HERE / subject).glob("*.txt")):
        for key, lang, text in fields(file):
            if key == "#":
                block = dict(zip(("ru", "en"), map(str.strip, text.split("|"))))
            elif key == "##":
                name, *names = map(str.strip, text.split("|"))
                topic, task = {"id": name, "name": dict(zip(("ru", "en"), names)), "block": block, "tasks": [], "board": []}, None
                topics.append(topic)
            elif key == "?":
                task = {"with": text, "solve": [], "trap": []}
                topic["tasks"].append(task)
            elif key in ("solve", "trap"):
                task[key].append(text)
            elif key in ("formula", "curve", "arrows", "note"):
                topic["board"].append((key, lang, text))
            elif lang:
                (task or topic).setdefault(key, {})[lang] = text
            else:
                (task or topic)[key] = text
    return topics


def lessons(subject):
    """All topics, in the order in which they are taught; read anew when a file changes. [] if they cannot be read."""
    try:
        return _read(subject, tuple(f.stat().st_mtime for f in sorted((HERE / subject).glob("*.txt"))))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        print("уроки не читаются:", repr(e)[:300], flush=True)
        return []


def shown(v, lang, exact=4):
    """A number for reading: four figures that count."""
    if abs(v) < 1e-12:
        return "0"
    v = round(v, exact - 1 - math.floor(math.log10(abs(v)))) if abs(v) < 10 ** exact else round(v)
    s = f"{v:.10f}".rstrip("0").rstrip(".") if v % 1 else str(int(v))
    return s.replace("-", "−").replace(".", "," if lang == "ru" else ".")


def filled(text, values, lang, tex=False):
    """Puts numbers and units in: <U>, <U/R>, <+b> with its sign, <b*> before a letter, <(b)> in brackets if below zero, <≈U/R> with = or ≈ before it; [mA]."""
    def put(m):
        if m[2]:
            if m[2] not in amounts.UNITS:
                return m[0]
            u = amounts.written(m[2], lang)
            return (r"^\circ" if u == "°" else rf"\ \text{{{u}}}") if tex else u
        e, sign, before, bracket, about = m[1], False, False, False, False
        if e[0] == "≈":
            e, about = e[1:], True
        if e[0] == "+":
            e, sign = e[1:], True
        if e[-1] == "*":
            e, before = e[:-1], True
        elif e[0] == "(" and e[-1] == ")":
            bracket = True
        v = amounts.reckon(e, **values)
        s = shown(v, lang, 6 if e.strip("()") in values else 4)
        s = "" if before and s == "1" else "−" if before and s == "−1" else s
        if sign:
            s = (" − " + s[1:] if s.startswith("−") else " + " + s)
        if bracket and v < 0:
            s = f"({s})"
        if about:
            s = ("= " if abs(amounts.reckon(s.replace(",", ".").replace("−", "-")) - v) <= 1e-9 * max(1, abs(v)) else r"\approx " if tex else "≈ ") + s
        return s.replace(",", "{,}").replace("−", "-") if tex else s
    return TOKEN.sub(put, text)


def pick(rule, dice):
    """5..24 / 5..25/5 / 10 22 47 / 3"""
    if m := re.fullmatch(r"(-?[\d.]+)\.\.(-?[\d.]+)(?:/([\d.]+))?", rule):
        a, b, step = float(m[1]), float(m[2]), float(m[3] or 1)
        return round(a + step * dice.randint(0, round((b - a) / step)), 9)
    return float(dice.choice(rule.split()))


def make(task, lang, dice):
    """One task with its numbers."""
    for _ in range(500):
        values = {}
        for part in filter(None, map(str.strip, task["with"].split(";"))):
            name, rule = map(str.strip, part.split("=", 1))
            values[name] = pick(rule, dice)
        for part in filter(None, map(str.strip, task.get("let", "").split(";"))):
            name, rule = map(str.strip, part.split("=", 1))
            values[name] = amounts.reckon(rule, **values)
        if not task.get("such") or amounts.reckon(task["such"], **values):
            break
    else:
        raise ValueError(f"no numbers for {task['with']}")
    kind = "roots" if "roots" in task else "answer"
    text, unit = re.match(r"(.*?)(?:\s*\[([^\]]+)\])?$", task[kind]).groups()
    put = lambda t, tex=False: filled(t, values, lang, tex)
    out = {"kind": kind, "right": [amounts.reckon(e, **values) for e in text.split(";")], "unit": unit, "near": float(task.get("near", NEAR)), "ask": put(task["ask"][lang]), "show": put(task["show"], True) if "show" in task else "", "hint": put(task["hint"][lang]), "solve": [put(x, True) for x in task["solve"]], "trap": []}
    for t in task["trap"]:
        e, ru, en = map(str.strip, t.split("|"))
        try:
            out["trap"].append((amounts.reckon(e, **values), put({"ru": ru, "en": en}[lang])))
        except amounts.Wrong:
            pass  # this mistake leads to no number here
    return out


def answer(task, lang):
    u = f" {amounts.written(task['unit'], lang)}".replace(" °", "°") if task["unit"] else ""
    names = ("x = ", "y = ") if task["kind"] == "answer" and len(task["right"]) == 2 else ("", "")
    return (", " if names[0] else " и ").join(n + shown(v, lang) + u for n, v in zip(names if len(task["right"]) == 2 else ("",), task["right"]))


# --- judging

def close(a, b, near):
    return abs(a - b) <= max(near * abs(b), 1e-9 if b else .005)


def given(text, task=None):
    """The amounts, if somebody seems to answer with them; [] if they ask or tell something."""
    read, found = amounts.find(text)
    if not found:
        return []
    rest = "".join(read[a:b] for a, b in zip([0, *(x.end for x in found)], [*(x.start for x in found), len(read)]))
    words = [w for w in re.findall(r"[^\W\d_]+(?:[-'][^\W\d_]+)*", rest.casefold()) if w not in FILLER]
    if ASKS.search(rest) and ("?" in text or not MEANT.search(rest)):
        return []
    return found if len(words) <= 4 or MEANT.search(rest) else []


def judged(task, found):
    """(verdict, what to say): right, wrong, part (a root is missing), unit (the number would be right in another unit)."""
    right, unit, near = task["right"], task["unit"], task["near"]
    size = lambda a: amounts.measure(a.value, a.unit or unit)
    goal = [amounts.measure(v, unit) for v in right]
    if len(right) > 1:
        said = [size(a) for a in found]
        if task["kind"] == "answer":
            named = {a.name: size(a) for a in found if a.name}
            said = [named["x"], named["y"]] if {"x", "y"} <= named.keys() else said[-len(right):]
            if len(said) == len(right):
                return ("right", "") if all(close(a, b, near) for a, b in zip(said, goal)) else ("wrong", "Похоже, x и y поменялись местами." if all(close(a, b, near) for a, b in zip(said[::-1], goal)) else "")
        hit = [any(close(a, b, near) for a in said) for b in goal]
        if all(hit) and all(any(close(a, b, near) for b in goal) for a in said):
            return "right", ""
        if any(hit) and all(any(close(a, b, near) for b in goal) for a in said):
            return "part", "Это верно, но это ещё не весь ответ: чисел должно быть два."
        return "wrong", ""
    goal, fits = goal[0], [a for a in found if not a.unit or not unit or amounts.UNITS[a.unit][0] == amounts.UNITS[unit][0]]
    if not fits:
        a = found[-1]
        if close(a.value, right[0], near):
            return "unit", "Число верное, а единица другая. Проверь, что мы ищем."
        return "wrong", "Проверь единицу: здесь ищут другую величину."
    a = fits[-1]
    if not unit and a.unit == "%":
        a = amounts.Amount(a.value / 100, None, a.start, a.end)
    if close(size(a) if unit else a.value, goal, near):
        return "right", ""
    if unit and not a.unit and any(close(a.value * f, right[0], near) for f in (1000, 1e-3, 1e6, 1e-6)):
        return "unit", "Цифры похожи на правду, но нужна единица. Скажи число вместе с ней."
    mine = a.value if not unit else size(a) / amounts.UNITS[unit][1]
    for v, text in task["trap"]:
        if close(mine, v, min(near, .01)):
            return "wrong", text
    if close(-mine, right[0], near):
        return "wrong", "Число верное, а знак нет."
    if right[0] and mine and any(close(mine, right[0] * 10 ** k, near) for k in (-6, -3, -2, -1, 1, 2, 3, 6)):
        return "wrong", "Цифры верные, а порядок нет: проверь приставки и степени десяти."
    return "wrong", ""


# --- lessons going on

class Words(exam.Words):
    """Her own words in a lesson: a task or a solution of her own is dropped."""
    OWN = re.compile(r"\bподсказк\w*:|\bhint:|\bпопробуй (?:умнож|раздел|возвести|извлечь|взять)|\btry (?:multiply|divid|taking)|\bзадач\w*\s*(?:№|:|\d)|^\s*(?:реши|найди|посчитай|вычисли|попробуй (?:решить|посчитать|найти))\b|верный ответ|правильный ответ|\btask\s*(?:\d|:)|^\s*(?:solve|find|calculate|try (?:to )?(?:solve|find|calculat))\w*\b|(?:right|correct) answer", re.I)


class School:
    """The lessons going on, one for each person, and how far everybody has come."""

    def __init__(self, home=None, dice=None):
        self.now, self.tails, self.boards, self.wide, self.dice, self.file = {}, {}, {}, set(), dice or random, home and pathlib.Path(home) / "school.json"
        self.kept, self.broken, self.easel, self.stamp = {}, False, False, 0  # easel: whether boards can be seen
        self.read()

    def read(self):
        """Again when somebody has changed the file by hand, or in F4."""
        try:
            if self.file and self.file.exists() and (stamp := self.file.stat().st_mtime_ns) != self.stamp:
                self.stamp, self.broken = stamp, False
                self.kept = {k: dict(v) for k, v in json.loads(self.file.read_text()).items()}
        except (OSError, ValueError, TypeError, AttributeError) as e:
            print("school.json:", repr(e), flush=True)
            self.broken = True  # it is not overwritten

    def write(self):
        if not self.file or self.broken:
            return
        tmp = self.file.with_suffix(".tmp")
        try:
            with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
                f.write(json.dumps({k: v for k, v in self.kept.items() if k and v}, ensure_ascii=False, indent=2) + "\n")  # without an account nobody can be known again
            os.replace(tmp, self.file)
            self.stamp = self.file.stat().st_mtime_ns
        except OSError as e:
            print("school.json:", repr(e), flush=True)

    def forget(self, key):
        """«Забудь меня»."""
        if self.broken:
            raise ValueError("school.json не читается")
        for d in (self.now, self.tails, self.boards, self.kept):
            d.pop(key, None)
        self.write()

    def on(self, key, now):
        s = self.now.get(key)
        if s and now - s["at"] >= KEEP:
            s = self.now.pop(key) and None
        return bool(s)

    def solving(self, key):
        """Whether a task waits for an answer: then her calculator stays shut."""
        return self.now.get(key, {}).get("stage") == "task"

    def owed(self, key, said=""):
        """What the program writes after her own words, once."""
        if more := self.tails.pop(key, ""):
            if exam.TRUE.search(said):
                more = more.removeprefix("Верно!").lstrip()
            if key in self.now:
                self.now[key]["shown"] = True
            return "\n\n" + more
        return ""

    def words(self, key):
        return Words(key not in self.wide) if self.tails.get(key) else None

    def board(self, key):
        """What is to be written on the board now: (title, lines), or None."""
        return self.boards.pop(key, None)

    # --- what is known of somebody

    def of(self, key, subject="maths"):
        return self.kept.setdefault(key, {}).setdefault(subject, {"now": None, "topics": {}})

    def topic(self, name):
        return next((t for t in lessons("maths") if t["id"] == name), None)

    def day(self, now):
        return datetime.date.fromtimestamp(now)

    def due(self, key, now):
        marks = self.of(key)["topics"]
        return [t["id"] for t in lessons("maths") if (m := marks.get(t["id"])) and m.get("again") and m["again"] <= str(self.day(now))]

    def mark(self, key, name, now, good=True, step=None):
        """A topic is learnt, or was remembered or not."""
        m = self.of(key)["topics"].setdefault(name, {"right": 0, "wrong": 0})
        m["step"] = step if step is not None else min(m.get("step", -1) + 1, len(DAYS) - 1) if good else 0
        m["again"] = str(self.day(now) + datetime.timedelta(DAYS[m["step"]]))

    def count(self, key, name, good):
        m = self.of(key)["topics"].setdefault(name, {"right": 0, "wrong": 0})
        m["right" if good else "wrong"] += 1

    def following(self, key, name=None):
        """The first topic not yet learnt, after this one if there is any."""
        rows, marks = [t["id"] for t in lessons("maths")], self.of(key)["topics"]
        at = rows.index(name) + 1 if name in rows else 0
        return next((t for t in rows[at:] + rows[:at] if not marks.get(t, {}).get("again") and t != name), None)

    # --- what she should do

    def note(self, key, text, lang, now=None):
        """What she should do in the lesson now; "" if there is none. What the program writes itself waits in owed(), what goes on the board in board()."""
        now, text = now or time.time(), text or ""
        self.tails.pop(key, None), self.boards.pop(key, None), self.wide.discard(key)  # wide: she explains, and may take more than one paragraph
        self.read()
        told = self.turn(key, text, lang, now)
        if told and key in self.kept:
            self.write()
        return told

    def named(self, text):
        """The topic somebody speaks of, by the longest of its words."""
        found = [(len(m[0]), -i, t) for i, t in enumerate(lessons("maths")) for m in [re.search(t["words"], text, re.I)] if m]
        return max(found, key=lambda x: x[:2])[2] if found else None

    def turn(self, key, text, lang, now):
        s = self.now[key] if self.on(key, now) else None
        about, wants = SUBJECTS["maths"].search(text), LEARN.search(text)
        topic = self.named(text) if wants or EXPLAIN.search(text) else None
        if not lessons("maths") or not s and not (about or wants or topic):
            return ""
        if s or about or wants:
            if PROGRESS.search(text):
                return self.progress(key, lang, now)
            if TOPICS.search(text) and (s or about):
                return self.listed(key, lang)
        if CHECK.search(text) and (s or about):
            return self.check(key, lang, now)
        if s and SCRATCH.search(text) and (wants or about or s["mode"] == "check"):
            return self.explain(key, lessons("maths")[0]["id"], lang, now)
        if topic and wants and (not s or s["topic"] != topic["id"]):
            return self.explain(key, topic["id"], lang, now)
        if not s:
            known = self.kept.get(key, {}).get("maths", {}).get("topics")
            if not (wants and about or known and wants and AGAIN.search(text)):
                if topic:
                    return f"О теме «{topic['name'][lang]}» программа точно знает: {topic['idea'][lang]} Пример из жизни: {topic['life'][lang]} Ответь на то, что спросили, своими словами. Если к месту, предложи урок с задачами: достаточно сказать «научи меня: {topic['name'][lang]}».\n"
                return ("Ты умеешь учить математике для электротехники: от простых уравнений до трёхфазного тока, с задачами, доской и проверкой уровня. Если к месту, предложи: достаточно сказать «научи меня математике».\n" if about else "")
            if SCRATCH.search(text):
                return self.explain(key, lessons("maths")[0]["id"], lang, now)
            return self.go_on(key, lang, now) if known else self.check(key, lang, now)
        s["at"] = now
        return self.lesson(key, s, text, lang, now)

    def lesson(self, key, s, text, lang, now):
        task, found = s.get("task"), []
        if s["stage"] == "task" and s["shown"]:
            found = given(text)
        if found:
            return self.judge(key, s, found, lang, now)
        if STOP.search(text):
            return self.stop(key, lang)
        if s["stage"] == "task" and not s["shown"]:  # she was interrupted before it was written
            self.tails[key] = self.asked(task)
        elif SKIP.search(text) and s["mode"] == "lesson":
            following = self.following(key, s["topic"])
            return self.explain(key, following, lang, now) if following else self.finished(key)
        elif s["stage"] == "task":
            if HINT.search(text):
                s["hinted"] = True
                self.tails[key] = "Подсказка: " + task["hint"]
                return TEACHER + "человек просит подсказку, и программа напишет её сама после твоих слов. Скажи только одну короткую ободряющую фразу. " + UNKNOWN + "\n"
            if GIVE_UP.search(text):
                return self.wrong(key, s, "Человек не знает, как решить. ", "", lang, now, gives_up=True)
            if OTHER.search(text) and s["mode"] == "lesson":
                self.set(key, s, lang)
                return TEACHER + "человек просит другую задачу, и программа напишет её сама. Скажи одну короткую фразу. " + UNKNOWN + "\n"
            if REPEAT.search(text):
                self.tails[key] = self.asked(task)
                return TEACHER + "человек просит повторить задачу, программа напишет её сама. Скажи два-три слова. " + UNKNOWN + "\n"
            if "?" not in text and GO.search(text) and s["mode"] == "check":
                return self.wrong(key, s, "", "", lang, now)
            if "?" not in text and GO.search(text) and not LOST.search(text):
                self.tails[key] = "Сначала эта. " + self.asked(task) + " Можно попросить подсказку, решение или другую задачу."
                return TEACHER + "человек хочет дальше, но задача ещё не решена, и программа напишет её ещё раз. Скажи два-три слова. " + UNKNOWN + "\n"
            if LOST.search(text) and "?" not in text and s["mode"] == "lesson":
                self.tails[key] = "Подсказка: " + task["hint"]
                s["hinted"] = True
        elif LOST.search(text):
            return self.told(key, s, lang, "Человек не понял прошлое объяснение. Объясни заново, другими словами и ещё проще, начни с примера из жизни. ")
        elif s["stage"] == "done" and GO.search(text) and not re.search(r"\?", text):
            following = s.get("next") or self.following(key, s["topic"])
            return self.explain(key, following, lang, now) if following else self.finished(key)
        elif GO.search(text) and "?" not in text:
            self.set(key, s, lang)
            return TEACHER + "сейчас программа сама даст задачу сразу после твоих слов. Скажи одну короткую весёлую фразу. " + UNKNOWN + "\n"
        topic = self.topic(s["topic"])
        if not topic:
            return self.stop(key, lang)
        if s["stage"] == "task":
            if s["shown"] and s["mode"] == "check":
                self.tails[key] = "Это только проверка: можно ответить или сказать «не знаю»."
                return TEACHER + f"идёт проверка уровня, и человек сейчас решает задачу: «{task['ask']}». Программа не нашла в его словах ответа. Если он спросил, как решать, скажи, что сейчас важно узнать, что он уже умеет, а объяснения будут на уроке. На другое ответь коротко. " + UNKNOWN + "\n"
            self.wide.add(key)
            if s["shown"] and not s.get("reminded") and key not in self.tails:
                s["reminded"] = True
                self.tails[key] = "Задача ещё ждёт ответа. Можно попросить подсказку или решение."
            return (TEACHER + f"тема «{topic['name'][lang]}», и человек сейчас решает задачу: «{task['ask']}{' ' + formula.plain(task['show']) if task['show'] else ''}». Программа не нашла в его словах ответа. Если он спросил по теме, объясни саму мысль на других предметах или числах, но не говори, что в этой задаче на что умножить или разделить. Опора: {topic['idea'][lang]} Если он говорит о другом, просто ответь. " + SPEAK + UNKNOWN + "\n")
        return TEACHER + f"тема «{topic['name'][lang]}». Человек что-то спросил или сказал, задачи сейчас нет. Ответь на его слова, верь опоре, а не памяти. Опора: {topic['idea'][lang]} Пример: {topic['life'][lang]} " + SPEAK + "Чего не знаешь точно, не придумывай. Своих задач не давай: когда он будет готов, пусть скажет «дальше».\n"

    # --- the steps

    def lines(self, topic, lang):
        out = []
        for kind, only, text in topic["board"]:
            if only and only != lang:
                continue
            if kind == "formula":
                out.append(filled(text, {}, lang, True))
            elif kind == "note":
                out.append({"text": filled(text, {}, lang)})
            elif kind == "curve":
                f, span, across, up = (x.strip() for x in text.split("|"))
                a, b, step = re.fullmatch(r"(-?[\d.]+)\.\.(-?[\d.]+)/([\d.]+)", span).groups()
                out.append({"curve": {"f": [x.strip() for x in f.split(";")], "start": float(a), "end": float(b), "step": float(step), "across": filled(across, {}, lang), "up": filled(up, {}, lang)}})
            else:
                rows = [re.fullmatch(r"(\S+),(\S+)>(\S+),(\S+)\s+(.*)", x.strip()).groups() for x in text.split(";")]
                out.append({"arrows": [[*map(float, r[:4]), filled(r[4], {}, lang)] for r in rows]})
        return out

    def hidden(self, lines):
        """Formulas in one line, for those who see no board. They are not said aloud."""
        rows = [formula.plain(x) for x in lines if isinstance(x, str)]
        return master.hushed("\n".join(rows)).strip("\n") if rows and not self.easel else ""

    def explain(self, key, name, lang, now):
        self.now[key] = s = {"at": now, "topic": name, "stage": "told", "mode": "lesson", "right": 0, "clean": 0, "used": [], "shown": True}
        self.of(key)["now"] = name
        return self.told(key, s, lang)

    def told(self, key, s, lang, how=""):
        topic, s["stage"] = self.topic(s["topic"]), "told"
        lines = self.lines(topic, lang)
        self.boards[key] = topic["name"][lang], lines
        self.wide.add(key)
        self.tails[key] = "\n\n".join(filter(None, (self.hidden(lines), "Если понятно, скажи «дальше», и попробуем задачу. А можно спросить или сказать «не понял».")))
        return (TEACHER + how + f"объясни тему «{topic['name'][lang]}». Опора, которой верь: {topic['idea'][lang]} Пример из жизни: {topic['life'][lang]} "
                "Перескажи это своими словами в четырёх-шести коротких предложениях: одна мысль за раз, сначала пример, потом правило. " + ("Формулы сами появятся на доске рядом с тобой. " if self.easel else "Формулы программа напишет сама. ") + SPEAK + "Задач не давай и чисел сверх этих не придумывай. Что делать дальше, программа допишет сама.\n")

    def asked(self, task):
        return "Задача: " + task["ask"] + (" " + master.hushed(formula.plain(task["show"])).strip("\n") if task["show"] else "")

    def new(self, s, lang):
        """The next task of the topic; those not yet seen first."""
        rows = self.topic(s["topic"])["tasks"]
        fresh = [i for i in range(len(rows)) if i not in s["used"]]
        if not fresh:
            fresh, s["used"] = [i for i in range(len(rows)) if len(rows) == 1 or i != s["used"][-1]], []
        i = 0 if s["mode"] == "check" else fresh[0] if s["mode"] == "lesson" else self.dice.choice(fresh)
        s["used"].append(i)
        s |= {"task": make(rows[i], lang, self.dice), "stage": "task", "tries": 0, "hinted": False, "shown": False, "reminded": False}
        return s["task"]

    def set(self, key, s, lang, before=""):
        task, topic = self.new(s, lang), self.topic(s["topic"])
        self.tails[key] = before + self.asked(task)
        lines = self.lines(topic, lang) if s["mode"] == "lesson" else []
        lines = [x for x in lines if isinstance(x, str)][:3]
        self.boards[key] = topic["name"][lang] if s["mode"] == "lesson" else "Проверка", [*lines, {"text": task["ask"]}, *([task["show"]] if task["show"] else [])]

    def judge(self, key, s, found, lang, now):
        task = s["task"]
        verdict, why = judged(task, found)
        if verdict in ("part", "unit"):
            self.tails[key] = why
            return TEACHER + "человек ответил почти верно, и программа сама напишет, чего не хватает. Скажи одну короткую ободряющую фразу. " + UNKNOWN + "\n"
        if verdict == "wrong":
            return self.wrong(key, s, "Человек ответил, и программа проверила: это неверно. ", why, lang, now)
        self.count(key, s["topic"], True)
        name = self.topic(s["topic"])["name"][lang]
        if s["mode"] == "check":
            return self.halve(key, s, True, "Верно! ", lang, now)
        if s["mode"] == "review":
            self.mark(key, s["topic"], now)
            return self.repeat(key, s, "Верно! ", lang, now)
        s["right"] += 1
        s["clean"] = s["clean"] + 1 if not s["tries"] and not s["hinted"] else 0
        if s["right"] < ENOUGH and s["clean"] < CLEAN:
            self.set(key, s, lang, "Верно!\n\n")
            return TEACHER + "программа уже проверила ответ человека, и он верный. Похвали одной короткой фразой. Следующую задачу программа напишет сама. " + UNKNOWN + "\n"
        self.mark(key, s["topic"], now, step=0)
        s["stage"], following = "done", self.following(key, s["topic"])
        self.of(key)["now"] = following
        if not following:
            return self.finished(key, "Верно! ")
        self.tails[key] = f"Верно! Тема «{name}» пройдена, завтра её стоит повторить. Дальше: «{self.topic(following)['name'][lang]}». Скажи «дальше» или «хватит»."
        return TEACHER + f"человек решил задачу, и тема «{name}» пройдена! Поздравь от души одним-двумя короткими предложениями. Что дальше, программа допишет сама. Своих задач не давай.\n"

    def wrong(self, key, s, what, why, lang, now, gives_up=False):
        task = s["task"]
        s["tries"] += 1
        if s["mode"] == "check":
            return self.halve(key, s, False, f"Ответ: {answer(task, lang)}. ", lang, now)
        if s["tries"] < 2 and not gives_up:
            self.tails[key] = " ".join(filter(None, ("Пока неверно.", why, "" if why else "Подсказка: " + task["hint"], "Попробуй ещё раз.")))
            s["hinted"] = s["hinted"] or not why
            return TEACHER + what + "Подбодри одной короткой фразой, не ругай. Что не так, программа напишет сама. " + UNKNOWN + "\n"
        self.count(key, s["topic"], False)
        self.boards[key] = "Решение", [{"text": task["ask"]}, *([task["show"]] if task["show"] else []), *task["solve"]][:formula.LINES]
        solved = "\n".join(filter(None, (self.hidden(task["solve"]), f"Ответ: {answer(task, lang)}.")))
        said = TEACHER + what + "Подбодри одной-двумя короткими фразами: на ошибках учатся. Эта задача окончена, не предлагай решать её ещё раз. " + ("Решение появится на доске. " if self.easel else "") + "Решение и ответ программа напишет сама, сама их не выводи.\n"
        if s["mode"] == "review":
            self.mark(key, s["topic"], now, False)
            return self.repeat(key, s, solved + "\n\n", lang, now, said)
        s["stage"], s["clean"] = "told", 0
        self.tails[key] = solved + "\n\nПосмотри решение не спеша. Скажи «дальше», и попробуем похожую задачу, или спроси, что непонятно."
        return said

    # --- the check of the level

    def check(self, key, lang, now):
        n = len(lessons("maths"))
        self.now[key] = s = {"at": now, "stage": "task", "mode": "check", "lo": 0, "hi": n, "right": 0, "clean": 0, "used": [], "asked": 0, "most": math.ceil(math.log2(n + 1)) + 1}
        self.probe(key, s, n // 4, lang)
        return (TEACHER + f"человек хочет учиться математике для электротехники. Сначала программа узнает его уровень: будет до {s['most']} коротких задач, какие-то легче, какие-то труднее. Скажи об этом тепло в двух-трёх коротких предложениях: это не экзамен, «не знаю» тоже хороший ответ, считать можно на бумаге и калькуляторе. "
                "Если он хочет начать с самых простых вещей, пусть скажет «хочу учить математику с нуля». " + UNKNOWN + "Первую задачу программа напишет сама.\n")

    def probe(self, key, s, i, lang, before=""):
        s["index"], s["used"] = i, []
        s["topic"] = lessons("maths")[i]["id"]
        s["asked"] += 1
        self.set(key, s, lang, (before.strip() + "\n\n" if before else "") + f"{s['asked']}. ")

    def halve(self, key, s, good, before, lang, now):
        rows = lessons("maths")
        s["lo"], s["hi"] = (s["index"] + 1, s["hi"]) if good else (s["lo"], s["index"])
        if s["lo"] < s["hi"] and s["asked"] < s["most"]:
            self.probe(key, s, (s["lo"] + s["hi"]) // 2, lang, before)
            return TEACHER + f"идёт проверка уровня. Человек ответил {'верно, порадуйся' if good else 'неверно или не знает, это нормально, подбодри'} одной короткой фразой. К прошлой задаче не возвращайся и ничего в ней не объясняй. Следующую задачу программа напишет сама. " + UNKNOWN + "\n"
        for t in rows[:s["lo"]]:
            if not self.of(key)["topics"].get(t["id"], {}).get("again"):
                self.mark(key, t["id"], now, step=2)
        following = rows[s["lo"]]["id"] if s["lo"] < len(rows) else None
        if not following:
            self.now.pop(key)
            self.tails[key] = before + "Проверка окончена: все темы, которые у меня есть, ты уже знаешь!"
            return TEACHER + "человек справился с самыми трудными задачами. Восхитись одной-двумя фразами.\n"
        self.now[key] = {"at": now, "topic": following, "next": following, "stage": "done", "mode": "lesson", "right": 0, "clean": 0, "used": [], "shown": True}
        self.of(key)["now"] = following
        self.tails[key] = before + f"Проверка окончена. {'Ты уверенно знаешь первые темы: ' + str(s['lo']) + ' из ' + str(len(rows)) + '. ' if s['lo'] else ''}Начнём с темы «{self.topic(following)['name'][lang]}». Скажи «дальше», когда будет удобно."
        return TEACHER + "проверка уровня окончена. Скажи одну-две тёплые фразы: теперь понятно, откуда идти. Итог программа допишет сама.\n"

    # --- coming back

    def go_on(self, key, lang, now):
        me = self.of(key)
        name = me["now"] if self.topic(me["now"]) else self.following(key)
        if queue := self.due(key, now)[:REVIEWS]:
            self.now[key] = s = {"at": now, "topic": queue[0], "stage": "task", "mode": "review", "queue": queue, "right": 0, "clean": 0, "used": [], "shown": False}
            self.set(key, s, lang, "Повторим. ")
            return TEACHER + f"человек вернулся к урокам математики. Сначала короткое повторение, задач: {len(queue)}. Поздоровайся с этим одной-двумя короткими фразами. " + UNKNOWN + "Задачу программа напишет сама.\n"
        return self.explain(key, name, lang, now) if name else self.finished(key)

    def repeat(self, key, s, before, lang, now, said=""):
        """The next topic to be repeated, or back to the lesson."""
        s["queue"] = s["queue"][1:]
        board = self.boards.get(key)
        if s["queue"]:
            s["topic"], s["used"] = s["queue"][0], []
            self.set(key, s, lang, before + ("Следующая. " if not said else ""))
        else:
            name = self.of(key)["now"] or self.following(key)
            if not name:
                return self.finished(key, before)
            self.now[key] = {"at": now, "topic": name, "next": name, "stage": "done", "mode": "lesson", "right": 0, "clean": 0, "used": [], "shown": True}
            self.tails[key] = before + f"Повторение окончено. Теперь тема «{self.topic(name)['name'][lang]}»: скажи «дальше»."
        if said and board:
            self.boards[key] = board
        return said or TEACHER + "человек ответил верно, он помнит! Похвали одной короткой фразой. Дальше программа напишет сама. " + UNKNOWN + "\n"

    def stop(self, key, lang):
        s = self.now.pop(key)
        self.tails[key] = "Урок окончен, всё сохранено. Чтобы идти дальше, скажи: «продолжим урок»."
        return "Урок математики окончен, продолжить можно когда угодно. Скажи одно-два тёплых предложения. Как продолжить, программа допишет сама.\n"

    def finished(self, key, before=""):
        self.now.pop(key, None)
        self.tails[key] = before + "Все темы, которые есть, пройдены! Скажи «продолжим урок» через день-другой, и мы их повторим."
        return "Человек прошёл все темы математики, какие у тебя есть. Поздравь от души одним-двумя предложениями.\n"

    def progress(self, key, lang, now):
        rows, marks = lessons("maths"), self.of(key)["topics"]
        done = [t for t in rows if marks.get(t["id"], {}).get("again")]
        right, wrong = (sum(m.get(k, 0) for m in marks.values()) for k in ("right", "wrong"))
        name = self.of(key)["now"] or self.following(key)
        self.tails[key] = f"Пройдено тем: {len(done)} из {len(rows)}. Верных решений: {right}, ошибок: {wrong}." + (f" Пора повторить: {len(self.due(key, now))}." if self.due(key, now) else "") + (f" Сейчас тема «{self.topic(name)['name'][lang]}»." if self.topic(name) else "")
        return "Человек спросил, как идут его уроки математики. Скажи одну тёплую фразу, а числа программа допишет сама.\n"

    def listed(self, key, lang):
        marks, block, out = self.of(key)["topics"], None, []
        for t in lessons("maths"):
            if t["block"] != block:
                block = t["block"]
                out.append(f"{block[lang]}:")
            out.append(("✓ " if marks.get(t["id"], {}).get("again") else "· ") + t["name"][lang])
        self.tails[key] = "Список тем на панели, с галочкой те, что пройдены. Скажи, например: «научи меня: " + lessons("maths")[1]["name"][lang] + "».\n" + master.hushed("\n".join(out)).strip("\n")
        return "Человек хочет увидеть список тем уроков математики. Скажи одну короткую фразу, список программа напишет сама, темы сама не перечисляй.\n"


def note():
    """For the system prompt."""
    return "Ты умеешь учить математике для электротехники, шаг за шагом, с задачами. Урок ведёт программа: он начинается, когда человек говорит «научи меня математике». Сама уроков и задач не устраивай.\n" if lessons("maths") else ""
