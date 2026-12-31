"""The echo of a cathedral, for her epic voice. Made in a few hundredths of a second, so she answers as fast as always."""
import functools
import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

LOW, MID, HIGH = 4.5, 3.2, 1.4  # seconds until low, middle and high sounds have died away
DELAY, MIX = .035, .5           # seconds until the first echo; how loud the echo is beside her voice
FAINT, FADE = .004, .2          # the end that nobody hears is cut off


@functools.lru_cache(1)
def room(rate):
    """What the cathedral answers to a single click. Always the same one."""
    g = np.random.default_rng(7)
    n = int(rate * max(LOW, MID, HIGH))
    t, out = np.arange(n) / rate, np.zeros(n)
    for band, dies in (((60, 300), LOW), ((300, 3000), MID), ((3000, min(9000, rate * .45)), HIGH)):
        out += sosfilt(butter(2, band, "band", fs=rate, output="sos"), g.standard_normal(n)) * 10 ** (-3 * t / dies)
    return np.concatenate([np.zeros(int(DELAY * rate)), out * np.minimum(1, t / .02)])


def echo(w, rate):
    """w: her voice, numbers from -1 to 1. Returns it with the echo; it is longer, because the echo rings on after the last word."""
    r = room(rate)
    dry = np.pad(np.asarray(w, "float64"), (0, len(r)))
    wet = fftconvolve(dry[:len(w)], r, "full")
    wet = np.pad(wet, (0, max(0, len(dry) - len(wet))))[:len(dry)]
    loud = lambda x: float(np.sqrt((x ** 2).mean())) if len(x) else 0
    if not loud(wet[:len(w)]):
        return w
    y = dry + wet * MIX * loud(dry[:len(w)]) / loud(wet[:len(w)])
    y *= min(1, .95 / np.abs(y).max())
    y = y[:max(len(w), np.flatnonzero(np.abs(y) > FAINT)[-1] + 1 if (np.abs(y) > FAINT).any() else 0)]
    k = min(int(FADE * rate), len(y) - len(w))
    if k:
        y[-k:] *= np.linspace(1, 0, k)
    return y.astype("float32")
