"""«Сходи в Crystal Park и позови Милу сюда»: he looks for that world among the open ones and for the person in it, goes there, says who is calling and why, waits for an answer, comes back and tells how it went.

asked() finds such a request in the words of the host, Trip is the way there and back. It runs in keeper.py, for the mind stays in one world and only does the talking, see House.summoned() in live.py.
If the world is open he goes there and looks for himself, also when the list does not show the person. Only for a character who is a real user, and only when the host sends him. Both languages at once, as in orders.py.
It needs the tools session_find and session_join of our McpLink."""
import difflib, re

import character, letters, rights

ANSWER = "keeper_answer"  # what the person has said, written by live.py
ROAD, LOOKS, SETTLE, WAIT, RETURN = 180, 25, 60, 60, 150  # seconds: until the world is open; to look for the person there; until his voice is there; for their answer; until he stands before the host again
LONGEST = 300
GO = r"(?:(?:с|за|по)?ходи(?:-ка)?|сгоняй|слетай|сбегай|съезди|загляни|зайди|иди|перейди|отправляйся|отправься|телепортируйся|прыгай|прыгни|go|goto|teleport|travel|jump|hop|head|pop|visit)"
CALL = r"(?:позови|приведи|пригласи|зови|call|bring|fetch|get|invite|summon)"
FIND = r"(?:найди|разыщи|поищи|find|look for|search for)"
TELL = r"(?:скажи|передай|tell|let)"
HERE = r"(?:сюда|ко мне|к нам|(?:over )?here|(?:over |back )?to (?:me|us))"
END = rf"(?=\s*(?:$|[.,;:!?]|\b(?:{HERE}|оттуда|там|если|и|а|чтобы?|пожалуйста|плиз|from there|there|if|and|that|to|please|know|home)\b))"
WORLD = re.compile(rf"\b{GO}\s+(?:(?:over )?to\s+|into\s+|в\s+|во\s+|на\s+)?(?:the\s+)?(?:мир\s+|world\s+)?[«\"“]?(?P<world>[^,.;:!?«»\"”]{{2,60}}?)[»\"”]?\s*(?:[,.;:!]|\b(?:и|а|потом|затем|and|then|to)\b)+\s*(?P<rest>.+)$", re.I | re.S)
WHO = re.compile(rf"\b(?P<verb>{CALL}|{FIND}|{TELL})\s+(?:мне\s+|там\s+|оттуда\s+|{HERE}\s+)*(?P<who>[^\s,.;:!?]+(?:\s+[^\s,.;:!?]+){{0,2}}?){END}", re.I)
WHY = re.compile(r"(?:\bчто\b|\bпотому что\b|\bчтобы\b|\bthat\b|\bbecause\b|\bso that\b)\s+(?P<why>.{3,160})$", re.I | re.S)
IF = re.compile(r"\b(?:if|whether|там ли|есть ли(?: там)?|если|is)\s+(?P<who>[^\s,.;:!?]+(?:\s+[^\s,.;:!?]+)??)\s*(?=$|[,.;:!?]|\b(?:is|тут|там|there|и|and|в)\b)", re.I)  # «проверь, там ли Мила»
HIM = re.compile(r"(?:всех|кого-нибудь|кого-то|everybody|everyone|somebody|someone|all|it|him|her|them|его|е[её]|их|вс[её])", re.I)
BACK = re.compile(r"[\s,.;]*(?:\b(?:и|а|потом|затем|and|then)\b\s*)*\b(?:возвращайся|вернись|приходи|come back|return|teleport back|tell me|скажи мне|доложи)\b.*$", re.I | re.S)
NO_WORLD = re.compile(rf"^(?:{HERE}|к\b|ко\b|домой|home|там|there|спать|bed|sleep)\b", re.I)

SAYS = {"ru": {"go": "Хорошо! Ищу: {who}{world}. Передам, что ты зовёшь, и вернусь.", "in": " в мире «{}»", "old": "Не получится: для этого нужен новый McpLink. Перезапусти мой Resonite, и он появится.", "no world": "Среди открытых миров нет такого: «{}». Поэтому никуда не иду. Может быть, он закрытый.",
               "nowhere": "Все открытые миры просмотрены, {who} нигде не видно. Может быть, не в сети или в закрытом мире. Передать твою просьбу не получилось.", "full": "В мире «{world}» уже нет места, туда не пустили. Передать твою просьбу не получилось.", "closed": "Войти в мир «{world}» не получилось. Передать твою просьбу тоже.",
               "absent": "Я по твоей просьбе телепортировалась в «{world}», но найти там {who} не получилось. Передать твою просьбу я не смогла.", "mute": "Я телепортировалась в «{world}», {who} там, но мой голос не сработал. Передать твою просьбу я не смогла.",
               "said": "Я телепортировалась в «{world}», нашла там {who} и передала твою просьбу.", "said here": "Я нашла {who} прямо в этом мире и передала твою просьбу.", "answer": " Вот ответ, слово в слово: «{}».", "silent": " Минуту я ждала ответа, но его не было.", "back": " Теперь я снова с тобой!",
               "call": "{who}, привет! Я от {host}: тебя зовут в гости{where}.{why} Придёшь? Ответь мне, я передам.", "where": ", в мир «{}»", "why": " Просили передать: «{}».", "thanks": "Хорошо, передам слово в слово!"},
        "en": {"go": "All right! I am looking for {who}{world}. I pass on that you are calling, and come back.", "in": " in the world \"{}\"", "old": "I cannot: that needs the new McpLink. Restart my Resonite and it will be there.", "no world": "There is no such world among the open ones: \"{}\". So I am going nowhere. Perhaps it is a private one.",
               "nowhere": "I looked through all open worlds and cannot see {who} anywhere. Perhaps offline, or in a private one. I couldn't pass on your request.", "full": "\"{world}\" is full, they did not let me in. I couldn't pass on your request.", "closed": "I couldn't get into \"{world}\", so I couldn't pass on your request.",
               "absent": "I teleported to \"{world}\" as you told me, but I didn't find {who} there. I couldn't pass on your request.", "mute": "I teleported to \"{world}\" and {who} is there, but my voice failed me. I couldn't pass on your request.",
               "said": "I teleported to \"{world}\", found {who} there and passed on your request.", "said here": "I found {who} right in this world and passed on your request.", "answer": " The answer, word for word: \"{}\".", "silent": " I waited a minute for an answer, but there was none.", "back": " Now I'm back with you!",
               "call": "Hi {who}! {host} has sent me: you are invited to come over{where}.{why} Are you coming? Tell me, and I pass it on.", "where": ", to the world \"{}\"", "why": " The message is: \"{}\".", "thanks": "All right, I pass it on word for word!"}}
assert SAYS["ru"].keys() == SAYS["en"].keys()


def asked(text, names=()):
    """{"world": its name or "", "who": the person as they were called, "why": words to pass on or ""}, or None."""
    if not text or len(text) > LONGEST or text.rstrip().endswith("?") and not re.match(rf"^\W*(?:\w+\W+)?(?:can|could|would|можешь|сможешь|{GO})\b", text, re.I):
        return None
    bare = re.sub(r"\b(?:пожалуйста|плиз|please)\b", "", rights.cut(text, names), flags=re.I)
    bare = re.sub(r"\s+([,.!?])", r"\1", re.sub(r"\s+", " ", bare)).strip(" ?.!")
    if re.search(rf"\b(?:не|don'?t|do not|never)\s+(?:надо\s+|нужно\s+)?(?:{GO}|{CALL}|{FIND})\b", bare, re.I):
        return None
    why, world = "", ""
    if m := WORLD.search(bare):
        world, rest = m["world"].strip(), m["rest"]
        if NO_WORLD.search(world):
            return None
    else:
        rest = bare
    rest = BACK.sub("", rest)
    if not (m := WHO.search(rest)):
        return None
    if w := WHY.search(rest, m.end()):
        why = re.sub(rf"^(?:я|мы|i|we)\s+(?:зов[уё]м?|жд[уё]м?|am calling|are calling)(?:\s+(?:его|е[её]|их|him|her|them))?$", "", w["why"].strip(" .!"), flags=re.I)
    who = m["who"]
    if HIM.fullmatch(who) and (named := IF.search(rest)):  # «проверь, там ли Мила, и позови его»
        who = named["who"]
    if rights.NOBODY.fullmatch(who) or HIM.fullmatch(who):
        return None
    comes = re.search(rf"\b(?:{CALL})\b", rest, re.I)
    if not world and not (comes and re.search(rf"\b{HERE}\b", rest, re.I) or comes and re.match(FIND, m["verb"], re.I)):  # «позови Милу» alone may mean anything
        return None
    if world and not comes and not re.match(rf"{FIND}|{TELL}", m["verb"], re.I):
        return None
    return {"world": world, "who": who, "why": why}


def likeness(wanted, name):
    """How well what they call a world fits its name, 0 to 1: «кристал парк» and [EU] Crystal Park 24/7."""
    ask, words = [letters.plain(w) for w in re.findall(r"\w+", wanted)], [letters.plain(w) for w in re.findall(r"\w+", re.sub(r"<[^>]*>", "", name or ""))]
    like = lambda a, b: difflib.SequenceMatcher(None, a, b).ratio()
    if not (ask := [w for w in ask if w]):
        return 0
    if "".join(ask) in "".join(words):
        return 1
    n = len(ask)  # word by word: Crystal Cave is no Crystal Park
    each = [[like(a, b) for a, b in zip(ask, words[i:i + n])] for i in range(len(words) - n + 1)]
    return max([sum(x) / n for x in each if min(x) >= .5] + [like("".join(ask), "".join(words[i:i + 2])) - .15 for i in range(len(words) - 1) if n == 1], default=0)


def bare_name(x):
    return re.sub(r"<[^>]*>", "", str(x or "")).strip()[:60]


class Trip:
    """One way there and back. step() is called every second or so by keeper.py; it is over when done is true."""

    def __init__(self, keeper, wish, lang="ru"):
        self.k, self.wish, self.lang, self.who = keeper, wish, lang, wish["who"]
        self.stage, self.since, self.done, self.world, self.id = self.begin, keeper.clock(), False, "", None

    def say(self, what, lang=None, **more):
        text = SAYS[lang or self.lang][what].format(**{"who": self.who, "world": self.world, **more})
        return character.me.gender(text) if (lang or self.lang) == "ru" and not more else text  # more: words of others are in it

    def next(self, stage):
        self.stage, self.since = stage, self.k.clock()

    def waited(self):
        return self.k.clock() - self.since

    def step(self):
        if not self.done:
            self.stage()

    def people(self, users):
        """Which of them is meant: {id, name} or None."""
        here = {u["id"]: bare_name(u.get("name")) for u in users if (u.get("id") or "").startswith("U-") and u["id"] != self.k.host and not u.get("isLocal")}
        known = rights.known(self.k.home)
        those = rights.find(self.who, {i: (n, {n, *known.get(i, ("", ()))[1]}) for i, n in here.items()})
        return {"id": those[0][0], "name": those[0][1]} if those else None

    def front(self):
        """(the world he is in, whether it is his own, the users there)"""
        info = self.k.ask("session_info") or {}
        name = info.get("focusedWorld")
        own = any(w.get("isAuthority") for w in info.get("worlds") or () if w["name"] == name)
        return name, own, (self.k.ask("users", world=name) or {}).get("users", ()) if name else ()

    # the way

    def begin(self):
        name, self.own, users = self.front()
        self.origin = name if self.k.with_host() else ""  # where the host waits
        self.world = bare_name(name)
        if x := self.people(users):  # in this very world
            self.id, self.who, self.stays = x["id"], x["name"], True
            return self.next(self.speak)
        self.stays = False
        got = self.k.ask("session_find", _limit=30)
        if not got or not isinstance(got.get("sessions"), list):
            return self.end("old", False)
        those = got["sessions"]
        if self.wish["world"]:
            fits = [(likeness(self.wish["world"], s["name"]), s) for s in those]
            best = max((f for f, _ in fits), default=0)
            those = [s for f, s in fits if f >= .6 and f > best - .05]
            if not those:
                self.world = self.wish["world"]
                return self.end("no world", False, self.wish["world"])
        s, x = next(((s, x) for s in those if (x := self.people(s.get("users") or ()))), (None, None))
        if not s:
            if not self.wish["world"]:
                return self.end("nowhere", False)
            s = max(those, key=lambda s: s.get("count") or 0)  # the list may be behind: he goes and looks
        self.world, self.full = bare_name(s["name"]), s["name"]
        if s.get("most") and (s.get("count") or 0) >= s["most"]:
            return self.end("full", False)
        self.k.say(f"иду в мир «{self.world}», ищу там: {self.who}")
        if not (self.k.ask("session_join", _limit=40, id=s["id"]) or {}).get("joined"):
            return self.end("closed", False)
        self.k.keep(friend=x["id"] if x else "", back=0)  # so that visit() does not take him home meanwhile
        self.from_, self.there = name, 0
        self.next(self.road)

    def road(self):
        """Until the world is open; then he looks around for the person."""
        name, _, users = self.front()
        if not name or name == self.from_ != self.full or not self.k.dressed(name):
            if self.waited() > ROAD:
                self.end("closed", name != self.from_)
            return
        self.there = self.there or self.k.clock()
        if x := self.people(users):
            self.id, self.who = x["id"], x["name"]
            self.k.keep(friend=self.id)
            return self.next(self.speak)
        if self.k.clock() - self.there > LOOKS:
            self.end("absent", True)

    def speak(self):
        (self.k.home / ANSWER).unlink(missing_ok=True)
        name, _, _ = self.front()
        words = {lang: self.say("call", lang, host="{host}", where=self.say_where(lang), why=SAYS[lang]["why"].format(self.wish["why"]) if self.wish["why"] else "") for lang in SAYS}
        if self.k.lend({"world": name, "to": self.id, "say": words}):
            self.k.say(f"передаю: {self.who}")
            return self.next(self.listen)
        if self.waited() > SETTLE:
            self.end("mute", not self.stays)

    def say_where(self, lang):
        return "" if self.stays or not self.origin else SAYS[lang]["where"].format(bare_name(self.origin))

    def listen(self):
        """For the answer; or they have gone already, most likely to the host."""
        file = self.k.home / ANSWER
        if file.exists():
            said = file.read_text()[:300]
            file.unlink()
            return self.end("said here" if self.stays else "said", not self.stays, more=("answer", said))
        if self.waited() > WAIT:
            self.end("said here" if self.stays else "said", not self.stays, more=("silent", ""))

    def end(self, what, travels, *words, more=None):
        """Back to the host, with the news. travels: he is somewhere else now."""
        k = self.k
        self.text = SAYS[self.lang][what].format(*words) if words else self.say(what)
        if more:
            self.text += SAYS[self.lang][more[0]].format(more[1])
        k.say("поручение: " + self.text)
        k.report, k.report_lang = self.text + (SAYS[self.lang]["back"] if travels else ""), self.lang  # said aloud once he stands before the host, see Keeper.to_host()
        self.next(self.tell)
        if not travels:
            return k.to_host() if k.with_host() else None
        k.keep(friend="")
        k.coming = k.clock()
        if self.origin and self.own:  # the host waits in his own world
            k.ask("contact_leave", world=self.origin)
        elif not (k.ask("contact_join", user=k.host) or {}).get("joined"):
            k.coming = 0

    def tell(self):
        """Until the host has heard it; if they cannot, it goes into the Contacts tab."""
        if self.k.report and self.waited() <= (RETURN if self.k.coming else 5):
            return
        if self.k.report:
            self.k.report = ""
            self.k.chat.tell(self.text)
        self.done = True
