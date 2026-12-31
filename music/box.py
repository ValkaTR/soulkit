"""Soul's music box: turns a recipe (notes, not a recording) into sound.   ../voice/.venv/bin/python box.py recipe.json out.ogg

A recipe is JSON: tempo in quarter notes a minute, and notes as [beat, length in beats, MIDI pitch (60 = middle C), strength 0..1].
It may have weather too, in "rain": roof and puddle [[beat, drops a second], ...] and wind [[beat, loudness 0..1], ...], each changing evenly between
the given beats; last [[beat, "roof" or "puddle"], ...] for single drops; loud: how loud it is beside the notes; seed: which rain it is."""
import json, pathlib, sys
import numpy as np, soundfile as sf

RATE = 48000
PARTIALS = ((1, 1, 1), (2, .28, .6), (3, .12, .4), (4.02, .05, .25), (6.3, .03, .06))  # frequency, loudness, how long it rings


def tooth(pitch, rate=RATE):
    """One plucked note."""
    f, t = 440 * 2 ** ((pitch - 69) / 12), np.arange(int(3 * rate)) / rate
    ring = 1.1 * (440 / f) ** .5
    tone = sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t / (ring * r)) for k, a, r in PARTIALS if f * k < rate / 2)
    return tone * np.minimum(1, t / .002) * np.minimum(1, (3 - t) / .1)


def roof(r):
    """A drop on tin: a click and a few short, crooked rings."""
    t = np.arange(int(.12 * RATE)) / RATE
    size = r.random()
    out = r.normal(size=len(t)) * np.exp(-t / .0012) * .5
    for f in r.uniform(1300, 5200, 4) * (1.25 - .5 * size):
        out += r.uniform(.2, .6) * np.sin(2 * np.pi * f * t + r.uniform(0, 6)) * np.exp(-t / r.uniform(.006, .022))
    return out * (.25 + .75 * size ** 2)


def puddle(r):
    """A drop in water: a small bubble whose tone runs upwards."""
    t = np.arange(int(.16 * RATE)) / RATE
    f = r.uniform(480, 1100)
    return np.sin(2 * np.pi * (f * t + f * r.uniform(1.5, 4) * t ** 2)) * np.exp(-t / r.uniform(.02, .045)) * np.minimum(1, t / .003) * r.uniform(.4, 1)


def weather(rain, beat, size):
    r, out = np.random.default_rng(rain.get("seed", 1)), np.zeros(size)
    at = lambda line, t: np.interp(t / beat, [b for b, _ in line], [v for _, v in line])
    def put(drop, t):
        i = int(t * RATE); d = drop(r)[:max(0, size - i)]; out[i:i + len(d)] += d
    for name, drop in (("roof", roof), ("puddle", puddle)):
        if line := rain.get(name):
            most = max(v for _, v in line)
            for t in np.sort(r.uniform(0, size / RATE, r.poisson(most * size / RATE))):  # drops know nothing of each other
                if r.random() * most < at(line, t):
                    put(drop, t)
    for b, name in rain.get("last", ()):
        put({"roof": roof, "puddle": puddle}[name], b * beat)
    if line := rain.get("wind"):  # noise through a slowly turning opening
        n, t = 4096, np.arange(size) / RATE
        noise, wind = r.normal(size=size + 2 * n), np.zeros(size + 2 * n)
        f, window = np.fft.rfftfreq(n, 1 / RATE), np.hanning(n)
        for i in range(0, size + n, n // 2):
            middle = 380 + 170 * np.sin(i / RATE * .9) + 60 * np.sin(i / RATE * 2.3)
            wind[i:i + n] += np.fft.irfft(np.fft.rfft(noise[i:i + n] * window) * np.exp(-(np.log(np.maximum(f, 1) / middle) / .5) ** 2), n)
        wind = wind[n // 2:n // 2 + size]
        out += .5 * wind / abs(wind).max() * at(line, t)
    return out


def play(recipe, shift=12):
    """shift: semitones up; a music box is a small thing."""
    beat = 60 / recipe["tempo"]
    out = np.zeros(int((max(b + n for b, n, *_ in recipe["notes"]) * beat + 3.5) * RATE))
    for b, _, pitch, strength in recipe["notes"]:  # a plucked tooth rings on, whatever the written length
        tone = tooth(pitch + shift)
        i = int(b * beat * RATE)
        out[i:i + len(tone)] += strength * tone[:len(out) - i]
    room = out.copy()
    for delay, gain in ((.031, .18), (.047, .14), (.071, .1), (.113, .07)):  # a small wooden room
        n = int(delay * RATE); room[n:] += gain * out[:-n]
    room *= .7 / abs(room).max()
    if rain := recipe.get("rain"):
        drops = weather(rain, beat, len(room))
        end = np.minimum(1, (len(room) - np.arange(len(room))) / RATE)
        room += rain.get("loud", .2) * drops / np.percentile(abs(drops[abs(drops) > 1e-3]), 99.5) * end
        room *= min(1, .85 / abs(room).max())
    return room


def save(file, sound):
    """In small pieces: writing a long ogg at once crashes libsndfile. Under another name first, so that a half-written file is never played."""
    part = pathlib.Path(file).with_suffix(".part")
    with sf.SoundFile(part, "w", RATE, 1, format="OGG", subtype="VORBIS") as f:
        for i in range(0, len(sound), RATE):
            f.write(sound[i:i + RATE])
    part.replace(file)


if __name__ == "__main__":
    save(sys.argv[2], play(json.load(open(sys.argv[1]))))
