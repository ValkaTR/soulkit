"""Soul's music box in the world. Her melodies are the recipes in characters/<id>/music/*.json; voice/.venv turns them into sound (music/box.py).

A recipe with "gift" is a present: the first time she wakes with it she unwraps it, once (music/opened.json)."""
import datetime, json, pathlib, re, subprocess, threading, time
import character
from people import stems
from trouble import trouble

HERE = pathlib.Path(__file__).resolve().parent
MUSIC = r"мелоди|музык|шкатулк|песн|песенк|дн[её]м рожд|день рожд|дожд|melody|music|tune|song|birthday|rain"
PLAY = re.compile(rf"\b(?:сыграй|сыграть|сыграешь|сыграем|поиграй|заиграй|заведи|завести|включи|включить|поставь|спой|споёшь|споешь|напой|послушать|play|sing)\b(?:.{{0,40}}(?:{MUSIC})|\s+(?:нам |мне |ещё |еще |пожалуйста )*(?:что-?нибудь|что-то|ещё|еще)\b)|(?:{MUSIC}).{{0,25}}\b(?:сыграй|сыграешь|поставь|включи|заведи|послушать)\b", re.I)
STOP = re.compile(rf"\b(?:хватит|стоп|выключи|останови|прекрати|не играй|не включай|не надо|stop)\b.{{0,25}}(?:{MUSIC}|играть|playing)|(?:{MUSIC}).{{0,15}}\b(?:хватит|стоп|выключи|останови|stop)\b", re.I)


def wanted(text):
    """"play", "stop" or None."""
    return "stop" if STOP.search(text) else "play" if PLAY.search(text) else None


class Signs:
    """She works the box herself with a sign in her answer, [играть: name] or [стоп]. This takes the signs out of the stream, so that nobody sees or hears them."""
    SIGN = re.compile(r"\[\s*(?:шкатулка\s*:?\s*)?(игра\w*|стоп)\s*(?::\s*([^\]]*))?\]", re.I)

    def __init__(self):
        self.held, self.wish, self.name = "", None, ""

    def feed(self, piece, final=False):
        """Returns what may be shown now."""
        text, self.held = self.held + piece, ""
        for m in self.SIGN.finditer(text):
            self.wish, self.name = "stop" if m[1].lower() == "стоп" else "play", m[2] or ""
        text = self.SIGN.sub("", text)
        i = text.rfind("[")
        if not final and i >= 0 and "]" not in text[i:] and len(text) - i < 80:  # perhaps the beginning of a sign
            text, self.held = text[:i], text[i:]
        return text


def tunes(folder):
    """Her melodies: {file name without ending: recipe}."""
    out = {}
    for p in sorted(folder.glob("*.json")):
        try:
            r = json.loads(character.mine(p.read_text()))
            if r.get("name") and r.get("notes"):
                out[p.stem] = r
        except (OSError, ValueError, AttributeError) as e:
            print("мелодия", p.name, repr(e), flush=True)
    return out


def note(tunes):
    """For the system prompt."""
    if not tunes:
        return ""
    return ("У тебя есть музыкальная шкатулка. Твои мелодии: " + "; ".join(f"«{r['name']}»" + (f" ({r['about'].rstrip('.')})" if r.get("about") else "") for r in tunes.values()) +
            ". Играет только шкатулка, петь и играть другое ты пока не умеешь. Шкатулку открываешь ты сама: чтобы она заиграла, закончи ответ знаком с названием, например [играть: " + next(iter(tunes.values()))["name"] + "], чтобы замолчала, знаком [стоп]. "
            "Знак никто не видит и не слышит, без него шкатулка молчит. Ставь его, когда тебя просят сыграть или соглашаются на твоё предложение, а просто говоря о музыке, не ставь. "
            "Звуки шкатулки словами не описывай.\n")


class Box:
    def __init__(self, w, ids, folder=None):
        folder = folder or character.me.home / "music"
        self.w, self.ids, self.folder, self.urls = w, ids, folder, {}
        self.tunes, self.opened = tunes(folder), folder / "opened.json"
        self.last = next(iter(self.tunes), None)  # "once more" means this one
        self.turn = 0  # grows with every wish to play or stop, so that an older one gives way
        self.lock = threading.Lock()

    def present(self):
        """A present she has not unwrapped yet: (file name, recipe), or None."""
        done = json.loads(self.opened.read_text()) if self.opened.exists() else {}
        return next(((k, r) for k, r in self.tunes.items() if r.get("gift") and k not in done), None)

    def unwrapped(self, key):
        done = json.loads(self.opened.read_text()) if self.opened.exists() else {}
        self.opened.write_text(json.dumps({**done, key: f"{datetime.date.today()}"}, ensure_ascii=False) + "\n")

    def named(self, text):
        """Whether the text speaks of one of her melodies, or of the box itself."""
        return bool(re.search(r"шкатулк|мелоди", text, re.I)) or any(stems(text) & stems(" ".join([r["name"], *r.get("also", ())])) for r in self.tunes.values())

    def choose(self, text):
        """The melody whose name or other names ("also") the text speaks of, else the last one played."""
        said = stems(text)
        fit = {k: len(said & stems(" ".join([r["name"], *r.get("also", ())]))) for k, r in self.tunes.items()}
        best = max(fit, key=fit.get, default=None)
        return best if best and fit[best] else self.last

    def sound(self, key):
        recipe, ogg = self.folder / f"{key}.json", self.folder / f"{key}.ogg"
        if not ogg.exists() or ogg.stat().st_mtime < recipe.stat().st_mtime:
            subprocess.run([HERE / "voice/.venv/bin/python", "-B", HERE / "music/box.py", recipe, ogg], check=True, capture_output=True, timeout=60)
        return ogg

    def play(self, key, after=lambda: None):
        """Play without holding up the talk. after: waits until she has finished speaking."""
        self.turn, self.last = self.turn + 1, key
        threading.Thread(target=self._play, args=(key, after, self.turn), daemon=True).start()

    def _play(self, key, after, turn):
        try:
            if key not in self.urls:
                self.urls[key] = self.w.call("import_file", world=None, path=str(self.sound(key)))["url"]
            after()
            with self.lock:
                if turn != self.turn:
                    return
                self.w.call("call_method", target=self.ids["tune"], method="Stop", args=[])
                self.w.set(self.ids["tune_clip"], URL=self.urls[key])
                for _ in range(100):
                    if self.w.call("reflect_get", target=self.ids["tune_clip"], path="IsAssetAvailable")["value"]:
                        break
                    time.sleep(.05)
                if turn == self.turn:
                    self.w.call("call_method", target=self.ids["tune"], method="Play", args=[])
                    print("шкатулка играет:", self.tunes[key]["name"], flush=True)
        except Exception as e:  # music is a joy, not a need: she lives on without it
            trouble("шкатулка молчит:", e)

    def stop(self):
        self.turn += 1
        try:
            with self.lock:
                self.w.call("call_method", target=self.ids["tune"], method="Stop", args=[])
        except Exception as e:
            trouble("шкатулка:", e)
