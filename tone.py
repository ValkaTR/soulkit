"""How something was said, and not only what: a voice that is flatter, slower, more drawn out, quieter or livelier than this person usually speaks. From that and the words her mind may guess that somebody is joking or being ironic.

Only what people have said to her anyway is measured, with the same button, and only numbers stay: no sound. Everybody is compared with themselves, for one person always speaks evenly and another always sings.
measure() turns a recording into numbers, Voices knows the usual ones of each person (tone.json of the character), and card() says in words what is unusual today. "tone" in the "features" of config.json switches it off."""
import json, math, os, pathlib, re, time, wave

import numpy as np

from trouble import trouble

FILE = "tone.json"
RATE, STEP, WIDE = 8000, .01, .04        # samples a second are enough for the melody of a voice; seconds between two looks, and how long one is
LOW, HIGH = 65, 420                       # Hz: from a deep voice to a child's
SURE = .55                                # how alike two waves have to be to count as a tone
LEARN, KEEP = 10, 60                      # after so many recordings she knows a voice; only about the last so many count, for a cold passes
SHORT = .5                                # seconds of tone: less says nothing
ODD, VERY, IRONIC = 1.1, 2.0, 1.35        # so many usual deviations away from the usual; how far a voice has to hang before praise in it sounds like irony
# the least deviation that is worth a word: someone who always speaks the same way would otherwise be "unusual" at every breath
LEAST = {"lively": .5, "pace": 1.2, "drawn": .07, "loud": 2.0, "high": .8}


def sound(wav):
    """(the samples at RATE, mono)"""
    with wave.open(str(wav), "rb") as f:
        rate, n, wide = f.getframerate(), f.getnchannels(), f.getsampwidth()
        if wide != 2:
            raise ValueError("16 bit only")
        x = np.frombuffer(f.readframes(f.getnframes()), "<i2").reshape(-1, n).mean(1) / 32768
    k = max(1, rate // RATE)
    if k > 1:  # an average over k samples is filter enough for the melody
        x = np.convolve(x, np.ones(k) / k, "same")[::k]
    return x, rate / k


def melody(x, rate):
    """For every STEP: (Hz or 0, loudness in dB)."""
    w, s = int(WIDE * rate), int(STEP * rate)
    if len(x) < w * 3:
        return np.zeros(0), np.zeros(0)
    n = (len(x) - w) // s + 1
    parts = np.lib.stride_tricks.sliding_window_view(x, w)[::s][:n]
    parts = parts - parts.mean(1, keepdims=True)
    loud = 10 * np.log10((parts ** 2).mean(1) + 1e-10)
    size = 2 ** math.ceil(math.log2(2 * w))
    win = np.hanning(w)
    auto = lambda y: np.fft.irfft(np.abs(np.fft.rfft(y, size)) ** 2)[..., :w]
    a = auto(parts * win) / np.maximum(auto(win), 1e-6)  # so that long waves are not worth less than short ones
    a = a / np.maximum(a[:, :1], 1e-12)
    lo, hi = int(rate / HIGH), min(int(rate / LOW), int(w * .75))
    part = a[:, lo:hi]
    best = part.max(1)
    first = (part > best[:, None] * .92).argmax(1)  # the shortest of the waves that fit: twice as long fits as well
    peak = np.array([lo + f + int(np.argmax(p[f:f + 6])) for f, p in zip(first, part)])
    floor = np.percentile(loud, 95) - 28
    return np.where((best > SURE) & (loud > floor), rate / peak, 0.0), loud


def measure(wav, text=""):
    """{"high": semitones, "lively": how far the melody goes, "pace": letters a second, "drawn": the longest sounds that hold their tone, "loud": dB, "tone": seconds of it}, or None: too short, or no voice."""
    try:
        x, rate = sound(wav)
        hz, loud = melody(x, rate)
    except (OSError, EOFError, ValueError, wave.Error) as e:
        trouble("интонация, запись не прочиталась:", e, 600)
        return None
    on = hz > 0
    if on.sum() * STEP < SHORT:
        return None
    semi = 12 * np.log2(hz[on] / 100)
    mid = np.median(semi)
    good = np.abs(semi - mid) < 11  # an octave away is a mistake of the measuring
    semi = semi[good]
    runs, run, was = [], 0, 0  # sounds that hold their tone
    for f in hz:
        if f and was and abs(12 * math.log2(f / was)) < .6:
            run += 1
        else:
            runs.append(run)
            run = 0
        was = f
    runs = sorted((r * STEP for r in (*runs, run) if r), reverse=True)
    heard = np.flatnonzero(on)
    letters = len(re.findall(r"\w", text))
    lasts = max(float(heard[-1] - heard[0] + 1) * STEP, .3)
    return {"high": round(float(np.median(semi)), 2), "lively": round(float(np.percentile(semi, 90) - np.percentile(semi, 10)), 2), "pace": round(letters / lasts, 2) if letters else None,
            "drawn": round(float(np.mean(runs[:3])), 3) if runs else 0.0, "loud": round(float(np.median(loud[on])), 1), "tone": round(float(on.sum() * STEP), 2)}


# --- what is usual for whom

KINDS = "high", "lively", "pace", "drawn", "loud"
# praise and agreement: said with a dull voice they often mean the opposite
PRAISE = re.compile(r"\b(?:молод(?:ец|цы|чина)|умни(?:ца|к|чка)|постарал\w+|гени(?:й|ально|альный|альная)|отлич(?:но|ный|ная|ная работа)|прекрасно|замечательно|великолепно|чудесно|супер|класс(?:но)?|круто|здорово|браво|шикарно|восхитительно|"
                    r"конечно|разумеется|ну да|ага|спасибо|как мило|очень (?:смешно|умно|полезно|интересно)|вот это да|лучше некуда|красавчик|мастер|"
                    r"great|awesome|wonderful|brilliant|genius|perfect|amazing|fantastic|lovely|nice|well done|good job|bravo|congratulations|thanks a lot|of course|sure|yeah right|oh really|how (?:nice|sweet|clever)|very (?:funny|clever|helpful))\b", re.I)
NOT = re.compile(r"\bне (?:очень |так уж )?(?:молодец|отлично|прекрасно|супер|круто|здорово|классно|смешно)|\bnot (?:so |very )?(?:great|nice|funny|good|perfect)", re.I)
# who is struck speaks quietly and draws the words out as well, and means every one of them: only the words tell it from irony
AWE = re.compile(r"\b(?:охрен\w+|офиг\w+|обалд\w+|охуе\w+|ничего себе|вау|ух ты|с ума сойти|потряса\w+|wow|whoa|omg|holy|blown away|speechless)\b", re.I)
# words from the heart: many say them low and slowly, just like irony, so here the words decide. Who is mocked with them gets a sincere answer, and that is no harm
HEART = re.compile(r"\b(?:рад\w* за (?:тебя|вас)|(?:тебя|вас)[^.!?]{0,20} люблю|люблю (?:тебя|вас)|обожаю (?:тебя|вас)|нравишься|горжусь|обнимаю|скучал\w*|соскучил\w*|(?:ты|вы)[^.!?,]{0,20} (?:хорош|добр|мил|чудесн|замечательн|славн)\w*|мне (?:очень |так |стало |от \w+ \w+ стало )*(?:приятно|нравится)|спасибо (?:тебе|вам|большое|огромное)|от души|дорогой мой|родной|(?:happy|glad|proud) (?:for|of) you|love you|like you|hug you|miss(?:ed)? you|you(?:'re| are)[^.!?,]{0,25}\b(?:good|kind|sweet|dear|lovely|wonderful)|thank you (?:so|very) much|dear friend|from the heart)\b", re.I)
COLD = re.compile(r"\bне (?:\w+ )?(?:люблю|обожаю|нрав\w+|рад\w*|хорош\w*|добр\w*|мил\w*|приятно|горжусь|скучал\w*)|\b(?:not|don't|never) ", re.I)
IRONY = "Человек сказал похвалу или согласие, а голос у него {how}. Возможно, это ирония: человек может думать обратное тому, что говорит, или подшучивать. Это только догадка: реши по разговору. Если это дружеская подколка, отвечай на то, что он имел в виду, с юмором и самоиронией: например, на такое «молодец» после промаха признай промах с шуткой. Если же язвят зло, чтобы задеть, не оправдывайся и не язви в ответ: ответь коротко, спокойно и искренне, с достоинством. Твоя цена не зависит от чужой насмешки, а честный ответ на неё сильнее колкости."
DULL = "Голос у человека {how}. Может быть, усталость, досада или невесёлое настроение, а может, и ничего. Не ставь диагнозов, просто учти."
WARM = "\n\n## Как это сказано\nЭти слова человек сказал тебе тепло и от души, без насмешки: он рад за тебя и хорошо к тебе относится. Ответь так же тепло и по-доброму, своими словами.\n"
BRIGHT = "Голос у человека {how}: похоже, он оживлён или в восторге."
QUIETLY = " Про голос и эту заметку сама не заговаривай; спросят, расскажи честно.\n"
HEAD = "\n\n## Как это сказано\nПрограмма сравнила голос с обычным голосом этого же человека. "
WORDS = {("high", -1): "ниже обычного", ("high", 1): "выше обычного", ("lively", -1): "ровный, почти без мелодии", ("lively", 1): "певучий, живее обычного", ("pace", -1): "медленнее обычного", ("pace", 1): "быстрее обычного",
         ("drawn", 1): "слова растянуты", ("loud", -1): "тише обычного", ("loud", 1): "громче обычного"}


class Voices:
    def __init__(self, home):
        self.file = pathlib.Path(home) / FILE

    def load(self):
        try:
            d = json.loads(self.file.read_text())
            return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return {}

    def save(self, d):
        tmp = self.file.with_suffix(".tmp")
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            json.dump(d, f)
        os.replace(tmp, self.file)

    def forget(self, key):
        d = self.load()
        if d.pop(key, None) is not None:
            self.save(d)

    def learn(self, key, m):
        """One more recording of this person. Returns how it differs from the usual, {kind: deviations}, or None while she does not know the voice yet."""
        if not key or not m:
            return None
        d = self.load()
        had, now = d.get(key, []), [m.get(k) for k in KINDS]
        self.save({**d, key: [*had, now][-KEEP:]})
        if len(had) < LEARN:
            return None
        out = {}
        for i, k in enumerate(KINDS):
            those = [x[i] for x in had if x[i] is not None]
            if now[i] is None or len(those) < LEARN:
                continue
            mid = float(np.median(those))
            out[k] = (now[i] - mid) / max(float(np.median(np.abs(np.array(those) - mid))) * 1.48, LEAST[k])
        return out


def dull(z):
    """How much a voice hangs: lower, flatter, slower, more drawn out and quieter than usual, all in one number. One of them alone means little."""
    get = lambda k: max(-2.5, min(2.5, z.get(k, 0)))
    return (-get("high") - get("lively") - get("pace") + get("drawn") - .6 * get("loud")) / 2.1


def guess(z, text):
    """("irony" | "warm" | "dull" | "bright" | "", the words for what is unusual)"""
    if not z:
        return "", ""
    heart = bool(HEART.search(text)) and not COLD.search(text)
    praise, hangs = bool(PRAISE.search(text)) and not (heart or NOT.search(text) or AWE.search(text)), dull(z)
    odd = sorted((k for k in z if abs(z[k]) >= (.65 if praise and hangs > IRONIC else ODD) and (k, 1 if z[k] > 0 else -1) in WORDS), key=lambda k: -abs(z[k]))
    fits = [k for k in odd if ((z[k] > 0) == (k == "drawn")) == (hangs > 0)] if abs(hangs) > ODD else odd
    how = ", ".join(WORDS[k, 1 if z[k] > 0 else -1] for k in fits[:3])
    if not how:
        return "", ""
    if heart and (hangs > .9 or z.get("high", 0) < -ODD):
        return "warm", how
    if praise and (hangs > IRONIC or z.get("drawn", 0) > VERY and z.get("pace", 0) < 0):
        return "irony", how
    # who thinks while speaking is slow and draws the words out, and is not sad; and every question sings
    low = sum(z.get(k, 0) < -.8 for k in ("high", "lively", "loud"))
    return ("dull" if hangs > 1.5 and low > 1 and not (heart or AWE.search(text)) else "bright" if hangs < -1.7 and z.get("lively", 0) > ODD and "?" not in text else ""), how


def card(z, text):
    """For the mind, and for the console: (what it reads, what stands there). Mostly nothing."""
    kind, how = guess(z, text)
    if not kind:
        return "", ""
    if kind == "warm":  # a small mind that reads of a low voice offers its condolences
        return WARM, "тепло" + ": " + how
    return HEAD + {"irony": IRONY, "dull": DULL, "bright": BRIGHT}[kind].format(how=how) + QUIETLY, {"irony": "похоже на иронию", "dull": "невесело", "bright": "оживлённо"}[kind] + ": " + how
