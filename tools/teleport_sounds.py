"""Makes the two sounds of teleporting that come with SoulKITx, out of numbers alone: nothing in them is recorded or taken from anywhere.

  voice/.venv/bin/python tools/teleport_sounds.py FOLDER     writes teleport_out.wav and teleport_in.wav there"""
import pathlib, sys, wave

import numpy as np

TO = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else sys.exit(__doc__)
R = 44100; rng = np.random.default_rng(7)
def env(t, a, d): return np.minimum(1, t / a) * np.exp(-np.maximum(0, t - a) / d)
def chirp(t, f0, f1, k): f = f0 + (f1 - f0) * (t / t[-1]) ** k; return np.sin(2 * np.pi * np.cumsum(f) / R)
def noise(n, lo, hi):
    f = np.fft.rfft(rng.standard_normal(n)); q = np.fft.rfftfreq(n, 1 / R); f[(q < lo) | (q > hi)] = 0; x = np.fft.irfft(f, n); return x / abs(x).max()
def save(name, x):
    e = np.zeros(len(x) + R // 2); e[:len(x)] += x
    for d, g in ((.071, .35), (.127, .22), (.211, .14)): k = int(d * R); e[k:k + len(x)] += g * x
    e *= np.minimum(1, np.arange(len(e), 0, -1) / (R * .1)); e = .8 * e / abs(e).max()
    w = wave.open(str(TO / name), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes((e * 32767).astype("<i2").tobytes())
t = np.arange(int(.8 * R)) / R
out = sum(chirp(t, f, f * 5, 2) * g for f, g in ((180, .6), (271, .35), (363, .25))) * env(t, .35, .12) + .5 * noise(len(t), 800, 7000) * (t / .8) ** 2 * env(t, .5, .08) + .5 * np.sin(2 * np.pi * 55 * t) * env(t, .02, .2)
t = np.arange(int(1.1 * R)) / R
into = 1.0 * chirp(t, 160, 42, .4) * env(t, .004, .22) + .45 * noise(len(t), 300, 5000) * env(t, .003, .09) + sum(np.sin(2 * np.pi * f * t) * env(np.maximum(0, t - d), .004, .3) * g * (t > d) for f, d, g in ((1318, .05, .2), (1975, .11, .16), (2637, .17, .12)))
save("teleport_out.wav", out); save("teleport_in.wav", into)
