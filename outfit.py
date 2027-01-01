"""What a character always wears: the sign with the name above the head, and things like a watch.

The name is in two colours, "tag_colors" in character.json: ["#ff7a1a", "#ffe08a"], the first for the name, the second for the «AI» behind it.

Things lie in worn/ of the character's folder: worn.json and the .resonitepackage files it names. Without that folder nobody wears anything. They are other people's work as a rule, so the folder is closed to git.
  [{"name": "часы", "file": "watch.resonitepackage", "bone": "Left elbow", "position": [x, y, z], "rotation": [x, y, z, w], "scale": [x, y, z], "without": ["Mute button"]}]
position, rotation, scale: as the slot of the thing stands in the slot of that bone; "without": its parts that are taken off.
A thing that asks who wears it (the time there, the ping) gets no answer on a body without an account of its own; it asks whoever looks at it then, so everybody reads their own time.
Put on by itself after waking and after every respawn."""
import json, pathlib, re, threading, time

import character
from trouble import trouble

FOLDER, FILE = "worn", "worn.json"
LETTERS = pathlib.Path(__file__).resolve().parent / "fonts/DejaVuSansMono-Bold.ttf"
COLOURS, SIZE = ("#ffb45a", "#ffe7c2"), 1.6
LOOK, PATIENCE = 3, 50_000  # seconds between two looks whether there is a new body; milliseconds for unpacking


def coloured(name, colours=None):
    """A name as it stands above the head."""
    good = [c for c in colours or () if re.fullmatch(r"#[0-9a-fA-F]{6}", str(c))]
    a, b = good if len(good) == 2 else COLOURS
    name = re.sub(r"<[^>]*>|[<>]", "", name or "").strip()
    first, last = re.fullmatch(r"(.*?)(\s*\(?AI\)?)?", name, re.S).groups()
    return (f"<color={a}>{first}</color>" if first else "") + (f"<color={b}>{last}</color>" if last else "")


def sign(w, slot, text, name, colours=None):
    """The letters of a sign that is there already. slot, text: its slot and its TextRenderer."""
    font = w.call("attach_component", slotId=slot, type="StaticFont", members={"URL": w.call("import_file", world=None, path=str(LETTERS))["url"]})["$ref"]
    paint = w.call("attach_component", slotId=slot, type="TextUnlitMaterial", members={"OutlineThickness": .3, "FaceDilate": .1, "OutlineColor": {"baseColor": {"r": .007, "g": .007, "b": .007, "a": 1}, "profile": "sRGB"}})["$ref"]
    w.set(text, Font={"$ref": font}, Text=coloured(name, colours), ParseRichText=True, Size=SIZE, Color={"baseColor": dict.fromkeys("rgba", 1), "profile": "sRGB"})
    w.call("edit_list", id=text, member="Materials", values=[{"$ref": paint}], undoable=False)


def load(home):
    try:
        return [x for x in json.loads((pathlib.Path(home) / FOLDER / FILE).read_text(encoding="utf-8")) if x["file"] and x["bone"]]
    except FileNotFoundError:
        return []
    except (OSError, ValueError, KeyError, TypeError) as e:
        trouble("одежда:", e, 300)
        return []


class Outfit:
    def __init__(self, w, body, me, real, awake):
        """body: her avatar.Avatar or body.Body; real: a user of Resonite with a sign of their own; awake(): whether this life goes on."""
        self.w, self.body, self.me, self.real, self.awake = w, body, me, real, awake
        self.tag, self.on, self.tried, self.parts = f"soulkit worn {me.stem}", None, 0, []

    def start(self):
        threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        while self.awake() and not getattr(self.w, "lost", None):
            try:
                self.look()
            except Exception as e:
                if getattr(e, "closed", False) or getattr(self.w, "lost", None):
                    return
                trouble("одежда:", e, 300)
                time.sleep(20)
            if not self.real and self.on:
                return  # this body stays the same as long as she is awake
            time.sleep(LOOK)

    def look(self):
        """Dresses a body that is new."""
        root = self.body.id
        if not root or root == self.on:
            return
        all_ = load(self.me.home)
        bones = {s["name"]: s["id"] for s in sorted(self.w.call("find_slots", rootId=root, namePattern="^(" + "|".join({re.escape(x["bone"]) for x in all_}) + ")$", limit=50)["matches"], key=lambda s: s["path"].count("/"))} if all_ else {}
        if self.real and not (sign_ := self.plate(root)) or any(x["bone"] not in bones for x in all_):
            self.tried += 1
            if self.tried < 20:
                return  # the avatar is still loading
        self.undress(root)
        if self.real and sign_:
            sign(self.w, *sign_, self.me.get("tag_colors"))
        for x in all_:
            if x["bone"] in bones:
                self.wear(x, bones[x["bone"]])
        self.on, self.tried = root, 0

    def plate(self, root):
        """The sign Resonite itself gives a user: (slot, its text, the name on it), or None."""
        for s in self.w.call("find_slots", rootId=root, namePattern="^Name Badge$", limit=5)["matches"]:
            for c in self.w.call("get_slot", id=s["id"], depth=0)["components"]:
                if c["type"] == "TextRenderer":
                    name = self.w.members(c["id"])["Text"]
                    return s["id"], c["id"], (name.get("value") if isinstance(name, dict) else name) or self.me.tag

    def shelf(self):
        """Where Resonite keeps the pictures and letters of what is unpacked: (id, {id: name})."""
        for s in self.w.call("ls", id="Root")["children"]:
            if s["name"] == "Assets":
                return s["id"], {c["id"]: c["name"] for c in self.w.call("ls", id=s["id"])["children"]}
        return None, {}

    def undress(self, root=None):
        """What an earlier life has left, and only hers."""
        for place in filter(None, (root, self.shelf()[0])):
            for s in self.w.call("find_slots", rootId=place, tagPattern=f"^{re.escape(self.tag)}$", limit=100)["matches"]:
                if s.get("tag") == self.tag:
                    self.w.call("destroy", id=s["id"], undoable=False)

    def wear(self, x, bone):
        call, file, before = self.w.call, self.me.home / FOLDER / pathlib.Path(x["file"]).name, self.shelf()[1]
        there = call("get_slot_transform", id=bone)["global"]["position"]
        thing = call("import_package", path=str(file), parentId=bone, position={**there, "y": there["y"] - 30}, timeoutMs=PATIENCE)["root"]  # out of sight until it is on
        thing = thing["$ref"] if isinstance(thing, dict) else thing
        try:
            call("update_slot", id=thing, tag=self.tag, persistent=False)
            for i, name in self.shelf()[1].items():
                if i not in before and name.endswith("- Assets"):
                    call("update_slot", id=i, tag=self.tag, persistent=False)
            for name in x.get("without") or ():
                for s in call("find_slots", rootId=thing, namePattern=f"^{re.escape(name)}$", limit=9)["matches"]:
                    call("destroy", id=s["id"], undoable=False)
            for c in call("find_components", rootId=thing, typePattern="^(Grabbable|Snapper)$", limit=20)["matches"]:  # nobody takes it off in passing
                call("update_component", id=c["id"], members={"Enabled": False})
            if not self.real:
                self.anybody(thing)
            call("update_slot", id=thing, parentId=bone, **{k: dict(zip("xyzw", x[k])) for k in ("position", "rotation", "scale")})
        except Exception:
            call("destroy", id=thing, undoable=False)
            raise
        print("надето:", x.get("name") or x["file"], flush=True)

    def anybody(self, thing):
        """Whoever looks at it is asked for the time, and not the wearer, who is no user."""
        asks = [c for c in self.w.call("find_components", rootId=thing, typePattern="^User(Time|Ping|FPS)$", limit=30)["matches"]]
        if asks:
            who = self.w.call("attach_component", slotId=thing, type="LocalUser")["$ref"]
            for c in asks:
                self.w.call("update_component", id=c["id"], members={"User": {"$ref": who}})
