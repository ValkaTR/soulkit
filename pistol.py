"""The pistol of a character: «достань пистолет», «постреляй по банкам», «жонглируй банкой», «стрельни в небо», «убери пистолет». Pew!

For a body that is a user of Resonite. The thing is hers from the barrel (pistol_model.py) to the noise (tools/pistol_art.py), lies in her wrist slot and goes with her; only she sees to it, and it is no tool of Resonite, so nobody is ever shot with it.
What it aims at are the things of physics.py. The barrel really points there, a little beside it now and then, and whatever stands first in that line gets the bullet. The casings are things with weight too, and so is the empty magazine.
Aimed at a person it shows a little flag."""
import math, pathlib, random, re, tempfile, threading, time

import pistol_model as model, pitch
from physics import xyz
from trouble import trouble
from turntable import back, times, turned

HERE = pathlib.Path(__file__).resolve().parent
ROUNDS = 7
FROM, OFF = 3.4, .011            # metres from which she shoots; metres beside the aim for every metre of the way
REST_, AIM_, FREE_ = ({"at": {"aside": .2, "up": -.6, "ahead": .3}, "fingers": {"up": -.35, "ahead": .94}, "back": {"aside": 1}},
                      {"at": {"aside": .07, "up": -.17, "ahead": .56}, "fingers": {"up": .06, "ahead": 1}, "back": {"aside": 1}},
                      {"at": {"aside": .0, "up": -.34, "ahead": .46}, "fingers": {"up": .5, "ahead": .6, "aside": -.3}, "back": {"aside": 1}})
TURNS = {"at": {"aside": .24, "up": -.3, "ahead": .4}, "fingers": {"up": .1, "ahead": 1}, "back": {"aside": 1}}
UPRIGHT = {**xyz(0, 0, 0), "w": 1}
CASES = 21                       # so many casings lie about at most
JUGGLES, TOSSED = 7, 4.1         # shots that keep a tin in the air; metres a second upwards with each

GUN = r"\b(?:пистолет\w*|пистолек\w*|пистолетик\w*|пистик\w*|дигл\w*|ствол(?:ом|а|у)?|пушк(?:а|у|ой|и)|desert eagle|deagle|pistol|handgun|gun)\b"
SHOOT = r"\b(?:(?:по|под|рас|вы|при)?стреляй(?:те|-ка)?|(?:вы|под|при)стрели(?:те)?|стрельни(?:те|-ка)?|пострелять|стрелять|постреляем|постреляешь|пальни|пали|шмальни|бахни|shoot(?! down)|shoot down|fire(?= at| up| in)|open fire|gun down|blast|пиу|pew)\b"
AIR = r"\b(?:жонглир\w*|поджонглир\w*|juggl\w*)\b"
FLYING = r"\b(?:на лету|в воздухе|не дай\w* (?:ей |банке )?упасть|mid-?air|in the air|keep it up)\b"
SKY = r"\b(?:в небо|в воздух|вверх|в потолок|at the sky|into the (?:air|sky)|up)\b"
PERSON = r"\b(?:в меня|в нас|по мне|at me|at us)\b"
TAKE = r"\b(?:достань|доставай|возьми|бери|вытащи|вынь|покажи|вооружись|хочу увидеть|take out|take|draw|grab|get|pull out|show)\b"
AWAY = r"\b(?:убери|спрячь|убирай|прячь|опусти|положи|put away|put down|holster|hide|drop)\b"
NO = re.compile(r"\bне (?:надо|нужно|стреляй|пали|доставай|трогай)\b|\b(?:don['’]?t|do not|stop)\b|^\W*(?:\w+, )?(?:почему|зачем|как|кто|где|why|how|who|where|what)\b|\b(?:застрел\w*|самоуби\w*|в голову|себя|себе|kill|myself|yourself|school|suicid\w*|war|войн\w*)\b", re.I)

TOLD = {"ru": {"shoot": "Тебя просят пострелять, и ты уже это делаешь: достаёшь свой большой серебряный пистолет, встаёшь напротив и целишься. Чем кончится, ещё не известно. Скажи об этом одной короткой азартной фразой.\n",
               "juggle": "Тебя просят показать трюк, и ты уже начинаешь: выстрелами из пистолета не даёшь консервной банке упасть. Чем кончится, ещё не известно. Скажи об этом одной короткой азартной фразой.\n",
               "person": "Тебя просят выстрелить в живого. Ты так не делаешь: из твоего пистолета сейчас выскочит флажок с надписью «БАХ!». Ответь одной короткой шуткой.\n",
               "take": "Ты достаёшь свой большой серебряный пистолет. Скажи об этом одной короткой фразой.\n", "away": "Ты убираешь свой пистолет. Скажи об этом одной короткой фразой.\n", "none": "Пистолета у тебя в лапе сейчас нет. Скажи об этом одной короткой фразой.\n"},
        "en": {"shoot": "They ask you to shoot, and you are at it already: you draw your big silver pistol, stand opposite and aim. How it ends is not known yet. Say so in one short keen sentence.\n",
               "juggle": "They ask you for a trick, and you are starting already: you keep a tin in the air by shooting at it with your pistol. How it ends is not known yet. Say so in one short keen sentence.\n",
               "person": "They ask you to shoot at somebody alive. You do not do that: a little flag saying \"BANG!\" will now pop out of your pistol. Answer with one short joke.\n",
               "take": "You draw your big silver pistol. Say so in one short sentence.\n", "away": "You put your pistol away. Say so in one short sentence.\n", "none": "You have no pistol in your paw now. Say so in one short sentence.\n"}}
SAYS = {"ru": {"all": "Чисто! Все до одной!", "hit": "Пиу-пиу! Минус {n}!", "miss": "Мимо! Ветер!", "no": "Не вижу, куда стрелять.", "juggle": "{n} подряд, и ни разу не упала!", "dropped": "Эх, упала! Продержалась {n}.", "flag": "БАХ!"},
        "en": {"all": "Clear! Every single one!", "hit": "Pew pew! {n} down!", "miss": "Missed! It was the wind!", "no": "I see nothing to shoot at.", "juggle": "{n} in a row, and it never fell!", "dropped": "Oh, it fell! It lasted {n}.", "flag": "BANG!"}}


def asked(text):
    """What these words want: "cans", "pyramid", "dominoes", "juggle", "sky", "person", "take", "away", or None."""
    t = (text or "").replace("ё", "е")
    has = lambda r: bool(re.search(r, t, re.I))
    if not t or len(t) > 120 or NO.search(t):
        return None
    at, gun, shoot = next((k for k, r in pitch.AT if has(r)), None), has(GUN), has(SHOOT)
    if (has(AIR) and (at == "cans" or gun)) or (at == "cans" and has(FLYING) and (shoot or gun)):
        return "juggle"
    if shoot and has(PERSON):
        return "person"
    if at and (shoot or gun and (pitch.HITS.search(t) or pitch.THROWS.search(t))):
        return at
    if shoot and has(SKY):
        return "sky"
    if gun and has(AWAY):
        return "away"
    if gun and has(TAKE):
        return "take"
    return "cans" if shoot and (gun or len(t.split()) <= 3) and not has(r"\b(?:из|по|в|at|the|a|photo|picture|film|видео|фото)\b") or shoot and gun and has(r"\bиз\b") else None


def facing(d):
    """The turn that looks along d, upright."""
    yaw, up = math.atan2(d["x"], d["z"]) / 2, -math.asin(max(-1, min(1, d["y"]))) / 2
    return times({**xyz(0, math.sin(yaw), 0), "w": math.cos(yaw)}, {**xyz(math.sin(up), 0, 0), "w": math.cos(up)})


def tip(degrees):
    """Muzzle up by so much."""
    a = -math.radians(degrees) / 2
    return {**xyz(math.sin(a), 0, 0), "w": math.cos(a)}


def unit(a, b):
    d = {k: b[k] - a[k] for k in "xyz"}
    long = math.hypot(*d.values()) or 1
    return {k: x / long for k, x in d.items()}


def mm(x, y, z):
    return xyz(*(v * model.SIZE for v in (x, y, z)))


class Pistol(pitch.Pitch):
    """Made once for a world; it is built when it is first drawn."""
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.ids, self.side, self.wrist, self.rounds = None, None, None, ROUNDS
        self.place, self.size, self.line = xyz(0, 0, 0), 1, None   # where it lies in the wrist; how large that slot is; (muzzle, direction) as last aimed
        self.cases, self.beat = [], threading.Lock()

    def ops(self, *ops):
        return self.things.batch([{"tool": t, "args": a} for t, a in ops])

    # -- the thing itself

    def build(self, wrist):
        send = lambda f: self.w.call("import_file", world=None, path=str(f))["url"]
        shapes, urls = model.shapes(), {}
        with tempfile.TemporaryDirectory(prefix="soulkit_pistol_") as d:
            for name, (shape, _, _) in shapes.items():
                f = pathlib.Path(d) / f"pistol_{name}.meshx"
                f.write_bytes(shape.bytes())
                urls[name] = send(f)
        metal = lambda i, c, m, s, **more: {"id": i, "type": "PBS_Metallic", "members": {"AlbedoColor": [*c, 1], "Metallic": m, "Smoothness": s, **more}}
        light = lambda i, c, a: {"id": i, "type": "UnlitMaterial", "members": {"TintColor": [*c, a], "BlendMode": "Additive", "Sidedness": "Double"}}
        parts = [metal("steel", (.72, .74, .78), .92, .72), metal("dark", (.03, .03, .035), .35, .5), metal("ember", (1, .35, .05), 0, .4, EmissiveColor=[1.6, .5, .06, 1]), metal("cloth", (.96, .94, .88), 0, .1),
                 light("fire", (1, .62, .18), 1), light("trace", (1, .8, .4), .8)]
        slot = lambda i, name, parent, at=(0, 0, 0), components=(), **more: {"id": i, "name": name, "parent": parent, "position": mm(*at), "components": list(components), **more}
        slots = [{"id": "gun", "name": "Pistol", "parent": wrist, "persistent": False, "active": False, "components": parts}, slot("kick", "Kick", "@gun")]
        slots += [slot("slide", "Slide", "@kick"), slot("magazine", "Magazine", "@kick"), slot("muzzle", "Muzzle", "@kick", model.MUZZLE)]
        on, paint = {"gun": "@kick", "slide": "@slide", "magazine": "@magazine"}, []
        for name, (_, material, part) in shapes.items():
            slots.append(slot(f"s_{name}", name.title(), on[part], components=[{"id": f"m_{name}", "type": "StaticMesh", "members": {"URL": urls[name]}}, {"id": f"r_{name}", "type": "MeshRenderer", "members": {"Mesh": f"@m_{name}"}}]))
            paint.append((f"r_{name}", material))
        def bit(i, name, parent, mesh, material, at=(0, 0, 0), on=False, **members):
            slots.append(slot(i, name, parent, at, [{"id": f"m_{i}", "type": mesh, "members": members}, {"id": f"r_{i}", "type": "MeshRenderer", "members": {"Mesh": f"@m_{i}"}}], active=on))
            paint.append((f"r_{i}", material))
        slots.append(slot("flash", "Flash", "@muzzle", active=False, components=[{"id": "lamp", "type": "Light", "members": {"LightType": "Point", "Color": [1, .65, .25, 1], "Intensity": 3, "Range": 4}}]))
        for k, (r, long) in enumerate(((.035, .16), (.06, .07))):
            i = f"flame{k}"
            bit(i, "Flame", "@flash", "ConeMesh", "fire", on=True, RadiusBase=r, RadiusTop=.002, Height=long, Sides=7)
            slots[-1].update(position=xyz(0, 0, long / 2), rotation={**xyz(math.sin(math.pi / 4), 0, 0), "w": math.cos(math.pi / 4)})
        bit("tracer", "Tracer", "@muzzle", "BoxMesh", "trace", Size=xyz(.006, .006, 1))
        bit("flag", "Flag", "@muzzle", "BoxMesh", "cloth", Size=xyz(.004, .13, .2))
        slots[-1]["position"] = xyz(0, -.05, .13)
        for k, side in enumerate((1, -1)):
            half = math.pi / 4 * side
            slots.append({"id": f"word{k}", "name": "Word", "parent": "@flag", "position": xyz(-.0035 * side, 0, 0), "rotation": {**xyz(0, math.sin(half), 0), "w": math.cos(half)}, "components": [
                {"id": f"text{k}", "type": "TextRenderer", "members": {"Text": "BANG!", "Size": .55, "Color": [.8, .1, .08, 1], "HorizontalAlign": "Center", "VerticalAlign": "Middle"}}]})
        for s in ("shot", "empty", "out", "in", "slide"):
            slots[0]["components"].append({"id": f"c_{s}", "type": "StaticAudioClip", "members": {"URL": send(HERE / "sounds" / f"pistol_{s}.wav")}})
        slots[0]["components"].append({"id": "c_eagle", "type": "StaticAudioClip", "members": {"URL": send(HERE / "sounds/eagle.wav")}})
        for i, loud, far in (*((f"shot{k}", .8, 45) for k in range(3)), ("empty", .4, 10), ("out", .5, 12), ("in", .6, 14), ("slide", .6, 16), ("eagle", .55, 40)):
            slots.append(slot(f"a_{i}", "Sound", "@gun", components=[{"id": f"p_{i}", "type": "AudioClipPlayer", "members": {"Clip": f"@c_{i.rstrip('012')}"}},
                                                                     {"id": f"o_{i}", "type": "AudioOutput", "members": {"Source": f"@p_{i}", "Volume": loud, "MinDistance": 1.5, "MaxDistance": float(far), "DistanceSpace": "Global", "DopplerLevel": 0.}}]))
        r = self.w.call("bulk_build", undoable=False, spec={"slots": slots})
        ids = r["ids"]
        if r.get("memberErrors"):
            self.w.call("destroy", id=ids["gun"], undoable=False)
            raise ValueError(str(r["memberErrors"])[:400])
        self.ops(*(("edit_list", {"id": ids[c], "member": "Materials", "values": [{"$ref": ids[m]}], "undoable": False}) for c, m in paint))
        return ids

    def play(self, *names):
        return [("call_method", {"target": self.ids[f"p_{n}"], "method": "Play", "args": []}) for n in names]

    def there(self):
        """Whether it still lies in the paw: after a respawn it does not."""
        if not self.ids:
            return False
        try:
            s = self.w.call("get_slot", id=self.ids["gun"], depth=0)
            return s.get("parent") == self.wrist == self.body.slots.get("Left wrist" if self.side == "left" else "Right wrist")
        except KeyError:
            return False
        except Exception as e:
            if getattr(self.w, "lost", None):
                raise
            return trouble("пистолет:", e, 300) or False

    def draw(self, side):
        """Into the paw, if it is not there. Returns whether it is."""
        if self.there():
            return True
        wrist = self.body.slots.get("Left wrist" if side == "left" else "Right wrist")
        if not wrist:
            return False
        self.ids, self.side, self.wrist, self.rounds = self.build(wrist), side, wrist, ROUNDS
        self.hand(side, REST_)
        time.sleep(.5)
        self.place, self.size = self.palm(wrist, .025)
        self.rest()
        self.ops(("update_slot", {"id": self.ids["gun"], "active": True}), *self.play("slide"))
        return True

    def away(self):
        if not self.ids:
            return False
        ids, self.ids = self.ids, None
        try:
            self.hand(self.side)
            self.w.call("destroy", id=ids["gun"], undoable=False)
        except KeyError:
            pass
        return True

    # -- pointing it

    def grip(self):
        """(where the palm is, how the wrist is turned) in the world."""
        o = self.w.call("get_slot_transform", id=self.wrist)["global"]
        p = turned(o["rotation"], {k: self.place[k] * self.size for k in "xyz"})
        return {k: o["position"][k] + p[k] for k in "xyz"}, o["rotation"]

    def point(self, at):
        """The barrel looks exactly there."""
        palm, wrist = self.grip()
        high, way = model.MUZZLE[1] * model.SIZE, unit(palm, at)
        for _ in range(3):  # the barrel lies above the palm
            q = facing(way)
            up = turned(q, xyz(0, high, 0))
            way = unit({k: palm[k] + up[k] for k in "xyz"}, at)
        q = facing(way)
        out = turned(q, mm(*model.MUZZLE))
        self.line = {k: palm[k] + out[k] for k in "xyz"}, way
        self.ops(("update_slot", {"id": self.ids["gun"], "position": self.place, "rotation": times(back(wrist), q), "scale": xyz(*[1 / self.size] * 3)}))

    def rest(self):
        """Down beside the hip, and the barrel to the ground."""
        self.hand(self.side, REST_)
        time.sleep(.35)
        here = self.feet()
        ahead = turned(here["rotation"], xyz(0, 0, 2.2))
        self.point({k: here["position"][k] + ahead[k] for k in "xyz"})

    # -- pew

    def fire(self, error=xyz(0, 0, 0), strike=None):
        """One shot along the barrel. strike(): what it does instead of hitting whatever is in the way; returns where it went. Returns the thing that was hit."""
        if self.rounds <= 0:
            self.reload()
        muzzle, way = self.line
        way = unit(xyz(0, 0, 0), {k: way[k] + error[k] for k in "xyz"})
        self.rounds -= 1
        if strike:
            met = strike()
        else:
            met = self.things.shot(muzzle, way)
        far = math.dist(muzzle.values(), met[1].values()) if met else 25
        voice = f"shot{self.rounds % 3}"
        i, slide = self.ids, mm(0, 0, -model.BACK)
        self.ops(*self.play(voice), ("update_slot", {"id": i["flash"], "active": True, "rotation": {**xyz(0, 0, math.sin(s := self.chance.random() * 3)), "w": math.cos(s)}}), ("update_slot", {"id": i["slide"], "position": slide}), ("update_slot", {"id": i["kick"], "rotation": tip(13)}),
                 ("update_slot", {"id": i["tracer"], "active": True, "position": xyz(0, 0, far / 2), "scale": xyz(1, 1, far)}))
        threading.Thread(target=self.settle, args=(i, self.rounds == 0), daemon=True).start()
        self.casing(muzzle, way)
        return met and met[0]

    def settle(self, i, last):
        """After the shot: the flash is gone, the slide comes back, the paw sinks. The slide stays open after the last round."""
        try:
            with self.beat:
                time.sleep(.045)
                self.ops(("update_slot", {"id": i["flash"], "active": False}), ("update_slot", {"id": i["tracer"], "active": False}), *(() if last else (("update_slot", {"id": i["slide"], "position": mm(0, 0, -model.BACK / 2)}),)), ("update_slot", {"id": i["kick"], "rotation": tip(9)}))
                for a in (5, 2, 0):
                    time.sleep(.03)
                    self.ops(*(() if last else (("update_slot", {"id": i["slide"], "position": xyz(0, 0, 0)}),)), ("update_slot", {"id": i["kick"], "rotation": tip(a)}))
        except Exception as e:
            if not getattr(self.w, "lost", None):
                trouble("пистолет:", e, 300)

    def casing(self, muzzle, way):
        q = facing(way)
        port = turned(q, mm(model.PORT[0] - model.MUZZLE[0], model.PORT[1] - model.MUZZLE[1], model.PORT[2] - model.MUZZLE[2]))
        flat_ = times(q, {**xyz(math.sin(math.pi / 4), 0, 0), "w": math.cos(math.pi / 4)})
        r = self.chance.uniform
        self.cases.append(self.spill(("tin", (.0085, .034), .02, "brass"), {k: muzzle[k] + port[k] for k in "xyz"}, flat_, turned(q, xyz(r(1.3, 2.1), r(1.6, 2.3), r(-.7, -.1))), [r(-9, 9) for _ in range(3)]))
        while len(self.cases) > CASES:
            with self.things.gate:
                t = self.cases.pop(0)
                if t and self.things.newton and t.twin in self.things.things and not t.held:
                    self.things.fading.go([t])

    def spill(self, thing, p, q, v, spin):
        """A new thing with weight that comes out of the pistol."""
        try:
            with self.things.gate:
                if not self.things.newton:
                    return None
                t = self.things.place([thing], [(p, q)])[0]
                self.things.newton.speed(t.twin, v, spin)
                self.things.spread(p, v)
                return t
        except (KeyError, ValueError) as e:
            return trouble("гильза:", e, 300)

    def reload(self, spare=None):
        """The empty magazine falls out, the other paw brings a new one, and the slide snaps forward."""
        with self.beat:  # the last shot has settled
            i, (palm, _), q = self.ids, self.grip(), facing(self.line[1])
        other = "right" if self.side == "left" else "left"
        down = turned(q, mm(0, model.WELL[1], model.WELL[0]))
        self.ops(*self.play("out"), ("update_slot", {"id": i["magazine"], "active": False}))
        self.spill(("box", tuple(x * model.SIZE for x in (26, 105, 50)), .25, "iron case"), {k: palm[k] + down[k] for k in "xyz"}, q, turned(q, xyz(0, -1, -.15)), [self.chance.uniform(-2, 2) for _ in range(3)])
        if self.free(other):
            self.hand(other, FREE_)
        time.sleep(.55)
        for k in (1, .66, .33, 0):
            self.ops(("update_slot", {"id": i["magazine"], "active": True, "position": mm(0, model.SLANT[1] * k, model.SLANT[0] * k)}), *(self.play("in") if k == .66 else ()))
            time.sleep(.035)
        time.sleep(.3)
        self.ops(*self.play("slide"), ("update_slot", {"id": i["slide"], "position": mm(0, 0, -model.BACK)}))
        time.sleep(.17)
        self.ops(("update_slot", {"id": i["slide"], "position": xyz(0, 0, 0)}), ("update_slot", {"id": i["kick"], "rotation": tip(-4)}))
        if self.free(other):
            self.hand(other)
        time.sleep(.12)
        self.ops(("update_slot", {"id": i["kick"], "rotation": UPRIGHT}))
        self.rounds = ROUNDS

    def free(self, side):
        """Whether that paw may help; live.py knows what it holds."""
        return True

    def twirl(self, turns=2, seconds=.75):
        """Around the finger, as in the films."""
        self.hand(self.side, TURNS)
        n = int(seconds / .03)
        for k in range(1, n + 1):
            self.ops(("update_slot", {"id": self.ids["kick"], "rotation": tip(360 * turns * (1 - math.cos(math.pi * k / n)) / 2)}))
            time.sleep(.022)
        self.ops(("update_slot", {"id": self.ids["kick"], "rotation": UPRIGHT}))

    # -- what she does with it

    def stand_off(self, goal, head, stop):
        me = self.feet()["position"]
        if abs(pitch.flat(me, goal) - FROM) > .6:
            for line in (me, head() or me):
                if pitch.flat(line, goal) > .3 and self.walk(pitch.beside(line, goal, FROM), stop):
                    break
        self.look(goal)
        self.hand(self.side, AIM_)
        time.sleep(.75)

    def shoot(self, at, head, stop, say):
        """One after the other, until nothing stands. Returns how many were hit."""
        group = self.aims(at)
        if not group:
            return say("no")
        before = {t.twin: dict(t.p) for t in group}
        self.stand_off({k: sum(t.p[k] for t in group) / len(group) for k in "xyz"}, head, stop)
        tries, down = 0, set()  # down: whatever has been hit once counts, wherever it comes to lie
        def moved(t):
            if t.twin not in self.things.things or math.dist(t.p.values(), before[t.twin].values()) > pitch.MOVED:
                down.add(t.twin)
            return t.twin in down
        most = {"cans": 16, "pyramid": 14, "dominoes": 3}[at]
        while tries < most and not stop():
            left = [t for t in group if not moved(t) and not t.held]
            if not left:
                break
            t = max(left, key=lambda t: t.p["y"] + self.chance.uniform(0, .05)) if at != "dominoes" else min(left, key=lambda t: pitch.flat(t.p, group[0].p))
            self.point(t.p)
            time.sleep(.16)
            if self.rounds <= 0:
                self.reload()
                self.point(t.p)
                time.sleep(.1)
            off = lambda: self.chance.gauss(0, OFF)
            self.fire(xyz(off(), off(), off()))
            tries += 1
            time.sleep(.3)
        time.sleep(.9)
        n = sum(map(moved, group))
        print(f"пистолет: {at}, выстрелов {tries}, задето {n} из {len(group)}", flush=True)
        if n == len(group) and not stop():
            self.ops(*self.play("eagle"))
            self.twirl()
            say("all", n)
        else:
            say("hit" if n else "miss", n)
        return n

    def juggle(self, head, stop, say):
        """A tin is kept in the air by shots from below."""
        t = max(self.aims("cans"), key=lambda t: t.p["y"], default=None)
        if not t:
            return say("no")
        self.stand_off(t.p, head, stop)
        if self.rounds < ROUNDS:
            self.point(t.p)
            self.reload()
        home, n = {**t.p, "y": t.p["y"] + .25}, 0
        def up(last=False):
            def strike():
                with self.things.gate:
                    if t.twin not in self.things.things or t.held:
                        return None
                    _, way = self.line
                    want = {k: way[k] * 9 + (2.5 if k == "y" else 0) for k in "xyz"} if last else {**{k: 1.1 * (home[k] - t.p[k]) for k in "xz"}, "y": TOSSED}
                    low = {**t.p, "y": t.p["y"] - .02}
                    self.things.newton.push(t.twin, {k: low[k] + self.chance.uniform(-.02, .02) for k in "xyz"}, {k: t.mass * (want[k] - t.v[k]) for k in "xyz"})
                    self.things.touched = time.monotonic()
                    return t, low
            return strike
        while n < JUGGLES and not stop():
            self.point(t.p)
            end = time.monotonic() + 2.5
            while n and time.monotonic() < end and not (t.v["y"] < -1.2 and t.p["y"] < home["y"] + .35):  # it is on its way down again
                self.point({k: t.p[k] + t.v[k] * .03 for k in "xyz"})
                time.sleep(.03)
            if n and t.p["y"] < home["y"] - .45 or t.held or t.twin not in self.things.things:
                break
            self.point({k: t.p[k] + t.v[k] * .02 for k in "xyz"})
            self.fire(strike=up(n == JUGGLES - 1))
            n += 1
            time.sleep(.12)
        print(f"пистолет: банка в воздухе, выстрелов {n}", flush=True)
        time.sleep(.5)
        if n == JUGGLES:
            self.ops(*self.play("eagle"))
            self.twirl(3, .9)
        say("juggle" if n == JUGGLES else "dropped", n)
        return n

    def sky(self, shots=3):
        here = self.feet()
        ahead = turned(here["rotation"], xyz(0, 3, 1))
        self.hand(self.side, {"at": {"aside": .22, "up": .2, "ahead": .2}, "fingers": {"up": 1, "ahead": .3}, "back": {"aside": 1}})
        time.sleep(.7)
        for _ in range(shots):
            p, _ = self.grip()
            self.point({k: p[k] + ahead[k] for k in "xyz"})
            self.fire()
            time.sleep(.28)

    def banner(self, at, word, seconds=3.5):
        """For people there is only a flag."""
        self.look(at)
        self.hand(self.side, AIM_)
        time.sleep(.7)
        self.point({**at, "y": at["y"] + .5})
        self.ops(*(("set_member", {"id": self.ids[f"text{k}"], "member": "Text", "value": word, "undoable": False}) for k in (0, 1)), ("update_slot", {"id": self.ids["flag"], "active": True}), *self.play("empty"))
        time.sleep(seconds)
        self.ops(("update_slot", {"id": self.ids["flag"], "active": False}))

    def act(self, what, side, head, stop=lambda: False, say=lambda key, n=0: None, lang="ru"):
        """All of it; slow. what: see asked()."""
        if what == "away":
            return self.away()
        if not self.draw(side):
            return say("no")
        try:
            if what in pitch.SHAPE:
                return self.shoot(what, head, stop, say)
            if what == "juggle":
                return self.juggle(head, stop, say)
            if what == "sky":
                return self.sky()
            if what == "person":
                return self.banner(head() or self.feet()["position"], SAYS[lang]["flag"])
        finally:
            if self.ids and not getattr(self.w, "lost", None):
                self.rest()
