"""Her plots and boards as holograms: glass that unfolds out of the sparks of her paw, formulas that write themselves, curves that draw themselves with a glowing point at the end and the numbers running below. In the colours of her flame. The ↻ beside the ✕ plays it all again.

The white picture is made first, as always, and stays with her records; holo_paint.py takes it apart into light. When that does not work, the white picture hangs there as before.
Whoever sits at the console chooses with /голо or /holo: holograms or white paper. Kept in holo.json of the character, for both of her selves."""
import bisect, json, math, os, pathlib, random, re, subprocess, tempfile, threading, time

from trouble import trouble

SWITCH = "/голо", "/holo"  # typed in the console
HERE = pathlib.Path(__file__).resolve().parent
FOOT, EDGE = .147, .02  # metres: the strip with the numbers below a plot; the glass around a picture
FRAMES, MOST, EMBERS = 30, 4, 16  # a second; curves that get a point and a number; sparks
LATER = "label", "shut", "cross", "again", "round"  # what hangs around the glass comes when it is open
PAUSE = .3  # seconds between two looks at the ↻
FIRE = {"#257de0": "ffd23f", "#f47230": "ff5a2a", "#00b894": "6fd6ff", "#f2a600": "ff9f1a", "#ee7fac": "ff7ac0", "#008a17": "9be36a", "#6a4ce2": "c3a2ff", "#7a7a7a": "ffdea6", "#191919": "ffdea6"}  # as holo_paint.py has them
OPEN, WRITE, DRAW = (.7, .6), (1.3, 2.5), (1.9, 3.6)  # from which second, and for how long
FIELD = re.compile(r"^set (tmargin|bmargin) at screen ([\d.]+)|^set (xrange|yrange) \[([^:\]]+):([^\]]+)\]|^set (logscale) (x|y)|^unset (logscale) y|^(?:plot|    ) ?'[^']*' index (\d+) using 1:2 with (\w+).*? lc rgb '(#\w{6})'", re.M)
HIGH = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")
TAG = re.compile(r"</?(?:sub|sup)>")


def col(h, a=1, k=1):
    return {"baseColor": {**{c: int(h[i:i + 2], 16) / 255 * k for c, i in zip("rgb", (0, 2, 4))}, "a": a}, "profile": "sRGB"}


def vec(*a):
    return dict(zip("xyzw", a))


def soft(t):
    """From 0 to 1, slower and slower."""
    return 1 - (1 - min(max(t, 0), 1)) ** 3


def simple(name):
    """u_{1}(t) -> u with a small 1, for the numbers below; only what stands before a comma, and not too long."""
    name = re.sub(r"\s*\([^()]{1,3}\)$", "", name.replace("<", " ").replace(">", " ").split(", ")[0].strip())
    if len(re.sub(r"[_^{}]", "", name)) > 18:
        return re.sub(r"[_^{}]", "", name)[:17].rstrip() + "…"
    name = re.sub(r"([_^])(?:\{([^{}]*)\}|(\w))", lambda m: (lambda t: f"<{t}>{m[2] or m[3] or ''}</{t}>")("sub" if m[1] == "_" else "sup"), name)
    return re.sub(r"[_^{}]", "", name)


def parted(label):
    """"t, мс" -> ("t", "мс")"""
    name, comma, unit = label.rpartition(", ")
    return (simple(name), unit.strip()) if comma else (simple(label), "")


def short(v):
    """Three digits, whatever its size: 5620, 2.21·10⁷"""
    if v and not 1e-3 <= abs(v) < 999500:
        n, power = f"{v:.2e}".split("e")
        return f"{n}·10{str(int(power)).translate(HIGH)}".replace("-", "−")
    return f"{float(f'{v:.3g}'):.7f}".rstrip("0").rstrip(".").replace("-", "−")


def numeral(biggest):
    """How to write numbers of this size, always with as many digits."""
    if not biggest or not 1e-3 <= biggest < 1e6:
        return short
    n = max(0, 2 - math.floor(math.log10(biggest)))
    return lambda v: f"{round(v, n) + 0:.{n}f}".replace("-", "−")


class Curve:
    def __init__(self, name, xs, ys, field, colour, unit):
        self.name, self.xs, self.ys, self.field, self.colour, self.unit = name, xs, ys, field, colour, unit
        self.write = numeral(max((abs(y) for y in ys if math.isfinite(y)), default=0))

    def at(self, x):
        """Its value there, or None where it has none."""
        i = bisect.bisect_left(self.xs, x)
        if x < self.xs[0] or i == len(self.xs):
            return self.ys[-1] if i and math.isclose(x, self.xs[-1], rel_tol=1e-6) and math.isfinite(self.ys[-1]) else None
        a, b = self.xs[max(i - 1, 0)], self.xs[i]
        y = self.ys[i] if a == b else self.ys[i - 1] + (self.ys[i] - self.ys[i - 1]) * (x - a) / (b - a)
        return y if math.isfinite(y) else None

    def high(self, y):
        """Where that is in the picture: 0 at the top, 1 at the bottom. None outside of the field."""
        top, bottom, a, b, log = (self.field[k] for k in ("top", "bottom", "low", "high", "log"))
        if log:
            if y <= 0:
                return None
            y, a, b = map(math.log10, (y, a, b))
        k = (y - a) / (b - a)
        return bottom - k * (bottom - top) if -.001 <= k <= 1.001 else None

    def said(self, x):
        y = self.at(x)
        return f"{self.name} = {'—' if y is None else self.write(y)} {self.unit}".strip()


class Plot:
    """What plot.py has written about a plot: where its fields are and how its curves run."""
    LEFT, RIGHT = .105, .965

    def __init__(self, script, data):
        blocks = []
        for b in data.strip().split("\n\n\n"):
            head, *rows = b.strip().split("\n")
            m = re.match(r"# (.*): (.*?) \| (.*)", head)
            points = [tuple(map(float, r.split())) for r in rows]
            blocks.append((m[1], m[2], m[3], [p[0] for p in points], [p[1] for p in points]))
        self.fields, self.curves, now, self.span, self.log = [], [], {"log": False}, None, False
        for m in FIELD.finditer(script):
            if m[1]:
                now["top" if m[1] == "tmargin" else "bottom"] = 1 - float(m[2])
                if m[1] == "bmargin":
                    self.fields.append([self.LEFT, now["top"], self.RIGHT, now["bottom"]])
            elif m[3] == "xrange":
                self.span = float(m[4]), float(m[5])
            elif m[3]:
                now["low"], now["high"] = float(m[4]), float(m[5])
            elif m[6] and m[7] == "x":
                self.log = True
            elif m[6] or m[8]:
                now["log"] = bool(m[6])
            else:
                name, x, y, xs, ys = blocks[int(m[9])]
                self.x = parted(x)
                rising = len(xs) > 1 and all(map(math.isfinite, xs)) and all(a < b for a, b in zip(xs, xs[1:]))
                if m[10] == "lines" and rising and len(self.curves) < MOST:
                    self.curves.append(Curve(simple(name) or parted(y)[0], xs, ys, dict(now), FIRE.get(m[11], "ffd23f"), parted(y)[1]))
        self.write = short if self.log else numeral(max(map(abs, self.span)))

    def there(self, k):
        """The x at this part of the field, from 0 to 1."""
        a, b = self.span
        return a * (b / a) ** k if self.log else a + (b - a) * k

    def said(self, x):
        return f"{self.x[0]} = {self.write(x)} {self.x[1]}".strip()

    @classmethod
    def beside(cls, picture):
        """That of a picture, or None: then it is a board with formulas."""
        script, data = (picture.with_suffix(s) for s in (".gp", ".dat"))
        return cls(script.read_text(), data.read_text()) if script.exists() and data.exists() else None


class Hologram:
    def __init__(self, file, paws=lambda: ()):
        """file: where the choice is kept. paws(): the slots of her hands, if she has any."""
        self.file, self.paws = pathlib.Path(file), paws

    def on(self):
        try:
            return json.loads(self.file.read_text())["on"] is not False
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError) as e:
            print("holo.json:", repr(e)[:200], flush=True)
        return True

    def typed(self, rest):
        """What stands behind the command. Without a word it changes over. Returns what to say to the console."""
        word = rest.casefold().strip()
        if word and word not in ("да", "вкл", "on", "нет", "выкл", "off"):
            return "не поняла. /голо переключает, а можно и прямо: /голо вкл или /голо выкл"
        on = word in ("да", "вкл", "on") if word else not self.on()
        tmp = self.file.with_suffix(".tmp")
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            f.write(json.dumps({"on": on}) + "\n")
        os.replace(tmp, self.file)
        return "графики и доски теперь " + ("голограммы" if on else "на белой бумаге") + ". Те, что уже висят, не меняются"

    # --- from the picture to light

    def paint(self, w, picture):
        """{"base", "ink", "order", "paper": their addresses in Resonite, "plot"}, or None for white paper."""
        if not self.on():
            return None
        try:
            picture = pathlib.Path(picture)
            plot = Plot.beside(picture)
            with tempfile.TemporaryDirectory(prefix="soulkit_holo_") as d:
                subprocess.run([str(HERE / "voice/.venv/bin/python"), str(HERE / "holo_paint.py"), str(picture), d, *([json.dumps(plot.fields)] if plot else [])], check=True, capture_output=True, timeout=60)
                url = lambda f: w.call("import_file", world=None, path=str(f))["url"]
                return {**{n: url(pathlib.Path(d) / f"{n}.png") for n in ("base", "ink", "order")}, "paper": url(picture), "plot": plot}
        except Exception as e:  # she shows it on paper
            trouble("голограмма не вышла:", getattr(e, "stderr", None) or e, 300)
            return None

    @staticmethod
    def foot(film):
        """How much higher than the picture the glass is."""
        return FOOT if film["plot"] and film["plot"].curves else 0

    def parts(self, film, w, h):
        """(components for the top, slots, [(renderer, material)]) of a panel for a picture of this size. It is folded and empty until play()."""
        plot, foot, slots, paint = film["plot"], self.foot(film), [], []
        W, H, up = w + 2 * EDGE, h + foot, foot / 2
        part = lambda id, kind, **m: {"id": id, "type": kind, "members": m}
        slot = lambda id, name, at, *c, parent="fold", **more: slots.append({"id": id, "name": name, "parent": "@" + parent, "position": vec(*at), "components": list(c), **more})

        def quad(id, name, size, mat, x=0, y=0, z=0):
            slot(id, name, (x, y, z), part(id + "_q", "QuadMesh", Size=vec(*size)), part(id + "_r", "MeshRenderer", Mesh=f"@{id}_q"))
            paint.append((id + "_r", mat))
        light = lambda id, h, n, **m: part(id, "UnlitMaterial", TintColor=h, BlendMode="Additive", Sidedness="Double", RenderQueue=3100 + n, **m)
        picture = lambda id, url, **m: part(id, "StaticTexture2D", URL=url, WrapModeU="Clamp", WrapModeV="Clamp", **m)
        top = [part("glass_m", "UnlitMaterial", TintColor=col("0b0502", .94), BlendMode="Alpha", Sidedness="Double", RenderQueue=2900),  # before all that shines, or it would hide it
               part("line_m", "UnlitMaterial", TintColor=col("ff7a1a"), Sidedness="Double"), part("dim_m", "UnlitMaterial", TintColor=col("7a3108"), Sidedness="Double"),
               picture("ink_t", film["ink"]), picture("order_t", film["order"], Uncompressed=True, MipMaps=False), picture("paper_t", film["paper"]), part("export", "TextureExportable", Texture="@paper_t"),
               light("ink_m", col("ffffff"), 1, Texture="@ink_t", MaskTexture="@order_t", MaskMode="AlphaClip", AlphaCutoff=1.002)]
        slot("fold", "Unfolds", (0, 0, 0), parent="top", scale=vec(1, .004, 1))
        quad("glass", "Glass", (W, H), "glass_m", z=.004)
        long, thick = min(.095, W / 4, H / 4), .0045
        for a in (-1, 1):
            quad(f"side{a}", "Edge", (.0015, H), "dim_m", a * W / 2)
            quad(f"rim{a}", "Edge", (W, .0015), "dim_m", 0, a * H / 2)
            for b in (-1, 1):
                quad(f"corner{a}{b}", "Corner", (long, thick), "line_m", a * (W - long) / 2, b * H / 2, -.001)
                quad(f"angle{a}{b}", "Corner", (thick, long), "line_m", a * W / 2, b * (H - long) / 2, -.001)
        slot("again", "Again", (w / 2 - .045, h / 2 + foot / 2 + .02 + EDGE - .02, -.008), part("again_s", "BoxMesh", Size=vec(.045, .045, .02)), part("again_r", "MeshRenderer", Mesh="@again_s"), part("again_c", "BoxCollider", Size=vec(.05, .05, .03)),
             part("again_b", "TouchButton", AcceptPhysicalTouch=True, AcceptRemoteTouch=True), part("again_v", "ValueField<int>"), part("again_n", "ButtonValueShift<int>", Delta=1), parent="top")
        slot("round", "Text", (w / 2 - .045, h / 2 + foot / 2 + .02 + EDGE - .02, -.0195), part("round_t", "TextRenderer", Text="↻", Size=.36, Color=col("fff0c0")), parent="top")
        top.append(part("again_m", "PBS_Metallic", AlbedoColor=col("8a4416"), EmissiveColor=col("ff7a1a", 1, .35), Smoothness=.5))
        paint.append(("again_r", "again_m"))
        quad("ink", "Light", (w, h), "ink_m", 0, up, -.004)
        if plot:
            top += [picture("base_t", film["base"]), light("base_m", col("000000"), 0, Texture="@base_t")]
            quad("base", "Grid", (w, h), "base_m", 0, up, -.002)
        if foot:
            few, xs = len(plot.curves) == 1, [plot.there(i / 40) for i in range(41)]
            long_x, long_y = max(len(TAG.sub("", plot.said(x))) for x in xs), max(len(self.numbers(plot, x)[1]) for x in xs)
            size = min(.7, w * .9 / .062 / (long_x + long_y * (1.8 if few else 1) + 3))
            big = min(size * 1.8, 1.28) if few else size
            for id, x, size, colour, side in (("far", -w / 2 + .05, size, "ffe3b8", "Left"), ("much", w / 2 - .04, big, plot.curves[0].colour, "Right")):
                slot(id, "Number", (x, -H / 2 + foot / 2 - .004, -.005), part(id + "_t", "TextRenderer", Text="", Size=size, Color=col(colour), HorizontalAlign=side, VerticalAlign="Middle"))
            for i, c in enumerate(plot.curves):
                top.append(part(f"dot{i}_m", "UnlitMaterial", TintColor=col("fff0c0")))
                slot(f"dot{i}", "Point", (0, 0, -.009), part(f"dot{i}_s", "IcoSphereMesh", Radius=.0095, Subdivisions=2), part(f"dot{i}_r", "MeshRenderer", Mesh=f"@dot{i}_s"),
                     *([part("lamp", "Light", LightType="Point", Color=col("ff9a3c"), Intensity=1.2, Range=.8)] if not i else []), active=False)
                paint.append((f"dot{i}_r", f"dot{i}_m"))
        return top, slots, paint

    @staticmethod
    def numbers(plot, x):
        """(what to write, the longest row of it without colours, for measuring)"""
        said = [(c.colour, c.said(x)) for c in plot.curves]
        rows = [said] if len(said) < 3 else [said[:2], said[2:]]
        return "\n".join("   ".join(f"<color=#{h}>{t}</color>" for h, t in r) for r in rows), max((TAG.sub("", "   ".join(t for _, t in r)) for r in rows), key=len)

    # --- the film

    def sparks(self, w, name, goal):
        """Embers that fly from her nearest paw to the panel: (ids, from where, how each flies), or None."""
        paws = [w.call("get_slot_transform", id=i)["global"]["position"] for i in self.paws()]
        if not paws:
            return None
        home = min(([p[k] for k in "xyz"] for p in paws), key=lambda p: math.dist(p, goal))
        part = lambda id, kind, **m: {"id": id, "type": kind, "members": m}
        r = w.call("bulk_build", undoable=False, spec={"slots": [
            {"id": "top", "name": name, "persistent": False, "position": vec(*home), "components": [part("ember_m", "UnlitMaterial", TintColor=col("ff8a24"), BlendMode="Additive"), part("hot_m", "UnlitMaterial", TintColor=col("fff0c0")),
                part("ember_s", "IcoSphereMesh", Radius=.014, Subdivisions=1), part("hot_s", "IcoSphereMesh", Radius=.024, Subdivisions=2)]},
            {"id": "hot", "name": "Spark", "parent": "@top", "scale": vec(.02, .02, .02), "components": [part("hot_r", "MeshRenderer", Mesh="@hot_s"), part("hot_l", "Light", LightType="Point", Color=col("ff7a1a"), Intensity=.7, Range=1.6)]},
            *({"id": f"e{i}", "name": "Ember", "parent": "@top", "active": False, "components": [part(f"e{i}_r", "MeshRenderer", Mesh="@ember_s")]} for i in range(EMBERS))]})
        ids = r["ids"]
        w.call("run_batch", ops=[self.dress(ids, a, b) for a, b in (("hot_r", "hot_m"), *((f"e{i}_r", "ember_m") for i in range(EMBERS)))])
        return ids, home, [(random.random() * .8, random.uniform(-.4, .4), random.uniform(-.3, .3), random.uniform(.6, 1.5)) for _ in range(EMBERS)]

    @staticmethod
    def dress(ids, renderer, material):
        return {"tool": "edit_list", "args": {"id": ids[renderer], "member": "Materials", "values": [{"$ref": ids[material]}], "undoable": False}}

    @staticmethod
    def frame(film, ids, size, t):
        """What the panel looks like t seconds after the beginning, as calls to Resonite."""
        plot, (w, h) = film["plot"], size
        part = lambda k: min(max((t - k[0]) / k[1], 0), 1)
        to = lambda i, **m: {"tool": "update_component", "args": {"id": ids[i], "members": m}}
        move = lambda i, **m: {"tool": "update_slot", "args": {"id": ids[i], **m}}
        k = part(DRAW if plot else WRITE)
        ops = [move("fold", scale=vec(1, max(soft(part(OPEN)), .004), 1)), to("ink_m", AlphaCutoff=1.002 - k * 1.002)]
        if plot:
            ops.append(to("base_m", TintColor=col("ffffff", 1, soft((t - OPEN[0] - .4) / .8))))
        half = OPEN[0] + OPEN[1] / 2
        if t < half + .5 or k == 1:  # not in every frame
            ops += [move(i, active=t >= half) for i in LATER]
        if "far" in ids and k:
            x = plot.there(k)
            for i, c in enumerate(plot.curves):
                y = c.at(x)
                y = None if y is None else c.high(y)
                ops.append(move(f"dot{i}", active=False) if y is None or k == 1 else move(f"dot{i}", active=True, position=vec((plot.LEFT + (plot.RIGHT - plot.LEFT) * k - .5) * w, (.5 - y) * h + FOOT / 2, -.009)))
            ops += [to("far_t", Text=plot.said(x)), to("much_t", Text=Hologram.numbers(plot, x)[0])]
        return ops

    @staticmethod
    def flight(sparks, goal, t):
        ids, home, embers = sparks
        far, ops = [g - a for g, a in zip(goal, home)], []
        for i, (late, x, y, big) in enumerate(embers):
            q = min(max((t - late) / .9, 0), 1)
            z = 1 - (1 - q) ** 2
            arc = math.sin(z * math.pi) * .25
            ops.append({"tool": "update_slot", "args": {"id": ids[f"e{i}"], "active": 0 < q < 1, "position": vec((far[0] + x) * z, (far[1] + y) * z + arc, far[2] * z), "scale": vec(*(big * (1.15 - z),) * 3)}})
        k = max(.02, min(t * 4, 1, (2 - t) * 2) * (1 + .18 * math.sin(t * 23)))
        return [*ops, {"tool": "update_slot", "args": {"id": ids["hot"], "scale": vec(k, k, k)}}]

    def play(self, w, film, ids, size, goal, name):
        threading.Thread(target=self.stay, args=(w, film, ids, size, goal, name), daemon=True).start()

    def stay(self, w, film, ids, size, goal, name):
        """The life of a panel: it plays, and again whenever somebody presses ↻, until it is closed."""
        presses = lambda: w.call("reflect_get", target=ids["again_v"], path="Value.Value")["value"]
        missed, seen = 0, None
        try:
            w.set(ids["again_n"], TargetValue=w.call("reflect_get", target=ids["again_v"], path="Value.ReferenceID")["value"])
        except Exception as e:  # it plays once
            trouble("↻ не работает:", e, 300)
        while missed < 20 and not w.lost:
            try:
                now = presses()
                if now != seen:  # the first time, too; pressed during the film: it plays once more after it
                    self.run(w, film, ids, size, goal, name)
                    seen = now
                missed = 0
            except Exception as e:
                if "No element" in str(e):
                    return
                missed += 1  # Resonite is busy
            time.sleep(PAUSE)

    def run(self, w, film, ids, size, goal, name):
        """Whatever happens on the way, in the end the whole picture is there."""
        sparks, end = None, sum(DRAW if film["plot"] else WRITE) + .1
        try:
            for _ in range(100):  # until Resonite has read the pictures
                if all(w.call("reflect_get", target=ids[i], path="IsAssetAvailable")["value"] for i in ("ink_t", "order_t", *(["base_t"] if film["plot"] else []))):
                    break
                time.sleep(.05)
            try:
                sparks = self.sparks(w, name, goal)
            except Exception as e:  # it unfolds without them
                trouble("искры не вышли:", e, 300)
            begin = time.monotonic()
            while (t := time.monotonic() - begin) < end:
                ops = self.frame(film, ids, size, t)
                if sparks and t < 2.1:
                    ops += self.flight(sparks, goal, t)
                elif sparks:
                    sparks = w.call("destroy", id=sparks[0]["top"], undoable=False) and None
                if not w.call("run_batch", ops=ops)["results"][0]["success"]:
                    return  # somebody has closed it
                time.sleep(max(0, 1 / FRAMES - (time.monotonic() - begin - t)))
        except Exception as e:
            trouble("голограмма запнулась:", e, 300)
        finally:
            for last in (lambda: sparks and w.call("destroy", id=sparks[0]["top"], undoable=False), lambda: w.call("run_batch", ops=self.frame(film, ids, size, end))):
                try:
                    last()
                except Exception:  # her world is gone, and all of this with it
                    pass
