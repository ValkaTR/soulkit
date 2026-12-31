"""Soul's eyes: a small camera people can grab and point, with a viewfinder that shows what she is going to see.

She sees one picture at a time and only when somebody presses "Снять" on the camera. The camera is off until it is switched on, and off it does not render.
The "Селфи" button turns the lens to the side of the screen, the flash turns with it, and the screen becomes a mirror; the photo itself is not mirrored.
"Таймер" is for photos of everybody: let go of the camera, it stays in the air, and count down with it. Pressed again it stops; either shutter takes the picture at once.
With it a mirror rises above the camera, for those in front: they see themselves, the number, and then the picture that was taken, and can take another from where they stand. "Зеркало" brings it out without the timer.
While the timer counts, all that is written around her is hidden, see stage in live.py: people want her in the picture, and not her panel.
"Снять + голос" next to "Снять" takes the picture too, and she listens at once to whoever pressed it. It is no switch: people took one for the camera's, and it was somebody else's. See together.py.
A picture that is taken clicks and flashes, so that those in front of the camera see it, too, and stands still on the screen for a moment.
The button «Камера» puts it away only while it is within reach of whoever pressed. One that was carried off comes back to them, and one that somebody has deleted is made anew.
The button with the lightning switches the flash off and on. Off it folds down into the camera, and a picture only clicks.
Whoever picks the camera up sees a thread of light run from it to her belly and fade: it is hers.
"Снять", below the screen, takes the picture in both positions. What is typed on her panel goes with it; without words it is just shown to her.
Every picture stays in album/: see album.py. For people a larger one comes out of the camera as a photo they can keep: see prints.py."""
import array, io, math, os, pathlib, random, tempfile, threading, time, wave
import character, places, prints, turntable
from trouble import trouble

NAME, SIZE, FOV = "Soul Camera", (768, 576), 60  # the name is set by live.dress()
SNAP, SELFIE, SPEAK, DEAF, TIMER, CANCEL, MIRROR, REPEAT = "Снять", "Селфи", "<size=80%>Снять\n+ голос", "<size=70%>голос:\nне слышу", "Таймер", "Отмена", "Зеркало", "Ещё раз"
TAKEN, FAILED, WAIT, HEARS = "Снято!", "Не вышло...", "Подожди, отвечаю", "Подожди, слушаю"
RUN, GLEAM, AGAIN = .35, 1.3, 60  # seconds: the thread runs to her, fades, and does not come again so soon for the same hand
STILL, FLASH = 1.4, .35  # seconds: so long the picture stands still, and so long the screen is bright
COUNT, SOON, HURRY, RESULT = 15, 5, 3, 8  # seconds from "Таймер" to the picture, the same for another one, how many of them beep faster, and how long the mirror shows what was taken
FINE, COARSE = {"x": 1280, "y": 960}, {"x": 640, "y": 480}  # what the lens shows live, with the mirror and without
AS_MIRROR, AS_PHOTO = ({"TextureScale": {"x": k, "y": 1}, "TextureOffset": {"x": o, "y": 0}} for k, o in ((-1, 1), (1, 0)))
CORNER, MIDST = ({"x": x, "y": y, "z": .012} for x, y in ((-.38, .93), (0, .62)))  # where the number stands on the mirror: out of the way, and large at the end, when all should look down into the lens
SIGNS = pathlib.Path(__file__).resolve().parent / "signs"  # the lightning of the sign for high voltage: yellow, and grey and struck through
FOLDED = -.045  # metres: so far the flash goes down when it is off
MIDDLE = .035  # metres before the middle of the camera: around this the lens and the flash turn
FAR = 2  # metres from the head: beyond that the camera is lost, and the button brings it back instead of putting it away
NEAR = 4  # metres: farther away nobody can be seen well enough to remember


def pale(a):
    return {"baseColor": {"r": 1, "g": 1, "b": 1, "a": a}, "profile": "sRGB"}


DIM, FIRED = ({"baseColor": {"r": k, "g": k * .97, "b": k * .9, "a": 1}, "profile": "sRGB"} for k in (.12, 6))  # the glass of the flash
OUT, LIT = ({"baseColor": {"r": 4 * k, "g": 1.5 * k, "b": .2 * k, "a": 1}, "profile": "sRGB"} for k in (.02, 1))  # the lamp of the timer
IDLE, RUNS = ({"baseColor": {"r": r_, "g": g, "b": b, "a": 1}, "profile": "sRGB"} for r_, g, b in ((.08, .05, .03), (.95, .5, .1)))  # its button


def gold(k):
    """The colour of the thread, like the fire on her tail; without light at 0."""
    return {"baseColor": {"r": 2.4 * k, "g": 1.3 * k, "b": .35 * k, "a": 1}, "profile": "sRGB"}


def plan(voice=False):
    """What the camera is made of: x is to the right of whoever looks at its screen, z ahead. The shape is that of an old superzoom: silver, a thick lens, a grip and a flash that has popped up; the ears are hers.
    The buttons stand beside the screen, and nothing else that a hand can touch lies in front of them."""
    vec = lambda *a: dict(zip("xyzw", a))
    col = lambda r, g, b: {"baseColor": {"r": r, "g": g, "b": b, "a": 1}, "profile": "sRGB"}
    part = lambda i, t, **m: {"id": i, "type": t, "members": m}
    slot = lambda i, name, pos, *c, parent="@cam", scale=(1, 1, 1), turn=(0, 0, 0, 1): {"id": i, "name": name, "parent": parent, "position": vec(*pos), "rotation": vec(*turn), "scale": vec(*scale), "components": list(c)}
    glow = lambda i, r, g, b, k, smooth=.4, metal=0.0: part(i, "PBS_Metallic", AlbedoColor=col(r, g, b), EmissiveColor=col(r * k, g * k, b * k), Smoothness=smooth, Metallic=metal)
    ahead, about = (math.sqrt(.5), 0, 0, math.sqrt(.5)), (0, 1, 0, 0)  # a cylinder stands upright by itself; text is read from behind
    slots, dress = [], []

    def solid(i, name, mesh, paint, pos, *more, **k):
        slots.append(slot(i, name, pos, mesh, part(f"{i}_r", "MeshRenderer", Mesh=f"@{mesh['id']}"), *more, **k))
        dress.append((f"{i}_r", paint))

    box = lambda i, size, bevel: part(f"{i}_m", "BevelBoxMesh", Size=vec(*size), Bevel=bevel)
    rod = lambda i, radius, high: part(f"{i}_m", "CylinderMesh", Radius=radius, Height=high, Sides=40)
    grip = lambda i, size, off=(0, 0, 0): part(f"{i}_c", "BoxCollider", Size=vec(*size), Offset=vec(*off))  # where a hand can take it

    solid("body", "Body", box("body", (.27, .165, .05), .012), "silver", (0, 0, .01), grip("body", (.27, .165, .05)))
    solid("back", "Back", box("back", (.258, .15, .006), .002), "dark", (0, 0, -.0145))
    solid("hold", "Grip", rod("hold", .031, .138), "rubber", (.104, -.008, .041), grip("hold", (.062, .15, .062)))
    solid("side", "Grip", box("side", (.05, .138, .03), .003), "rubber", (.11, -.008, .037))
    solid("cap", "Grip", rod("cap", .0315, .0145), "silver", (.104, .0675, .041))
    solid("top", "Shutter button", rod("top", .015, .008), "copper", (.104, .078, .046))
    solid("hump", "Hump", box("hump", (.092, .04, .062), .01), "silver", (0, .088, .022), grip("hump", (.092, .04, .062)))
    slots.append(slot("brand", "Name", (0, .088, .0536), part("brand_t", "TextRenderer", Text=character.me.latin.upper(), Size=.17, Color=col(.08, .08, .1)), turn=about))
    # the lens, ring after ring
    for i, radius, frm, to, paint in (("foot", .064, .03, .046, "silver"), ("groove", .056, .044, .052, "dark"), ("tube", .06, .05, .094, "silver"), ("band", .0608, .066, .074, "copper"), ("neck", .053, .092, .1, "dark"), ("lip", .057, .098, .122, "silver"), ("mouth", .05, .12, .1235, "dark")):
        solid(i, "Lens", rod(i, radius, to - frm), paint, (0, -.008, (frm + to) / 2), turn=ahead)
    slots.append(slot("barrel", "Lens to hold", (0, -.008, .078), grip("barrel", (.114, .114, .09))))
    solid("glass", "Glass", part("glass_m", "IcoSphereMesh", Radius=1.0, Subdivisions=3), "glass_p", (0, -.008, .121), scale=(.036, .036, .008))
    for k in (-1, 1):
        solid(f"ear{k}", "Ear", rod(f"ear{k}", .036, .014), "blue", (.098 * k, .108, .01), part(f"ear{k}_c", "BoxCollider", Size=vec(.068, .05, .068)), turn=ahead)
        solid(f"in{k}", "Inner ear", rod(f"in{k}", .024, .0155), "copper", (.098 * k, .108, .01), turn=ahead)
    solid("lamp", "Lamp of the timer", part("lamp_m", "IcoSphereMesh", Radius=.007, Subdivisions=2), "lamp_p", (-.095, .05, .035))
    # what turns with the lens
    slots.append(slot("pivot", "Turn", (0, 0, MIDDLE)))
    slots.append(slot("popup", "Flash that folds", (0, 0, 0), parent="@pivot"))
    for k in (-1, 1):
        solid(f"arm{k}", "Hinge", box(f"arm{k}", (.01, .045, .012), .003), "dark", (.036 * k, .125, 0), parent="@popup")
    solid("head", "Flash", box("head", (.094, .034, .032), .007), "silver", (0, .158, 0), grip("head", (.094, .034, .032)), parent="@popup")
    solid("bulb", "Flash glass", box("bulb", (.078, .022, .006), .002), "bulb_p", (0, .158, .0155), parent="@popup")
    slots += [slot("light", "Flash light", (0, .158, .03), part("light_l", "Light", LightType="Spot", Color=col(1, .97, .9), Intensity=0.0, Range=9.0, SpotAngle=100.0, ShadowType="None", Enabled=False), parent="@popup"),
              slot("lens", "Eye", (0, 0, .105), part("eye", "Camera", FieldOfView=float(FOV), NearClipping=.03, RenderTexture="@rt", MotionBlur=False), parent="@pivot")]
    # the mirror, for those in front; the light of the lens does not reach it
    slots.append(slot("wide", "Mirror", (0, 0, 0), parent="@pivot"))
    for k in (-1, 1):
        solid(f"post{k}", "Post", box(f"post{k}", (.009, .21, .009), .002), "dark", (.055 * k, .175, -.004), parent="@wide")
    solid("board", "Board", box("board", (1.04, .79, .016), .005), "silver", (0, .645, -.01), parent="@wide")
    solid("pane", "Glass", part("pane_q", "QuadMesh", Size={"x": 1.0, "y": .75}), "wide_m", (0, .645, 0), parent="@wide", turn=about)
    slots.append(slot("left", "Countdown", tuple(CORNER.values()), part("left_t", "TextRenderer", Text="", Size=1.6, Color=col(1, .72, .25)), parent="@wide", turn=about))
    for i, name, x, wide, says, paint in (("start", "Timer", 0, .28, TIMER, "snap_m"), ("fold", "Put the mirror away", .2, .06, "✕", "tab_m")):
        solid(i, name, part(f"{i}_q", "BevelBoxMesh", Size=vec(wide, .055, .014), Bevel=.004), paint, (x, .218, .004), part(f"{i}_c", "BoxCollider", Size=vec(wide, .055, .02)), part(f"{i}_b", "TouchButton", AcceptPhysicalTouch=True, AcceptRemoteTouch=True), parent="@wide")
        slots.append(slot(f"{i}_s", "Text", (0, 0, .0085), part(f"{i}_t", "TextRenderer", Text=says, Size=.34), parent=f"@{i}", turn=about))
    # the side of the screen
    screen, column = -.034, .094
    solid("finder", "Viewfinder", part("quad", "QuadMesh", Size={"x": .176, "y": .132}), "screen", (screen, 0, -.0185))
    buttons = [("snap", "Shutter", "snap_text", SNAP, .16, "snap_m"), *([("say", "Shutter with voice", "say_t", SPEAK, .13, "say_m")] if voice else []), ("time", "Timer", "time_t", TIMER, .14, "time_m"), ("glance", "Mirror for those in front", "glance_t", MIRROR, .14, "glance_m"), ("tab", "Selfie", "tab_text", SELFIE, .14, "tab_m")]
    for n, (i, name, text, says, size, paint) in enumerate(buttons):
        y = (len(buttons) - 1) * .01475 - n * .0295
        slots.append(slot(i, name, (column, y, -.02), part(f"{i}_r", "MeshRenderer", Mesh="@tab_mesh"), part(f"{i}_c", "BoxCollider", Size=vec(.066, .0265, .02)),
                          part(f"{i}_b", "TouchButton", AcceptPhysicalTouch=True, AcceptRemoteTouch=True), *([part("flip", "ButtonToggle")] if i == "tab" else [])))  # the others are wired in live.py, like the buttons of the panel
        slots.append(slot(f"{i}_s", "Text", (0, 0, -.0082), part(text, "TextRenderer", Text=says, Size=size), parent=f"@{i}"))
        dress.append((f"{i}_r", paint))
    # below the flash: its switch
    slots.append(slot("bolt", "Flash on and off", (0, .089, -.012), part("bolt_r", "MeshRenderer", Mesh="@bolt_q"), part("bolt_q", "BevelBoxMesh", Size=vec(.034, .031, .014), Bevel=.003),
                      part("bolt_c", "BoxCollider", Size=vec(.034, .031, .02)), part("bolt_b", "TouchButton", AcceptPhysicalTouch=True, AcceptRemoteTouch=True)))
    dress.append(("bolt_r", "dark"))
    solid("sign", "Lightning", part("sign_q", "QuadMesh", Size={"x": .026, "y": .026}), "sign_m", (0, 0, -.0076), parent="@bolt")
    solid("flash", "Flash on the screen", part("flash_q", "QuadMesh", Size={"x": .176, "y": .132}), "flash_m", (screen, 0, -.0191))
    solid("note", "Note", part("strip", "QuadMesh", Size={"x": .176, "y": .03}), "strip_m", (screen, -.051, -.0197))
    slots.append(slot("note_s", "Text", (0, 0, -.001), part("note_t", "TextRenderer", Text="", Size=.16, Color=col(1, .95, .85)), parent="@note"))
    solid("beam", "Thread", part("beam_s", "SegmentMesh", Radius=.004), "beam_m", (0, 0, 0))
    solid("tip", "Spark", part("ball", "IcoSphereMesh", Radius=1.0, Subdivisions=3), "beam_m", (0, 0, 0), scale=(.02, .02, .02))
    for i, loud, far in (("click", .6, 10.0), ("beep", .5, 12.0), ("quick", .5, 12.0)):
        slots.append(slot(i, i.capitalize(), (0, 0, 0), part(f"{i}_clip", "StaticAudioClip"), part(f"{i}_p", "AudioClipPlayer", Clip=f"@{i}_clip"),
                          part(f"{i}_o", "AudioOutput", Source=f"@{i}_p", Volume=loud, MinDistance=.5, MaxDistance=far, DistanceSpace="Global", DopplerLevel=0.0)))
    cam = {"id": "cam", "name": NAME, "active": False, "persistent": False, "position": vec(0, 0, 0), "components": [
        part("grab", "Grabbable", Scalable=True), part("rt", "RenderTextureProvider", Size=COARSE), part("screen", "UnlitMaterial", Texture="@rt"),
        glow("silver", .74, .75, .77, .1, .62, .35), glow("dark", .035, .035, .045, 0, .5), glow("rubber", .4, .41, .42, .06, .15), glow("blue", .16, .21, .5, .25), glow("copper", .78, .44, .24, .25),
        glow("glass_p", .1, .05, .2, .7, .95), part("bulb_p", "PBS_Metallic", AlbedoColor=col(.9, .9, .86), EmissiveColor=DIM, Smoothness=.8), part("lamp_p", "PBS_Metallic", AlbedoColor=col(.35, .16, .04), EmissiveColor=OUT, Smoothness=.7),
        glow("tab_m", .3, .17, .1, .25), glow("snap_m", .72, .39, .12, .4), glow("say_m", .23, .25, .33, .4), glow("time_m", .3, .17, .1, .25), glow("glance_m", .3, .17, .1, .25), part("wide_m", "UnlitMaterial", Texture="@rt", **AS_MIRROR),
        part("flash_m", "UnlitMaterial", BlendMode="Alpha", TintColor=pale(0)), part("sign_m", "UnlitMaterial", BlendMode="Alpha", Texture="@sign_on"), part("sign_on", "StaticTexture2D"), part("sign_off", "StaticTexture2D"), part("strip_m", "UnlitMaterial", BlendMode="Alpha", TintColor={"baseColor": {"r": .03, "g": .03, "b": .08, "a": .7}, "profile": "sRGB"}), part("beam_m", "UnlitMaterial", BlendMode="Additive", TintColor=gold(1)),
        part("tab_mesh", "BevelBoxMesh", Size=vec(.066, .0265, .014), Bevel=.003),
        # one switch, "turn", and three that copy it
        part("turn", "BooleanValueDriver<floatQ>", State=False, FalseValue=vec(0, 0, 0, 1), TrueValue=vec(0, 1, 0, 0)),
        part("mirror", "BooleanValueDriver<float2>", FalseValue={"x": 1, "y": 1}, TrueValue={"x": -1, "y": 1}),
        part("shift", "BooleanValueDriver<float2>", FalseValue={"x": 0, "y": 0}, TrueValue={"x": 1, "y": 0}),  # mirrored it lies left of zero, where there is only the stretched edge
        part("lit", "BooleanValueDriver<colorX>", FalseValue=col(.08, .05, .03), TrueValue=col(.95, .5, .1)),
        *(part(f"copy_{k}", "ValueCopy<bool>") for k in ("mirror", "shift", "lit"))]}
    return {"slots": [cam, *slots]}, dress


def build(w, voice=False):
    """The camera, switched off. Returns its ids. voice: with a second button below, «Снять + голос»."""
    spec, dress = plan(voice)
    for s in w.call("ls", id="Root")["children"]:
        if s["name"] == NAME:
            w.call("destroy", id=s["id"], undoable=False)
    r = w.call("bulk_build", undoable=False, spec=spec)
    if r.get("memberErrors"):
        raise RuntimeError(f"camera: {r['memberErrors']}")
    ids = r["ids"]
    w.call("run_batch", ops=[{"tool": "edit_list", "args": {"id": ids[c], "member": "Materials", "values": [{"$ref": ids[m]}], "undoable": False}}
                             for c, m in dress])
    field = lambda c, m: w.call("get_component", id=ids[c], includeMemberIds=True)["members"][m]["id"]
    state = field("turn", "State")
    rotation = w.call("reflect_get", target=ids["pivot"], path="Rotation_Field")["value"]["$ref"]
    for c, m in (("turn", {"TargetField": rotation}), ("flip", {"TargetValue": state}), *((f"copy_{k}", {"Source": state, "Target": field(k, "State")}) for k in ("mirror", "shift", "lit")),
                 ("mirror", {"TargetField": field("screen", "TextureScale")}), ("shift", {"TargetField": field("screen", "TextureOffset")}), ("lit", {"TargetField": field("tab_m", "EmissiveColor")})):
        w.call("update_component", id=ids[c], members={k: {"$ref": v} for k, v in m.items()})
    for part_ in ("cam", "flash", "note", "beam", "tip", "wide"):
        w.call("update_slot", id=ids[part_], active=False)
    w.call("update_component", id=ids["beam_s"], members={"SlotA": {"$ref": ids["cam"]}})
    return ids


def before(head, toward, size=1):
    """Where to hold the camera out to someone: within reach, on the way to a point, looking the same way as they do. size: how large it is, see plan()."""
    dx, dz = toward["x"] - head["x"], toward["z"] - head["z"]
    k = math.hypot(dx, dz)
    dx, dz = (dx / k, dz / k) if k > .01 else (0, 1)
    side = -.28 - .135 * (size - 1)  # to the right of the line, so that it does not cover the panel; a large one farther
    yaw = math.atan2(dx, dz)
    return {"x": head["x"] + dx * .6 - dz * side, "y": head["y"] - .12, "z": head["z"] + dz * .6 + dx * side}, {"x": 0, "y": math.sin(yaw / 2), "z": 0, "w": math.cos(yaw / 2)}


def across(p, position, rotation):
    """(how far to the right of the middle of the picture, how far away): right is positive, 1 is the edge. None behind the lens."""
    x, y, z, w = (rotation[k] for k in "xyzw")
    d = [p[k] - position[k] for k in "xyz"]
    dot = lambda v: sum(a * b for a, b in zip(d, v))
    ahead = dot((2 * (x * z + w * y), 2 * (y * z - w * x), 1 - 2 * (x * x + y * y)))
    if ahead < .05:
        return None
    right = dot((1 - 2 * (y * y + z * z), 2 * (x * y + w * z), 2 * (x * z - w * y)))
    return right / ahead / (math.tan(math.radians(FOV / 2)) * SIZE[0] / SIZE[1]), math.sqrt(sum(v * v for v in d))


def in_frame(heads, position, rotation):
    """Names of the people whose heads are, or nearly are, in the picture. Walls are not considered: better one too many."""
    x, y, z, w = (rotation[k] for k in "xyzw")
    ahead = (2 * (x * z + w * y), 2 * (y * z - w * x), 1 - 2 * (x * x + y * y))
    half = math.degrees(math.atan(math.tan(math.radians(FOV / 2)) * math.hypot(1, SIZE[0] / SIZE[1]))) + 12  # to the corner, and a body is wider than a head
    out = []
    for name, p in heads:
        d = [p[k] - position[k] for k in "xyz"]
        far = math.sqrt(sum(v * v for v in d)) or 1e-6
        if far < .4 or math.degrees(math.acos(max(-1, min(1, sum(a * b for a, b in zip(d, ahead)) / far)))) < half:
            out.append(name)
    return out


def wav(rate, samples):
    f = io.BytesIO()
    with wave.open(f, "wb") as w:
        w.setparams((1, 2, rate, 0, "NONE", ""))
        w.writeframes(array.array("h", (int(max(-1, min(1, x)) * 30000) for x in samples)).tobytes())
    return f.getvalue()


def beep(high):
    """One beep of the timer as a wav."""
    rate, long = 44100, .11
    return wav(rate, [.6 * math.sin(2 * math.pi * high * i / rate) * min(1, i / 200, (long * rate - i) / 900) for i in range(int(rate * long))])


def click():
    """The sound of a shutter as a wav: it opens and closes."""
    rate, dice = 44100, random.Random(5)
    out = [0.0] * int(rate * .16)
    for at, loud, low in ((0, .8, 1900), (.075, 1, 1300)):
        for i in range(int(rate * .05)):
            t = i / rate
            out[int(at * rate) + i] += loud * (dice.uniform(-1, 1) * math.exp(-t * 260) * .7 + math.sin(2 * math.pi * low * t) * math.exp(-t * 170) * .35)
    return wav(rate, out)


class Eyes:
    flash = True  # whether it flashes
    timed, ready, counts = None, False, 0  # who has set the timer; whether it is time; which countdown this is
    up = alone = once = frozen = bare = False  # the mirror: whether it is out; came with the timer, and goes by itself; has shown a picture already; shows one now. bare: her panel is hidden
    facing = lambda self: None  # which way she herself looks, in degrees; lent by live.py
    shows = 0  # which picture on the mirror this is

    def __init__(self, w, root, folder=None, voice=False, heart=None, made=lambda: None, waits=lambda: 5, size=lambda: 1, stage=lambda on: None, name_to=lambda lens: None):
        """heart: the slot in her body that the thread of light runs to. made(): called when the camera had to be made anew, for its buttons must be wired again. waits(): see prints.py. size(): how many times larger than in plan() it comes out. stage(on): shows all that is written around her, or hides it."""
        self.stage, self.size, self.name_to = stage, size, name_to  # name_to: turns the name above her head to the lens, or back
        self.made, self.prints = made, prints.Prints(w, waits)
        self.w, self.root, self.folder, self.on = w, root, folder or character.me.home / "album", False
        self.ids, self.label, self.voiced = build(w, voice), SNAP, voice
        self.heart, self.hands, self.gone, self.turn = heart or root, {}, False, 0  # hands: when each hand last had the camera
        self.noted, self.shot = "", 0  # noted: what stands on the screen; shot: how many pictures were taken
        self.quietly(self.load)

    def load(self):
        with tempfile.TemporaryDirectory(prefix="soulkit_click_") as d:
            for name, sound in (("click", click()), ("beep", beep(1050)), ("quick", beep(1575))):
                file = pathlib.Path(d) / f"{name}.wav"
                file.write_bytes(sound)
                self.w.set(self.ids[f"{name}_clip"], URL=self.w.call("import_file", world=None, path=str(file))["url"])
        for name in ("on", "off"):
            self.w.set(self.ids[f"sign_{name}"], URL=self.w.call("import_file", world=None, path=str(SIGNS / f"flash_{name}.png"))["url"])

    def switch(self, who):
        """The button: puts the camera away, or brings it to whoever pressed. Returns False, True, or "back" if it was out already, but not here."""
        people = [u for u in self.w.call("users")["users"] if u.get("headPosition")]
        head = next((u["headPosition"] for u in people if (u["isLocal"] if who.host else u["id"] == who.uid)), None)
        at = self.where()
        back = self.on and (not at or bool(head) and math.dist([at[k] for k in "xyz"], [head[k] for k in "xyz"]) > FAR)
        if not at:
            self.anew()
        if self.on and not back:
            self.on = False
            self.cancel()
            self.quietly(lambda: self.lift(False))
            self.w.call("update_slot", id=self.ids["cam"], active=False)
            return False
        if head:
            size = max(.3, min(5, self.size()))
            at, turn = before(head, self.w.call("get_slot_transform", id=self.root)["global"]["position"], size)
            # out of whatever it hangs in: a hand that held it when it was put away moves on
            self.w.call("update_slot", id=self.ids["cam"], parentId="Root", position=at, rotation=turn, scale=dict.fromkeys("xyz", size))
        self.w.call("update_slot", id=self.ids["cam"], active=True)
        self.on, self.hands = True, {}
        self.turn += 1
        threading.Thread(target=self.watch, args=(self.turn,), daemon=True).start()
        return "back" if back else True

    def where(self):
        """Where the camera is, or None if somebody has deleted it."""
        try:
            return self.w.call("get_slot_transform", id=self.ids["cam"])["global"]["position"]
        except Exception as e:
            if "No element with RefID" in str(e) and not getattr(self.w, "lost", False):
                return None
            raise

    def anew(self):
        self.timed, self.ready, self.counts, self.shows = None, False, self.counts + 1, self.shows + 1
        self.up = self.alone = self.once = self.frozen = False
        self.dress(True)
        self.ids, self.label, self.noted = build(self.w, self.voiced), SNAP, ""
        self.quietly(self.load)
        if not self.flash:
            self.fold()
        self.made()

    def watch(self, turn):
        """While the camera is out: who picks it up? turn: a watch from before it was put away ends."""
        failed = 0
        while self.on and not self.gone and turn == self.turn and failed < 5:
            try:
                self.look()
                failed = 0
            except Exception as e:  # the camera or the world is gone, or Resonite is busy
                if getattr(self.w, "lost", False):
                    return
                if "No element with RefID" in str(e) and self.deleted(turn):
                    return
                failed += 1
                trouble("камера, нить:", e)
            time.sleep(.2)

    def deleted(self, turn):
        """Somebody has deleted the camera, which anyone may: it counts as put away, and the button makes a new one."""
        try:
            gone = self.where() is None
        except Exception:  # not known now: the watch asks again
            return False
        if gone and turn == self.turn:
            self.on = False
        return gone

    def look(self):
        hand, now = self.w.call("get_slot", id=self.ids["cam"], depth=0)["parent"], time.time()
        if self.w.call("get_slot", id=hand, depth=0)["name"] != "Holder":  # where a held thing hangs
            return
        new, self.hands[hand] = now - self.hands.get(hand, 0) > AGAIN, now
        if new:
            self.thread()

    def thread(self):
        """A spark runs from the camera to her belly and draws a thread of light behind it, which then fades."""
        ids = self.ids
        try:
            cam, to = (self.w.call("get_slot_transform", id=i)["global"] for i in (ids["cam"], self.heart))
            way = turntable.turned(turntable.back(cam["rotation"]), {k: to["position"][k] - cam["position"][k] for k in "xyz"})
            way = {k: way[k] / (cam["scale"][k] or 1) for k in way}
            self.w.set(ids["beam_m"], TintColor=gold(1))
            self.w.call("update_slot", id=ids["tip"], position={"x": 0, "y": 0, "z": 0}, active=True)
            self.w.set(ids["beam_s"], SlotB={"$ref": ids["tip"]})
            self.w.call("update_slot", id=ids["beam"], active=True)
            begin = time.time()
            while (k := (time.time() - begin) / RUN) < 1:
                self.w.call("update_slot", id=ids["tip"], position={i: way[i] * k * k for i in way})
                time.sleep(.025)
            self.w.set(ids["beam_s"], SlotB={"$ref": self.heart})  # from now on both ends follow by themselves
            self.w.call("update_slot", id=ids["tip"], active=False)
            begin = time.time()
            while (k := (time.time() - begin) / GLEAM) < 1:
                self.w.set(ids["beam_m"], TintColor=gold((1 - k) ** 2))
                time.sleep(.04)
        finally:
            for i in ("beam", "tip"):
                self.quietly(lambda: self.w.call("update_slot", id=ids[i], active=False))

    def lightning(self):
        """The button with the lightning. Returns whether it flashes now."""
        self.flash = not self.flash
        self.fold()
        return self.flash

    def fold(self):
        """The flash goes down, or pops up."""
        self.w.set(self.ids["sign_m"], Texture={"$ref": self.ids["sign_on" if self.flash else "sign_off"]})
        for i in ("bulb", "arm-1", "arm1"):  # they would stick out of the body
            self.w.call("update_slot", id=self.ids[i], active=self.flash)
        self.w.call("update_slot", id=self.ids["popup"], position={"x": 0, "y": 0 if self.flash else FOLDED, "z": 0})

    # --- the mirror

    def mirror(self):
        """The button «Зеркало», or ✕ below the mirror. Returns whether it is out now."""
        self.cancel()
        self.lift(not self.up)
        return self.up

    def lift(self, up):
        self.alone = False
        if up == self.up:
            return
        self.up, self.once = up, False
        self.thaw()
        self.w.set(self.ids["rt"], Size=FINE if up else COARSE)
        self.w.set(self.ids["start_t"], Text=TIMER)
        self.w.set(self.ids["glance_m"], EmissiveColor=RUNS if up else IDLE)
        self.w.call("update_slot", id=self.ids["wide"], active=up)

    def thaw(self):
        """The mirror is a mirror again."""
        self.shows += 1
        if self.frozen:
            self.frozen = False
            self.w.set(self.ids["wide_m"], **AS_MIRROR)
            self.w.set(self.ids["eye"], Enabled=True)

    def result(self):
        """The mirror shows what was taken, the right way round."""
        self.shows, self.frozen, self.once = self.shows + 1, True, True
        self.w.set(self.ids["eye"], Enabled=False)  # without new pictures it keeps the last one
        self.w.set(self.ids["wide_m"], **AS_PHOTO)
        self.w.set(self.ids["start_t"], Text=REPEAT)
        threading.Thread(target=self.linger, args=(self.shows,), daemon=True).start()

    def linger(self, n):
        until = time.time() + RESULT
        while n == self.shows and time.time() < until:
            time.sleep(.1)
        if n == self.shows:
            self.quietly(lambda: self.lift(False) if self.alone else self.thaw())

    def dress(self, on):
        """Shows what is written around her again, or hides it."""
        if self.bare == on:
            self.bare = not on
            self.quietly(lambda: self.stage(on))

    # --- the timer

    def timer(self, who):
        """The button «Таймер»: begins to count, or stops. Returns whether it counts now. When it is time, due() says so."""
        if self.timed:
            self.cancel()
            return False
        if not self.up:
            self.lift(True)
            self.alone = True
        self.thaw()
        self.timed, self.ready, self.counts = who, False, self.counts + 1
        self.dress(False)
        for i in ("time_t", "start_t"):
            self.w.set(self.ids[i], Text=CANCEL)
        self.w.set(self.ids["time_m"], EmissiveColor=RUNS)
        threading.Thread(target=self.countdown, args=(self.counts, SOON if self.once else COUNT), daemon=True).start()
        return True

    def countdown(self, n, count):
        begin = time.time()
        runs = lambda until: self.pause(begin + until, n)
        for left in range(count, 0, -1):
            at, steps = count - left, 2 if left <= HURRY else 1
            for step in range(steps):
                if not runs(at + step / steps):
                    return
                self.quietly(lambda: self.tick(left, left <= HURRY))
                if not runs(at + (step + .4) / steps):
                    return
                self.quietly(lambda: self.w.set(self.ids["lamp_p"], EmissiveColor=OUT))
        if runs(count):
            self.ready = True

    def pause(self, until, n):
        """Waits; returns whether this countdown is still the one that counts."""
        while n == self.counts and (rest := until - time.time()) > 0:
            time.sleep(min(rest, .1))
        return n == self.counts

    def tick(self, left, hurry):
        self.w.set(self.ids["left_t"], Text=f"{left}\n▼" if hurry else str(left), Size=4.0 if hurry else 1.6)
        self.w.call("update_slot", id=self.ids["left"], position=MIDST if hurry else CORNER)
        self.note(str(left))
        self.w.set(self.ids["lamp_p"], EmissiveColor=LIT)
        self.play("quick_p" if hurry else "beep_p")

    def play(self, player):
        for method in ("Stop", "Play"):
            self.w.call("call_method", target=self.ids[player], method=method, args=[])

    def due(self):
        """Who has set the timer, once and when it is time to take the picture; otherwise None. Then done() has to be called."""
        if self.timed and self.ready:
            who = self.timed
            self.stop()
            return who

    def stop(self):
        """Counts no longer, but her panel is still hidden: the picture comes now. Afterwards done()."""
        if self.timed:
            self.timed, self.ready, self.counts = None, False, self.counts + 1
            for i, m in (("left_t", {"Text": ""}), ("lamp_p", {"EmissiveColor": OUT}), ("time_t", {"Text": TIMER}), ("start_t", {"Text": REPEAT if self.once else TIMER}), ("time_m", {"EmissiveColor": IDLE})):
                self.quietly(lambda: self.w.set(self.ids[i], **m))
            self.quietly(lambda: self.note(""))

    def done(self, well):
        """The picture was taken, or not: the mirror shows it, and her panel is there again."""
        if well and self.up:
            self.quietly(self.result)
        self.dress(True)

    def cancel(self):
        """The timer is stopped: everything looks as before."""
        if self.timed:
            self.stop()
            self.done(False)
            if self.alone:
                self.quietly(lambda: self.lift(False))

    def shoot(self, who):
        """What the viewfinder shows at this moment: {"file", "others", "me", "shower", "selfie"}. others: people in the frame besides the one who pressed;
        me, shower: whether Soul and the one who pressed are in it; people: everybody in it from left to right, "me" is Soul;
        alone: whether it is a clear picture of one person."""
        self.folder.mkdir(mode=0o700, exist_ok=True)
        file = self.folder / f"{time.strftime('%Y-%m-%d_%H-%M-%S')}-{time.time_ns() // 1000 % 10**6:06}.jpg"
        lens = self.w.call("get_slot_transform", id=self.ids["lens"])["global"]
        state = self.w.call("get_component", id=self.ids["turn"])["members"]["State"]
        everybody = self.w.call("users")["users"]
        users = [u for u in everybody if u.get("headPosition")]
        self.quietly(lambda: self.name_to(lens["position"]))
        try:
            self.w.call("render_view", cameraId=self.ids["eye"], width=SIZE[0], height=SIZE[1], path=str(file), exclude=[self.ids["cam"]])
            os.chmod(file, 0o600)
            self.develop(who)
        finally:
            self.quietly(lambda: self.name_to(None))
        sees = lambda *places: bool(in_frame([("", p) for p in places], lens["position"], lens["rotation"]))
        here, theirs = self.w.call("get_slot_transform", id=self.root)["global"]["position"], [u["headPosition"] for u in users if (u["isLocal"] if who.host else u["id"] == who.uid)]
        me = sees({**here, "y": here["y"] + .3}, {**here, "y": here["y"] + 1})  # her knees or her face
        shower = sees(*[p for p in theirs if math.dist(p.values(), lens["position"].values()) > .8])  # nearer they are holding it
        others = in_frame([(u["name"], u["headPosition"]) for u in users if not (u["isLocal"] if who.host else u["id"] == who.uid)], lens["position"], lens["rotation"])
        selfie = bool(state["value"])
        shower, there = shower or selfie, []
        for u in users:
            mine = u["isLocal"] if who.host else u["id"] == who.uid
            if shower if mine else u["name"] in others:
                there.append((across(u["headPosition"], lens["position"], lens["rotation"]), {"name": u["name"], "id": u["id"], "host": u["isLocal"]}))
        clear = len(there) == 1 and (at := there[0][0]) and abs(at[0]) < .85 and at[1] < NEAR
        if me:
            her = across({**here, "y": here["y"] + 1}, lens["position"], lens["rotation"])
            clear = clear and her and her[1] > 2 * at[1]
            there.append((her, {"name": character.me.tag, "id": "me", "host": False}))
        there.sort(key=lambda t: t[0][0] if t[0] else 0)
        return {"file": str(file), "others": others, "me": me, "shower": shower, "selfie": selfie, "people": [p for _, p in there], "alone": bool(clear), "map": self.map(lens, here, everybody)}

    def map(self, lens, here, users):
        """Where everybody was at this moment, in the coordinates of the world, whether in the picture or not: {"camera", "me", "users"}, each with "pos", "yaw" (0 is north, where Z grows; 90 is east) and, for the camera, "pitch", how far up it looked."""
        spot = lambda p: {k: round(p[k], 2) for k in "xyz"}
        q = lens["rotation"]
        up = math.degrees(math.asin(max(-1, min(1, 2 * (q["y"] * q["z"] - q["w"] * q["x"])))))
        out = {"camera": {"pos": spot(lens["position"]), "yaw": round(places.yaw(q)) % 360, "pitch": round(up)}, "me": {"pos": spot(here)}, "users": []}
        try:
            if (way := self.facing()) is not None:
                out["me"]["yaw"] = round(way) % 360
        except Exception as e:
            trouble("куда я смотрю:", e)
        for u in users:
            if not u.get("headPosition"):
                continue
            one = {"name": u["name"], "id": u["id"], **({"host": True} if u["isLocal"] else {}), "pos": spot(u["headPosition"])}
            try:
                head = next(c["id"] for c in self.w.call("get_slot", id=u["rootSlot"]["$ref"], depth=1)["children"] if c.get("name") == "Head")
                one["yaw"] = round(places.yaw(self.w.call("get_slot_transform", id=head)["global"]["rotation"])) % 360
            except Exception as e:  # where they stood is worth more than where they looked
                if getattr(self.w, "lost", None):
                    raise
            out["users"].append(one)
        return out

    def develop(self, who):
        """The photo for people: of the same moment, before the flash. If it does not work out, she has seen hers all the same."""
        try:
            cam = self.w.call("get_slot_transform", id=self.ids["cam"])["global"]
            d = tempfile.TemporaryDirectory(prefix="soulkit_print_")
            large = pathlib.Path(d.name) / "photo.jpg"
            self.w.call("render_view", cameraId=self.ids["eye"], width=prints.SIZE[0], height=prints.SIZE[1], path=str(large), exclude=[self.ids["cam"]])
        except Exception as e:
            trouble("фото из камеры:", e, 300)
            return

        def out():
            with d:
                try:
                    self.prints.give(large, cam, who.host)
                except Exception as e:
                    if not getattr(self.w, "lost", False):
                        trouble("фото из камеры:", e, 300)
        threading.Thread(target=out, daemon=True).start()

    def shutter(self, label):
        """What the shutter button says as long as nothing is told()."""
        if label != self.label:
            self.label = label
            self.w.set(self.ids["snap_text"], Text=label)

    def again(self):
        """Her language has changed."""
        self.label = SNAP
        self.w.set(self.ids["snap_text"], Text=SNAP)
        self.w.set(self.ids["tab_text"], Text=SELFIE)
        self.w.set(self.ids["time_t"], Text=CANCEL if self.timed else TIMER)
        self.w.set(self.ids["start_t"], Text=CANCEL if self.timed else REPEAT if self.once else TIMER)
        self.w.set(self.ids["glance_t"], Text=MIRROR)
        self.speak(SPEAK)

    def speak(self, text):
        """What the button «Снять + голос» says."""
        if self.voiced:
            self.w.set(self.ids["say_t"], Text=text)

    def fire(self, k):
        """The flash, for those in front of the camera: 1 is full, 0 is out."""
        mix = {c: DIM["baseColor"][c] + (FIRED["baseColor"][c] - DIM["baseColor"][c]) * k for c in "rgba"}
        self.quietly(lambda: self.w.set(self.ids["bulb_p"], EmissiveColor={"baseColor": mix, "profile": "sRGB"}))
        self.quietly(lambda: self.w.set(self.ids["light_l"], Enabled=k > 0, Intensity=3.0 * k))

    def note(self, text):
        """Words on the screen of the camera: whoever holds it looks there, and not at her panel."""
        if text != self.noted:
            self.noted = text
            self.w.set(self.ids["note_t"], Text=text)
            self.w.call("update_slot", id=self.ids["note"], active=bool(text))

    def taken(self, well):
        """Click, flash, and the picture stands still for a moment, so that nobody has to wonder whether it was taken."""
        self.shot += 1
        threading.Thread(target=self.blink, args=(well, self.shot), daemon=True).start()

    def blink(self, well, n):
        bright = self.flash
        try:
            if well:
                self.w.set(self.ids["eye"], Enabled=False)  # without new pictures the screen keeps the last one; before the flash, or that would be in it
                if bright:
                    self.fire(1)
                    self.w.set(self.ids["flash_m"], TintColor=pale(1))
                    self.w.call("update_slot", id=self.ids["flash"], active=True)
                self.quietly(lambda: self.play("click_p"))
            self.note(TAKEN if well else FAILED)
            begin = time.time()
            while well and bright and n == self.shot and (k := (time.time() - begin) / FLASH) < 1:
                self.w.set(self.ids["flash_m"], TintColor=pale((1 - k) ** 1.5))
                self.fire((1 - k) ** 1.5)
                time.sleep(.03)
            if n == self.shot:
                self.w.call("update_slot", id=self.ids["flash"], active=False)
            time.sleep(max(0, begin + STILL - time.time()))
        except Exception as e:
            trouble("камера, вспышка:", e)
        finally:
            if n == self.shot:
                self.fire(0)  # also when this one failed: the one before may have lit it
            if n == self.shot:  # otherwise the next picture sees to it
                self.quietly(lambda: self.frozen or self.w.set(self.ids["eye"], Enabled=True))
                self.quietly(lambda: self.noted in (TAKEN, FAILED) and self.note(""))

    @staticmethod
    def quietly(do):
        try:
            do()
        except Exception:  # the camera is gone by now
            pass

    def close(self):
        self.gone = True
        self.w.call("destroy", id=self.ids["cam"], undoable=False)
