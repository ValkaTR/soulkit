"""The small interface: one round button beside her instead of the panel and the bubble. You press it, speak, and hear the answer; nothing is written.

A double click on her body goes from everything to this button and back: the panels fly into it and out of it, see panels.folding(). They also do so by themselves when nobody has used them for a while (config.json: "fold_minutes", 3; 0: never). Her name above her head stays, and so does the plate, if it is out.
Its colour and its icon say what she does. Green: press and speak. Red: she listens, and it swells with the voice; press when you are done. Amber: she thinks or speaks; hold it for three seconds for «Стоп», it turns red and grows meanwhile. Grey with a crossed microphone: she cannot hear now. Grey with dots, for a moment: she has got it, and a press does nothing yet.
A blue dot: there is something she has only written and not said, so open the panel. Plots, pictures and Claude's questions still appear beside her."""
import pathlib
import listen, plate
from trouble import trouble

SIGNS = pathlib.Path(__file__).resolve().parent / "signs"
ALL, SMALL, NONE = "all", "small", "none"  # NONE: only while a photo is taken
NEXT = {ALL: SMALL, SMALL: ALL}
BUSY, STOPS, AROUND = "c07a1e", "e0142c", "2e6fd6"  # amber; red; the blue of «Послушать мир»
LOOKS = {"idle": (listen.IDLE, "mic"), "listens": (listen.LISTENS, "mic"), "muted": (listen.LISTENS, "mic_off"), "busy": (BUSY, "dots"), "around": (AROUND, "mic"), "deaf": (listen.DEAF, "mic_off"), "wait": (listen.DEAF, "dots")}
CALM = 3  # seconds after a recording in which the button does nothing: whoever presses once too often must not stop her
QUIET = "Молчу."  # what she writes after «Стоп» is nothing to be read
LARGE = 1.25  # how much larger all of it is than drawn in build()
SWELL, STEP = .35, .03  # how much it grows with a loud voice, and how much is worth drawing


def build(vec, col, slot, add, painted, parent):
    """Into the plan of her body, see live.build()."""
    slot("mini", "Small button", parent, (-.42, .98, -.3))
    for i, name, r, thick, colour in (("mini_rim", "Rim", .056, .014, "1a2150"), ("mini_disc", "Button", .049, .022, listen.IDLE)):
        slot(i, name, "mini", tip=90)
        add(i, i + "_q", "CylinderMesh", Radius=r, Height=thick, Sides=40)
        add(i, i + "_m", "PBS_Metallic", AlbedoColor=col(colour), EmissiveColor=col(colour, .4), Smoothness=.5)
        add(i, i + "_r", "MeshRenderer", Mesh=f"@{i}_q")
        painted.append((i + "_r", i + "_m"))
    add("mini", "mini_c", "BoxCollider", Size=vec((.11, .11, .03)))
    add("mini", "mini_b", "TouchButton", AcceptPhysicalTouch=True, AcceptRemoteTouch=True)
    slot("mini_icon", "Icon", "mini", (0, 0, -.0118))
    add("mini_icon", "mini_icon_q", "QuadMesh", Size={"x": .062, "y": .062})
    add("mini_icon", "mini_icon_m", "UnlitMaterial", BlendMode="Alpha")
    add("mini_icon", "mini_icon_r", "MeshRenderer", Mesh="@mini_icon_q")
    painted.append(("mini_icon_r", "mini_icon_m"))
    for k in {icon for _, icon in LOOKS.values()}:
        add("mini", f"mini_{k}", "StaticTexture2D")
    slot("mini_dot", "Something to read", "mini", (.042, .042, -.01))
    add("mini_dot", "mini_dot_q", "IcoSphereMesh", Radius=.013, Subdivisions=2)
    add("mini_dot", "mini_dot_m", "PBS_Metallic", AlbedoColor=col("4aa8ff"), EmissiveColor=col("4aa8ff", .9))
    add("mini_dot", "mini_dot_r", "MeshRenderer", Mesh="@mini_dot_q")
    painted.append(("mini_dot_r", "mini_dot_m"))


class Mini:
    held = 0  # how far «Стоп» is held down, 0 to 1

    def __init__(self, w, ids):
        self.w, self.ids, self.shown, self.read = w, ids, {"size": 1}, None  # read: the last page of hers that was there to be read
        try:
            for k in {icon for _, icon in LOOKS.values()}:
                w.set(ids[f"mini_{k}"], URL=w.call("import_file", world=None, path=str(SIGNS / f"{k}.png"))["url"])
        except Exception as e:  # the colours say the same
            trouble("маленькая кнопка без значков:", e, 300)
        w.call("run_batch", ops=[{"tool": "update_slot", "args": {"id": ids[k], "active": False, **({"scale": dict.fromkeys("xyz", LARGE)} if k == "mini" else {})}} for k in ("mini", "mini_dot")])

    def state(self, taken, ears, around, calm=False):
        """What she does now. taken: she answers. calm: a press counts for nothing yet."""
        if ears and ears.who:
            return "wait" if ears.shown and ears.shown[1] == listen.THINKS else "muted" if ears.muted else "listens"
        return "wait" if calm else "busy" if taken else "around" if around and around.who else "deaf" if not ears or ears.closed else "idle"

    def unread(self, page, voice):
        """Whether her last words can only be read. voice: whether she has one."""
        return bool(page and page is not self.read and page["text"].strip() not in ("", QUIET) and (not page.get("said") or page.get("part") or not voice))

    def look(self, mode, state, level, page, voice):
        """Asked several times a second; draws only what has changed."""
        if mode != SMALL:
            if mode == ALL:
                self.read = page
            return
        colour, icon = LOOKS[state]
        size = 1 + SWELL * min(1, max(0, level)) ** .5 if state == "listens" else 1
        if self.held and state == "busy":
            colour, size = STOPS, 1 + SWELL * min(1, self.held)
        now = {"look": (colour, icon), "dot": state in ("idle", "deaf") and self.unread(page, voice), "size": 1 + round((size - 1) / STEP) * STEP}
        ops = []
        if now["look"] != self.shown.get("look"):
            ops += [("update_component", "mini_disc_m", {"members": {"AlbedoColor": plate.tint(colour), "EmissiveColor": plate.tint(colour, .4)}}), ("update_component", "mini_icon_m", {"members": {"Texture": {"$ref": self.ids[f"mini_{icon}"]}}})]
        if now["dot"] != self.shown.get("dot"):
            ops.append(("update_slot", "mini_dot", {"active": now["dot"]}))
        if now["size"] != self.shown.get("size"):
            ops.append(("update_slot", "mini", {"scale": dict.fromkeys("xyz", LARGE * now["size"])}))
        if ops:
            self.w.call("run_batch", ops=[{"tool": tool, "args": {"id": self.ids[i], **a}} for tool, i, a in ops])
            self.shown = now
