"""Makes the sounds for pistol.py out of numbers alone: voice/.venv/bin/python tools/pistol_art.py"""
import pathlib, wave

import numpy as np

HERE, R = pathlib.Path(__file__).resolve().parents[1], 44100
rng = np.random.default_rng(50)


def noise(n, lo, hi):
    f, q = np.fft.rfft(rng.standard_normal(n)), np.fft.rfftfreq(n, 1 / R)
    f *= 1 / (1 + (lo / np.maximum(q, 1)) ** 4) / (1 + (q / hi) ** 4)
    x = np.fft.irfft(f, n)
    return x / abs(x).max()


def save(name, x, loud=.9):
    x = x * np.minimum(1, np.arange(len(x), 0, -1) / (R * .03))
    with wave.open(str(HERE / "sounds" / name), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(R), w.writeframes((loud * x / abs(x).max() * 32767).astype("<i2").tobytes())


def time(s):
    return np.arange(int(s * R)) / R


def clack(t, at, tones, long=.03, rough=.8):
    """Metal on metal at that moment."""
    u = np.maximum(t - at, 0)
    x = sum(g * np.sin(2 * np.pi * f * u) * np.exp(-u / long) for f, g in tones) + rough * noise(len(t), 1500, 9000) * np.exp(-u / .006)
    return x * (t >= at)


# the shot: a crack, a body that drops in pitch, and the long breath of an open field
t = time(1.1)
crack = noise(len(t), 900, 9000) * np.exp(-t / .012)
body = np.sin(2 * np.pi * np.cumsum(48 + 190 * np.exp(-t / .018)) / R) * np.exp(-t / .085)
roar = noise(len(t), 60, 1400) * np.exp(-t / .07)
tail = noise(len(t), 90, 700) * np.exp(-t / .32) * np.minimum(1, t / .03)
save("pistol_shot.wav", np.tanh(2.6 * (1.1 * crack + 1.5 * body + roar)) + .22 * tail)
save("pistol_empty.wav", clack(time(.12), 0, ((2100, .6), (3400, .4)), .012, .5), .5)
t = time(.3)
save("pistol_out.wav", clack(t, 0, ((1300, .6), (2500, .4)), .014) + .5 * noise(len(t), 500, 3500) * np.exp(-((t - .1) / .05) ** 2), .6)
t = time(.28)
save("pistol_in.wav", .35 * noise(len(t), 500, 3000) * np.exp(-((t - .05) / .035) ** 2) + clack(t, .12, ((720, .9), (1650, .7), (2900, .4)), .03), .75)
t = time(.4)
save("pistol_slide.wav", clack(t, 0, ((900, .6), (2200, .5)), .02) + .3 * noise(len(t), 900, 5000) * np.exp(-((t - .09) / .04) ** 2) + 1.2 * clack(t, .17, ((560, .9), (1350, .8), (2700, .5)), .045), .85)
# the scream of an eagle, as the films have it: a hoarse whistle that falls, and falls again
t = time(1.9)
k = t / t[-1]
pitch = 1900 + 1250 * np.minimum(1, k / .07) * np.exp(-1.15 * np.maximum(k - .07, 0)) + 45 * np.sin(2 * np.pi * 27 * t) * (1 + k) + 60 * noise(len(t), 20, 90)
angle = 2 * np.pi * np.cumsum(pitch) / R
rasp = 1 + .45 * np.sin(2 * np.pi * 71 * t) + .5 * noise(len(t), 60, 900)
swell = np.minimum(1, t / .05) * np.minimum(1, (1 - k) / .35) ** 1.3
cry = (np.sin(angle) + .45 * np.sin(2 * angle + .4) + .25 * np.sin(3 * angle) + .22 * noise(len(t), 2000, 7000)) * rasp * swell
late = lambda x, s, g: g * np.concatenate([np.zeros(int(s * R)), x])[:len(x)]
save("eagle.wav", cry + late(cry, .17, .28) + late(cry, .36, .16), .8)
