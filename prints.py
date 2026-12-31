"""Prints: every picture taken with the camera slides out of it as a photo that people can take, put into their inventory, save to disk or copy, like one from the camera of Resonite.

It is larger than what she sees herself (album/ keeps hers), and has the same facts with it as every photo in Resonite: world, time, who was there.
A print that nobody touches is gone after a while, or the world would fill with them; one that was moved is theirs for ever."""
import math, threading, time
import character, turntable
from trouble import trouble

SIZE, WIDE, HIGH = (1920, 1440), .2, .15  # pixels; metres
DOWN, OUT = -.168, .5  # metres below the middle of the camera, where it comes to rest; seconds
LOOK = 3  # seconds between two looks whether somebody has taken it


def spec(name, at, turn, scale, url):
    vec = lambda *a: dict(zip("xyzw", a))
    part = lambda i, t, **m: {"id": i, "type": t, "members": m}
    return {"slots": [{"id": "print", "name": name, "parent": "Root", "persistent": True, "position": at, "rotation": turn, "scale": scale, "components": [
        part("tex", "StaticTexture2D", URL=url), part("look", "UnlitMaterial", Texture="@tex", Sidedness="Double"), part("quad", "QuadMesh", Size={"x": WIDE, "y": HIGH}), part("show", "MeshRenderer", Mesh="@quad"),
        part("grab", "Grabbable", Scalable=True), part("box", "BoxCollider", Size=vec(WIDE, HIGH, .006)), part("root", "ObjectRoot"),
        part("export", "TextureExportable", Texture="@tex"), part("thumb", "ItemTextureThumbnailSource", Texture="@tex"), part("facts", "PhotoMetadata")]}]}


class Prints:
    def __init__(self, w, waits=lambda: 5):
        """waits(): minutes until a print that nobody touched is gone; 0: it stays."""
        self.w, self.waits, self.lock, self.lying = w, waits, threading.Lock(), {}  # lying: {id: where it came to rest}, as long as nobody has touched it

    def give(self, file, cam, host):
        """Out of the camera, cam: where that is, {"position", "rotation", "scale"}. host: whether the owner of this Resonite has taken it; only then the photo can name them."""
        k = cam["scale"]["y"] or 1
        with self.lock:
            place = lambda n, y=DOWN: self.beside(cam, .006 * n, y - .006 * n, .01 - .004 * n)
            n = next(n for n in range(99) if n == 98 or not any(math.dist(place(n).values(), p.values()) < .003 * k for p in self.lying.values()))  # in front of the one before, like a small pile
            end, name = place(n), f"{character.me.latin} photo {time.strftime('%Y-%m-%d %H.%M.%S')}"
            r = self.w.call("bulk_build", undoable=False, spec=spec(name, place(n, 0), cam["rotation"], cam["scale"], self.w.call("import_file", world=None, path=str(file))["url"]))
            ids = r["ids"]
            self.lying[ids["print"]] = end
        if r.get("memberErrors"):
            trouble("фото из камеры:", r["memberErrors"], 300)
        self.w.call("run_batch", ops=[{"tool": "edit_list", "args": {"id": ids["show"], "member": "Materials", "values": [{"$ref": ids["look"]}], "undoable": False}}])
        try:
            self.w.call("call_method", target=ids["facts"], method="SetFromCurrentWorld", args=[])
            self.w.set(ids["facts"], CameraManufacturer=character.me.latin, CameraFOV=60.0, **({} if host else {"TakenBy": None}))
        except Exception as e:  # it is a photo without them, too
            trouble("фото, сведения:", e, 300)
        begin = time.time()
        while (x := (time.time() - begin) / OUT) < 1:
            self.w.call("update_slot", id=ids["print"], position=place(n, DOWN * (1 - (1 - x) ** 2)))
            time.sleep(.03)
        self.w.call("update_slot", id=ids["print"], position=end)
        self.watch(ids["print"], end)

    @staticmethod
    def beside(cam, x, y, z):
        s, d = cam["scale"], cam["position"]
        v = turntable.turned(cam["rotation"], {"x": x * s["x"], "y": y * s["y"], "z": z * s["z"]})
        return {i: d[i] + v[i] for i in "xyz"}

    def watch(self, id, end):
        """Until somebody takes it, or nobody has."""
        begin = time.time()
        try:
            while not (wait := self.waits()) or time.time() - begin < wait * 60:
                time.sleep(LOOK)
                if self.taken(id, end):
                    return
            if not self.taken(id, end):
                self.w.call("destroy", id=id, undoable=False)
        except Exception as e:  # somebody has deleted it, or the world is gone
            if "No element with RefID" not in str(e) and not getattr(self.w, "lost", False):
                trouble("фото из камеры:", e, 300)
        finally:
            with self.lock:
                self.lying.pop(id, None)

    def taken(self, id, end):
        """Whether it was moved, or is in a hand."""
        up = self.w.call("get_slot", id=id, depth=0)["parent"]
        return self.w.call("get_slot", id=up, depth=0)["name"] != "Root" or math.dist(self.w.call("get_slot_transform", id=id)["global"]["position"].values(), end.values()) > .01
