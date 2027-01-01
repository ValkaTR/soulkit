"""The relief of her panels: buttons stand out, windows with text lie a little deeper, and the corners are round.

Three grey pictures in signs/ do it, cut in nine parts, so that the corners keep their size however large a button is. The colour of a part is multiplied with its picture, so whoever paints a button need not know.
The board behind a panel is a mesh of its own size with round edges, written here in Resonite's format (MeshX).
Without them everything works as well and only looks flat. `python relief.py` draws the pictures anew."""
import math, pathlib, struct, tempfile, zlib

import numpy as np

from trouble import trouble

SIGNS = pathlib.Path(__file__).with_name("signs")
SIDE, EDGE = 256, 96                       # pixels: of a picture, and of its corners
RAISED, SUNK, PLAIN, PANEL = "raised", "sunk", "plain", "panel"
LOOKS = {RAISED: ("raised", 28), SUNK: ("sunk", 28), PLAIN: ("plain", 28), PANEL: ("plain", 44)}  # (the picture, how large its corners are in units of the canvas)
ROUND = 70 / EDGE                          # the part of a corner that is round
UIX = "FrooxEngine.UIX."


def draw(kind):
    """Grey and alpha, 0 to 1. The light comes from above."""
    y, x = np.mgrid[0:SIDE, 0:SIDE] + .5
    r = ROUND * EDGE
    dx, dy = np.abs(x - SIDE / 2) - (SIDE / 2 - r - 1), np.abs(y - SIDE / 2) - (SIDE / 2 - r - 1)
    out = np.hypot(np.maximum(dx, 0), np.maximum(dy, 0))
    deep = r - np.where((dx > 0) | (dy > 0), out, np.maximum(dx, dy))  # how far inside the edge
    alpha = np.clip(deep + .5, 0, 1)
    up = np.where((dx > 0) & (dy > 0), dy / np.maximum(out, 1e-6), np.where(dy > dx, 1., 0.)) * np.where(y < SIDE / 2, 1, -1)  # 1: this edge looks up, -1: down
    if kind == "raised":
        slope = np.clip(1 - deep / 26, 0, 1) ** .7
        grey = .86 - .12 * y / SIDE
        grey = grey + slope * np.where(up > 0, (1 - grey) * up, .50 * up) - .08 * slope * (1 - np.abs(up))
        grey = np.where(deep < 3, grey * (.72 + .28 * np.clip(deep / 3, 0, 1)), grey)
    elif kind == "sunk":
        shadow = np.clip(1 - deep / 60, 0, 1) ** 1.6
        grey = 1 - shadow * (.36 + .36 * up)
        grey = np.where(deep < 4, np.where(up > -.3, .45, .80), grey)
    else:
        grey = np.ones_like(deep)
    return np.clip(grey, 0, 1), alpha


def save(kind, file):
    grey, alpha = ((a * 255).round().astype(np.uint8) for a in draw(kind))
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = np.hstack([np.zeros((SIDE, 1), np.uint8), np.dstack([grey, alpha]).reshape(SIDE, -1)]).tobytes()
    file.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", SIDE, SIDE, 8, 4, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


def slab(wide, high, deep, corner, edge, steps=10, rise=5):
    """(points, normals, triangles) of a board with round corners and round edges, its middle in 0."""
    a = np.concatenate([np.linspace(k * 90, k * 90 + 90, steps) for k in range(4)]) * math.pi / 180
    way = np.stack([np.cos(a), np.sin(a)], 1)  # where the outline looks, all around
    centre = np.repeat([(1, 1), (-1, 1), (-1, -1), (1, -1)], steps, 0) * (wide / 2 - corner, high / 2 - corner)
    points, normals = [], []
    for side in (-1, 1):
        for t in np.linspace(0, math.pi / 2, rise)[::side * -1]:  # over the front edge, down the side, over the back edge
            points.append(np.column_stack([centre + way * (corner - edge + edge * math.sin(t)), np.full(len(a), side * (deep / 2 - edge + edge * math.cos(t)))]))
            normals.append(np.column_stack([way * math.sin(t), np.full(len(a), side * math.cos(t))]))
    n, rings = len(a), len(points)
    points, normals, faces = np.concatenate(points), np.concatenate(normals), []
    for r in range(rings - 1):
        for i in range(n):
            j, p = (i + 1) % n, r * n
            faces += [(p + i, p + j, p + n + i), (p + j, p + n + j, p + n + i)]
    for p in (0, (rings - 1) * n):
        faces += [(p, p + i, p + i + 1) for i in range(1, n - 1)]
    faces = np.array(faces)
    a, b, c = (points[faces[:, k]] for k in range(3))
    wrong = (np.cross(b - a, c - a) * normals[faces].sum(1)).sum(1) < 0
    faces[wrong] = faces[wrong][:, ::-1]
    return points, normals, faces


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

    def board(self, wide, high, deep, corner=46, edge=14):
        """The component of a mesh: (its type, its members)."""
        try:
            with tempfile.TemporaryDirectory(prefix="soulkit_board_") as d:
                f = pathlib.Path(d) / f"slab_{wide:g}_{high:g}.meshx"
                f.write_bytes(meshx(*slab(wide, high, deep, corner, edge)))
                return "StaticMesh", {"URL": self.w.call("import_file", world=None, path=str(f))["url"]}
        except Exception as e:
            trouble("панель без круглых краёв:", e, 300)
            return "BoxMesh", {"Size": {"x": wide, "y": high, "z": deep}}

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
