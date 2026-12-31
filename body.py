"""Soul's body in the world: her avatar from characters/<id>/body/ (made by tools/make_body.py), and what her state looks like on it.

  the glow of her freckles   colour: warmth (blue-violet, ember, gold); strength: energy
  the fire on her tail       size: energy; colour as the freckles
  mist around her            a new feeling, for a minute, in its colour; it stays while she feels very good or bad
  a ring of sparks           she is thinking
  red eyes                   her camera is on
  hands and lips             she is speaking
  a waving paw, legs         she greets somebody, she walks: see steps.py

Another character may wear the same body in another skin: with look.json in his own body/ folder. All of it is optional:
  "like"   whose body/ gives every file that is not in his own
  "hues"   his colours instead of HUES
  "flame"  the size of the fire on the tail, 1 is hers
  "fade"   true: his eyes stop glowing while he feels bad
  "iris"   the colour of his eyes, red, green, blue
  "soft"   his bones without a shape to touch, instead of SOFT
and skin.png beside it is the coat itself.

A body needs only some of the parts. Without the ring of sparks the eyes shine brighter while they think. Pictures may lie in slots of their own, "Picture eyes" for eyes.png.
"""
import json, math, pathlib, re, threading, time
import character
from trouble import trouble

NAME = "Soul Body"
FILE = character.me.home / "body" / "none.brson"  # see wear()
LOOK = {}  # look.json
HUES = [(.2, (.3, .32, 1)), (.42, (.75, .3, .75)), (.6, (1, .45, .12)), (.8, (1, .68, .2)), (1, (1, .85, .4))]  # warmth -> colour
MIST_SECONDS = 60
SOFT = {"Muzzle": .068, "Ear2_[RL]": .11, r"tail\d(?:\.\d+)?": .08, "Tail fire": .08}  # bones without a shape to touch, and how big theirs is, in the units of the avatar


def wear(who):
    """Whose body it is. Without a file in body/ it is the simple floating one."""
    global NAME, FILE, LOOK
    home = who.home / "body"
    LOOK = {"home": home, **(json.loads((home / "look.json").read_text()) if (home / "look.json").exists() else {})}
    places = [home, *([character.ALL / LOOK["like"] / "body"] if LOOK.get("like") else [])]
    NAME, FILE = f"{who.stem} Body", next((f for p in places for f in sorted(p.glob("*.brson"))), home / "none.brson")


def part_of(name):
    """A file of the body: the character's own, or the one that comes with the body."""
    own = LOOK.get("home", FILE.parent) / name
    return own if own.exists() else FILE.parent / name


AMBER, RED = (.5, .29, .08), (2.6, .02, .01)  # her eyes
MOVES = "wave_left", "wave_right", "sniff", "walk"  # clips a saved avatar does not have: they are added when she wakes up, see limber()
LEGS = "Digi Knee Left", "Digi Knee Right"  # as in tools/body_motion.py
PICTURES = ("freckles", "eyes", "flame", "mist", "spark")  # colourless, made by tools/body_pictures.py


def colour(rgb, k=1, a=1):
    return {"baseColor": {"r": rgb[0] * k, "g": rgb[1] * k, "b": rgb[2] * k, "a": a}, "profile": "sRGB"}


def hue(warmth):
    hues = LOOK.get("hues") or HUES
    w = min(max(warmth, hues[0][0]), hues[-1][0])
    (a, x), (b, y) = next(p for p in zip(hues, hues[1:]) if w <= p[1][0])
    k = (w - a) / (b - a)
    return tuple(i + (j - i) * k for i, j in zip(x, y))


def look(energy, warmth, mist):
    """Her state as {part: value}, with nothing in it but numbers. mist: whether there is a feeling to show."""
    energy, warmth = round(energy, 2), round(warmth, 2)  # they drift all the time: send only what can be seen
    c = hue(warmth)
    size = (.55 + .9 * energy) * LOOK.get("flame", 1)
    return {"glow": colour(c, .35 + 1.7 * energy), "flame": colour(c, 1.6 + energy), "lamp": colour(c), "spark": colour(c, 3),
            "size": {"x": size, "y": size, "z": size}, "mist": colour([.45 + .55 * x for x in c], .4, .5), "misty": bool(mist or warmth > .88 or warmth < .32)}


def yaw(here, there, base=None):
    """The turn from one place to another, for something that hangs in a slot turned by base."""
    a = math.atan2(there["x"] - here["x"], there["z"] - here["z"]) - (2 * math.atan2(base["y"], base["w"]) if base else 0)
    return {"x": 0, "y": math.sin(a / 2), "z": 0, "w": math.cos(a / 2)}


class Body:
    user = False  # whether she is a user of Resonite herself, see avatar.py
    seeing = thinks = False  # the camera is on; thinking, for a body without a ring of sparks

    def __init__(self, w):
        """Load her into the world, at its origin; the caller puts her where she lives."""
        self.w, self.shown, self.felt, self.mist_until, self.speaking, self.low = w, {}, None, 0, False, False
        self.waving = self.walking = False
        self.lock = threading.RLock()  # her voice, her thoughts and her pulse all move the same body
        self.id = w.call("load_object", path=str(FILE), parentId="Root")["root"]["$ref"]
        try:
            w.call("update_slot", id=self.id, name=NAME, persistent=False)  # it may have been saved under another name
            self.parts, self.slots = {}, {}
            self.find(w.call("get_slot", id=self.id, depth=18))
            for part, kind in (("idle", "animx"), ("talk", "animx"), *((p.removeprefix("picture "), "png") for p in self.parts if p.startswith("picture ") and p != "picture coat")):
                w.set(self.parts[part if kind == "animx" else "picture " + part], URL=w.call("import_file", world=None, path=str(part_of(f"{part}.{kind}")))["url"])
            if (coat := part_of("skin.png")).exists():
                w.set(self.parts["picture coat"], URL=w.call("import_file", world=None, path=str(coat))["url"])
            url = w.call("import_file", world=None, path=str(part_of("coat.meshx")))["url"]  # the avatar's mesh, mended: see tools/mend_mesh
            w.set(self.parts["coat"], Mesh=w.call("attach_component", slotId=self.slots["Skin"], type="StaticMesh", members={"URL": url}))
            w.set(self.parts["animator"], Clip={"$ref": self.parts["idle"]})
            w.call("reflect_set", target=self.parts["animator"], path="Loop", value=True)
            w.call("call_method", target=self.parts["animator"], method="Play", args=[])
            self.loosen()
            self.limber()
            me = w.call("reflect_get", target="Root", path="World.LocalUser")["value"]["$ref"]
            w.set(self.parts["eyes"], SimulatingUser={"$ref": me})  # her eyes wander over the people around, and blink
        except Exception:
            self.close()
            raise

    def find(self, s):
        """The parts by their slot and kind; tools/make_body.py gives them their names and order."""
        name, kinds = s["name"], {}
        self.slots.setdefault(name, s["id"])
        for c in s.get("components") or []:
            if isinstance(c, dict):
                kinds.setdefault(c["type"], []).append(c["id"])
        if name == "Motion":
            self.parts["animator"] = kinds["Animator"][0]
            self.parts["idle"], self.parts["talk"] = kinds["StaticAnimationProvider"]
            self.bones = [(c, self.w.members(c)["Value"]["target"]["$ref"]) for c in kinds["SmoothValue<floatQ>"]]
        elif name == "Skin":
            self.parts.update(zip(("picture " + p for p in ("coat", *PICTURES)), kinds.get("StaticTexture2D", ())))
        elif name == "Mood":
            self.parts.update(zip(("glow", "iris", "flame", "lamp", "mist", "spark"), kinds["SmoothValue<colorX>"]))
            self.parts["size"], self.parts["turn"] = kinds["SmoothValue<float3>"][0], kinds["SmoothValue<floatQ>"][0]
        elif name.startswith("Picture "):
            self.parts[name.lower()] = kinds["StaticTexture2D"][0]
        for part, slot, kind in (("coat", "DeguBody", "SkinnedMeshRenderer"), ("coat", "Coat", "SkinnedMeshRenderer"), ("eyes", "Eye Manager", "EyeManager"), ("misty", "Mist emitter", "SphereEmitter"), ("ring", "Ring", "CircleEmitter"), ("lips", "Lips", "VisemeAnalyzer")):
            if name == slot:
                self.parts[part] = kinds[kind][0]
        for c in s["children"] if isinstance(s.get("children"), list) else []:
            self.find(c)

    def skin(self):
        """People can touch her anywhere: returns the button that is pressed then. The nose has one of its own, and the nearest one counts.
        The shapes on her bones come with the avatar, switched off; ears, muzzle and tail have none, so they get round ones."""
        soft = LOOK.get("soft") or SOFT
        found = self.w.call("find_components", rootId=self.id, typePattern="Collider$", limit=200)
        ops = [{"tool": "update_component", "args": {"id": c["id"], "members": {"Enabled": True}}} for c in next(v for v in found.values() if isinstance(v, list))]
        ops += [{"tool": "attach_component", "args": {"slotId": i, "type": "SphereCollider", "members": {"Radius": soft[part]}}}
                for name, i in self.slots.items() if (part := next((p for p in soft if re.fullmatch(p, name)), None))]
        self.w.call("run_batch", ops=ops)
        return self.w.call("attach_component", slotId=self.slots["CenteredRoot"], type="TouchButton", members={"AcceptPhysicalTouch": True, "AcceptRemoteTouch": True})["$ref"]

    def loosen(self):
        """Bind the bones anew. A loaded SmoothValue<floatQ> starts between two empty rotations, gets "not a number" and never moves again;
        letting go and binding again, in two steps, starts it afresh in everybody's Resonite."""
        for give in (False, True):
            self.w.call("run_batch", ops=[{"tool": "update_component", "args": {"id": c, "members": {"Value": {"$ref": f} if give else None}}} for c, f in self.bones])
            time.sleep(.1)

    def limber(self):
        """The clips for waving and walking, and the knees, which only these need. A body without such files, or an animator that will not have them, stays as it was."""
        try:
            bones = json.loads(part_of("skeleton.json").read_text()) if part_of("skeleton.json").exists() else {}
            called = lambda k: bones.get(k, {}).get("name", k)  # every avatar has names of its own for its bones
            motion, knees = self.slots["Motion"], [self.slots[called(k)] for k in LEGS if called(k) in self.slots]
            for name in (m for m in MOVES if part_of(f"{m}.animx").exists()):
                url = self.w.call("import_file", world=None, path=str(part_of(f"{name}.animx")))["url"]
                clip = self.w.call("attach_component", slotId=motion, type="StaticAnimationProvider", members={"URL": url})["$ref"]
                self.w.set(self.w.call("attach_component", slotId=motion, type="AssetLoader<Animation>")["$ref"], Asset={"$ref": clip})  # everybody has it before it is needed
                self.parts[name] = clip
            if not knees or not self.parts.get("walk"):
                return
            field = lambda i, name: self.w.members(i, ids=True)[name]["id"]
            aims = []
            for k in knees:
                turn = self.w.call("get_slot_transform", id=k)["local"]["rotation"]
                soft = self.w.call("attach_component", slotId=motion, type="SmoothValue<floatQ>", members={"Speed": 9.0, "TargetValue": turn})["$ref"]
                self.w.set(soft, Value={"$ref": self.w.call("reflect_get", target=k, path="Rotation_Field")["value"]["$ref"]})
                aims.append({"$ref": field(soft, "TargetValue")})
            self.w.call("edit_list", id=self.parts["animator"], member="Fields", ops=[{"action": "add", "value": a} for a in aims], undoable=False)
        except Exception as e:
            if getattr(self.w, "lost", None):
                raise
            trouble("тело, лапки без движений:", e, 300)

    def clip(self):
        """What her body does now: a wave goes before walking, walking before talking."""
        now = next((c for c in (self.waving, self.walking and "walk", self.speaking and "talk") if c and c in self.parts), "idle")
        if now != getattr(self, "playing", "idle"):
            self.playing = now
            self.w.set(self.parts["animator"], Clip={"$ref": self.parts[now]})

    def wave(self, side, seconds=2.6):
        """Waves a paw, "left" or "right". Returns whether she can; it goes on by itself."""
        return self.act(f"wave_{side}", seconds)

    def sniff(self, there=None, seconds=3.4):
        """Her nose goes up and down."""
        return self.act("sniff", seconds)

    def act(self, name, seconds):
        if name not in self.parts:
            return False
        with self.lock:
            self.waving = name
            self.clip()
        def rest():
            with self.lock:
                if self.waving == name:
                    self.waving = False
                    try:
                        self.clip()
                    except Exception as e:
                        trouble("лапка:", e)
        t = threading.Timer(seconds, rest)
        t.daemon = True
        t.start()
        return True

    def walk(self, on):
        with self.lock:
            self.walking = on
            self.clip()

    def look_along(self, around, base=None):
        """Which way she looks, in degrees of the world. base: how the slot is turned in which she hangs."""
        a = math.radians(around) - (2 * math.atan2(base["y"], base["w"]) if base else 0)
        self.put(turn={"x": 0, "y": math.sin(a / 2), "z": 0, "w": math.cos(a / 2)})

    def put(self, **values):
        """Change what differs from what is shown already."""
        with self.lock:
            new = {k: v for k, v in values.items() if self.shown.get(k) != v}
            if new:
                self.w.call("run_batch", ops=[{"tool": "update_component", "args": {"id": self.parts[k], "members": {"Enabled" if isinstance(v, bool) else "TargetValue": v}}} for k, v in new.items() if k in self.parts])
                self.shown.update(new)

    def show(self, state, now=None):
        """state: what State.load() gives."""
        now, feeling = now or time.time(), (state.get("feeling") or {}).get("at")
        if feeling != self.felt:
            self.mist_until = now + MIST_SECONDS if feeling and self.shown else 0  # not for an old feeling when she wakes up
            self.felt = feeling
        self.low = state["warmth"] < .32
        self.put(**look(state["energy"], state["warmth"], now < self.mist_until))

    def think(self, on):
        self.put(ring=on)
        if "ring" not in self.parts:
            self.thinks = on
            self.camera(self.seeing)

    def camera(self, on):
        self.seeing = on
        self.put(iris=colour(RED if on else LOOK.get("iris") or AMBER, .15 if self.low and not on and LOOK.get("fade") else 3 if self.thinks and not on else 1))

    def face(self, here, there, base=None, still=0):
        """Turn to somebody. Both are places in the world. still: degrees of the sector in front of her in which she stays as she is, for her panel and her bubble swing round with her."""
        if math.hypot(there["x"] - here["x"], there["z"] - here["z"]) > .3:
            to, now = yaw(here, there, base), self.shown.get("turn")
            if now and math.degrees(2 * math.acos(min(1, abs(to["y"] * now["y"] + to["w"] * now["w"])))) <= still / 2:
                return
            self.put(turn=to)

    def talk(self, on, player=None):
        """Her hands move while she speaks; player: whose sound moves her lips."""
        with self.lock:
            if on and player:
                self.w.set(self.parts["lips"], Source={"$ref": player})
            if on != self.speaking:
                self.speaking = on
                self.clip()

    def close(self):
        self.w.call("destroy", id=self.id, undoable=False)


wear(character.me)
