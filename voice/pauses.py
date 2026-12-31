"""Even pauses: the voice model leaves anything from nothing to a second of silence around a sentence, and sometimes inside it."""
import numpy as np

SPELLED = .3  # between the letters of a callsign
BEFORE, AFTER, INSIDE = .06, .22, .5  # seconds that stay; soft first and last sounds need a little room
QUIET = .015  # of the loudest moment


def even(w, rate, inside=INSIDE):
    """w: one voice, numbers from -1 to 1. Only silence is taken away, never a sound."""
    h = rate // 100  # 10 ms
    n = len(w) // h
    if n < 10:
        return w
    loud = np.sqrt((w[:n * h].reshape(n, h).astype("float64") ** 2).mean(1))
    at = np.flatnonzero(loud > loud.max() * QUIET)
    if not len(at) or not loud.max():
        return w
    parts, start = [], max(0, at[0] * h - int(BEFORE * rate))
    for a, b in zip(at, at[1:]):
        if (b - a - 1) * h > inside * rate:  # keep half of the pause on each side
            half = int(inside * rate / 2)
            parts.append(w[start:(a + 1) * h + half])
            start = b * h - half
    parts.append(w[start:(at[-1] + 1) * h + int(AFTER * rate)])
    fade = int(.01 * rate)  # no clicks where it was cut
    out = []
    for p in parts:
        p = p.copy(); k = min(fade, len(p) // 2); r = np.linspace(0, 1, k, dtype=p.dtype)
        p[:k] *= r; p[len(p) - k:] *= r[::-1]
        out.append(p)
    return np.concatenate(out)
