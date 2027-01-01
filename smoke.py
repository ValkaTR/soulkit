"""A cigarette and a lighter in the paws: «закури», «потуши сигарету», and an answer of one's own for whoever says «здесь не курят».

For a body that is a user of Resonite. What there is lies in smoke/ of the character's folder: smoke.json and the .resonitepackage files it names. Without that folder nothing here does anything.
The things are other people's work as a rule, so the folder stays out of git.
  {"cigarette": {"file": "cigarette.resonitepackage", "size": 2.5, "start": 0, "burns": "root", "tip": "fire", "breath": "breath"},
   "lighter": {"file": "lighter.resonitepackage", "size": 2.5, "flick": 0, "lid": 1, "flame": "pivot", "at": "flame"},
   "mouth": [aside, up, ahead], "lines": ["..."], "hit": ["..."], "forbidden": {"words": "здесь не курят", "says": "...", "music": "cool.wav"}}
start, flick, lid: which of the CallInputs in the thing does that, counted from 0. burns: the slot whose ValueField<bool> says that it burns; tip: where; breath: a slot with particles to breathe out.
flame: the slot that is active while the lighter burns; at: where the flame is. size: how many times larger than it was made. mouth: metres from the slot of the head, as the head is turned.
lines: what he sometimes says while he smokes; hit: when somebody throws the stub at him.
The lighter is a real one: the lid opens, it takes a flick or three, and it is the flame that lights the cigarette."""
import json, math, pathlib, random, re, threading, time

import fading, physics, pitch, steps
from physics import xyz
from pistol import unit
from trouble import trouble
from turntable import back, times, turned

FOLDER, TAG, PATIENCE = "smoke", "soulkit smoke", 60000
MOUTH = (.03, -.03, .25)
LASTS, EVERY, DRAG = 280, (9, 20), 1.7    # seconds a cigarette is smoked; between two drags; a drag itself
FAST, SPIN, LIES, THIN = 2.6, 11, 9, .004  # a stub: metres a second from the paw, its spin, seconds it lies there, half its thickness as it was made
GRIP, NEAR, FRESH = .035, .42, 120         # metres: how thick the stub is for a hand that wants it; so near him it has hit him; seconds he remembers that
PLAYS = 30                                # seconds after which the music is cleared away
BREATH, THICK = 1.8, .2                   # how large the smoke of his breath is beside that of the cigarette as it was made; how thick
THREAD = 2.5                              # seconds the thread of smoke from the tip lasts
FLICKS, LINE = 6, .5                      # so often the lighter is tried; how likely one of his lines is during one cigarette
# where the paws are, for somebody 1.6 m high
LOW = {"at": {"aside": .24, "up": -.52, "ahead": .36}, "fingers": {"up": .45, "ahead": .9}, "back": {"aside": 1}}
LIPS = {"at": {"aside": .14, "up": -.27, "ahead": .25}, "fingers": {"up": .7, "ahead": .25, "aside": -.55}, "back": {"aside": .5, "ahead": .8}}
FLING = {"at": {"aside": .3, "up": -.38, "ahead": .5}, "fingers": {"up": .3, "ahead": 1}, "back": {"aside": 1}}
LIGHT = {"at": {"aside": .1, "up": -.3, "ahead": .5}, "fingers": {"up": .35, "ahead": .6, "aside": -.7}, "back": {"aside": .6, "ahead": .7}}

CIGARETTE = r"(?:сигарет\w*|сиг[уиа]\b|папирос\w*|окурок\w*|окурк\w*|бычок|cigarettes?\b|cigs?\b|smoke\b)"
ON = re.compile(rf"\b(?:закури(?:те|-ка|м)?|закуривай|покури(?:те|-ка|м)?|перекур\w*|кури|(?:достань|возьми|доставай|зажги|прикури|бери)\b.{{0,20}}\b{CIGARETTE}|light up|light (?:a|your|the) cig\w*|have a (?:smoke|cigarette)|smoke a cig\w*)\b", re.I)
OFF = re.compile(rf"\b(?:(?:потуши|затуши|туши|выброси|выкинь|убери|брось|гаси|погаси)\b.{{0,20}}\b{CIGARETTE}|(?:хватит|перестань|прекрати|бросай|кончай|заканчивай) (?:уже )?(?:курить|дымить)|не кури(?:те)?\b|не дыми\b|put (?:out|away) (?:the|your|that) (?:cig\w*|smoke)|stop smoking|don['’]?t smoke)", re.I)
NOT = re.compile(r"\bне (?:закуривай|доставай|бери|зажигай)\b|^\W*(?:\w+, )?(?:почему|зачем|как|кто|где|когда|why|how|who|where|when)\b", re.I)
TOLD = {"ru": {"on": "Тебя просят закурить, и ты уже это делаешь: достаёшь сигарету и зажигалку. Скажи об этом одной короткой фразой.\n", "off": "Ты гасишь сигарету. Скажи об этом одной короткой фразой.\n",
               "hit": "Только что кто-то рядом поднял твой окурок и кинул им в тебя, и попал. Это шутка, тебе не больно.\n",
               "already": "Ты уже куришь, сигарета у тебя в лапе. Скажи об этом одной короткой фразой.\n", "none": "Сигареты у тебя сейчас нет. Скажи об этом одной короткой фразой.\n", "card": "Ты сейчас куришь: в лапе тлеет сигарета. Это только игра в виртуальном мире.\n"},
        "en": {"on": "They ask you to light a cigarette, and you are at it already: you take out a cigarette and a lighter. Say so in one short sentence.\n", "off": "You put out your cigarette. Say so in one short sentence.\n",
               "hit": "Just now somebody near picked up the stub of your cigarette, threw it at you and hit. It was a joke, and did not hurt.\n",
               "already": "You are smoking already, the cigarette is in your paw. Say so in one short sentence.\n", "none": "You have no cigarette now. Say so in one short sentence.\n", "card": "You are smoking: a cigarette glows in your paw. It is only make-believe in a virtual world.\n"}}


def load(home):
    """What lies in smoke/, or {}."""
    try:
        x = json.loads((pathlib.Path(home) / FOLDER / "smoke.json").read_text())
        if all((pathlib.Path(home) / FOLDER / pathlib.Path(x[k]["file"]).name).is_file() for k in ("cigarette", "lighter")):
            return x
    except FileNotFoundError:
        pass
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        trouble("smoke.json:", e, 300)
    return {}


def asked(text, x):
    """What these words want: "on", "off", "forbidden" or None. x: see load()."""
    t = (text or "").replace("ё", "е")
    if not x or not t or len(t) > 120:
        return None
    if (words := (x.get("forbidden") or {}).get("words")) and re.search(words, t, re.I):
        return "forbidden"
    if OFF.search(t):
        return "off"
    return "on" if ON.search(t) and not NOT.search(t) else None


def along(d, side=xyz(0, 1, 0)):
    """The shortest turn that brings the unit vector side to d."""
    c = {"x": side["y"] * d["z"] - side["z"] * d["y"], "y": side["z"] * d["x"] - side["x"] * d["z"], "z": side["x"] * d["y"] - side["y"] * d["x"]}
    w = 1 + sum(side[k] * d[k] for k in "xyz")
    if w < 1e-6:
        return {**(xyz(1, 0, 0) if abs(side["x"]) < .9 else xyz(0, 1, 0)), "w": 0}
    n = math.sqrt(w * w + sum(v * v for v in c.values()))
    return {**{k: v / n for k, v in c.items()}, "w": w / n}


plus = lambda a, b, k=1: {c: a[c] + b[c] * k for c in "xyz"}


class Smoke:
    """Made once for a world."""
    def __init__(self, w, home, body, stand, say=lambda t: None, quiet=lambda: True, free=lambda side: True, things=lambda: None, chance=random):
        """body: avatar.Avatar; stand(): the slot that says where he stands; say(text): aloud; quiet(): nobody talks just now; free(side): whether nothing else is in that paw; things(): the physics.Physics, or None."""
        self.w, self.home, self.body, self.stand, self.say, self.quiet, self.free, self.things, self.chance = w, pathlib.Path(home), body, stand, say, quiet, free, things, chance
        self.lock, self.turn, self.ids, self.busy, self.sides, self.tune, self.neat = threading.RLock(), 0, [], False, (), None, False
        self.struck = -math.inf  # when somebody has last thrown a stub at him

    def all(self):
        return load(self.home)

    # -- the things

    def at(self, slot):
        return self.w.call("get_slot_transform", id=slot)["global"]

    def find(self, root, name):
        return next((s["id"] for s in self.w.call("find_slots", rootId=root, namePattern=f"^{re.escape(name)}$", limit=5)["matches"]), None)

    def shelf(self):
        for s in self.w.call("ls", id="Root")["children"]:
            if s["name"] == "Assets":
                return s["id"], {c["id"]: c["name"] for c in self.w.call("ls", id=s["id"])["children"]}
        return None, {}

    def clear(self):
        """Whatever an earlier life has left."""
        if self.all() and (root := self.body.id):
            for place in filter(None, (root, self.shelf()[0])):
                for s in self.w.call("find_slots", rootId=place, tagPattern=f"^{TAG}$")["matches"]:
                    self.w.call("destroy", id=s["id"], undoable=False)

    def unpack(self, x):
        """Out of sight. Returns {"id", "size", "calls"}: what its CallInputs start, in their order."""
        call, here = self.w.call, self.at(self.body.id)["position"]
        before = self.shelf()[1]
        thing = call("import_package", path=str(self.home / FOLDER / pathlib.Path(x["file"]).name), parentId=self.body.id, position=plus(here, xyz(0, -30, 0)), timeoutMs=PATIENCE)["root"]
        thing = thing["$ref"] if isinstance(thing, dict) else thing
        self.ids.append(thing)
        call("update_slot", id=thing, tag=TAG, persistent=False)
        for i, name in self.shelf()[1].items():
            if i not in before and name.endswith("- Assets"):
                self.ids.append(i)
                call("update_slot", id=i, tag=TAG, persistent=False)
        for kind in ("^Grabbable$", "Tool$"):  # nobody takes it out of the paw by mistake
            for c in call("find_components", rootId=thing, typePattern=kind, limit=20)["matches"]:
                call("update_component", id=c["id"], members={"Enabled": False})
        calls = [call("get_component", id=c["id"])["members"]["Target"]["target"]["$ref"] for c in call("find_components", rootId=thing, typePattern="^CallInput$", limit=20)["matches"]]
        return {"id": thing, "size": x.get("size", 1), "calls": calls, "ids": self.ids[self.ids.index(thing):]}

    def spot(self, thing, slot):
        """Where that slot is, seen from the thing, in metres at the size it was made."""
        a, b = self.at(thing), self.at(slot)
        return {k: v / (abs(a["scale"]["x"]) or 1) for k, v in turned(back(a["rotation"]), plus(b["position"], a["position"], -1)).items()}

    def lay(self, thing, slot, place, turn):
        """Into that slot, so that it is there in the world, turned like that, in its size."""
        o = self.at(slot)
        k, r = abs(o["scale"]["x"]) or 1, back(o["rotation"])
        here = {c: v / k for c, v in turned(r, plus(place, o["position"], -1)).items()}
        self.w.call("update_slot", id=thing["id"], parentId=slot, position=here, rotation=times(r, turn), scale=xyz(*[thing["size"] / k] * 3))

    def press(self, thing, n):
        self.w.call("fire", id=thing["calls"][n], settleMs=100)

    def drop(self, thing):
        if thing and thing["id"] in self.ids:
            self.ids.remove(thing["id"])
            try:
                self.w.call("destroy", id=thing["id"], undoable=False)
            except KeyError:
                pass

    # -- the body

    def hand(self, side, pose=None):
        self.w.call("user_hold", side=side, **(pose or {"stop": True}))

    def ways(self, aside, up, ahead):
        """A direction of the body as one of the world."""
        return unit(xyz(0, 0, 0), turned(self.at(self.stand())["rotation"], xyz(aside, up, ahead)))

    def wrist(self, side):
        return self.body.slots["Left wrist" if side == steps.LEFT else "Right wrist"]

    def palm(self, side, far):
        """The middle of the paw, so far from the wrist, in the world."""
        wrist = self.wrist(side)
        place, size = pitch.Pitch.palm(self, wrist, far - .05)
        o = self.at(wrist)
        return plus(o["position"], turned(o["rotation"], {k: v * size for k, v in place.items()}))

    def mouth(self, cig, side):
        """Between the lips, in the corner on that side."""
        head, s = self.body.slots["Head"], -1 if side == steps.LEFT else 1
        o, m = self.at(head), self.all().get("mouth") or MOUTH
        place = plus(o["position"], turned(o["rotation"], xyz(s * m[0], *m[1:])))
        self.lay(cig, head, place, along(turned(o["rotation"], unit(xyz(0, 0, 0), xyz(s * .28, -.12, 1))), cig["way"]))

    def fingers(self, cig, side):
        """Between the fingers, the tip up and away from him, as it lay there when the paw was down."""
        if "held" in cig:
            return self.w.call("update_slot", id=cig["id"], parentId=self.wrist(side), **cig["held"])
        s = -1 if side == steps.LEFT else 1
        d = self.ways(-s * .1, .8, .5)
        self.lay(cig, self.wrist(side), plus(self.palm(side, .13), d, -cig["long"] * .22), along(d, cig["way"]))
        o = self.w.call("get_slot", id=cig["id"], depth=0)
        cig["held"] = {k: o[k] for k in ("position", "rotation", "scale")}

    def puffs(self, breath):
        """Smoke out of the mouth. What is in the air already drifts away by itself."""
        if breath:
            self.w.call("update_component", id=breath, members={"Enabled": True})
            time.sleep(1.3)
            self.w.call("update_component", id=breath, members={"Enabled": False})

    def lungs(self, cig, x):
        """Its own breath, a copy that listens to us and not to the cigarette. Returns what has to be switched on for it."""
        if not (one := x.get("breath") and self.find(cig["id"], x["breath"])):
            return None
        call, head, wide = self.w.call, self.body.slots["Head"], self.at(one)["scale"]["x"]
        mine = call("cp", id=one, parentId=head, name="Breath")["$ref"]
        self.ids.append(mine)
        call("update_slot", id=mine, tag=TAG, persistent=False)
        for c in call("ls", id=mine)["children"]:
            if not c["name"].startswith("INJECTED"):  # those are parts of the particles; the rest is the logic of the cigarette
                call("destroy", id=c["id"], undoable=False)
        m, k = self.all().get("mouth") or MOUTH, abs(self.at(head)["scale"]["x"]) or 1
        call("update_slot", id=mine, position=xyz(0, *m[1:]), rotation=along(unit(xyz(0, 0, 0), xyz(0, -.1, 1)), xyz(0, 0, 1)), scale=xyz(*[wide * BREATH / k] * 3))
        for c in call("find_components", rootId=mine, typePattern="^UnlitMaterial$", limit=3)["matches"]:
            call("update_component", id=c["id"], members={"TintColor": [1, 1, 1, THICK]})
        return next((c["id"] for c in call("find_components", rootId=mine, typePattern="Emitter$", limit=3)["matches"]), None)

    # -- what he does

    def burns(self, cig):
        return bool(cig["burns"]) and self.w.call("get_component", id=cig["burns"])["members"]["Value"]["value"] is True

    def begin(self, side, other):
        """Takes both out and lights it. Returns (the cigarette, his breath)."""
        x, call = self.all(), self.w.call
        c, l = x["cigarette"], x["lighter"]
        cig = self.unpack(c)
        tip = self.spot(cig["id"], self.find(cig["id"], c["tip"]))
        cig["way"], cig["long"] = unit(xyz(0, 0, 0), tip), math.hypot(*tip.values()) * cig["size"]
        cig["tip"] = self.find(cig["id"], c["tip"])
        for m in call("find_components", rootId=cig["id"], typePattern="^LifetimeRangeInitializer$", limit=9)["matches"]:  # a long thread of smoke tears into lines all over the sky when a paw moves it
            if call("get_component", id=m["id"])["members"]["MaxValue"]["value"] > THREAD:
                call("update_component", id=m["id"], members={"MinValue": THREAD, "MaxValue": THREAD})
        root = self.find(cig["id"], c["burns"])
        cig["burns"] = next((m["id"] for m in call("find_components", rootId=root, typePattern="^ValueField<bool>$", limit=3)["matches"]), None)
        fire = self.unpack(l)
        flame = self.spot(fire["id"], self.find(fire["id"], l["at"]))
        breath = self.lungs(cig, c)
        self.check()
        self.hand(side, LOW)
        time.sleep(.6)
        self.fingers(cig, side)
        time.sleep(.5)
        self.hand(side, LIPS)
        time.sleep(.9)
        self.mouth(cig, side)
        time.sleep(.25)
        self.hand(side, LOW)
        self.check()
        if other:
            self.hand(other, LIGHT)
            time.sleep(.9)
            way = self.ways(0, 0, 1)
            upright = times(along(way, xyz(0, 0, 1)), {**xyz(0, 0, 0), "w": 1})
            self.lay(fire, self.wrist(other), plus(self.palm(other, .1), turned(upright, flame), -fire["size"] * .55), upright)
            time.sleep(.3)
            self.press(fire, l["lid"])
            pivot = self.find(fire["id"], l["flame"])
            for _ in range(FLICKS):
                time.sleep(.45)
                self.check()
                self.press(fire, l["flick"])
                time.sleep(.35)
                if call("get_slot", id=pivot, depth=0)["active"]:
                    break
            goal, now = self.at(cig["tip"])["position"], self.at(fire["id"])
            self.glide(fire, other, plus(goal, turned(now["rotation"], flame), -fire["size"]), now["rotation"])  # the flame under the tip
        for _ in range(6):
            time.sleep(.25)
            if self.burns(cig):
                break
        else:
            self.press(cig, c["start"])
        time.sleep(.5)
        if other:
            self.press(fire, l["lid"])
            time.sleep(.35)
            self.hand(other)
            time.sleep(.5)
            self.drop(fire)
        return cig, breath

    def glide(self, thing, side, place, turn, n=8):
        here = self.at(thing["id"])["position"]
        for k in range(1, n + 1):
            self.lay(thing, self.wrist(side), plus(here, plus(place, here, -1), k / n), turn)
            time.sleep(.03)

    def drag(self, cig, breath, side, there=False):
        """One drag. there: it is between the lips already."""
        if not there:
            self.hand(side, LIPS)
            time.sleep(.8)
            self.mouth(cig, side)
        time.sleep(DRAG)
        if there:
            self.hand(side, LIPS)
            time.sleep(.8)
        self.fingers(cig, side)
        self.hand(side, LOW)
        time.sleep(.7)
        self.puffs(breath)

    def check(self):
        if self.mine != self.turn:
            raise InterruptedError

    def light(self, side):
        """Begins to smoke, in a thread of its own. Returns whether he does."""
        with self.lock:
            if self.busy or not self.all():
                return False
            self.turn += 1
            self.mine, self.busy, self.neat = self.turn, True, False
        threading.Thread(target=self.smoke, args=(side,), daemon=True).start()
        return True

    def smoke(self, side):
        other = steps.RIGHT if side == steps.LEFT else steps.LEFT
        cig = None
        try:
            side, other = (other, None) if not self.free(side) else (side, other if self.free(other) else None)
            self.sides = tuple(filter(None, (side, other)))
            cig, breath = self.begin(side, other)
            self.sides = side,
            self.drag(cig, breath, side, there=True)
            ends, line = time.monotonic() + LASTS, self.chance.random() < LINE
            while time.monotonic() < ends and self.burns(cig):
                wait = time.monotonic() + self.chance.uniform(*EVERY)
                while time.monotonic() < wait:
                    time.sleep(.2)
                    self.check()
                if not self.free(side):
                    break
                if self.quiet():
                    self.drag(cig, breath, side)
                    if line and (lines := self.all().get("lines")) and self.quiet():
                        line = False
                        self.say(self.chance.choice(lines))
        except InterruptedError:
            pass
        except Exception as e:
            if not getattr(self.w, "lost", None):
                trouble("сигарета:", e, 300)
        finally:
            if cig and not self.neat and self.free(side):
                self.toss(cig, side)
            self.tidy()

    def toss(self, cig, side):
        """He flicks the stub away. It falls, lies there, smokes a little longer, and fades as in fading.py."""
        try:
            if self.w.call("get_slot", id=cig["id"], depth=0)["parent"] != self.wrist(side):
                self.hand(side, LIPS)
                time.sleep(.6)
                self.fingers(cig, side)
                self.hand(side, LOW)
                time.sleep(.6)
            s = -1 if side == steps.LEFT else 1
            fly = {k: v * FAST for k, v in self.ways(s * .45, .75, .8).items()}
            self.ids = [i for i in self.ids if i not in cig["ids"]]  # from here on it is no longer his
            for m in self.w.call("find_components", rootId=cig["id"], typePattern="Collider$", limit=20)["matches"]:  # or it would be its own floor
                self.w.call("update_component", id=m["id"], members={"Enabled": False})
            t = self.real(cig, side, fly)
            if not t:
                self.hand(side, FLING)
                time.sleep(.22)
            threading.Thread(target=self.watch if t else self.stub, args=(cig, t or fly), daemon=True).start()
            time.sleep(.35)
        except Exception as e:
            if not getattr(self.w, "lost", None):
                trouble("окурок:", e, 300)

    def real(self, cig, side, v):
        """The stub as a thing of physics.py: it has weight, rolls, knocks at tins, and people can take it and throw it back. Flicks it, and returns the Thing, or None where there is no physics."""
        things, mine = self.things(), None
        if not things or things.closed or not physics.library().exists():
            return None
        try:
            with things.gate:
                things.begin()
                here, p = self.at(self.stand())["position"], self.at(cig["id"])["position"]
                for key in {(int((q["x"] + x) // physics.TILE), int((q["z"] + z) // physics.TILE)) for q in (p, plus(p, v, .5)) for x in (-.5, .5) for z in (-.5, .5)}:
                    if key not in things.tiles or time.monotonic() - things.tiles[key][1] > physics.STALE:
                        things.measure(key, here["y"])
                self.hand(side, FLING)
                time.sleep(.22)
                o, half, up = self.at(cig["id"]), cig["long"] / 2, xyz(0, 1, 0)
                d = turned(o["rotation"], cig["way"])
                mine = things.place([("tin", (max(.009, THIN * cig["size"]), cig["long"]), .02, "stub")], [(plus(o["position"], d, half), along(d))])[0]
                for i, _ in mine.skins:  # what is seen is the cigarette itself
                    self.w.call("update_component", id=i, members={"Enabled": False})
                mine.skins = []
                for c in self.w.call("find_components", rootId=mine.slot, typePattern="^CylinderCollider$", limit=3)["matches"]:  # so thin, no hand would ever find it
                    self.w.call("update_component", id=c["id"], members={"Radius": GRIP})
                self.w.call("update_slot", id=cig["id"], parentId=mine.slot, position=xyz(0, -half, 0), rotation=along(up, cig["way"]), scale=xyz(*[cig["size"]] * 3))
                mine.marks, mine.wane = None, self.skins(cig["id"])  # its new child is no hole of a bullet
                things.newton.speed(mine.twin, v, [self.chance.uniform(-SPIN, SPIN) for _ in range(3)])
                things.spread(mine.p, v)
                return mine
        except Exception as e:
            if getattr(self.w, "lost", None):
                raise
            trouble("окурок с весом:", e, 300)
            if mine:
                self.w.call("update_slot", id=cig["id"], parentId=self.wrist(side), **cig["held"])
                things.drop([mine.twin])
            return None

    def watch(self, cig, t):
        """While the stub lies about: whether somebody throws it at him. Then its pictures go, too."""
        things, thrown = self.things(), 0
        try:
            while things.things.get(t.twin) is t:
                time.sleep(.03)
                if t.held:
                    if not t.carried:
                        thrown = math.inf
                elif thrown == math.inf:
                    thrown, feet, head = time.monotonic(), self.at(self.stand())["position"], self.at(self.body.slots["Head"])["position"]
                elif thrown and time.monotonic() - thrown < 2:
                    if feet["y"] + .1 < t.p["y"] < head["y"] + .35 and math.hypot(t.p["x"] - feet["x"], t.p["z"] - feet["z"]) < NEAR:
                        thrown = 0
                        with things.gate:  # it bounces off
                            if things.things.get(t.twin) is t and not t.held:
                                things.newton.speed(t.twin, {"x": t.v["x"] * -.25, "y": 1, "z": t.v["z"] * -.25}, [SPIN, 0, SPIN])
                        self.ouch()
        except Exception as e:
            if getattr(self.w, "lost", None):
                return
            trouble("окурок:", e, 300)
        self.sweep(cig["ids"])

    def ouch(self):
        """His own stub has hit him."""
        self.struck = time.monotonic()
        if lines := self.all().get("hit"):
            self.say(self.chance.choice(lines))

    def floor(self, p, top):
        """How high the ground is under that place. What is higher than top is no ground, but his own paw for instance."""
        try:
            hits = self.w.call("raycast", origin=plus(p, xyz(0, .1, 0)), direction=xyz(0, -1, 0), maxDistance=30)["hits"]
            return max(h["point"]["y"] for h in hits if h["normal"]["y"] > .5 and h["point"]["y"] < top)
        except (KeyError, ValueError, TypeError):
            return self.at(self.stand())["position"]["y"]

    def stub(self, cig, v):
        """Its way from the paw to nothing."""
        half = cig["long"] / 2
        try:
            o = self.at(cig["id"])
            d = turned(o["rotation"], cig["way"])
            p, flat = plus(o["position"], d, half), unit(xyz(0, 0, 0), {**v, "y": 0})
            top, low, seen, hops, turns, began, last = p["y"] - .35, None, p, 0, math.atan2(d["y"], sum(d[k] * flat[k] for k in "xz")), time.monotonic(), 0
            while (now := time.monotonic() - began) < 4:
                dt, last = max(.005, min(.08, now - last)), now
                p, v = plus(p, v, dt), plus(v, xyz(0, -9.8, 0), dt)
                if low is None or math.dist((p["x"], p["z"]), (seen["x"], seen["z"])) > .2:
                    low, seen = self.floor(p, top) + THIN * cig["size"], p
                if p["y"] <= low:
                    p, hops = {**p, "y": low}, hops + 1
                    if hops > 2:
                        break
                    v = {"x": v["x"] * .45, "y": v["y"] * -.3, "z": v["z"] * .45}
                turns += SPIN * dt
                d = {**{k: flat[k] * math.cos(turns) for k in "xz"}, "y": math.sin(turns)}
                self.lay(cig, "Root", plus(p, d, -half), along(d, cig["way"]))
                time.sleep(.02)
            d = {**{k: flat[k] * (1 if math.cos(turns) >= 0 else -1) for k in "xz"}, "y": 0}
            self.lay(cig, "Root", plus(p, d, -half), along(d, cig["way"]))
            time.sleep(LIES)
            self.fade(cig["id"])
        except Exception as e:
            if getattr(self.w, "lost", None):
                return
            trouble("окурок:", e, 300)
        self.sweep(cig["ids"])

    def sweep(self, ids):
        for i in ids:
            try:
                self.w.call("destroy", id=i, undoable=False)
            except Exception as e:
                if getattr(self.w, "lost", None):
                    return
                if "No element" not in str(e) and not isinstance(e, KeyError):  # gone already, together with what it lay in
                    trouble("окурок, прибрать:", e, 300)

    def skins(self, thing):
        """wane(k) for it and its smoke: k from 1, as it is, to 0, gone."""
        call, skins, clear = self.w.call, [], []
        for m in call("find_components", rootId=thing, typePattern="^(PBS_Metallic|PBS_Specular|UnlitMaterial)$", limit=20)["matches"]:
            name = "TintColor" if m.get("type") == "UnlitMaterial" else "AlbedoColor"
            c = call("get_component", id=m["id"])["members"][name]["value"]
            c = c.get("baseColor", c)
            if c["a"] > 0:
                skins.append((m["id"], name, c))
        def wane(k):
            for i, name, c in skins:
                if name == "AlbedoColor" and i not in clear:
                    clear.append(i)
                    call("update_component", id=i, members={"BlendMode": "Alpha"})
                call("update_component", id=i, members={name: [c["r"], c["g"], c["b"], round(c["a"] * k, 3)]})
        return wane

    def fade(self, thing):
        """It and its smoke grow transparent, evenly."""
        began, wane = time.monotonic(), self.skins(thing)
        while (k := (time.monotonic() - began) / fading.LASTS) < 1:
            wane(1 - k)
            time.sleep(fading.STEP)

    def tidy(self):
        ids, self.ids, sides, self.sides = self.ids, [], self.sides, ()
        for tool, args in (*(("user_hold", {"side": s, "stop": True}) for s in sides if self.free(s)), *(("destroy", {"id": i, "undoable": False}) for i in ids)):
            try:
                self.w.call(tool, **args)
            except Exception as e:
                if getattr(self.w, "lost", None):
                    break
                if "No element" in str(e) or isinstance(e, KeyError):
                    continue
                trouble("сигарета, прибрать:", e, 300)
        self.busy = False

    def away(self, wait=3, neat=False):
        """Puts it out. neat: no stub flies, for he is leaving himself. Returns whether there was one."""
        if not self.busy:
            return False
        self.neat = neat
        self.turn += 1
        end = time.monotonic() + wait
        while self.busy and time.monotonic() < end:
            time.sleep(.05)
        return True

    def music(self):
        """What is played behind an answer that deserves it. Takes as long as the music, at most PLAYS."""
        name = (self.all().get("forbidden") or {}).get("music")
        file = self.home / FOLDER / pathlib.Path(name or "-").name
        if not file.is_file():
            return
        call = self.w.call
        old, self.tune = self.tune, None
        self.sweep([old] if old else [])
        url = call("import_file", world=None, path=str(file))["url"]
        ids = call("bulk_build", undoable=False, spec={"slots": [{"id": "s", "name": "Cool", "parent": self.body.id, "persistent": False, "position": xyz(0, 1.2, 0), "components": [
            {"id": "c", "type": "StaticAudioClip", "members": {"URL": url}}, {"id": "p", "type": "AudioClipPlayer", "members": {"Clip": "@c"}},
            {"id": "o", "type": "AudioOutput", "members": {"Source": "@p", "Volume": .45, "MinDistance": 2., "MaxDistance": 25., "DistanceSpace": "Global", "DopplerLevel": 0.}}]}]})["ids"]
        self.tune = ids["s"]
        call("update_slot", id=ids["s"], tag=TAG)
        time.sleep(.3)
        call("call_method", target=ids["p"], method="Play", args=[])
        time.sleep(PLAYS)
        if self.tune == ids["s"]:
            self.tune = None
            call("destroy", id=ids["s"], undoable=False)
