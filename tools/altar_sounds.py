"""Makes the sounds of the pedestal (altar.py) out of numbers alone: voice/.venv/bin/python tools/altar_sounds.py"""
import pathlib, wave

import numpy as np

TO, R = pathlib.Path(__file__).resolve().parents[1] / "sounds", 32000
rng = np.random.default_rng(13)


def noise(n, lo, hi):
    f, q = np.fft.rfft(rng.standard_normal(n)), np.fft.rfftfreq(n, 1 / R)
    f[(q < lo) | (q > hi)] = 0
    x = np.fft.irfft(f, n)
    return x / abs(x).max()


def put(x, at, s):
    i = int(at * R)
    x[i:i + len(s)] += s[:len(x) - i]


def thud(f=62, d=.16, k=1.):
    t = np.arange(int(.7 * R)) / R
    return k * (np.sin(2 * np.pi * np.cumsum(f * (1 + 1.5 * np.exp(-t / .03))) / R) * np.exp(-t / d) + .5 * noise(len(t), 150, 2600) * np.exp(-t / .035))


def bell(f, d=.9, k=1.):
    t = np.arange(int(2 * R)) / R
    return k * sum(g * np.sin(2 * np.pi * f * m * t) * np.exp(-t / (d / m ** .6)) for m, g in ((1, 1), (2.01, .5), (3.03, .25), (5.2, .12))) * np.minimum(1, t / .004)


def grind(seconds, k=.5):
    n = int(seconds * R)
    slow = .55 + .45 * np.interp(np.arange(n), np.arange(0, n + 900, 900), rng.random(len(np.arange(0, n + 900, 900))))
    edge = np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / (.05 * R))
    return k * (noise(n, 35, 420) + .35 * noise(n, 420, 2200)) * slow * edge


def save(name, x):
    for d, g in ((.061, .3), (.113, .2), (.191, .12)):  # a large hall of stone
        i = int(d * R)
        x[i:] += g * x[:-i].copy()
    x *= np.minimum(1, np.arange(len(x), 0, -1) / (R * .1))
    with wave.open(str(TO / name), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(R), w.writeframes((.85 * x / abs(x).max() * 32767).astype("<i2").tobytes())


x = np.zeros(int(3.6 * R))
put(x, 0, grind(1.3))
for i, at in enumerate((.3, .56, .76, .96, 1.24)):  # every storey stops with a thud, each a little higher
    put(x, at, thud(50 + 7 * i, .17, .7 + .08 * i))
for i, f in enumerate((220, 277.2, 329.6, 440)):  # and the carving lights up
    put(x, 1.34 + .05 * i, bell(f, 1.0, .2))
put(x, 1.34, thud(44, .4, .9))
save("altar_up.wav", x)
x = np.zeros(int(1.6 * R))
put(x, 0, grind(.75, .6)), put(x, .74, thud(46, .22, 1))
save("altar_down.wav", x)
x = np.zeros(int(1.5 * R))
put(x, 0, thud(90, .08, .5)), put(x, .02, bell(659.3, .5, .3)), put(x, .08, bell(880, .6, .25))
save("altar_land.wav", x)
