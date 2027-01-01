"""Sounds out of nothing but numbers: waves, noises, bells, sirens, Morse, slow-scan television, and pictures that can only be seen in a spectrogram. NumPy alone; what may be asked for and in which words stands in soundlab.py.

Every part is made at the same loudness for the ear, whatever its wave: a square wave would otherwise be much louder than a sine. finish() keeps the whole below a limit that is pleasant in headphones."""
import re, wave as wavefile

import numpy as np

RATE = 48000
LOUD, ROOF = .14, .7   # the usual loudness (RMS) of a part, and the highest peak of the whole
LOW, HIGH = 20, 20000  # what can be heard, in Hz
SHARP = 12000          # above this young ears and dogs suffer: much quieter
NAMES = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11, "h": 11}
SOLFA = {"до": 0, "ре": 2, "ми": 4, "фа": 5, "соль": 7, "ля": 9, "си": 11}
MORSE = dict(zip("abcdefghijklmnopqrstuvwxyz0123456789", ".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- .-. ... - ..- ...- .-- -..- -.-- --.. ----- .---- ..--- ...-- ....- ..... -.... --... ---.. ----.".split()))
MORSE |= dict(zip(map(chr, range(0x430, 0x450)), ".- -... .-- --. -.. . ...- --.. .. .--- -.- .-.. -- -. --- .--. .-. ... - ..- ..-. .... -.-. ---. ---- --.- --.-- -.-- -..- ..-.. ..-- .-.-".split())) | {"\u0451": ".", "?": "..--..", "/": "-..-.", "=": "-...-", ",": "--..--", ".": ".-.-.-", "-": "-....-", "!": "-.-.--"}
KEYS = {k: (r, c) for r, row in zip((697, 770, 852, 941), ("123a", "456b", "789c", "*0#d")) for k, c in zip(row, (1209, 1336, 1477, 1633))}


def times(seconds):
    return np.arange(round(seconds * RATE)) / RATE


def edges(x, ms=6):
    """Without a click at either end."""
    n = min(round(ms * RATE / 1000), len(x) // 2)
    if n:
        x = x.copy(); ramp = np.sin(np.linspace(0, np.pi / 2, n)) ** 2
        x[:n] *= ramp; x[-n:] *= ramp[::-1]
    return x


def ear(hz):
    """How much stronger a tone must be to seem as loud as one of 1 kHz, within limits: nobody gets a bass that tears the headphones."""
    if hz > SHARP:
        return .35
    f = max(float(hz), 1.) ** 2
    a = 12194**2 * f**2 / ((f + 20.6**2) * np.sqrt((f + 107.7**2) * (f + 737.9**2)) * (f + 12194**2)) * 1.2589
    return float(np.clip(1 / a, .7, 2))


def level(x, k=1.):
    """At the usual loudness."""
    r = float(np.sqrt(np.mean(x ** 2))) if len(x) else 0
    return x * (LOUD * k / r) if r > 1e-9 else x


def corner(t, dt):
    """What a jump of a wave has to be rounded by, so that it does not ring with tones that are not there (PolyBLEP)."""
    out = np.zeros_like(t)
    a, b = t < dt, t > 1 - dt
    u = t[a] / dt[a]; out[a] = u + u - u * u - 1
    u = (t[b] - 1) / dt[b]; out[b] = u * u + u + u + 1
    return out


def shape(kind, hz):
    """A wave whose frequency is hz at each moment."""
    dt = np.broadcast_to(hz, hz.shape) / RATE
    t = (np.cumsum(dt) - dt[:1]) % 1 if len(dt) else dt
    if kind == "square":
        return np.where(t < .5, 1., -1.) + corner(t, dt) - corner((t + .5) % 1, dt)
    if kind == "saw":
        return 2 * t - 1 - corner(t, dt)
    if kind == "triangle":
        return 1 - 4 * abs((t + .25) % 1 - .5)
    return np.sin(2 * np.pi * t)


def tone(kind, hz, seconds, to=None):
    """A steady tone, or one that glides to another, evenly for the ear."""
    n = len(times(seconds))
    f = np.full(n, float(hz)) if to is None else np.geomspace(hz, to, max(n, 1))[:n]
    return edges(level(shape(kind, f), ear(np.sqrt(hz * (to or hz)))))


def modulated(kind, hz, rate, seconds, depth=.8):
    """A carrier of hz that carries a sine of rate Hz. pwm: in the width of its pulses, am: in its loudness, fm: in its pitch. depth: how strongly, 0 to 1."""
    t = times(seconds)
    signal = depth * np.sin(2 * np.pi * rate * t)
    if kind == "am":
        x = (1 + signal) * np.sin(2 * np.pi * hz * t)
    elif kind == "fm":
        x = shape("sine", hz * (1 + signal / 2))
    else:
        dt = np.full(len(t), hz / RATE)
        at, wide = t * hz % 1, .5 + .48 * signal
        x = np.where(at < wide, 1., -1.) + corner(at, dt) - corner((at - wide) % 1, dt)
        if rate < LOW:  # the signal itself is in it, too, and makes the sound when it can be heard; slower it would only push the loudspeaker
            x = x - (2 * wide - 1)
    return edges(level(x, ear(hz)))


def noise(colour, seconds, rng):
    n = len(times(seconds))
    f = np.fft.rfftfreq(n, 1 / RATE)
    s = rng.standard_normal(len(f)) + 1j * rng.standard_normal(len(f))
    s *= {"white": np.ones_like(f), "pink": 1 / np.sqrt(np.maximum(f, 20)), "brown": 1 / np.maximum(f, 30)}[colour] * ((f > 15) & (f < HIGH))
    return edges(level(np.fft.irfft(s, n), {"white": .7, "pink": 1, "brown": 1.3}[colour]), 15)


def bell(hz, seconds):
    """Risset's bell: overtones that do not fit together, the higher the sooner gone."""
    t, x = times(seconds), 0
    for k, loud, lasts in ((.56, 1, 1), (.563, .67, .9), (.92, 1, .65), (.923, 1.8, .55), (1.19, 2.67, .325), (1.7, 1.67, .35), (2, 1.46, .25), (2.74, 1.33, .2), (3, 1.33, .15), (3.76, 1, .1), (4.07, 1.33, .075)):
        if hz * k < HIGH:
            x = x + loud * np.exp(-6 * t / (seconds * lasts)) * np.sin(2 * np.pi * hz * k * t)
    return edges(level(x, .8), 3)


def siren(hz, to, seconds, turns=None):
    """Up and down between two tones, with a little horn in it."""
    t = times(seconds)
    f = hz * (to / hz) ** (.5 - .5 * np.cos(2 * np.pi * t / (turns or 3.)))
    p = 2 * np.pi * np.cumsum(f) / RATE
    return edges(level(np.sin(p) + .4 * np.sin(2 * p) + .25 * np.sin(3 * p), .9), 30)


def laser(hz, to, seconds, each=.28):
    """Shots that fall from high to low."""
    one = round(each * RATE); k = np.arange(one) / one
    shot = np.sin(2 * np.pi * np.cumsum(hz * (to / hz) ** np.sqrt(k)) / RATE) * np.exp(-3.5 * k)
    n = len(times(seconds))
    return edges(level(np.tile(edges(shot, 2), n // one + 1)[:n]))


def clicks(rate, seconds, rng):
    """A Geiger counter: so many clicks a second on average, each at its own time."""
    n = len(times(seconds)); x = np.zeros(n + 400)
    k = np.arange(400); one = np.exp(-k / 45) * np.sin(2 * np.pi * 2600 * k / RATE)
    for i in rng.integers(0, max(n, 1), rng.poisson(rate * seconds) or 1):
        x[i:i + 400] += one
    return x[:n] * .45


def keyed(text, hz, wpm=18):
    """Morse. Russian and Latin letters."""
    dot, out = 1.2 / wpm, []
    for word in text.casefold().split():
        for c in word:
            if c in MORSE:
                for s in MORSE[c]:
                    out += [tone("sine", hz, dot * (1 if s == "." else 3)), np.zeros(round(dot * RATE))]
                out.append(np.zeros(round(2 * dot * RATE)))
        if out:
            out.append(np.zeros(round(4 * dot * RATE)))
    return np.concatenate(out) if out else np.zeros(0)


def dialled(text):
    """The keys of a telephone."""
    out = []
    for c in text.casefold():
        if c in KEYS:
            t = times(.14); a, b = KEYS[c]
            out += [edges(level(np.sin(2 * np.pi * a * t) + np.sin(2 * np.pi * b * t))), np.zeros(round(.07 * RATE))]
    return np.concatenate(out) if out else np.zeros(0)


def pitch(name):
    """A note in Hz; 0 for a rest; None if it is none. «C5», «F#4», «Bb3», «соль», «ля#5», «440»."""
    name = str(name).strip().casefold().replace("♯", "#").replace("♭", "b").replace("диез", "#").replace("бемоль", "b")
    if name in ("-", "_", "r", "p", "0", "пауза", "rest"):
        return 0
    if re.fullmatch(r"\d{2,5}(?:\.\d+)?", name):
        return float(name) if LOW <= float(name) <= HIGH else None
    m = re.fullmatch(r"(до|ре|ми|фа|соль|ля|си|[a-h])\s*([#b]?)\s*(\d?)", name)
    if not m:
        return None
    step = {**NAMES, **SOLFA}[m[1]] + {"#": 1, "b": -1, "": 0}[m[2]]
    return 440 * 2 ** ((step - 9) / 12 + int(m[3] or 4) - 4)


def melody(notes, kind, beat):
    """notes: [(Hz, beats)]"""
    out = []
    for hz, beats in notes:
        n = round(beats * beat * RATE)
        x = np.zeros(n)
        if hz:
            k = round(n * .92)
            t = np.arange(k) / RATE
            x[:k] = edges(level(shape(kind, np.full(k, float(hz))), ear(hz)) * np.exp(-1.5 * t), 5)
        out.append(x)
    return np.concatenate(out) if out else np.zeros(0)


# --- pictures

def sstv(rgb, mode="robot36"):
    """Slow-scan television, as radio amateurs send pictures with a microphone. rgb: an array (rows, columns, 3) from 0 to 255, 240 x 320 for Robot 36, 256 x 320 for Martin M1. Any receiver, also an app held to the loudspeaker, draws it."""
    rgb = rgb.astype(float)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    code = {"robot36": 8, "martin1": 44}[mode]
    bits = [code >> i & 1 for i in range(7)]
    head = [(1900, .3), (1200, .01), (1900, .3), (1200, .03), *((1100 if x else 1300, .03) for x in (*bits, sum(bits) % 2)), (1200, .03)]
    f = [np.full(round(s * RATE), float(hz)) for hz, s in head]
    tint = lambda v: 1500 + 800 * np.clip(v, 0, 255) / 255
    if mode == "robot36":
        line, rows = .15, 240
        y = 16 + (65.738 * r + 129.057 * g + 25.064 * b) / 256
        both = lambda v: np.repeat((v[::2] + v[1::2]) / 2, 2, 0)
        ry, by = both(128 + (112.439 * r - 94.154 * g - 18.285 * b) / 256), both(128 + (-37.945 * r - 74.494 * g + 112.439 * b) / 256)
        second = np.where(np.arange(rows)[:, None] % 2 == 0, ry, by)
        scans = (.012, .088, y), (.106, .044, second)
        flat = (0, .009, 1200), (.009, .012, 1500), (.1, .1045, None), (.1045, .106, 1900)
    else:
        line, rows = .446446, 256
        scans = tuple((.005434 + i * .147004, .146432, c) for i, c in enumerate((g, b, r)))
        flat = ((0, .004862, 1200),)
    t = np.arange(round(line * rows * RATE)) / RATE
    row = np.minimum((t / line).astype(int), rows - 1)
    t = t - row * line
    x = np.full(len(t), 1500.)
    for a, z, hz in flat:
        at = (t >= a) & (t < z)
        x[at] = hz if hz else np.where(row[at] % 2 == 0, 1500., 2300.)
    for a, long, v in scans:
        at = (t >= a) & (t < a + long)
        x[at] = tint(v[row[at], np.minimum(((t[at] - a) / long * 320).astype(int), 319)])
    f = np.concatenate([*f, x])
    return edges(level(np.sin(2 * np.pi * np.cumsum(f) / RATE)))


COLUMNS, STEP = 25, 50  # so many columns a second, one pixel each in a spectrogram of the usual speed; Hz between two of the tones that paint


def painted(picture, low=600., high=12000.):
    """A sound in whose spectrogram the picture stands. picture: an array (rows, columns) from 0, silence, to 1; its first row is the top. The frequency axis is logarithmic.
    All tones are multiples of STEP, so each column is a wave that repeats itself exactly, and stands still in the spectrogram instead of flickering."""
    rows, cols = picture.shape
    hz = np.arange(np.ceil(low / STEP), np.floor(high / STEP) + 1) * STEP
    where = lambda f: np.clip((1 - np.log(f / low) / np.log(high / low)) * rows, 0, rows)
    total = np.vstack([np.zeros(cols), np.cumsum(picture, 0)])
    def upto(y):  # the sum of all rows above this height, also between two rows
        i = np.minimum(y.astype(int), rows - 1)
        return total[i] + (total[i + 1] - total[i]) * (y - i)[:, None]
    top, foot = where(hz + STEP / 2), where(hz - STEP / 2)
    wide = np.maximum(foot - top, 1e-9)
    amp = (upto(foot) - upto(top)) / wide[:, None]  # (tones, columns)
    period = RATE // STEP
    hop = RATE // COLUMNS
    k = np.arange(len(hz))
    bins = np.zeros((period // 2 + 1, cols), complex)
    bins[(hz / STEP).astype(int)] = amp * np.exp(1j * np.pi * k[:, None] ** 2 / len(hz))  # these phases keep the peaks low
    tiles = np.fft.irfft(bins, period, axis=0)
    at = np.arange(cols * hop)
    here = at / hop - .5
    a = np.clip(np.floor(here).astype(int), 0, cols - 1); b = np.minimum(a + 1, cols - 1)
    mix = np.clip(here - a, 0, 1)
    mix = np.clip((mix - .35) / .3, 0, 1)  # a short change from one column to the next, or the picture is blurred
    x = tiles[at % period, a] * (1 - mix) + tiles[at % period, b] * mix
    return edges(x / (abs(x).max() or 1) * .6, 10)


# --- all of it together

def echoed(x, every=.32, fades=.45, times_=6):
    gap = round(every * RATE)
    out = np.zeros(len(x) + gap * times_)
    for i in range(times_ + 1):
        out[i * gap:i * gap + len(x)] += x * fades ** i
    return out


def finish(x):
    """Not louder than is good for ears: neither its peaks nor the loudest half second."""
    if not len(x):
        return x
    half = RATE // 2
    e = np.concatenate([[0], np.cumsum(x ** 2)])
    n = min(half, len(x))
    loudest = np.sqrt(max((e[n:] - e[:-n]).max() / n, 0))
    return x * min(1, ROOF / max(abs(x).max(), 1e-9), .2 / max(loudest, 1e-9))


def save(x, file):
    with wavefile.open(str(file), "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(RATE)
        f.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
