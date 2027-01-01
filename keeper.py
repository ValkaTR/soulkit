#!/usr/bin/env python3
"""Looks after the Resonite of a character who is a real user, and after the computer it runs on. It lives in caretaker.py, so it goes on when live.py breaks. config.json, "resonite":

  command      starts Resonite; it runs as the user service "service" and outlives this program
  prepare      makes the sound devices; done before the start and whenever they are gone
  every_hours  Resonite leaks memory: after so long it is started anew, once nobody has been with him for a while. Twice as long: with a warning, whoever is there
  most_gb      the same as soon as it holds so much memory
  update       a program that gets new versions: "fetch" loads one beside the old one and says "ready", "switch" and "back" change between them while Resonite is closed
  tidy_minutes a world he was a guest in stays open in the background for so long after he has gone on to another, 15 if nothing is said here; 0: until he goes home
  leave        user services that must not be interrupted: while one of them runs, the computer is restarted only by hand

What it mends by itself: Resonite is not there, does not answer, does not open his Home, has lost his sound device. When that fails again and again, or the graphics driver does not answer (after an upgrade, for example), it restarts the computer, but at most once in six hours.
The host can also write to him in the Contacts tab of Resonite, see contact.py.
The user service the character lives in, and that wakes it with the computer, is found by service.py.

  keeper.py CHARACTER status | respawn | restart | update | "update all" | "auto on" | "auto off" | reboot | poweroff | on | off | autostart on | autostart off | sleep | wake     by hand, also while the character sleeps"""
import datetime, json, math, os, pathlib, re, subprocess, sys, threading, time

import bedside, caretaker, contact, errand, friends, messenger, orders, places, presence, rights, teleport, tongue

ORDERS = "restart", "on", "off", "reboot", "poweroff", "update", "update all", "auto on", "auto off", "friends on", "friends off", "friends take", "respawn", "wake"  # update all: SoulKITx too; auto: whether Resonite takes a new version by itself
LEAP, PATIENCE = "keeper_leap", 15  # a wish for his mind, see lend(); so many fifths of a second it may lie there
PLAN = "keeper_plan"  # several orders in one, from live.py, see errand.py
PLANNED, CALM = 3 * 3600, 60  # seconds: so long a list of orders holds; so long after his own start he goes on with it, for his mind has to wake first
TALKS, STAYS = 300, 600  # seconds since somebody has talked to him: so long he is in the middle of a talk; so long he stays in a foreign world without whoever brought him there
BYE = 25  # seconds he has to say goodbye
AHEAD = 1.7          # metres in front of the host: there he appears
STEP = 2             # seconds between two looks at the orders; the rest is looked after every fifth time
LOADS, SILENT = 600, 180  # seconds: so long it may take until the first answer, and so long it may be silent later
HOME = 600           # and so long until his Home is open
PAUSES = 0, 20, 60, 300, 600  # before the next start, after so many in vain
TOO_OFTEN = 4        # starts in vain until the computer is restarted
RARELY = 6 * 3600    # seconds between two restarts of the computer that nobody asked for
ALONE = 600          # so long nobody has been there: a good moment
ASKING = 3600        # seconds between two looks for a new version
WAITS = 12 * 3600    # so long a new version waits for a moment when he is alone; then with a warning
WARNING = 120        # seconds between the warning and the restart
BACK = 900           # so long after a restart he still goes back to the host he was visiting
NAKED, COMES = 25, 300  # seconds without his body in a foreign world before he gets a new one; so long after «приходи ко мне» he still goes to the host once he is there
STRAY = 30  # seconds in the empty world «Local» after which he goes home, see Keeper.found()
AFTER = 10           # seconds: the host has left a foreign world and stands in his home: so soon he follows
SETTLES = 20         # seconds with his body there, so that his mind can come in first
YOUNG = 2            # hours: before that no restart because of its size
LOW_MB = 1500        # so little free memory cannot wait
ASKS = re.compile(r"(?:перезапус|перезагруз|рестарт|restart|reboot)\w*", re.I)
NEWER = re.compile(r"\bобнови(?:ть|те|сь|ться)?\b|\b(?:update|upgrade)\b", re.I)
THIS, THAT = re.compile(r"резон[иа]й?т|resonite", re.I), re.compile(r"компьютер|\bкомп\b|\bпк\b|\bpc\b|computer|\bmachine\b|систем", re.I)
RESPAWN = re.compile(r"(?<!не )\b(?:за)?р[еиэ]с ?п[ао][вуф]н(?:ись|ься|ь?тесь)\b|^\W*(?:\w+\W+)?(?:респа[ву]н|(?:(?:can|could|would) you\W+)?(?:please\W+)?respawn(?: yourself)?(?: now)?(?:\W+please)?)\W*$", re.I)  # also as his ears may write it
YES = re.compile(r"^\W*(?:да|точно|давай|yes|yeah|sure|do it)\b", re.I)


def asked(text):
    """What the host wants: "restart" (Resonite), "reboot" (the computer), "update" (a new version of Resonite), "respawn" (a new body at the start of this world) or None."""
    if len(text) <= 60 and RESPAWN.search(text):
        return "respawn"
    if len(text) <= 120 and NEWER.search(text) and THIS.search(text):
        return "update"
    return None if not ASKS.search(text) or len(text) > 120 else "reboot" if THAT.search(text) else "restart" if THIS.search(text) else None


def names(home):
    """What he is called, so that it may stand in an order."""
    try:
        d = json.loads((pathlib.Path(home) / "character.json").read_text(encoding="utf-8"))
        cases = d.get("cases") or ()
        return (d.get("name", ""), d.get("latin", ""), *([cases] if isinstance(cases, str) else cases))
    except (OSError, ValueError):
        return ()


def wanted(text, names=()):
    """The same as asked() with all that orders.py knows, for the chat, where every message is for him. There «перезапустись» means his Resonite, for that is what gets stuck."""
    what = orders.asked(text, names)
    if what == "engine" and "engine" not in (orders.kinds(text, names) or ()):
        return "restart"
    return what or asked(text) or len(text) <= 60 and ASKS.search(text) and "restart" or None


def run(*command, limit=60):
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=limit)
    except (OSError, subprocess.TimeoutExpired) as e:
        return subprocess.CompletedProcess(command, 1, "", repr(e))


def service(*what, limit=60):
    return run("systemctl", "--user", *what, limit=limit)


def write(file, text):
    """All or nothing, even when the power goes in the middle of it."""
    tmp = file.with_suffix(".tmp")
    with tmp.open("w") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, file)


def order(home, what):
    """Another program asks the keeper for something."""
    if what not in ORDERS:
        raise ValueError(what)
    write(pathlib.Path(home) / "keeper_order", what)


def state(home):
    try:
        d = json.loads((pathlib.Path(home) / "keeper.json").read_text())
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def unit(cfg):
    """The user service this character lives in, or None."""
    import service as those
    s = those.Service(cfg, "")
    return s.name if s.there() else cfg.get("autostart")


def autostart(cfg, on=None):
    """Whether the character wakes with the computer; on: from now on. Returns what to say."""
    name = unit(cfg)
    if not name:
        return "для этого персонажа автозапуска нет"
    if on is not None and (p := service("enable" if on else "disable", name)).returncode:
        return "не вышло: " + p.stderr.strip()[:200]
    return "включён, после включения компьютера проснусь сам" if service("-q", "is-enabled", name).returncode == 0 else "выключен, после включения компьютера будить меня нужно вручную"


def held(unit):
    """Megabytes of memory that only this service holds, without what could be given back."""
    group = service("show", "-p", "ControlGroup", "--value", unit).stdout.strip()
    try:
        d = dict(l.split() for l in (pathlib.Path("/sys/fs/cgroup") / group.lstrip("/") / "memory.stat").read_text().splitlines())
        return (int(d["anon"]) + int(d["shmem"])) // 2 ** 20 if group else None
    except (OSError, ValueError, KeyError):
        return None


def since(unit):
    """When this service was started, or None."""
    try:
        return float(service("show", "-p", "ActiveEnterTimestamp", "--value", "--timestamp=unix", unit).stdout.strip().lstrip("@")) or None
    except ValueError:
        return None


def free_mb():
    return next(int(l.split()[1]) for l in open("/proc/meminfo") if l.startswith("MemAvailable")) // 1024


class Keeper(threading.Thread):
    def __init__(self, home, cfg, say=print):
        super().__init__(daemon=True)
        self.home, self.how, self.say = pathlib.Path(home), cfg["resonite"], say
        self.where = self.bare = self.clad = None  # since when he has been without his body in this visit, and with it
        self.bodies, self.coming = 0, 0  # new bodies in this visit; when he was asked to come
        self.host, self.away = cfg.get("host_id"), False  # away: he is a guest somewhere
        self.unit = self.how.get("service", "avatar-resonite")
        self.state = {"off": False, "rebooted": 0, "warned": 0, "new": 0, "trying": False, "update": "", **state(home)}
        self.tries, self.homeless, self.next = 0, 0, 0
        self.ok = self.at_home = self.alone = self.blind = self.said = None
        self.sound_at, self.begun = 0, time.time()
        self.asked_at, self.loading = 0, None  # when it last looked for a new version, and the thread that does it
        self.lonely = None  # since when he is in a world of somebody else without the host
        self.outcome = None  # what to write to the host about the update he asked for in the chat
        self.hurry = False  # somebody waits for the new version
        self.wants_nap = None  # why; the character sleeps while Resonite changes to the new version
        self.wants_reboot = None  # why; caretaker.py lets the character say good night first
        self.wants_engine = None  # the same for SoulKITx itself, a word of POWER in live.py: asked for in the chat
        self.both = False  # after the new Resonite, a new SoulKITx too
        self.goal, self.woke = None, self.clock()  # the place where he appears when he comes to the host, as teleport.asked() says it; when this program began
        self.trip, self.report, self.report_lang = None, "", "ru"  # on his way to call somebody, see messenger.py; what he has to tell the host about it
        self.left = {}  # {a world he was a guest in: since when he is somewhere else}
        self.for_good = False  # the computer shall not start again after it
        self.pen = threading.Lock()
        self.asleep, self.woken = False, threading.Event()  # after good night, see dream()
        self.over = threading.Event()
        self.chat = contact.Chat(self, cfg.get("host_id"), lambda t: wanted(t, names(home)), YES, self.numbers) if cfg.get("host_id") else None
        if self.chat:
            self.chat.names = names(home)
        self.cfg = cfg

    clock = staticmethod(time.time)
    ask = staticmethod(caretaker.ask)

    def run(self):
        n = 0
        if self.state.get("asleep"):  # the computer went off in the middle of the night
            self.keep(asleep=False)
        while not self.over.wait(STEP):
            try:
                self.obey()
                if self.chat and not (self.wants_reboot or self.wants_nap or self.wants_engine):
                    self.chat.look()
                    self.shine()
                    if self.outcome:
                        self.outcome, what = None, self.outcome
                        self.chat.result(what)
                    if self.trip:
                        self.trip.step()
                        if self.trip.done:
                            self.trip = None
                if n % 5 == 0 and not (self.wants_reboot or self.wants_nap or self.wants_engine):
                    self.look()
                    self.onward()
            except Exception as e:  # whoever looks after the others must not fall over
                self.once(f"не вышло: {e!r}"[:300])
            n += 1

    stands = 0  # so long he stays where he is, for a trip with several stops
    lit, lit_at = None, 0  # the status that Resonite shows, and when that was made sure

    def shine(self):
        """The status in Resonite, see presence.py: never on the account of the host. While he sleeps it is «Away»."""
        want, now = presence.shown(self.home, self.asleep), self.clock()
        if self.chat.theirs is not False or want == self.lit and now - self.lit_at < 60:
            return
        r = self.ask("contact_status", status=want)
        if r and r.get("status") != want:  # it is still loading the last one: at once again
            return
        if r and want != self.lit:
            self.say(f"статус в Resonite: {presence.NAMES[want]}")
        self.lit, self.lit_at = want, now  # an older mod does not know it: then once a minute

    def once(self, words):
        """Says it, but not again and again."""
        if words != self.said:
            self.said = words
            self.say(words)

    def keep(self, **changed):
        with self.pen:  # dream() is in another thread
            self.state.update(changed)
            write(self.home / "keeper.json", json.dumps(self.state))

    def obey(self):
        for name, do in ((PLAN, lambda t: self.begin(json.loads(t))), (friends.BACK, lambda t: self.chat and self.chat.obey("Text", t, self.clock()))):  # from his mind: a list of orders; what the host has said in a voice message
            file = self.home / name
            if file.exists():
                text = file.read_text()
                file.unlink()
                do(text)
        file = self.home / "keeper_order"
        try:
            what = file.read_text().strip()
            file.unlink()
        except OSError:
            return
        self.do(what)

    def numbers(self):
        """How he and his computer are, in one line for the chat."""
        import metrics
        r = metrics.Reader({"resonite": {"service": self.unit}})
        r.read(); time.sleep(.5)
        return " · ".join(f"{n}: {v}" for n, v, _, _ in r.read() if n not in ("Система", "Подкачка", "Сеть", "Диск, дом"))

    def do(self, what):
        if what in ("reboot", "poweroff"):
            self.for_good, self.wants_reboot = what == "poweroff", "попросили"
        elif what == "respawn":
            self.respawn()
        elif what == "wake":
            self.woken.set()
        elif what in ("auto on", "auto off"):
            self.keep(auto=what == "auto on", **({} if what == "auto on" else {"new": 0}))
            self.say("Resonite обновляется сам, когда рядом никого нет" if what == "auto on" else "Resonite сам больше не обновляется")
        elif what in ("friends on", "friends off"):
            self.keep(friends=what == "friends on")
            self.say("заявки в друзья принимаю сам" if what == "friends on" else "о заявках в друзья сначала спрашиваю хоста")
        elif what == "friends take":
            if self.chat:
                self.chat.accept()
        elif what in ("engine", "engine new", "engine off", "sleep"):
            self.wants_engine = "engine off" if what == "sleep" else what
        elif what == "both":
            self.do("update all")
        elif what in ("update", "update all"):
            self.both = what == "update all"
            self.hurry, self.asked_at = True, -ASKING
            self.say("смотрю, есть ли новая версия Resonite")
            self.renewed(self.clock())
        elif what == "off":
            self.keep(off=True)
            self.stop()
            self.say("Resonite закрыт и останется закрытым")
        elif what in ("on", "restart"):
            self.keep(off=False)
            self.tries = self.homeless = self.next = 0
            if what == "restart":
                self.again("попросили")

    def respawn(self):
        """Like the button «Respawn» in Resonite: the old body goes, and Resonite makes a new one at the start of the world he is in. For when he is stuck or lost. Returns whether it was done."""
        front = (self.ask("session_info") or {}).get("focusedWorld")
        me = next((u for u in (self.ask("users", world=front) or {}).get("users", ()) if u.get("isLocal")), {}) if front else {}
        root = (me.get("rootSlot") or {}).get("$ref")
        done = bool(root) and self.ask("call_method", world=front, target=root, method="DestroyPreservingAssets", args=[]) is not None
        self.say("респавн: появляюсь заново" if done else "респавн не вышел")
        return done

    def begin(self, steps):
        """Several orders, see errand.py. They are done one after the other in onward()."""
        self.keep(plan=steps, plan_at=self.clock())
        self.say("задание: " + errand.told(steps, "ru"))

    def onward(self):
        """The next step of the list, once the one before it is done: his Resonite answers, his home is open, and his mind has had time to wake."""
        steps, now = self.state.get("plan"), self.clock()
        if not steps:
            return
        if now - self.state.get("plan_at", 0) > PLANNED:
            self.say("задание устарело, дальше его не делаю: " + errand.told(steps, "ru"))
            return self.keep(plan=[])
        if self.hurry or self.both or self.wants_reboot or self.wants_nap or self.wants_engine or self.state["off"] or self.loading and self.loading.is_alive() or now - self.woke < CALM or not self.ok or now - self.ok > 60 or not (self.chat and self.chat.home()):
            return
        if self.trip or now < self.stands:
            return
        first, rest = steps[0], steps[1:]
        self.keep(plan=rest)  # before it is done: it may end this program
        self.say("задание, дальше: " + errand.told([first], "ru"))
        if "call" in first:
            self.trip = messenger.Trip(self, first["call"], first["call"].get("lang") or self.chat.lang)
            return
        if "do" in first:
            if first["do"] in ("restart", "update", "both", "off"):
                self.ok = None  # look() says when his Resonite is there again
            return self.do(first["do"])
        if "wait" in first:
            self.stands = now + first["wait"]
            return
        if rest and first["go"] != "home":  # a stop on the way
            return self.jump(first["go"])
        if first["go"] == "home":
            self.chat.tell("plan done")
            return self.chat.leave()
        self.chat.arrives(first["go"])

    def entertained(self, longest=TALKS):
        """Whether somebody in the world he is in has talked with him lately, and is still there."""
        try:
            if self.clock() - (self.home / friends.TALK).stat().st_mtime > longest:
                return False
        except OSError:
            return False
        return self.company()

    def company(self):
        """Whether anybody else stands in the world he is in."""
        world = (self.ask("session_info") or {}).get("focusedWorld")
        return bool(world) and any(not u.get("isLocal") and u.get("present", True) and u.get("rootSlot") for u in (self.ask("users", world=world) or {}).get("users", ()))

    def goodbye(self, friend=False):
        """His mind tells those around him that he has to go, to the host or to a friend. Waits until he has said it."""
        said, world = self.home / friends.SAID, (self.ask("session_info") or {}).get("focusedWorld")
        said.unlink(missing_ok=True)
        if self.lend({"world": world, "bye": True, "friend": friend}):
            for _ in range(5 * BYE):
                if said.exists():
                    break
                time.sleep(.2)
            said.unlink(missing_ok=True)

    def to_host(self):
        """In the same world now: to the place that was asked for, or straight to the host."""
        goal, self.goal = self.goal or teleport.HERE, None
        how = self.jump(goal)[0]
        if how in ("unknown", "where", "failed") and goal != teleport.HERE:
            how = self.jump(teleport.HERE)[0]
        self.say(f"иду прямо к хосту: {how}")
        if self.report and self.lend({"world": (self.ask("session_info") or {}).get("focusedWorld"), "tell": self.report, "lang": self.report_lang}):
            self.report = ""

    def wakes_again(self):
        """Whether he comes back by himself after a restart of the computer."""
        return bool(name := unit(self.cfg)) and service("-q", "is-enabled", name).returncode == 0

    def beside(self, user):
        """Whether this person stands in the very world he is in."""
        world = (self.ask("session_info") or {}).get("focusedWorld")
        return bool(world) and any(u.get("id") == user and u.get("present", True) and u.get("rootSlot") for u in (self.ask("users", world=world) or {}).get("users", ()))

    def with_host(self):
        """Whether the host stands in the world he is in, and looks at no other."""
        world = (self.ask("session_info") or {}).get("focusedWorld")
        return bool(world) and any(u.get("id") == self.host and u.get("present", True) and u.get("headPosition") for u in (self.ask("users", world=world) or {}).get("users", ()))

    def jump(self, goal):
        """To a place of the world he is in: (how it went, as in contact.SAYS; the place, or those he knows)."""
        world = (self.ask("session_info") or {}).get("focusedWorld")
        users = (self.ask("users", world=world) or {}).get("users", ()) if world else ()
        root = next((u["rootSlot"]["$ref"] for u in users if u.get("isLocal") and u.get("rootSlot")), None)
        host = next((u for u in users if u.get("id") == self.host), None)
        homes = [h for lang in ("ru", "en") if (h := self.home.with_name(re.sub(r"_(?:ru|en)$", "_" + lang, self.home.name))).is_dir()] or [self.home]
        among = {x["place"]: x for h in dict.fromkeys(homes) for x in places.Places(h).known(world, "host", True)}  # both of his selves have been shown some

        def call(tool, **a):
            if (r := self.ask(tool, world=world, **a)) is None:
                raise RuntimeError(tool)
            return r
        try:
            if not root:
                return "failed", None
            to = around = None
            if goal == teleport.HERE:
                if not (host and host.get("headPosition")):
                    return "ask me", None
                x = None
            elif teleport.ways(goal):
                me = call("get_slot_transform", id=root)["global"]
                x, (to, _) = {"place": goal}, teleport.walk(call, goal, me["position"], places.yaw(me["rotation"]), host and host.get("headPosition"))
                if not to:
                    return "failed", None
            elif not (x := teleport.find(goal, among.values())):
                return "unknown" if goal else "where", list(among)
            if not teleport.same(call("get_slot_transform", id=root)) and teleport.held(call, root):
                return "held", None
            done = ("there", "" if x is teleport.SPAWN else x["place"]) if x else ("coming", None)
            if (x is not teleport.SPAWN or teleport.start(call)) and self.lend({"world": world, "goal": goal, "among": [x] if x and x is not teleport.SPAWN and not to else []}):
                return done
            if not x:
                eye, body = host["headPosition"], host["rootSlot"]["$ref"]
                teleport.reach(call, root, body)
                look = next((places.yaw(call("get_slot_transform", id=s["id"])["global"]["rotation"]) for s in call("ls", id=body)["children"] if s["name"] == "Head"), 0)
                a = math.radians(look)
                to, around = teleport.ground(call, {**eye, "x": eye["x"] + AHEAD * math.sin(a), "z": eye["z"] + AHEAD * math.cos(a)}), look + 180  # his face to the host
                to = to if to["y"] is not None else {**to, "y": call("get_slot_transform", id=body)["global"]["position"]["y"]}  # as high as the host stands or sits
            elif not to:
                if x is not teleport.SPAWN:
                    teleport.reach(call, root, at={k: x[k] for k in "xyz"})
                to = teleport.place(call, x)
            if not to:
                return ("respawn" if self.respawn() else "failed"), None
            a = math.radians(around or 0) / 2
            call("run_batch", ops=teleport.put(root, teleport.same(call("get_slot_transform", id=root)), position=to, **({} if around is None else {"rotation": {"x": 0, "y": math.sin(a), "z": 0, "w": math.cos(a)}})))
            self.thread(lambda: teleport.hold(call, root, to))
            return done
        except (RuntimeError, KeyError, TypeError) as e:
            self.say(f"телепорт не вышел: {e!r}"[:200])
            return "failed", None

    def whereabouts(self, lang="ru"):
        """«Ты где?»: (how to begin, as in contact.SAYS; where he is, as the host stands and looks now)."""
        P = tongue.family(lang).places if lang != "ru" else places
        world = (self.ask("session_info") or {}).get("focusedWorld")
        users = (self.ask("users", world=world) or {}).get("users", ()) if world else ()
        me, host = (next((u for u in users if test(u) and u.get("headPosition") and u.get("rootSlot")), None) for test in (lambda u: u.get("isLocal"), lambda u: u.get("id") == self.host))
        if not me:
            return "not in", ""
        if not host:
            return "other world", f"«{re.sub(r'<[^>]*>', '', world)}»"

        def call(tool, **a):
            if (r := self.ask(tool, world=world, **a)) is None:
                raise RuntimeError(tool)
            return r
        body, a, b = host["rootSlot"]["$ref"], host["headPosition"], me["headPosition"]
        try:
            if part := teleport.apart(call, body, me["rootSlot"]["$ref"]):
                return "zone", f"«{part}»"
            look = next((places.yaw(call("get_slot_transform", id=s["id"])["global"]["rotation"]) for s in call("ls", id=body)["children"] if s["name"] == "Head"), None)
        except (RuntimeError, KeyError, TypeError):
            look = None
        home = self.home.with_name(re.sub(r"_(?:ru|en)$", "_" + lang, self.home.name))
        x = places.Places(home if home.is_dir() else self.home)
        x = x.at(b, x.known(world, "host", True))
        return "where i am", ", ".join(filter(None, (P.metres(places.far(a, b)), look is not None and places.far(a, b) >= 1 and P.side(a, look, b), x and (x["phrase"] or x["place"]))))

    def lend(self, wish):
        """While his mind is awake, it does the jump itself, with the flash, the sound, his panel and his eyes on the host: see House.summoned() in live.py. Returns whether it has taken the wish."""
        if self.asleep:
            return False
        file = self.home / LEAP
        write(file, json.dumps(wish, ensure_ascii=False))
        for _ in range(PATIENCE):
            time.sleep(.2)
            if not file.exists():
                return True
        try:
            file.unlink()  # nobody has come for it: then without the show
        except OSError:
            return True
        return False

    # the things it does. Tests put others in their place

    def active(self):
        return service("-q", "is-active", self.unit).returncode == 0

    def screen(self):
        """After the computer has started, the desktop comes a little later."""
        return pathlib.Path("/tmp/.X11-unix/X" + os.environ.get("DISPLAY", ":0").lstrip(":").split(".")[0]).exists() and run("pactl", "info", limit=10).returncode == 0

    def steam(self):
        return run("pgrep", "-x", "steam").returncode == 0

    def prepare(self):
        return not self.how.get("prepare") or run("bash", "-lc", self.how["prepare"]).returncode == 0

    def deaf(self):
        """Whether his sound device is gone, for example because the sound server was started anew."""
        name = self.how.get("device")
        p = run("pactl", "list", "short", "sinks", limit=10)
        return bool(name) and p.returncode == 0 and name not in p.stdout.split()

    def start_it(self):
        service("reset-failed", self.unit)
        p = run("systemd-run", "--user", f"--unit={self.unit}", "--collect", "-p", "KillMode=mixed", "-p", "TimeoutStopSec=25", "bash", "-lc", self.how["command"])
        if p.returncode:
            self.once("Resonite не вышло включить: " + p.stderr.strip()[:200])

    def stop(self):
        """Politely at first: it has things to save."""
        if not self.active():
            return
        self.ask("call_method", type="FrooxEngine.Userspace", method="ExitApp", args=[False])
        for _ in range(20):
            if not self.active():
                return
            time.sleep(1)
        service("stop", self.unit, limit=100)

    def card(self):
        """Whether the graphics driver answers. After an upgrade it does not, until the computer has started anew."""
        p = run("nvidia-smi", "-L", limit=30)
        return p.returncode == 0 or "FileNotFound" in p.stderr

    def updater(self, what, limit=3600):
        """(whether it worked, its last words)"""
        p = run("bash", "-lc", f"{self.how['update']} {what}", limit=limit)
        return p.returncode == 0, ((p.stdout.strip() or p.stderr.strip()).splitlines() or [""])[-1][:200]

    def renewed(self, now):
        """Every hour, in a thread of its own: is there a new Resonite? People with another version cannot meet him."""
        if not self.how.get("update") or not (self.hurry or self.state.get("auto", True)) or now - self.asked_at < ASKING or self.loading and self.loading.is_alive():
            return
        self.asked_at = now

        def fetch():
            ok, words = self.updater("fetch")
            if words == "ready" and not self.state["new"]:
                self.say("новая версия Resonite скачана, перейду на неё, когда останусь один")
            elif not ok and words != self.state["update"]:
                self.say(f"обновление Resonite: {words}")
            self.keep(update=words, **({"new": self.state["new"] or now} if words == "ready" else {"new": 0} if ok else {}))
            if self.hurry:
                self.hurry = False
                if words == "ready":
                    self.keep(off=False)
                    self.wants_nap = "новая версия"
                elif self.both:  # then at least the other one
                    self.both, self.wants_engine = False, "engine new"
                    self.say("Resonite обновлять нечего, смотрю движок" if ok else f"обновить Resonite не вышло: {words}. Смотрю движок")
                else:  # live.py tells whoever asked
                    self.say("новее моей версии Resonite пока нет" if ok else f"обновить не вышло: {words}")
                    self.outcome = "fresh" if ok else "login" if words.startswith("login") else "failed"
                    self.keep(told=self.clock(), told_what="fresh" if ok else "login" if words.startswith("login") else "failed")
        self.loading = self.thread(fetch)

    def thread(self, work):
        t = threading.Thread(target=work, daemon=True)
        t.start()
        return t

    def busy(self):
        return [s for s in self.how.get("leave", ()) if service("-q", "is-active", s).returncode == 0]

    started = lambda self: since(self.unit)
    holds = lambda self: held(self.unit)
    free = staticmethod(free_mb)

    # how it decides

    def again(self, why):
        self.say(f"перезапускаю Resonite: {why}")
        self.stop()
        self.ok = self.at_home = self.alone = None
        self.keep(warned=0)

    def reboot_for(self, why):
        """Restart the computer, if that is allowed just now. Returns whether."""
        if self.clock() - self.state["rebooted"] < RARELY:
            self.once(f"{why}. Компьютер я недавно уже перезагружал, поэтому жду тебя и пробую дальше")
        elif busy := self.busy():
            self.once(f"{why}. Помогла бы перезагрузка компьютера, но сейчас работает {', '.join(busy)}")
        else:
            self.keep(rebooted=self.clock())
            self.for_good, self.wants_reboot = False, why
            return True
        return False

    def look(self):
        now = self.clock()
        if self.card():
            self.blind = None
        else:
            self.blind = self.blind or now
            if now - self.blind > SILENT and self.reboot_for("драйвер видеокарты не отвечает"):
                return
        if self.state["off"]:
            return
        if not self.active():
            if self.steam():
                return self.once("на этом компьютере открыт Steam. Закрой его, и я запущу Resonite")
            if not self.screen() or now < self.next:
                return
            if self.state["trying"] and self.tries >= 2:
                self.say(f"с новой версией не вышло, возвращаю прежнюю: {self.updater('back')[1]}")
                self.keep(trying=False, new=0)
                self.tries = 0
            elif self.state["new"]:
                ok, words = self.updater("switch")
                self.say(f"новая версия Resonite: {words}")
                self.keep(new=0, trying=ok)
            if self.tries >= TOO_OFTEN and self.reboot_for(f"Resonite не ожил с {self.tries} попыток"):
                return
            self.prepare()
            self.begun, self.ok, self.at_home, self.alone = now, None, None, None
            self.tries += 1
            self.next = now + PAUSES[min(self.tries, len(PAUSES) - 1)]
            self.once(f"запускаю Resonite{f', попытка {self.tries}' if self.tries > 1 else ''}")
            return self.start_it()
        self.begun = self.started() or self.begun
        info = self.ask("session_info")
        if not info:
            if now - max(self.ok or 0, self.begun) > (SILENT if self.ok else LOADS):
                self.again("не отвечает")
            return
        self.ok, self.tries = now, 0
        if self.state["trying"]:
            self.keep(trying=False, update="fresh")
        self.visit(now, info)
        self.tidy(now, info)
        self.found(now, info)
        self.rejoin(now)
        self.renewed(now)
        own = [w["name"] for w in info.get("worlds") or () if w.get("isAuthority") and w["name"] not in caretaker.NOT_HIS]
        if own:
            self.at_home, self.homeless = now, 0
        elif now - max(self.at_home or 0, self.begun) > HOME * 2 ** min(self.homeless, 4):  # the cloud may be down: then ever more rarely
            self.homeless += 1
            return self.again("мой дом не открылся")
        if now - self.sound_at > 60:
            self.sound_at = now
            if self.deaf():
                self.prepare()
                return self.again("пропало моё звуковое устройство")
        self.tired(now, own)

    def visit(self, now, info):
        """In a world of somebody else he stays as long as the host is there, or the friend who has invited him, or people who talk with him. Then he goes home."""
        front = info.get("focusedWorld")
        w = next((w for w in info.get("worlds") or () if w["name"] == front), {})
        self.away = bool(w) and not w.get("isAuthority") and front not in caretaker.NOT_HIS
        whose = {self.host, self.state.get("friend")} - {None, ""}
        there = lambda world: {u.get("id") for u in (self.ask("users", world=world) or {}).get("users", ()) if u.get("present", True)}  # whoever has gone on to another world stays in the list of this one, as long as it is open behind it
        with_him = self.away and whose & there(front)
        if not self.away or with_him or self.entertained(STAYS):
            self.lonely = None
            if not self.away:
                self.came = None
            elif with_him:
                self.came = self.came or self.host in with_him
            if self.away and now - self.state.get("back", 0) > 60:
                self.keep(back=now)
            self.arrive(now, front)
            return
        self.lonely = self.lonely or now
        home = self.chat and self.chat.home()
        if home and (now - self.lonely > SILENT or self.came and now - self.lonely >= AFTER and self.host in there(home)):
            self.say("хост уже у меня дома, иду за ним" if self.came and now - self.lonely <= SILENT else "в этом мире со мной больше никого, иду домой")
            self.lonely = self.came = None
            self.keep(back=0, friend="")
            self.ask("contact_leave", world=home)

    came = None  # whether the host has been with him in the world where he is a guest

    stray = None  # since when he stands in the empty world «Local»

    def found(self, now, info):
        """When the world closes where he was a guest, Resonite may show its empty «Local» while his own Home stays open behind it. There he would wait for a world for ever, and people at home see a body that does nothing."""
        home = next((w["name"] for w in info.get("worlds") or () if w.get("isAuthority") and w["name"] not in caretaker.NOT_HIS), None)
        if info.get("focusedWorld") not in caretaker.NOT_HIS or not home:
            self.stray = None
            return
        self.stray = self.stray or now
        if now - self.stray >= STRAY:  # before that Resonite may still be on its way
            self.stray = now
            self.say("я застрял в пустом мире, возвращаюсь домой" if self.ask("focus_world", world=home) else "я застрял в пустом мире, и домой пока не выходит")

    def tidy(self, now, info):
        """He went on from a world where he was a guest, home or to another: it stays open for a quarter of an hour, in case the host goes back there, and then it is closed, so that it costs no memory. His own worlds stay."""
        front, minutes = info.get("focusedWorld"), self.how.get("tidy_minutes", 15)
        behind = [w["name"] for w in info.get("worlds") or () if not w.get("isAuthority") and w["name"] not in caretaker.NOT_HIS and w["name"] != front]
        self.left = {n: self.left.get(n, now) for n in behind}
        for n, since_ in self.left.items():
            if minutes and now - since_ >= 60 * minutes:
                self.left[n] = now  # if it does not work: again after the same time
                name = re.sub(r"<[^>]*>", "", n)
                if (self.ask("world_leave", world=n) or {}).get("left"):
                    self.say(f"мир «{name}» закрыт: я ушёл оттуда {minutes} мин назад")
                else:
                    self.once(f"мир «{name}» закрыть не вышло. Для этого нужен McpLink из новой версии SoulKITx")

    def arrive(self, now, world):
        """In the world of somebody else: his body has to load, and if it does not, a respawn brings it. Then to the host, if they have asked him to come."""
        if not self.away or world != self.where:
            self.bare, self.clad, self.bodies, self.where = None, None, 0, self.away and world
        if not self.away:
            if self.coming and now - self.coming < COMES and self.with_host():  # the invitation led into his own world
                self.coming = 0
                self.to_host()
            return
        if not self.dressed(world):
            self.clad, self.bare = None, self.bare or now
            if now - self.bare >= NAKED and self.bodies < 2:
                self.bare, self.bodies = now, self.bodies + 1
                self.say("моё тело в этом мире не загрузилось")
                self.respawn()
        else:
            self.bare, self.clad = None, self.clad or now
            if self.coming and now - self.clad >= SETTLES:
                if now - self.coming < COMES:
                    self.to_host()
                self.coming = 0

    def dressed(self, world):
        return caretaker.dressed(world)

    def rejoin(self, now):
        """A restart of Resonite in the middle of a visit throws him out of that world: he goes back to the host by himself."""
        back = self.state.get("back", 0)
        if not back or self.away or self.begun <= back or not (self.chat and self.chat.home()):
            return
        if now - back > BACK:
            self.keep(back=0)
        elif self.state.get("plan") and any("go" in x for x in self.state["plan"]):  # the list of orders says where he goes
            self.keep(back=0)
        elif (self.ask("contact_join", user=self.state.get("friend") or self.host) or {}).get("joined"):
            self.keep(back=0)
            self.say("после перезапуска возвращаюсь в гости")
            if not self.state.get("friend"):
                self.coming = now
                self.chat.tell("back")

    def tired(self, now, own):
        """Whether it is time for a fresh Resonite, because of the memory it loses."""
        hours, holds = self.how.get("every_hours", 24), (self.holds() or 0) / 1024
        age, most = (now - self.begun) / 3600, self.how.get("most_gb", 14)
        guests = sum(len((self.ask("users", world=w) or {}).get("users", ())) - 1 for w in own) + self.away
        self.alone = (self.alone or now) if own and guests <= 0 else None
        why = "есть новая версия" if self.state["new"] else f"работает уже {age:.0f} ч" if hours and age >= hours else f"держит {holds:.0f} ГБ памяти" if holds >= most else ""
        low = self.free() < LOW_MB
        if age < (.3 if low or self.state["new"] else YOUNG):  # a fresh one holds as much: then it would never end
            return
        fresh = self.state["new"]
        urgent = bool(fresh) and now - fresh >= WAITS or low or bool(hours) and age >= 2 * hours or holds >= 1.4 * most
        if not why and urgent:
            why = "памяти почти не осталось"
        if not why:
            if self.state["warned"]:
                self.keep(warned=0)
            return
        if self.alone and now - self.alone >= ALONE or urgent and guests <= 0:
            return self.again(why)
        if urgent:
            if not self.state["warned"]:
                self.keep(warned=now)  # live.py says it to everybody
                self.say(f"через {WARNING // 60} мин перезапущу Resonite: {why}")
            elif now - self.state["warned"] >= WARNING:
                self.again(why)

    def dream(self, over):
        """The character was wished good night. Nobody sits at his computer to start him again, so this program stays, looks after his Resonite, and waits until the host wakes him: by pressing on his body for three seconds, in the Contacts tab, or with «wake» by hand. over: the end of this whole program. Returns whether he shall wake."""
        self.woken.clear()
        self.wish, awake = None, False
        self.asleep, bed, board = True, bedside.Bed(self.ask, self.host), bedside.Guarded(self.ask, {"resonite": {"service": self.unit}}, self.host)
        bed.trusted = board.trusted = lambda id, what: rights.may(self.home, rights.key(id), what)
        self.keep(asleep=True)
        self.say("спит. Разбудить: нажать на него в мире и держать 3 секунды, написать «проснись» в контактах или wake в управлении")
        try:
            while not over.is_set() and not self.wants_reboot:
                caretaker.beat()
                if self.wants_engine:
                    self.wish, self.wants_engine = self.wants_engine, None
                    if self.wish != "engine off":  # that it is already
                        return False
                    self.wish = None
                if self.wants_nap:  # a new version: he sleeps on in it
                    bed.away()
                    self.nap()
                    if self.both:
                        self.both, self.wish = False, "engine new"
                        return False
                if self.woken.is_set() or bed.look():
                    awake = True
                    return True
                if wish := board.look():
                    if caretaker.switched(wish):
                        continue
                    if wish == "engine off":
                        continue
                    if wish.startswith("engine"):
                        self.wish = wish
                        return False
                    self.do(wish)
                for _ in range(5):  # a press on him is seen at once
                    if self.woken.wait(.2) or bed.touched() or board.stirred():
                        break
            return False
        finally:
            self.asleep = False
            self.keep(asleep=False)
            bed.away()
            board.close()
            if not awake:
                bedside.clear(self.ask)

    def nap(self):
        """The character sleeps already. Resonite ends, look() changes to the new version and starts it, and then he may wake."""
        self.say("обновляю Resonite")
        self.stop()
        self.tries = self.homeless = self.next = 0
        self.wants_nap = self.ok = self.at_home = self.alone = None
        for _ in range(60):
            if self.active():
                break
            time.sleep(2)

    def reboot(self):
        """The character sleeps already. Returns only if it did not work."""
        off, why, self.for_good, self.wants_reboot = self.for_good, self.wants_reboot, False, None
        self.say(f"{'выключаю' if off else 'перезагружаю'} компьютер: {why}")
        self.stop()
        os.sync()
        p = run("systemctl", "poweroff" if off else "reboot")
        if not p.returncode:
            time.sleep(180)  # the computer is ending
        self.say(f"компьютер не {'выключился' if off else 'перезагрузился'}: " + (p.stderr.strip()[:200] or "неизвестно, почему"))


def main(who, what, how=""):
    import character
    home = character.Character(who).home
    cfg, live = character.settings(home), lambda: bool(name := unit(cfg)) and service("-q", "is-active", name).returncode == 0
    if what == "autostart":
        return print("автозапуск", autostart(cfg, {"on": True, "off": False}.get(how)))
    if what in ("sleep", "wake"):
        print({"sleep": "засыпает, пишет дневник...", "wake": "просыпается..."}[what], flush=True)
        if what == "wake" and live():  # asleep since good night, with his keeper awake
            order(home, what)
            return print("готово")
        p = service("stop" if what == "sleep" else "start", unit(cfg) or "", limit=300)
        return print("готово" if not p.returncode else p.stderr.strip())
    resonite = cfg["resonite"].get("service", "avatar-resonite")
    if what == "status":
        at, mb = since(resonite), held(resonite)
        up = service("-q", "is-active", resonite).returncode == 0
        print("персонаж:  ", "не спит" if live() and not state(home).get("asleep") else "спит")
        print("Resonite:  ", f"работает {(time.time() - at) / 3600:.1f} ч, память {(mb or 0) / 1024:.1f} ГБ" if up and at else "закрыт", "(и останется закрытым)" if state(home).get("off") else "")
        print("автозапуск:", autostart(cfg))
        if cfg["resonite"].get("update"):
            words = state(home).get("update") or "ещё не проверял"
            print("версия:    ", {"fresh": "свежая", "ready": "новая скачана, ждёт, когда он останется один"}.get(words, "не обновляется сам: нужен один вход в Steam (console.sh login)" if words.startswith("login") else words))
        import metrics
        r = metrics.Reader(cfg)
        r.read(); time.sleep(1)
        return print("\n".join(f"{n + ':':<17}{v}" for n, v, _, _ in r.read()))
    if what not in ORDERS:
        sys.exit(__doc__)
    if live():
        order(home, what)
        return print({"reboot": "передано: сначала дневник, потом перезагрузка", "poweroff": "передано: сначала дневник, потом компьютер выключится", "update": "передано: если новая версия есть, он уснёт, обновит Resonite и сам вернётся. Что вышло, покажет status"}.get(what, "передано, он сделает"))
    k = Keeper(home, cfg)  # nobody is awake who could do it
    if what in ("reboot", "poweroff"):
        k.wants_reboot = "попросили"
        k.stop()
        p = run("systemd-run", "--user", "--wait", "-q", "systemctl", what)  # from here and not through ssh: whoever sits at the desktop may do it without a password
        return print("перезагружается" if not p.returncode and what == "reboot" else "выключается" if not p.returncode else p.stderr.strip())
    if what == "update":
        print("смотрю и скачиваю, это может занять несколько минут...", flush=True)
        ok, words = k.updater("fetch")
        k.keep(update=words)
        if words != "ready":
            return print("новее пока нет" if ok else f"не вышло: {words}")
        k.stop()
        ok, words = k.updater("switch")
        k.keep(new=0, trying=ok)
        print(words)
    k.keep(off=what == "off")
    if what != "on":
        k.stop()
    if what != "off":
        k.prepare(); k.start_it()
    print("готово")


if __name__ == "__main__":
    main(*sys.argv[1:4]) if len(sys.argv) > 2 else sys.exit(__doc__)
