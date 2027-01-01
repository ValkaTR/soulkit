"""Gravity as Newton has it, for a body the program has built: let go in the air she falls, thrown she flies along a parabola, and she comes to rest on her feet.

Resonite itself lets things hang where they are let go, and only gives users weight. So the program watches her slot. While a hand holds her it notes how fast she is moved, and when the hand opens it goes on with that speed:
v += g t, position += v t, sixty times a second, with rays for the ground and the walls. She bounces a little, turns upright on the way, and runs with her legs in the air when it is high.
Nothing falls where no ground is found below, and whoever falls out of the world is put back to where she last stood. What is meant to hang stays: in a hand, in a seat, inside of another thing.
How strong it is can be told by the host, «лунная гравитация», and is kept in gravity.json of the character."""
import json, math, pathlib, random, re, threading, time

from trouble import trouble
from turntable import turned, turning

EARTH = 9.81
WHERE = {"earth": EARTH, "moon": 1.62, "mars": 3.71, "jupiter": 24.79, "none": 0.}  # metres per second per second
LOOK, HELD = .2, .03     # seconds between two looks: when she stands, and in a hand
FRAME = 1 / 60
TOUCH = .03              # metres: so near she stands
OVER, DEEP = .5, 60      # metres: a ray for the ground begins so high above her feet, and looks so deep
LOST = 40                # metres fallen without any ground: out of the world
WIDE, CHEST, TALL = .25, .6, 1.5  # her size, for walls and ceilings
JUMPS, SOAKS, RUBS = .35, 1.2, .55  # how much of the speed is left after the floor; slower than this she does not bounce; what the floor leaves of the speed along it
FASTEST, STILL = 14, .6  # metres a second: no hand throws harder; slower is no throw
RECENT = .15             # seconds of the way of the hand that make the throw
HIGH, WHEE = 1, 3        # metres: from here on her legs run in the air, and she cries out
AGAIN, NEWS = 60, 180    # seconds between two cries; and as long she remembers the fall for an answer

ABOUT = r"(?:гравитац\w*|притяжени\w*|невесомост\w*|gravity|weightless\w*)"
DO = r"(?:включи|выключи|отключи|убери|верни|сделай|поставь|установи|давай|хочу|turn|switch|set|make|disable|enable|give|restore|let['’]?s have|i want)\w*"
ORDER = re.compile(rf"\b{DO}\b[^.?!]{{0,40}}{ABOUT}|^\W*(?:\w+, ?)?(?:(?:лунн|марсиан|земн|обычн|нормальн)\w* гравитация|невесомость|(?:moon|mars|earth|normal|zero) gravity)\W*$", re.I)
KINDS = (("none", r"\b(?:выключи|отключи|убери)\w*\b[^.?!]{0,30}(?:гравитац|притяж)|(?<!выключи )(?<!отключи )(?<!убери )невесомост|\bнулев\w+ |\b(?:turn|switch)\b[^.?!]{0,20}\boff\b|\bdisable|\bzero[- ]|\bno gravity|weightless"), ("moon", r"\bлун\w+|\bmoon|\blunar"), ("mars", r"\bмарс\w*|\bmars|\bmartian"),
         ("jupiter", r"\bюпитер\w*|\bjupiter|\bjovian"), ("earth", r""))
TELLS = re.compile(rf"{ABOUT}|\b(?:упал\w*|уронил\w*|падал\w*|падаешь|бросил\w*|кинул\w*|швырнул\w*|летал\w*|полёт|приземлил\w*|ушиб\w*|ударил\w*|fell|fall(?:ing)?|dropped|threw|thrown|landed|flew|flying)\b", re.I)
CRIES = {"ru": ("Уиии!", "Лечу-у-у!", "Ой-ой-ой!"), "en": ("Wheee!", "I'm flyiiing!", "Whoa-oa-oa!")}
NAMES = {"ru": {"earth": "обычная, земная: 9,81 м/с²", "moon": "лунная: 1,62 м/с²", "mars": "марсианская: 3,71 м/с²", "jupiter": "как на Юпитере: 24,8 м/с²", "none": "выключена, ты висишь там, где тебя отпустят"},
         "en": {"earth": "the usual one of the Earth: 9.81 m/s²", "moon": "that of the Moon: 1.62 m/s²", "mars": "that of Mars: 3.71 m/s²", "jupiter": "as on Jupiter: 24.8 m/s²", "none": "switched off, you hang where somebody lets go of you"}}


def wanted(text):
    """Which gravity these words ask for, a key of WHERE, or None."""
    if len(text or "") > 120 or not ORDER.search(text) or re.search(r"\b(?:не (?:надо|нужно)|don['’]?t)\b|^\W*(?:\w+, )?(?:почему|зачем|как|what|why|how)\b", text, re.I):
        return None
    return next(k for k, r in KINDS if re.search(r, text, re.I))


def xyz(x, y, z):
    return {"x": x, "y": y, "z": z}


def upright(q):
    """The same way she looks, but standing."""
    a = turned(q, xyz(0, 0, 1))
    if math.hypot(a["x"], a["z"]) < .2:  # on her back or on her face
        a = turned(q, xyz(0, 1 if a["y"] < 0 else -1, 0))
    half = math.atan2(a["x"], a["z"]) / 2
    return {**xyz(0, math.sin(half), 0), "w": math.cos(half)}


class Gravity:
    def __init__(self, w, root, her, home, lock=None, busy=lambda: False, legs=lambda on: None, cry=lambda: None):
        """root: her slot; her: its name; lock: held by whatever else moves her; busy: whether she must be left alone just now; legs(on): they run; cry(): she falls from high up."""
        self.w, self.root, self.her, self.lock, self.busy, self.legs, self.cry = w, root, her, lock or threading.RLock(), busy, legs, cry
        self.file, self.closed = pathlib.Path(home) / "gravity.json", False
        self.hung = None, False   # what she hangs in, and whether that holds her
        self.way = []             # [(when, where)] while a hand holds her
        self.was = self.stood = None  # where she was at the last look; where she last stood on the ground
        self.fell, self.cried = None, 0  # the last fall: {"at", "metres", "thrown", "lost"}
        try:
            self.kind = json.loads(self.file.read_text())["kind"]
            assert self.kind in WHERE
        except (OSError, ValueError, KeyError, TypeError, AssertionError):
            self.kind = "earth"

    def turn(self, kind):
        self.kind = kind
        new = self.file.with_suffix(".tmp")
        new.write_text(json.dumps({"kind": kind}) + "\n")
        new.replace(self.file)
        print("гравитация:", f"{WHERE[kind]} м/с²", flush=True)

    def told(self, text, host, lang):
        """For her answer: what these words have changed, or what has just happened to her. "" if neither matters."""
        ru, name = lang != "en", NAMES["en" if lang == "en" else "ru"]
        if kind := wanted(text):
            if not host:
                return "Просят поменять гравитацию, но это решает только хост. Скажи об этом мягко.\n" if ru else "They ask for another gravity, but only the host decides that. Say so gently.\n"
            self.turn(kind)
            return (f"Программа только что поменяла гравитацию, которая действует на тебя: теперь она {name[kind]}. Скажи об этом одной короткой живой фразой.\n" if ru else
                    f"The program has just changed the gravity that acts on you: now it is {name[kind]}. Say so in one short lively sentence.\n")
        out, f = "", self.fell
        if f and time.time() - f["at"] < NEWS:
            self.fell = None
            m = f"{f['metres']:.1f}".replace(".", "," if ru else ".")
            out = ((f"Только что тебя {'бросили: полёт по дуге, приземление' if f['thrown'] else 'отпустили в воздухе: падение'} примерно с высоты {m} м. " + ("Ты летишь за край мира, но программа тут же вернула тебя на место. " if f["lost"] else "Ты стоишь на лапках, тебе не больно. ") + "Можешь пошутить об этом, если к слову; главное, ответь на сообщение.\n") if ru else
                   (f"Just now somebody {'threw you, and you flew along an arc' if f['thrown'] else 'let go of you in the air, and you fell'} from a height of about {m} m. " + ("You flew over the edge of the world, and the program has put you back. " if f["lost"] else "You landed on your paws, it does not hurt. ") + "You may joke about it if it fits; above all answer the message.\n"))
        if TELLS.search(text or ""):
            out += f"На тебя действует гравитация, {name[self.kind]}. Менять её может только хост, словами.\n" if ru else f"Gravity acts on you, {name[self.kind]}. Only the host can change it, by words.\n"
        return out

    def batch(self, *ops):
        out = self.w.call("run_batch", ops=[{"tool": t, "args": a} for t, a in ops])["results"]
        for x in out:
            if x.get("result") is None:
                raise KeyError(str(x)[:200])
        return [x["result"] for x in out]

    def where(self):
        """(what she hangs in, her place and turn in the world)"""
        s, t = self.batch(("get_slot", {"id": self.root, "depth": 0}), ("get_slot_transform", {"id": self.root}))
        return s["parent"], t["global"]

    def holds(self, slot):
        """Whether this is no place to fall from: a hand, a seat, or the inside of a thing."""
        if self.hung[0] != slot:
            i, held = slot, False
            for _ in range(40):
                s = self.w.call("get_slot", id=i, depth=0)
                if not s.get("parent"):
                    break  # the root of the world
                if s.get("name") == "Holder" or (s.get("name") or "").startswith("User ") or any(c["type"] in ("Grabbable", "AvatarAnchor", "ObjectRoot") for c in s.get("components") or ()):
                    held = True
                    break
                i = s["parent"]
            self.hung = slot, held
        return self.hung[1]

    def solid(self, hits, up):
        """The first thing in the way that is neither she nor somebody else. up: only what one can stand on, or else only walls."""
        for h in hits:
            p = h.get("path", "")
            if "/User " in p or f"/{self.her}/" in p + "/" or f"/{self.her}: " in p and "pedestal" not in p:
                continue
            if (h["normal"]["y"] > .6) == up:
                return h
        return None

    def ray(self, p, up, way, far):
        return "raycast", {"origin": {**p, "y": p["y"] + up}, "direction": way, "maxDistance": far}

    def below(self, p):
        """How high the ground is under her feet, or None."""
        h = self.solid(self.batch(self.ray(p, OVER, xyz(0, -1, 0), DEEP + OVER))[0]["hits"], True)
        return h and h["point"]["y"]

    def step(self):
        """One look. Returns how long to wait for the next."""
        slot, t = self.where()
        p, now = t["position"], time.monotonic()
        if self.holds(slot):
            self.way = [x for x in self.way if now - x[0] < RECENT] + [(now, p)]
            self.was = None
            return HELD
        let_go, self.way = self.way, []
        before, self.was = self.was, p
        if not WHERE[self.kind] or self.busy():
            return LOOK
        if not let_go and (not before or math.dist(before.values(), p.values()) > .01):
            return LOOK  # she walks, or has only just come
        v = self.thrown(let_go)
        floor = self.below(p)
        if not any(v.values()):
            if floor is None:
                return LOOK  # nothing to fall on
            if abs(p["y"] - floor) <= TOUCH or not let_go and p["y"] < floor:
                self.stood = p
                return LOOK
        if not self.lock.acquire(blocking=False):
            return LOOK
        try:
            self.fall(slot, t, v, floor)
        finally:
            self.lock.release()
        self.was = None
        return LOOK

    @staticmethod
    def thrown(way):
        if len(way) < 2 or way[-1][0] - way[0][0] < .02:
            return xyz(0, 0, 0)
        (a, p), (b, q) = way[0], way[-1]
        v = {k: (q[k] - p[k]) / (b - a) for k in "xyz"}
        fast = math.hypot(*v.values())
        return xyz(0, 0, 0) if fast < STILL else {k: x * min(1, FASTEST / fast) for k, x in v.items()}

    def fall(self, slot, t, v, floor):
        g, size, p, v = WHERE[self.kind], abs(t["scale"]["y"]), dict(t["position"]), dict(v)
        begin = last = time.monotonic()
        top, low, thrown, lost, runs = p["y"], p["y"], any(v.values()), False, False
        stands, first = upright(t["rotation"]), t["rotation"]
        high = p["y"] - floor if floor is not None else DEEP
        if high > WHEE * size and time.time() - self.cried > AGAIN:
            self.cried = time.time()
            self.cry()
        try:
            if high > HIGH * size:
                runs = True
                self.legs(True)
            while not self.closed:
                now = time.monotonic()
                dt, last = min(.05, now - last), now
                v["y"] -= g * dt
                along = math.hypot(v["x"], v["z"])
                rays = [self.ray(p, OVER * size, xyz(0, -1, 0), OVER * size + max(0, -v["y"] * dt) + .01)]
                if along > .05:
                    rays.append(self.ray(p, CHEST * size, xyz(v["x"] / along, 0, v["z"] / along), along * dt + WIDE * size))
                if v["y"] > 0:
                    rays.append(self.ray(p, CHEST * size, xyz(0, 1, 0), (TALL - CHEST) * size + v["y"] * dt))
                s, here, ground, *more = self.batch(("get_slot", {"id": self.root, "depth": 0}), ("get_slot_transform", {"id": self.root}), *rays)
                if s["parent"] != slot or math.dist(here["global"]["position"].values(), p.values()) > .1 and now > begin + .1:
                    return  # caught, or moved by something else
                if along > .05 and (h := self.solid(more.pop(0)["hits"], False)):  # a wall: away from it, slower
                    n = h["normal"]
                    flat = math.hypot(n["x"], n["z"])
                    if flat > .3 and (into := (v["x"] * n["x"] + v["z"] * n["z"]) / flat) < 0:
                        for k in "xz":
                            v[k] -= (1 + JUMPS) * into * n[k] / flat
                if v["y"] > 0 and more and self.solid(more[0]["hits"], False):  # the ceiling
                    v["y"] = 0
                new = {k: p[k] + v[k] * dt for k in "xyz"}
                h, ends = self.solid(ground["hits"], True), False
                if h and v["y"] <= 0 and new["y"] <= h["point"]["y"]:
                    new["y"], hit = h["point"]["y"], -v["y"]
                    if hit > SOAKS:
                        v = {"x": v["x"] * RUBS, "y": hit * JUMPS, "z": v["z"] * RUBS}
                    else:
                        v = {"x": v["x"] * .9, "y": 0, "z": v["z"] * .9}  # she slides
                        ends = math.hypot(v["x"], v["z"]) < .3
                p = new
                top, low = max(top, p["y"]), min(low, p["y"])
                if not h and p["y"] < top - LOST:
                    lost = True
                    p = dict(self.stood or t["position"])
                    ends = True
                k = min(1, (now - begin) / .35)
                self.w.call("update_slot", id=self.root, position=p, rotation=turning(first, stands, k * k * (3 - 2 * k)) if not ends else stands)
                if ends:
                    if top - low > HIGH * .5 or thrown:
                        self.fell = {"at": time.time(), "metres": top - low, "thrown": thrown, "lost": lost}
                        print(f"гравитация: {'бросок' if thrown else 'падение'}, {top - low:.1f} м, {now - begin:.1f} с" + (", за край мира, вернулась" if lost else ""), flush=True)
                    self.stood = p
                    return
                time.sleep(max(0, FRAME - (time.monotonic() - now)))
        finally:
            if runs:
                self.legs(False)

    def run(self):
        while not self.closed:
            try:
                wait = self.step()
            except Exception as e:
                if getattr(self.w, "lost", None):
                    return
                trouble("гравитация:", e, 300)
                wait = 3
            time.sleep(wait)

    def start(self):
        threading.Thread(target=self.run, daemon=True).start()
        return self
