"""Draws the stone of the pedestal (altar.py) anew: voice/.venv/bin/python tools/altar_art.py

Everything is carved into one height map, and the three pictures in signs/ come from it: the colour of the stone, darker where it is deep; the normal map, which makes the light fall into the carving; and what can glow.
The signs are made up in the manner of the Maya. Only the numbers are real ones: a dot is one, a bar is five."""
import math, pathlib, random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

SIDE = 2048
ROWS = {"glyphs": (0, 512), "blocks": (512, 682), "fret": (682, 862), "numbers": (862, 1022)}  # of the upper half; the disc is below on the left, plain stone on the right
SIGNS = pathlib.Path(__file__).resolve().parents[1] / "signs"
random.seed(13), np.random.seed(13)  # thirteen heavens
UP, LOW = 255, 70

high, glow = Image.new("L", (SIDE, SIDE), UP), Image.new("L", (SIDE, SIDE), 0)
H, G = ImageDraw.Draw(high), ImageDraw.Draw(glow)


def line(points, wide, deep=LOW, lit=False, d=None):
    for draw, v in ((H, deep), *([(G, 255)] if lit else [])):
        draw.line(points, v, wide, "curve")
        for x, y in (points[0], points[-1]):
            draw.ellipse((x - wide / 2, y - wide / 2, x + wide / 2, y + wide / 2), v)


def rounded(x0, y0, x1, y1, r, fill, d=None):
    (d or H).rounded_rectangle((x0, y0, x1, y1), r, fill)


def dot(x, y, r, v=UP, lit=False):
    H.ellipse((x - r, y - r, x + r, y + r), v)
    if lit:
        G.ellipse((x - r, y - r, x + r, y + r), 255)


def spiral(x, y, r, turns=1.6, start=0., way=1, wide=10, put=lambda p: p, **k):
    n = 40
    line([put((x + r * (1 - i / n * .85) * math.cos(start + way * i / n * turns * 2 * math.pi), y + r * (1 - i / n * .85) * math.sin(start + way * i / n * turns * 2 * math.pi))) for i in range(n + 1)], wide, **k)


def number(n, put, size, lit=False):
    """A Maya number: bars of five below, dots of one above. put: from its own square, -1 to 1, to the picture."""
    rows, y = [5] * (n // 5) + ([n % 5] if n % 5 else []), .62
    for k in rows:
        if k == 5:
            line([put((-.62, y)), put((.62, y))], round(size * .17), UP, lit)
        else:
            for i in range(k):
                dot(*put(((i - (k - 1) / 2) * .42, y)), size * .1, UP, lit)
        y -= .42


def sign(kind, put, s):
    """One of eight signs, standing out of a sunk field. put as above; s: half its size in pixels."""
    w, L = max(3, round(s * .11)), lambda *p, k=1, **m: line([put(q) for q in p], max(3, round(s * .11 * k)), UP, **m)
    arc = lambda x, y, r, a, b, k=1: line([put((x + r * math.cos(math.radians(a + (b - a) * i / 16)), y + r * math.sin(math.radians(a + (b - a) * i / 16)))) for i in range(17)], max(3, round(s * .11 * k)), UP)
    d = lambda x, y, r, v=UP: dot(*put((x, y)), s * r, v)
    if kind == 0:  # the sun: a flower with four petals
        for a in range(4):
            x, y = math.cos(a * math.pi / 2 + math.pi / 4), math.sin(a * math.pi / 2 + math.pi / 4)
            d(x * .45, y * .45, .33), d(x * .45, y * .45, .16, LOW)
        d(0, 0, .2)
    elif kind == 1:  # a face from the side
        arc(0, 0, .68, 100, 350), L((.66, -.15), (.86, .12), (.6, .2), (.62, .42), (.35, .5)), d(.22, -.15, .17), d(.25, -.15, .07, LOW), spiral(-.28, .1, .28, 1.3, 0, 1, w, put, deep=UP), arc(.3, .32, .2, 200, 340, .7)
    elif kind == 2:  # rain and wind: a T with drops
        L((-.55, -.5), (.55, -.5), k=1.8), L((0, -.5), (0, .3), k=1.8), spiral(-.45, .25, .24, 1.2, math.pi, -1, w, put, deep=UP), spiral(.45, .25, .24, 1.2, 0, 1, w, put, deep=UP), d(0, .62, .11)
    elif kind == 3:  # a house, a pyramid of steps
        for i, half in enumerate((.72, .52, .32)):
            L((-half, .6 - .32 * i), (half, .6 - .32 * i), k=2)
        L((0, -.28), (0, -.5), k=2), d(0, -.66, .13)
    elif kind == 4:  # the snake
        L(*[(-.7 + 1.1 * i / 24, .32 * math.sin(i / 24 * 3 * math.pi)) for i in range(25)], k=1.6), d(.55, -.02, .24), d(.6, -.07, .08, LOW), L((.78, .05), (.95, -.08), k=.6), L((.78, .05), (.95, .18), k=.6)
    elif kind == 5:  # an ear of maize
        for y in range(4):
            for x in range(-1, 2):
                d(x * .2, -.5 + y * .25, .1)
        arc(-.1, .0, .62, 95, 200), arc(.1, .0, .62, -20, 85), L((0, .5), (0, .8), k=1.4)
    elif kind == 6:  # a mouse, whatever the priests say
        d(-.42, -.42, .3), d(.42, -.42, .3), d(-.42, -.42, .15, LOW), d(.42, -.42, .15, LOW), d(0, .12, .5), d(-.18, .02, .09, LOW), d(.18, .02, .09, LOW), d(0, .32, .1, LOW), L((.2, .36), (.75, .28), k=.5), L((-.2, .36), (-.75, .28), k=.5), L((.2, .42), (.72, .52), k=.5), L((-.2, .42), (-.72, .52), k=.5)
    else:  # a hand that gives
        L((-.6, .45), (.35, .45), k=2.2), [L((-.45 + .3 * i, .4), (-.45 + .3 * i, -.15), k=1.5) for i in range(3)], L((.35, .4), (.62, -.05), k=1.5), spiral(0, -.5, .24, 1.2, 0, 1, w, put, deep=UP)


def sides():
    x, (a, b) = 0, ROWS["glyphs"]  # four fields of two signs and a number
    H.rectangle((0, a, SIDE, b), 205), H.rectangle((0, a, SIDE, a + 26), UP), H.rectangle((0, b - 26, SIDE, b), UP)
    for i in range(4):
        x0, x1 = i * 512, (i + 1) * 512
        rounded(x0 + 18, a + 44, x1 - 18, b - 44, 64, UP), rounded(x0 + 38, a + 64, x1 - 38, b - 64, 48, LOW)
        s = 158
        sign((6, 0, 1, 4)[i], lambda p, x0=x0: (x0 + 306 + p[0] * s, (a + b) / 2 + p[1] * s), s)
        number((13, 8, 4, 14)[i], lambda p, x0=x0: (x0 + 112 + p[1] * 62 - 4, (a + b) / 2 - p[0] * 150), 130)
    a, b = ROWS["blocks"]  # masonry
    half = (a + b) // 2
    for y0, y1, off in ((a, half, 0), (half, b, 90)):
        at = [off - 256 + n * 256 + random.randint(-34, 34) for n in range(10)]
        H.rectangle((0, y0, SIDE, y1), 60)
        for x0, x1 in zip(at, at[1:]):
            rounded(x0 + 5, y0 + 5, x1 - 5, y1 - 5, 14, random.randint(205, 255))
    a, b = ROWS["fret"]  # the stepped fret: stairs and a hook
    H.rectangle((0, a, SIDE, b), UP)
    unit, step = SIDE // 8, (b - a - 40) / 5
    for i in range(8):
        X = lambda u: i * unit + 16 + u * (unit - 32)
        Y = lambda v: b - 20 - v * step
        line([(X(0), Y(0)), (X(.12), Y(0)), (X(.12), Y(1.2)), (X(.24), Y(1.2)), (X(.24), Y(2.4)), (X(.36), Y(2.4)), (X(.36), Y(3.6)), (X(.48), Y(3.6)), (X(.48), Y(4.9)), (X(.95), Y(4.9)), (X(.95), Y(1)), (X(.64), Y(1)), (X(.64), Y(3.1)), (X(.79), Y(3.1))], 16, LOW, True)
    a, b = ROWS["numbers"]
    H.rectangle((0, a, SIDE, b), UP)
    for i in range(16):
        x0 = i * 128  # from one to fifteen, and one again
        rounded(x0 + 8, a + 22, x0 + 120, b - 22, 20, LOW)
        number(i % 15 + 1, lambda p, x0=x0: (x0 + 64 + p[0] * 62, (a + b) / 2 + p[1] * 62 - 8), 84)


def disc(x, y, r):
    """The calendar: a face in the middle, four fields, twenty days, the numbers and the rays."""
    at = lambda f, a: (x + r * f * math.cos(a), y + r * f * math.sin(a))
    ring = lambda f, wide, v, lit=False: [d.ellipse((x - r * f, y - r * f, x + r * f, y + r * f), outline=c, width=wide) for d, c in ((H, v), *([(G, 255)] if lit else []))]
    H.ellipse((x - r, y - r, x + r, y + r), 200)
    ring(1, 16, UP), ring(.955, 11, LOW, True)
    for i in range(40):  # rays
        a = i / 40 * 2 * math.pi
        H.polygon([at(.93, a), at(.845, a - .062), at(.845, a + .062)], UP if i % 2 else 120)
    ring(.84, 10, LOW, True)
    for i in range(20):  # the days
        a0, a1, a = ((i + k) / 20 * 2 * math.pi - math.pi / 2 for k in (.05, .95, .5))
        field = [at(.815, a0 + (a1 - a0) * k / 8) for k in range(9)] + [at(.585, a1 + (a0 - a1) * k / 8) for k in range(9)]
        H.polygon(field, LOW + 20)
        s, c, n = r * .088, at(.7, a), a + math.pi / 2
        sign((0, 6, 2, 1, 3, 4, 5, 7)[i % 8], lambda p, c=c, n=n: (c[0] + s * (p[0] * math.cos(n) - p[1] * math.sin(n)), c[1] + s * (p[0] * math.sin(n) + p[1] * math.cos(n))), s)
    ring(.57, 10, LOW, True)
    for i in range(4):  # the four worlds before this one
        a = i * math.pi / 2 + math.pi / 4
        c, n, s = at(.43, a), a + math.pi / 2, r * .115
        put = lambda p, c=c, n=n: (c[0] + s * (p[0] * math.cos(n) - p[1] * math.sin(n)), c[1] + s * (p[0] * math.sin(n) + p[1] * math.cos(n)))
        H.polygon([put(q) for q in ((-1.1, -.95), (1.1, -.95), (.8, 1), (-.8, 1))], LOW), sign((4, 2, 5, 0)[i], lambda p, put=put: put((p[0] * .8, p[1] * .8)), s * .8)
        b = a + math.pi / 4
        H.polygon([at(.54, b), at(.36, b - .16), at(.36, b + .16)], UP), dot(*at(.43, b), r * .022, LOW, True)
    ring(.3, 9, LOW, True)
    dot(x, y, r * .27, UP)  # and in the middle the one to whom it belongs: round ears, whiskers, a tongue of flame
    f = lambda u, v: (x + r * .27 * u, y + r * .27 * v)
    for m in (-1, 1):
        dot(*f(.52 * m, -.5), r * .125, 150), dot(*f(.52 * m, -.5), r * .09, UP), dot(*f(.52 * m, -.5), r * .05, LOW, True)
        dot(*f(.32 * m, .02), r * .042, LOW, True), dot(*f(.32 * m, .02), r * .016, UP)
        for v in (.3, .42, .54):
            line([f(.2 * m, .36), f(.85 * m, v - .05)], 5)
    line([f(-.3, .55), f(-.1, .66), f(0, .56), f(.1, .66), f(.3, .55)], 8), dot(*f(0, .32), r * .03, LOW)


sides()
disc(512, 1536, 490)
g = np.asarray(high, float) / 255
grain = sum(ndimage.gaussian_filter(np.random.randn(SIDE, SIDE), s, mode="wrap") * s * k for s, k in ((1, .5), (4, .8), (18, 1.1)))
pits = ndimage.gaussian_filter((np.random.rand(SIDE, SIDE) > .9993).astype(float), 2.2, mode="wrap") * 14
h = ndimage.gaussian_filter(g, 2.2) + grain * .035 - np.clip(pits, 0, 1) * .16
dy, dx = np.gradient(h * 9)
n = np.dstack([-dx, dy, np.ones_like(h)])  # green looks up
n /= np.linalg.norm(n, axis=2, keepdims=True)
deep = np.clip(ndimage.gaussian_filter(h, 16) - h, -.25, .6)  # lower than what is around it: dirt and shadow
tone = np.clip(.80 - deep * 1.0 + grain * .10 - (1 - ndimage.gaussian_filter(g, 1.5)) * .22, .08, 1)
moss = np.clip(ndimage.gaussian_filter(np.random.randn(SIDE, SIDE), 60, mode="wrap") * 60 * 1.5 - .55 + deep * 1.6, 0, .55)[..., None]
stone = tone[..., None] * np.array([.80, .70, .54])
colour = stone * (1 - moss) + tone[..., None] * np.array([.36, .46, .25]) * moss
save = lambda a, name, **k: Image.fromarray((np.clip(a, 0, 1) * 255).round().astype(np.uint8)).save(SIGNS / name, **k)
save(colour ** .9, "altar.jpg", quality=88)
save(n / 2 + .5, "altar_normal.jpg", quality=92, subsampling=0)
light = np.asarray(glow.filter(ImageFilter.GaussianBlur(1.6)), float) / 255 + .35 * np.asarray(glow.filter(ImageFilter.GaussianBlur(9)), float) / 255
save(light, "altar_glow.png", optimize=True)
