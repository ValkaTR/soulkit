"""The relief of her panels: buttons stand out, windows with text lie a little deeper, and corners and edges are cut off in flat facets, as if with a file.

Three grey pictures in signs/ do it, cut in nine parts, so that the corners keep their size however large a button is. The colour of a part is multiplied with its picture, so whoever paints a button need not know.
The board behind a panel is a mesh of its own size, written here in Resonite's format (MeshX).
Without them everything works as well and only looks flat. `python relief.py` draws the pictures anew."""
import math, pathlib, struct, tempfile, zlib

import numpy as np

import hues
from trouble import trouble

SIGNS = pathlib.Path(__file__).with_name("signs")
SIDE, EDGE = 256, 96                       # pixels: of a picture, and of its corners
RAISED, SUNK, PLAIN, PANEL, RIM = "raised", "sunk", "plain", "panel", "rim"
LOOKS = {RAISED: ("raised", 28), SUNK: ("sunk", 28), PLAIN: ("plain", 28), PANEL: ("plain", 44), RIM: ("rim", 42)}  # (the picture, how large its corners are in units of the canvas)
WALL = 42 * 30 / EDGE                      # how wide the walls of a rim are, in units of the canvas
ROUND = 54 / EDGE                          # the part of a corner that is round
FACETS = 1                                 # how many flat facets lead over an edge
TURNS = np.linspace(0, math.pi / 2, 3)     # where the facets of the outline look in a quarter: side, one for the corner, side
UIX = "FrooxEngine.UIX."


def draw(kind):
    """Grey and alpha, 0 to 1. Flat facets, each of one tone: the light comes from above."""
    y, x = np.mgrid[0:SIDE, 0:SIDE] + .5
    r = ROUND * EDGE
    dx, dy = np.abs(x - SIDE / 2) - (SIDE / 2 - r - 1), np.abs(y - SIDE / 2) - (SIDE / 2 - r - 1)
    far = np.stack([dx * math.cos(a) + dy * math.sin(a) for a in TURNS])  # how far out, measured across each facet of the outline
    deep, which = r - far.max(0), far.argmax(0)
    alpha = np.clip(deep + .5, 0, 1)
    up = np.sin(TURNS)[which] * np.where(y < SIDE / 2, 1, -1)  # 1: this facet looks up, -1: down
    if kind == "raised":
        face, cut = .84 - .08 * y / SIDE, np.where(up > 0, .84 + .16 * up, .80 + .34 * up) - .10 * (up == 0)
        part = np.clip(deep - 19, 0, 1)  # the facet is so many pixels wide, and has a hard edge
    elif kind == "sunk":
        face, cut = np.ones_like(deep), np.where(up > 0, .74 - .30 * up, .74 - .18 * up)
        part = np.clip(deep - 15, 0, 1) * (1 - .22 * np.clip(1 - (deep - 15) / 30, 0, 1) * np.clip(up + .4, 0, 1))  # and a short shadow falls in
    elif kind == "rim":  # the walls of a deep window, and the shadow they throw; lies over the text, which goes under it
        wall = np.clip(deep - 30, 0, 1)
        shade = .8 * np.clip(1 - (deep - 30) / 52, 0, 1) ** 1.4 * np.clip(.35 + up, 0, 1)
        return np.where(up > 0, .62 - .42 * up, .62 - .38 * up) * (1 - wall), alpha * ((1 - wall) + wall * shade)
    else:
        face, cut, part = np.ones_like(deep), 1, 1
    return np.clip(face * part + cut * (1 - part), 0, 1), alpha


def save(kind, file):
    grey, alpha = ((a * 255).round().astype(np.uint8) for a in draw(kind))
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = np.hstack([np.zeros((SIDE, 1), np.uint8), np.dstack([grey, alpha]).reshape(SIDE, -1)]).tobytes()
    file.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", SIDE, SIDE, 8, 4, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


def slab(wide, high, deep, corner, edge):
    """(points, normals, triangles) of a board with its middle in 0. Corners and edges are cut in flat facets, each with points of its own, so that one can see them."""
    half = TURNS[1] / 2
    way = np.array([(math.cos(a), math.sin(a)) for k in range(4) for a in TURNS[:-1] + half + k * math.pi / 2]) / math.cos(half)
    centre = np.repeat([(1, 1), (-1, 1), (-1, -1), (1, -1)], len(TURNS) - 1, 0) * (wide / 2 - corner, high / 2 - corner)
    ring = lambda inset, z: np.column_stack([centre + way * (corner - inset), np.full(len(way), z)])
    arc = [(edge * (1 - math.sin(a)), deep / 2 - edge * (1 - math.cos(a))) for a in np.linspace(0, math.pi / 2, FACETS + 1)]
    rings = [ring(d, -z) for d, z in arc] + [ring(d, z) for d, z in arc[::-1]]
    n, points, normals, faces = len(way), [], [], []

    def flat(corners):
        corners = np.array(corners)
        a = np.cross(corners[1] - corners[0], corners[2] - corners[0])
        if (a * corners.mean(0)).sum() < 0:
            corners, a = corners[::-1], -a
        at = sum(len(p) for p in points)
        points.append(corners)
        normals.append(np.tile(a / np.linalg.norm(a), (len(corners), 1)))
        faces.extend((at, at + i, at + i + 1) for i in range(1, len(corners) - 1))
    for p, q in zip(rings, rings[1:]):
        for i in range(n):
            flat([p[i], p[(i + 1) % n], q[(i + 1) % n], q[i]])
    flat(rings[0])
    flat(rings[-1])
    return np.concatenate(points), np.concatenate(normals), np.array(faces)


def meshx(points, normals, faces):
    def number(n):
        out = b""
        while True:
            n, low = n >> 7, n & 127
            out += bytes([low | (128 if n else 0)])
            if not n:
                return out
    word = lambda s: number(len(s)) + s.encode()
    return (word("MeshX") + struct.pack("<iI", 8, 1) + number(len(points)) + number(1) + number(0) * 3 + word("sRGB") + number(0)  # version, only normals; one part, no bones, shapes or textures; not packed
            + points.astype("<f4").tobytes() + normals.astype("<f4").tobytes() + word("Triangles") + number(len(faces)) + faces.astype("<i4").tobytes())


class Kit:
    """What one build needs. Nothing here may keep her from waking up."""

    def __init__(self, w):
        self.w, self.urls = w, {}
        try:
            self.urls = {p: w.call("import_file", world=None, path=str(SIGNS / f"{p}.png"))["url"] for p in {p for p, _ in LOOKS.values()}}
        except Exception as e:
            trouble("панели без рельефа:", e, 300)

    def board(self, wide, high, deep, corner=36, edge=13):
        """The component of a mesh: (its type, its members)."""
        try:
            with tempfile.TemporaryDirectory(prefix="soulkit_board_") as d:
                f = pathlib.Path(d) / f"slab_{wide:g}_{high:g}.meshx"
                f.write_bytes(meshx(*slab(wide, high, deep, corner, edge)))
                return "StaticMesh", {"URL": self.w.call("import_file", world=None, path=str(f))["url"]}
        except Exception as e:
            trouble("панель без круглых краёв:", e, 300)
            return "BoxMesh", {"Size": {"x": wide, "y": high, "z": deep}}

    def detail(self, slots, panels, faint=1.):
        """Texture, line and bolts of the present look on these backgrounds, see hues.py."""
        try:
            urls = {k: self.w.call("import_file", world=None, path=str(SIGNS / f"{n}.png"))["url"] for k, n in (("texture", hues.texture()), ("frame", hues.frame()))}
        except Exception as e:  # without it they are only plainer
            return trouble("панели без фактуры:", e, 300)
        hues.detail(slots, panels, faint)
        slots[0]["components"] += hues.sources(urls)

    def dress(self, slots, looks, scale=1):
        """Into the plan of a build: every button stands out. looks: {the id of another Image: how it looks}; scale: how large the corners are."""
        if not self.urls:
            return
        used = set()
        for s in slots:
            kinds = [c["type"] for c in s["components"]]
            for c in s["components"]:
                if c["type"] == UIX + "Image" and (look := looks.get(c["id"]) or RAISED * (UIX + "Button" in kinds)):
                    c["members"].update(Sprite=f"@relief_{look}", NineSliceSizing="FixedSize")
                    used.add(look)
        slots[0]["components"] += [{"id": f"relief_{p}_t", "type": "StaticTexture2D", "members": {"URL": self.urls[p], "WrapModeU": "Clamp", "WrapModeV": "Clamp"}} for p in sorted({LOOKS[k][0] for k in used})]
        part = EDGE / SIDE
        slots[0]["components"] += [{"id": f"relief_{k}", "type": "SpriteProvider", "members": {"Texture": f"@relief_{LOOKS[k][0]}_t", "Borders": dict.fromkeys("xyzw", part), "FixedSize": LOOKS[k][1] * scale / part}} for k in sorted(used)]


if __name__ == "__main__":
    for p in {p for p, _ in LOOKS.values()}:
        save(p, SIGNS / f"{p}.png")
