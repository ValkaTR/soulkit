"""The letters of her answers: which font and how large. Whoever sits at the console chooses with /шрифт or /font, and the panel changes at once.

/шрифт shows the list, /шрифт 2 takes the second font, /шрифт 60 makes the letters 60 units large, /шрифт 2 60 does both. Kept in font.json of the character, for both of her selves.
The free fonts lie in fonts/. The signs and emoji that one of them lacks come from the fonts of Resonite itself."""
import json, os, pathlib

import scroll

SWITCH = "/шрифт", "/font"  # typed in the console
HERE = pathlib.Path(__file__).resolve().parent / "fonts"
FONTS = ("DejaVu Serif", "DejaVuSerif.ttf"), ("DejaVu Serif, жирный", "DejaVuSerif-Bold.ttf"), ("Computer Modern, как в LaTeX", "cmunrm.otf"), ("обычный шрифт Resonite", None), ("DejaVu Sans, жирный", "DejaVuSans-Bold.ttf"), ("DejaVu Sans Mono, жирный, как в терминале", "DejaVuSansMono-Bold.ttf")
USUAL, SIZE, SMALLEST, LARGEST = 1, 56, 30, 100  # the bold one, for thin strokes turn grey a few steps away; units of the canvas, 1100 of which are the width of the panel
WIDTH = 954  # of a row, in the same units
SPARE = ("fcff04f4bec2b3636f05ed894dc1f9a752c4cb587ee49857ec7a82abaf6ca016.ttf", "8c1dc004996029f804283dd398ca2a05d4d33ebcba5c0d25ea13fd2026572279.ttf",
         "4cac521169034ddd416c6deffe2eb16234863761837df677a910697ec5babd25.ttf", "b4a1dfdbfa13b4755e5eac20cb25c1d17ed5a745ceb89639595e8cf45a2b1e07.ttf",
         "cd07743a4c93d8da929afdd28c1d368f11da478a1093146a13610081c2a58440.ttf", "bcda0bcc22bab28ea4fedae800bfbf9ec76d71cc3b9f851779a35b7e438a839d.otf",
         "9aee503e8c9126e238639973a7eb7830ae02b4aed2a8f453b0f86300c2b5a9af.ttf")  # Resonite's own: the usual one, and those that stand in for it
LETTER = .62, .73, .55, .64, .74, .66  # how wide a letter is on average, with the space between words and the ends of the rows, in sizes of the font


def build(add, slot):
    """The parts in the world: the font she has chosen, which comes later, and those behind it."""
    add(slot, "font", "StaticFont", GlyphEmSize=64)  # finer than usual, for thin strokes
    for i, url in enumerate(SPARE):
        add(slot, f"font{i}", "StaticFont", URL="resdb:///" + url)
    add(slot, "fonts", "FontChain", MainFont="@font0")


class Font:
    def __init__(self, file):
        self.file = pathlib.Path(file)

    def load(self):
        """(which font, how large)"""
        try:
            d = json.loads(self.file.read_text())
            which, size = d["font"], d["size"]
            if type(which) is int and type(size) is int and 0 <= which < len(FONTS) and SMALLEST <= size <= LARGEST:
                return which, size
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError) as e:
            print("font.json:", repr(e)[:200], flush=True)
        return USUAL, SIZE

    def save(self, which, size):
        tmp = self.file.with_suffix(".tmp")
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            f.write(json.dumps({"font": which, "size": size}) + "\n")
        os.replace(tmp, self.file)

    def wear(self, w, ids):
        """Put the chosen letters on her panel."""
        which, size = self.load()
        name = FONTS[which][1]
        if name:
            w.set(ids["font"], URL=w.call("import_file", world=None, path=str(HERE / name))["url"])
        w.set(ids["fonts"], MainFont=ids["font" if name else "font0"])
        w.set(ids["bubble"], Size=float(size))
        scroll.ROW = max(8, round(WIDTH / size / LETTER[which]))

    def spare(self, w, ids):
        w.call("edit_list", id=ids["fonts"], member="FallbackFonts", values=[{"$ref": ids[f"font{i}"]} for i in range(len(SPARE))], undoable=False)

    def typed(self, rest, wear):
        """What stands behind the command. wear(): shows it in the world, if she is there. Returns what to say to the console."""
        which, size = self.load()
        try:
            numbers = [int(x) for x in rest.split()]
        except ValueError:
            numbers = None
        fonts, sizes = ([x for x in numbers or () if x <= len(FONTS)], [x for x in numbers or () if x > len(FONTS)])
        if rest and (not numbers or len(fonts) > 1 or len(sizes) > 1 or any(x < 1 for x in fonts) or any(not SMALLEST <= x <= LARGEST for x in sizes)):
            return f"не поняла. Нужен номер шрифта от 1 до {len(FONTS)} или размер букв от {SMALLEST} до {LARGEST}, например: /шрифт 2 60"
        if not rest:
            return "\n".join([f"{FONTS[which][0]}, размер {size}. Сменить: /шрифт номер размер, можно что-то одно", *(f"шрифт: {i}. {name}" + (" ←" if i - 1 == which else "") for i, (name, _) in enumerate(FONTS, 1))])
        which, size = fonts[0] - 1 if fonts else which, sizes[0] if sizes else size
        self.save(which, size)
        wear()
        return f"теперь {FONTS[which][0]}, размер {size}"
