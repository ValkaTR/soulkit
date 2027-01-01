"""The show when she teleports: a pillar of light, rings that run up it, embers, and a sound; once where she vanishes and once where she appears.

The sounds are files the host puts into effects/: teleport_out and teleport_in, as .wav, .ogg or .mp3; one of them serves for both, without any it is silent. SoulKITx comes with two of its own, see tools/teleport_sounds.py; sounds out of a game belong to its makers and stay on the PC they are on.
All is built before it begins, so that others have it loaded by then, and gone some seconds later. Nothing here may ever keep her from teleporting: whoever calls it catches what goes wrong."""
import math, pathlib, random, threading, time

from hologram import Hologram, col, soft, vec
from trouble import trouble

SOUNDS = pathlib.Path(__file__).resolve().parent / "effects"
KINDS = ".ogg", ".wav", ".mp3"
TALL, WIDE = 2.1, .55   # metres: the pillar around somebody of the usual size
RINGS, EMBERS = 3, 14
LEAD, GAP = .35, .4     # seconds until others have loaded it; between vanishing and appearing the light is at its brightest first
LASTS, RINGS_OUT = 1.3, 6  # seconds of one show; until the last echo is over
FRAMES = 30
FLAME, HOT = "ff7a1a", "fff0c0"


def sound(which):
    """The file for "out" or "in", or None."""
    return next((f for n in (which, "in" if which == "out" else "out") for k in KINDS if (f := SOUNDS / f"teleport_{n}{k}").exists()), None)


def spec(name, places, sounds, k):
    """places: {"out": (x, y, z) on the ground, "in": ...}; sounds: {"out": url or None, ...}; k: how big she is."""
    part = lambda id, kind, **m: {"id": id, "type": kind, "members": m}
    light = lambda id, h, k=1: part(id, "UnlitMaterial", TintColor=col(h, 1, k), BlendMode="Additive", Sidedness="Double")
    slots = [{"id": "top", "name": name, "persistent": False, "components": [
        light("flame_m", FLAME), light("glow_m", FLAME, .4), light("hot_m", HOT), part("pillar_s", "CylinderMesh", Radius=WIDE, Height=1.0, Caps=False), part("core_s", "CylinderMesh", Radius=WIDE * .3, Height=1.0, Caps=False),
        part("ring_s", "TorusMesh", MajorRadius=WIDE * 1.05, MinorRadius=.018, MajorSegments=48, MinorSegments=8), part("ember_s", "IcoSphereMesh", Radius=.035, Subdivisions=1)]}]
    for w, at in places.items():
        def thing(id, title, mesh, *more, **where):
            slots.append({"id": f"{w}_{id}", "name": title, "parent": f"@{w}", "active": False, **where, "components": [part(f"{w}_{id}_r", "MeshRenderer", Mesh=f"@{mesh}"), *more]})
        slots.append({"id": w, "name": w, "parent": "@top", "position": vec(*at), "scale": vec(k, k, k), "components": [] if not sounds.get(w) else [
            part(f"{w}_clip", "StaticAudioClip", URL=sounds[w]), part(f"{w}_play", "AudioClipPlayer", Clip=f"@{w}_clip"),
            part(f"{w}_out", "AudioOutput", Source=f"@{w}_play", Volume=.4, MinDistance=1.0, MaxDistance=30.0, DistanceSpace="Global", DopplerLevel=0.0)]})
        thing("pillar", "Pillar", "pillar_s")
        thing("core", "Core", "core_s", part(f"{w}_lamp", "Light", LightType="Point", Color=col("ffa040"), Intensity=2.5, Range=6.0))
        for i in range(RINGS):
            thing(f"ring{i}", "Ring", "ring_s")
        for i in range(EMBERS):
            thing(f"ember{i}", "Ember", "ember_s")
    return {"slots": slots}


def frame(ids, w, t, embers):
    """How one of the two looks t seconds after it began, as calls to Resonite."""
    move = lambda i, **m: {"tool": "update_slot", "args": {"id": ids[f"{w}_{i}"], **m}}
    q, on = t / LASTS, t < LASTS
    if not on:
        return [move(i, active=False) for i in ("pillar", "core", *(f"ring{n}" for n in range(RINGS)), *(f"ember{n}" for n in range(EMBERS)))]
    up = soft(t / .22)  # it shoots up, and closes to a thread
    thin = max(.01, (1 if t < .4 else (1 - (t - .4) / .6) if t < 1 else 0) * (1 + .06 * math.sin(t * 60)))
    ops = [move("pillar", active=t < 1, position=vec(0, TALL / 2 * up, 0), scale=vec(thin, max(TALL * up, .01), thin)),
           move("core", active=True, position=vec(0, TALL / 2 * up, 0), scale=vec(max(thin, .02) * (1 - q * .7), max(TALL * up * (1 + q), .01), max(thin, .02) * (1 - q * .7)))]
    for n in range(RINGS):
        p = (t - n * .16) / .7
        size = 1 + .25 * math.sin(max(0, min(p, 1)) * math.pi)
        ops.append(move(f"ring{n}", active=0 <= p < 1, position=vec(0, TALL * soft(p), 0), scale=vec(size, 1, size)))
    for n, (a, far, high, late) in enumerate(embers):
        p = (t - late) / (LASTS - late)
        r, big = WIDE * .5 + far * soft(p), max(.05, 1 - p)
        ops.append(move(f"ember{n}", active=0 <= p < 1, position=vec(math.cos(a + 2.5 * p) * r, .1 + high * soft(p) - .5 * max(p, 0) ** 2, math.sin(a + 2.5 * p) * r), scale=vec(big, big, big)))
    return ops


class Flash:
    urls = {}  # file -> where Resonite has it

    def __init__(self, w, name, start, goal, big=1.0):
        """Everything is made and still dark. start, goal: {"x", "y", "z"} on the ground."""
        self.w, urls = w, {}
        for which in ("out", "in"):
            if file := sound(which):
                key = str(file), file.stat().st_mtime, getattr(w, "name", "")
                if key not in Flash.urls:
                    Flash.urls[key] = w.call("import_file", world=None, path=str(file))["url"]
                urls[which] = Flash.urls[key]
        self.ids = w.call("bulk_build", undoable=False, spec=spec(name, {k: [p[a] for a in "xyz"] for k, p in (("out", start), ("in", goal))}, urls, big))["ids"]
        light = lambda i: "hot_m" if i == "core" else "glow_m" if i == "pillar" else "flame_m"
        things = "pillar", "core", *(f"ring{n}" for n in range(RINGS)), *(f"ember{n}" for n in range(EMBERS))
        w.call("run_batch", ops=[Hologram.dress(self.ids, f"{k}_{i}_r", light(i)) for k in ("out", "in") for i in things])
        time.sleep(LEAD)

    def show(self, which):
        """Begins at once and goes on by itself."""
        threading.Thread(target=self.run, args=(which,), daemon=True).start()

    def run(self, which):
        try:
            if f"{which}_play" in self.ids:
                self.w.call("call_method", target=self.ids[f"{which}_play"], method="Play", args=[])
            embers = [(random.uniform(0, 2 * math.pi), random.uniform(.3, 1.1), random.uniform(.5, 2.2), random.uniform(0, .35)) for _ in range(EMBERS)]
            begin = time.monotonic()
            while (t := time.monotonic() - begin) < LASTS:
                self.w.call("run_batch", ops=frame(self.ids, which, t, embers))
                time.sleep(max(0, 1 / FRAMES - (time.monotonic() - begin - t)))
            self.w.call("run_batch", ops=frame(self.ids, which, LASTS, embers))
        except Exception as e:
            trouble("вспышка:", e, 300)

    def end(self):
        """Away with it, as soon as the last sound is over."""
        def later():
            time.sleep(LASTS + RINGS_OUT)
            try:
                self.w.call("destroy", id=self.ids["top"], undoable=False)
            except Exception as e:
                trouble("вспышка:", e, 300)
        threading.Thread(target=later, daemon=True).start()
