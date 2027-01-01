"""The colour of everything she has hung up around her: panels, boards, players. Written for the blue of a night; any other look is reckoned from it, hue, strength and brightness, so nobody has to name fifty colours anew. What means something keeps its colour: red stops, orange sends, the camera is teal.

Each look has a texture of its own on the panels, a thin line around them and, if it is of metal, bolts in the corners. `python hues.py` draws the textures anew into signs/.
The choice is kept in paint.json of the character, for both of her selves; without it that of paint.json beside the program counts, then "colours" in character.json."""
import colorsys, json, math, os, pathlib

HERE = pathlib.Path(__file__).resolve().parent
SIGNS = HERE / "signs"
USUAL = "night"
# hue in degrees (None: as it is), strength, brightness; the line around a panel, its titles, the wave of an oscilloscope; the texture, how strongly it is seen; bolts
LOOKS = {
    "night": (None, 1, 1, "c8713c", "ffb45a", "59d9ff", "circuit", .5, False),
    "steel": (212, .13, 1.12, "8e959e", "ffa24a", "ffa24a", "brushed", .34, True),
    "ember": (6, .62, .82, "e0641e", "ffb45a", "ffb02e", "flames", .5, False),
    "moss": (128, .5, .8, "b8933f", "ffd27a", "a8e86a", "leaves", .5, False),
    "violet": (274, .8, .95, "b48cff", "ffc2f0", "e39bff", "stars", .6, False),
    "ocean": (192, .85, .85, "3fb6c8", "ffd08a", "7df0e0", "waves", .5, False),
    "honey": (34, .7, .72, "e0a030", "ffcf6a", "ffd24a", "honeycomb", .5, False),
    "rose": (334, .62, .95, "ff9ac0", "ffd0dc", "ff9ac8", "stars", .5, False)}
TEXTURES = "circuit", "brushed", "flames", "leaves", "stars", "waves", "honeycomb"
KEEPS = {"2e6fd6", "4aa8ff", "2f7f86"}  # a signal: she listens, there is something to read
TITLES = {"ffb45a", "ffd9a0"}
TILE, SIDE = 300., 512  # how large a texture is before it repeats, in units of the canvas; its pixels
INSET = 12  # units from the edge of a panel to where its texture begins, inside the line
now, pattern = USUAL, None  # the look of this program, and another texture than its own


class Colour(dict):
    """A colour for Resonite that remembers what it was made from."""


def shade(h):
    """What becomes of a colour of the night in the present look."""
    hue, strong, bright, _, title, *_ = LOOKS[now]
    if h in TITLES:
        return title if h == "ffb45a" else h
    if hue is None or h in KEEPS:
        return h
    a, l, s = colorsys.rgb_to_hls(*(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)))
    if not 195 <= a * 360 <= 255 or s < .05:
        return h
    dark = bright if l < .6 else 1  # letters stay as bright as they are
    return "".join(f"{round(255 * x):02x}" for x in colorsys.hls_to_rgb(hue / 360, min(1, l * dark), min(1, s * strong)))


def made(h, a=1., g=1.):
    if h[:4] == "@bar":  # of a spectrum, from the low tones to the high
        t, ends = float(h[5:]), [[int(x[i:i + 2], 16) for i in (0, 2, 4)] for x in ("ffa840", "48c4ff" if now == USUAL else LOOKS[now][5])]
        s = "".join(f"{round(p + (q - p) * t):02x}" for p, q in zip(*ends)) if now != "steel" else "".join(f"{round(p + (q - p) * t):02x}" for p, q in zip((255, 122, 26), (214, 220, 228)))
    else:
        s = h if len(h) == 6 else {"@line": LOOKS[now][3], "@wave": LOOKS[now][5], "@texture": shade("4a5cc0")}[h]
    c = Colour(baseColor={**{k: int((shade(s) if s == h else s)[i:i + 2], 16) / 255 * g for k, i in zip("rgb", (0, 2, 4))}, "a": a * LOOKS[now][7] if h == "@texture" else a}, profile="sRGB")
    c.of = h, a, g
    return c


def texture():
    return pattern or LOOKS[now][6]


def frame():
    return "bolts" if LOOKS[now][8] else "line"


# --- what hangs in the world, to paint it anew

WAVES = {}  # the topmost part -> the mesh of a wave, which is no component of its own
HANGS = {}  # the id of the topmost part -> ([(component, member, what its colour is made from)], {"texture" or "frame": the component with the picture})


def remember(slots, ids):
    """slots: the plan of a build; ids: what came of it."""
    HANGS[ids[slots[0]["id"]]] = ([(ids[c["id"]], m, v.of) for s in slots for c in s["components"] for m, v in c["members"].items() if isinstance(v, Colour) and c["id"] in ids], {k: ids["hue_" + k] for k in ("texture", "frame") if "hue_" + k in ids})


def paint(w):
    """Everything that still hangs there, at once."""
    urls = {k: w.call("import_file", world=None, path=str(SIGNS / f"{n}.png"))["url"] for k, n in (("texture", texture()), ("frame", frame()))}
    for top, (colours, pictures) in list(HANGS.items()):
        ops = [{"tool": "update_component", "args": {"id": c, "members": {m: made(*of)}}} for c, m, of in colours] + [{"tool": "update_component", "args": {"id": c, "members": {"URL": urls[k]}}} for k, c in pictures.items()]
        try:
            w.call("get_slot", id=top, depth=0)
            for i in range(0, len(ops), 200):
                w.call("run_batch", ops=ops[i:i + 200])
            if top in WAVES:
                w.call("reflect_set", target=WAVES[top], path="Mesh.Color.Value", value=made("@wave"))
        except Exception:  # somebody has closed it
            HANGS.pop(top, None), WAVES.pop(top, None)


def detail(slots, panels, faint=1.):
    """Into the plan of a build: the texture and the line on each of these backgrounds (the slots that hold them), under everything else on it."""
    uix = "FrooxEngine.UIX."
    part = lambda i, kind, **m: {"id": i, "type": kind, "members": m}
    here = [s for s in slots if s["id"] in panels]
    if not here:
        return
    for s in here:
        i, at = s["id"], slots.index(s) + 1
        rect = lambda j, inset: part(j + "_r", uix + "RectTransform", AnchorMin={"x": 0, "y": 0}, AnchorMax={"x": 1, "y": 1}, OffsetMin={"x": inset, "y": inset}, OffsetMax={"x": -inset, "y": -inset})
        slots[at:at] = [
            {"id": i + "_tx", "name": "Texture", "parent": "@" + i, "components": [rect(i + "_tx", INSET), part(i + "_tx_i", uix + "TiledRawImage", Texture="@hue_texture", Tint=made("@texture", faint), SizeBasis="Absolute", TileSize={"x": TILE, "y": TILE}, InteractionTarget=False)]},
            {"id": i + "_ln", "name": "Line", "parent": "@" + i, "components": [rect(i + "_ln", 0), part(i + "_ln_i", uix + "Image", Sprite="@hue_sprite", NineSliceSizing="FixedSize", Tint=made("@line"), InteractionTarget=False)]}]


def sources(urls):
    """The components that go with detail(), for the topmost slot."""
    edge = 96 / 256
    return [{"id": "hue_texture", "type": "StaticTexture2D", "members": {"URL": urls["texture"]}}, {"id": "hue_frame", "type": "StaticTexture2D", "members": {"URL": urls["frame"], "WrapModeU": "Clamp", "WrapModeV": "Clamp"}},
            {"id": "hue_sprite", "type": "SpriteProvider", "members": {"Texture": "@hue_frame", "Borders": dict.fromkeys("xyzw", edge), "FixedSize": 44 / edge}}]


# --- the file

def load(home):
    """Takes up the choice of this character."""
    global now, pattern
    now, pattern = USUAL, None
    for f, key in ((pathlib.Path(home) / "paint.json", "look"), (HERE / "paint.json", "look"), (pathlib.Path(home) / "character.json", "colours")):
        try:
            d = json.loads(f.read_text())
            if d.get(key) in LOOKS:
                now, pattern = d[key], d.get("texture") if d.get("texture") in TEXTURES else None
                return
        except FileNotFoundError:
            pass
        except (OSError, ValueError, AttributeError, TypeError) as e:
            print("paint.json:", repr(e)[:200], flush=True)


def save(home, look, other=None):
    global now, pattern
    f = pathlib.Path(home) / "paint.json"
    tmp = f.with_suffix(".tmp")
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as t:
        t.write(json.dumps({"look": look, **({"texture": other} if other else {})}) + "\n")
    os.replace(tmp, f)
    now, pattern = look, other


# --- the pictures

def draw(kind):
    """How much is to be seen at each point, 0 to 1; the edges fit each other, so that it can be laid side by side."""
    import numpy as np
    n = SIDE
    y, x = np.mgrid[0:n, 0:n] + .5
    r = np.random.default_rng(7)
    near = lambda d: (d + n / 2) % n - n / 2  # the shorter way, also over the edge
    out = np.zeros((n, n))
    put = lambda v: np.maximum(out, np.clip(v, 0, 1), out=out)

    def line(a, b, wide):
        ax, ay, bx, by = *a, *b
        px, py = near(x - (ax + bx) / 2) + (ax + bx) / 2 - ax, near(y - (ay + by) / 2) + (ay + by) / 2 - ay
        dx, dy = bx - ax, by - ay
        t = np.clip((px * dx + py * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
        put(wide / 2 + .5 - np.hypot(px - t * dx, py - t * dy))
    dot = lambda a, rad, hole=0: put(np.minimum(rad + .5 - (d := np.hypot(near(x - a[0]), near(y - a[1]))), d - hole + .5 if hole else 1))
    if kind == "circuit":  # traces on a grid, straight or at 45 degrees, ending in a hole
        g, taken = 32, set()
        for _ in range(60):
            p = tuple(r.integers(0, n // g, 2))
            way, d = [p], int(r.integers(0, 4)) * 2
            for _ in range(int(r.integers(3, 8))):
                d = (d + int(r.choice((0, 0, 0, 1, -1)))) % 8
                q = (way[-1][0] + round(math.cos(d * math.pi / 4)), way[-1][1] + round(math.sin(d * math.pi / 4)))
                if (q[0] % (n // g), q[1] % (n // g)) in taken or (q[0] % (n // g), q[1] % (n // g)) in {(a % (n // g), b % (n // g)) for a, b in way}:
                    break
                way.append(q)
            if len(way) < 3 or (p[0], p[1]) in taken:
                continue
            taken |= {(a % (n // g), b % (n // g)) for a, b in way}
            pts = [(a * g + g / 2, b * g + g / 2) for a, b in way]
            for a, b in zip(pts, pts[1:]):
                line(a, b, 3)
            for e, f in ((pts[0], pts[1]), (pts[-1], pts[-2])):
                e = (e[0] % n, e[1] % n)
                out[np.hypot(near(x - e[0]), near(y - e[1])) < 8] = 0
                dot(e, 8, 4)
    elif kind == "brushed":  # fine strokes along the metal, and a few deeper scratches
        f = np.fft.fft2(r.normal(size=(n, n)))
        fx, fy = np.abs(np.fft.fftfreq(n))[None, :], np.abs(np.fft.fftfreq(n))[:, None]
        v = np.fft.ifft2(f * np.exp(-(fx * 130) ** 2) * np.exp(-(fy * 1.6) ** 2)).real
        out = np.clip(.42 + .2 * v / v.std(), 0, 1)
        for _ in range(9):
            a = r.uniform(0, n, 2)
            line(a, (a[0] + r.uniform(60, 200), a[1] + r.uniform(-7, 7)), 1.2)
    elif kind == "flames":  # tongues of fire, row above row
        for row in range(4):
            for k in range(4):
                cx, base, high = (k + .5 * (row % 2)) * n / 4 + r.uniform(-8, 8), (row + 1) * n / 4, r.uniform(88, 122)
                u = near(y - (base - high / 2)) / high + .5  # 0 at the tip, 1 below
                inside = (u > 0) & (u < 1)
                u = np.clip(u, 1e-6, 1)
                lean = cx + 13 * np.sin(u * 5.2 + row) * (1 - u)
                for size, stroke in ((1, 3), (.5, 2.4)):
                    v = (u - (1 - size)) / size
                    half = 30 * size * np.sin(np.pi * np.clip(v, 0, 1) ** 1.5) ** .9
                    put(np.where(inside & (v > 0), stroke / 2 + .5 - np.abs(np.abs(near(x - lean)) - half), 0) * (half > 1))
    elif kind == "leaves":  # with their veins, blown about
        for gx in range(4):
            for gy in range(4):
                cx, cy, a, l = (gx + .5) * n / 4 + r.uniform(-18, 18), (gy + .5) * n / 4 + r.uniform(-18, 18), r.uniform(0, 2 * np.pi), r.uniform(40, 54)
                px, py = near(x - cx), near(y - cy)
                u, v = (px * np.cos(a) + py * np.sin(a)) / l, (py * np.cos(a) - px * np.sin(a)) / l
                half = np.where(abs(u) < 1, .42 * (1 - u * u) * (1 - .35 * u), 0)
                put((1.5 - abs(abs(v) - half) * l) * (abs(u) < 1))
                put((1.4 - abs(v) * l) * (u > -1.35) * (u < .9))
                for s in np.arange(-.6, .7, .26):
                    put((1.1 - abs(u - s - abs(v) * .75) * l * .8) * (abs(v) < half) * .8)
    elif kind == "stars":
        for _ in range(46):
            a, big = r.uniform(0, n, 2), r.random() < .3
            px, py = abs(near(x - a[0])), abs(near(y - a[1]))
            size = r.uniform(13, 22) if big else r.uniform(2, 3.6)
            put((size ** .5 - px ** .5 - py ** .5) * 1.2 if big else size - np.hypot(px, py))
    elif kind == "waves":  # as they are drawn in Japan: arcs in arcs
        g = n / 4
        nearest = np.full((n, n), 1e9)  # each row covers the lower part of the one above it, also over the edge
        for row in range(8):
            for k in range(4):
                up = near(y - (row + 1) * g / 2)
                d = np.hypot(near(x - (k + .5 * (row % 2)) * g), up)
                inside = (d < g / 2) & (up < nearest)
                nearest[inside] = up[inside]
                out[inside] = np.max([np.clip(2 - abs(d - g / 2 * q), 0, 1) for q in (.96, .7, .44, .18)], 0)[inside]
    elif kind == "honeycomb":
        w, h = n / 8, n / 4  # the tile holds eight cells across and four double rows; drawn a little squeezed, so that it closes
        d = np.full((2, n, n), 1e9)
        for a in range(-1, 9):
            for b in range(-1, 9):
                px, py = abs(x - (a + .5 * (b % 2)) * w), abs(y - b * h / 2)
                e = np.maximum(px, px / 2 + py * w / h * 1.5 / .866 * .866)
                d = np.sort(np.concatenate([d, e[None]]), 0)[:2]
        put(2.2 - (d[1] - d[0]))
    return np.clip(out, 0, 1)


def edge(bolts):
    """A thin line along the edge of a panel with cut corners, for a sprite in nine parts like those of relief.py; bolts: one with a six-cornered hole in each corner."""
    import numpy as np
    import relief
    n = relief.SIDE
    y, x = np.mgrid[0:n, 0:n] + .5
    r = relief.ROUND * relief.EDGE
    dx, dy = np.abs(x - n / 2) - (n / 2 - r - 1), np.abs(y - n / 2) - (n / 2 - r - 1)
    deep = r - np.stack([dx * math.cos(a) + dy * math.sin(a) for a in relief.TURNS]).max(0)
    grey, seen = np.ones((n, n)), np.clip(2.6 - abs(deep - 14), 0, 1)
    if bolts:
        px, py = np.abs(x - n / 2) - (n / 2 - 35), np.abs(y - n / 2) - (n / 2 - 35)
        d, six = np.hypot(px, py), np.maximum(abs(px), abs(px) / 2 + abs(py) * .866)
        head = np.clip(17 - d, 0, 1)
        lit = .78 - .22 * (y - np.where(y < n / 2, 35, n - 35)) / 16  # light from above
        tone = np.where(six < 7.5, .18, np.where(d > 13.5, lit * .7, lit))
        ring = np.clip(20 - d, 0, 1) * .55  # the shadow around it
        grey = np.where(head > 0, tone, np.where(ring > 0, 0, grey))
        seen = np.maximum(np.where(d < 21, 0, seen), np.maximum(head, ring * (head == 0)))
    return grey, seen


def file(grey, seen, to):
    """A grey picture with transparency."""
    import struct, zlib
    import numpy as np
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    a = np.dstack([(np.clip(v, 0, 1) * 255).round().astype(np.uint8) for v in (grey, seen)])
    rows = np.hstack([np.zeros((len(a), 1), np.uint8), a.reshape(len(a), -1)]).tobytes()
    to.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", a.shape[1], a.shape[0], 8, 4, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


if __name__ == "__main__":
    import numpy as np
    for t in TEXTURES:
        file(np.ones((SIDE, SIDE)), draw(t), SIGNS / f"{t}.png")
    for name, b in (("line", False), ("bolts", True)):
        file(*edge(b), SIGNS / f"{name}.png")
