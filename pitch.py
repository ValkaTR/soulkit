"""She throws the ball herself: «сбей банки», «кинь мяч в пирамиду», «кинь мне мяч». She walks to it, takes it into her paw, steps back, turns, swings and throws.

The things are those of physics.py. How it has to fly is reckoned: from p to q in the time T the speed is (q - p) / T, and upwards g T / 2 more. Then a little is added that nobody can reckon, or she would never miss.
A user of Resonite holds the hand where the mod puts it (user_hold); her other body waves."""
import math, random, re, time

import steps
from physics import xyz
from trouble import trouble
from turntable import back, turned

BALL = r"(?:мяч\w*|шар\w*|balls?)"
AT = (("cans", r"\bбан(?:ки|ок|ку|ка|ке|кой|кам|ками|ках|оч\w+)\b|\bжестян\w*|\bcans?\b|\btins?\b"), ("pyramid", r"\bпирамид\w*|\bящик\w*|\bpyramid\w*|\bcrates?\b|\bboxes\b"), ("dominoes", r"\bдомин\w*|\bdominoe?s?\b"))
HITS = re.compile(r"\b(?:сбей\w*|сбивай\w*|сшиби\w*|выбей\w*|попади\w*|разнеси\w*|разрушь\w*|разбей\w*|сломай\w*|ломай\w*|урони\w*|повали\w*|снеси\w*|круши\w*|knock|hit|smash|topple|destroy|wreck|shoot down|break)\b", re.I)
THROWS = re.compile(rf"\b(?:кинь\w*|кидай\w*|брось\w*|бросай\w*|бросок|швырни\w*|метни\w*|запусти\w*|throw|toss|pitch|lob)\b", re.I)
ME = re.compile(r"\b(?:мне|в меня|лови\w*|поймаю|to me|at me|throw me|toss me|catch)\b", re.I)
NO = re.compile(r"\bне (?:надо|нужно|кидай|бросай|сбивай|ломай|трогай)\b|\b(?:don['’]?t|do not)\b|^\W*(?:\w+, )?(?:почему|зачем|как|why|how)\b", re.I)
SHAPE = {"cans": lambda t: t.stuff == "tin", "pyramid": lambda t: t.shape == "box" and max(t.size) < .5 and t.stuff != "bone", "dominoes": lambda t: t.stuff == "bone"}
SETS = {"me": "дай мяч", "cans": "поставь банки", "pyramid": "построй пирамиду", "dominoes": "расставь домино"}  # what has to be there, as physics.wanted() understands it
FAST, SOFT = 9.5, 5.0       # metres a second over the ground: at things, and to somebody
OFF = .03                   # so many metres beside the aim, for every metre of the way
FROM, SHORT = 2.6, .5       # metres: from there she throws; so far from the ball she stops to take it
UP, TOGETHER = .3, 1.2      # metres: so far above the floor a tin still stands on something; so close to each other they are one target
FLIES, MOVED = 2.2, .2      # seconds until it is over; metres by which a thing has been hit
# where a user's hand goes, for somebody 1.6 m high
DOWN = {"at": {"aside": .18, "up": -1.05, "ahead": .42}, "fingers": {"up": -.9, "ahead": .45}, "back": {"aside": 1}}
CARRY = {"at": {"aside": .2, "up": -.5, "ahead": .34}, "fingers": {"up": .2, "ahead": 1}, "back": {"aside": 1}}
BACK = {"at": {"aside": .3, "up": .1, "ahead": -.16}, "fingers": {"up": .9, "ahead": -.35}, "back": {"aside": 1}}
FORTH = {"at": {"aside": .08, "up": -.02, "ahead": .62}, "fingers": {"up": .1, "ahead": 1}, "back": {"aside": 1}}

TOLD = {"ru": {"things": "Тебя просят сбить вещи мячом, и ты уже это делаешь: идёшь к мячу, берёшь его в лапу, целишься и бросаешь. Чем кончится, ещё не известно. Скажи об этом одной короткой азартной фразой.\n",
               "me": "Тебя просят кинуть мяч, и ты уже это делаешь: берёшь его в лапу и бросаешь собеседнику. Скажи об этом одной короткой весёлой фразой.\n"},
        "en": {"things": "They ask you to knock the things down with a ball, and you are at it already: you walk to the ball, take it in your paw, aim and throw. How it ends is not known yet. Say so in one short keen sentence.\n",
               "me": "They ask you for a throw, and you are at it already: you take the ball in your paw and throw it to them. Say so in one short merry sentence.\n"}}
SAYS = {"ru": {"hit": "Бах! Минус {n}!", "all": "БАХ! Все до одной!", "miss": "Мимо! Ещё раз!", "no": "Не дотянуться до мяча.", "catch": "Лови!"},
        "en": {"hit": "Bang! {n} down!", "all": "BANG! Every single one!", "miss": "Missed! Once more!", "no": "I cannot reach the ball.", "catch": "Catch!"}}


def asked(text):
    """What these words want her to throw at: "cans", "pyramid", "dominoes", "me", or None."""
    t = text or ""
    if not t or len(t) > 120 or NO.search(t):
        return None
    at = next((k for k, r in AT if re.search(r, t, re.I)), None)
    if at:
        return at if HITS.search(t) or THROWS.search(t) else None
    return "me" if THROWS.search(t) and re.search(BALL, t, re.I) and ME.search(t) else None


def flight(p, q, fast, g):
    """The speed with which something thrown from p comes to q."""
    far = math.hypot(q["x"] - p["x"], q["z"] - p["z"])
    T = max(.12, far / fast)
    return {"x": (q["x"] - p["x"]) / T, "y": (q["y"] - p["y"]) / T + g * T / 2, "z": (q["z"] - p["z"]) / T}


def flat(a, b):
    return math.hypot(a["x"] - b["x"], a["z"] - b["z"])


def beside(a, b, far):
    """On the line from b to a, so far from b."""
    d = max(flat(a, b), .01)
    return {"x": b["x"] + (a["x"] - b["x"]) * far / d, "y": a["y"], "z": b["z"] + (a["z"] - b["z"]) * far / d}


class Pitch:
    def __init__(self, w, things, body, stand, chance=random):
        """things: physics.Physics; body: avatar.Avatar or body.Body; stand(): the slot that says where she stands."""
        self.w, self.things, self.body, self.stand, self.chance = w, things, body, stand, chance

    def feet(self):
        return self.w.call("get_slot_transform", id=self.stand())["global"]

    def hand(self, side, pose=None):
        """Holds the paw of a user there, or lets it hang."""
        if self.body.user:
            self.w.call("user_hold", side=side, **(pose or {"stop": True}))

    def targets(self, at):
        return [t for t in self.things.things.values() if SHAPE[at](t) and not t.held and not t.fading]

    def aims(self, at):
        """What is worth a throw: tins that still stand up there, dominoes that have not fallen, close together. What lies about on the floor counts only when nothing else is left, and then the nearest."""
        all_ = self.targets(at)
        if at == "pyramid" or not all_:
            return all_
        low, me = min(t.home["y"] for t in self.things.things.values()), self.feet()["position"]
        up = [t for t in all_ if (t.p["y"] > low + UP if at == "cans" else t.p["y"] > t.home["y"] - .04)]
        first = min(up or all_, key=lambda t: flat(t.p, me))
        return [t for t in up if at == "dominoes" or math.dist(t.p.values(), first.p.values()) < TOGETHER] or [first]

    def ball(self, at):
        """The ball she takes: the nearest that nobody has, for a pyramid rather the iron one."""
        me = self.feet()["position"]
        return min((t for t in self.things.things.values() if t.shape == "ball" and not t.held and not t.fading), key=lambda t: flat(t.p, me) + (0 if (t.stuff == "iron") == (at == "pyramid") else 50), default=None)

    def walk(self, to, stop):
        """Returns whether she is there, or near enough."""
        me = self.feet()["position"]
        if flat(me, to) < .25:
            return True
        way = steps.way(self.w.call, me, {**to, "y": me["y"]})
        return bool(way) and steps.go(self.w, self.body, self.stand(), me, way, stop, steps.SPEED) in ("there", "stuck") and not stop()

    def palm(self, wrist, r):
        """(where a ball lies in this paw, seen from its slot; how large that slot is)."""
        o = self.w.call("get_slot_transform", id=wrist)["global"]
        kids = self.w.call("ls", id=wrist).get("children", ())[:6]
        spots = [self.w.call("get_slot_transform", id=c["id"])["global"]["position"] for c in kids]
        d = {k: sum(s[k] - o["position"][k] for s in spots) / len(spots) if spots else 0 for k in "xyz"}
        long, size = math.hypot(*d.values()), abs(o["scale"]["x"]) or 1
        d = {k: x / long * (r + .05) for k, x in d.items()} if long > .01 else xyz(0, -r - .03, 0)
        return turned(back(o["rotation"]), {k: x / size for k, x in d.items()}), size

    def look(self, at):
        here = self.feet()
        self.body.face(here["position"], at, here["rotation"])

    def throw(self, at, side, head, stop=lambda: False, say=lambda key, n=0: None):
        """The whole of it; slow. at: see asked(); head(): where the head of the asker is now. Returns how many things were hit, or None if nothing was thrown."""
        ball = self.ball(at)
        wrist = self.body.slots.get("Left wrist" if side == steps.LEFT else "Right wrist")
        if not ball or not wrist:
            say("no")
            return None
        aimed = self.aims(at) if at != "me" else []
        middle = lambda: (lambda all_: {k: sum(t.p[k] for t in all_) / len(all_) for k in "xyz"} if all_ else None)(aimed) if at != "me" else head()
        try:
            if not (goal := middle()) or not self.walk(beside(self.feet()["position"], ball.p, SHORT), stop):
                say("no")
                return None
            self.look(ball.p)
            self.hand(side, DOWN)
            time.sleep(.6)
            palm, size = self.palm(wrist, max(ball.size))
            if stop() or not self.things.carry(ball, wrist, palm, size):
                return None
            self.hand(side, CARRY)
            me = self.feet()["position"]
            if at != "me" and abs(flat(me, goal) - FROM) > .4:  # not from too near: that would be no art
                for line in (me, head() or me):
                    if flat(line, goal) > .3 and self.walk(beside(line, goal, FROM), stop):
                        break
            self.look(goal := middle() or goal)
            time.sleep(.9)
            if stop():
                self.things.let_go(ball, lambda p: xyz(0, -.1, 0))
                return None
            if at == "me":
                say("catch")
            self.hand(side, BACK)
            time.sleep(.5)
            if not self.body.user:
                self.body.wave(side, 1.2)
                time.sleep(.35)
            self.hand(side, FORTH)
            time.sleep(.22)
            goal = middle() or goal
            before = {t.twin: dict(t.p) for t in aimed if not t.held} if at != "me" else {}
            def aim(p):
                off = OFF * flat(p, goal)
                q = {k: goal[k] + self.chance.gauss(0, off * (.6 if k == "y" else 1)) - (.35 if at == "me" and k == "y" else 0) for k in "xyz"}
                return flight(p, q, SOFT if at == "me" else FAST, self.things.strength())
            if not self.things.let_go(ball, aim):
                return None
            time.sleep(.35)
            self.hand(side)
            if at == "me":
                return 0
            time.sleep(FLIES)
            now = self.things.things
            n = sum(i not in now or math.dist(now[i].p.values(), p.values()) > MOVED for i, p in before.items())
            print(f"бросок: {at}, задето {n} из {len(before)}", flush=True)
            say("all" if n and n == len(before) else "hit" if n else "miss", n)
            return n
        finally:
            if ball.carried:
                self.things.let_go(ball, lambda p: xyz(0, -.1, 0))
            self.hand(side)
