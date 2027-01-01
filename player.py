"""The player: a panel in the world for one sound, with which anybody can play, pause, stop, wind and repeat it, and see what is in it. It stays until somebody closes it, and can be kept in an inventory.

Above, while it sounds: a spectrum of 160 thin bars, from 50 Hz to 20 kHz, and an oscilloscope. Below: the whole sound as a spectrogram with its loudness under it, and a needle; whoever presses there winds to that place.
Everything in it is made of Resonite's own components and a little ProtoFlux, so that it works for everybody, also while she sleeps. The playback is the same for all.

The same panel without the sound of its own is an analyser of the room, see build() with room=True: a virtual ear in it hears whatever sounds around it, voices and music alike, and the bars and the wave are as large as the panel. It only draws; nothing is recorded, and every guest's own computer works out what they see.

Learned from an analyser that a friend of ValkaTR made and gave away (CC0, thank you!): FFT_RealAnalyzer and bars driven by ProtoFlux. There 512 bars with 22 nodes each show the linear spectrum. Here the scale is logarithmic in both directions, four bars share their nodes, and each bar takes its value from the analyser whose lines are as wide as the bar: long windows for the low tones, short ones for the high, so no tone can fall between two bars."""
import math, pathlib, struct, subprocess, time, zlib

import numpy as np

import relief

UIX, CORE, NODE = "FrooxEngine.UIX.", "FrooxEngine.FrooxEngine.ProtoFlux.CoreNodes.", "FrooxEngine.ProtoFlux.Runtimes.Execution.Nodes."
SIGNS = pathlib.Path(__file__).resolve().parent / "signs"
STATES = "play", "pause"  # the buttons whose colour tells whether it sounds
ICONS = "play", "pause", "stop", "loop", "volume"
SIZE, UNIT = (1000, 640), .0009  # of the canvas, and metres for one of its units
WIDE, HIGH = SIZE[0] * UNIT, SIZE[1] * UNIT
RATE, LOW, HIGHEST = 48000, 50., 20000.
BARS, ALL, WINDOWS = 160, 512, (8192, 4096, 2048, 1024, 512, 256, 128)
FLOOR = 72       # decibels from the bottom of the picture to a sine at full volume
FULL = .27       # what FFT_RealAnalyzer gives for such a sine: a half, times the mean of the Hamming window
LIVELY = 56      # the same for the bars: below that the analyser shows mostly what its own window does
ROOM, TALLER = 10, 3  # in a room all is quieter than a file: decibels the bars stand higher there, and how many times the wave is magnified
GREEN, RED, BLUE, GREY = "1f7a45", "8a2836", "2a3580", "3b3e4c"  # play, stop, what can be pressed, and what has been
QUICK = 18.      # how fast the bars follow
PICTURE, SHAPE = (1024, 200), 56  # the spectrogram, and the rows below it for the loudness
COLOURS = np.array([(0, 9, 12, 34), (.3, 58, 26, 110), (.55, 176, 48, 110), (.78, 246, 140, 50), (1, 255, 246, 214)], float)
LOUD = .5        # the volume at first


def decoded(file):
    """Any recording as one channel."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(file), "-vn", "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"], check=True, capture_output=True, timeout=120).stdout
    return np.frombuffer(raw, "<f4")


def height(amplitude, full):
    """0 to 1: how high an amplitude stands, in decibels."""
    return np.clip(1 + 20 * np.log10(np.maximum(amplitude, 1e-12) / full) / FLOOR, 0, 1)


def drawn(x):
    """The spectrogram with the loudness under it, as an array (rows, columns, 3). Each column and each row shows the loudest that falls into it, so that a short click or a thin line is not lost."""
    (wide, rows), n = PICTURE, WINDOWS[0]
    window = np.hanning(n)
    padded = np.pad(np.asarray(x, np.float32), n // 2)
    steps = max(1, math.ceil(max(len(x), 1) / wide / n * 2))  # how many looks make one column
    edges = LOW * (HIGHEST / LOW) ** (np.arange(rows + 1) / rows) * n / RATE
    first, last = np.floor(edges[:-1]).astype(int), np.maximum(np.ceil(edges[1:]).astype(int), np.floor(edges[:-1]).astype(int) + 1)
    middle = (edges[:-1] + edges[1:]) / 2
    seen = np.zeros((rows, wide))
    for s in range(steps):
        at = ((np.arange(wide) + (s + .5) / steps) / wide * len(x)).astype(int)
        for c in range(0, wide, 128):
            mag = abs(np.fft.rfft(padded[at[c:c + 128, None] + np.arange(n)] * window, axis=1)).T / n
            for r in range(rows):
                if last[r] - first[r] > 2:
                    v = mag[first[r]:last[r]].max(0)
                else:  # a row narrower than a line: between two of them
                    i = int(middle[r]); v = mag[i] + (mag[i + 1] - mag[i]) * (middle[r] - i)
                seen[r, c:c + 128] = np.maximum(seen[r, c:c + 128], v)
    level = height(seen, .25)[::-1]
    out = np.stack([np.interp(level, COLOURS[:, 0], COLOURS[:, k]) for k in (1, 2, 3)], -1)
    cut = np.linspace(0, len(x), wide + 1).astype(int)
    peak = np.array([abs(x[a:max(b, a + 1)]).max() if a < len(x) else 0 for a, b in zip(cut, cut[1:])])
    peak = peak / max(peak.max(), 1e-9) * (SHAPE / 2 - 3)
    off = abs(np.arange(SHAPE) - SHAPE / 2 + .5)[:, None]
    shape = np.where((off <= np.maximum(peak, .5))[..., None], (90, 200, 250), (16, 22, 58))
    return np.vstack([out, shape]).astype(np.uint8)


def png(picture, file):
    rows, wide = picture.shape[:2]
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    lines = np.hstack([np.zeros((rows, 1), np.uint8), picture.reshape(rows, -1)]).tobytes()
    pathlib.Path(file).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", wide, rows, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(lines, 6)) + chunk(b"IEND", b""))


def lines(bars=BARS):
    """For each bar: (which window, its lines there, None: the loudest of them counts, or how far from the first to the second it looks). The lines of an analyser are two of its steps wide on either side; the smallest step is taken with which a tone between two bars is still seen."""
    out, r = [], (HIGHEST / LOW) ** (1 / bars)
    for b in range(bars):
        low, high = LOW * r ** b, LOW * r ** (b + 1)
        n = next((n for n in WINDOWS if RATE / n * 1.8 >= high - low), WINDOWS[-1])
        step, f = RATE / n, math.sqrt(low * high)
        many = max(1, math.ceil((high - low) / (step * 1.8)))
        if many == 1:  # between two lines, so that neighbours do not stand there in steps
            out.append((n, [max(1, int(f / step)), max(1, int(f / step)) + 1], f / step % 1))
        else:
            out.append((n, sorted({max(1, round((low + (high - low) * (k + .5) / many) / step)) for k in range(many)}), None))
    return out


def parts(title, seconds, url, picture, icons, name, tag, at, turn, scale, room=False):
    """(the plan for bulk_build, [(component, member, component, its member)]: wires between single fields, which it cannot lay)"""
    bars = ALL if room else BARS
    vec = lambda *a: dict(zip("xyzw", a))
    col = lambda hex_, a=1.: {"baseColor": {**{k: int(hex_[i:i + 2], 16) / 255 for k, i in zip("rgb", (0, 2, 4))}, "a": a}, "profile": "sRGB"}
    part = lambda i, kind, **m: {"id": i, "type": kind, "members": m}
    slots, wires = [], []

    def slot(i, label, parent="top", *c, pos=(0, 0, 0), size=(1, 1, 1)):
        slots.append({"id": i, "name": label, "parent": "@" + parent, "position": vec(*pos), "scale": vec(*size), "components": list(c)})
        return i

    def rect(i, label, parent, x0, y0, x1, y1, *c):
        """Between these points of its parent, in parts of it."""
        return slot(i, label, parent, part(i + "_rt", UIX + "RectTransform", AnchorMin=vec(x0, y0), AnchorMax=vec(x1, y1)), *c)

    def area(i, label, x0, y0, x1, y1, *c):
        """The same on the panel, in units of the canvas."""
        return rect(i, label, "back", x0 / SIZE[0], y0 / SIZE[1], x1 / SIZE[0], y1 / SIZE[1], *c)

    def text(i, x0, y0, x1, y1, words, size, colour, align):
        area(i, "Text", x0, y0, x1, y1, part(i + "_t", UIX + "Text", Content=words, Color=col(colour), Size=float(size), HorizontalAlign=align, VerticalAlign="Middle", HorizontalAutoSize=True, VerticalAutoSize=True, AutoSizeMin=12., AutoSizeMax=float(size)))

    fill = lambda i, colour, a=1.: part(i + "_i", UIX + "Image", Tint=col(colour, a))

    def icon(i, parent, which, margin=.2):
        rect(i, "Icon", parent, margin, margin, 1 - margin, 1 - margin, part(i + "_x", UIX + "RawImage", Texture=f"@tex_{which}", PreserveAspect=True))

    slots.append({"id": "top", "name": name, "tag": tag, "persistent": True, "position": vec(*at), "rotation": vec(*turn), "scale": vec(*scale), "components": [
        part("root", "ObjectRoot"), part("grab", "Grabbable", Scalable=True),
        *([part("player", "AudioListener")] if room else [  # nobody's ear: it belongs to no output
        part("clip", "StaticAudioClip", URL=url), part("player", "AudioClipPlayer", Clip="@clip"),
        part("out", "AudioOutput", Source="@player", Volume=LOUD, MinDistance=1., MaxDistance=25., DistanceSpace="Global", DopplerLevel=0.),
        part("tex", "StaticTexture2D", URL=picture, FilterMode="Bilinear", WrapModeU="Clamp", WrapModeV="Clamp", MipMaps=False, DirectLoad=True), *(part(f"tex_{k}", "StaticTexture2D", URL=icons[k]) for k in ICONS)])]})
    slot("board", "Board", "top", part("board_q", "BoxMesh", Size=vec(WIDE + .024, HIGH + .024, .016)), part("board_m", "PBS_Metallic", AlbedoColor=col("2a3580"), EmissiveColor=col("0a0e24"), Smoothness=.6), part("board_r", "MeshRenderer", Mesh="@board_q"),
         part("board_c", "BoxCollider", Size=vec(WIDE + .024, HIGH + .024, .016)), pos=(0, 0, .012))
    slot("canvas", "Canvas", "top", part("canvas_c", UIX + "Canvas", Size=vec(*SIZE), StartingOffset=-480), size=(UNIT,) * 3)
    rect("back", "Background", "canvas", 0, 0, 1, 1, fill("back", "0c1130"))

    # above: what it is called, and ✕
    text("name", 24, 586, 920, 630, ("" if room else "♪ ") + title, 32, "ffb45a", "Left")
    area("shut", "Close", 940, 586, 988, 630, fill("shut", "b03a44"), part("shut_b", UIX + "Button"), part("shut_d", "ButtonDestroy", Target="@top"))
    rect("shut_s", "Text", "shut", .1, .05, .9, .95, part("shut_t", UIX + "Text", Content="✕", Color=col("fff2e0"), Size=30., HorizontalAlign="Center", VerticalAlign="Middle"))

    # what sounds just now: the bars, and the wave. Both are drawn again and again, so each is a piece of its own
    area("live", "Spectrum", *((24, 236, 976, 572) if room else (24, 400, 724, 572)), fill("live", "050818"), part("live_g", UIX + "GraphicChunkRoot"))
    for f, label in ((100, "100"), (1000, "1k"), (10000, "10k")):
        x = math.log(f / LOW) / math.log(HIGHEST / LOW)
        rect(f"grid{f}", label, "live", x - .0012, 0, x + .0012, 1, fill(f"grid{f}", "2a3580"))
        rect(f"hz{f}", "Text", "live", x + .006, .9 if room else .84, x + .12, .99, part(f"hz{f}_t", UIX + "Text", Content=label, Color=col("7f8fd0"), Size=20., HorizontalAlign="Left", VerticalAlign="Middle"))
    warm, cold = (255, 168, 64), (72, 196, 255)
    for b in range(bars):
        t = b / (bars - 1)
        rect(f"bar{b}", "Bar", "live", (b + .18) / bars, 0, (b + .82) / bars, .004, fill(f"bar{b}", "".join(f"{round(p + (q - p) * t):02x}" for p, q in zip(warm, cold))))
    area("scope", "Oscilloscope", *((24, 16, 976, 220) if room else (740, 400, 976, 572)), fill("scope", "050818"), *([part("scope_k", UIX + "Mask", ShowMaskGraphic=True)] if room else []), part("scope_g", UIX + "GraphicChunkRoot"))
    rect("zero", "Zero", "scope", 0, .496, 1, .504, fill("zero", "2a3580"))
    over = TALLER / 2
    if not room:  # a pause keeps the picture. The bars can be held, but this mesh draws whatever comes, silence too: so a little camera looks at it while it sounds, and its last picture is what stays
        wide, high = 236, 172
        x, y = ((740 + 976) / 2 - SIZE[0] / 2) * UNIT, ((400 + 572) / 2 - SIZE[1] / 2) * UNIT
        rect("still", "Kept", "scope", .01, .04, .99, .96, part("still_x", UIX + "RawImage", Texture="@film", InteractionTarget=False))
        slot("moving", "Moving", "top", part("moving_c", UIX + "Canvas", Size=vec(wide * .98, high * .92), StartingOffset=-470, AcceptRemoteTouch=False, AcceptPhysicalTouch=False), pos=(x, y, -.0012), size=(UNIT,) * 3)
        rect("zero2", "Zero", "moving", 0, .4957, 1, .5043, fill("zero2", "2a3580"))
        slot("eye", "Camera for the pause", "top", part("film", "RenderTextureProvider", Size={"x": 694, "y": 474}), part("eye_c", "Camera", RenderTexture="@film", Projection="Perspective", FieldOfView=2 * math.degrees(math.atan(high * .46 * UNIT / .3)), NearClipping=.001, FarClipping=100., Clear="Color", ClearColor=col("050818"), Postprocessing=False, RenderShadows=False, ForwardOnly=True), pos=(x, y, -.3))
    rect("wave", "Wave", "scope" if room else "moving", *((.01, .5 - over, .99, .5 + over) if room else (0, 0, 1, 1)), part("wave_w", UIX + "RectMesh<FrooxEngine.AudioSourceWaveformMesh>"))

    number = lambda i, v, kind="float": part(i, NODE + f"ValueInput<{kind}>", Value=v)
    if not room:
        # the whole of it, where one can wind
        area("track", "Track", 24, 104, 976, 386, part("track_x", UIX + "RawImage", Texture="@tex"), part("track_s", UIX + "Slider<float>"), part("track_p", "PlaybackPositionDriver", Source="@player", UseNormalizedPosition=True, WriteBack=True))
        rect("needle", "Needle", "track", 0, .5, 0, .5, part("needle_g", UIX + "GraphicChunkRoot"))
        slots[-1]["components"][0]["members"].update(OffsetMin=vec(-2, -141), OffsetMax=vec(2, 141))  # a slider puts its handle on a single point in the middle
        rect("needle_l", "Line", "needle", 0, 0, 1, 1, fill("needle_l", "ffffff", .9))
        wires += [("track_p", "Target", "track_s", "Value"), ("track_s", "HandleAnchorMinDrive", "needle_rt", "AnchorMin"), ("track_s", "HandleAnchorMaxDrive", "needle_rt", "AnchorMax")]

        # below: the buttons
        for n, (k, label, does) in enumerate((("play", "Play", "Resume"), ("pause", "Pause", "Pause"), ("stop", "Stop", "Stop"), ("loop", "Loop", None))):
            x = 24 + n * 112
            area(k, label, x, 16, x + 100, 88, fill(k, {"play": GREEN, "stop": RED}.get(k, BLUE)), part(k + "_b", UIX + "Button"), *([part(k + "_a", "ButtonPlaybackAction", Playback="@player", OnPress=does)] if does else ()))
            if k in STATES:  # grey while it has nothing to do
                rect(k + "_off", "Nothing to do", k, 0, 0, 1, 1, fill(k + "_off", GREY))  # over the button, for its own colour belongs to Resonite, which lights it up under a hand
                slot(k + "_is", label + " is grey", "top", part(k + "_d", CORE + "ValueFieldDrive<bool>", Value="@sounds" if k == "play" else "@silent"))
            if k == "loop":  # bright while it is on
                rect("loop_on", "On", "loop", 0, 0, 1, 1, fill("loop_on", "d2641c"))
            icon(k + "_s", k, k)
        for i, x0, x1, align, form in (("time", 476, 580, "Right", "{0:0.0}"), ("whole", 592, 696, "Left", "/ {0:0.0}")):  # written by Resonite, so that both have the comma or the point its user is used to
            text(i, x0, 16, x1, 88, "", 30, "cfd8ff", align)
            slots[-1]["components"] += [part(i + "_v", "ValueField<float>", Value=float(seconds)), part(i + "_f", "ValueTextFormatDriver<float>", Format=form)]
            wires += [(i + "_f", "Source", i + "_v", "Value"), (i + "_f", "Text", i + "_t", "Content")]
        slots[-2]["components"].append(part("time_p", "PlaybackPositionDriver", Source="@player", UseNormalizedPosition=False))
        wires.append(("time_p", "Target", "time_v", "Value"))
        area("vol", "Volume icon", 700, 24, 756, 80)
        icon("vol_s", "vol", "volume", .05)
        area("slide", "Volume", 766, 16, 976, 88, fill("slide", "0c1130"), part("slide_s", UIX + "Slider<float>", Value=LOUD), part("slide_v", "ValueCopy<float>"))
        rect("rail", "Rail", "slide", 0, .44, 1, .56, fill("rail", "2a3580"))
        rect("full", "Level", "slide", 0, .5, LOUD, .5, fill("full", "ffb45a"))
        slots[-1]["components"][0]["members"].update(OffsetMin=vec(0, -4.3), OffsetMax=vec(0, 4.3))
        rect("knob", "Knob", "slide", LOUD, .5, LOUD, .5, fill("knob", "fff2e0"))
        slots[-1]["components"][0]["members"].update(OffsetMin=vec(-7, -22), OffsetMax=vec(7, 22))
        wires += [("slide_v", "Source", "slide_s", "Value"), ("slide_v", "Target", "out", "Volume"), ("slide_s", "HandleAnchorMinDrive", "knob_rt", "AnchorMin"), ("slide_s", "HandleAnchorMaxDrive", "knob_rt", "AnchorMax"), ("slide_s", "FillLineDrive", "full_rt", "AnchorMax")]

        slot("loops", "Loop", "top", part("who_r", "FrooxEngine.ProtoFlux.GlobalReference<FrooxEngine.IPlayable>", Reference="@player"), part("who", CORE + "ElementSource<FrooxEngine.IPlayable>", Source="@who_r"),
             part("press_r", "FrooxEngine.ProtoFlux.GlobalReference<FrooxEngine.IButton>", Reference="@loop_b"), part("press", NODE + "FrooxEngine.Interaction.ButtonEvents", Button="@press_r", Pressed="@turn"),
             part("sounds", NODE + "FrooxEngine.Playback.IsPlaying", Source="@who"), part("silent", NODE + "Operators.NOT_Bool", A="@sounds"),
             part("where", NODE + "FrooxEngine.Playback.NormalizedPosition", Source="@who"), number("first", .0001), number("last", .9999), part("begun", NODE + "Operators.ValueGreaterThan<float>", A="@where", B="@first"), part("open", NODE + "Operators.ValueLessThan<float>", A="@where", B="@last"),
             part("amid", NODE + "Operators.AND_Bool", A="@begun", B="@open"), part("held", NODE + "Operators.AND_Bool", A="@silent", B="@amid"), part("free", NODE + "Operators.NOT_Bool", A="@held"),  # held: it pauses somewhere in the middle
             number("fast", QUICK), number("never", 0.), part("quick", NODE + "ValueConditional<float>", Condition="@held", OnTrue="@never", OnFalse="@fast"), part("is", NODE + "FrooxEngine.Playback.IsLooped", Source="@who"), part("not", NODE + "Operators.NOT_Bool", A="@is"), part("turn", NODE + "FrooxEngine.Playback.SetLoop", Target="@who", Loop="@not"))
        for what, label, node in (("eye", "Camera sees", "sounds"), ("moving", "Wave moves", "free"), ("still", "Wave is kept", "held")):
            slot(what + "_is", label, "top", part(what + "_d", CORE + "ValueFieldDrive<bool>", Value="@" + node))
        slot("lit", "Loop is on", "top", part("lit_d", CORE + "ValueFieldDrive<bool>", Value="@is"))

    # the bars
    ears = [part(f"fft{n}", "FFT_RealAnalyzer", Source="@player", WindowSize=f"FFT_{n}", WindowFilter="Hamming", BufferMode="Rolling", OutputFormat="Magnitude", OutputLength="Half", NormalizeOutput=True) for n in WINDOWS]
    for n in WINDOWS:
        ears += [part(f"list{n}_r", "FrooxEngine.ProtoFlux.GlobalReference<RawArray<float>>"), part(f"list{n}", CORE + "ElementSource<RawArray<float>>", Source=f"@list{n}_r")]
        wires.append((f"list{n}_r", "Reference", f"fft{n}", "FFT"))
    k = 20 / LIVELY
    four = lambda v: vec(v, v, v, v)
    slot("ears", "Analysers", "top", *ears, number("by", four(k), "float4"), number("up", four(1 - k * math.log10(FULL) + room * ROOM / LIVELY), "float4"), *([number("quick", QUICK)] if room else []))
    those = lines(bars)
    for g in range(0, bars, 4):
        c = []
        for b in range(g, g + 4):
            n, ks, between = those[b]
            for j, line in enumerate(ks):
                c += [number(f"i{b}_{j}", line, "int"), part(f"v{b}_{j}", NODE + "Collections.GetAtValue<RawArray<float>,float>", Collection=f"@list{n}", Index=f"@i{b}_{j}")]
                if j and between is not None:
                    c += [number(f"b{b}", between), part(f"m{b}_1", NODE + "Math.ValueLerp<float>", From=f"@v{b}_0", To=f"@v{b}_1", Lerp=f"@b{b}")]
                elif j:
                    c.append(part(f"m{b}_{j}", NODE + "Math.ValueMax<float>", A=f"@v{b}_{j}", B=f"@{'m' if j > 1 else 'v'}{b}_{j - 1}"))
        ends = [f"@{'m' if len(those[b][1]) > 1 else 'v'}{b}_{len(those[b][1]) - 1}" for b in range(g, g + 4)]
        c += [part(f"all{g}", NODE + "Operators.Pack_Float4", **dict(zip("XYZW", ends))), part(f"log{g}", NODE + "Math.Log10_Float4", N=f"@all{g}"), part(f"mul{g}", NODE + "Operators.ValueMul<float4>", A=f"@log{g}", B="@by"),
              part(f"add{g}", NODE + "Operators.ValueAdd<float4>", A=f"@mul{g}", B="@up"), part(f"cut{g}", NODE + "Math.Clamp01_Float4", N=f"@add{g}"), part(f"soft{g}", NODE + "Math.ValueSmoothLerp<float4>", Input=f"@cut{g}", Speed="@quick"),
              part(f"un{g}", NODE + "Operators.Unpack_Float4", V=f"@soft{g}")]
        slot(f"group{g}", f"Bars {g + 1}-{g + 4}", "ears", *c)
        for b, axis in zip(range(g, g + 4), "XYZW"):
            slot(f"drive{b}", f"Bar {b + 1}", f"group{g}", number(f"x{b}", (b + .82) / bars), part(f"top{b}", NODE + "Operators.Pack_Float2", X=f"@x{b}"), part(f"d{b}", CORE + "ValueFieldDrive<float2>", Value=f"@top{b}"))
            wires.append((f"top{b}", "Y", f"un{g}", axis))
    return {"slots": slots}, wires


def build(w, title, seconds, url, picture, icons, name, tag, at, turn, scale=(1, 1, 1), room=False):
    """Puts it into the world. Returns the ids of its parts. room: the analyser, which needs no sound, picture or icons."""
    bars = ALL if room else BARS
    plan, wires = parts(title, seconds, url, picture, icons, name, tag, at, turn, scale, room)
    kit = relief.Kit(w)
    kit.dress(plan["slots"], {"back_i": relief.PANEL, **dict.fromkeys(("live_i", "scope_i", "slide_i"), relief.SUNK), **dict.fromkeys(("loop_on_i", "knob_i"), relief.PLAIN), **{k + "_off_i": relief.RAISED for k in STATES}})
    q = next(c for s in plan["slots"] for c in s["components"] if c["id"] == "board_q")
    q["type"], q["members"] = kit.board(WIDE + .024, HIGH + .024, .016, .034, .006)
    first, *more = pieces(plan["slots"])
    ids = {}

    def put_up(slots):
        known = lambda v: {"$ref": ids[v[1:]]} if isinstance(v, str) and v[:1] == "@" and v[1:] in ids else {k: known(x) for k, x in v.items()} if isinstance(v, dict) else v
        r = w.call("bulk_build", undoable=False, spec={"slots": [{**s, **({"parent": ids[s["parent"][1:]]} if s.get("parent", "")[1:] in ids else {}), "components": [{**c, "members": known(c["members"])} for c in s["components"]]} for s in slots]})
        ids.update(r["ids"])
        if r.get("memberErrors"):
            raise RuntimeError(f"{r['memberErrors']}"[:600])
    try:
        for slots in (first, *more):
            put_up(slots)
        drives = [(f"d{b}", f"drive{b}", f"bar{b}_rt", "AnchorMax") for b in range(bars)]
        shown = [] if room else [("lit", "loop_on"), *((k + "_is", k + "_off") for k in STATES), *((k + "_is", k) for k in ("eye", "moving", "still"))]  # what comes and goes
        # the wires go from field to field, and those have names of their own, which have to be asked for
        want = list(dict.fromkeys([c for _, _, c, _ in [*wires, *drives]]))
        batch = lambda ops: [x["result"] for x in checked(w.call("run_batch", ops=ops))]
        got = batch([{"tool": "get_component", "args": {"id": ids[c], "includeMemberIds": True}} for c in want])
        field = {c: m["members"] for c, m in zip(want, got)}
        proxy = lambda s: next((c["id"] for c in s["components"] if "Proxy" in c["type"]), None)
        for _ in range(40):  # Resonite adds the proxies of the drives a moment later
            homes = batch([{"tool": "get_slot", "args": {"id": ids[s], "depth": 0}} for s in [*(d[1] for d in drives), *(s for s, _ in shown)]])
            if all(map(proxy, homes)):
                break
            time.sleep(.05)
        active = [w.call("reflect_get", target=ids[x], path="ActiveSelf_Field")["value"]["$ref"] for _, x in shown]
        put = lambda c, **m: {"tool": "update_component", "args": {"id": c, "members": m}}
        batch([*(put(ids[a], **{m: {"$ref": field[b][n]["id"]}}) for a, m, b, n in wires), *(put(proxy(h), Drive={"$ref": field[c][m]["id"]}) for h, (_, _, c, m) in zip(homes, drives)), *(put(proxy(h), Drive={"$ref": a}) for h, a in zip(homes[bars:], active)),
               {"tool": "edit_list", "args": {"id": ids["board_r"], "member": "Materials", "values": [{"$ref": ids["board_m"]}], "undoable": False}},
               *([] if room else [{"tool": "edit_list", "args": {"id": ids["eye_c"], "member": "SelectiveRender", "values": [{"$ref": ids["moving"]}], "undoable": False}}])])
        batch([{"tool": "reflect_set", "args": {"target": ids["wave_w"], "path": f"Mesh.{path}", "value": v}} for path, v in (  # a thing within a component
            ("Source.Target", {"$ref": ids["player"]}), ("Width.Value", 3.), ("Points.Value", 400), ("HistoryLength.Value", .02), ("Color.Value", {"baseColor": {"r": .35, "g": .85, "b": 1, "a": 1}, "profile": "sRGB"}))])
    except Exception:
        if "top" in ids:
            w.call("destroy", id=ids["top"], undoable=False)
        raise
    return ids


def pieces(slots, most=1500):
    """bulk_build tells the ids of two thousand things at most, so a large plan goes in parts. What comes later may refer to what came before, not the other way round."""
    out, n = [[]], 0
    for s in slots:
        size = 1 + len(s["components"])
        if n + size > most and s["id"].startswith(("group", "bar")):  # the bars: they need only what stands already
            out.append([])
            n = 0
        out[-1].append(s)
        n += size
    return out


def checked(r):
    bad = [x for x in r["results"] if "error" in x or "error" in (x.get("result") or {})]
    if bad:
        raise RuntimeError(f"{bad[0]}"[:400])
    return r["results"]
