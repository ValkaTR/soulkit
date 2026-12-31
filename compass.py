"""A small compass she gives to whoever asks for the way: north is where Z grows, east is where X grows, as everywhere in Resonite.

Its card turns by itself, wherever and however the case is held, so N, E, S and W always stand on their sides. That is a little ProtoFlux inside the thing, so it goes on working in an inventory and in other worlds, without her.
Our own work: compasses from the public folders belong to those who made them.
One that nobody takes is gone after a while, as with the photos of prints.py."""
import math, re, threading, time
import character, fluxkit, prints
from trouble import trouble

ASKED = re.compile(r"\b(?:дай|дайте|дашь|подари|одолжи|хочу|нужен|можно|есть|принеси|сделай|покажи|потерял\w*)\b.{0,30}\bкомпас|\bкомпас\w*\b.{0,20}\b(?:дай|дашь|можно|нужен|пожалуйста)\b", re.I)
NOT = re.compile(r"\bне (?:надо|нужен|нужно|хочу|давай)\b", re.I)
SIDES = "С", "В", "Ю", "З"  # north, east, south, west, as they stand on the card
GIVEN = "Программа только что повесила перед собеседником маленький медный компас от тебя: красная стрелка всегда показывает на север. Его можно взять в руку, унести с собой и сохранить в инвентарь. Скажи об этом одной короткой фразой.\n"
HAS = "Компас ты этому человеку только что дала, он ещё где-то рядом. Скажи об этом.\n"
FAILED = "Человек просит компас, но здесь у тебя не вышло его сделать. Честно скажи об этом.\n"
AHEAD, LOW, SLOPE = .55, .28, 50  # metres in front of the eyes and below them; degrees it leans towards the reader
FAR, AGAIN = 10, 60  # metres: nearer than that nobody needs one; seconds between two for one person
TAKES = 5  # minutes until one that nobody took is gone
R = .055  # metres, half its width at the scale 1
SIZE = 2.0  # so much bigger: at 1 one could hardly read it
FLUX, NODE = "FrooxEngine.FrooxEngine.ProtoFlux.CoreNodes.", "FrooxEngine.ProtoFlux.Runtimes.Execution.Nodes."


def turn(x=0, y=0):
    """First around x, then around y, in degrees."""
    a, b = math.radians(x) / 2, math.radians(y) / 2
    return {"x": math.cos(b) * math.sin(a), "y": math.sin(b) * math.cos(a), "z": -math.sin(b) * math.sin(a), "w": math.cos(a) * math.cos(b)}


def asked(text):
    return bool(ASKED.search(text)) and not NOT.search(text)


def spec(at, rotation, sides=SIDES, scale=SIZE):
    vec = lambda *a: dict(zip("xyzw", a))
    col = lambda r, g, b: {"baseColor": {"r": r, "g": g, "b": b, "a": 1}, "profile": "sRGB"}
    part = lambda i, t, **m: {"id": i, "type": t, "members": m}
    metal = lambda i, c, glow=0, shine=.6, m=.0: part(i, "PBS_Metallic", AlbedoColor=col(*c), EmissiveColor=col(*(x * glow for x in c)), Smoothness=shine, Metallic=m)
    out = [{"id": "compass", "name": f"{character.me.latin} compass", "parent": "Root", "persistent": True, "position": at, "rotation": rotation, "scale": vec(*[scale] * 3), "components": [
        part("root", "ObjectRoot"), part("grab", "Grabbable", Scalable=True), part("box", "BoxCollider", Size=vec(2 * R, .018, 2 * R)),
        metal("copper", (.72, .38, .2), .05, .75, .9), metal("dark", (.05, .045, .06)), metal("red", (.95, .16, .1), .7), metal("pale", (.9, .88, .82), .35)]}]
    def slot(id, name, mesh=None, look=None, parent="@compass", at=(0, 0, 0), turned=None, size=(1, 1, 1), *more, **m):
        out.append({"id": id, "name": name, "parent": parent, "position": vec(*at), "rotation": turned or turn(), "scale": vec(*size), "components": [*([part(id + "_m", mesh, **m), part(id + "_r", "MeshRenderer", Mesh=f"@{id}_m")] if mesh else ()), *more]})
        if mesh:
            looks[id + "_r"] = look
    looks = {}
    slot("case", "Case", "CylinderMesh", "copper", at=(0, -.004, 0), Radius=R, Height=.01, Sides=48)
    slot("rim", "Rim", "TorusMesh", "copper", at=(0, .003, 0), MajorRadius=R - .002, MinorRadius=.0035, MajorSegments=48, MinorSegments=10)
    slot("card", "Card", at=(0, .0012, 0))
    slot("disc", "Disc", "CylinderMesh", "dark", "@card", Radius=R - .003, Height=.001, Sides=48)
    for i, (letter, a) in enumerate(zip(sides, (0, 90, 180, 270))):
        x, z = math.sin(math.radians(a)), math.cos(math.radians(a))
        slot(f"side{i}", f"Side {letter}", None, None, "@card", (x * .038, .0016, z * .038), turn(90), (1, 1, 1), part(f"side{i}_t", "TextRenderer", Text=letter, Size=.13, Color=col(1, .35, .25) if not i else col(1, .93, .8)))
        slot(f"mark{i}", "Mark", "BoxMesh", "pale", "@card", ((x + z) * .7071 * .041, .0009, (z - x) * .7071 * .041), turn(0, a + 45), Size=vec(.0012, .0006, .01))
    slot("north", "North", "ConeMesh", "red", "@card", (0, .0035, .0135), turn(90), (1, 1, .3), Height=.027, RadiusBase=.0055, RadiusTop=0, Sides=4)
    slot("south", "South", "ConeMesh", "pale", "@card", (0, .0035, -.0135), turn(-90), (1, 1, .3), Height=.027, RadiusBase=.0055, RadiusTop=0, Sides=4)
    slot("pin", "Pin", "SphereMesh", "copper", "@card", (0, .0042, 0), Radius=.0032)
    # where north is for the case; its tilt is taken out first, else a card that leans towards its reader would be wrong by up to 40 degrees
    Q = NODE + "Math.Quaternions."
    out.append({"id": "flux", "name": "Flux", "parent": "@compass", "components": [
        part("ref", "FrooxEngine.ProtoFlux.GlobalReference<Slot>", Reference="@compass"), part("me", FLUX + "SlotSource", Source="@ref"),
        part("z", NODE + "ValueInput<float3>", Value=vec(0, 0, 1)), part("to", NODE + "FrooxEngine.Transform.GlobalDirectionToLocal", Instance="@me", GlobalDirection="@z"),
        part("y", NODE + "ValueInput<float3>", Value=vec(0, 1, 0)), part("sky", NODE + "FrooxEngine.Transform.GlobalDirectionToLocal", Instance="@me", GlobalDirection="@y"),
        part("level", Q + "FromToRotation_floatQ", From="@sky", To="@y"), part("laid", NODE + "Operators.Mul_FloatQ_Float3", A="@level", B="@to"), part("look", Q + "LookRotation_floatQ", Forward="@laid", Up="@y"),
        part("drive", FLUX + "ValueFieldDrive<floatQ>", Value="@look")]})
    return {"slots": out}, looks


class Compass(prints.Prints):
    def __init__(self, w):
        super().__init__(w, lambda: TAKES)
        self.given = {}  # key of a person: when, and the last one they got

    def due(self, key):
        """Whether this person has had none since she woke up."""
        return key not in self.given

    def give(self, key, eye, look, sides=SIDES, now=None):
        """In front of somebody's eyes, leaning towards them. look: which way they look, see places.yaw(). Returns whether it is there."""
        now = now or time.time()
        if eye is None or key in self.given and now - self.given[key][0] < AGAIN:
            return False
        a = math.radians(look or 0)
        end = {"x": eye["x"] + math.sin(a) * AHEAD, "y": eye["y"] - LOW, "z": eye["z"] + math.cos(a) * AHEAD}
        plan, looks = spec(end, turn(-SLOPE, look or 0), sides)
        r = self.w.call("bulk_build", undoable=False, spec=plan)
        ids = r["ids"]
        try:
            if r.get("memberErrors"):
                raise ValueError(r["memberErrors"])
            self.w.call("run_batch", ops=[{"tool": "edit_list", "args": {"id": ids[k], "member": "Materials", "values": [{"$ref": ids[m]}], "undoable": False}} for k, m in looks.items()])
            fluxkit.drive(self.w, ids["drive"], ids["card"], "Rotation")
        except Exception:
            self.w.call("destroy", id=ids["compass"], undoable=False)
            raise
        before = self.given.get(key)
        self.given[key] = now, ids["compass"]
        with self.lock:
            old = before and self.lying.get(before[1])
            self.lying[ids["compass"]] = end
        if old and not self.taken(before[1], old):
            self.w.call("destroy", id=before[1], undoable=False)
        threading.Thread(target=self.watch, args=(ids["compass"], end), daemon=True).start()
        return True
