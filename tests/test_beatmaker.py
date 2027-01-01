"""Checks the music she makes herself: when it is meant, that every style is a track with drums and a tune and not too loud, and that no two are the same."""
import standin
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np
import beatmaker as B, soundlab as L, synth, wakes

for text, style in (("Напипши свой собственный трек", "club"), ("Я хочу что бы ты написла свой собственный музыкальный трек как быжто ты бит мейкер", "hiphop"), ("сгененрируй звуки пианино", "piano"),
                    ("напиши нормальный рек что бы качал в клубе", "club"), ("write me a techno track", "techno"), ("сочини что-нибудь спокойное, музыку", "chill"), ("напиши трек, хочу послушать", "club")):
    assert B.wanted(text) and B.style(text) == style and L.wanted(text) and wakes.HINTS["sounds"].search(text), (text, B.style(text))
for text in ("включи музыку", "хочу послушать музыку", "не пиши трек", "сколько бит в байте", "сделай больше", "давай включим музыку", "расскажи о музыке", ""):
    assert not B.wanted(text), text
power = lambda x, a, b: float((abs(np.fft.rfft(x)) ** 2)[(f := np.fft.rfftfreq(len(x), 1 / synth.RATE)) >= a][:int((b - a) * len(x) / synth.RATE)].sum())
for s in B.STYLES:
    x, told = L.built({"parts": [{"kind": "track", "style": s}]}, None, np.random.default_rng(1))
    assert 20 < len(x) / synth.RATE < 40 and s in told and .08 < np.sqrt(np.mean(x ** 2)) < .21 and abs(x).max() < 1 and np.isfinite(x).all(), (s, told)
    assert power(x, 30, 250) > 0 and power(x, 300, 3000) > .02 * power(x, 30, 250), s
assert len(L.built({"parts": [{"kind": "track", "style": "dnb", "seconds": 170}]}, None, np.random.default_rng(1))[0]) < 95 * synth.RATE
a, b = (B.compose("club", rng=np.random.default_rng(n)) for n in (1, 2)); assert len(a) == len(b) and abs(a - b).max() > .1
assert "hiphop" in L.built({"parts": [{"kind": "track", "text": "рэп"}]}, None)[1]
