"""Checks without Resonite the subtitles of a chirp: the words come from the sound itself, light up in time, and the checksum tells the truth."""
import standin
import pathlib, re, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np
import captions as C, player, squeak, synth

bare = lambda t: re.sub(r"<[^>]*>", "", t)
text = "Нет, обновление фигня! Мяу. Лучше бы сыра насыпали, честное слово, два мешка, и ещё один про запас."
assert C.chirps({"parts": [{"kind": "squeak", "text": "x"}]}) and not C.chirps({"parts": [{"kind": "sine"}]}) and not C.chirps(None)
for t in (text, "Раз", "ʕ•ᴥ•ʔ да нет", "слово слово слово"):
    x = squeak.say(t); assert abs(C.ends(t) - len(x) / synth.RATE) < .09, (t, C.ends(t), len(x) / synth.RATE)
    assert " ".join(w for s in C.rows(t) for _, w, _ in s) == t and all(t[a:a + len(w)] == w for s in C.rows(t) for a, w, _ in s)
    for s in np.arange(0, C.ends(t), .2): f = C.frame(t, s); assert all(len(l) <= C.ROW for l in bare(f).split("\n")) and f.count("\n") < C.ROWS and f.count(C.SINGS) <= 1
assert C.SUNG not in C.frame(text, 0) and C.COMING not in C.frame(text, C.ends(text)) and bare(C.frame(text, 0)).startswith("Нет,") and "запас" in C.frame(text, 99) and "Нет" not in C.frame(text, 99)
assert bare(C.verdict(0xBEEF, 0xBEEF)) == "CRC 0xBEEF = 0xBEEF  сошлось" and bare(C.verdict(0xF, 0xBEEF, "en")) == "CRC 0x000F ≠ 0xBEEF  NO match"
assert "<b" not in C.whole("a <b> c") and len(C.whole("м" * 20 + " " + "я" * 139).split("\n")) <= 4

class World:
    def __init__(self): self.set_ = []
    def call(self, tool, **a):
        if tool == "bulk_build": self.y = a["spec"]["slots"][0]["position"]["y"]; return {"ids": {k: k for k in ("strip", "text", "sum", "back_r", "back_m")}}
        return {"url": "local://x"}
    def set(self, id, **m): self.set_.append((id, m))
with tempfile.TemporaryDirectory() as d:
    good, bad = pathlib.Path(d) / "a.wav", pathlib.Path(d) / "b.wav"
    x = squeak.say("Мяу"); synth.save(x, good); y = x.copy(); n = round(synth.RATE * squeak.LONG); a = n * (len(squeak.CALL) + 4); y[a:a + n] = x[:n]; synth.save(y, bad)
    for file, fine in ((good, True), (bad, False)):
        w = World(); p = {"id": "P", "level": 0}; s = C.hung(w, p, file, "x_ru"); assert s and w.y < 0 and (s.counted == s.came) is fine and p["captions"] is s, file
        s.run(lambda: True); last = w.set_[-1]; assert last[0] == "sum" and ("НЕ" not in last[1]["Text"]) is fine and not any(i == "sum" for i, _ in w.set_[:-1]), "only when the last tone is out"
        assert (bare(w.set_[-2][1]["Text"]) == "Мяу") is fine and C.hung(w, p, file, "x_ru") is s
    w = World(); C.hung(w, {"id": "P", "level": 1}, good, "x_en"); assert w.y > 0
    synth.save(synth.tone("sine", 440, 1), good); assert C.hung(World(), {"id": "P", "level": 0}, good, "x_ru") is None
print("ok")
