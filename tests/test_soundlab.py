"""Checks her sound workshop without a model and without Resonite: the sounds are what was asked for and never too loud, a picture comes back out of SSTV and the spectrum, the tongue of the AIs can be read, her form is understood, and the sound plays after her answer."""
import standin
import contextlib, io, json, pathlib, subprocess, sys, tempfile, threading, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np
import live, mind, plate, showing, soundlab as L, squeak, synth as S, tongue, wakes
E = tongue.family("en").soundlab
rng = np.random.default_rng(1)
rms = lambda x: float(np.sqrt(np.mean(x ** 2)))
def strongest(x): return float(np.fft.rfftfreq(len(x), 1 / S.RATE)[abs(np.fft.rfft(x * np.hanning(len(x)))).argmax()])

# --- waves and noises
for k in L.WAVES:
    x = S.tone(k, 1000, 1); assert len(x) == S.RATE and abs(strongest(x) - 1000) < 2 and abs(rms(x) - S.LOUD) < .01 and x[0] == x[-1] == 0, k
    f, p = np.fft.rfftfreq(len(x), 1 / S.RATE), abs(np.fft.rfft(x * np.hanning(len(x))))
    assert p[abs(f / 1000 - np.round(f / 1000)) > .03].max() < p.max() / 1000, (k, "tones that do not belong to it")
x = S.tone("sine", 200, 2, 2000); assert strongest(x[:9600]) < 300 and strongest(x[-9600:]) > 1600
halves = lambda x: [float((abs(np.fft.rfft(x)) ** 2)[a:b].sum()) for a, b in ((200, 2000), (2000, 20000))]
w, p, b = (halves(S.noise(c, 1, rng)) for c in L.NOISES); assert w[1] > 5 * w[0] and .5 < p[1] / p[0] < 2 and b[0] > 4 * b[1]
assert rms(S.tone("sine", 15000, 1)) < .5 * S.LOUD
for loud in (np.ones(S.RATE), 50 * S.tone("square", 3000, 1), S.tone("square", 900, 2) + S.tone("saw", 905, 2) + S.noise("white", 2, rng)): y = S.finish(loud); assert abs(y).max() <= S.ROOF + 1e-9 and rms(y) < .21
assert round(S.pitch("A4")) == round(S.pitch("ля")) == 440 and round(S.pitch("C5")) == 523 and round(S.pitch("F#4")) == 370 and S.pitch("-") == 0 and S.pitch("X9") is None
assert abs(len(S.keyed("паris", 700)) / S.RATE - 50 * 1.2 / 18) < .1 and not len(S.keyed("☃", 700)) and len(S.dialled("112"))

# --- a picture by SSTV, received again
g = np.zeros((240, 320, 3), np.uint8); g[:, :160] = 255, 128, 0; g[:, 160:] = 0, 64, 200
def received(x):
    X = np.fft.fft(x); X[len(x) // 2:] = 0; a = np.fft.ifft(2 * X); f = np.angle(a[1:] * a[:-1].conj()) * S.RATE / 2 / np.pi
    return f
f = received(S.sstv(g)); at = lambda s: float(np.median(f[round(s * S.RATE) - 20:round(s * S.RATE) + 20]))
assert abs(at(.1) - 1900) < 5 and abs(at(.625) - 1200) < 5 and [at(.64 + .03 * (i + .5)) < 1200 for i in range(8)] == [False, False, False, True, False, False, False, True], "VIS 8, even parity"
line = .91 + .15 * 100; lum = lambda s: (at(line + s) - 1500) / 800 * 255
assert abs(at(line + .004) - 1200) < 8 and abs(lum(.034) - (16 + (65.738 * 255 + 129.057 * 128) / 256)) < 4 and abs(lum(.078) - (16 + (129.057 * 64 + 25.064 * 200) / 256)) < 4
assert abs(len(f) / S.RATE - 36.91) < .01 and abs(len(S.sstv(np.zeros((256, 320, 3), np.uint8), "martin1")) / S.RATE - 115.2) < .1

# --- a picture in the spectrum: bright above, dark below, then the other way round
p = np.zeros((20, 50)); p[:10, :25] = 1; p[10:, 25:] = 1; x = S.painted(p); middle = (600 * 12000) ** .5
assert len(x) == 2 * S.RATE
for part, above in ((x[4800:43200], True), (x[52800:91200], False)):
    f, a = np.fft.rfftfreq(len(part), 1 / S.RATE), abs(np.fft.rfft(part * np.hanning(len(part))))
    up, down = a[(f > middle * 1.1) & (f < 11000)].max(), a[(f > 650) & (f < middle / 1.1)].max(); assert up > 100 * down if above else down > 100 * up

# --- the tongue of the AIs
for text in ("Привет, брат! Сыр под ёлкой.", "Hello 73", "Tere, öö! Õun 🐭"):
    z = np.concatenate([np.zeros(9999), squeak.say(text), np.zeros(4000), squeak.say("ещё"), np.zeros(999)])[::3]; assert squeak.read(z + rng.standard_normal(len(z)) * .03) == [text, "ещё"], text
assert squeak.read(rng.standard_normal(16000 * 20)) == [] == squeak.read(S.noise("pink", 5, rng)[::3]) and squeak.read(np.zeros(100)) == []
assert (squeak.LOW, squeak.STEP, squeak.LONG, bytes(a * 16 + b for a, b in zip(squeak.CALL[::2], squeak.CALL[1::2])).hex()) == (2000, 200, .04, "0f3c0f78") and squeak.packed("Мышь поймала радиоволну!").hex().startswith("1800ccfbf8fc20efee") and squeak.packed("The mouse caught a radio wave!").hex().startswith("1e00546865206d6f75"), "the README explains it so, for reading by eye"
broken = squeak.say("Привет")[::3].copy(); broken[8000:9500] = S.tone("sine", 3000, 1)[:1500]; assert squeak.read(broken) == [], "what did not arrive whole is not guessed"
r = {"seconds": 3, "heard": 3, "silent": True, "squeak": ["Привет"]}; assert "искинов" in plate.told(r) and "«Привет»" in plate.told(r) and "искинов" not in plate.told({**r, "squeak": []})

# --- her form
build = lambda *parts, **k: L.built({"parts": list(parts), **k}, None, rng)
x, told = build({"kind": "pink", "seconds": 1}, {"kind": "square", "hz": "1 кГц", "seconds": "500 мс"}, {"kind": "sine", "seconds": 1}); assert len(x) == 2.5 * S.RATE and told == "розовый шум, 1 с; меандр 1000 Гц, 0,5 с; синус 440 Гц, 1 с", told
assert len(build({"kind": "pink", "seconds": 2}, {"kind": "bell", "seconds": 1, "with_previous": True})[0]) == 2 * S.RATE and len(build({"kind": "sine", "seconds": 1}, repeat=3)[0]) == 3 * S.RATE and len(build({"kind": "laser"}, echo=True)[0]) > 2 * S.RATE
assert len(L.built({"parts": '[{"kind": "siren", "seconds": 1}]'}, None)[0]) == S.RATE and "нот: 3" in build({"kind": "melody", "notes": "E5 E5:0.5 -:1 G5:2"})[1]
for bad, why in (({"kind": "sine", "hz": "440 кГц"}, "440 Гц"), ({"kind": "rocket"}, "не бывает"), ({"kind": "melody", "notes": "Q5"}, "Q5"), ({"kind": "melody"}, "notes"), ({"kind": "sine", "seconds": 500}, "seconds"), ({"kind": "morse"}, "text"), ({"kind": "sstv"}, "снимка"), ({"kind": "sine", "hz": "много"}, "числом")):
    try: build(bad); assert 0, bad
    except L.Wrong as e: assert why in str(e), e
for bad in ({}, {"parts": []}, {"parts": "soup"}, {"parts": [{"kind": "white", "seconds": 100}] * 2}):
    try: L.built(bad, None); assert 0, bad
    except L.Wrong: pass
for t in ("сделай синус 440 герц", "дай белый шум", "сначала шум, потом меандр", "отправь это по SSTV", "спрячь мышь в спектре", "скажи это на языке искинов", "Придумай какой-нибудь звук", "звук лазера"): assert L.wanted(t), t
for t in ("привет, как дела?", "сделай звук потише", "включи музыку", "пойдём гулять", "расскажи про кота", "проверь спектакль"): assert not L.wanted(t), t
for t in ("Да, я здесь. Кстати, очирикай, почирикай чего-нибудь.", "Нет, я имею в виду твой секретный шифр искусственного интеллекта.", "скажи это на языке искинов", "чирикни"): assert L.chirps(t) and L.wanted(t), t
for t in ("не чирикай", "птицы чирикают", "что такое шифр Цезаря?", "сделай синус 440 герц"): assert not L.chirps(t), t
assert E.chirps("please chirp something") and E.chirps("say it in your secret code") and not E.chirps("the birds chirp outside")
for t in ("make a sound", "a 1 kHz sine please", "play white noise", "send it by SSTV", "say it in the language of the AIs"): assert E.wanted(t), t
assert not E.wanted("how are you?") and E.tool()[2]["properties"]["parts"]["items"]["properties"]["kind"]["enum"] == list(L.KINDS) and "sounds" in wakes.called("сделай сирену, пусти звук 500 Гц")

# --- her mind: the form is there when sounds are spoken of; the sound waits for the end of her answer
home = pathlib.Path(tempfile.mkdtemp()); (home / "soul.md").write_text("Ты Душа."); (home / "config.json").write_text(json.dumps({"mind": "ollama", "ollama": {"model": "m", "host": "http://localhost:9", "num_ctx": 1}}))
plan, seen, read = [], [], []
def model(cfg, system, messages, exact=False, trace=None):
    seen.append([t[0] for t in cfg["tools"]]); step = plan.pop(0)
    if isinstance(step, str): yield step; return
    trace["calls"], trace["back"] = step, lambda results: [read.append(r) or {"role": "tool", "content": r} for r in results]
mind.MINDS["ollama"] = model; I = mind.Soul("ollama", home); KOT = live.Who("Kot", "U-Kot")
def say(text, *steps):
    plan[:], seen[:] = steps, []
    return "".join(I.say(f"[вс, Kot] {text}", KOT)).strip()
with contextlib.redirect_stdout(io.StringIO()):
    say("сделай звук", "Не могу."); assert L.NAME not in seen[0], "she is not in the world"
    I.easel = lambda *a: None
    say("Привет!", "Привет!"); say("Как дела?", "Хорошо."); assert L.NAME not in seen[0]
    assert say("Сделай синус 440 Гц", [(L.NAME, {"title": "Ля", "parts": [{"kind": "sine", "seconds": .2}]})], "Слушай!") == "Слушай!" and L.NAME in seen[0] and read[-1].startswith("Готово")
    made = I.lab.take(); assert made["title"] == "Ля" and made["file"].suffix in (".flac", ".wav") and made["file"].stat().st_mode & 0o77 == 0 and abs(made["seconds"] - .2) < .01 and I.lab.take() is None
    say("Ещё раз", [(L.NAME, {"again": True})], "Вот."); assert I.lab.take() == made
    assert "тайный" in I.lab.use({"parts": [{"kind": "sine"}]}, True, None) and I.lab.take() is None and L.Lab(tempfile.mkdtemp()).use({"again": True}, False, None).startswith("Ошибка")

# --- the journal: what, when, for whom, on which words; an old one comes back by number or by words, also when its file is gone
e = I.lab.entries()[0]; assert e["title"] == "Ля" and e["who"] == "Kot" and e["id"] == "U-Kot" and "440" in e["asked"] and "синус 440 Гц" in e["told"] and e["form"]["parts"] and e["n"] == 1 and I.lab.index.stat().st_mode & 0o77 == 0
J = L.Lab(tempfile.mkdtemp()); MILA = live.Who("Mila", "U-Mila")
with contextlib.redirect_stdout(io.StringIO()):
    J.make({"title": "Колокол на башне", "parts": [{"kind": "bell", "seconds": 1}]}, None, KOT, "сделай колокол"); J.make({"title": "Пират", "parts": [{"kind": "squeak", "text": "Йо-хо-хо"}]}, None, MILA, "прочирикай"); J.make({"title": "Долгий", "parts": [{"kind": "sine", "seconds": 20}]}, None, own=True)
    J.take(); assert [x["title"] for x in J.find("тот звук с колоколом")] == ["Колокол на башне"] and J.find("№2")[0]["title"] == "Пират" and J.find("где пиратский")[0]["n"] == 2 and not J.find("дракон") and len(J.entries()) == 3
    assert "Пират" in J.use({"old": "№2"}, False, None) and J.take()["title"] == "Пират" and J.use({"old": "дракон"}, False, None).startswith("Ошибка") and J.take() is None
    f = J.folder / J.entries()[0]["file"]; f.unlink(); assert "Колокол" in J.use({"old": "колокол"}, False, None) and J.take()["file"].exists(), "made anew from its form"
    n = J.note("повтори звук с колоколом"); assert "всего 3" in n and n.index("Колокол") < n.index("Долгий") and "Mila" in n and "прихоти" in n
    assert {J.whim()["title"] for _ in range(40)} == {"Колокол на башне", "Пират"}, "only short ones"
    J.write([{**x, **({"pictures": ["a.jpg"]} if x["title"] == "Пират" else {})} for x in J.read()]); J.may = lambda name: False; assert {J.whim()["title"] for _ in range(20)} == {"Колокол на башне"} and J.use({"old": "пират"}, False, None).startswith("Ошибка") and J.take() is None, "the picture in it has become a secret"
    (J.folder / "2027-01-01_060000_000.json").write_text('{"title": "Первый", "parts": [{"kind": "sine"}]}'); S.save(S.tone("sine", 440, 1), J.folder / "t.wav"); subprocess.run(["ffmpeg", "-v", "error", "-i", str(J.folder / "t.wav"), str(J.folder / "2027-01-01_060000_000.flac")], check=True)
    old = next(x for x in J.entries() if x["title"] == "Первый"); assert old["seconds"] == 1 and old["told"] == "sine" and not list(J.folder.glob("*.json")), "those from before the journal"
    J.forget("U-Mila"); assert "Пират" not in [x["title"] for x in J.entries()] and len(J.entries()) == 3
for t in ("вспомни какой-нибудь свой звук", "повтори тот звук", "прочирикай что-нибудь", "какие звуки ты делала?"): assert L.wanted(t), t
assert E.wanted("play that sound again") and E.wanted("which sounds have you made, remember that sound?")

# --- a whim in a quiet moment: an old sound, or a chirp of what she would have said
class Gal: sound, played, playing = None, [], staticmethod(lambda: False)
Gal.sing = lambda self, made, brief: self.played.append(made["title"])
X = object.__new__(live.Life); X.gallery, X.isk, out = Gal(), types.SimpleNamespace(lab=J, has=lambda k: True, people=types.SimpleNamespace(key=lambda w: "k", called=lambda *a: "Kot"), talk=[], keep=lambda: None, log=lambda *a, **k: None), []
X.isk.muse = lambda name: X.isk.talk.append({"message": "", "answer": "Сыр вкусный"}) or "Сыр вкусный"
X.setting = lambda n, u: u; X.busy = lambda: False; X.sociable = lambda: True; X.turn_to = lambda w: None; X.tell = lambda t, **k: out.append(t); X.bubble = lambda t, **k: out.append(t); dice, real = [], live.random.random
live.random.random = lambda: dice.pop(0)
with contextlib.redirect_stdout(io.StringIO()):
    dice[:] = [.9]; assert not X.whim(KOT, lambda: False) and not Gal.played
    dice[:] = [.1, .9]; assert X.whim(KOT, lambda: False) and Gal.played == ["Чирик!"] and out == ["Чирик-чирик!"] and "прочирикала" in X.isk.talk[-1]["message"] and J.entries()[-1]["own"] and "Сыр вкусный" in J.entries()[-1]["told"]
    dice[:] = [.1, .1]; assert X.whim(KOT, lambda: False) and len(Gal.played) == 2 and "вспомнился" in out[-1] and "старый звук" in X.isk.talk[-1]["message"]
live.random.random = real

# --- in the world: it plays, and what may be shown decides about pictures
class World:
    def __init__(self): self.calls = []
    def call(self, tool, world=True, **a):
        self.calls.append((tool, a))
        return {"ls": {"children": []}, "bulk_build": {"ids": {k: k for k in ("top", "clip", "player")}}, "reflect_get": {"value": True}}.get(tool, {"url": "local://x"})
w = World(); G = showing.Gallery(w, ("face", True), lambda: I); G.spot = lambda *a: ([0, 0, 0], [0, 0, 0, 1]); G.build = lambda *a, **k: w.calls.append(("build", a)) or {"top": "S1", "clip": "c", "player": "p"}
with contextlib.redirect_stdout(io.StringIO()):
    G.sing(made)
    for _ in range(60):
        if any(t == "call_method" for t, _ in w.calls): break
        time.sleep(.05)
    assert any(t == "call_method" and a["method"] == "Play" for t, a in w.calls) and any(t == "build" and "♪ Ля" in a for t, a in w.calls)
    G.learn(); assert G.sound and G.sound["title"] == "Ля", "it is not one of those she remembers, and still plays on"
    G.hush(); assert G.sound is None
may = [{"file": "a.jpg", "n": 1, "title": "Кот на крыше", "at": "x", "view": "", "message": ""}, {"file": "b.jpg", "n": 2, "title": "Ёлка", "at": "x", "view": "", "message": ""}]
G.pictures = lambda: may
assert G.one("№1")[1] == "Кот на крыше" and G.one("кот")[0].name == "a.jpg" and G.one("")[1] == "Ёлка" and G.one("№9") is None and G.one("дракон") is None
assert G.one("", {"file": "/x/c.jpg", "given": "мышь"}) == (pathlib.Path("/x/c.jpg"), "мышь") and G.one("", {"file": "/x/c.jpg", "private": True})[1] == "Ёлка"
if (L.HERE / "voice/.venv/bin/python").exists():  # Pillow lives there
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=64x48", "-frames:v", "1", str(home / "t.png")], check=True)
    find = lambda words: (home / "t.png", "тест")
    x, told = L.built({"parts": [{"kind": "spectrum", "picture": "тест"}, {"kind": "spectrum", "text": "МЫШЬ"}]}, find); assert "«тест»" in told and "«МЫШЬ»" in told and 15 < len(x) / S.RATE < 30, len(x) / S.RATE
    x, told = L.built({"parts": [{"kind": "sstv"}]}, find); assert "Robot 36" in told and abs(len(x) / S.RATE - 36.91) < .01
    f = home / "s.wav"; S.save(S.finish(squeak.say("Мышь мышу")), f); assert squeak.heard(f) == ["Мышь мышу"]
print("SOUNDLAB OK")
