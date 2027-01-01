"""Subtitles for the tongue of the искины: a strip under the player of a chirp, on which the words light up while they sound. When the last tone is out the checksum stands below, as it was counted from the sound and as it came with it, and whether the two agree.

It is no show: squeak.py reads the words out of the very recording that is played, and nobody tells it what they were. What the strip says is what any program would hear, and a damaged chirp is shown as one.
The strip belongs to the player, goes where it is carried and disappears with it."""
import pathlib, textwrap, threading, time

import player, squeak
from trouble import trouble

NAME, MONO = "Subtitles", player.MONO
HIGH, GAP, SIZE, SMALL = .135, .012, .36, .25  # metres of the strip and above it; letters while it sounds, and of the whole text after that
ROW, ROWS, ALL = 40, 2, 58   # letters in a line while it sounds; lines at a time; letters in a line of the whole text
SUNG, SINGS, COMING, FINE, BROKEN = "#ffe08a", "#ffffff", "#7f88a8", "#7dffa0", "#ff6a6a"
SAYS = {"ru": ("сошлось", "НЕ сошлось"), "en": ("match", "NO match")}


def chirps(form):
    return any(isinstance(p, dict) and p.get("kind") == "squeak" for p in (form or {}).get("parts") or ())


def rows(text):
    """[[(begin, word)] of each screen]: whole words, ROWS lines of ROW letters. begin: where the word stands in the text."""
    out, at, lines = [], 0, textwrap.wrap(text, ROW, break_on_hyphens=False)
    for n, l in enumerate(lines):
        if n % ROWS == 0:
            out.append([])
        for w in l.split(" "):
            at = text.index(w, at)
            out[-1].append((at, w, n % ROWS))
            at += len(w)
    return out


def when(text, at, begin=0.):
    """The second at which this letter begins to sound."""
    one = len(squeak.packed(text)) - 4 == len(text)
    return begin + squeak.LONG * (len(squeak.CALL) + 2 * (2 + (at if one else len(text[:at].encode()))))


def ends(text, begin=0.):
    return when(text, len(text), begin) + 4 * squeak.LONG


def safe(t):
    return t.replace("<", "‹").replace(">", "›")


def frame(text, second, begin=0.):
    """What the strip shows at this second of the sound: the words that have sounded, the one that sounds, those to come."""
    screens = rows(text)
    now = next((s for s in reversed(screens) if when(text, s[0][0], begin) <= second), screens[0])
    lines = {}
    for at, w, n in now:
        on, off = when(text, at, begin), when(text, at + len(w), begin)
        lines.setdefault(n, []).append(f"<color={SUNG if off <= second else SINGS if on <= second else COMING}>{safe(w)}</color>")
    return "\n".join(" ".join(l) for _, l in sorted(lines.items()))


def verdict(counted, came, lang="ru"):
    good = counted == came
    return f"<color={FINE if good else BROKEN}>CRC 0x{counted:04X} {'=' if good else '≠'} 0x{came:04X}  {SAYS[lang][0 if good else 1]}</color>"


def whole(text):
    return "\n".join(f"<color={SUNG}>{safe(l)}</color>" for l in textwrap.wrap(text, ALL))


class Strip:
    def __init__(self, w, ids, heard, lang):
        self.w, self.ids, self.lang = w, ids, lang
        self.text, self.counted, self.came, self.begin = heard

    def start(self, awake):
        """Now it sounds. awake(): whether it still does."""
        threading.Thread(target=self.run, args=(awake,), daemon=True).start()

    def run(self, awake):
        t, was = time.monotonic(), None
        try:
            while awake() and (now := time.monotonic() - t) < ends(self.text, self.begin):
                if (shown := frame(self.text, now, self.begin)) != was:
                    self.w.set(self.ids["text"], Text=shown)
                    was = shown
                time.sleep(.08)
            self.w.set(self.ids["text"], Text=whole(self.text), Size=SMALL)  # whoever was late can still read it
            self.w.set(self.ids["sum"], Text=verdict(self.counted, self.came, self.lang))
        except Exception as e:  # somebody has closed the player
            if not getattr(e, "closed", False):
                trouble("субтитры:", e, 300)


def hung(w, piece, file, home):
    """The strip for this player, new or for the second time, or None: a chirp without one is still a chirp."""
    try:
        if old := piece.get("captions"):
            w.set(old.ids["text"], Text="", Size=SIZE)
            w.set(old.ids["sum"], Text=f"<color={COMING}>CRC 0x????</color>")
            return old
        sums = []
        squeak.heard(file, sums)
        if not sums or not sums[0][0]:
            return None
        part = lambda id, kind, **m: {"id": id, "type": kind, "members": m}
        vec = lambda *a: dict(zip("xyzw", a))
        col = lambda r, g, b, a=1.: {"baseColor": {"r": r, "g": g, "b": b, "a": a}, "profile": "sRGB"}
        side = 1 if piece["level"] == 1 else -1  # the second player hangs above the first, so its words stand above it
        font = w.call("import_file", world=None, path=str(MONO))["url"]
        letters = lambda id, y, size, text: {"id": id + "_s", "name": "Text", "parent": "@strip", "position": vec(0, y, -.004), "components": [part(id, "TextRenderer", Text=text, Size=size, Font="@font", ParseRichText=True, Color=col(1, 1, 1), HorizontalAlign="Center", VerticalAlign="Middle")]}
        ids = w.call("bulk_build", undoable=False, spec={"slots": [
            {"id": "strip", "name": NAME, "parent": piece["id"], "position": vec(0, side * ((player.HIGH + .024) / 2 + GAP + HIGH / 2), 0), "components": [
                part("font", "StaticFont", URL=font), part("back_q", "QuadMesh", Size=vec(player.WIDE + .024, HIGH)), part("back_m", "UnlitMaterial", TintColor=col(.02, .03, .09, .82), BlendMode="Alpha", Sidedness="Double", RenderQueue=2900), part("back_r", "MeshRenderer", Mesh="@back_q")]},
            letters("text", HIGH * .14, SIZE, ""), letters("sum", -HIGH * .36, SMALL, f"<color={COMING}>CRC 0x????</color>")]})["ids"]
        w.call("edit_list", id=ids["back_r"], member="Materials", values=[{"$ref": ids["back_m"]}], undoable=False)
        piece["captions"] = Strip(w, ids, sums[0], "en" if pathlib.Path(home).name.endswith("_en") else "ru")
        return piece["captions"]
    except Exception as e:
        trouble("субтитры:", e, 300)
        return None
