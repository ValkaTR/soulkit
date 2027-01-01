"""Things with weight: tins to knock over, a pyramid of crates, dominoes, balls. Ask her for them, «поставь банки», and take them in the hand, throw them, walk into them.

Resonite has colliders but no solid bodies that fall, roll and push each other. Here Newton Dynamics 4 does that (Julio Jerez, zlib licence; newton/): a small world of its own beside the real one,
where the ground is measured by rays and every thing has a twin. Forty-five times a second the twins are reckoned, and what has moved is moved in the world.
What is moved is the frame of a thing, an empty slot, and never the thing itself: a hand takes the thing out of its frame, and a picture that comes too late moves nothing but the empty frame.
A thing in somebody's hand follows the hand there, and pushes others; let go, it flies on as fast as the hand was. People push with their bodies.
The library is built once, by newton/build.sh, when somebody first asks. All things are hers and not persistent: they are gone with «убери», when she sleeps, or by themselves when they are done with, see fading.py."""
import ctypes, hashlib, math, os, pathlib, random, re, subprocess, threading, time

import fading, shots
from trouble import trouble
from turntable import back, times, turned

HERE = pathlib.Path(__file__).resolve().parent
SHARED = pathlib.Path(os.environ.get("XDG_DATA_HOME") or pathlib.Path.home() / ".local/share") / "soulkit/newton"
FRAME = 1 / 45                 # seconds between two pictures
IDLE = .1                      # when everything lies still: how often the hands are looked at
MOST = 90                      # things at the same time; the oldest set makes room
TILE, CELL = 6., .25           # metres: the ground is measured in squares of this size, and that finely
ABOVE, DEEP = 2.2, 30          # from so high above a thing the ground is looked for, and so deep
ABYSS = 60                     # where no ground is, it is so far down
STALE = 20                     # seconds: older ground is measured anew when something has been moved there
LOST = 25                      # metres below its place a thing is gone
FASTEST, RECENT = 16, .12      # no hand throws faster, metres a second; seconds of its way that make the throw
WEIGHT = 900                   # kilogrammes: people are not pushed by things
NEAR = 8                       # metres: people further from all things push nothing
THIN = .06                     # metres: what is thinner can slip through the floor between two pictures, see caught()
LONELY = 900                   # seconds without a touch until it is all cleared away
SHOTS, LOUD = 5, 6             # knocks that can sound at once, and how fast one must be to be heard in full
KINDS = {"box": 0, "tin": 1, "ball": 2}

THINGS = (("dominoes", r"\bдомин\w*|\bdominoe?s?\b"), ("pyramid", r"\bпирамид\w*|\bящик\w*|\bкороб\w*|\bpyramid\w*|\bcrates?\b|\bboxes\b"),
          ("cans", r"\bбан(?:ки|ок|ку|кой|кам|ками|оч\w+)\b|\bжестян\w*|\b(?:tin )?cans?\b|\btins?\b"), ("balls", r"\bмяч\w*|\bballs?\b"))
GIVE = re.compile(r"\b(?:поставь\w*|расставь\w*|построй\w*|сделай\w*|дай(?:те)?|принеси\w*|верни\w*|давай(?:те)?|хочу|создай\w*|собери\w*|(?:за)?спавн(?:и|ь|ите|ьте|ить|им|ишь)|призови\w*|вызови\w*|наколдуй\w*|нуж(?:ен|на|ны|но)|можно|ставь\w*|поставить|поставишь|построить|построим|построишь|дашь|put|set|spawn|summon|conjure|need|build|make|give|bring|stack|i want|let['’]?s have)\b", re.I)
AWAY = re.compile(r"\b(?:убери\w*|убрать|уберёшь|удали\w*|очисти\w*|спрячь\w*|clear|remove|take away|put away|clean up|tidy)\b", re.I)
NO = re.compile(r"\bне (?:надо|нуж(?:ен|на|ны|но)|ставь|строй|делай|хочу|убирай)\b|\b(?:don['’]?t|do not)\b|^\W*(?:\w+, )?(?:почему|зачем|как|what|why|how)\b", re.I)
REAL = re.compile(r"\b(?:египет\w*|хеопс\w*|маслоу|финансов\w*|консерв\w*|варень\w*|пив[ао]|egypt\w*|maslow|giza|beer)\b", re.I)  # a talk, no wish
# the brake: everything stands still in the air until it may go on. As people really say it, in the yard too
STUFFY = r"\bфизик(?:а|у|ой|е|и)\b|\bphysics\b"
STOP = re.compile(r"\b(?:стоп\w*|стой|останов\w*|выключ\w*|отключ\w*|выруб\w*|запауз\w*|пауз\w*|замороз\w*|замри|тормоз\w*|притормоз\w*|тормозн\w*|хар[эе]|хорош|хватит|кончай\w*|завязывай\w*|заканчивай\w*|глуши\w*|заглуши\w*|туши|гаси|осади|угомони\w*|успокой\w*|погоди|обожди|ша|амба|шабаш|stop|halt|pause|freeze|hold|kill|(?:turn|switch|shut)\b.{0,20}\boff|disable)\b", re.I)
GO = re.compile(r"\b(?:с паузы|включ\w*|вруб\w*|запусти\w*|запускай\w*|продолж\w*|возобнов\w*|размороз\w*|отомри|отпусти\w*|отпускай|заводи\w*|заведи|газуй|погнал\w*|поехал\w*|трогай|верни\w*|resume|continue|unpause|unfreeze|go on|start|enable|(?:turn|switch)\b.{0,20}\bon)\b", re.I)
STILL = re.compile(r"\b(?:останов\w*|запауз\w*|замороз\w*|stop|pause|freeze)\b", re.I)  # also to be said of the tins themselves
LOOSE = re.compile(r"\b(?:размороз\w*|unfreeze|unpause)\b", re.I)
SCHOOL = re.compile(r"\b(?:урок\w*|уч[иау]\w*|задач\w*|экзамен\w*|школ\w*|курс\w*|лекци\w*|тем[аеуы]|предмет\w*|lessons?|learn\w*|teach\w*|homework|exam|school|class)\b", re.I)

TOLD = {"ru": {"cans": "перед собеседником ящик, на нём горкой десять консервных банок с мышиной мордочкой, рядом три мяча, чтобы их сбивать", "pyramid": "перед собеседником пирамида из тридцати деревянных ящиков и тяжёлый шар, чтобы её разнести",
               "dominoes": "перед собеседником дорожка из костей домино, стоит толкнуть первую", "balls": "перед собеседником три мяча"},
        "en": {"cans": "there is a crate in front of them with ten tins piled on it, a mouse face on each, and three balls to knock them down with", "pyramid": "there is a pyramid of thirty wooden crates in front of them and a heavy ball to smash it with",
               "dominoes": "there is a row of dominoes in front of them, one only has to push the first", "balls": "there are three balls in front of them"}}
SAY = {"ru": {"made": "Программа только что всё поставила: {}. У вещей настоящая физика: их можно брать рукой, бросать, толкать собой, они падают, катятся и гремят. Скажи об этом одной короткой весёлой фразой.\n",
              "later": "Просят вещи с физикой. Программа впервые собирает для них физический движок, это займёт пару минут, потом сама всё поставит. Скажи об этом одной короткой фразой.\n",
              "failed": "Просят вещи с физикой, но здесь это не вышло: {}. Честно скажи об этом одной фразой.\n",
              "stopped": "Программа только что остановила физику: все вещи замерли там, где были, даже в воздухе. Их можно брать и ставить, они повиснут. Слова «включи физику» пустят всё дальше. Скажи об этом одной короткой фразой.\n",
              "goes": "Программа только что снова пустила физику: всё, что замерло, падает и катится дальше. Скажи об этом одной короткой фразой.\n",
              "still": "Физика и так остановлена, вещи стоят замерев. Скажи об этом одной короткой фразой.\n", "goes on": "Физика и так работает. Скажи об этом одной короткой фразой.\n",
              "none": "Говорят о физике вещей, но вещей с физикой сейчас здесь нет, останавливать или пускать нечего. Скажи об этом одной короткой фразой.\n",
              "bare": "Речь о вещах с физикой, но программа сейчас ничего не поставила и не убрала. Если это просьба, не говори, что всё готово: честно скажи, что просьба осталась непонятой, и подскажи слова «поставь банки», «построй пирамиду», «расставь домино», «дай мяч». Если это просто разговор, не упоминай об этом.\n",
              "gone": "Программа только что убрала все твои вещи с физикой. Скажи об этом одной короткой фразой.\n",
              "tools": "на компьютере нет нужных для сборки программ git, cmake и компилятора C++", "place": "нет места или нельзя строить в этом мире", "build": "движок не собрался, подробности в журнале"},
       "en": {"made": "The program has just set it all up: {}. The things have real physics: take them, throw them, walk into them, they fall, roll and clatter. Say so in one short merry sentence.\n",
              "later": "They ask for things with physics. The program is building the physics engine for that for the first time, which takes a few minutes, and will then set it all up by itself. Say so in one short sentence.\n",
              "failed": "They ask for things with physics, but it did not work here: {}. Say so honestly in one sentence.\n",
              "stopped": "The program has just stopped the physics: all things stand still where they were, even in the air. One can take them and put them somewhere, they will hang there. The words \"turn on the physics\" let everything go on. Say so in one short sentence.\n",
              "goes": "The program has just let the physics go on: whatever stood still falls and rolls again. Say so in one short sentence.\n",
              "still": "The physics is stopped already, the things stand still. Say so in one short sentence.\n", "goes on": "The physics is running already. Say so in one short sentence.\n",
              "none": "They speak of the physics of things, but there are no such things here now, nothing to stop or to let go. Say so in one short sentence.\n",
              "bare": "They mention things with physics, but the program has set up nothing and cleared nothing just now. If it is a wish, do not say that it is done: say honestly that you did not get it, and give them the words \"set up some cans\", \"build a pyramid\", \"set up dominoes\", \"give me a ball\". If it is only talk, do not mention this.\n",
              "gone": "The program has just cleared away all your things with physics. Say so in one short sentence.\n",
              "tools": "the computer lacks the programs to build it, git, cmake and a C++ compiler", "place": "there is no room, or building is not allowed in this world", "build": "the engine could not be built, the log says more"}}


def wanted(text):
    """What these words ask for: "cans", "pyramid", "dominoes", "balls", "away", or None."""
    t = text or ""
    if not t or len(t) > 120 or NO.search(t) or REAL.search(t):
        return None
    kind = next((k for k, r in THINGS if re.search(r, t, re.I)), None)
    if AWAY.search(t):
        return "away" if kind or re.search(r"\b(?:физик\w*|physics)\b", t, re.I) else None
    return kind if kind and GIVE.search(t) else None


def brake(text):
    """"stop" or "go", when these words are for the brake of the physics, or None."""
    t = text or ""
    if not t or len(t) > 120 or SCHOOL.search(t) or re.search(r"\bне\b|\b(?:don['’]?t|do not)\b|^\W*(?:\w+, )?(?:почему|зачем|как|что|what|why|how)\b", t, re.I):
        return None
    if re.search(STUFFY, t, re.I):
        return "go" if GO.search(t) else "stop" if STOP.search(t) else None
    if any(re.search(r, t, re.I) for _, r in THINGS):
        return "go" if LOOSE.search(t) else "stop" if STILL.search(t) else None
    return None


def named(text):
    """Whether these words speak of such things at all: then she is told that nothing has been done, or she would claim it."""
    t = text or ""
    return 0 < len(t) <= 120 and not NO.search(t) and not REAL.search(t) and any(re.search(r, t, re.I) for _, r in THINGS)


def xyz(x, y, z):
    return {"x": x, "y": y, "z": z}


def library():
    """Where the built library is, or will be: its name says from which sources."""
    if os.environ.get("SOULKIT_NEWTON"):
        return pathlib.Path(os.environ["SOULKIT_NEWTON"])
    h = hashlib.sha256()
    for f in ("bridge.cpp", "CMakeLists.txt", "build.sh"):
        h.update((HERE / "newton" / f).read_bytes())
    return SHARED / f"libsoulkit_newton-{h.hexdigest()[:10]}.so"


class Missing(Exception):
    """str(e): "tools" or "build", a key of SAY."""


def make():
    """Builds the library if it is not there. Slow."""
    to = library()
    if not to.exists():
        print("физика: собираю Newton Dynamics, это один раз и пара минут", flush=True)
        p = subprocess.run([str(HERE / "newton/build.sh"), str(to)], capture_output=True, text=True, timeout=1500)
        if p.returncode:
            print("физика: не собралось:", (p.stderr or p.stdout).strip()[-1500:], flush=True)
            raise Missing("tools" if p.returncode == 3 else "build")
        print("физика: движок готов", flush=True)
    return to


class Newton:
    """The world of the twins. One user at a time: see Physics.gate."""
    def __init__(self, file):
        self.c = c = ctypes.CDLL(str(file))
        P, F, I, V = ctypes.POINTER(ctypes.c_float), ctypes.c_float, ctypes.c_int, ctypes.c_void_p
        for name, gives, takes in (("new", V, []), ("free", None, [V]), ("gravity", None, [V, F]), ("put", I, [V, I, P, F, P, P, F, F]), ("ground", I, [V, I, I, F, P, P]), ("take", None, [V, I]), ("move", None, [V, I, P, P]),
                                   ("speed", None, [V, I, P, P]), ("push", None, [V, I, P, P]), ("wake", None, [V]), ("step", None, [V, F]), ("read", I, [V, P, I]), ("hits", I, [V, P, I])):
            f = getattr(c, f"nw_{name}")
            f.restype, f.argtypes = gives, takes
        self.w = c.nw_new()
        self.rows, self.knocks = (ctypes.c_float * 4000)(), (ctypes.c_float * 1536)()

    @staticmethod
    def floats(*v):
        return (ctypes.c_float * len(v))(*v)

    def at(self, p):
        return self.floats(p["x"], p["y"], p["z"])

    def turn(self, q):
        return self.floats(q["x"], q["y"], q["z"], q["w"])

    def gravity(self, g): self.c.nw_gravity(self.w, g)
    def put(self, kind, size, mass, p, q, bounce, rub): return self.c.nw_put(self.w, KINDS[kind], self.floats(*size), mass, self.at(p), self.turn(q), bounce, rub)
    def ground(self, n, heights, corner): return self.c.nw_ground(self.w, n, n, CELL, self.floats(*heights), self.at(corner))
    def take(self, i): self.c.nw_take(self.w, i)
    def move(self, i, p, q): self.c.nw_move(self.w, i, self.at(p), self.turn(q))
    def speed(self, i, v, spin=(0, 0, 0)): self.c.nw_speed(self.w, i, self.at(v), self.floats(*spin))
    def push(self, i, at, much): self.c.nw_push(self.w, i, self.at(at), self.at(much))
    def wake(self): self.c.nw_wake(self.w)
    def step(self, dt): self.c.nw_step(self.w, dt)

    def read(self):
        """{id: (place, turn, speed, asleep)} of all that can move."""
        r, out = self.rows, {}
        for k in range(0, 10 * self.c.nw_read(self.w, self.rows, 400), 10):
            out[int(r[k])] = xyz(*r[k + 1:k + 4]), {**xyz(*r[k + 4:k + 7]), "w": r[k + 7]}, r[k + 8], r[k + 9] > .5
        return out

    def hits(self):
        r = self.knocks
        return [(int(r[k]), int(r[k + 1]), r[k + 2], xyz(*r[k + 3:k + 6])) for k in range(0, 6 * self.c.nw_hits(self.w, self.knocks, 256), 6)]

    def close(self):
        if self.w:
            self.c.nw_free(self.w)
            self.w = None


# what the things are made of: bounce, rub, sound, colour, metallic, smooth
STUFF = {"tin": (.35, .45, "tin", (1, 1, 1), .25, .6), "brass": (.45, .4, "tin", (.86, .6, .2), .95, .7), "stub": (.25, .7, "wood", (.95, .93, .88), 0, .1), "iron case": (.15, .5, "tin", (.03, .03, .035), .5, .5), "wood": (.15, .7, "wood", (.62, .42, .24), 0, .25), "pale": (.15, .7, "wood", (.78, .6, .38), 0, .25), "bone": (.2, .4, "wood", (.93, .9, .82), 0, .7),
         "red": (.72, .6, "ball", (.85, .12, .1), 0, .6), "blue": (.72, .6, "ball", (.1, .35, .85), 0, .6), "yellow": (.72, .6, "ball", (.95, .72, .08), 0, .6), "iron": (.1, .6, "ball", (.2, .21, .24), .85, .55)}


def plan(kind):
    """The things of a set: [(shape, size, mass, stuff, where, turn around y in degrees)], on a floor of height 0. z grows away from whoever asked, and 0 is the middle of the set."""
    out = []
    def balls(r, mass, z, names=("red", "blue", "yellow")):
        for k, name in enumerate(names):
            out.append(("ball", (r,), mass, name, (.3 * (k - (len(names) - 1) / 2), r, z), 0))
    if kind == "cans":
        out.append(("box", (1.1, .75, .5), 60, "wood", (0, .375, 0), 0))
        for row in range(4):
            for k in range(4 - row):
                out.append(("tin", (.06, .17), .09, "tin", (.15 * (k - (3 - row) / 2), .75 + .17 * row + .085, 0), 90 if row % 2 else 270))
        balls(.09, .35, -1.3)
    elif kind == "pyramid":
        a = .3
        for row in range(4):
            n = 4 - row
            for i in range(n):
                for k in range(n):
                    out.append(("box", (a - .004,) * 3, 2.5, "pale" if (i + k + row) % 2 else "wood", (a * (i - (n - 1) / 2), a * row + a / 2, a * (k - (n - 1) / 2)), 0))
        balls(.16, 14, -1.5, ("iron",))
    elif kind == "dominoes":
        n, gap, wide, deep = 26, .125, .5, .22
        x = -1.25
        for k in range(n):  # along a gentle S, evenly
            slope = deep / wide * math.cos(x / wide)
            out.append(("box", (.035, .3, .15), .25, "bone", (x, .15, deep * math.sin(x / wide)), -math.degrees(math.atan(slope))))
            x += gap / math.hypot(1, slope)
    elif kind == "balls":
        balls(.11, .4, -.4)
    return out


class Group(list):
    """The twins of one set."""
    def __init__(self, twins, kind):
        super().__init__(twins)
        self.kind = kind


class Thing:
    def __init__(self, slot, frame, twin, stuff, shape, size, home, mass=1.):
        """slot: the thing itself, which a hand can take; frame: the slot it lies in, which is moved."""
        self.slot, self.frame, self.twin, self.stuff, self.shape, self.size, self.home = slot, frame, twin, stuff, shape, size, home
        self.p, self.q, self.mass, self.v = home, None, mass, xyz(0, 0, 0)  # v: metres a second
        self.marks, self.balloons = None, []  # how many children it has, see shots.py; the slots of the balloons it hangs on
        self.shown = None     # (place, turn) as last sent to the world
        self.carried = None   # the slot of her own paw, while she has it herself, see pitch.py
        self.skins, self.grip, self.fading, self.calm, self.lay = [], None, False, time.monotonic(), home  # [(its MeshRenderer, which skin)], its Grabbable; it is going; since when it rests, and where
        self.wane = None      # wane(k): how it grows transparent, k from 1 to 0, for what has a skin of its own, as the stub of smoke.py
        self.held, self.way = None, []  # the slot it is in when somebody has it; [(when, where)]


def meets(t, origin, way, skin=.008):
    """How far along this line a thing is hit, or None. A tin counts as the box around it; skin: a bullet is not as thin as a line."""
    r = back(t.q)
    o, d = turned(r, {k: origin[k] - t.p[k] for k in "xyz"}), turned(r, way)
    if t.shape == "ball":
        b, c = sum(o[k] * d[k] for k in "xyz"), sum(v * v for v in o.values()) - (t.size[0] + skin) ** 2
        return -b - math.sqrt(b * b - c) if b < 0 < c and b * b >= c else None
    half = (t.size[0], t.size[1] / 2, t.size[0]) if t.shape == "tin" else [x / 2 for x in t.size]
    near, far = 0., math.inf
    for k, h in zip("xyz", half):
        h += skin
        if abs(d[k]) < 1e-9:
            if abs(o[k]) > h:
                return None
            continue
        a, b = sorted(((-h - o[k]) / d[k], (h - o[k]) / d[k]))
        near, far = max(near, a), min(far, b)
    return near if 0 < near <= far else None


class Physics:
    def __init__(self, w, name, strength=lambda: 9.81, later=lambda text: None):
        """name: whose things they are; strength(): gravity in metres per second per second; later(key): called when a set that had to wait is there, or not: "made"/"failed"."""
        self.w, self.name, self.strength, self.later = w, name, strength, later
        self.gate = threading.RLock()     # whoever touches the twins
        self.newton, self.closed, self.building = None, False, False
        self.root, self.ids, self.things, self.sets, self.tiles = None, {}, {}, [], {}  # things: twin -> Thing; sets: [[twins]]; tiles: (i, k) -> [twin, when, floor]
        self.people = {}                  # user -> (twin, where, when)
        self.heavy, self.touched, self.turn_of, self.quiet = None, 0, 0, {}
        self.measuring = set()
        self.frozen = False               # the brake is on, see brake()
        self.fading, self.heads = fading.Fading(self), []  # how things go; where people are
        self.shots, self.shot_by = None, lambda user, t: None  # guns of other people, see shots.py; called when somebody has hit t

    # -- asking

    def told(self, text, eye, look, lang):
        """For her answer: does what these words ask for, and returns what she should know of it, or ""."""
        kind = wanted(text)
        if not kind:
            return ""
        say = SAY["en" if lang == "en" else "ru"]
        if kind == "away":
            return say["gone"] if self.tidy() else ""
        if eye is None:
            return say["failed"].format(say["place"])
        try:
            if not self.newton and not library().exists():
                if not self.building:
                    self.building = True
                    threading.Thread(target=self.first, args=(kind, eye, look), daemon=True).start()
                return say["later"]
            self.set(kind, eye, look)
            return say["made"].format(TOLD["en" if lang == "en" else "ru"][kind])
        except Exception as e:
            trouble("физика:", e, 60)
            return say["failed"].format(say[str(e)] if isinstance(e, Missing) else say["place"])

    def halts(self, what, lang):
        """The brake: "stop" or "go". Returns what she should know of it."""
        say = SAY["en" if lang == "en" else "ru"]
        with self.gate:
            if not self.newton:
                return say["none"]
            was, self.frozen = self.frozen, what == "stop"
            self.touched = time.monotonic()
            if was and not self.frozen:
                self.newton.wake()
        if was != self.frozen:
            print("физика:", "стоп" if self.frozen else "дальше", flush=True)
        return say["stopped" if self.frozen and not was else "still" if was and self.frozen else "goes" if was else "goes on"]

    def first(self, kind, eye, look):
        try:
            make()
            if not self.closed:
                self.set(kind, eye, look)
                self.later("made")
        except Exception as e:
            trouble("физика:", e, 60)
            self.later("failed")
        finally:
            self.building = False

    # -- the ground

    def solid(self, hits):
        """The first thing in the way that stays where it is: no person, nothing of hers, nothing that lies here."""
        for h in hits:
            p = h.get("path", "")
            if "/User " not in p and f"/{self.name}/" not in p + "/" and (f"/{self.name}: " not in p or "pedestal" in p) and h["normal"]["y"] > -.5:
                return h
        return None

    def rays(self, points):
        """The heights of the ground under [(x, y, z)], None where there is none."""
        out = []
        for k in range(0, len(points), 200):
            r = self.w.call("run_batch", ops=[{"tool": "raycast", "args": {"origin": xyz(*p), "direction": xyz(0, -1, 0), "maxDistance": DEEP, "maxHits": 12}} for p in points[k:k + 200]])["results"]
            for x in r:
                h = self.solid((x.get("result") or {}).get("hits") or ())
                out.append(h and h["point"]["y"])
        return out

    def measure(self, key, y):
        """One square of the ground, seen from the height y + ABOVE."""
        n = round(TILE / CELL) + 1
        x0, z0 = key[0] * TILE, key[1] * TILE
        h = self.rays([(x0 + i * CELL, y + ABOVE, z0 + k * CELL) for k in range(n) for i in range(n)])
        known = [v for v in h if v is not None]
        with self.gate:
            if not self.newton:
                return
            twin = self.newton.ground(n, [y - ABYSS if v is None else v for v in h], xyz(x0, 0, z0)) if known else None
            old, self.tiles[key] = self.tiles.get(key), [twin, time.monotonic(), y, h]
            if old and old[0]:
                self.newton.take(old[0])
            for t in self.things.values():  # what was on its way before the ground was known
                if twin and not t.held and (int(t.p["x"] // TILE), int(t.p["z"] // TILE)) == key:
                    i, k = min(n - 1, round((t.p["x"] - x0) / CELL)), min(n - 1, round((t.p["z"] - z0) / CELL))
                    under = h[k * n + i]
                    if under is not None and t.p["y"] < under - .05 and not old:
                        self.newton.move(t.twin, {**t.p, "y": under + max(t.size) / 2 + .02}, t.q or {**xyz(0, 0, 0), "w": 1})

    def under(self, p):
        """How high the measured ground is there, or None."""
        key = int(p["x"] // TILE), int(p["z"] // TILE)
        if key not in self.tiles or not self.tiles[key][0]:
            return None
        h, n = self.tiles[key][3], round(TILE / CELL) + 1
        x, z = (p["x"] - key[0] * TILE) / CELL, (p["z"] - key[1] * TILE) / CELL
        i, k = min(n - 2, int(x)), min(n - 2, int(z))
        four = [h[b * n + a] for b in (k, k + 1) for a in (i, i + 1)]
        if None in four:
            return None
        x, z = x - i, z - k
        return (four[0] * (1 - x) + four[1] * x) * (1 - z) + (four[2] * (1 - x) + four[3] * x) * z

    def caught(self, t, before):
        """A casing or a stub is thinner than its way from one picture to the next, and half of them would fall through the floor unseen. Puts it back on top, and returns whether it did."""
        thin = {"box": min(t.size), "tin": 2 * t.size[0], "ball": 2 * t.size[0]}[t.shape]
        if thin > THIN or t.p["y"] >= before["y"]:
            return False
        was, now = self.under(before), self.under(t.p)
        if was is None or now is None or before["y"] < was - .01 or t.p["y"] > now - .005:
            return False
        up = abs(turned(t.q, xyz(0, 1, 0))["y"])
        t.p = {**t.p, "y": now + (up * t.size[1] / 2 + math.sqrt(max(0, 1 - up * up)) * t.size[0] if t.shape == "tin" else thin / 2) + .002}
        self.newton.move(t.twin, t.p, t.q)
        self.newton.speed(t.twin, {"x": t.v["x"] * .6, "y": -t.v["y"] * STUFF[t.stuff][0], "z": t.v["z"] * .6}, [random.uniform(-6, 6) for _ in range(3)])
        return True

    def spread(self, p, v=None, again=False):
        """Sees to it that the ground is known where a thing is, and where it is going."""
        for ahead in (0, .5):
            x, z = (p[k] + (v[k] * ahead if v else 0) for k in "xz")
            for dx in (-.4, .4):
                for dz in (-.4, .4):
                    key = int((x + dx) // TILE), int((z + dz) // TILE)
                    old = self.tiles.get(key)
                    if (old is None or again and time.monotonic() - old[1] > STALE) and key not in self.measuring and len(self.tiles) < 60:
                        self.measuring.add(key)
                        threading.Thread(target=self.survey, args=(key, old[2] if old else p["y"]), daemon=True).start()

    def survey(self, key, y):
        try:
            self.measure(key, y)
        except Exception as e:
            trouble("физика, земля:", e, 300)
        finally:
            self.measuring.discard(key)

    # -- things

    def skin(self, kind):
        """How a material looks, as members of PBS_Metallic."""
        (*_, c, metal, smooth) = STUFF.get(kind) or ((.72, .74, .78), .8, .6)
        return {"AlbedoColor": [*c, 1], "Metallic": metal, "Smoothness": smooth, **({"AlbedoTexture": {"$ref": self.ids["label"]}} if kind == "tin" and self.ids else {})}

    def begin(self):
        if self.newton:
            return
        send = lambda *f: self.w.call("import_file", world=None, path=str(HERE.joinpath(*f)))["url"]
        parts = [{"id": "label", "type": "StaticTexture2D", "members": {"URL": send("signs", "tin.png")}}]
        parts += [{"id": f"m_{k}".replace(" ", "_"), "type": "PBS_Metallic", "members": {**self.skin(k), **({"AlbedoTexture": "@label"} if k == "tin" else {})}} for k in (*STUFF, "lid")]
        for s in ("tin", "wood", "ball"):
            parts.append({"id": f"clip_{s}", "type": "StaticAudioClip", "members": {"URL": send("sounds", f"knock_{s}.wav")}})
        slots = [{"id": "root", "name": f"{self.name}: things", "persistent": False, "components": []}, {"id": "stuff", "name": "Stuff", "parent": "@root", "components": parts}]
        for s in ("tin", "wood", "ball"):
            for k in range(SHOTS):
                slots.append({"id": f"at_{s}{k}", "name": "Knock", "parent": "@stuff", "components": [{"id": f"play_{s}{k}", "type": "AudioClipPlayer", "members": {"Clip": f"@clip_{s}"}},
                              {"id": f"out_{s}{k}", "type": "AudioOutput", "members": {"Source": f"@play_{s}{k}", "Volume": .5, "MinDistance": 1., "MaxDistance": 25., "DistanceSpace": "Global", "DopplerLevel": 0.}}]})
        newton = Newton(make())
        try:
            r = self.w.call("bulk_build", undoable=False, spec={"slots": slots})
            if r.get("memberErrors"):
                self.w.call("destroy", id=r["ids"]["root"], undoable=False)
                raise ValueError(str(r["memberErrors"])[:300])
        except Exception:
            newton.close()
            raise
        self.newton, self.ids, self.root = newton, r["ids"], r["ids"]["root"]
        self.heavy, self.shots = None, shots.Shots(self)
        threading.Thread(target=self.run, daemon=True).start()
        threading.Thread(target=self.shots.watch, args=(lambda: self.newton is newton and not self.closed,), daemon=True).start()

    def set(self, kind, eye, look):
        """Puts a set up in front of somebody: eye: where their eyes are; look: which way they look, in degrees, or None."""
        things = plan(kind)
        a = math.radians(look or 0)
        far = {"balls": 1.2, "dominoes": 1.8}.get(kind, 2.8)
        ahead = lambda x, z: (eye["x"] + math.cos(a) * x + math.sin(a) * (z + far), eye["z"] - math.sin(a) * x + math.cos(a) * (z + far))
        with self.gate:
            if self.closed:
                raise Missing("place")
            self.begin()
            self.frozen = False  # whoever wants new things wants them to fall
            self.fading.old(kind)
            while self.sets and sum(not t.fading for t in self.things.values()) + len(things) > MOST:
                self.fading.go([self.things[i] for i in self.sets.pop(0) if i in self.things])
            spots = [(x, eye["y"] + .2, z) for x, z in (ahead(t[4][0], t[4][2]) for t in things)]
            under = self.rays([(eye["x"], eye["y"], eye["z"])] + spots)
            known = [h for h in under[1:] if h is not None and (under[0] is None or abs(h - under[0]) < 1.2)]
            if not known:
                raise Missing("place")
            floor = max(known)  # all on one height, and what stands over a hollow falls into it by itself
            keys = {(int((x + dx) // TILE), int((z + dz) // TILE)) for x, _, z in spots for dx in (-1, 1) for dz in (-1, 1)}
            for key in keys:
                if key not in self.tiles or time.monotonic() - self.tiles[key][1] > STALE:
                    self.measure(key, floor)
            poses = []
            for shape, size, mass, stuff, at, turn in things:
                x, z = ahead(at[0], at[2])
                half = (a + math.radians(turn)) / 2
                poses.append((xyz(x, floor + at[1] + .002, z), {**xyz(0, math.sin(half), 0), "w": math.cos(half)}))
            self.sets.append(Group([t.twin for t in self.place([t[:4] for t in things], poses)], kind))
        print(f"физика: {kind}, вещей {len(self.things)}", flush=True)

    def place(self, things, poses):
        """Makes things: [(shape, size, mass, stuff)] and [(place, turn)]. Returns the new Things."""
        with self.gate:
            slots = []
            for n, ((shape, size, mass, stuff), pose) in enumerate(zip(things, poses)):
                full = {"box": size, "tin": (2 * size[0], size[-1], 2 * size[0]), "ball": (2 * size[0],) * 3}[shape]
                mesh, solid = {"box": (("BoxMesh", {"Size": xyz(*full)}), ("BoxCollider", {"Size": xyz(*full)})),
                               "tin": (("CylinderMesh", {"Radius": size[0], "Height": size[-1] * .96, "Sides": 24, "Caps": False}), ("CylinderCollider", {"Radius": size[0], "Height": size[-1]})),
                               "ball": (("SphereMesh", {"Radius": size[0], "Segments": 24, "Rings": 16}), ("SphereCollider", {"Radius": size[0]}))}[shape]
                slots.append({"id": f"f{n}", "name": "Frame", "parent": self.root, "position": pose[0], "rotation": pose[1], "components": []})
                slots.append({"id": f"t{n}", "name": {"box": "Crate", "tin": "Tin", "ball": "Ball"}[shape], "parent": f"@f{n}", "components": [
                    {"id": f"s{n}", "type": mesh[0], "members": mesh[1]}, {"id": f"r{n}", "type": "MeshRenderer", "members": {"Mesh": f"@s{n}"}}, {"id": f"c{n}", "type": solid[0], "members": solid[1]}, {"id": f"g{n}", "type": "Grabbable", "members": {}}]})
                if stuff == "tin":
                    slots.append({"id": f"l{n}", "name": "Lids", "parent": f"@t{n}", "components": [{"id": f"ls{n}", "type": "CylinderMesh", "members": {"Radius": size[0] * .97, "Height": size[1], "Sides": 24}}, {"id": f"lr{n}", "type": "MeshRenderer", "members": {"Mesh": f"@ls{n}"}}]})
            r = self.w.call("bulk_build", undoable=False, spec={"slots": slots})
            ids = r["ids"]
            if r.get("memberErrors"):
                for n in range(len(things)):
                    self.w.call("destroy", id=ids[f"f{n}"], undoable=False)
                raise ValueError(str(r["memberErrors"])[:300])
            paint = [(ids[f"r{n}"], self.ids[f"m_{t[3]}".replace(" ", "_")]) for n, t in enumerate(things)] + [(ids[f"lr{n}"], self.ids["m_lid"]) for n, t in enumerate(things) if t[3] == "tin"]
            self.w.call("run_batch", ops=[{"tool": "edit_list", "args": {"id": c, "member": "Materials", "values": [{"$ref": m}], "undoable": False}} for c, m in paint])
            new = []
            for n, ((shape, size, mass, stuff), (p, q)) in enumerate(zip(things, poses)):
                twin = self.newton.put(shape, size, mass, p, q, *STUFF[stuff][:2])
                t = self.things[twin] = Thing(ids[f"t{n}"], ids[f"f{n}"], twin, stuff, shape, size, p, mass)
                t.q, t.shown, t.grip = q, (p, q), ids[f"g{n}"]
                t.skins = [(ids[f"r{n}"], stuff)] + ([(ids[f"lr{n}"], "lid")] if stuff == "tin" else [])
                new.append(t)
            self.touched = time.monotonic()
            return new

    def drop(self, group):
        for twin in group:
            if t := self.things.pop(twin, None):
                self.newton.take(twin)
                for i in (t.frame, *((t.slot,) if t.held else ())):
                    try:
                        self.w.call("destroy", id=i, undoable=False)
                    except (KeyError, TypeError, ValueError, RuntimeError):
                        pass  # somebody has thrown it away already

    def tidy(self):
        """«Убери»: all of it fades away. Returns whether there was something."""
        with self.gate:
            if not self.newton:
                return False
            self.sets = []
            self.fading.go(list(self.things.values()))
            return True

    def clear(self):
        """Takes everything away at once. Returns whether there was something. What somebody holds goes too."""
        with self.gate:
            if not self.newton:
                return False
            held = [t.slot for t in self.things.values() if t.held]
            self.newton.close()
            root, self.newton, self.root = self.root, None, None
            self.things, self.sets, self.tiles, self.people, self.frozen = {}, [], {}, {}, False
            for i in (root, *held):
                try:
                    self.w.call("destroy", id=i, undoable=False)
                except Exception as e:
                    trouble("физика, убираю:", e, 300)
        return True

    def close(self):
        self.closed = True
        self.clear()

    def shot(self, origin, way, power=2.5, far=100):
        """A shot along a line: the first thing it meets gets the push, kilogrammes times metres a second. Returns (that thing, where), or None."""
        with self.gate:
            best = None
            for t in self.things.values():
                if t.held or t.stuff == "brass":
                    continue
                along = meets(t, origin, way)
                if along is not None and along < far and (not best or along < best[0]):
                    best = along, t, {k: origin[k] + way[k] * along for k in "xyz"}
            if not best:
                return None
            self.strike(best[1], best[2], way, power)
            self.touched = time.monotonic()
            return best[1:]

    def strike(self, t, at, way, power=2.5):
        """A bullet goes into t there."""
        with self.gate:
            if self.newton and t.twin in self.things:
                if t.balloons and power > .5:  # a dart with one more balloon does not hurt them
                    self.shots.burst(t)
                self.newton.push(t.twin, at, {k: way[k] * min(power, t.mass * 12) for k in "xyz"})
                self.touched = time.monotonic()

    def pop(self, at):
        """Orders for the sound of a bursting balloon."""
        return self.knock("wood", at, .6, 2.6)

    # -- running

    def batch(self, ops):
        return [x.get("result") for x in self.w.call("run_batch", ops=ops)["results"]] if ops else []

    def hands(self, children):
        """Who of the things is no longer here but in somebody's hand, and who has been let go."""
        here = {c["id"] for frame in children for c in frame["children"]}
        again = [t for t in self.things.values() if t.held and not t.carried and t.slot in here]
        for t, pose in zip(again, self.batch([{"tool": "get_slot_transform", "args": {"id": t.slot}} for t in again])):
            if pose:
                self.freed(t, pose["global"])
        gone = [t for t in self.things.values() if t.slot not in here]
        if not gone:
            return
        now = time.monotonic()
        slots = self.batch([{"tool": "get_slot", "args": {"id": t.slot, "depth": 0}} for t in gone] + [{"tool": "get_slot_transform", "args": {"id": t.slot}} for t in gone])
        for k, t in enumerate(gone):
            s, pose = slots[k], slots[k + len(gone)]
            if not s or not pose:  # thrown away, or put into an inventory
                self.newton.take(t.twin)
                self.things.pop(t.twin, None)
                self.batch([{"tool": "destroy", "args": {"id": t.frame, "undoable": False}}])
                for g in self.sets:
                    if t.twin in g:
                        g.remove(t.twin)
                continue
            g, inside = pose["global"], s["parent"]
            if t.held != inside:
                if t.carried == inside or self.kept(inside):
                    t.held, t.way = inside, []
                else:  # let go somewhere else than here: back to the others
                    self.freed(t, g)
                    continue
            t.way = [x for x in t.way if now - x[0] < RECENT] + [(now, g["position"])]
            t.p, t.q = g["position"], g["rotation"]
            self.newton.move(t.twin, t.p, t.q)
            self.newton.speed(t.twin, self.thrown(t.way))
            self.touched = now

    def kept(self, slot):
        """Whether what hangs in this slot is in somebody's hand or otherwise theirs."""
        for _ in range(40):
            s = self.w.call("get_slot", id=slot, depth=0)
            if not s.get("parent"):
                return False
            if s.get("name") == "Holder" or (s.get("name") or "").startswith("User "):
                return True
            slot = s["parent"]
        return False

    @staticmethod
    def thrown(way):
        if len(way) < 2 or way[-1][0] - way[0][0] < .02:
            return xyz(0, 0, 0)
        (a, p), (b, q) = way[0], way[-1]
        v = {k: (q[k] - p[k]) / (b - a) for k in "xyz"}
        return {k: x * min(1, FASTEST / max(math.hypot(*v.values()), .01)) for k, x in v.items()}

    def carry(self, t, slot, palm, size=1., steps=8):
        """Into her own paw. palm: where it lies, seen from that slot; size: how large that slot is, for the thing keeps its own."""
        o = self.batch([{"tool": "get_slot_transform", "args": {"id": slot}}])[0]["global"]
        with self.gate:
            if t.twin not in self.things or t.held:
                return False
            r = back(o["rotation"])
            a = turned(r, {k: (t.p[k] - o["position"][k]) / size for k in "xyz"})
            t.carried = slot
            self.batch([{"tool": "update_slot", "args": {"id": t.slot, "parentId": slot, "position": a, "rotation": times(r, t.q), "scale": xyz(*[1 / size] * 3)}}])
        for i in range(1, steps + 1):  # it comes up to the paw
            k = math.sin(math.pi / 2 * i / steps)
            self.batch([{"tool": "update_slot", "args": {"id": t.slot, "position": {c: a[c] + (palm[c] - a[c]) * k for c in "xyz"}}}])
            time.sleep(.025)
        return True

    def let_go(self, t, aim):
        """Out of her paw. aim(place): the speed it flies off with, from there. Returns that place, or None if somebody else has it by now."""
        with self.gate:
            slot, t.carried = t.carried, None
            s, pose = self.batch([{"tool": "get_slot", "args": {"id": t.slot, "depth": 0}}, {"tool": "get_slot_transform", "args": {"id": t.slot}}])
            if t.twin not in self.things or not s or not pose or s["parent"] != slot:
                return None
            p, q = pose["global"]["position"], pose["global"]["rotation"]
            self.freed(t, {"position": p, "rotation": q}, aim(p))
            return p

    def freed(self, t, pose, v=None):
        v = v or self.thrown(t.way)
        t.held, t.way, t.marks = None, [], None
        t.p, t.q = pose["position"], pose["rotation"]
        t.shown = t.p, t.q
        self.batch([{"tool": "update_slot", "args": {"id": t.frame, "position": t.p, "rotation": t.q}},  # both in the same moment: nothing is seen to jump
                    {"tool": "update_slot", "args": {"id": t.slot, "parentId": t.frame, "position": xyz(0, 0, 0), "rotation": {**xyz(0, 0, 0), "w": 1}, "scale": xyz(1, 1, 1)}}])
        self.newton.move(t.twin, t.p, t.q)
        self.newton.speed(t.twin, v, [random.uniform(-1, 1) * min(4, math.hypot(*v.values())) for _ in range(3)])
        self.spread(t.p, v, again=True)
        self.touched = time.monotonic()

    def crowd(self):
        """People have bodies too: whoever walks into a pyramid brings it down."""
        now, there, users = time.monotonic(), set(), self.w.call("users")["users"]
        self.heads = [u["headPosition"] for u in users if u.get("present", True) and u.get("headPosition")]
        for u in users:
            head = u.get("headPosition")
            if not u.get("present", True) or not head or not any(math.hypot(t.p["x"] - head["x"], t.p["z"] - head["z"]) < NEAR for t in self.things.values()):
                continue
            tall = max(.4, 1.6 * (u.get("scale") or 1))
            p = {**head, "y": head["y"] - tall / 2 + .05}
            old = self.people.get(u["id"])
            there.add(u["id"])
            q = {**xyz(0, 0, 0), "w": 1}
            if not old or math.dist(old[1].values(), p.values()) > 2:  # new, or jumped
                if old:
                    self.newton.take(old[0])
                self.people[u["id"]] = self.newton.put("tin", (.2 * tall / 1.6, tall), WEIGHT, p, q, .1, .4), p, now  # and no mass of 0: what stands still by nature pushes nothing
            elif math.dist(old[1].values(), p.values()) > .003:
                self.newton.move(old[0], p, q)
                v = {k: (p[k] - old[1][k]) / max(.01, now - old[2]) for k in "xyz"}
                self.newton.speed(old[0], {k: max(-6, min(6, x)) for k, x in v.items()})
                self.people[u["id"]] = old[0], p, now
                self.touched = now
            else:
                self.newton.move(old[0], old[1], q)
                self.newton.speed(old[0], xyz(0, 0, 0))
                self.people[u["id"]] = old[0], old[1], now
        for i in set(self.people) - there:
            self.newton.take(self.people.pop(i)[0])

    def clatter(self, hits):
        """The loudest knocks of this moment, as orders for the world."""
        now, ops, done = time.monotonic(), [], 0
        for a, b, fast, at in sorted(hits, key=lambda h: -h[2]):
            for i in (a, b):
                t = self.things.get(i)
                if not t or now - self.quiet.get(i, 0) < .09 or done >= 3:
                    continue
                self.quiet[i] = now
                done += 1
                ops += self.knock(STUFF[t.stuff][2], at, (.06 + .6 * min(1, (fast / LOUD) ** 1.3)) * (.3 if t.stuff == "stub" else 1), random.uniform(.88, 1.14) * (.75 if max(t.size) > .5 else 2.3 if t.stuff in ("brass", "stub") else 1))
        return ops

    def knock(self, s, at, loud, speed):
        k = self.turn_of % SHOTS
        self.turn_of += 1
        return [{"tool": "update_slot", "args": {"id": self.ids[f"at_{s}{k}"], "position": at}}, {"tool": "set_member", "args": {"id": self.ids[f"out_{s}{k}"], "member": "Volume", "value": round(loud, 3), "undoable": False}},
                {"tool": "set_member", "args": {"id": self.ids[f"play_{s}{k}"], "member": "Speed", "value": round(speed, 3), "undoable": False}},
                {"tool": "call_method", "args": {"target": self.ids[f"play_{s}{k}"], "method": "Play", "args": []}}]

    def look(self, dt):
        """One picture. Returns whether anything is moving."""
        if self.frozen:  # only the hands are followed: what is let go hangs there, and flies on when the brake is off
            out = self.batch([{"tool": "get_slot", "args": {"id": self.root, "depth": 1}}])
            if out[0] is None:
                raise KeyError("her things are gone")
            self.hands(out[0]["children"])
            return any(t.held for t in self.things.values())
        g = self.strength()
        if g != self.heavy:
            self.heavy = g
            self.newton.gravity(g)
        self.shots.lift(dt)
        self.newton.step(dt)
        ops, busy = [], False
        for twin, (p, q, fast, asleep) in self.newton.read().items():
            t = self.things.get(twin)
            if not t or t.held:
                busy |= bool(t)
                continue
            before, t.p, t.q = t.p, p, q
            t.v = {k: (p[k] - before[k]) / max(dt, .005) for k in "xyz"}
            if self.caught(t, before):
                p, busy = t.p, True
            if p["y"] < t.home["y"] - LOST:  # over the edge of the world
                p, q = {**t.home, "y": t.home["y"] + .3}, {**xyz(0, 0, 0), "w": 1}
                t.p, t.q = p, q
                self.newton.move(twin, p, q)
                self.newton.speed(twin, xyz(0, 0, 0))
            if not asleep:
                busy = True
                self.spread(p, {k: (p[k] - before[k]) / max(dt, .01) for k in "xyz"})
            old = t.shown
            if math.dist(old[0].values(), p.values()) > .0008 or 1 - abs(sum(old[1][k] * q[k] for k in "xyzw")) > 2e-6:
                t.shown = p, q
                ops.append({"tool": "update_slot", "args": {"id": t.frame, "position": p, "rotation": q}})
        ops += self.clatter(self.newton.hits())
        out = self.batch([{"tool": "get_slot", "args": {"id": self.root, "depth": 1}}] + ops)
        if out[0] is None:
            raise KeyError("her things are gone")
        self.hands(out[0]["children"])
        self.shots.look(out[0]["children"])
        return busy

    def run(self):
        mine, last, met = self.newton, time.monotonic(), 0
        while not self.closed:
            now = time.monotonic()
            dt, last = min(.05, now - last), now
            try:
                with self.gate:
                    if self.newton is not mine:
                        return
                    if now - met > .05 and not self.frozen:
                        met = now
                        self.crowd()
                    busy = self.look(dt)
                    if not self.things:
                        self.clear()
                        return
                    if not self.frozen:
                        self.fading.look(now)
                        if now - self.touched > LONELY:
                            self.tidy()
            except Exception as e:
                if getattr(self.w, "lost", None):
                    return
                trouble("физика:", e, 300)
                if isinstance(e, KeyError) and "gone" in str(e):
                    self.clear()
                    return
                busy = False
            time.sleep(max(.002, (FRAME if busy or self.people else IDLE) - (time.monotonic() - now)))
