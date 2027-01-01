"""Music she makes herself: «напиши трек, чтобы качал в клубе», «сгенерируй звуки пианино», «замути бит».

Her mind only chooses a style; the notes, the drums and the order of things are thrown anew each time by compose(), so that no two tracks are the same. A kind of its own in soundlab.py, "track". If a small mind says "the track is ready" and has made nothing, the program makes it, see Life.say() in live.py."""
import re

import numpy as np

RATE = 48000
STYLES = {  # beats a minute, swing, which drums, what leads, how long a bass note rings
    "club": (126, 0, "house", "saw", .2), "techno": (134, 0, "techno", "stab", .12), "hiphop": (86, .12, "boom", "keys", .5), "dnb": (172, 0, "break", "saw", .35),
    "chill": (78, .1, "soft", "keys", .7), "piano": (92, 0, "", "piano", 1.), "8bit": (150, 0, "chip", "chip", .2)}
USUAL, LONGEST = 30, 90  # seconds
CHORDS = ((0, 5, 2, 6), (0, 3, 4, 3), (0, 5, 3, 4), (0, 2, 5, 6), (0, 6, 5, 4))  # steps of the minor scale, one for each bar
MINOR = (0, 2, 3, 5, 7, 8, 10)
DRUMS = {  # sixteenths of a bar: kick, snare or clap, hats, open hats
    "house": ((0, 4, 8, 12), (4, 12), (0, 2, 4, 6, 8, 10, 12, 14), (2, 6, 10, 14)), "techno": ((0, 4, 8, 12), (12,), tuple(range(16)), (2, 6, 10, 14)),
    "boom": ((0, 3, 8, 10), (4, 12), (0, 2, 4, 6, 8, 10, 12, 14), (14,)), "break": ((0, 10), (4, 12), (0, 2, 4, 6, 8, 10, 12, 14), (6,)),
    "soft": ((0, 10), (4, 12), (0, 4, 8, 12), ()), "chip": ((0, 8), (4, 12), (0, 2, 4, 6, 8, 10, 12, 14), ()), "": ((), (), (), ())}
BASS = {"house": (2, 6, 10, 14), "techno": (1, 2, 3, 5, 6, 7, 9, 10, 11, 13, 14, 15), "boom": (0, 3, 10), "break": (0, 6, 10), "soft": (0, 10), "chip": (0, 2, 4, 6, 8, 10, 12, 14), "": (0, 8)}

MAKE = r"(?:напи\w*(?:ши|сал\w*|сл\w*)|запиши|сген\w*ри\w*|генерируй|создай|сочини|придумай|сделай|делай|сыграй|замути|забабахай|набросай|наиграй|выдай|write|make|create|compose|generate|play me|drop)"
MUSIC = r"(?:тр[еэа]к(?:и|а|ов|ик)?\b|р[еэ]к\b|биты?\b|битик|битмейк|музык\w*|музон\w*|мелоди\w*|песн\w+|микс\w*|инструментал\w*|пианин\w*|фортепиан\w*|роял\w*|техно\b|хаус\b|хип.?хоп\w*|драм.?н?.?бейс|днб\b|чилл\w*|tracks?\b|beats?\b|music\b|melody|tune\b|song\b|piano|techno|house music|hip.?hop)"
WANTED = re.compile(rf"(?<!не )\b{MAKE}\b.{{0,60}}\b{MUSIC}", re.I)
WISH = re.compile(rf"(?<!не )\b(?:хочу|давай|i want|let's have)\b.{{0,40}}\b{MUSIC}", re.I)
BOX = re.compile(r"\b(?:послуша|включ|постав|выключ)\w*|\b(?:listen|turn o[nf]+|put on)\b", re.I)  # that is for the radio or the music box
STYLE = (("dnb", r"драм.?н?.?бейс|днб\b|drum.?(?:and|n|&).?bass|\bdnb\b|джангл|jungle"), ("techno", r"техно|techno|рейв|rave"), ("hiphop", r"хип.?хоп|hip.?hop|рэп|\bрап\b|\brap\b|трэп|\btrap\b|бит.?мейк|beat.?mak"),
         ("piano", r"пианин|фортепиан|роял|piano"), ("8bit", r"8.?бит|восьмибит|8.?bit|чиптюн|chiptune|приставк|денди"), ("chill", r"чилл|chill|спокойн|лоу.?фай|lo.?fi|расслаб|тих\w+ музык|груст|calm|relax|\bsad\b"), ("club", r"клуб|club|хаус|house|качал|танц|dance|дискот|disco"))


def wanted(text):
    """Whether these words ask for music made by her, and not for a song from her box."""
    return bool(WANTED.search(text or "") or WISH.search(text or "") and not BOX.search(text))


def style(text):
    return next((s for s, r in STYLE if re.search(r, text or "", re.I)), "club")


def _env(n, attack, fall):
    t = np.arange(n) / RATE
    return np.minimum(1, t / attack) * np.exp(-t * fall) * np.minimum(1, (n - np.arange(n)) / (.004 * RATE))


def _hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def _soft(x, k):
    """Takes the sharpness off: a running mean over k samples."""
    return np.convolve(x, np.ones(k) / k, "same")


def _saw(f, n, top=12):
    t = np.arange(n) / RATE
    return sum(np.sin(2 * np.pi * f * k * t + k) / k for k in range(1, top + 1) if f * k < 14000)


def _voice(kind, m, seconds):
    n, f = int(seconds * RATE), _hz(m)
    t = np.arange(n) / RATE
    if kind in ("piano", "keys"):  # the overtones of a struck string die the sooner the higher they are
        few = 7 if kind == "piano" else 3
        return sum(np.sin(2 * np.pi * f * k * (1 + .0004 * k * k) ** .5 * t) * np.exp(-t * (1.1 + .9 * k)) / k ** 1.3 for k in range(1, few + 1) if f * k < 14000) * _env(n, .003, .4)
    if kind == "chip":
        return np.sign(np.sin(2 * np.pi * f * t)) * .35 * _env(n, .002, 5)
    if kind == "stab":
        return _saw(f, n, 6) * .6 * _env(n, .002, 12)
    return (_saw(f * 1.004, n) + _saw(f * .996, n)) * .4 * _env(n, .006, 4)


def _kick(hard):
    t = np.arange(int(.32 * RATE)) / RATE
    return np.tanh((1 + hard) * np.sin(2 * np.pi * (47 * t + 8.5 * (1 - np.exp(-t * 30))))) * np.exp(-t * 10) * np.minimum(1, (.32 - t) / .01)


def compose(kind="club", seconds=USUAL, bpm=None, rng=None):
    """The track, one channel, not yet as loud as it may be: soundlab.py sees to that."""
    rng = rng or np.random.default_rng()
    usual, swing, kit, lead, ring = STYLES.get(kind, STYLES["club"])
    sixteenth = 60 / (bpm or usual) / 4
    bars = max(4, round(min(seconds, LONGEST) / (16 * sixteenth) / 4) * 4)
    while bars > 4 and bars * 16 * sixteenth > LONGEST:
        bars -= 4
    size = int((bars * 16 * sixteenth + 1.5) * RATE)
    drums, low, tune = np.zeros(size), np.zeros(size), np.zeros(size)

    def put(onto, x, bar, step, g=1.):
        i = int((bar * 16 + step + (swing * 2 if step % 4 == 2 else 0)) * sixteenth * RATE)
        x = x[:max(0, size - i)]
        onto[i:i + len(x)] += x * g
    key, chords = int(rng.integers(45, 53)), CHORDS[rng.integers(len(CHORDS))]
    note = lambda step, up=0: key + MINOR[step % 7] + 12 * (step // 7 + up)
    hiss = lambda s, fall: np.diff(rng.normal(size=int(s * RATE) + 1)) * _env(int(s * RATE), .001, fall)
    kick, clap, hat, wide = _kick(kit in ("techno", "house")), _soft(hiss(.2, 24), 2) * .9 + np.sin(2 * np.pi * 190 * np.arange(int(.2 * RATE)) / RATE) * _env(int(.2 * RATE), .001, 30) * .5, hiss(.05, 90) * .22, hiss(.18, 18) * .2
    # one phrase of two bars that comes back: that is what makes a tune of notes
    steps = sorted({0, *(int(s) for s in rng.choice(np.arange(2, 32, 2), 9 if lead != "piano" else 11, replace=False))})
    phrase = [(s, int(rng.choice((0, 2, 4, 4, 6, 7, 9)))) for s in steps]
    kicks, claps, hats, opens = DRUMS[kit]
    quarter = bars // 4
    for bar in range(bars):
        part_, root = min(3, bar // quarter), chords[bar % 4]  # beginning, everything, a break without drums, everything again
        full, last = part_ in (1, 3) or bars == 4, bar % quarter == quarter - 1
        if kit:
            for s in kicks if full or part_ == 0 else ():
                put(drums, kick, bar, s, 1.)
            for s in claps if full else ():
                put(drums, clap, bar, s, .5)
            for s in hats if part_ != 2 or last else ():
                put(drums, hat, bar, s, 1. if s % 4 else .6)
            for s in opens if full else ():
                put(drums, wide, bar, s)
            if last and not full:  # a roll leads into what follows
                for s in range(8, 16):
                    put(drums, clap, bar, s, .08 + .05 * (s - 8))
        for s in BASS[kit] if part_ != 2 or not kit else ():
            f, n = _hz(note(root, -1)), int(max(ring, sixteenth) * RATE)
            put(low, np.tanh(2 * np.sin(2 * np.pi * f * np.arange(n) / RATE) + .5 * np.sin(4 * np.pi * f * np.arange(n) / RATE)) * _env(n, .004, 2.5), bar, s, .42)
        chord = (root, root + 2, root + 4)
        for s in ((2, 6, 10, 14) if kit in ("house", "techno") else (0, 4, 8, 12) if kit == "chip" else (0, 8)):  # the chords
            for c in chord:
                put(tune, _voice(lead, note(c, 1), .3 if kit in ("house", "techno", "chip") else 1.6), bar, s, .13 if part_ else .09)
        if part_ or not kit:  # the tune
            for s, c in phrase:
                if s // 16 == bar % 2:
                    put(tune, _voice(lead, note(root + c, 2), .45 if lead in ("saw", "stab", "chip") else 1.4), bar, s % 16, .2)
    put(drums, kick, bars, 0, 1. if kit else 0)
    for c in (0, 2, 4, 7):
        put(tune, _voice("piano" if lead == "piano" else "keys", note(c, 1), 1.4), bars, 0, .2)
    if kit in ("house", "techno"):  # the kick pushes everything else aside: that is the pumping of a club
        at = (np.arange(size) / RATE / (4 * sixteenth)) % 1
        pump = np.minimum(1, .25 + 1.2 * at)
        low, tune = low * pump, tune * pump
    wet = tune.copy()
    for i in range(1, 4):  # an echo in time with the music
        d = int(3 * sixteenth * RATE) * i
        wet[d:] += tune[:-d] * .32 ** i
    x = np.tanh(1.1 * (drums * .8 + low + _soft(wet, 2) * (1.9 if kit in ("house", "techno", "break", "chip") else 1.2)))
    x[-RATE:] *= np.linspace(1, 0, RATE) ** 1.5
    return x
