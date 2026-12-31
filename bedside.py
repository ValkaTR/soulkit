"""While a character who is a real user sleeps: a small sign above his head. His eyes are closed. The host wakes him: they press on his body or his nose and hold it for HOLD seconds, for a single click happens by mistake. Meanwhile a ring fills above him, a number counts down in it, and his eyes open slowly; whoever lets go too early sees them close again.

Somebody without an account sleeps in the same way, see Nest.

It belongs to keeper.py (Nest: to caretaker.py), because the mind that usually feels the clicks is asleep. In the world of somebody else, or while Resonite starts, it may not be possible: then the words «проснись» in the Contacts tab still work, see contact.py.
The logic runs in the Resonite of the person pressing, as in wire() of live.py: it notes who that is, for as long as they press."""
import json, math, pathlib, time

import lids, metrics

NAME = "Asleep"
SIGN = "<b>Zzz</b>\n<size=55%>Сплю. Кто уложил, тот и разбудит:\nнажми на меня и держи 3 секунды\nAsleep. Whoever put me to bed can wake me:\npress and hold for 3 seconds</size>\n<size=40%>Двойной щелчок: выключить и перезапустить\nDouble click: shut down and restart</size>"
HOLD = 3     # seconds, as the sign says
STEP = .12   # seconds between two looks while somebody holds
AGAIN = 30   # seconds until it is tried again where the sign could not be made
ABOVE = .88  # metres above his eyes
RING, WIDE, LOWER = .17, .04, .2  # metres: how large the ring is, how broad its band, how far below the middle of the sign, whose words make room for it
BACK = 1.55, .8  # metres: the dark glass behind the words, for they cannot be read against a bright sky
FULL = {"baseColor": {"r": 1, "g": .62, "b": .2, "a": 1}, "profile": "sRGB"}
NODE, CORE = "FrooxEngine.ProtoFlux.Runtimes.Execution.Nodes.", "FrooxEngine.FrooxEngine.ProtoFlux.CoreNodes."


class Trouble(Exception):
    pass


class Bed:
    def __init__(self, ask, host):
        """ask: as in caretaker.py, None when something did not work; host: the id of the one who may wake him."""
        self.asked, self.host = ask, host
        self.world = self.root = self.sign = self.field = None
        self.next = 0
        self.shut = False  # whether his eyes are closed
        self.ring, self.eyes = {}, ()

    def ask(self, tool, **a):
        if (r := self.asked(tool, world=self.world, **a)) is None:
            raise Trouble(tool)
        return r

    def look(self):
        """Whether the host has held him long enough. Makes the sign when it is not there: at first, in another world, or after Resonite or his body was started anew."""
        try:
            front = (self.asked("session_info") or {}).get("focusedWorld")
            me = next((u for u in (self.asked("users", world=front) or {}).get("users", ()) if u.get("isLocal")), {}) if front else {}
            root = (me.get("rootSlot") or {}).get("$ref")
            if not root or not me.get("headPosition"):
                return False
            if (front, root) != (self.world, self.root) or not self.field:
                if time.time() < self.next:
                    return False
                self.away()
                self.world, self.root = front, root
                self.lids(True)
                self.make(me["headPosition"])
                return False
            if self.touched():
                return self.held()
            if self.asked("get_slot", world=front, id=self.sign, depth=0) is None:  # somebody has deleted the sign
                self.sign = self.field = None
            return False
        except (Trouble, KeyError, TypeError, StopIteration):
            self.away()
            self.next = time.time() + AGAIN
            return False

    def touched(self):
        """Whether the host presses on him now."""
        id = self.host and self.field and (self.asked("reflect_get", world=self.world, target=self.field, path="Target.UserID") or {}).get("value")
        return bool(id) and (id == self.host or self.trusted(id, "wake"))

    trusted = staticmethod(lambda id, what: False)  # whether the host has allowed this account to do that, see rights.py

    def held(self):
        """The host has begun to press. Returns whether they hold on to the end."""
        begun, good = time.time(), False
        try:
            while self.touched():
                gone = time.time() - begun
                self.paint(min(1, gone / HOLD))
                if good := gone >= HOLD:
                    break
                time.sleep(STEP)
        finally:
            if not good:
                self.paint(None)
        return good

    def paint(self, part):
        """How far it is, 0 to 1; None: nobody holds him."""
        put = lambda id, **m: {"tool": "update_component", "args": {"id": id, "members": m}}
        r, on = self.ring, part is not None
        lid = 1 - .7 * part if on else 1
        self.ask("run_batch", ops=[put(r["go"], TargetValue=360 * min(1, part + STEP / HOLD) if on else 0), put(r["count"], Text=f"{max(1, math.ceil(HOLD * (1 - part)))}" if on else ""),
                                   {"tool": "update_slot", "args": {"id": r["ring"], "active": on}}, {"tool": "update_slot", "args": {"id": r["words"], "active": not on}}, *(put(e, LeftEyeCloseOverride=lid, RightEyeCloseOverride=lid) for e in self.eyes)])

    def lids(self, closed):
        try:
            lids.shut(self.ask, self.root, closed)
            self.shut, self.eyes = closed, lids.managers(self.ask, self.root)
        except (Trouble, KeyError, TypeError):  # he may sleep with open eyes, too
            pass

    def make(self, head):
        at = self.ask("get_slot_transform", id=self.root)["global"]
        size = at["scale"]["y"] or 1
        part = lambda id, kind, **m: {"id": id, "type": kind, "members": m}
        band = lambda id, back, arc, **colour: {"id": id, "name": id.capitalize(), "parent": "@ring", "position": {"x": 0, "y": 0, "z": back}, "components": [
            part(id + "_m", "RingMesh", InnerRadius=RING - WIDE, OuterRadius=RING, Arc=arc, Segments=64, Rotation={"x": 0, "y": 0, "z": -math.sqrt(.5), "w": math.sqrt(.5)}),  # from the top, clockwise
            part(id + "_c", "UnlitMaterial", TintColor={"baseColor": {**colour, "a": 1}, "profile": "sRGB"}, Sidedness="Double"), part(id + "_r", "MeshRenderer", Mesh=f"@{id}_m")]}
        ids = self.ask("bulk_build", undoable=False, spec={"slots": [
            {"id": "sign", "name": NAME, "parent": self.root, "persistent": False, "position": {"x": 0, "y": (head["y"] - at["position"]["y"]) / size + ABOVE, "z": 0}, "components": [
                part("look", "LookAtUser", TargetAtLocalUser=True, Invert=True, AroundAxis=True), part("who", "ReferenceField<User>")]},
            {"id": "back", "name": "Background", "parent": "@sign", "position": {"x": 0, "y": 0, "z": .02}, "components": [
                part("back_q", "QuadMesh", Size={"x": BACK[0], "y": BACK[1]}), part("back_c", "UnlitMaterial", TintColor={"baseColor": {"r": .03, "g": .04, "b": .12, "a": .72}, "profile": "sRGB"}, BlendMode="Alpha", Sidedness="Double", RenderQueue=2900),  # before the letters, or it would hide them
                part("back_r", "MeshRenderer", Mesh="@back_q")]},
            {"id": "words", "name": "Words", "parent": "@sign", "components": [part("text", "TextRenderer", Text=SIGN, Size=1.1, Color=FULL)]},
            {"id": "ring", "name": "Ring", "parent": "@sign", "active": False, "position": {"x": 0, "y": -LOWER, "z": 0}, "components": [
                part("count", "TextRenderer", Text="", Size=1.6, Color=FULL), part("go", "SmoothValue<float>", TargetValue=0, Speed=14)]},
            band("track", .004, 360, r=.16, g=.1, b=.2), band("fill", 0, 0, **{k: FULL["baseColor"][k] for k in "rgb"})]})["ids"]
        self.sign, self.ring = ids["sign"], ids
        for i in ("track", "fill", "back"):  # lists cannot be given while a part is made
            self.ask("edit_list", id=ids[i + "_r"], member="Materials", values=[{"$ref": ids[i + "_c"]}], undoable=False)
        self.ask("update_component", id=ids["go"], members={"Value": self.ask("get_component", id=ids["fill_m"], includeMemberIds=True)["members"]["Arc"]["id"]})
        nodes, links, joins = [{"id": "me", "type": NODE + "FrooxEngine.Users.LocalUser"}, {"id": "who", "type": CORE + "ReferenceSource<User>"}], [], []
        field = self.ask("get_component", id=ids["who"], includeMemberIds=True)["members"]["Reference"]["id"]
        links.append(("who", "Source", "SyncRef<User>", field))
        for n, b in enumerate(self.buttons()):
            nodes += [{"id": f"ev{n}", "type": NODE + "FrooxEngine.Interaction.ButtonEvents"}, {"id": f"to{n}", "type": NODE + "ObjectWrite<FrooxEngineContext,User>"}, {"id": f"no{n}", "type": NODE + "ObjectWrite<FrooxEngineContext,User>"}]  # the second writes nobody
            links.append((f"ev{n}", "Button", "IButton", b))
            joins += [(f"ev{n}", "Pressed", f"to{n}"), (f"to{n}", "Value", "me"), (f"to{n}", "Variable", "who"), (f"ev{n}", "Released", f"no{n}"), (f"no{n}", "Variable", "who")]
        r = self.ask("flux_build", undoable=False, parentSlotId=self.sign, nodes=nodes, connections=[{"node": a, "port": p, "to": b} for a, p, b in joins])
        if not all(c.get("connected") for c in r["connections"]):
            raise Trouble("flux_build")
        for node, member, kind, target in links:
            g = self.ask("attach_component", slotId=self.sign, type=f"FrooxEngine.ProtoFlux.GlobalReference<{kind}>", members={"Reference": target})
            self.ask("update_component", id=r["ids"][node], members={member: g["$ref"]})
        self.field = field

    def buttons(self):
        """What can be pressed on him: his nose and his body. After a respawn the body has no button yet. His own laser must not wake him."""
        found = [c["id"] for c in self.ask("find_components", rootId=self.root, typePattern="^TouchButton$", limit=9)["matches"]]
        for s in self.ask("find_slots", rootId=self.root, namePattern="^CenteredRoot$", limit=1)["matches"]:
            if not any(c["type"] == "TouchButton" for c in self.ask("get_slot", id=s["id"], depth=0)["components"]):
                found.append(self.ask("attach_component", slotId=s["id"], type="TouchButton", members={"AcceptPhysicalTouch": True, "AcceptRemoteTouch": True})["$ref"])
        for b in found:
            self.ask("update_component", id=b, members={"ActiveUserFilter": "ExcludeActiveUser"})
        return found

    def away(self):
        if self.shut:
            self.lids(False)
            self.shut = False
        if self.sign:
            self.asked("destroy", world=self.world, id=self.sign, undoable=False)
        self.world = self.root = self.sign = self.field = None


# --- a character without an account: what sleeps is a thing in the world of the host

FILE = pathlib.Path(__file__).resolve().parent / ".bed"  # which body live.py has left asleep, for caretaker.py; the next life clears it away
WAKES = "Просыпаюсь...\nWaking up..."


def lies(world, root, name, high, ids=None, power=None):
    """live.py: the body stays in the world, asleep, or what stood beside a real user. name: of its slot; high: metres from its feet to the middle of the sign; ids: see Board; power: {button: (what it asks for, what stands on it, and for a switch what stands on it in its other position)}."""
    FILE.write_text(json.dumps({"world": world, "root": root, "name": name, "high": high, "ids": ids or {}, "power": power or {}}))


HELD = "Держи: {}", "Держи 3 секунды", "Делаю..."  # on such a button: while it is held, let go too early, held to the end


def press(w, ids, k, label, done, rest=6, words=HELD):
    """Somebody presses the button k of the board of metrics.py. It does something only when it is held for HOLD seconds: meanwhile it fills up and counts down. Then done() is called."""
    value = lambda m: m.get("value") if isinstance(m, dict) else m

    def paint(part, text):
        w.call("run_batch", ops=[{"tool": "update_component", "args": {"id": ids[f"k{k}_t"], "members": {"Content": text}}},
                                 {"tool": "update_component", "args": {"id": ids[f"k{k}_f_rt"], "members": {"AnchorMax": {"x": max(.001, min(1, part)), "y": 1}}}}])
    begun = time.time()
    while value(w.members(ids["power"])["Value"]) == int(k):
        if (gone := time.time() - begun) >= HOLD:
            paint(1, words[2])
            w.set(ids["power"], Value=0)
            done()
            time.sleep(rest)
            break
        paint((gone + STEP) / HOLD, words[0].format(math.ceil(HOLD - gone)))
        time.sleep(STEP)
    else:
        paint(0, words[1])
        time.sleep(1.5)
    paint(0, label() if callable(label) else label)


class Board:
    """The board of metrics.py, with its buttons that restart and shut down, while she sleeps: a double click on her body shows it and puts it away, and nobody has to be woken for it. live.py made it and wired it, and left it in the world.
    Here it is only looked after; without it (another world, Resonite started anew) there is none until she wakes."""
    TWICE = .7  # seconds between two clicks

    def __init__(self, ask, cfg=None):
        self.asked, self.ids, self.power, self.lost, self.count, self.last = ask, {}, {}, 0, None, 0
        try:
            d = json.loads(FILE.read_text())
            self.world, self.ids, self.power = d["world"], d["ids"], d["power"]
        except (OSError, ValueError, KeyError, TypeError):
            pass
        self.view = metrics.View(self, self.ids, cfg or {}) if self.ids else None

    # what metrics.View and press() need of a World

    def call(self, tool, **a):
        if (r := self.asked(tool, world=self.world, **a)) is None:
            raise Trouble(tool)
        return r

    def members(self, id):
        d = self.call("get_component", id=id)
        return d.get("members", d)

    def set(self, id, **m):
        self.call("update_component", id=id, members=m)

    def look(self):
        """Called again and again. Returns what the host asks for, one of the words in POWER of live.py, or None."""
        if not self.ids:
            return None
        try:
            wish = self.twice() or self.held()
            self.lost = 0
            return wish
        except (Trouble, KeyError, TypeError):
            self.lost += 1
            if self.lost > 10:  # it is not there any more
                self.close()
                self.ids = {}
            return None

    def stirred(self):
        """Whether look() has something to do now."""
        try:
            return bool(self.ids) and (self.members(self.ids["pats"])["Value"]["value"] != self.count or self.view.shown and str(self.members(self.ids["power"])["Value"]["value"]) in self.power)
        except (Trouble, KeyError, TypeError):
            return False

    def twice(self):
        n = self.members(self.ids["pats"])["Value"]["value"]
        new, self.count = n - (n if self.count is None else self.count), n
        if new > 0:
            now = time.time()
            double, self.last = new > 1 or now - self.last < self.TWICE, now
            if double:
                self.last = 0
                on = not self.view.shown
                if "side" in self.ids:  # it hangs there, and everything else in it stays hidden
                    self.call("update_slot", id=self.ids["side"], active=on)
                self.view.toggle(on)

    def held(self):
        if not self.view.shown or not (k := str(self.members(self.ids["power"])["Value"]["value"])) in self.power:
            return None
        who = (self.members(self.ids["chooser"])["Reference"].get("target") or {}).get("$ref")
        what, *labels = self.power[k]
        if not who or who != self.host(what):
            return None
        wish = []

        def done():
            wish.append(what)
            labels.reverse()  # a switch shows its other side now
            self.power[k] = [what, *labels]
        press(self, self.ids, k, lambda: labels[0], done, rest=0)
        return wish[0] if wish else None

    def host(self, what=""):
        """Whoever sits at this computer. A real user sleeps at his own, see Guarded."""
        return self.call("reflect_get", target="Root", path="World.LocalUser")["value"]["$ref"]

    def close(self):
        if self.view:
            self.view.close()


class Guarded(Board):
    """The same beside a character with an account of his own: there the host is a visitor, known by his id."""

    def __init__(self, ask, cfg, host):
        super().__init__(ask, cfg)
        self.known = host

    trusted = Bed.trusted

    def host(self, what=""):
        target = self.ids["chooser"]
        got = self.call("get_component", id=target, includeMemberIds=True)["members"]["Reference"]
        id = (self.call("reflect_get", target=got["id"], path="Target.UserID") or {}).get("value")
        return (got.get("target") or {}).get("$ref") if self.known and id and (id == self.known or self.trusted(id, what)) else None


def clear(ask):
    """Takes the sleeping body out of the world: she is awake in a new one, or the program ends. Slots get their ids anew in each Resonite, so the name has to be right, too."""
    try:
        d = json.loads(FILE.read_text())
    except (OSError, ValueError):
        return
    FILE.unlink(missing_ok=True)
    if (ask("get_slot", world=d["world"], id=d["root"], depth=0) or {}).get("name") == d["name"]:
        ask("destroy", world=d["world"], id=d["root"], undoable=False)


class Nest(Bed):
    """The same sign above such a body. Here the host is whoever sits at this computer."""

    def __init__(self, ask):
        super().__init__(ask, None)
        try:
            d = json.loads(FILE.read_text())
            self.world, self.root, self.high = d["world"], d["root"], d["high"]
        except (OSError, ValueError, KeyError, TypeError):
            pass

    def look(self):
        if not self.root:
            return False
        try:
            if not self.field and time.time() >= self.next:
                self.next = time.time() + AGAIN
                self.host = self.ask("reflect_get", target="Root", path="World.LocalUser")["value"]["$ref"]  # not the id of the account: the world "Local" knows none
                self.eyes = lids.managers(self.ask, self.root)
                self.make({"y": self.ask("get_slot_transform", id=self.root)["global"]["position"]["y"] + self.high - ABOVE})
            return self.touched() and self.held()
        except (Trouble, KeyError, TypeError, StopIteration):
            if self.sign:
                self.asked("destroy", world=self.world, id=self.sign, undoable=False)
            self.sign = self.field = None
            return False

    def touched(self):
        return bool(self.host and self.field) and ((self.asked("reflect_get", world=self.world, target=self.field, path="Target") or {}).get("value") or {}).get("$ref") == self.host

    def buttons(self):
        """Its own nose and body. It belongs to no user, so nobody has to be kept from pressing."""
        return [c["id"] for c in self.ask("find_components", rootId=self.root, typePattern="^TouchButton$", limit=9)["matches"]]

    def stirs(self):
        """She has been woken, and it takes a while until her mind is there."""
        if self.sign:
            try:
                lids.shut(self.ask, self.root, False)
                self.ask("update_component", id=self.ring["text"], members={"Text": WAKES})
            except (Trouble, KeyError, TypeError):
                pass
