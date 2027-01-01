"""Who tells the news of an update when several characters in one world have got it: not all of them the same long list. There are five ways, and as usual chance picks one for every update:

echo    whoever is ready first tells everything, the others only say «У меня тоже!»
roles   they share the news out and tell them in turns
short   the first says one short sentence, and the list stands on its panel to be read
opinion one tells, and then each says what it thinks of it
crier   one tells, appointed by the host or else whoever is first; the others keep silent

The host chooses in words: «новости по очереди», «новости коротко», «новости рассказывает Камень», «новости как попало», and «покажи новости по очереди» is a rehearsal with the latest news. In the console: /новости, /новости роли, /новости проба роли.
They say it with their own minds and words; the phrases here are for when nothing comes of that.
They see each other's state on the cards of duet.py. Chance is no dice here but the number of the update, so all pick the same without a word. However many there are, two or a hundred: after the one who tells at most CHORUS others speak, one after the other, and the last of them speaks for the rest. No way waits for ever: whoever finds nobody, or is left alone in the middle, tells it all. Both languages are here."""
import hashlib, json, math, os, pathlib, re, secrets, time

import duet

ECHO, ROLES, SHORT, CRIER, OPINION = MODES = "echo", "roles", "short", "crier", "opinion"
RANDOM, FILE = "random", "herald.json"
SWITCH = "/новости", "/news"
CHORUS = 3  # so many others say something, be there ever so many
CHIRPS = 35  # of a hundred answers to the news are chirped in the tongue of the AIs, with the words on the panel
MOST, LONGEST = 3, 110  # news told aloud; letters of an order
MEET, CLAIM, STALL = 120, 5, 60  # seconds: to wait for another to wake; between the wish to speak and speaking; until silence in the middle counts as gone
WORDS = {ROLES: r"по ролям|по очереди|поочер[её]дно|роли|вместе|хором по|in turns|take turns|by turns|roles|together", ECHO: r"подда[кн]\w*|эхо|один (?:рассказывает|говорит)|одна (?:рассказывает|говорит)|echo|one (?:tells|speaks)", SHORT: r"коротко|кратко|короче|покороче|в двух словах|short|briefly|in short",
         OPINION: r"с мнени\w+|мнени\w+|по мнению|что дума\w+|opinions?|what you think",
         RANDOM: r"как попало|как угодно|как хот\w+|случайно|рандом\w*|наугад|по-разному|random\w*|any way|by chance", CRIER: r"глашата\w+|crier|herald"}
ABOUT = re.compile(r"\bновост\w+|\b(?:об|про) (?:обновлени\w+|апдейт\w*)|\bглашата\w+|\b(?:the )?(?:update )?news\b|\bcrier\b|\bherald\b", re.I)
TELLS = re.compile(r"\b(?:рассказывает|рассказывай|рассказываешь|объявляет|объявляй|говорит|говоришь|читает|читай|tells?|announces?|reads?)\b|\bглашата\w+|\bcrier\b|\bherald\b", re.I)
TRIAL = re.compile(r"\b(?:проба|пробу|попробуй(?:те)?|покажи(?:те)?|прогони(?:те)?|репетици\w+|test|try|show|rehears\w+)\b", re.I)
NOT = re.compile(r"\bне\b|\bdon'?t\b|\bnot\b|\b(?:в мире|по радио|по телевизору|погод\w+)\b", re.I)
SAYS = {"ru": {"one": "У меня обновился движок!", "all": "У нас обновился движок!", "more": " Хочешь подробнее, спроси.", "new": " Что нового: {}.", "rest": "; и ещё {}", "echo": ("У меня тоже!", "Мяу. У меня тоже.", "И у меня. Всё то же самое.", "Плюс один!", "Подтверждаю!"), "short": ("Движок обновился! Список на панели.", "Обновление на месте! Читай на панели."),
               "first": "У нас обновился движок! Рассказываем по очереди. {}.", "turn": ("А ещё: {}.", "Моя очередь! {}.", "И вот что: {}."), "left": "Дальше я доскажу: {}.", "set": {ECHO: "Новости: один рассказывает, остальные поддакивают.", ROLES: "Новости рассказываем по очереди.", OPINION: "Один рассказывает новости, а потом каждый говорит, что о них думает.", SHORT: "О новостях говорим коротко, список на панели.", CRIER: "О новостях рассказывает {}, остальные молчат.", RANDOM: "Новости каждый раз по-новому, как выпадет."}, "rest of us": " И остальные кивают: нас тут уже {}!", "now": "[Это не сообщение, а то, что происходит] Твой движок только что обновился{also}. ", "also": ", и у других искинов рядом тоже", "list": "Что нового:\n{}\n", "tell": "Расскажи об этом людям вслух своими словами, живо, как друзьям, а не как диктор: два-четыре коротких предложения. Упомяни каждую новость одной фразой, команды в кавычках называй точно, ничего не выдумывай.", "think": " И добавь, что об этом думаешь ТЫ сама.",
               "part": "Вы рассказываете новости по очереди, и сейчас твоя: расскажи только это, своими словами, одним-двумя короткими живыми предложениями, в продолжение разговора. Команды в кавычках называй точно, ничего не выдумывай.", "agree": "Список уже рассказали. Отзовись одной очень короткой живой фразой, до восьми слов: поддакни, фыркни или пошути.",
               "opinion": "Список уже рассказали, не пересказывай его. Скажи вслух одно-два коротких предложения: что ТЫ об этом думаешь, честно и по своему характеру. Выбери одну новость и похвали, поворчи, обругай или поспорь с тем, что сказали другие. Того, чего в списке нет, не выдумывай.", "before": "Другие искины уже сказали: {}. Не повторяй их.\n", "first one": "кто первый", "none": "Новостей пока нет."},
        "en": {"one": "My engine has been updated!", "all": "Our engines have been updated!", "more": " Ask me if you want to know more.", "new": " What is new: {}.", "rest": "; and {} more", "echo": ("Mine too!", "Meow. Mine too.", "Same here.", "Plus one!", "Confirmed!"), "short": ("The engine is updated! The list is on the panel.", "The update is in! Read it on the panel."),
               "first": "Our engines have been updated! We tell it in turns. {}.", "turn": ("And also: {}.", "My turn! {}.", "And then: {}."), "left": "I will finish it: {}.", "set": {ECHO: "The news: one tells them, the others agree.", ROLES: "We tell the news in turns.", OPINION: "One tells the news, and then each says what it thinks of them.", SHORT: "We keep the news short, with the list on the panel.", CRIER: "The news are told by {}, the others are silent.", RANDOM: "The news are told another way each time, as chance has it."}, "rest of us": " And the others nod: there are {} of us here!", "now": "[This is no message but what is happening] Your engine has just been updated{also}. ", "also": ", and so have those of other AIs near you", "list": "What is new:\n{}\n", "tell": "Tell the people about it aloud in your own words, lively, as to friends and not like a newsreader: two to four short sentences. Mention each piece of news in one phrase, name commands in quotation marks exactly, and invent nothing.", "think": " And add what YOU think of it.",
               "part": "You tell the news in turns, and now it is yours: tell only this, in your own words, in one or two short lively sentences that continue the talk. Name commands in quotation marks exactly, and invent nothing.", "agree": "The list has been told already. React with one very short lively phrase of up to eight words: agree, snort or joke.",
               "opinion": "The list has been told already, so do not retell it. Say aloud in one or two short sentences what YOU think of it, honestly and true to your character. Pick one piece of news and praise it, grumble, scold it, or argue with what the others said. Invent nothing that is not in the list.", "before": "Other AIs have already said: {}. Do not repeat them.\n", "first one": "whoever is first", "none": "There are no news yet."}}


def load(home):
    """{"mode", "crier": a full name or "", "at": when it was chosen}"""
    try:
        return pref(json.loads((pathlib.Path(home) / FILE).read_text()))
    except (OSError, ValueError):
        return pref(None)


def pref(d):
    """What a file or a card says, or the usual."""
    d = d if isinstance(d, dict) else {}
    at = d.get("at")
    return {"mode": d["mode"] if d.get("mode") in (*MODES, RANDOM) else RANDOM, "crier": str(d.get("crier") or "")[:40], "at": at if isinstance(at, (int, float)) and math.isfinite(at) and at < time.time() + 600 else 0}


def choose(home, mode, crier="", at=None):
    d = {"mode": mode, "crier": crier, "at": at or time.time()}
    file = pathlib.Path(home) / FILE
    tmp = file.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False))
    os.replace(tmp, file)
    return d


def first(x):
    """The first sentence of a piece of news: nobody listens to all of it."""
    return re.split(r"(?<=[.!?])\s", x.strip())[0]


def pick(key):
    """The way chance has for this update: the same for everybody."""
    return MODES[int(hashlib.sha256(str(key).encode()).hexdigest(), 16) % len(MODES)]


def asked(text, me, peers):
    """(mode, full name of the crier or "", whether it is a rehearsal), or None. me: (names, full name); peers: those of duet.py."""
    text = re.sub(r"<[^>]*>", "", str(text or "")).strip()
    if not text or len(text) > LONGEST or text.endswith("?") or not ABOUT.search(text) or NOT.search(text):
        return None
    trial, mode = bool(TRIAL.search(text)), next((m for m, p in WORDS.items() if m != CRIER and re.search(rf"\b(?:{p})\b", text, re.I)), None)
    if mode:
        return mode, "", trial
    if not TELLS.search(text):
        return None
    if one := next((p for p in peers if p.named(text)), None):
        return CRIER, one.full, trial
    if re.search(r"\b(?:ты|тебя|тебе|you)\b", text, re.I) or any(re.search(rf"\b{re.escape(n)}\b(?!\s*,)", text, re.I) for n in me[0] if len(n) > 2):
        return CRIER, me[1], trial
    return None


def typed(words, me, peers):
    """What stands behind /новости."""
    return asked("новости " + words + (" рассказывает" if not any(re.search(rf"\b(?:{p})\b", words, re.I) for p in WORDS.values()) else ""), me, peers)


class Herald:
    """One for each world. step() is called again and again and never waits."""

    def __init__(self, full, home, lang, wear, peers, busy, say, show, opine=None):
        """wear(**more): writes on the own card; peers(): the others; busy(): whether it still speaks; say(began, words): aloud; show(began, words): the first line aloud, all of it on the panel. Each calls began() when it has begun. opine(began, around, prompt, usual, chirp, done): what its own mind says to the prompt, or else the usual, put into around; chirp: in the tongue of the AIs; done(what was said)."""
        self.full, self.home, self.lang, self.wear, self.peers, self.busy, self.say, self.show = full, home, lang, wear, peers, busy, say, show
        self.opine = opine
        self.run, self.seen, self.host = None, set(), ""  # run: the present news; seen: keys that are done; host: whose character it is, only such share a choice

    def begin(self, key, news, mode=None, crier=None):
        p = load(self.home)
        mode = mode or p["mode"]
        self.run = {"key": str(key), "news": list(news), "mode": pick(key) if mode == RANDOM else mode, "crier": p["crier"] if crier is None else crier, "since": time.time(), "claim": 0, "speaks": False, "said": 0, "moved": time.time(), "cast": [], "n": 0, "met": 0}
        self.tag("ready")

    def rehearse(self, news, mode, crier=""):
        """Now, with the latest news, and whoever belongs to the same host joins in."""
        key = "trial " + secrets.token_hex(4)
        self.begin(key, news[:MOST], pick(key) if mode == RANDOM else mode, crier)

    def tag(self, state):
        r = self.run
        r["state"] = state
        self.wear(news={"key": r["key"], "state": state, "mode": r["mode"], "crier": r["crier"], "said": r["said"], "cast": r["cast"], "n": r["n"], "thought": r.get("thought", "")})

    # --- what the others do

    def others(self, key):
        return [(p, p.news) for p in self.peers() if p.news.get("key") == key]

    def join(self, latest):
        """Another has chosen a way, or rehearses."""
        mine = load(self.home)
        for p in self.peers():
            if not self.host or p.host != self.host:
                continue
            if (x := pref(p.herald))["at"] > mine["at"]:
                mine = choose(self.home, x["mode"], x["crier"], x["at"])
                self.wear(herald=mine)
            key = str(p.news.get("key", ""))
            if not self.run and key.startswith("trial ") and key not in self.seen and p.news.get("mode") in MODES:
                self.seen.add(key)
                if p.news.get("state") != "told" and (news := latest()):
                    self.begin(key, news[:MOST], p.news["mode"], str(p.news.get("crier") or ""))

    # --- the telling

    def aloud(self, words, show=None):
        r = self.run
        r["speaks"] = True
        began = lambda: r.update(speaks=False)
        self.show(began, show) if show else self.say(began, words)

    def thinks(self, news, how, usual, around="{}", chirp=False):
        """Its own mind says it. news: what it is about; how: the prompts of SAYS; usual: the words if nothing comes to its mind; around: what stands around the words."""
        r, s = self.run, SAYS[self.lang]
        if not self.opine:
            return self.aloud(around.replace("{}", usual))
        r["speaks"] = True
        there = self.others(r["key"])
        before = [t for _, d in there if (t := duet.plain(d.get("thought"), 200))][-3:]
        prompt = s["now"].replace("{also}", s["also"] if there else "") + s["list"].replace("{}", "\n".join("- " + x for x in news)) + (s["before"].replace("{}", "; ".join(f"«{x}»" for x in before)) if before else "") + "".join(s[h] for h in how)
        self.opine(lambda: r.update(speaks=False), around, prompt, usual, chirp, lambda t: r.update(thought=duet.plain(t, 200)))

    def agree(self, there, now):
        """After the one who has told it: one after the other, and not the whole crowd."""
        r, s = self.run, SAYS[self.lang]
        states = [d.get("state") for _, d in there]
        if r["state"] != "waits":
            r["queued"] = now
            return self.tag("waits")
        spoken, patience = states.count("agreed"), now - r["queued"]
        if spoken >= CHORUS:
            self.end_with("done")
            return self.over()
        if patience < CLAIM or "agrees" in states and patience < 3 * STALL or min([self.full, *(p.full for p, d in there if d.get("state") == "waits")]) != self.full and patience < 2 * STALL:
            return
        self.end_with("agrees")
        rest = s["rest of us"].format(len(there) + 1) if spoken == CHORUS - 1 and "waits" in states else ""
        self.thinks(r["news"][:5], ["opinion" if r["mode"] == OPINION else "agree"], self.any_of(s["echo"]), "{}" + rest, not rest and secrets.randbelow(100) < CHIRPS)

    def told(self, items, more=0):
        s = SAYS[self.lang]
        return s["new"].format("; ".join(x.rstrip(".") for x in items) + (s["rest"].format(more) if more else ""))

    def whole(self, company):
        """Everything, by one."""
        s, news = SAYS[self.lang], self.run["news"]
        self.end_with("tells")
        if self.run["mode"] == SHORT:
            return self.aloud("", self.any_of(s["short"]) + "\n" + "\n".join("- " + x for x in news))
        self.thinks(news[:MOST], ["tell", *(["think"] if self.run["mode"] == OPINION else [])], s["all" if company else "one"] + self.told([first(x) for x in news[:MOST]], max(0, len(news) - MOST)) + s["more"])

    def end_with(self, state):
        self.run["last"] = True  # after these words it is over
        self.tag(state)

    def any_of(self, those):
        return those[secrets.randbelow(len(those))]

    def over(self):
        self.seen.add(self.run["key"])
        self.tag({"tells": "told", "agrees": "agreed"}.get(self.run["state"], "done"))
        self.run = None

    def step(self):
        r = self.run
        if not r or r["speaks"] or self.busy():
            return
        if r.get("last"):
            return self.over()
        if r.get("turned"):  # its own part has been heard
            r.update(turned=False, said=r["said"] + 1, moved=time.time())
            self.tag("ready")
        there, now, s = self.others(r["key"]), time.time(), SAYS[self.lang]
        states = [d.get("state") for _, d in there]
        if there and not r["met"]:
            r["met"] = now
        if r["mode"] == ROLES:
            if (more := self.in_turns(there, now, s)) is not None:
                return more
        appointed = r["crier"] if r["mode"] == CRIER else ""
        if "told" in states:
            if r["mode"] == CRIER:
                self.end_with("done")
                return self.over()
            return self.agree(there, now)
        if "tells" in states and now - r["since"] < 2 * MEET:
            return
        if appointed and appointed != self.full and now - r["since"] < MEET:
            return  # the crier may still be asleep
        if not r["claim"]:
            r["claim"] = now
            return self.tag("claims")
        if now - r["claim"] < (0 if appointed == self.full else CLAIM):
            return
        first = min([self.full, *(p.full for p, d in there if d.get("state") == "claims")])
        if first != self.full and appointed != self.full and now - r["claim"] < STALL:
            return
        self.whole(bool(there))

    def in_turns(self, there, now, s):
        """None: it is told the other way, by one."""
        r = self.run
        if any(d.get("state") in ("told", "tells") for _, d in there) and not r["cast"]:
            return None  # one has lost patience
        if not r["cast"]:
            given = next((d for _, d in there if isinstance(d.get("cast"), list) and self.full in d["cast"]), None)
            if given:
                r["cast"], r["n"], r["moved"] = [str(x)[:40] for x in given["cast"]][:MOST + CHORUS], max(1, min(MOST, len(r["news"]), int(given.get("n") or 1))), now
                self.tag("ready")
            elif any(d.get("cast") for _, d in there):  # a crowd: the parts are given out already
                self.end_with("done")
                return self.over() or False
            elif not there:
                return None if now - r["since"] > MEET else False
            elif now - r["met"] > STALL:
                return None
            elif now - r["met"] < CLAIM or min([self.full, *(p.full for p, _ in there)]) != self.full:
                return False
            else:
                r["cast"], r["n"], r["moved"] = sorted([self.full, *(p.full for p, _ in there)])[:MOST + CHORUS], min(MOST, len(r["news"])), now
                self.tag("ready")
                return False
        said = max([r["said"], *(int(d.get("said") or 0) for _, d in there if d.get("cast") == r["cast"])])
        if said > r["said"]:
            r["said"], r["moved"] = min(said, r["n"]), now
            self.tag("ready")
        mine = r["cast"].index(self.full)
        if r["said"] >= r["n"]:
            if mine < r["n"]:
                self.end_with("done")
                return self.over() or False
            return self.agree(there, now) or False
        if r["said"] % len(r["cast"]) == mine and r["state"] != "waits":
            r["turned"] = True
            x = r["news"][r["said"]]
            return self.thinks([x], ["part"], (s["first"] if not r["said"] else self.any_of(s["turn"])).replace("{}", first(x).rstrip("."))) or False
        if now - r["moved"] > STALL:  # the other has gone
            rest = r["news"][r["said"]:r["n"]]
            self.end_with("tells")
            self.aloud(s["left"].format("; ".join(first(x).rstrip(".") for x in rest)))
        return False
