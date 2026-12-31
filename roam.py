"""Freedom: a character with "roam": true in config.json teleports by itself, when it wants to, inside the world it is in.

To greet somebody who has just come and stands there alone; to where people are, when nobody has been around for a while; for a walk to a place it knows; away from somebody it takes a break from, see limits.py. From a visit and a walk it comes back by itself.
The program says when there is a reason and whether it is polite to go (choose() below, looks only); the mind decides whether it wants to, and what it says (ASK). Two things are not asked: coming back, and getting away from somebody cruel.
It never leaves in the middle of a talk, a game or a lesson, nor somebody who is unwell. Whoever says «никуда не уходи» keeps it here, the host for as long as he likes; who has called it to a place finds it there for a while."""
import math, random, re, time
import character, crowd

LOOK = 10            # seconds between two looks
QUIET = 60           # seconds without a word to it before it may go
FRESH, SETTLED = 15 * 60, 15  # seconds: so long somebody counts as new, for a large world takes long to load; so long they may look around first
NEAR, FAR = 12, 15   # metres: so near is company; so far is worth a jump
LONELY = 3 * 60      # seconds without company before it goes to the others
VISIT, WALK = 4 * 60, 3 * 60  # seconds without a word after which a visit is over; how long a walk is
JOIN, STROLL = 10 * 60, 20 * 60  # seconds between two jumps of a kind
BORED = 15 * 60      # seconds of silence among people before a walk
STAYS = 10 * 60      # seconds it stays where somebody has put it
IDLE, VISITS = 3 * 60, 7 * 60  # seconds of silence before it goes to see other people; between two such visits
DWELL = 12 * 60      # seconds of silence among people who could still say something
CRUEL, HOPS = 8, 3   # metres from somebody it rests from; so many times it gets away from them
AHEAD = 2.8          # metres in front of a guest, who may be frightened by a flash nearer than that

STAY = re.compile(r"(?<!не )\b(?:никуда не (?:уходи|прыгай|телепортируйся|исчезай|убегай)|не (?:уходи|убегай|исчезай)(?: (?:никуда|отсюда|от (?:меня|нас)))?\W*$|(?:стой|побудь|оставайся|останься|посиди|будь|жди)(?: (?:пока|лучше|меня))? (?:здесь|тут|рядом|со мной|с нами|на месте|возле меня))\b", re.I)
# what it says of itself in a talk: «прогуляюсь по ангару», "I'll go for a walk". Not what it does later, or if
VOW = re.compile(r"(?<!не )\b(?:(?:пойду|пошла|пош[её]л|иду|схожу|отправляюсь|отправлюсь|ухожу|сбегаю|загляну|заскочу|телепортируюсь|перемещусь|(?P<walk>(?:прогуляюсь|погуляю)|пройдусь|пробегусь))|(?:i'?ll|i will|i'?m|i am|let me)(?: just| now)? (?:go|going|off|head|heading|teleport|teleporting|take|taking|walk|stroll|wander)(?:ing)?)\b", re.I)
STROLLS = re.compile(r"\b(?:гулять|погулять|погуляю|прогуляюсь|прогуляться|пройтись|на прогулку|for a (?:walk|stroll)|a walk|a stroll|wander|exploring)\b", re.I)
LATER = re.compile(r"\b(?:если|когда|потом|позже|завтра|вечером|скоро|однажды|бы|с тобой|с вами|if|when|later|tomorrow|soon|some day|would|with you)\b", re.I)
SOON, VOWED = 30, 4 * 60  # seconds: within so many it does what it has said; after so many it is forgotten
FREE = re.compile(r"\b(?:можешь (?:идти|уходить|гулять|прыгать|погулять|телепортироваться)|(?:иди|пойди|сходи) (?:по)?гуля(?:й|ть)|погуляй|гуляй|ты (?:снова |теперь |опять )?свобод(?:ен|на)|прыгай,? куда хочешь)\b", re.I)
ASK = """[Это не сообщение, а то, что происходит] {what} Ты свободна и решаешь сама. Телепортирует тебя программа. Ответь ровно строками:
Решение: хочу или не хочу
{where}{here}Там: {there}
После «Здесь» и «Там» пиши сами слова, которые произносишь вслух: по одному короткому предложению, по-своему. Не выдумывай того, чего здесь не сказано."""
BACK = "[Это не сообщение, а то, что происходит] {what} Ты уже на месте. Скажи вслух одну короткую фразу по-своему, что ты снова здесь. Не выдумывай того, чего здесь не сказано."
WANTS = re.compile(r"(?<!не )\b(?:хочу|(?:по|подо|при|за)?йду|иду|идём|схожу|прогуляюсь|погуляю|телепортируюсь|отправляюсь|согла(?:сен|сна))\b|^\W*да\b", re.I)
LINES = "Решение", "Куда", "Здесь", "Там"
NO = re.compile(r"^\W*(?:нет|никого|—|-)?\W*$", re.I)
CARD = " Ты свободна: в тихую минуту ты иногда сама телепортируешься, встретить новичка, к людям или погулять. Это делает программа, когда разговор уже кончился, а если сама скажешь в разговоре, что идёшь погулять или к месту, которое знаешь, программа через несколько секунд и правда перенесёт тебя туда. Говори так, только если хочешь."


def far(a, b):
    return math.dist([a[k] for k in "xyz"], [b[k] for k in "xyz"])


def groups(folk):
    """People who stand together, the largest group first: [[one of folk]]."""
    left, out = list(folk), []
    while left:
        now = [left.pop(0)]
        for a in now:  # grows while it is gone through
            for b in [b for b in left if b["part"] == a["part"] and far(a["pos"], b["pos"]) <= NEAR]:
                now.append(b)
                left.remove(b)
        out.append(now)
    return sorted(out, key=lambda g: (-len(g), not any(p["host"] for p in g)))


def vow(said, places, find):
    """What it has just promised to do: a place it knows, "any" for a walk without a goal, or None. find: which of the places a text speaks of."""
    for s in re.split(r"(?<=[.!?…])\s+|\n", said):
        if (m := VOW.search(s)) and not s.rstrip().endswith("?") and not LATER.search(s):
            if those := find(s[m.start():], places):
                return those[0]
            if m["walk"] or STROLLS.search(s):
                return "any"
    return None


class Roam:
    def __init__(self):
        self.next = 0
        self.until = 0          # it stays until then; math.inf: until the host sets it free
        self.trip = None        # {"kind", "id": the guest, "home": where it was, "at": when}
        self.greeted = set()    # nobody is greeted twice
        self.company = time.time()  # when somebody was near for the last time
        self.last = {}          # {kind: when}
        self.visited, self.sniffed = {}, {}  # {id: when}, see crowd.pick()
        self.vowed = None       # (place or "any", when it goes, when it is forgotten)
        self.hops = {}          # {id: how many times it has got away from them}

    def heard(self, text, host, now=None):
        """«Никуда не уходи», «можешь гулять». Returns True: it stays, False: it is free, None: nothing of the kind. Others than the host keep it for a while only, and cannot undo his word."""
        now = now or time.time()
        if STAY.search(text):
            self.until = math.inf if host else max(self.until, now + STAYS)
            self.trip = self.vowed = None
            return True
        if FREE.search(text) and (host or self.until != math.inf):
            self.until = 0
            return False

    def says(self, said, places, find, now=None, chance=random.random):
        """It has said this in a talk. A walk it promises there it takes, soon. Not while it has been asked to stay."""
        now = now or time.time()
        if now >= self.until and (to := vow(said, places, find)):
            go = now + SOON * chance()
            self.vowed, self.next = (to, go, now + VOWED), min(self.next, go)
        return self.vowed

    def put(self, now=None):
        """Somebody has called it to a place: there it stays for a while, and there is nowhere to come back to."""
        self.until, self.trip, self.vowed = max(self.until, (now or time.time()) + STAYS), None, None

    def went(self, kind, id=None, home=None, now=None, blob=()):
        now = now or time.time()
        (self.sniffed if kind == "sniff" else self.visited).update({p["id"]: now for p in blob if p.get("id")})
        self.last[kind] = self.company = now
        if kind == "meet":
            self.greeted.add(id)
        if kind == "flee":
            self.hops[id] = self.hops.get(id, 0) + 1
        self.trip = {"kind": kind, "id": id, "home": self.trip["home"] if self.trip else home, "at": now} if kind in ("meet", "stroll") else None

    def choose(self, me, folk, places, talked, now=None):
        """me: where it is; folk: the others, [{"id", "name", "pos", "part": None for the part of the world it is in itself, "host", "here": at their headset, "came": when, or 0, "cruel": it takes a break from them}]; places: those it knows here, open ones; talked: when the last word was spoken to it.
        Returns None or {"kind", "to": one of folk, or a place, or "places": some to choose from, "with": how many are there}."""
        now = now or time.time()
        folk = [f for f in folk if f["pos"]]
        good = [f for f in folk if not f["cruel"] and f.get("mood") not in crowd.LET]  # whoever is busy is left in peace
        there = lambda f: f["part"] is not None or far(me, f["pos"]) > FAR
        by = [f for f in folk if f["part"] is None and far(me, f["pos"]) <= NEAR]
        if any(f["here"] and not f["cruel"] for f in by):
            self.company = now
        for bad in by:  # before all else
            if bad["cruel"] and far(me, bad["pos"]) <= CRUEL and self.hops.get(bad["id"], 0) < HOPS:
                safe = lambda x: x.get("part") is not None or far(x["pos"] if "pos" in x else x, bad["pos"]) > FAR
                if g := next((g for g in groups([f for f in good if f["here"]]) if all(safe(f) for f in g)), None):
                    return {"kind": "flee", "id": bad["id"], "to": g[0], "with": len(g)}
                if away := [p for p in places if safe(p)]:
                    return {"kind": "flee", "id": bad["id"], "to": max(away, key=lambda p: far(p, bad["pos"])), "with": 0}
        if self.vowed and now >= self.until:
            to, go, late = self.vowed
            if go <= now < late:
                self.vowed = None
                some = [p for p in ([to] if to != "any" else places) if far(me, p) > (NEAR if to != "any" else FAR)]  # it may be there already
                if some:
                    return {"kind": "stroll", "to": random.choice(some), "with": 0, "vowed": True}
            elif now >= late:
                self.vowed = None
        if now < self.until or now - talked < QUIET:
            return None
        those = next((g for g in groups([f for f in good if crowd.open_to(f)]) if len(g) > 1 or g[0]["host"]), None)
        if t := self.trip:
            guest = next((f for f in good if f["id"] == t["id"]), None)
            over = now - max(t["at"], talked) > (VISIT if t["kind"] == "meet" else WALK) or t["kind"] == "meet" and (not guest or there(guest))
            if not over:
                return None
            if those and not any(there(f) for f in those):  # the others have come here meanwhile
                self.trip = None
                return None
            return {"kind": "back", "to": those[0] if those else t["home"], "with": len(those or ()), "gone": guest is None, "met": t["kind"] == "meet"}
        for f in good:
            if crowd.open_to(f) and not f["host"] and f["id"] not in self.greeted and f["came"] and SETTLED < now - f["came"] < FRESH and there(f):
                if not any(o is not f and o["part"] == f["part"] and far(o["pos"], f["pos"]) <= FAR for o in folk):  # else the others do it
                    return {"kind": "meet", "to": f, "id": f["id"], "with": 1}
        lonely = now - self.company > LONELY
        if lonely and those and all(there(f) for f in those) and now - self.last.get("join", 0) > JOIN:
            return {"kind": "join", "to": those[0], "with": len(those)}
        if now - talked > IDLE and now - self.last.get("visit", 0) > VISITS:
            all_ = crowd.blobs(folk)
            if now - talked > DWELL or not any(crowd.among(me, g) and any(map(crowd.open_to, g)) for g in all_):
                if x := crowd.pick(all_, me, self.visited, self.sniffed, now):
                    if x[0] == "sniff":
                        return {"kind": "sniff", "to": x[1], "blob": [x[1]], "with": 0}
                    return {"kind": "visit", "to": min((p for p in x[1] if crowd.open_to(p)), key=lambda p: (not p["host"], crowd.flat(me, p["pos"]))), "blob": x[1], "with": len(x[1])}
        some = [p for p in places if far(me, p) > FAR]
        if some and (lonely and not those or now - talked > BORED) and now - self.last.get("stroll", 0) > STROLL:
            return {"kind": "stroll", "places": random.sample(some, min(4, len(some))), "with": 0}
        return None


def reason(x, part="", known=False):
    """What the mind is told. part: the name of the other part of the world; known: whether they have met before."""
    where = f" в другой части мира, «{part}»," if part else ""
    name = x["to"].get("name", "") if x.get("to") else ""
    if x["kind"] == "meet":
        return f"Твоё звериное чутьё говорит: в мир только что пришёл гость {name}. Он сейчас{where or ' далеко от тебя,'} и рядом с ним никого нет. " + ("Вы уже знакомы." if known else "Раньше вы не встречались.") + " Можно телепортироваться к нему и встретить как подобает."
    if x["kind"] == "visit":
        return ("Рядом" if not part else f"В другой части мира, «{part}»,") + (f" стоят вместе: {crowd.named(x['blob'])}." if x["with"] > 1 else f" стоит один человек, {name}.") + " Давно никто ничего тебе не говорил. Тебе может быть любопытно, кто это и о чём они. Можно подойти и встать рядом."
    if x["kind"] == "join":
        return f"Возле тебя уже давно никого нет. А{where or ' подальше отсюда'} {'сидит ' + name if x['with'] < 2 else f'собрались люди, {name} и другие'}. Можно телепортироваться к ним."
    if x["kind"] == "back":
        why = ("Ты телепортировалась встречать гостя, но " + ("он уже ушёл из этого мира" if x["gone"] else "он уже занялся своими делами") if x["met"] else "Ты погуляла") + ". "
        return why + (f"Ты возвращаешься к людям, там {name}{' и другие' if x['with'] > 1 else ''}." if x["with"] else "Ты возвращаешься на прежнее место, там сейчас никого.")
    return "Сейчас тихо, разговоров нет. Ты можешь немного погулять по местам, которые знаешь: " + "; ".join(f"«{p['place']}»" + (f" ({p['about']})" if p.get("about") else "") for p in x["places"]) + "."


def asks(x, part="", known=False, near=()):
    """near: the names of those who are there to hear a goodbye."""
    if x["kind"] == "back":
        return character.me.gender(BACK.format(what=reason(x, part, known)))
    name = x["to"].get("name", "") if x.get("to") else ""
    there = {"meet": f"поздоровайся с {name}, вы уже знакомы" if known else f"поздоровайся с {name} и назови себя", "join": f"поздоровайся с {name}", "visit": f"поздоровайся совсем коротко: {name}" + (" и остальные" if x["with"] > 1 else ""),
             "stroll": "ты уже на том месте: скажи о нём что-нибудь"}[x["kind"]]
    return character.me.gender(ASK.format(what=reason(x, part, known), where="Куда: одно место из названных, буква в букву\n" if x["kind"] == "stroll" else "", here=f"Здесь: попрощайся ненадолго с теми, кто остаётся ({', '.join(near[:3])}): ты уходишь {f'встречать гостя {name}' if x['kind'] == 'meet' else 'погулять'}\n" if near and x["kind"] not in ("join", "visit") else "", there=there))


def told(stays, host):
    """What it should know when somebody has said «никуда не уходи» or «можешь гулять»."""
    return ("Тебя просят никуда не уходить. Программа это запомнила: сама ты теперь не телепортируешься" + (f", пока {character.HOST} не скажет, что можно." if host else " минут десять.") if stays else "Тебе разрешают гулять: в тихую минуту ты снова можешь телепортироваться сама.") + " Ответь на это коротко.\n"


def answer(text, x):
    """What its mind wants: None to stay, or {"here", "there": words or "", "to"}."""
    brief = lambda w: "" if NO.match(w := w.strip(" «»\"*[]")) else " ".join(re.split(r"(?<=[.!?…])\s+", w)[:2])[:200]
    if x["kind"] == "back":
        return {"here": "", "there": brief(next(iter(text.strip().splitlines()), "")), "to": x["to"]}
    def said(name):  # one line each; a small mind forgets to begin a new one now and then
        found = re.search(rf"\b{name}\b[\s*]*:[ *]*([^\n]*?)(?=\s*\b(?:{'|'.join(LINES)})\b[\s*]*:|\n|$)", text)
        return found[1] if found else ""
    if not WANTS.search(said("Решение")):
        return None
    to = x.get("to")
    if x["kind"] == "stroll":
        goal = said("Куда").casefold()
        to = next((p for p in x["places"] if p["place"].casefold() in goal), None) or x["places"][0]
    return {"here": "" if x["kind"] == "visit" else brief(said("Здесь")), "there": brief(said("Там")) or (f"Привет, {to['name']}. Я {character.me.name}." if x["kind"] == "meet" else ""), "to": to}
