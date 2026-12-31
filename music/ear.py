"""Soul's musical ear: listens to a recording and works out its recipe.   ../voice/.venv/bin/python ear.py sound.ogg [recipe.json]

It gets only the sound. Works for clear plucked or struck tunes such as a music box or a piano, not for songs with voices and drums."""
import json, sys
import librosa, numpy as np
from scipy.optimize import nnls
import box

NAMES = "C C# D D# E F F# G G# A A# B".split()
MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])  # how well each note fits a key (Krumhansl)
MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.6, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
LOW, HIGH, HOP = 36, 100, 256
HEAR, FADE, FAINT = .3, .5, .12  # seconds listened to after a strike; how much of the old sound is left by then; the faintest note, compared to the loudest


def pitches(x, rate):
    """Moments when something is struck, and the notes struck there: [(seconds, pitch, strength)]."""
    n, freq = 16384, {p: 440 * 2 ** ((p - 69) / 12) for p in range(LOW, HIGH)}
    def look(at, size):
        part = x[max(0, at):max(0, at + size)]
        if len(part) < size:
            part = np.pad(part, (size - len(part), 0) if at < 0 else (0, size - len(part)))
        return abs(np.fft.rfft(part * np.hanning(size), n)) / size
    def level(s, f):
        i = int(round(f * n / rate)); w = 2
        return s[max(0, i - w):i + w + 1].max() if i + w < len(s) else 0
    onset = librosa.onset.onset_detect(y=x, sr=rate, hop_length=HOP, units="samples", backtrack=False, delta=.03, wait=int(.08 * rate / HOP))
    found = []
    for i, at in enumerate(onset):
        size = int(min(HEAR * rate, onset[i + 1] - at - 200 if i + 1 < len(onset) else 1e9))  # up to the next strike, not into it
        new = np.maximum(look(at, size) - look(at - size - 500, size) * FADE, 0)  # what was not already ringing
        loud = {p: level(new, f) for p, f in freq.items()}
        top, left = max(loud.values()), dict(loud)
        for _ in range(6):
            p = max(left, key=left.get)
            if left[p] < FAINT * top:
                break
            peak = all(loud[p] >= loud.get(q, 0) for q in (p - 1, p + 1))
            if peak:
                found.append((at / rate, p, left[p]))
            for k, share in ((1, 9), (2, .45), (3, .25), (4, .15), (5, .1), (6, .08)):  # its overtones are not notes of their own
                q = p + round(12 * np.log2(k))
                for r in ((q - 1, q, q + 1) if k == 1 else (q,)):
                    if r in left:
                        left[r] -= share * loud[p]
    m = max(s for *_, s in found)
    return [(t, p, round(float(s / m), 2)) for t, p, s in found]


def needed(x, rate, struck, least=.06):
    """Of all guessed notes, keep those without which the sound cannot be explained: play each on her own music box and find
    the mixture closest to what was heard. Ghosts, such as overtones and notes still ringing, get no share."""
    n, hop, top = 2048, 512, 330
    spec = lambda y: abs(librosa.stft(y.astype("float32"), n_fft=n, hop_length=hop))[:top]
    heard = spec(x)
    tone, cols = {}, []
    for t, p, _ in struck:
        part = np.zeros(len(x)); i = int(t * rate)
        sound = tone.setdefault(p, box.tooth(p, rate))[:len(x) - i]
        part[i:i + len(sound)] = sound
        cols.append(spec(part).ravel())
    A = np.array(cols).T.astype("float64")
    q, r = np.linalg.qr(A)
    share, _ = nnls(r, q.T @ heard.ravel())
    return [(t, p, round(float(s / share.max()), 2)) for (t, p, _), s in zip(struck, share) if s > least * share.max()]


def grid(times):
    """The smallest step the strikes fall on: (seconds per step, start)."""
    best = None
    for step in np.arange(.1, .6, .0005):
        turn = np.exp(2j * np.pi * np.array(times) / step)
        fit = abs(turn.mean()) - .02 * np.log2(.6 / step)  # half the step always fits too: prefer the longer one
        if best is None or fit > best[0]:
            best = fit, step, (np.angle(turn.mean()) / 2 / np.pi) * step
    return best[1], best[2]


def bars(notes, meter, start):
    """How much of each of the twelve notes sounds in every bar."""
    out = []
    for i in range(int((notes[-1][0] - start) // meter) + 1):
        w = np.zeros(12)
        for b, p, s in notes:
            if start + i * meter <= b < start + (i + 1) * meter:
                w[p % 12] += s
        out.append(w)
    return out


def chord(w):
    """The major or minor chord that fits best, and how well."""
    def fit(r, third):
        inside = w[r] + w[(r + third) % 12] + w[(r + 7) % 12]
        return inside + .1 * w[r] - .5 * (w.sum() - inside)
    r, third = max(((r, k) for r in range(12) for k in (4, 3)), key=lambda x: fit(*x))
    return NAMES[r] + ("m" if third == 3 else ""), fit(r, third)


def listen(file):
    x, rate = librosa.load(file, sr=22050)
    struck = needed(x, rate, pitches(x, rate))
    step, start = grid(sorted({t for t, *_ in struck}))
    per_beat = min((1, 2, 3, 4), key=lambda k: abs(np.log2(60 / (step * k) / 95)))  # a beat near walking pace
    tempo = 60 / (step * per_beat)
    first = min(round((t - start) / step) for t, *_ in struck)
    notes = {}
    for t, p, s in struck:
        k = (round((t - start) / step) - first, p); notes[k] = max(s, notes.get(k, 0))
    notes = sorted((k / per_beat, p, s) for (k, p), s in notes.items())
    # the bar: the lowest notes tend to fall on its first beat, and one chord tends to fill it
    low = {}
    for b, p, _ in notes:
        low[b] = min(p, low.get(b, 200))
    mean, spread = np.mean(list(low.values())), np.std(list(low.values())) + 1e-9
    def bar(m, o):
        deep = np.mean([mean - p for b, p in low.items() if b % m == o] or [-99]) / spread
        return deep + 2 * np.mean([chord(w)[1] / w.sum() for w in bars(notes, m, o) if w.sum()])
    meter, down = max(((m, o) for m in (2, 3, 4) for o in range(m)), key=lambda x: bar(*x))
    weight = np.zeros(12)
    for b, p, s in notes:
        weight[p % 12] += s
    fits = {(k, mode): np.corrcoef(np.roll(shape, k), weight)[0, 1] for k in range(12) for mode, shape in (("major", MAJOR), ("minor", MINOR))}
    key = max(fits, key=fits.get)
    chords = [chord(w)[0] for w in bars(notes, meter, down)]
    used = sorted({p for _, p, _ in notes})
    share = lambda i: sum(p <= used[i] for _, p, _ in notes) / len(notes)
    gap = max((i for i in range(len(used) - 1) if .2 < share(i) < .8), key=lambda i: used[i + 1] - used[i], default=0)  # the widest gap parts the two hands
    split = used[gap + 1]
    tune = [(b, p) for b, p, _ in notes if p >= split]
    length = lambda b, p: round(min([c for c, q, _ in notes if c > b and (q >= split) == (p >= split)] or [b + 2]) - b, 3)
    return {"tempo": round(float(tempo), 1), "meter": meter, "bar starts at": down, "key": f"{NAMES[key[0]]} {key[1]}", "chords": chords,
            "comes home": chords[-1] == NAMES[key[0]] + ("m" if key[1] == "minor" else ""),
            "melody": " ".join(librosa.midi_to_note(p, unicode=False) for _, p in tune),
            "notes": [[round(b, 3), length(b, p), p, s] for b, p, s in notes]}


if __name__ == "__main__":
    r = listen(sys.argv[1])
    if sys.argv[2:]:
        json.dump(r, open(sys.argv[2], "w"), ensure_ascii=False)
    print(json.dumps({k: v for k, v in r.items() if k != "notes"}, ensure_ascii=False, indent=1), len(r["notes"]), "notes")
