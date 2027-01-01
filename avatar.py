"""The other kind of body: a character who is a real user of Resonite, with an account, an avatar and a microphone of his own, on a computer of his own. config.json, "body": "user".

Then the local user is he himself and nobody else: the host comes to visit like everybody, and is known by "host_id" (see live.World). Resonite moves the avatar: his lips follow his microphone, his body follows his head.
So there is little to do here: he turns his head to whoever speaks to him, and his voice goes into the silent sound device ("voice_device") that Resonite takes for his microphone. The panels stand beside him and follow by themselves, see level.py."""
import math, pathlib, re, shutil, signal, subprocess, threading, time

import teleport
from trouble import trouble

PARTS = "Head", "Booper", "Hips", "Spine", "Left wrist", "Right wrist", "CenteredRoot", "Grabbable", "Anchor", "Collider - Grab Proxy"
LOOK = .5  # seconds between two looks whether somebody has picked him up
ARRIVES = 4  # seconds after he was set down in which he looks whether he hangs in another part of the world than who has carried him
HANDLE = "Handle"  # his own copy of the seat, see Avatar.handle()
LOADING = 30  # seconds after a respawn in which his avatar may still be on its way
STEP = 4  # degrees his head turns at a time
ALWAYS = "U-Resonite",  # a contact of everybody, and no person


def tie(w, *things):
    """These objects leave the world together with the user of this computer, also when Resonite is closed or breaks off and nobody can tidy up any more: whoever hosts the world removes them."""
    try:
        me = w.call("reflect_get", target="Root", path="World.LocalUser")["value"]["$ref"]
        for thing in filter(None, things):
            w.call("attach_component", slotId=thing, type="DestroyOnUserLeave", members={"TargetUser": me})
    except Exception as e:  # then it is as it was: a lonely panel after a crash
        trouble("не привязать к себе:", e, 300)


def way(here, there):
    """(degrees around, degrees down) from one place in the world to another, or None if they are too near to say."""
    dx, dy, dz = (there[k] - here[k] for k in "xyz")
    far = math.hypot(dx, dz)
    return (math.degrees(math.atan2(dx, dz)), max(-50, min(50, math.degrees(math.atan2(-dy, far))))) if far > .3 else None


def heading(q):
    """Which way something looks, in degrees around the vertical."""
    return math.degrees(math.atan2(2 * (q["x"] * q["z"] + q["w"] * q["y"]), 1 - 2 * (q["x"] ** 2 + q["y"] ** 2)))


def apart(a, b):
    """Degrees between two headings."""
    return abs((a - b + 180) % 360 - 180)


class Avatar:
    user = True  # see body.Body

    def __init__(self, w):
        self.w, self.id, self.slots, self.neck, self.found, self.born = w, None, {}, None, 0, 0
        self.due = True  # he is to stand the way he looks, as soon as nobody holds him: see steady(). So from the beginning, for his panel is made towards the host
        self.lock, self.aim, self.turning = threading.Lock(), None, False
        self.beside, self.wide = threading.Lock(), 0  # beside: all of him is being moved; wide: see face()
        self.fresh()
        if not self.id:
            raise RuntimeError("no user in this world yet")

    def fresh(self):
        """Finds his parts, now and after a respawn, when all of them are new. Asked once a second."""
        root = (self.w.myself().get("rootSlot") or {}).get("$ref")
        if root != self.id:
            self.born = time.time()
        if not root or root == self.id and ("Hips" in self.slots or time.time() - self.found < (1 if time.time() - self.born < LOADING else 20)):
            return
        there = sorted(self.w.call("find_slots", rootId=root, namePattern=f"^({'|'.join(PARTS)})$", limit=30)["matches"], key=lambda s: s["path"].count("/"))
        slots = {s["name"]: s["id"] for s in there}  # the deepest: the head of the avatar and not the empty one of the user
        slots.setdefault("Booper", slots.get("Head", root))
        neck = self.w.call("find_components", rootId=root, typePattern="^FirstPersonTargettingController$", limit=1)["matches"]
        self.slots, self.neck, self.found, self.id = slots, neck[0]["id"] if neck else None, time.time(), root

    def nose(self):
        """The button on his nose, or None."""
        try:
            return self.others(next((c["id"] for c in self.w.call("get_slot", id=self.slots["Booper"], depth=0)["components"] if c["type"] == "TouchButton"), None))
        except (KeyError, TypeError):
            return None

    def others(self, button):
        """Only for other people. His own laser goes where he looks: when he looks down at himself, it would press him again and again, and nobody would know who it was."""
        if button:
            self.w.set(button, ActiveUserFilter="ExcludeActiveUser")
        return button

    def skin(self):
        """People can touch him anywhere on his body: returns (its slot, the button that is pressed then), or None if the avatar has no body to touch. The nose has one of its own, and the nearest one counts. Asked anew after a respawn."""
        if not (at := self.slots.get("CenteredRoot")):
            return None
        there = self.w.call("get_slot", id=at, depth=0)
        return at, self.others(next((c["id"] for c in there["components"] if c["type"] == "TouchButton"), None) or self.w.call("attach_component", slotId=at, type="TouchButton", members={"AcceptPhysicalTouch": True, "AcceptRemoteTouch": True})["$ref"])

    def handle(self):
        """People can pick him up and carry him, by hand and with the laser. The Squeaker comes with a seat for that: who grabs him gets a copy of it in the hand, and Resonite puts him on it until it is let go.
        But it can only be taken by a hand inside his chest, it hangs on that chest, and he keeps the place he had: his computer reckons that out a moment before it hears where the hand is, and he flies off or lies on his side. So here his whole body is the handle, and the seat is a copy that stands exactly where he stands: his place is always its middle, wherever the hand may seem to be, and when it is let go he stays there, upright. Returns whether it can be done with this avatar."""
        at, seat, anchor, proxy = (self.slots.get(k) for k in ("CenteredRoot", "Grabbable", "Anchor", "Collider - Grab Proxy"))
        if not (at and seat and anchor):
            return False
        there = lambda slot, depth=0: self.w.call("get_slot", id=slot, depth=depth)
        part = lambda slot, kind: next((c["id"] for c in there(slot)["components"] if c["type"] == kind), None)
        for old in there(self.id, 1).get("children") or ():
            if old["name"] == HANDLE:
                self.w.call("destroy", id=old["id"], undoable=False)
        own = self.w.call("call_method", target=seat, method="Duplicate", args=[{"$ref": self.id}, False])["returned"]["$ref"]
        middle = {"position": dict.fromkeys("xyz", 0), "rotation": {"x": 0, "y": 0, "z": 0, "w": 1}, "scale": dict.fromkeys("xyz", 1)}
        self.w.call("update_slot", id=own, name=HANDLE, **middle)
        up = next(c["id"] for c in there(own, 1)["children"] if c["name"] == "Anchor")
        self.w.call("update_slot", id=up, **middle)
        self.w.set(part(up, "AvatarAnchor"), PositionNode="Root", RotationNode="Root", MinScale=1, MaxScale=1, TransformRestoreMode="Reference", RestoreNode="Root", PreserveUpOnExit=True)  # where he goes and where he is left is the slot of the seat, as the Squeaker has it
        grip = part(at, "GrabInstancer") or self.w.call("attach_component", slotId=at, type="GrabInstancer")["$ref"]
        self.seat = own  # his panels are grips of the same seat, see senses() in live.py
        self.w.set(grip, Template=own, Physical=False)  # the mod cannot give a new part its references while it attaches it
        if proxy:  # with both, one hand would take two seats at once
            self.w.call("update_slot", id=proxy, active=False)
        return True

    def steady(self, awake):
        """Looks after him when people have picked him up or let him go, in a thread of its own, as long as awake() says so."""
        last, check, by, until = None, 0, None, 0  # by: who has him in the hand, or had him last
        while awake():
            try:
                seat = self.w.call("reflect_get", target=self.id, path="Parent")["value"]["$ref"]  # or his usual place in the world
                if seat != last:
                    last, check, self.due = seat, time.time() + 1.5 if last else 0, self.due or bool(last)
                    now = self.bearer()
                    by, until = now or by, 0 if now else time.time() + ARRIVES
                if by and until:  # set down
                    if teleport.reach(self.w.call, self.id, by) or time.time() > until:
                        by = None
                if self.due and not self.carried():
                    self.due = False
                    self.due = not self.straighten()
                if check and time.time() > check:
                    check = 0
                    self.mend()
            except Exception as e:
                if self.w.lost:
                    return
                by = None  # perhaps they have left
                trouble("на руках:", e, 300)
                time.sleep(5)
            time.sleep(LOOK)

    def bearer(self):
        """The slot of the user who has him in the hand, or None. When they let go, Resonite hangs him where he hung before, and that may be another part of the world than the one they have carried him to: then only his panel is to be seen there, see teleport.reach()."""
        up = {i for i, _, _ in teleport.chain(self.w.call, self.id)[1:]}
        return next((r for u in self.w.call("users")["users"] if (r := (u.get("rootSlot") or {}).get("$ref")) in up), None)

    def carried(self):
        """Whether somebody has him in the hand."""
        return not teleport.same(self.w.call("get_slot_transform", id=self.id)) and teleport.held(self.w.call, self.id)

    def straighten(self):
        """His whole body turns to where his head looks, and he looks straight ahead: to people nothing changes, but his panel goes by his body, and would stand as if he looked elsewhere. Returns whether it is done, or he is still turning his head."""
        with self.lock:
            if self.turning:
                return False
            if not self.neck:
                return True
            self.upright(0.0)
            return True

    def upright(self, down, around=None):
        """All of him turns, softly: his body to where he shall look (around: in the world; None: where his head looks now) and his head straight above it; down: how far he looks down then. Both in the same small steps: when one jumps and the other jumps back, others see him lurch, for his places reach them one by one."""
        t = self.w.call("get_slot_transform", id=self.id)
        names, place, plain = ("_horizontalAngle", "_verticalAngle"), heading(t["global"]["rotation"]), teleport.same(t)
        head, tip = (self.w.call("reflect_get", target=self.neck, path=n)["value"] for n in names)
        head = (head + 180) % 360 - 180
        by = head if around is None else (around - place + 180) % 360 - 180
        if abs(by - head) > 180:  # the short way for his head
            by -= math.copysign(360, by - head)
        if max(abs(by), abs(head), abs(tip - down)) <= 1:
            return
        n = min(20, math.ceil(max(abs(by), abs(head), abs(tip - down)) / STEP))
        for i in range(1, n + 1):
            k = (1 - math.cos(math.pi * i / n)) / 2
            a = math.radians(place + by * k) / 2
            self.w.call("run_batch", ops=[*teleport.put(self.id, plain, rotation={"x": 0, "y": math.sin(a), "z": 0, "w": math.cos(a)}),
                                          *({"tool": "reflect_set", "args": {"target": self.neck, "path": p, "value": round(v, 2)}} for p, v in zip(names, (head * (1 - k), tip + (down - tip) * k)))])
            time.sleep(.03)

    def mend(self):
        """Lent by live.py: puts his size right, see growth.Growth.mend()."""

    def leap(self, to, around=None, out=lambda: None):
        """To another place of this world at once; his panel comes along by itself, see level.py. to: on the ground; around: which way he stands then, or as before; out: what is to be seen just before."""
        with self.beside:
            t = self.w.call("get_slot_transform", id=self.id)
            q = t["global"]["rotation"]
            now = to, heading(q) if around is None else around
            turn = lambda d: {"x": 0, "y": math.sin(math.radians(d) / 2), "z": 0, "w": math.cos(math.radians(d) / 2)}
            ops = teleport.put(self.id, teleport.same(t), position=to, rotation=turn(now[1]))
            if around is not None and self.neck:  # his head straight above his body
                ops += [{"tool": "reflect_set", "args": {"target": self.neck, "path": n, "value": 0.0}} for n in ("_horizontalAngle", "_verticalAngle")]
            out()
            self.w.call("run_batch", ops=ops)

    # what a body is asked for

    def face(self, here, there, base=None, still=0):
        """Look at somebody's face. still: degrees of the sector in front of him in which only his head turns; beyond it his panel comes round with him."""
        with self.lock:
            self.aim, self.wide = there, still
            if self.turning or not self.neck:
                return
            self.turning = True
        threading.Thread(target=self.turn, daemon=True).start()

    def turn(self):
        try:
            while True:
                with self.lock:
                    there, self.aim = self.aim, None
                    if not there:
                        self.turning = False
                        return
                me = self.w.myself().get("headPosition")
                if me and (to := way(me, there)):
                    self.swing(*to)
        except Exception as e:
            with self.lock:
                self.turning = False
            trouble("голова:", e)

    def swing(self, around, down):
        """His head turns, and if that is far from where his panel looks, all of him, and the panel comes round after him."""
        with self.beside:
            if self.neck and not self.due:
                t = self.w.call("get_slot_transform", id=self.id)
                if (teleport.same(t) or not teleport.held(self.w.call, self.id)) and apart(around, heading(t["global"]["rotation"])) > max(self.wide / 2, 1):  # nobody has him in the hand
                    return self.upright(down, around)
            self.toward(around, down)

    def toward(self, around, down):
        """Softly. Resonite counts these angles from the way his whole body stands."""
        q = self.w.call("get_slot_transform", id=self.id)["global"]["rotation"]
        around -= heading(q)
        names = "_horizontalAngle", "_verticalAngle"
        now = [self.w.call("reflect_get", target=self.neck, path=n)["value"] for n in names]
        by = (around - now[0] + 180) % 360 - 180, down - now[1]
        n = min(12, math.ceil(max(map(abs, by)) / STEP))
        for i in range(1, n + 1):
            k = (1 - math.cos(math.pi * i / n)) / 2
            self.w.call("run_batch", ops=[{"tool": "reflect_set", "args": {"target": self.neck, "path": p, "value": round(a + b * k, 2)}} for p, a, b in zip(names, now, by)])
            time.sleep(.03)

    def show(self, state, now=None):
        """His mood: this avatar has nothing yet to show it with."""

    def think(self, on):
        pass

    def camera(self, on):
        pass

    def talk(self, on, player=None):
        """Resonite moves the lips of a user."""

    def loosen(self):
        pass

    def wave(self, side, seconds=2.6):
        """Waves a hand. Returns whether the mod can do that."""
        try:
            return self.w.call("user_wave", side=side, seconds=seconds)["waving"]
        except Exception as e:
            if self.w.lost:
                raise
            trouble("лапка, этот мод ещё не умеет махать:", e)
            return False

    def sniff(self, there=None, seconds=3.4):
        """His head goes quickly up and down before somebody."""
        if not self.neck:
            return False
        me = self.w.myself().get("headPosition")
        around, down = way(me, there) if me and there and way(me, there) else (heading(self.w.call("get_slot_transform", id=self.id)["global"]["rotation"]), 10)
        end = time.time() + seconds
        with self.beside:
            for n in range(40):
                self.toward(around + (6, 2, -5, -1)[n % 4], down + (12, -3)[n % 2])
                if time.time() > end:
                    break
            self.toward(around, down)
        return True

    def look_along(self, around, base=None):
        """Where he looks, in degrees of the world, straight ahead."""
        if self.neck:
            with self.beside:
                self.toward(around, 0)

    def close(self):
        """He stays where he is: he is not a thing of the program."""


class Clip:
    """A sound on the disk, for as long as somebody still wants it."""

    def __init__(self, file):
        self.file = file

    def __del__(self):
        try:
            self.file.unlink(missing_ok=True)
        except (OSError, AttributeError, TypeError):
            pass


class Microphone:
    """Where his voice goes instead of the players in the world, see mouth.Players."""

    def __init__(self, device):
        self.device, self.clips, self.on = device, {}, {}

    @staticmethod
    def there(device):
        """Whether this computer has such a sound device."""
        try:
            return bool(device) and device in subprocess.run(["pactl", "list", "short", "sinks"], capture_output=True, text=True, timeout=10).stdout.split()
        except (OSError, subprocess.SubprocessError):
            return False

    def bring(self, file):
        file = pathlib.Path(file)
        return Clip(pathlib.Path(shutil.copy(file, file.with_name(f"kept_{file.name}"))))

    def lay(self, i, clip):
        self.stop(i)
        self.clips[i] = clip

    def ready(self, i):
        return True

    def play(self, i):  # with its full strength: the sound server remembers how loud it was last, and Resonite takes a quiet voice for noise
        self.on[i] = subprocess.Popen(["paplay", f"--device={self.device}", "--volume=65536", "--latency-msec=100", str(self.clips[i].file)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def stop(self, i):
        if p := self.on.pop(i, None):
            if (code := p.poll()) is None:
                p.kill()
                p.wait(5)
            elif code > 0:
                raise RuntimeError(f"paplay: {code}")

    def pause(self, i):
        self.tell(i, signal.SIGSTOP)

    def resume(self, i):
        self.tell(i, signal.SIGCONT)

    def tell(self, i, what):
        if (p := self.on.get(i)) and p.poll() is None:
            p.send_signal(what)

    def player(self, i):
        return None

    def close(self):
        for i in list(self.on):
            try:
                self.stop(i)
            except RuntimeError:
                pass


def open_home(w, host):
    """His Home opens by itself only for his contacts, and only as long as the host is the only one among them. Returns whether it was opened now."""
    get = lambda p: w.call("reflect_get", target="Root", path="World." + p)["value"]
    if not (host and w.hosting and re.search(r" Home$", w.name) and get("AccessLevel") == "Private"):
        return False
    if not {c["key"] for c in get("Engine.Cloud.Contacts.contacts")} <= {host, w.myself()["id"], *ALWAYS}:
        return False
    for p, v in (("AccessLevel", "Contacts"), ("HideFromListing", False)):
        w.call("reflect_set", target="Root", path="World." + p, value=v)
    return True


SWITCH = "/тело", "/body"  # typed in the console: his Resonite on, off, anew, or whether it runs


AGAIN = "/перезагрузка", "/reboot"          # the whole computer; keeper.py does it
AUTOSTART = "/автозапуск", "/autostart"


def resonite(how):
    """What to say about his Resonite on this computer. how: config.json, "resonite", see keeper.py, which starts and closes it."""
    if not (how or {}).get("command"):
        return "Resonite отсюда не включается: в настройках нет строки resonite"
    runs = subprocess.run(["systemctl", "--user", "-q", "is-active", how.get("service", "avatar-resonite")]).returncode == 0
    return "Resonite работает" if runs else "Resonite не запущен"
