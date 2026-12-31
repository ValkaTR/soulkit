"""Checks without a model and without Resonite her advice on photos: spoiled pictures are measured as spoiled, good ones as good, it is only given to the one who brought the picture, and a picture on the plate is the one that is meant. In both languages. Needs voice/.venv with Pillow and NumPy, and exiftool, bwrap."""
import standin
import json, pathlib, shutil, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import facts, live, photo, tongue

E, HERE = tongue.family("en"), pathlib.Path(__file__).resolve().parents[1]
box = pathlib.Path(tempfile.mkdtemp())
# a house by a lake, drawn sharp, and the same spoiled in every way
subprocess.run([str(HERE / "voice/.venv/bin/python"), "-c", """
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter
to = sys.argv[1]; rng = np.random.default_rng(1)
i = Image.new("RGB", (1600, 1200), (120, 150, 190)); d = ImageDraw.Draw(i)
d.rectangle((0, 700, 1600, 1200), fill=(60, 90, 70))
for x in range(60, 1600, 170): d.rectangle((x, 420, x + 90, 700), fill=(170, 110, 80)); d.rectangle((x + 25, 470, x + 60, 530), fill=(30, 30, 40)); d.line((x, 760, x + 120, 1000), fill=(200, 210, 190), width=5); d.ellipse((x, 100, x + 70, 170), fill=(215, 215, 220))
for y in range(740, 1200, 60): d.line((0, y, 1600, y), fill=(90, 130, 100), width=3)
i = i.filter(ImageFilter.GaussianBlur(.7)); a = np.asarray(i, float); save = lambda x, n: Image.fromarray(np.clip(x, 0, 255).astype("uint8")).save(f"{to}/{n}.png")
save(a, "good"); save(a + rng.normal(0, 14, a.shape), "grain"); save(np.asarray(i.filter(ImageFilter.GaussianBlur(5)), float), "soft"); save(a * .25, "dark"); save(a * 1.6, "burnt"); save(a * .2 + 110, "flat")
save(np.mean([np.roll(a, n - 10, 1) for n in range(21)], 0), "shaken")
save(np.asarray(i.rotate(-4, Image.BICUBIC).crop((160, 120, 1440, 1080)), float), "leaning")
s = np.asarray(i.filter(ImageFilter.GaussianBlur(7)), float); s[:, :533] = a[:, :533]; save(s, "left")
Image.new("RGB", (300, 200), (90, 90, 90)).save(f"{to}/empty.png")
""", str(box)], check=True)
M = {n: photo.measure(box / f"{n}.png") for n in ("good", "grain", "soft", "dark", "burnt", "flat", "shaken", "leaning", "left", "empty")}
F = {n: photo.findings(m) for n, m in M.items()}
assert not F["good"][1] and len(F["good"][0]) == 4, (F["good"], M["good"])
for n, word in (("grain", "зерно"), ("soft", "Резкого места"), ("dark", "тёмный"), ("burnt", "выгоревшие"), ("flat", "вяловатый"), ("shaken", "в одну сторону, вбок"), ("leaning", "по часовой"), ("left", "Резко здесь")):
    assert any(word in b for b in F[n][1]) and len(F[n][1]) <= 2, (n, F[n][1], M[n])
assert abs(M["leaning"]["lean"] - 4) < .6 and abs(M["good"]["lean"]) < .3 and 4 < M["soft"]["edge"] < 6.5 and M["good"]["edge"] < 1.4
assert "вверху слева" in F["left"][1][0].partition("Мягко")[0] and "справа" in F["left"][1][0].partition("Мягко")[2]
assert M["empty"]["edge"] is None and M["empty"]["lean"] is None
assert "ISO" in photo.findings(M["grain"])[1][0] and not photo.findings(M["grain"], camera=False)[1]  # in a virtual world there is no grain
(box / "bad.png").write_bytes(b"x"); assert photo.measure(box / "bad.png") is None and photo.report(box / "bad.png") == ""
assert not tongue.RUSSIAN.search("".join(E.photo.report(box / f"{n}.png", "ISO 200", True, True) for n in ("shaken", "left", "grain", "leaning")) + E.photo.hint())

for m, yes, no, short in ((photo, ("как мне снять лучше?", "дай совет по этому фото", "что не так с этим снимком?", "научи меня фотографировать", "оцени мой кадр"), ("смотри, какой закат", "покажи снимок с котом", "как дела?", "как тебе фото?"), "как сделать лучше?"),
                          (E.photo, ("how do I take better photos?", "any tips for this photo?", "what's wrong with this picture?", "teach me photography"), ("look at this sunset", "show me the picture with the cat", "how do you like this photo?"), "how to do it better?")):
    assert all(map(m.wanted, yes)) and not any(map(m.wanted, no)) and not any(m.wanted(t, True) for t in no) and m.wanted(short, True) and not m.wanted(short), m.__name__

# --- whose picture, and which
class Book:
    def __init__(self, folder, *entries): self.folder, self.all = folder, entries
    def entries(self): return [{**e, "n": n} for n, e in enumerate(self.all, 1)]
KOT, LIS = live.Who("Kot", "U-Kot"), live.Who("Lis", "U-Lis")
def book():
    f = pathlib.Path(tempfile.mkdtemp()); (f / "originals").mkdir()
    for n, src in ((1, "good"), (2, "leaning"), (3, "grain")): shutil.copy(box / f"{src}.png", f / f"{n}.jpg"); shutil.copy(box / f"{src}.png", f / f"originals/{n}.png"); facts.exiftool(f / "originals", "-overwrite_original", "-GPSLatitude=59.4", "-GPSLatitudeRef=N", "-GPSLongitude=24.7", "-GPSLongitudeRef=E", "-Make=Canon", f"{n}.png")
    return Book(f, {"file": "1.jpg", "by": "Kot", "id": "U-Kot", "key": "U-Kot", "given": "a", "title": "Дом", "secret": False}, {"file": "2.jpg", "by": "Kot", "id": "U-Kot", "key": "U-Kot", "title": "Озеро", "secret": False})
for m, ask, kind, lean in ((facts, "дай совет", "по-доброму", "по часовой"), (E.facts, "any tips?", "kindly", "clockwise")):
    b = book(); use = lambda who, do, picture="", shot=None, words=ask: m.use(b, {"do": do, "picture": picture}, who, who.uid, False, words, None, shot)
    assert lean in use(KOT, "advise", "№2") and lean not in use(KOT, "advise", "№1") and kind in use(LIS, "advise", "№2")  # her own snapshots too, but nobody else's work
    shot = {"file": str(b.folder / "3.jpg"), "given": "new", "name": "new.png", "facts": {"place": True}}
    use(KOT, "tell", "№1"); assert "new.png" in use(KOT, "tell", "", shot) and "new.png" in use(KOT, "tell", "№3", shot)
    use(KOT, "tell", "№1"); use(KOT, "wipe", "", shot)  # said together with a new picture: that one, and not the one spoken of before
    assert "place" not in facts.study(b.folder / "originals/3.png") and "place" not in shot["facts"] and all("place" in facts.study(b.folder / f"originals/{n}.png") for n in (1, 2))
    assert ("зерно" if m is facts else "grain") in (photo if m is facts else E.photo).of_shot(shot)
print("ALL OK")
