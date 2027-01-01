"""Makes the sounds and the label for physics.py out of numbers alone: voice/.venv/bin/python tools/physics_art.py"""
import pathlib, wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE, R = pathlib.Path(__file__).resolve().parents[1], 32000
rng = np.random.default_rng(7)


def noise(n, lo, hi):
    f, q = np.fft.rfft(rng.standard_normal(n)), np.fft.rfftfreq(n, 1 / R)
    f[(q < lo) | (q > hi)] = 0
    x = np.fft.irfft(f, n)
    return x / abs(x).max()


def rung(parts, long, click, lo, hi):
    """parts: (Hz, how loud, how long it rings)."""
    t = np.arange(int(long * R)) / R
    x = sum(g * np.sin(2 * np.pi * f * t + rng.random() * 6) * np.exp(-t / d) for f, g, d in parts)
    return x + click * noise(len(t), lo, hi) * np.exp(-t / .006)


def save(name, x):
    x *= np.minimum(1, np.arange(len(x), 0, -1) / (R * .02))
    with wave.open(str(HERE / "sounds" / name), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(R), w.writeframes((.85 * x / abs(x).max() * 32767).astype("<i2").tobytes())


# thin tin rings in many tones that fit no scale
save("knock_tin.wav", rung([(f * 1.0, g, d) for f, g, d in ((820, .5, .05), (1490, 1, .09), (2260, .8, .11), (3170, .7, .08), (4380, .5, .06), (5930, .35, .04), (7600, .2, .03))], .45, .9, 1800, 12000))
save("knock_wood.wav", rung([(235, 1, .05), (410, .8, .035), (690, .45, .022), (1130, .25, .014)], .25, .7, 200, 3500))
t = np.arange(int(.3 * R)) / R
save("knock_ball.wav", np.sin(2 * np.pi * np.cumsum(95 + 130 * np.exp(-t / .03)) / R) * np.exp(-t / .07) + .25 * noise(len(t), 200, 1800) * np.exp(-t / .008))

W, H = 1024, 512
p = Image.new("RGB", (W, H), "#d8dbe0")
d = ImageDraw.Draw(p)
d.rectangle((0, 42, W, H - 42), fill="#c8382e")
d.rectangle((0, 300, W, H - 42), fill="#f3ead6")
d.rectangle((0, 292, W, 304), fill="#e0a832")
font = lambda s: ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", s)
for k in (0, W // 2):  # twice around the tin
    c = k + W // 4
    for x in (-62, 62):
        d.ellipse((c + x - 48, 62, c + x + 48, 158), fill="#8f8a92"), d.ellipse((c + x - 30, 80, c + x + 30, 140), fill="#e7a9b4")
    d.ellipse((c - 74, 104, c + 74, 232), fill="#a7a1aa")
    for x in (-28, 28):
        d.ellipse((c + x - 10, 148, c + x + 10, 168), fill="#1c1a20")
    d.ellipse((c - 9, 186, c + 9, 200), fill="#3a2b31")
    for s in (-1, 1):
        for y in (-10, 4, 18):
            d.line((c + s * 24, 194, c + s * 96, 190 + y), fill="#f3ead6", width=3)
    d.text((c, 368), "SoulKITx", font=font(68), fill="#3a2b31", anchor="mm")
    d.text((c, 428), "CHEESE SOUP", font=font(38), fill="#c8382e", anchor="mm")
p.save(HERE / "signs" / "tin.png", optimize=True)
