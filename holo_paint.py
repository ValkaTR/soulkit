"""A white picture with a plot or formulas -> the layers of a hologram. Run by hologram.py with voice/.venv, which has Pillow:  python holo_paint.py IN FOLDER [FIELDS]

White becomes nothing, grey and black become light, and what is coloured in a plot becomes the curves. Writes base.png (what is there at once), ink.png (what draws itself) and order.png: how transparent a point is there says when it appears.
FIELDS: for a plot, where the curves are: JSON [[left, top, right, bottom], ...], 0 to 1. Without it the whole picture draws itself row by row, like writing."""
import json, pathlib, sys

import numpy as np
from PIL import Image, ImageFilter

LIGHT = (255, 222, 166)  # what was black
FIRE = {"#257de0": "#ffd23f", "#f47230": "#ff5a2a", "#00b894": "#6fd6ff", "#f2a600": "#ff9f1a", "#ee7fac": "#ff7ac0", "#008a17": "#9be36a", "#e8590c": "#ff5a2a", "#d6408a": "#ff7ac0", "#6a4ce2": "#c3a2ff"}  # the colours of plot.py and formula.py -> those of her flame, and still to be told apart
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


def thicker(x, size):
    """The strongest of the neighbours: thin strokes cannot be read some steps away."""
    return np.asarray(Image.fromarray((x * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(size))).astype(np.float32) / 255


def halo(c, k):
    out = c.copy()
    for r, g in ((4, .6), (14, .45), (34, .2)):
        out += np.asarray(Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255 * g * k
    over = np.maximum(out.max(2, keepdims=True), 1)  # too bright: all of it is dimmed together, or orange would turn yellow
    return np.clip(out / over + (over - 1) * .08, 0, 1)


def layers(picture, fields=None):
    """(base, ink, order), arrays from 0 to 1"""
    c = np.asarray(picture.convert("RGB")).astype(np.float32) / 255
    there = 1 - c.min(2)  # how much is painted there, on white
    own = np.where(there[..., None] > .02, (c - (1 - there[..., None])) / np.maximum(there[..., None], .02), 0).clip(0, 1)
    bright = (own.max(2) - own.min(2) > .35) & (there > .06)
    names = list(FIRE)
    known, fire = np.stack([(lambda x: (x - x.min()) / (1 - x.min()))(rgb(n)) for n in names]), np.stack([rgb(FIRE[n]) for n in names])
    near = np.zeros(there.shape, int)
    near[bright] = ((own[bright][:, None] - known[None]) ** 2).sum(2).argmin(1)  # the lighter the edge of a line, the nearer it is to white, so only its hue counts
    curve = np.where(bright[..., None], fire[near] * np.clip(there * 1.25, 0, 1)[..., None], 0)
    grey = np.where(bright, 0, there)[..., None] * np.array(LIGHT, np.float32) / 255
    high, wide = there.shape
    x, y = np.linspace(0, 1, wide)[None].repeat(high, 0), np.linspace(0, 1, high)[:, None].repeat(wide, 1)
    if fields is None:
        order, rows, start = np.ones((high, wide)), [], None
        for n, full in enumerate([*(there > .3).any(1), False]):
            if full and start is None:
                start = n
            if not full and start is not None:
                rows.append([rows.pop()[0], n]) if rows and start - rows[-1][1] < 15 else rows.append([start, n])
                start = None
        columns = np.flatnonzero((there > .3).any(0))
        left, right = (columns[0], columns[-1] + 1) if len(columns) else (0, wide)
        for n, (a, b) in enumerate(rows):
            top, bottom = 0 if not n else (rows[n - 1][1] + a) // 2, high if n == len(rows) - 1 else (b + rows[n + 1][0]) // 2
            order[top:bottom] = (n + np.clip((np.arange(wide) - left) / max(right - left, 1), 0, 1)) / len(rows)
        return np.zeros_like(c), halo(np.clip(thicker(grey, 3) + curve, 0, 1), .7), order
    order = np.zeros((high, wide))  # the key above a plot is there from the beginning
    for l, t, r, b in fields:
        inside = (y >= t - .012) & (y <= b + .012)
        order[inside] = np.clip((x[inside] - l) / (r - l), 0, 1)
    # the grid stays dim, the letters and the frame bright and a little thicker
    dark = np.where(bright | (there < .4), 0, there)
    letters = (thicker(dark, 3) * .55 + dark * .45)[..., None] ** .7 * np.array(LIGHT, np.float32) / 255
    return halo(np.clip(np.maximum(grey ** .7 * .95, letters), 0, 1), .45), halo(thicker(curve, 5), 1.1), order


def main():
    folder = pathlib.Path(sys.argv[2])
    base, ink, order = layers(Image.open(sys.argv[1]), json.loads(sys.argv[3]) if sys.argv[3:] else None)
    for name, x in (("base", base), ("ink", ink)):
        Image.fromarray((x * 255).astype(np.uint8)).save(folder / f"{name}.png")
    m = np.full((*order.shape, 4), 255, np.uint8)
    m[..., 3] = np.round((1 - order) * 250 + 3)
    Image.fromarray(m[::2, ::2]).save(folder / "order.png")


if __name__ == "__main__":
    main()
