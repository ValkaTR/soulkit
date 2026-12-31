"""A game for whoever wants to become a radio amateur: Soul asks questions of the real Estonian exam, one at a time.
The program picks the question, understands the answer, judges it and keeps the score; it also writes the question, the right answer, hints and the score itself, after her own words (owed), because she once made up a question of her own. Before the person has answered she does not know what is right, so she cannot give it away.
Questions: radio/exam/d_<language>.txt, class D, to be edited by hand. A line with + is the right answer, - a wrong one, ! an explanation, (2) in a headline how many the exam takes from there.
An unfinished game is kept in exams.json of her folder after every answer: {key: {"real" or "practice": {...}}}. «Пауза», «хватит» in a full exam, half an hour of silence or her sleep only interrupt it, «продолжим экзамен» goes on."""
import datetime, functools, json, os, pathlib, random, re, time

import character, locator

HERE = pathlib.Path(__file__).resolve().parent / "radio" / "exam"
KEEP, PASS, AGAIN = 30 * 60, 15, 4  # seconds without a word until the game is over; right answers needed; a missed question returns after so many others
EXAM = re.compile(r"экзамен|викторин|\bexam|\bquiz", re.I)
ABOUT = re.compile(r"радио|эфир|класс\w*\s*[dд]\b|\bham\b|\bradio", re.I)
ASK = re.compile(r"трениру|тренировк|погоня|спроси|задай|задавай|поигра|сыгра|\bигр[ау]|устрой|провед[иеё]|проверь|давай|начн|начина|подготов|\bask|practi[cs]|\bplay|\btest me|\bstart|\blet'?s|prepare|\bgive me", re.I)
REAL = re.compile(r"настоящ|полн\w+|целиком|по-настоящему|как на (?:самом )?экзамене|двадцат|\b20\b|\breal\b|\bfull\b|whole|twenty", re.I)
STOP = re.compile(r"хватит|стоп|законч|заканчив|прекрат|прекращ|конец|устал|надоел|перестан|\bпока\b(?! не)|\bstop|enough|finish|\bquit|\bbye\b|that'?s all|tired", re.I)
PASS_ON = re.compile(r"не знаю|не помню|сда(?:юсь|мся)|без понятия|скажи ответ|какой (?:же )?верный|какой правильный|don'?t know|no idea|give up|tell me the answer|don'?t remember", re.I)
HINT = re.compile(r"подсказ|подскаж|намекн|\bhint|\bclue", re.I)
NEXT = re.compile(r"следующ|дальше|пропусти|другой вопрос|\bnext\b|\bskip|another question", re.I)
PAUSE = re.compile(r"\bпауз|отлож|прерв|перерыв|потом (?:продолж|доигр|дореш|законч)|продолж\w* (?:потом|позже|завтра|в другой)|в (?:другой|следующий) раз|\bpause|\blater\b|\bnext time|take a break", re.I)
RESUME = re.compile(r"продолж|возобнов|\bresume|\bcontinue|carry on", re.I)
REPEAT = re.compile(r"повтори|ещ[её] раз|напомни вопрос|какой (?:был )?вопрос|\brepeat|\bagain\b", re.I)
NEW = re.compile(r"занов|\bнов(?:ый|ого)\b|сначала|с начала|\bnew\b|start over|from the beginning", re.I)
MEANT = re.compile(r"(?<!не )(?<!not )\b(?:ответ\w*|вариант\w*|номер\w*|выбираю|answer|option|number|choose)\W+(?:(?:это|будет|мой|думаю|наверное|вариант|номер|под|is|it's|number|option|probably|the)\W+){0,3}(\w+)", re.I)
ASKS = re.compile(r"\b(?:почему|зачем|что|как|чем|why|what|how)\b[^?]*\?|\?[^?]*\b(?:почему|зачем|why)\b|\b(?:что|what)\?", re.I)
ESTONIAN = re.compile(r"эстонск|\beesti|estonian", re.I)
NUMBERS = [set(x.split()) for x in ("1 один одно первый первая первое первую первого", "2 два второй вторая второе вторую второго", "3 три третий третья третье третью третьего последний")]
FILLER = set("ответ вариант номер думаю наверное наверно кажется может быть это мой я а ну так пусть будет выбираю точно конечно по-моему".split()) | {*character.called()}
SILENT = "Вопрос с вариантами программа напишет сама сразу после твоих слов, поэтому своих вопросов и вариантов не пиши и ничего не придумывай.\n"
SMALL = {"не", "ни", "да"}
NOT = {"не", "кроме", "not", "except"}  # «точно не 1» is no answer
HERTZ = "Частоты пиши цифрами и с единицей, как у радиолюбителей: 145,500 МГц. Точка или запятая там отделяет доли мегагерца, а не тысячи: 145.500 МГц это сто сорок пять с половиной миллионов герц.\n"
TRUE = re.compile(r"(?<!не )(?<!не)\b(?:верно|правильно|right|correct)\b", re.I)
EXAMINER = "Экзаменатор здесь ты, а отвечает человек, не наоборот. "


@functools.lru_cache(8)
def _read(lang, changed):
    parts, part = [], None
    for line in (HERE / f"d_{lang}.txt").read_text().splitlines():
        mark, _, rest = line.strip().partition(" ")
        if mark == "#":
            m = re.search(r"\((\d+)\)\s*$", rest)
            parts.append(part := (int(m[1]) if m else 1, []))
        elif mark in ("+", "-") and part and part[1]:
            part[1][-1]["options"].append(rest)
            if mark == "+":
                part[1][-1]["right"] = rest
        elif mark == "!" and part and part[1]:
            part[1][-1]["why"] = rest
        elif mark and part:
            part[1].append({"id": mark, "text": rest, "options": [], "right": None, "why": ""})
    parts = [(n, [q for q in qs if q["right"] and len(q["options"]) > 1]) for n, qs in parts]
    return parts if any(qs for _, qs in parts) else []  # a file with nothing but headings is no exam


def read(lang):
    """[(how many the exam takes from this part, its questions)], read anew when the file changes. A question without a right answer is left out."""
    try:
        return _read(lang, (HERE / f"d_{lang}.txt").stat().st_mtime)
    except (OSError, ValueError):
        return []


def tokens(text):
    return [w for w in re.findall(r"\w+(?:-\w+)*", (text or "").casefold().replace("ё", "е"))]


def stems(text):
    return {w[:5] for w in tokens(text) if len(w) > 2 or w.isdigit() or w in SMALL}


def chosen(text, options):
    """Which option somebody means, by its number or in words; None if that is not certain."""
    said = [w for w in tokens(re.sub(r"\b(first|second|third|last|that|this) one\b", r"\1", text or "", flags=re.I)) if w not in FILLER]
    numbers = {i for w in said for i, names in enumerate(NUMBERS) if w in names and i < len(options)}
    if len(numbers) == 1 and all(any(w in names for names in NUMBERS) for w in said):
        return numbers.pop()
    meant = {i for w in tokens(" ".join(MEANT.findall(text or ""))) for i, names in enumerate(NUMBERS) if w in names and i < len(options)}
    if len(meant) == 1 and not ASKS.search(text):  # «..., но правильный ответ 2», however long the sentence is
        return meant.pop()
    exact = [i for i, o in enumerate(options) if f" {' '.join(tokens(o))} " in f" {' '.join(tokens(text))} "]
    if len(exact) == 1:
        return exact[0]
    mine, theirs = stems(" ".join(said)), [stems(o) for o in options]
    whole = [i for i, o in enumerate(theirs) if o and o <= stems(text)]
    if whole:
        whole.sort(key=lambda i: -len(theirs[i]))
        if len(whole) == 1 or theirs[whole[1]] < theirs[whole[0]]:
            return whole[0]
        return None  # the same words in another order
    part = [i for i, o in enumerate(theirs) if mine and mine <= o]
    if len(part) == 1:
        return part[0]
    return numbers.pop() if len(numbers) == 1 and len(said) <= 6 and not NOT & set(said) and not text.rstrip().endswith("?") else None


class Words:
    """Her own words in the game, sentence by sentence: from a question, options or a score of her own on everything is dropped. She is told not to write any, and copies them from her earlier answers all the same."""
    OWN = re.compile(r"\bсч[её]т\b|\bвопрос\w*\s*(?:номер|№|:|\d|один\b|перв|втор|трет|четв[её]рт|пят)|\b(?:перв|втор|трет|четв[её]рт|следующ)\w*\s+вопрос|^\s*\d\s*[).]|верно \d|\d+ верн\w+ (?:ответ\w* )?из", re.I)
    END = re.compile(r"[.!?…]+[»\")]*(?=\s)|\n")

    def __init__(self, short):
        """short: a question comes after her words, so they are one paragraph."""
        self.short, self.held, self.some, self.done = short, "", False, False

    def feed(self, piece, final=False):
        out, self.held = "", "" if self.done else self.held + piece
        while not self.done and (m := self.END.search(self.held)) or final and self.held and not self.done:
            at = m.end() if m else len(self.held)
            sentence, self.held = self.held[:at], self.held[at:]
            if self.OWN.search(sentence) or self.short and self.some and sentence.startswith("\n"):
                self.done = True
                break
            out += sentence
            self.some = self.some or bool(re.search(r"\w", sentence))
        if final and not self.some:  # something must stand before what the program writes
            return "Вот." if self.done else out
        return out


class Exam:
    """The games going on, one for each person."""

    def __init__(self, dice=None, home=None):
        self.games, self.tails, self.dice, self.file, self.rests = {}, {}, dice or random, home and pathlib.Path(home) / "exams.json", {}  # rests: when somebody took a pause
        self.kept, self.broken = {}, False  # the unfinished games
        try:
            if self.file and self.file.exists():
                self.kept = {k: dict(v) for k, v in json.loads(self.file.read_text()).items()}
        except (OSError, ValueError, TypeError, AttributeError) as e:
            print("exams.json:", repr(e), flush=True)
            self.broken = True  # it is not overwritten

    def write(self):
        if not self.file or self.broken:
            return
        tmp = self.file.with_suffix(".tmp")
        try:
            with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
                f.write(json.dumps({k: v for k, v in self.kept.items() if k and v}, ensure_ascii=False, indent=2) + "\n")  # without an account nobody can be known again
            os.replace(tmp, self.file)
        except OSError as e:
            print("exams.json:", repr(e), flush=True)

    def keep(self, key):
        """After every answer, so that nothing can lose it."""
        if g := self.games.get(key):
            self.kept.setdefault(key, {})["real" if g["real"] else "practice"] = {
                "at": f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S}", **{k: g[k] for k in ("all", "asked", "right", "wrong", "hinted")},
                "question": g["q"]["id"], "order": [g["q"]["options"].index(o) for o in g["options"]], "line": [q["id"] for q in g["line"]]}
            self.write()

    def drop(self, key, real):
        if self.kept.get(key, {}).pop("real" if real else "practice", None):
            self.write()

    def forget(self, key):
        """«Забудь меня»."""
        if self.broken:
            raise ValueError("exams.json не читается")
        for d in (self.games, self.tails, self.rests, self.kept):
            d.pop(key, None)
        self.write()

    def load(self, key, lang, real=None):
        """An unfinished game, the latest one if real is None; or None."""
        those = {k: v for k, v in self.kept.get(key, {}).items() if real is None or k == ("real" if real else "practice")}
        if not those:
            return None
        kind = max(those, key=lambda k: str(those[k].get("at", "")))
        try:
            v, every = those[kind], {q["id"]: q for _, qs in read(lang) for q in qs}
            q = every[v["question"]]
            return {"line": [every[i] for i in v["line"] if i in every], "real": kind == "real", **{k: v[k] for k in ("all", "asked", "right", "wrong", "hinted")},
                    "q": q, "options": [q["options"][i] for i in v["order"]], "shown": False}
        except (KeyError, IndexError, TypeError) as e:  # the list of questions was changed meanwhile
            print("exams.json:", repr(e), flush=True)
            return None

    def on(self, key, now):
        game = self.games.get(key)
        if game and now - game["at"] >= KEEP:
            game = self.games.pop(key) and None
        return bool(game)

    def begin(self, lang, real):
        parts, dice = read(lang), self.dice
        line = [q for n, qs in parts for q in dice.sample(qs, min(n, len(qs)))] if real else [q for _, qs in parts for q in qs]
        if not real:
            dice.shuffle(line)
        return {"line": line, "real": real, "all": len(line), "asked": 0, "right": 0, "wrong": 0, "hinted": False, "shown": False}

    def ask(self, game):
        """Take the next question; "" when none is left."""
        if not game["line"]:
            return ""
        game["q"], game["hinted"], game["shown"] = game["line"].pop(0), False, False
        game["options"] = self.dice.sample(game["q"]["options"], len(game["q"]["options"]))
        game["asked"] += 1
        return self.headed(game)

    def headed(self, game):
        return (f"Вопрос {game['asked']} из {game['all']}: " if game["real"] else "Вопрос: ") + self.question(game)

    @staticmethod
    def question(game):
        return game["q"]["text"] + "".join(f"\n{i}) {o}" for i, o in enumerate(game["options"], 1))

    @staticmethod
    def score(game):
        done = game["right"] + game["wrong"]
        return f"Счёт: верно {game['right']} из {done}." if done else "Ответов ещё не было."

    def owed(self, key, said=""):
        """What the program writes after her own words, once; "" if nothing. said: her words; if she has said that it is right, the program does not say it again."""
        if more := self.tails.pop(key, ""):
            if TRUE.search(said):
                more = more.removeprefix("Верно! ")
            if key in self.games:
                self.games[key]["shown"] = True
            return "\n\n" + more
        return ""

    def words(self, key):
        """What her words go through while something of the program waits to follow them, or None."""
        return Words("\n1) " in self.tails[key]) if self.tails.get(key) else None

    def over(self, key, game, before=""):
        self.games.pop(key, None)
        self.drop(key, game["real"])
        self.tails[key] = before + self.score(game)
        out = "Игра в экзамен радиолюбителя окончена. "
        if game["real"] and game["right"] + game["wrong"] >= game["all"]:
            passed = game["right"] >= PASS
            self.tails[key] += f" На настоящем экзамене нужно {PASS}: теория сдана!" if passed else f" На настоящем экзамене нужно {PASS}."
            out += "Человек прошёл весь экзамен, и этого хватило бы: поздравь от души. " if passed else "Человек прошёл весь экзамен, но верных пока не хватило: подбодри, вопросы не меняются, и с каждым разом их помнишь больше. "
        return out + "Скажи одно доброе предложение. Счёт программа допишет сама. Вопросов больше не задавай и не подсказывай.\n"

    def pause(self, key, game, now):
        self.keep(key)
        self.games.pop(key, None)
        self.rests[key] = now
        self.tails[key] = "Экзамен на паузе, всё сохранено. " + self.score(game) + " Чтобы идти дальше, скажи: «продолжим экзамен»."
        return "Игра в экзамен радиолюбителя прервана, и продолжить её можно когда угодно, хоть через неделю. Скажи одно доброе предложение. Счёт и как продолжить программа допишет сама. Вопросов не задавай.\n"

    def resume(self, key, game, now):
        self.games[key] = {**game, "at": now}
        self.rests.pop(key, None)
        self.tails[key] = self.score(game) + "\n\n" + self.headed(game)
        return "Продолжается экзамен радиолюбителя, который был прерван. " + EXAMINER + "Скажи одно весёлое короткое предложение о том, что вы продолжаете с того же места. " + ("Начать полный экзамен сначала можно словами «давай новый настоящий экзамен». " if game["real"] else "") + SILENT

    def note(self, key, text, radio, lang, now=None):
        """What she should do in the game now; "" if there is none. What the program writes itself waits in owed()."""
        told = self.turn(key, text, radio, lang, now)
        self.keep(key)
        return told

    def turn(self, key, text, radio, lang, now=None):
        now, text = now or time.time(), text or ""
        self.tails.pop(key, None)
        if self.on(key, now) and NEW.search(text) and EXAM.search(text) and ASK.search(text):
            self.games.pop(key)  # they want to begin anew
        if not self.on(key, now):
            again = RESUME.search(text) and (EXAM.search(text) or now - self.rests.get(key, now - KEEP) < KEEP)
            if again and (game := self.load(key, lang, True if REAL.search(text) else None)):
                return self.resume(key, game, now)
            if not EXAM.search(text) or not (radio or ABOUT.search(text)):
                return ""
            if not ASK.search(text) or not read(lang):
                if not read(lang):
                    return "Об экзамене радиолюбителя в Эстонии программа знает: в классе D двадцать вопросов, у каждого три варианта, нужно пятнадцать верных; весь список открыто лежит на erau.ee, но только по-эстонски; ещё нужна пробная связь голосом. Самих вопросов у тебя здесь нет, поэтому поиграть в экзамен ты не можешь: их ещё никто не вписал. Вопросов не придумывай.\n"
                return "Об экзамене радиолюбителя в Эстонии программа знает: в классе D двадцать вопросов, у каждого три варианта, нужно пятнадцать верных; весь список открыто лежит на erau.ee, но только по-эстонски; ещё нужна пробная связь голосом. У тебя есть все эти вопросы в переводе. Если к месту, предложи поиграть: человеку достаточно сказать «погоняй меня по экзамену», а для полного экзамена «давай настоящий экзамен». Сама вопросов сейчас не придумывай.\n"
            if REAL.search(text) and not NEW.search(text) and (game := self.load(key, lang, True)):  # a full exam is long: an unfinished one is not thrown away
                return self.resume(key, game, now)
            game = self.games[key] = {**self.begin(lang, bool(REAL.search(text))), "at": now}
            self.tails[key] = self.ask(game)
            return ("Человек хочет сыграть в экзамен радиолюбителя класса D, вопросы настоящие. " + EXAMINER + ("Это полный экзамен: двадцать вопросов, нужно пятнадцать верных. " if game["real"] else "Это тренировка без конца, остановиться можно словом «хватит». ")
                    + "Скажи весело одним-двумя предложениями, что отвечать можно номером или словами, и можно попросить подсказку или спросить, как это по-эстонски. " + SILENT)
        game = self.games[key]
        game["at"] = now
        i = chosen(text, game["options"]) if game["shown"] else None
        if i is None and PAUSE.search(text):
            return self.pause(key, game, now)
        if not game["shown"]:  # she was interrupted before the question was written
            self.tails[key] = self.question(game)
        elif i is not None:
            return self.judge(key, game, i)
        elif PASS_ON.search(text):
            return self.judge(key, game, None)
        elif HINT.search(text):
            return self.hint(key, game)
        elif ESTONIAN.search(text):
            return self.estonian(key, game)
        elif NEXT.search(text):
            game["line"].append(game["q"])
            game["asked"] -= 1
            self.tails[key] = self.ask(game)
            return "Идёт игра в экзамен радиолюбителя, человек пропустил вопрос, он ещё вернётся. Скажи об этом два-три слова. " + SILENT
        elif REPEAT.search(text) or RESUME.search(text):
            self.tails[key] = self.headed(game)
            return "Идёт игра в экзамен радиолюбителя. Человек просит повторить вопрос. Скажи только два-три слова. " + SILENT
        if STOP.search(text):
            return self.pause(key, game, now) if game["real"] else self.over(key, game)
        if game["shown"]:  # said by the program, because she once took it for answered and made up a score
            self.tails[key] = "Вопрос ещё ждёт ответа, назови номер: 1, 2 или 3. " + self.score(game)
        return EXAMINER + "Идёт игра в экзамен радиолюбителя, и последний вопрос ещё ждёт ответа. Программа не нашла ответа в словах человека. Если он о чём-то спросил, ответь коротко, но не говори, какой вариант верный или неверный. Не говори, что он ответил верно, и счёта не называй: его ведёт только программа. Нового вопроса не задавай.\n" + HERTZ

    def judge(self, key, game, i):
        q = game["q"]
        good = i is not None and game["options"][i] == q["right"]
        game["right" if good else "wrong"] += 1
        if not good and not game["real"]:
            game["line"].insert(min(AGAIN, len(game["line"])), q)
        said = "Идёт игра в экзамен радиолюбителя. " + ("Человек не знает ответа. " if i is None else f"Человек ответил: «{game['options'][i]}», и программа проверила: это {'верно' if good else 'неверно'}. ")
        said += ("Похвали" if good else f"Верный ответ: «{q['right']}». Подбодри, не ругай") + " одним коротким предложением, ничего о радио от себя не добавляй. "
        tail = ("Верно! " if good else f"Верный ответ: {q['right']}. ") + (q["why"] + " " if q["why"] else "")
        following = self.ask(game)
        if not following:
            return said + self.over(key, game, tail)
        self.tails[key] = tail + self.score(game) + "\n\n" + following
        return said + SILENT

    def hint(self, key, game):
        wrong = [i for i, o in enumerate(game["options"], 1) if o != game["q"]["right"]]
        if game["hinted"]:
            return "Идёт игра в экзамен радиолюбителя. Человек просит ещё подсказку, но она на вопрос одна. Скажи это весело, пусть выбирает из двух оставшихся. Своей подсказки не придумывай: ты не знаешь верного ответа.\n"
        game["hinted"] = True
        self.tails[key] = f"Подсказка: вариант {self.dice.choice(wrong)} точно неверный."
        return "Идёт игра в экзамен радиолюбителя. Человек просит подсказку. Программа сама напишет после твоих слов, какой вариант точно неверный. Скажи только два-три весёлых слова, своей подсказки не придумывай: ты не знаешь верного ответа и можешь сбить.\n"

    def estonian(self, key, game):
        q = next((q for _, qs in read("et") for q in qs if q["id"] == game["q"]["id"]), None)
        if not q:
            return "По-эстонски этого вопроса в списке нет, скажи так честно.\n"
        here = dict(zip(game["q"]["options"], q["options"]))
        self.tails[key] = q["text"] + "".join(f"\n{i}) {here.get(o, '')}" for i, o in enumerate(game["options"], 1))
        return "Идёт игра в экзамен радиолюбителя. Человек спросил, как вопрос звучит по-эстонски, ведь настоящий экзамен на этом языке. Программа сама напишет его после твоих слов. Скажи только короткое «вот так» по-своему, сама не переводи и на верный ответ не намекай.\n"
