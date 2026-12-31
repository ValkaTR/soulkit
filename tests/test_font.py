"""Checks the choice of the letters of her answers in the console. No model and no Resonite needed."""
import standin
import pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import font, scroll, tongue


class World:
    def __init__(self): self.now = {}
    def set(self, i, **m): self.now.setdefault(i, {}).update(m)
    def call(self, tool, world=True, path=None, **k): assert tool == "import_file" and pathlib.Path(path).exists(); return {"url": "local://" + pathlib.Path(path).name}


w, ids = World(), {k: k for k in ("font", "font0", "fonts", "bubble")}
with tempfile.TemporaryDirectory() as t:
    F = font.Font(pathlib.Path(t) / "font.json"); worn = []
    say = lambda rest: F.typed(rest, lambda: (worn.append(1), F.wear(w, ids)))
    # the list changes nothing
    assert F.load() == (font.USUAL, font.SIZE) and all(name in say("") for name, _ in font.FONTS) and not worn and not F.file.exists()
    # a font, a size, or both
    say("2"); assert F.load() == (1, font.SIZE) and w.now["font"]["URL"].endswith("DejaVuSerif-Bold.ttf") and w.now["fonts"]["MainFont"] == "font"
    say("70"); assert F.load() == (1, 70) and w.now["bubble"]["Size"] == 70.0; wide = scroll.ROW
    say("1 40"); assert F.load() == (0, 40) and scroll.ROW > wide
    say("4"); assert F.load() == (3, 40) and w.now["fonts"]["MainFont"] == "font0"  # the usual one of Resonite
    # nonsense changes nothing
    n = len(worn)
    for bad in ("большой", "0", "7", "200", "-3", "1 2", "50 60", "2 х", "1.5"):
        assert "не поняла" in say(bad), bad
    assert F.load() == (3, 40) and len(worn) == n and F.file.stat().st_mode & 0o777 == 0o600
    for broken in ("{", "[]", '{"font": 9, "size": 50}', '{"font": true, "size": 50}', '{"font": 0, "size": 5000}'):
        F.file.write_text(broken); assert F.load() == (font.USUAL, font.SIZE), broken
assert len(font.LETTER) == len(font.FONTS)
print("ALL OK")
