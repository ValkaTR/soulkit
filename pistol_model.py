"""The shape of the pistol in pistol.py, out of numbers alone: a big one of the old school, as heavy as it looks. Millimetres here; z goes out of the muzzle, y is up, and 0 lies where the palm is."""
import math

import numpy as np

import relief

SIZE = 1.2 / 1000                         # metres for each of these millimetres: a little too large, for paws
MUZZLE, PORT, WELL = (0, 90, 176), (17, 92, 30), (-20, -70)  # where the bullet leaves, where the casing jumps out, where the magazine goes in (z, y)
BACK = 42                                 # so far the slide goes back
SLANT = (-20, -110)                       # the way out of the grip, (z, y)


class Shape:
    def __init__(self):
        self.points, self.normals, self.faces = [], [], []

    def face(self, corners, middle):
        c = np.array(corners, float)
        a = np.cross(c[1] - c[0], c[2] - c[0])
        if (a * (c.mean(0) - middle)).sum() < 0:
            c, a = c[::-1], -a
        if not (long := np.linalg.norm(a)):
            return
        at = sum(map(len, self.points))
        self.points.append(c)
        self.normals.append(np.tile(a / long, (len(c), 1)))
        self.faces += [(at, at + i, at + i + 1) for i in range(1, len(c) - 1)]

    def bar(self, outline, low, high, way, edge=1.5):
        """A convex outline drawn out from low to high with its edges broken. way: "x": the outline is (z, y); "z": it is (x, y)."""
        o = np.array(outline, float)
        c = o.mean(0)
        d = c - o
        small = o + d * np.minimum(.9, edge / np.maximum(np.linalg.norm(d, axis=1), .01))[:, None]
        put = (lambda p, h: (h, p[1], p[0])) if way == "x" else (lambda p, h: (p[0], p[1], h))
        rings = [[put(p, h) for p in r] for r, h in ((small, low), (o, low + edge), (o, high - edge), (small, high))]
        middle, n = np.array(put(c, (low + high) / 2)), len(o)
        for a, b in zip(rings, rings[1:]):
            for i in range(n):
                self.face([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]], middle)
        self.face(rings[0], middle)
        self.face(rings[-1], middle)
        return self

    def box(self, x0, x1, y0, y1, z0, z1, edge=.8):
        return self.bar([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, "z", edge)

    def disc(self, x, y, r, z0, z1, n=18, way="z"):
        """Round: along z around (x, y), or along x around (z=x, y)."""
        return self.bar([(x + r * math.cos(a), y + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)], z0, z1, way, .4)

    def arrays(self):
        return np.concatenate(self.points) * SIZE, np.concatenate(self.normals), np.array(self.faces)

    def bytes(self):
        return relief.meshx(*self.arrays())


def shapes():
    """{name: (Shape, the material, the part it moves with)}"""
    out = {}
    s = out["frame"] = Shape()
    s.bar([(-60, 46), (-60, 61), (150, 61), (150, 45), (40, 40)], -15, 15, "x", 2)
    s.bar([(-36, 47), (32, 47), (22, 2), (9, -64), (-47, -64), (-45, 6)], -13, 13, "x", 3)
    s.box(-7, 7, 4, 10, 26, 84, 1.5)                                   # the trigger guard
    s.bar([(78, 7), (86, 10), (90, 46), (82, 46)], -7, 7, "x", 1.5)
    s.bar([(20, 2), (30, 4), (34, 12), (22, 14)], -7, 7, "x", 1)
    s.bar([(-15, 76), (15, 76), (14, 91), (8, 107), (-8, 107), (-14, 91)], 62, 172, "z", 2.5)   # the barrel, three-sided above
    for z in range(72, 160, 11):
        s.box(-5, 5, 106, 109, z, z + 6, .6)                           # its rail
    s.bar([(160, 106), (171, 106), (169, 115)], -1.8, 1.8, "x", .4)    # the front sight
    s = out["slide"] = Shape()
    s.bar([(-16.5, 62), (16.5, 62), (16.5, 90), (9, 106), (-9, 106), (-16.5, 90)], -68, 60, "z", 2.5)
    s.bar([(-16.5, 62), (16.5, 62), (16.5, 75), (-16.5, 75)], 58, 156, "z", 2)
    for x in (-7, 4):
        s.box(x, x + 3, 105, 112, -62, -55, .5)
    s = out["hammer"] = Shape()
    s.bar([(-66, 66), (-60, 72), (-68, 92), (-80, 92), (-78, 84)], -4, 4, "x", 1)
    s = out["trigger"] = Shape()
    s.bar([(50, 47), (59, 47), (58, 30), (64, 18), (59, 16), (51, 28)], -3.5, 3.5, "x", 1)
    s = out["grips"] = Shape()
    for a, b in ((-18, -12), (12, 18)):
        s.bar([(-30, 40), (22, 40), (13, 0), (3, -58), (-42, -58), (-39, 6)], a, b, "x", 2.5)
    s = out["hollow"] = Shape()
    s.disc(0, MUZZLE[1], 7.5, 171, 173.4)
    s = out["marks"] = Shape()                                         # what is dark on the slide
    for side in (-1, 1):
        for k in range(7):
            x = sorted((side * 16, side * 17.2))
            s.box(*x, 66, 88, -62 + 7 * k, -58.5 + 7 * k, .4)
    s.box(12, 17, 80, 95, 6, 52, .6)                                   # where the casings come out
    s = out["ember"] = Shape()                                         # what glows
    for a, b in ((-18.9, -17), (17, 18.9)):
        s.disc(-10, 22, 8, a, b, way="x")
    for side in (-1, 1):
        s.box(*sorted((side * 15, side * 17.1)), 66.5, 69.5, 64, 150, .4)
    s = out["magazine"] = Shape()
    s.bar([(-45, -64), (9, -64), (-4, 20), (-34, 20)], -9, 9, "x", 1)
    s.bar([(-52, -73), (13, -73), (11, -63), (-49, -63)], -14, 14, "x", 2)
    on = {"frame": ("steel", "gun"), "slide": ("steel", "slide"), "hammer": ("dark", "gun"), "trigger": ("dark", "gun"), "grips": ("dark", "gun"), "hollow": ("dark", "gun"), "marks": ("dark", "slide"), "ember": ("ember", "gun"), "magazine": ("dark", "magazine")}
    return {k: (v, *on[k]) for k, v in out.items()}
