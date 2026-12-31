"""Measures how a photo was taken: where it is sharp, how noisy, how light, whether it leans. Only numbers, no opinion; photo.py puts them into words. Run with voice/.venv, which has Pillow and NumPy:  python photometer.py PICTURE

All of it is measured on the picture made as large as people look at it (2048 pixels), so numbers of different cameras can be compared."""
import json, sys
import numpy as np
from PIL import Image, ImageOps

LOOK = 2048
KINDS = ("PNG", "JPEG", "WEBP", "GIF", "BMP", "TGA", "TIFF")


def blurred(a, s):
    """Gaussian blur."""
    r = int(3 * s + .5); k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * s * s)); k /= k.sum()
    for axis in (0, 1):
        n, p = a.shape[axis], np.pad(a, [(r, r) if i == axis else (0, 0) for i in (0, 1)], "edge")
        a = sum(float(w) * (p[i:i + n] if axis == 0 else p[:, i:i + n]) for i, w in enumerate(k))
    return a


def noise(g):
    """Grain, in steps of 255: the median ripple of the calmest patches that are neither black nor burnt out."""
    h, w = (n // 16 * 16 for n in g.shape)
    fine = np.zeros_like(g); fine[1:-1, 1:-1] = (4 * g[1:-1, 1:-1] - 2 * (g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]) + g[:-2, :-2] + g[:-2, 2:] + g[2:, :-2] + g[2:, 2:]) / 6
    cut = lambda a: a[:h, :w].reshape(h // 16, 16, w // 16, 16).swapaxes(1, 2).reshape(-1, 256)
    light, ripple = cut(g).mean(1), cut(fine).std(1)
    r = np.sort(ripple[(light > 25) & (light < 235)])
    return float(np.median(r[:max(1, len(r) // 5)])) if len(r) >= 20 else None


def edges(g):
    """Sizes of the slopes in the picture blurred a little and a little more, and their direction."""
    one, two = (np.gradient(blurred(g, s)) for s in (1, 2))
    return np.hypot(*one), np.hypot(*two), np.degrees(np.arctan2(two[0], two[1])) % 180


def width(one, two, grain, mask=None):
    """How soft the clearest edges are, as the radius of a blur in pixels, or None where there are no edges to judge by.
    Blurring once more changes a sharp edge much and a soft one little, whatever its contrast (Zhuo and Sim, 2011)."""
    a, b = (one.ravel(), two.ravel()) if mask is None else (one[mask], two[mask])
    if len(b) < 2000:
        return None
    top = np.quantile(b, .99)
    if top < 2 + .5 * grain:
        return None
    r = a[b >= top] / b[b >= top]
    r = float(np.quantile(r, .6))
    return round(min(9.9, max(0, (4 - r * r) / max(r * r - 1, .01)) ** .5), 2)


def shaken(parts, grain):
    """The direction in which everything is smeared, in degrees (0 is sideways, 90 up and down), or None. A moved camera does that all over the picture; where only one part is soft, it is the focus."""
    votes, able = [], 0
    for one, two, angle in parts:
        ways = {a: width(one, two, grain, np.abs((angle - a + 90) % 180 - 90) < 22.5) for a in (0, 45, 90, 135)}
        pairs = [(ways[a] / max(ways[(a + 90) % 180], .5), a) for a in ways if ways[a] is not None and ways[(a + 90) % 180] is not None]
        if pairs:
            able += 1
            k, a = max(pairs)
            if k >= 1.8 and ways[a] >= 2.2:
                votes.append(a)
    a = max(votes, key=votes.count, default=None)
    return a if able >= 3 and votes.count(a) >= .6 * able else None


def lines(g, upright):
    """(degrees, how clearly) of the long straight lines that lie, or stand: at the right angle their points fall into few rows."""
    if upright:
        g = g.T
    gy, gx = np.gradient(g); size = np.hypot(gx, gy)
    y, x = np.nonzero((size > max(3, np.quantile(size, .85))) & (np.abs(gx) < .27 * np.abs(gy)))  # within 15 degrees of level
    if len(y) < 400:
        return 0, 0
    m = np.minimum(size[y, x], np.quantile(size[y, x], .8)); x = x - g.shape[1] / 2; y = y - g.shape[0] / 2
    turns, r = np.arange(-12, 12.01, .25), int(np.hypot(*g.shape) / 2) + 2
    score = np.array([(np.histogram(y * np.cos(t) - x * np.sin(t), bins=2 * r, range=(-r, r), weights=m)[0] ** 2).sum() for t in np.radians(turns)])
    i = int(score.argmax())
    return float(turns[i]) * (-1 if upright else 1), float(score[i] / np.median(score))


def lean(g):
    """Degrees by which a picture leans, clockwise positive, or None if no long straight lines tell."""
    g = g[:g.shape[0] // 4 * 4, :g.shape[1] // 4 * 4]
    while max(g.shape) > 1100:
        g = g[:g.shape[0] // 2 * 2, :g.shape[1] // 2 * 2]; g = (g[::2, ::2] + g[1::2, ::2] + g[::2, 1::2] + g[1::2, 1::2]) / 4
    g = blurred(g, 1)
    (a, ka), (b, kb) = lines(g, False), lines(g, True)
    if ka >= 1.3 and kb >= 1.3 and abs(a - b) <= 1.5:  # both say the same
        return round((a * ka + b * kb) / (ka + kb), 1)
    if ka >= 1.8 and abs(a) < 11:  # one long horizon
        return round(a, 1)
    return round(b, 1) if kb >= 3 and abs(b) < 11 else None


def measure(file):
    with Image.open(file, formats=KINDS) as im:
        im = ImageOps.exif_transpose(im)
        full = im.size
        im = im.convert("RGB")
    k = LOOK / max(im.size)
    if k < 1:
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    rgb = np.asarray(im, np.float32); g = rgb @ np.array([.299, .587, .114], np.float32)
    out = {"size": list(full), "grain": noise(g)}
    grain, (one, two, angle) = out["grain"] or 0, edges(g)
    h, w = g.shape
    part = lambda a, y, x: a[h * y // 3:h * (y + 1) // 3, w * x // 3:w * (x + 1) // 3]
    out |= {"edge": width(one, two, grain), "cells": [[width(part(one, y, x), part(two, y, x), grain) for x in range(3)] for y in range(3)],
            "shaken": shaken([[part(a, y, x) for a in (one, two, angle)] for y in range(3) for x in range(3)], grain)}
    q = np.quantile(g[::3, ::3], (.02, .5, .98))
    out |= {"white": round(float((rgb.min(2) >= 252).mean()), 4), "black": round(float((rgb.max(2) <= 4).mean()), 4), "middle": round(float(q[1])), "span": round(float(q[2] - q[0])), "lean": lean(g)}
    out["grain"] = out["grain"] and round(out["grain"], 2)
    return out


if __name__ == "__main__":
    print(json.dumps(measure(sys.argv[1])))
