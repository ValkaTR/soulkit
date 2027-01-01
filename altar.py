"""The plate is a pedestal: steps of carved stone in the manner of the Maya, with a calendar on top, and the calendar is where things are put.

It comes out of the ground step by step, pebbles jump, and then the carving lights up; it goes back the same way, only faster. When a picture lands on it, a ring of light runs out.
The stone is one picture with a normal map (signs/altar*, drawn by tools/altar_art.py), the meshes are written here, and the sounds are made of numbers (tools/altar_sounds.py).
The top of it is where the plate has always been, at height 0 of the slot "plate", so whoever looks for things there need not know. Without the pictures the old copper plate is built instead, see plate.py."""
import math, pathlib, random, struct, tempfile, threading, time

import numpy as np

from turntable import turned, turning
from hologram import col as light, soft, vec
from trouble import trouble

HERE = pathlib.Path(__file__).resolve().parent
TALL = .53  # metres
BURIED = .3  # so much more of the foot stands below the ground, where that is not even
ROWS = {"glyphs": (0, 512), "blocks": (512, 682), "fret": (682, 862), "numbers": (862, 1022)}  # of the picture, 2048 high, as in tools/altar_art.py
# from below: height, width at the bottom and at the top, what is carved into it, how many metres one picture goes round
PARTS = {"foot": (.11, 1.26, 1.22, "blocks", 1.30), "fret": (.09, 1.06, 1.02, "fret", 1.05), "belt": (.08, .88, .84, "blocks", 1.30), "heart": (.17, .69, .67, "glyphs", .69), "slab": (.08, .92, .96, "numbers", .96)}
STAIRS, STEPS = .34, 6  # how wide, and how many
RISES = {"foot": 0, "fret": .26, "belt": .46, "heart": .66, "slab": .94}  # when each begins
RISE, LIT, LASTS, SINKS = .36, 1.34, 2.5, .8  # seconds: one step; until the carving lights up; the whole show; going down
FRAMES, PEBBLES, EMBERS = 30, 9, 12
EMBER, DIM = "ff8a2a", .7
DEEP = 8  # metres: so far down it looks for the ground


class Mesh:
    def __init__(self):
        self.p, self.n, self.t, self.uv, self.f = [], [], [], [], []

    def quad(self, corners, uvs):
        """Four corners in order, the way they look from outside does not matter: outside is away from the middle axis and the ground, see out()."""
        c, uv = np.array(corners, float), np.array(uvs, float)
        n = np.cross(c[1] - c[0], c[2] - c[0])
        n /= np.linalg.norm(n)
        if n @ self.out < 0:
            c, uv, n = c[::-1], uv[::-1], -n
        a, b, da, db = c[1] - c[0], c[3] - c[0], uv[1] - uv[0], uv[3] - uv[0]
        det = da[0] * db[1] - da[1] * db[0]
        along, up = (a * db[1] - b * da[1]) / det, (b * da[0] - a * db[0]) / det  # which way the picture goes
        along = along - n * (along @ n)
        along /= np.linalg.norm(along)
        at = len(self.p)
        self.p += list(c)
        self.n += [n] * 4
        self.t += [(*along, 1. if np.cross(n, along) @ up > 0 else -1.)] * 4
        self.uv += list(uv)
        self.f += [(at, at + 1, at + 2), (at, at + 2, at + 3)]

    out = None

    def plain(self, corners, out):
        """Bare stone, from the empty part of the picture."""
        self.out = np.array(out, float)
        c = np.array(corners, float)
        a = c[1] - c[0]
        a /= np.linalg.norm(a)
        b = np.cross(self.out, a)
        mid = c.mean(0)
        self.quad(c, [(.76 + (q - mid) @ a * .34, .25 + (q - mid) @ b * .34) for q in c])

    def box(self, x0, x1, y0, y1, z0, z1):
        for out, c in (((0, 1, 0), [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]), ((0, 0, -1), [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]),
                       ((-1, 0, 0), [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)]), ((1, 0, 0), [(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)])):
            self.plain(c, out)

    def block(self, y0, y1, low, high, row, round_, deeper=0.):
        """A storey: four walls that lean a little, with a frieze, and what one sees of its top and of its underside."""
        v0, v1 = (1 - y / 2048 for y in (ROWS[row][1] - 2, ROWS[row][0] + 2))
        for k in range(4):
            c, s = math.cos(k * math.pi / 2), math.sin(k * math.pi / 2)
            turn = lambda x, y, z: (x * c - z * s, y, x * s + z * c)
            self.out = np.array(turn(0, 0, -1), float)
            a, b = low / 2, high / 2
            u = lambda x: x / round_ + .5 + .25 * k  # other signs in front on every side
            self.quad([turn(-a, y0, -a), turn(a, y0, -a), turn(b, y1, -b), turn(-b, y1, -b)], [(u(-a), v0), (u(a), v0), (u(b), v1), (u(-b), v1)])
            if deeper:
                self.plain([turn(-a, y0 - deeper, -a), turn(a, y0 - deeper, -a), turn(a, y0, -a), turn(-a, y0, -a)], turn(0, 0, -1))

    def level(self, y, half, up=1):
        self.plain([(-half, y, -half), (half, y, -half), (half, y, half), (-half, y, half)], (0, up, 0))

    def bytes(self):
        number = lambda n: b"" if n is None else bytes([n & 127 | 128]) + number(n >> 7) if n > 127 else bytes([n])
        word = lambda s: number(len(s)) + s.encode()
        f = lambda a: np.array(a).astype("<f4").tobytes()
        return (word("MeshX") + struct.pack("<iI", 8, 3) + number(len(self.p)) + number(1) + number(0) * 2 + number(1) + bytes([2]) + word("sRGB") + number(0)  # normals and tangents; one part, one set of places on a picture
                + f(self.p) + f(self.n) + f(self.t) + f(self.uv) + word("Triangles") + number(len(self.f)) + np.array(self.f).astype("<i4").tobytes())


def meshes():
    """{part: Mesh}. Height 0 is the top."""
    out, y = {}, -TALL
    for name, (tall, low, high, row, round_) in PARTS.items():
        m = out[name] = Mesh()
        m.block(y, y + tall, low, high, row, round_, BURIED if name == "foot" else 0)
        if name == "slab":
            m.level(y, low / 2, -1)
            h, r, c = high / 2, 500 / 2048, (512 / 2048, 1 - 1536 / 2048)  # the calendar fills it from edge to edge
            m.out = np.array((0, 1, 0), float)
            m.quad([(-h, 0, -h), (h, 0, -h), (h, 0, h), (-h, 0, h)], [(c[0] - r, c[1] - r), (c[0] + r, c[1] - r), (c[0] + r, c[1] + r), (c[0] - r, c[1] + r)])
        else:
            m.level(y + tall, high / 2)
        y += tall
    m, top = out["foot"], -TALL + sum(PARTS[p][0] for p in ("foot", "fret", "belt"))  # the stairs lead up in front, to the storey with the signs
    for i in range(STEPS):
        m.box(-STAIRS / 2, STAIRS / 2, -TALL - BURIED, -TALL + (top + TALL) * (i + 1) / STEPS, -.84 + .07 * i, -.4)
    for side in (-1, 1):
        x = side * (STAIRS / 2 + .035)
        for i in range(3):
            m.box(x - .035, x + .035, -TALL - BURIED, -TALL + (top + TALL) * (i + 1) / 3 + .012, -.86 + .14 * i, -.4)
    return out


def halo(radius, n, tall):
    """Maya numbers that float around it: dots and bars of light, seen from both sides."""
    m = Mesh()
    for i in range(n):
        a = i / n * 2 * math.pi
        for k in range(i % 3 + 1):  # one to three bars above each other
            wide = .5 / n * 2 * math.pi * (1 if i % 2 else .25)
            p = lambda w, y: (radius * math.cos(a + w), y, radius * math.sin(a + w))
            y = k * tall * 1.9
            c = [p(-wide / 2, y), p(wide / 2, y), p(wide / 2, y + tall), p(-wide / 2, y + tall)]
            for s in (1, -1):
                m.out = np.array((math.cos(a) * s, 0, math.sin(a) * s))
                m.quad(c, [(0, 0), (1, 0), (1, 1), (0, 1)])
    return m


def build(w, col, slot, add, painted, parent):
    """Into the plan of her body. The functions are those of live.build(). Raises if the pictures cannot be had."""
    send = lambda file: w.call("import_file", world=None, path=str(file))["url"]
    pictures = {k: send(HERE / "signs" / f) for k, f in (("stone", "altar.jpg"), ("normal", "altar_normal.jpg"), ("glow", "altar_glow.png"))}
    sounds = {k: send(f) for k in ("up", "down", "land") if (f := HERE / "sounds" / f"altar_{k}.wav").exists()}  # without them it is only silent
    with tempfile.TemporaryDirectory(prefix="soulkit_altar_") as d:
        urls = {}
        for name, m in {**meshes(), "halo0": halo(.74, 26, .011), "halo1": halo(.86, 20, .009)}.items():
            f = pathlib.Path(d) / f"altar_{name}.meshx"
            f.write_bytes(m.bytes())
            urls[name] = send(f)
    for k, url in pictures.items():
        add(parent, f"altar_{k}", "StaticTexture2D", URL=url, FilterMode="Anisotropic", AnisotropicLevel=8, **({"IsNormalMap": True} if k == "normal" else {}))
    add(parent, "rim_m", "PBS_Metallic", AlbedoColor=light("a89c8c"), AlbedoTexture="@altar_stone", NormalMap="@altar_normal", NormalScale=1.0, EmissiveMap="@altar_glow", EmissiveColor=col(EMBER, DIM), Metallic=0.0, Smoothness=.12)
    add(parent, "altar_light", "UnlitMaterial", TintColor=col(EMBER, 1.5), Sidedness="Double")  # not additive: before a bright sky that would be white
    add(parent, "altar_pale", "UnlitMaterial", TintColor=col(EMBER, .45), BlendMode="Additive", Sidedness="Double")
    slot("altar", "Altar", parent)
    for i, wide, low, high in (("foot", 1.24, 0, .11), ("belt", 1.04, .11, .28), ("top", .96, .28, TALL)):  # solid stone: nobody walks through it, and one can stand on it
        add("altar", f"altar_solid_{i}", "BoxCollider", Size=vec(wide, high - low, wide), Offset=vec(0, (low + high) / 2 - TALL, 0), CharacterCollider=True)
    slot("altar_ramp", "Ramp", "altar", (0, -TALL / 2 - .05 * math.sqrt(.5), -.48 - TALL / 2 + .05 * math.sqrt(.5)), tip=-45)  # feet go up over the stairs on a slope that nobody sees, to the very top
    add("altar_ramp", "altar_ramp_c", "BoxCollider", Size=vec(STAIRS + .14, .1, TALL * math.sqrt(2)), CharacterCollider=True, IgnoreRaycasts=True)

    def thing(i, title, mesh, material, under="altar", on=True, at=(0, 0, 0), **more):
        s = slot(f"altar_{i}", title, under, at)
        add(s, f"altar_{i}_r", "MeshRenderer", Mesh=f"@{mesh}")
        painted.append((f"altar_{i}_r", material))
        return s
    for name in PARTS:
        add(thing(name, f"Stone {name}", f"altar_{name}_s", "rim_m"), f"altar_{name}_s", "StaticMesh", URL=urls[name])
    for k, (y, speed) in enumerate(((-.055, 14), (-.27, -9))):
        s = thing(f"halo{k}", "Numbers", f"altar_halo{k}_s", "altar_light", at=(0, y, 0))
        add(s, f"altar_halo{k}_s", "StaticMesh", URL=urls[f"halo{k}"])
        add(s, f"altar_halo{k}_t", "Spinner", _speed={"x": 0, "y": speed, "z": 0})
    add(parent, "altar_ring_s", "TorusMesh", MajorRadius=.5, MinorRadius=.008, MajorSegments=48, MinorSegments=6)
    add(parent, "altar_pillar_s", "CylinderMesh", Radius=.3, Height=1.0, Caps=False)
    add(parent, "altar_bit_s", "IcoSphereMesh", Radius=.02, Subdivisions=0)
    for i, title, mesh, material in (("ring", "Ring", "ring_s", "altar_light"), ("pillar", "Pillar", "pillar_s", "altar_pale"), *((f"pebble{n}", "Pebble", "bit_s", "rim_m") for n in range(PEBBLES)),
                                     *((f"ember{n}", "Ember", "bit_s", "altar_light") for n in range(EMBERS))):
        thing(i, title, f"altar_{mesh}", material)
    for k, url in sounds.items():
        add(parent, f"altar_{k}_c", "StaticAudioClip", URL=url)
        add(parent, f"altar_{k}_p", "AudioClipPlayer", Clip=f"@altar_{k}_c")
        add(parent, f"altar_{k}_o", "AudioOutput", Source=f"@altar_{k}_p", Volume=.35, MinDistance=1.0, MaxDistance=20.0, DistanceSpace="Global", DopplerLevel=0.0)


HIDDEN = "ring", "pillar", *(f"pebble{n}" for n in range(PEBBLES)), *(f"ember{n}" for n in range(EMBERS))  # only there during a show


def name(her):
    """What it is called in the world: whoever takes it leaves it beside her and not in her, so after a crash it has to be found."""
    return f"{her}: pedestal"


def knock(t):
    """From 0 to 1, a little beyond, and back: stone that stops."""
    t = min(max(t, 0), 1)
    return 1 + 2.1 * (t - 1) ** 3 + 1.1 * (t - 1) ** 2


def shine(k):
    return {"baseColor": {"r": k, "g": .54 * k, "b": .16 * k, "a": 1}, "profile": "sRGB"}


def burst(move, t, embers, y=.02):
    """A ring runs out, a pillar of light closes to a thread, and sparks fly. t: seconds since then."""
    p, q = t / .55, t / .75
    thin = max(.02, 1 - soft(q))
    ops = [move("ring", active=0 <= p < 1, position=vec(0, y, 0), scale=vec(1 + 2 * soft(p), max(.1, 1 - p), 1 + 2 * soft(p))),
           move("pillar", active=0 <= q < 1, position=vec(0, .75 * soft(t / .15) + y, 0), scale=vec(thin, 1.5 * soft(t / .15) + .01, thin))]
    for n, (a, far, high, late) in enumerate(embers):
        p = (t - late) / .9
        r, big = .2 + far * soft(p), max(.05, 1 - p)
        ops.append(move(f"ember{n}", active=0 <= p < 1, position=vec(math.cos(a + 2 * p) * r, y + high * soft(p), math.sin(a + 2 * p) * r), scale=vec(big, big, big)))
    return ops


def frame(ids, t, embers, pebbles, down=False):
    """How it looks t seconds after it began, as calls to Resonite. down: it goes back into the ground."""
    move = lambda i, **m: {"tool": "update_slot", "args": {"id": ids[f"altar_{i}"], **m}}
    far, ops = TALL + .12, []
    last = SINKS if down else LASTS
    done = t >= last
    for name, late in RISES.items():
        up = 1 - (t / SINKS) ** 2 if down else knock((t - late) / RISE)  # down as one piece
        wide = 1 if name != "slab" or down or done else .7 + .3 * knock((t - late - RISE * .6) / .25)  # comes up inside the storey below, and then spreads
        ops.append(move(name, position=vec(0, 0 if done and not down else -far * (1 - up), 0), scale=vec(wide, 1, wide)))
    shakes = 0 if done else .005 * (1 if t < LIT or down else 0)
    ops.append({"tool": "update_slot", "args": {"id": ids["altar"], "position": vec(random.uniform(-1, 1) * shakes, 0, random.uniform(-1, 1) * shakes)}})
    on = 1 - t / .25 if down else soft((t - LIT) / .5)
    for k in (0, 1):
        big = max(.01, on) if not done or down else 1
        ops.append(move(f"halo{k}", active=(not down and t > LIT) or (down and t < .25), scale=vec(big, 1, big)))
    for n, (a, out, high, late) in enumerate(pebbles):
        p = (t - late) / .7
        ops.append(move(f"pebble{n}", active=not done and 0 <= p < 1, position=vec(math.cos(a) * (.6 + out * p), -TALL + 4 * high * p * (1 - p), math.sin(a) * (.6 + out * p)), rotation=vec(math.sin(p * 9), 0, 0, math.cos(p * 9))))
    glow = DIM * max(0, 1 - t / .3) if down else 0 if t < LIT else DIM + (7 if not done else 0) * max(0, 1 - (t - LIT) / .9) ** 2
    ops.append({"tool": "update_component", "args": {"id": ids["rim_m"], "members": {"EmissiveColor": shine(glow)}}})
    return ops + (burst(move, t - LIT if not done else 99, embers) if not down else [move(i, active=False) for i in HIDDEN if "pebble" not in i] if done else [])


class Altar:
    def __init__(self, w, ids):
        self.w, self.ids, self.turn, self.lock = w, ids, 0, threading.RLock()  # turn: counts the shows, so that a new one ends the one before
        self.rests = ids.get("plate_at")  # the slot it was last seen in, while nobody holds it
        self.her = "\0"  # how the paths of her own things begin, see live.py

    def there(self):
        """Whether this body has one, and not the old plate."""
        return "altar_slab" in self.ids

    def play(self, which):
        for k in ("up", "down", "land"):
            if f"altar_{k}_p" in self.ids:
                self.w.call("call_method", target=self.ids[f"altar_{k}_p"], method="Play" if k == which else "Stop", args=[])

    def home(self):
        """Back to its place beside her, if somebody has put it elsewhere."""
        at = self.ids.get("plate_at")
        if at and self.parent() != at:
            self.w.call("update_slot", id=self.ids["plate"], parentId=at, position=vec(0, 0, 0), rotation=vec(0, 0, 0, 1), scale=vec(1, 1, 1))
        self.rests = at

    def parent(self):
        return self.w.call("get_slot", id=self.ids["plate"], depth=0)["parent"]

    def step(self):
        """Asked several times a second while it is out: has somebody let go of it? Then it comes down where it is."""
        at = self.parent()
        if at == self.rests or self.w.call("get_slot", id=at, depth=0)["name"] == "Holder":  # the hand of a user
            self.rests = self.rests if at == self.rests else None
            return
        self.rests = at
        self.settle(at)

    def settle(self, at):
        """It stands up straight and falls to the ground, or onto the table below it. Without any ground it stays in the air."""
        plate = self.ids["plate"]
        t = self.w.call("get_slot_transform", id=plate)["global"]
        p, ahead = t["position"], turned(t["rotation"], vec(0, 0, 1))
        if math.hypot(ahead["x"], ahead["z"]) < .2:  # it lies on its back or on its face
            ahead = turned(t["rotation"], vec(0, 1 if ahead["y"] < 0 else -1, 0))
        half = math.atan2(ahead["x"], ahead["z"]) / 2
        stands, tall = vec(0, math.sin(half), 0, math.cos(half)), TALL * abs(t["scale"]["y"])
        hits = self.w.call("raycast", origin={**p, "y": p["y"] + .5}, direction=vec(0, -1, 0), maxDistance=DEEP)["hits"]
        floor = next((h["point"]["y"] for h in hits if h["normal"]["y"] > .6 and not any(x in h.get("path", "") for x in ("/User ", "/" + self.her, "Plate Holder"))), None)
        to = p["y"] if floor is None else floor + tall
        self.w.call("mv", id=plate, parentId="Root", keepGlobalTransform=True)  # so that the numbers below are those of the world
        self.rests = at = self.parent()
        begin, takes = time.monotonic(), min(.6, max(.2, math.sqrt(2 * abs(p["y"] - to) / 9.8)))
        k = 0
        while k < 1:
            k = min(1, (time.monotonic() - begin) / takes)
            if self.parent() != at:  # caught in the fall
                return
            self.w.call("update_slot", id=plate, position={**p, "y": p["y"] + (to - p["y"]) * k * k}, rotation=turning(t["rotation"], stands, soft(k)))
            time.sleep(1 / FRAMES)
        if floor is not None:
            self.land(.02 - TALL)

    def show(self, out):
        """It comes, or goes. Returns at once."""
        if out:
            self.home()
        plate = {"tool": "update_slot", "args": {"id": self.ids["plate"], "active": True}}
        with self.lock:
            self.turn += 1
            turn = self.turn
        if not self.there():
            self.w.call("update_slot", id=self.ids["plate"], active=out)
            return None if out else self.home()
        embers = [(random.uniform(0, 2 * math.pi), random.uniform(.1, .7), random.uniform(.3, 1.3), random.uniform(0, .3)) for _ in range(EMBERS)]
        pebbles = [(random.uniform(0, 2 * math.pi), random.uniform(.15, .5), random.uniform(.12, .4), random.uniform(0, 1)) for _ in range(PEBBLES)]
        self.w.call("run_batch", ops=[*frame(self.ids, 0, embers, pebbles, not out), plate])

        def job():
            try:
                self.play("up" if out else "down")
                begin, last = time.monotonic(), LASTS if out else SINKS
                while True:
                    t = time.monotonic() - begin
                    with self.lock:
                        if self.turn != turn:
                            return
                        self.w.call("run_batch", ops=frame(self.ids, min(t, last), embers, pebbles, not out))
                        if t >= last:
                            if not out:
                                self.w.call("update_slot", id=self.ids["plate"], active=False)
                                self.home()
                            return
                    time.sleep(max(0, 1 / FRAMES - (time.monotonic() - begin - t)))
            except Exception as e:  # then it simply stands there, or is gone
                trouble("пьедестал:", e, 300)
                try:
                    self.w.call("run_batch", ops=[*frame(self.ids, LASTS if out else SINKS, embers, pebbles, not out), {"tool": "update_slot", "args": {"id": self.ids["plate"], "active": out}}])
                except Exception:
                    pass
        threading.Thread(target=job, daemon=True).start()

    def land(self, y=.02):
        """Something has been put on it, or it has been put down: then the ring runs along the ground, y."""
        if not self.there():
            return
        with self.lock:
            turn = self.turn
        embers = [(random.uniform(0, 2 * math.pi), random.uniform(.2, .8), random.uniform(.1, .6), random.uniform(0, .15)) for _ in range(EMBERS)]
        move = lambda i, **m: {"tool": "update_slot", "args": {"id": self.ids[f"altar_{i}"], **m}}

        def job():
            try:
                self.play("land")
                begin = time.monotonic()
                while (t := time.monotonic() - begin) < 1.2:
                    with self.lock:
                        if self.turn != turn:
                            return
                        self.w.call("run_batch", ops=[*(o for o in burst(move, t, embers, y) if o["args"]["id"] != self.ids["altar_pillar"]),
                                                      {"tool": "update_component", "args": {"id": self.ids["rim_m"], "members": {"EmissiveColor": shine(DIM + 5 * max(0, 1 - t / .8) ** 2)}}}])
                    time.sleep(1 / FRAMES)
                with self.lock:
                    if self.turn == turn:
                        self.w.call("run_batch", ops=[*(move(i, active=False) for i in HIDDEN), {"tool": "update_component", "args": {"id": self.ids["rim_m"], "members": {"EmissiveColor": shine(DIM)}}}])
            except Exception as e:
                trouble("пьедестал:", e, 300)
        threading.Thread(target=job, daemon=True).start()
