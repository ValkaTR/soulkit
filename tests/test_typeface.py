"""Checks without Resonite and without a model how she changes the letters of her panel, in both languages."""
import standin
import contextlib, io, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import font, mind, tongue, typeface

E = tongue.family("en")
assert list(typeface.STYLES.values()) == list(range(len(font.FONTS))) and typeface.STYLES.keys() == typeface.TELLING.keys() == E.typeface.TELLING.keys() and len(font.LETTER) == len(font.FONTS)
assert all(f is None or (font.HERE / f).exists() for _, f in font.FONTS)
for t in ("поменяй шрифт", "сделай буквы крупнее", "можешь писать покрупнее буквы?", "текст слишком мелкий", "не вижу, что ты пишешь", "пиши как в терминале", "верни прежний шрифт"): assert typeface.wanted(t), t
for t in ("стань больше", "в слове пять букв", "больше не хочу", "напиши мне письмо", "мне видно звёзды"): assert not typeface.wanted(t), t
for t in ("change the font", "make the letters bigger", "the text is too small", "I can't read your answers"): assert E.typeface.wanted(t), t
for t in ("get bigger", "write me a letter", "how are you?"): assert not E.typeface.wanted(t), t
with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
    for n, T in enumerate((typeface, E.typeface)):
        F, worn = font.Font(pathlib.Path(d) / f"{n}.json"), []; X = T.Typeface(F, lambda: worn.append(F.load()))
        assert X.now() == ("serif_bold", font.SIZE) and "serif_bold" in X.card()
        assert "latex" in X.use({"font": "latex"}) and worn == [(2, font.SIZE)]
        X.use({"change": "larger", "font": "mono"}); assert X.now() == ("mono", font.SIZE + 10) and len(worn) == 2
        X.use({"back": True}); assert X.now() == ("latex", font.SIZE); X.use({"back": True}); assert X.now() == ("mono", font.SIZE + 10), "there and back again"
        assert str(font.LARGEST) in X.use({"size": 5000}) and X.now() == ("mono", font.LARGEST); n_ = len(worn)
        for odd in ({}, {"font": "comic"}, {"size": font.LARGEST}, {"size": True}, {"size": float("nan")}, {"change": "larger"}): X.use(odd); assert X.now() == ("mono", font.LARGEST) and len(worn) == n_, odd
        X.wear = lambda: 1 / 0; assert X.use({"font": "serif"}).startswith(("Ошибка", "Error"))
assert mind.TOOLS[typeface.NAME] == "fonts"
print("TYPEFACE OK")
