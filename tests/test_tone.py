"""How something is said: tone.py measures a voice, knows the usual one of a person, and guesses at irony. The voices are made here, no model."""
import standin
import json, pathlib, sys, tempfile, types, wave
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np
import features, mind, tone

D, R = pathlib.Path(tempfile.mkdtemp()), 48000
def voice(high=120, swing=4, syllables=8, each=.12, loud=.2, rate=R, name="v.wav"):
    """A buzzing voice: syllables on a melody that goes up and down by so many semitones."""
    out, ph = [], 0
    for i in range(syllables):
        n = int(each * rate); f = high * 2 ** ((swing * np.sin(i * 1.9) + np.linspace(-.5, .5, n) * min(1, swing)) / 12); p = ph + np.cumsum(2 * np.pi * f / rate); ph = p[-1]
        out += [sum(np.sin(k * p) / k for k in range(1, 7)) * np.hanning(n) ** .3 * loud, np.zeros(int(.04 * rate))]
    x = np.concatenate(out); x += np.random.default_rng(1).normal(0, .001, len(x))
    with wave.open(str(D / name), "wb") as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(rate); f.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    return D / name
TEXT = "обычная фраза тут"
m = tone.measure(voice(), TEXT); assert abs(m["high"] - 12 * np.log2(1.2)) < 1.5 and m["pace"] > 5, m
low, slow, flat, quiet, child = (tone.measure(voice(**k), TEXT) for k in (dict(high=95), dict(each=.4), dict(swing=.3), dict(loud=.05), dict(high=260)))
assert low["high"] < m["high"] - 2 < child["high"] - 8 and slow["pace"] < m["pace"] / 2 and slow["drawn"] > m["drawn"] * 1.5 and flat["lively"] < m["lively"] / 2 and quiet["loud"] < m["loud"] - 8, (m, low, slow, flat, quiet, child)
assert abs(tone.measure(voice(rate=16000), TEXT)["high"] - m["high"]) < .5 and json.loads(json.dumps(m)) == m
with wave.open(str(D / "n.wav"), "wb") as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(R); f.writeframes((np.random.default_rng(2).normal(0, 900, R * 2)).astype("<i2").tobytes())
assert tone.measure(D / "n.wav", TEXT) is None, "noise is no voice"; assert tone.measure(voice(syllables=2), "да") is None, "too short"
(D / "bad.wav").write_bytes(b"x"); assert tone.measure(D / "bad.wav") is None

v, rng = tone.Voices(D), np.random.default_rng(3)
usual = lambda: {"high": 4 + rng.normal(0, 1), "lively": 8 + rng.normal(0, 1.5), "pace": 11 + rng.normal(0, 2), "drawn": .22 + rng.normal(0, .05), "loud": -24 + rng.normal(0, 2)}
assert all(v.learn("U-A", usual()) is None for _ in range(tone.LEARN)) and v.learn("U-A", usual()) is not None and (D / "tone.json").stat().st_mode & 0o777 == 0o600
for _ in range(80): v.learn("U-A", usual())
assert len(v.load()["U-A"]) == tone.KEEP and v.learn("", usual()) is None and v.learn("U-A", None) is None
hangs, sings = {"high": 1.5, "lively": 5, "pace": 5, "drawn": .4, "loud": -28}, {"high": 6, "lively": 15, "pace": 14, "drawn": .2, "loud": -19}
z = v.learn("U-A", hangs); says, short = tone.card(z, "Ладно, ты постарался."); assert "ирония" in says and "догадка" in says and short.startswith("похоже на иронию") and "медленнее" in short, (z, short)
for t in ("Ну да, конечно.", "Гениально.", "oh great, well done"): assert tone.card(z, t)[1].startswith("похоже на иронию"), t
assert tone.card(z, "Охренеть. Это очень круто.") == ("", ""), "he was struck, and meant it"
for t in ("Он опять у меня.", "Это было не очень смешно."): assert tone.card(z, t)[1].startswith("невесело"), t
z = v.learn("U-A", sings); assert tone.card(z, "Гениально!")[1].startswith("оживлённо"), "real praise sings"
assert tone.card({k: .3 for k in tone.KINDS}, "Молодец!") == ("", "") and tone.card(None, "Молодец!") == ("", "")
usually = [tone.card(v.learn("U-B", usual()), "Молодец, отлично!")[1] for _ in range(60)]; assert sum(x.startswith("похоже") for x in usually) < 9, usually
slow = {"high": .2, "lively": .1, "pace": -2, "drawn": 2.5, "loud": -.2}; assert tone.card(slow, "Начерти мне, пожалуйста, график, ну, трёхфазной сети")[1] == "", "who thinks while speaking is not sad"
sing = {"high": 2, "lively": 2.4, "pace": .5, "drawn": 0, "loud": 1}; assert tone.card(sing, "Как это по-эстонски?") == ("", "") and tone.card(sing, "Вот это да!")[1].startswith("оживлённо"), "every question sings"
kind = {"high": -3.2, "lively": -.7, "pace": -1.2, "drawn": -1.3, "loud": -.5}
for t in ("Здорово. И я рад за тебя.", "Ты хороший экзаменатор, молодец.", "Я тебя тоже люблю, правда.", "I am so proud of you"): says, short = tone.card(kind, t); assert short.startswith("тепло") and "от души" in says, (t, short)
for t in ("Ладно, ты постарался.", "Ну да, конечно, научился."): assert tone.card({**kind, "drawn": 2}, t)[1].startswith("похоже на иронию"), t
assert not tone.card(kind, "Ты мне не нравишься.")[1].startswith("тепло") and tone.card({k: 0 for k in tone.KINDS}, "Я рад за тебя.") == ("", "")
v.forget("U-A"); assert list(v.load()) == ["U-B"]

# in her mind: not in a game, not when somebody is unwell, and never in the way of an answer
isk = types.SimpleNamespace(voices=v, can=lambda n: n == "tone")
says = lambda voice_, story=None, hurts=False: next(c for c in vars(mind).values() if isinstance(c, type) and hasattr(c, "sounds")).sounds(isk, "U-B", voice_, "Ладно, ты постарался.", story, hurts)
assert "ирония" in says({"tone": hangs}) and says({}) == "" and not says({"tone": hangs}, story={"x": 1}) and not says({"tone": hangs}, hurts=True) and says({"tone": {"high": "?"}}) == ""
assert features.on({}, "tone") and not features.on({"features": {"tone": False}}, "tone")
print("TONE OK")
