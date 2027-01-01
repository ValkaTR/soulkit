"""What Soul remembers, brought back into the world where everybody can see and hear it: pictures from her album, and sounds people gave her or that she heard around her.

Somebody asks («покажи снимок с котом», «включи ту песню»), or she offers it herself with a sign in her answer: [показать: №5], [включить: №2], [убрать].
A picture hangs beside her in a frame, at most three at a time; people can take it, make it larger, and close it with its ✕. A sound comes with a player that stays, see player.py: one sounds at a time, people can pause, wind and repeat it, take it, and close it. What may be heard only once, and what she chirps for fun, comes out of a small shell instead, which goes when it is over.
All of it is only there while she is awake, except for the players of sounds she has made herself: those go when somebody closes them or she leaves the world, and a copy can be kept in an inventory.

Never shown: what was told as a secret or touched one, not even to the person it came from, for a thing that stands in the world can be seen by whoever comes in. A recording in which somebody speaks is played only for the one who gave it.
What people say to her with «Говорить» is another matter altogether (recordings/) and cannot be reached from here."""
import json, math, os, pathlib, re, struct, subprocess, tempfile, threading, time
import album, avatar, captions, character, facts, hologram, memes, people, player
from trouble import trouble

HERE = pathlib.Path(__file__).resolve().parent
MOST, SIZE = 3, .6     # pictures at a time; the longer side of one, in metres
LINGER = 30  # seconds the player of a whim stays after the sound
PLAYERS, CARRIED, MADE = 3, 10, "made:"  # beside her at a time; with those that people have carried away; how the tag of a player begins whose sound she has made herself
PLOTS, WIDE = 3, 1.1   # the same for her plots and boards with formulas, see plot.py
GRAIN = .0011     # metres for a pixel: a board with little on it is smaller, but its letters are larger
NEAR = (1.05, 1.05, -.1, 25), (1.78, 1.05, -.55, 25)  # the near edge of a player: beside her, and beyond her speech bubble
LOUDER = 2.4    # the same for a player: ValkaTR has pulled one to this size
LARGE, TALL, FLOOR = 1.62, 1.5, .25  # how much larger they hang than that; the highest one, and how far above the ground it ends, in metres
ASIDE, BEYOND = (1.49, 1.02, -.37, 25), (2.24, 1.02, -1.19, 45)  # x, y, z, turned by degrees: beside her, where ValkaTR has put one, and beyond her speech bubble, when that is there
PLACES = ((0, 0, 0), (-.7, -.1, -15), (.7, -.1, 15))  # above her head, for her answers are on one side of her and her panel on the other: to the side, forward, turned by degrees
HEIGHT, SHELL = 2.1, (.27, .4, -.3)
ABOVE = 1.55  # where that is for the simple body, seen from its middle
GOOD = (".ogg", ".wav", ".flac")  # what a sound in Resonite can be; the rest becomes ogg
PICTURE = r"снимо?к\w*|фото\w*|картин\w*|рисун\w*|альбом\w*|селфи|скриншот\w*|мем(?:а|ы|ов|ик\w*|чик\w*)?\b"
SOUND = r"звук\w*|запис\w*|трек\w*|аудио\w*|песн\w*|песенк\w*|музык\w*|радио\w*"
SHOW = re.compile(rf"\b(?:покажи(?:-ка|те)?|покажешь|покажете|(?:можешь|сможешь|могла бы)\b.{{0,20}}\bпоказать|повесь|достань)\b.{{0,60}}?\b(?:{PICTURE})|\b(?:{PICTURE})\b.{{0,40}}\b(?:покажи|покажешь|повесь|достань)\b", re.I)
MORE = re.compile(r"\b(?:покажи|покажешь|давай|повесь)\b.{0,20}\b(?:ещ[её]|друг(?:ой|ую|ие)|следующ\w+)\b", re.I)
PLOT = re.compile(r"\b(?:график|диаграмм|чертеж|чертёж|осциллограмм)", re.I)
AWAY = re.compile(rf"\b(?:убери|убирай|уберёшь|уберешь|спрячь|унеси)\b.{{0,40}}(?:\b(?:{PICTURE}|график\w*|диаграмм\w*|черт[её]ж\w*|осциллограмм\w*)|\b(?:его|е[её]|их|это|вс[её])\b)", re.I)
PLAY = re.compile(r"\b(?:включи|включить|включишь|поставь|поставить|проиграй|сыграй|заведи|прокрути|послушать)\b", re.I)
NOISE = re.compile(rf"\b(?:{SOUND})", re.I)
REMOVE = re.compile(rf"\b(?:убери|убирай|уберёшь|уберешь|спрячь|унеси|закрой)\b.{{0,40}}\b(?:{SOUND}|пле[ей]?ер|проигрывател|анализатор|осциллограф)", re.I)
METER = re.compile(r"\b(?:анализатор|осциллограф|эквалайзер|визуализатор)", re.I)
WATCH = re.compile(r"\b(?:покаж\w*|показать|загруз\w*|включ(?:и|ай)\w*|запуст\w*|запускай\w*|достань|достать|достава\w*|вытащи\w*|вытаскива\w*|вынь|вынима\w*|тащи|притащи|открой|открыть|дай|поставь|повесь|вызови|верни|принеси|сделай|создай|хочу|хочется|нужен|поглазе\w*|посмотре\w*|позалипа\w*|залипа\w*)\b.{0,40}\b(?:анализатор|осциллограф|эквалайзер|визуализатор)|\b(?:анализатор|осциллограф|эквалайзер|визуализатор)\w*\b.{0,30}\b(?:покаж\w*|показать|загруз\w*|включ(?:и|ай)\w*|запуст\w*|запускай\w*|достань|достава\w*|вытащи\w*|вытаскива\w*|тащи|открой|дай|поставь|повесь|вызови|верни|принеси)\b", re.I)  # the analyser of the room, see player.py
QUIET = re.compile(rf"\b(?:хватит|стоп|выключи|останови|прекрати|тише)\b(?:.{{0,25}}\b(?:{SOUND}|играть)|\W*$)", re.I)
ASKING = people.stems("покажи покажешь покажете показать повесь достань можешь сможешь могла включи включить включишь поставь поставить проиграй сыграй заведи прокрути послушать давай снимок снимки снимка снимков фото фотка фотку фотки фотографию фотография фотографии картинка картинку картинки "
                       "рисунок рисунки альбом альбома альбоме селфи скриншот звук звуки запись записи трек аудио песня песню песенку музыка музыку музыки радио последний последнюю последние любимый любимую любимые новый новую старый пару несколько следующий другой другую нам всем мемы мемов мемчик")

# words of three letters that name nothing; people.stems() passes over all short ones, and кот, лис and дом are short
SHORT = set("это как что кто так вот нам мне его еще все всё вся ещё тот там тут где или для про без при под над мой моя моё мое мои наш ваш она оно они нас вас вам ему ими них ней тех той тем эта эту эти был уже раз два три дай нет чем чей чья сам мем".split())


class Signs:
    """[показать: №5], [включить: №2] and [убрать] in her answer, taken out of the stream so that nobody sees or hears them."""
    SIGN = re.compile(r"\[\s*(показ\w*|покаж\w*|включ\w*|убра\w*|убер\w*)\s*(?::\s*([^\]]*))?\]", re.I)

    def __init__(self):
        self.held, self.wishes = "", []

    def feed(self, piece, final=False):
        """Returns what may be shown now."""
        text, self.held = self.held + piece, ""
        for m in self.SIGN.finditer(text):
            verb = m[1].lower()
            self.wishes.append(("away" if verb.startswith(("убра", "убер")) else "sound" if verb.startswith("включ") else "picture", (m[2] or "").strip()))
        text = self.SIGN.sub("", text)
        i = text.rfind("[")
        if not final and i >= 0 and "]" not in text[i:] and len(text) - i < 80:  # perhaps the beginning of a sign
            text, self.held = text[:i], text[i:]
        return text


def measure(file):
    """(width, height) of a JPEG, from its header."""
    with open(file, "rb") as f:
        if f.read(2) != b"\xff\xd8":
            raise ValueError("not a JPEG")
        while True:
            b = f.read(1)
            while b and b != b"\xff":
                b = f.read(1)
            while b == b"\xff":
                b = f.read(1)
            if not b:
                raise ValueError("a JPEG without a size")
            if b[0] in (0x01, *range(0xD0, 0xD9)):
                continue
            n = struct.unpack(">H", f.read(2))[0]
            if 0xC0 <= b[0] <= 0xCF and b[0] not in (0xC4, 0xC8, 0xCC):
                _, h, w = struct.unpack(">BHH", f.read(5))
                return w, h
            f.seek(n - 2, 1)


def plain(text):
    """For a label in the world: without formatting."""
    return " ".join(re.sub(r"<[^>]*>", "", text or "").replace("<", " ").split())


def fit(text, among):
    """The entries a request speaks of, the best first; [] if it names something there is not; None if it names nothing."""
    short = {w for w in re.findall(r"\b[^\W\d_]{3}\b", text.casefold()) if w not in SHORT}
    if short:
        has = lambda e, *fields: any(re.search(rf"\b{w}\w{{0,2}}\b", " ".join(e.get(k) or "" for k in fields).casefold()) for w in short)
        if some := [e for e in among if has(e, "title", "message")] or [e for e in among if has(e, "view")]:
            best = album.Album.closest(text, some, .01)
            return best + [e for e in some[::-1] if e not in best]
    said = [w for w in re.findall(r"\w+", text.replace("_", " ")) if not people.stems(w.replace("ё", "е")) <= ASKING]
    telling = [w for w in said if (s := people.stems(w.replace("ё", "е"))) and not s <= people.EVERYDAY | album.COMMON]
    named = [{**e, "view": ""} for e in among]  # its title and the words that came with it say more than the long description
    whole = {e["file"]: e for e in among}
    found = next((f for words, es in ((telling, named), (telling, among), (said, named), (said, among)) if (f := album.Album.closest(" ".join(words), es, .5))), [])
    found = [whole[e["file"]] for e in found]
    return found or ([] if telling or short else None)


class Sounds:
    """The sounds she remembers: sounds/sounds.jsonl, written by plate.py and around.py. Here each gets what was said about it and whether it is a secret. Without that mark nobody hears it again."""

    def __init__(self, home):
        self.folder = pathlib.Path(home) / "sounds"
        self.index = self.folder / "sounds.jsonl"

    def entries(self):
        """The oldest first, with "n", and "title", "view", "message" as album.closest() reads them."""
        try:
            lines = [json.loads(l) for l in self.index.read_text().splitlines() if l.strip()]
        except (OSError, ValueError):
            return []
        return [{**e, "n": n, "title": e.get("name", "").replace("_", " "), "view": f"{e.get('report', '')} {e.get('after', '')}", "message": e.get("message", "")} for n, e in enumerate(lines, 1)]

    def note(self, changes):
        """{file: {field: value}}"""
        if not changes or not self.index.exists():
            return
        lines = []
        for l in self.index.read_text().splitlines():
            try:
                l = json.dumps({**(e := json.loads(l)), **changes.get(e.get("file"), {})}, ensure_ascii=False)
            except (ValueError, AttributeError):  # a line that cannot be read stays as it is
                pass
            lines.append(l + "\n")
        new = self.index.with_suffix(".tmp")
        with os.fdopen(os.open(new, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            f.writelines(lines)
        os.replace(new, self.index)

    def open(self, who):
        """Those that may sound in the world when this person asks."""
        mine = lambda e: who.host and e.get("host") or who.uid and e.get("id") == who.uid
        return [e for e in self.entries() if e.get("secret") is False and (e.get("kind") != "speech" or mine(e)) and e.get("file") and (self.folder / pathlib.Path(e["file"]).name).exists()]


def called(e):
    """A sound in a few words, for her."""
    said = [x for x in (e.get("message"), e.get("after")) if x]
    return (f"№{e['n']} {'«' + e['title'] + '»' if e['title'] else 'без названия'}, {e.get('time', '')[:16].replace('T', ' ')}, " + ("ты слышала это вокруг себя" if e.get("around") else "дали тебе на пьедестале")
            + f". {e.get('report', '')[:160]}" + (f". Об этом сказали: «{' / '.join(said)[:200]}»" if said else ""))


class Gallery:
    def __init__(self, w, place, isk, after=lambda: None, bubble=lambda: False, holo=None):
        """holo: a hologram.Hologram, for plots and boards made of light. bubble(): whether her speech bubble is seen, for a plot must not cover it. place: the slot she shows things beside, its forward side away from the viewer; high: whether that slot lies on the ground. isk(): her present self. after(): waits until she has finished speaking."""
        self.w, (self.place, self.high), self.isk, self.after, self.bubble, self.holo = w, place, isk, after, bubble, holo
        self.lock, self.pieces, self.plots, self.players, self.meter, self.sound, self.turn, self.urls = threading.RLock(), [], [], [], None, None, 0, {}  # meter: the analyser of the room, like a player
        # pieces: [{"id", "file", "title", "home", "place"}]; sound: the same for the one that plays, with "until"; plots: [{"id", "title", "home", "at", "high", "wide", "kind", "side"}], at: where it was hung, high and wide: in metres; turn: grows with each wish for a sound or for silence; players: [{"id", "player", "title", "home", "file", "made", "at", "side", "level"}], "player": its AudioClipPlayer, level: how high it hangs
        self.sweep()

    def names(self):
        return f"{character.me.stem} Picture", f"{character.me.stem} Sound", f"{character.me.stem} Player", f"{character.me.stem} Analyser"

    def sweep(self):
        """What is left from a time when she broke off."""
        try:
            for s in self.w.call("ls", id="Root")["children"]:
                if s["name"] in self.names() and not (s["name"] in self.names()[2:] and self.stays(s)):
                    self.w.call("destroy", id=s["id"], undoable=False)
        except Exception as e:
            trouble("показ, уборка:", e)

    def stays(self, s):
        """A player from before: one with a sound of her own making goes on, and she knows it again. One that somebody has taken from an inventory is none of her business."""
        comps = self.w.call("get_slot", id=s["id"], depth=0).get("components", ())
        tie = next((c for c in comps if c["type"] == "DestroyOnUserLeave"), None)
        if not tie or not ((self.w.call("get_component", id=tie["id"]).get("members", {}).get("TargetUser") or {}).get("target")):
            return True
        if s["name"] == self.names()[3]:
            if self.meter:
                return False
            self.meter = {"id": s["id"], "home": None, "at": None, "side": 1, "level": 0}
            return True
        if not (s.get("tag") or "").startswith(MADE):
            return False
        self.players.append({"id": s["id"], "player": next(c["id"] for c in comps if c["type"] == "AudioClipPlayer"), "title": "звук", "home": None, "file": s["tag"][len(MADE):], "made": True, "at": None, "side": 1, "level": 0})
        return True

    # --- what may be shown

    def pictures(self):
        """The name of the file counts as something said about the picture: «покажи что-нибудь от Shikaro»."""
        a = self.isk().album
        return [{**e, "message": f"{e.get('message') or ''} {re.sub(r'[_.-]+', ' ', facts.name(e))} {(e.get('taken') or {}).get('world', '')} {(e.get('found') or {}).get('artist', '')}"} if "given" in e else e for e in a.entries() if e.get("secret", True) is False and not e.get("private") and (a.folder / e["file"]).exists() and not ("given" in e and (facts.barred(e) or facts.adult(e)))]

    def sounds(self):
        return Sounds(self.isk().home)

    def learn(self):
        """Carry over what has come out in the talk: whether a picture or a sound is a secret after all, and what was said about a sound. What has become one is taken down."""
        try:
            isk = self.isk()
            heard, seen = {e.get("file"): e for e in self.sounds().entries()}, {e["file"]: e for e in isk.album.entries()}
            new, marks = {}, {}
            for n, t in enumerate(isk.talk):
                hidden = bool(t.get("secret") or t.get("private"))
                if (e := heard.get(t.get("sound"))) and t.get("sound"):
                    say = lambda t: t["message"].partition("] ")[2]
                    next_ = next((x for x in isk.talk[n + 1:n + 2] if x.get("key") == t.get("key") and not x.get("private") and not x.get("sound") and not x.get("file")), None)
                    now = {"secret": hidden, "message": "" if hidden else re.sub(r"^\((?:[^()]|\([^()]*\))*\)\s*", "", say(t))[:200], "after": "" if hidden or not next_ else say(next_)[:200]}
                    if any(e.get(k) != v for k, v in now.items()):
                        new[t["sound"]] = now
                if t.get("file") in seen and bool(seen[t["file"]].get("private")) != hidden:
                    marks[t["file"]] = {"private": True if hidden else None}
            self.sounds().note(new)
            if marks:
                isk.album.change(marks)
            self.check()
        except (OSError, ValueError, KeyError, TypeError) as e:
            trouble("показ:", e, 300)

    def check(self):
        """Take down what may no longer be seen, and forget what people have closed."""
        with self.lock:
            home, may = self.isk().home, {e["file"] for e in self.pictures()} | {e["file"] for e in self.sounds().entries() if e.get("secret") is False}
            for p in [*self.pieces, *(p for p in self.players if not p["made"]), *([self.sound] if self.sound and not self.sound.get("made") else [])]:
                if p["home"] == home and p["file"] not in may:
                    self.drop(p)
            for p in [p for p in self.players if p["made"] and p.get("of") and p["home"] == home]:  # made of a picture that is a secret by now
                if not self.isk().lab.allowed({"pictures": p["of"]}):
                    self.drop(p)

    # --- what somebody asks for

    def about_sound(self, asked):
        """Whether what asked() found needs no album: the analyser, the players, silence. That comes with the sounds, also where the pictures are switched off."""
        return bool(asked) and (asked[0] in ("analyser", "quiet") or asked[0] == "away" and asked[1] in (["meter"], ["players"]))

    def asked(self, text, who, alone=False, tune=None):
        """What the words ask for: (what, entries, what she should know) or None. what: "picture", "sound", "away", "quiet", or "nothing" when there is no such thing. tune: whether a melody of her music box is named."""
        own = self.isk().mind == "ollama"  # what is in her album stays with her own mind
        hint = lambda es: "; ".join(f"«{e.get('title') or e['at']}»" + (f" ({e['view'][:200]})" if e.get("view") else "") for e in es) if own else "снимок из альбома"
        self.look()
        if self.meter and (METER.search(text) and REMOVE.search(text) or AWAY.search(text) and not (self.pieces or self.plots or self.players)):
            return "away", ["meter"], "Тебя просят убрать анализатор. Он исчезнет сам сразу после твоего ответа, скажи об этом коротко.\n"
        if WATCH.search(text):
            return "analyser", [], "Тебя просят показать анализатор. Он у тебя есть и исправен, даже если в записях или раньше в разговоре сказано, что его нет или что он сломан: то была ошибка программы, и её уже починили. Он появится рядом с тобой сам сразу после твоего ответа: столбики спектра и волна, по которым видно всё, что звучит вокруг: голоса, музыку, твою речь. Звук он не играет и ничего не записывает. Инструмент для этого не нужен. Скажи об этом одно-два коротких предложения.\n"
        if self.players and (REMOVE.search(text) or AWAY.search(text) and not self.pieces and not self.plots):
            return "away", ["players"], "Тебя просят убрать плеер со звуком. Он исчезнет сам сразу после твоего ответа, скажи об этом коротко.\n"
        if AWAY.search(text) and (self.plots and (PLOT.search(text) or not self.pieces)):
            return "away", ["plots"], "Тебя просят убрать график. Он исчезнет сам сразу после твоего ответа, скажи об этом коротко.\n"
        if self.pieces and AWAY.search(text) and not PLOT.search(text):
            return "away", [], "Тебя просят убрать показанные снимки. Они исчезнут сразу после твоего ответа.\n"
        if QUIET.search(text) and (self.sound or self.playing()):
            return "quiet", [], "Тебя просят выключить звук, и он уже замолчал.\n"
        more = bool(self.pieces and MORE.search(text)) and not SHOW.search(text)
        if SHOW.search(text) or more:
            may, there = self.pictures(), {p["file"] for p in self.pieces}
            if memes.MEME.search(text):
                jokes = {f: x for x in self.isk().memes.load() for f in x["files"]} if self.isk().has("memes") else {}
                may = [{**e, "message": f"{jokes[e['file']]['meme']} {jokes[e['file']]['words']} {jokes[e['file']]['means']}"} for e in may if e["file"] in jokes]
                if not may:
                    return None  # she knows some by their words alone, or none
            found = fit(text, may) if not more else None
            if found is None:
                shelf, many = [e for e in may if e.get("fave")][::-1], MOST if re.search(r"альбом|снимки|фотки|фотографии|картинки|рисунки", text, re.I) else 1
                fresh = [e for e in reversed(may) if e["file"] not in there] or may[::-1]
                found = (shelf if album.FAVE.search(text) and shelf else fresh)[:many]
            else:
                found = found[:MOST if re.search(r"\bвсе\b|снимки|фотки|фотографии|картинки|рисунки", text, re.I) else 1]
            if not found:
                hidden = own and alone and fit(text, [e for e in self.isk().album.entries() if (e.get("secret", True) or e.get("private")) and e.get("key") == self.isk().people.key(who)])
                return "nothing", [], ("Тебя просят показать снимок. Он доверен тебе по секрету, а такие ты в мир не выносишь: его увидел бы каждый, кто зайдёт. Объясни это просто.\n" if hidden else
                                       "Тебя просят показать снимок, но такого, который ты можешь показать, в альбоме не нашлось. Так и скажи, ничего не обещай и не выдумывай.\n")
            return "picture", found, (f"Тебя просят показать снимок из альбома. Сразу после твоего ответа рядом с тобой {'появятся' if found[1:] else 'появится'}: {hint(found)}. Это увидят все. Скажи об этом одно-два коротких предложения, знак не ставь.\n")
        if PLAY.search(text):
            may = self.sounds().open(who)
            if not may:
                return None
            named = [e for e in fit(text, may) or []]
            if NOISE.search(text) and not tune or named and fit(text, [{**e, "view": "", "message": ""} for e in named]):
                if not named and re.search(r"\b(?:звук|запис|трек|аудио|радио)", text, re.I) and fit(text, may) is None:
                    named = may[::-1]  # "that recording": the last one
                if named:
                    return "sound", named[:1], f"Тебя просят включить звук, который ты помнишь. Сразу после твоего ответа он заиграет для всех: {called(named[0])}. Скажи об этом одно короткое предложение, без знака, и не пой.\n"
                if fit(text, may) == []:  # she may know better than the words do
                    return "choose", [], "Тебя просят включить музыку или звук. Выбери сама из своих звуков или мелодий шкатулки и поставь знак. Если ничего не подходит, честно скажи, что такого у тебя нет.\n"
        return None

    def note(self, text, who):
        """For her prompt: what hangs there now, and her sounds if the talk is about sounds."""
        out, home = "", self.isk().home
        self.look()
        if here := [p["title"] for p in self.plots if p["home"] == home]:
            out += "Сейчас рядом с тобой висят твои графики: " + ", ".join(f"«{t}»" for t in here) + ". Изменить последний можно инструментом plot с change=true, а сам он не меняется.\n"
        if here := [p["title"] for p in self.players if p["home"] == home]:
            out += "Рядом с тобой висят плееры со звуками: " + ", ".join(f"«{t}»" for t in here) + ". Люди сами включают их, ставят на паузу и перематывают; сверху на них видны столбики спектра и волна.\n"
        if self.meter and self.meter["home"] in (home, None):
            out += "Рядом с тобой висит анализатор: столбики и волна, по которым люди видят всё, что звучит вокруг. Он только рисует для людей. Тебе самой не видно, что на нём сейчас, так и скажи, если спросят, и не придумывай.\n"
        if self.isk().mind != "ollama":
            return out
        if here := [p["title"] for p in self.pieces if p["home"] == home]:
            out += "Сейчас рядом с тобой висят снимки, которые ты показала: " + ", ".join(f"«{t}»" for t in here) + ". Убрать их можно знаком [убрать].\n"
        if self.sound and self.sound["home"] == home:
            out += f"Сейчас рядом с тобой играет звук, который ты включила: «{self.sound['title']}».\n"
        may = self.sounds().open(who)
        if may and (NOISE.search(text) or PLAY.search(text) or fit(text, may)):
            near = (fit(text, may) or [])[:4]
            out += "Звуки, которые ты помнишь и можешь включить:\n" + "\n".join(f"- {called(e)}" for e in [*near, *[e for e in may[::-1] if e not in near]][:8]) + "\n"
        return out

    def meant(self, wishes, who):
        """What her signs mean: (pictures, a sound, whether to clear away). What there is not, or may not be shown, is left out."""
        pictures, sound, away = [], None, False
        for what, name in wishes:
            if what == "away":
                away = True
                continue
            may = self.pictures() if what == "picture" else self.sounds().open(who)
            m = re.search(r"№\s*(\d+)|^\W*(?:no\W*)?(\d+)\b", name, re.I)
            found = [e for e in may if e["n"] == int(m[1] or m[2])] if m else (fit(name, may) or [])[:1]
            if what == "sound":
                sound = found[0] if found else sound
            else:
                pictures += [e for e in found if e not in pictures]
        return pictures[:MOST], sound, away

    # --- in the world

    def look(self):
        """Forget what people have closed."""
        with self.lock:
            there = lambda p: self.exists(p["id"])
            self.pieces, self.plots, self.players = [p for p in self.pieces if there(p)], [p for p in self.plots if there(p)], [p for p in self.players if there(p)]
            if self.sound and not there(self.sound):
                self.sound = None
            if self.meter and not there(self.meter):
                self.meter = None

    def exists(self, slot):
        try:
            self.w.call("get_slot", id=slot, depth=0)
            return True
        except Exception:
            return False

    def spot(self, x, y, z, turn):
        """A place beside her as (position, rotation) in the world. Later it stays there, whatever she does."""
        t = self.w.call("get_slot_transform", id=self.place)["global"]
        p, q, k = t["position"], t["rotation"], t["scale"]["y"]
        yaw = math.atan2(2 * (q["x"] * q["z"] + q["w"] * q["y"]), 1 - 2 * (q["x"] ** 2 + q["y"] ** 2))
        s, c = math.sin(yaw), math.cos(yaw)
        a = (yaw + math.radians(turn)) / 2
        return [p["x"] + k * (x * c + z * s), p["y"] + k * (y if self.high else y - HEIGHT + ABOVE if y > SHELL[1] else -.55), p["z"] + k * (z * c - x * s)], [0, math.sin(a), 0, math.cos(a)]

    def build(self, name, at, turn, w, h, title, extra, parts, paint, scale=(1, 1, 1), under=(), links=(), board=True, folded=()):
        """folded: slots that are not seen yet. A thing with a board, a label below, links that Resonite opens after asking, and a ✕ that anybody can press. Returns the ids."""
        vec = lambda a: dict(zip("xyzw", a))
        col = lambda r, g, b, k=1: {"baseColor": {"r": r * k, "g": g * k, "b": b * k, "a": 1}, "profile": "sRGB"}
        part = lambda id, kind, **m: {"id": id, "type": kind, "members": m}
        slot = lambda id, name, pos, *c, scale=(1, 1, 1): {"id": id, "name": name, "parent": "@top", "position": vec(pos), "scale": vec(scale), "components": list(c)}
        low = h / 2 + .035
        spec = {"slots": [
            {"id": "top", "name": name, "persistent": False, "position": vec(at), "rotation": vec(turn), "scale": vec(scale), "components": [
                part("grab", "Grabbable", Scalable=True), part("box", "BoxCollider", Size=vec((w + .04, h + .04, .02))),
                part("frame_m", "PBS_Metallic", AlbedoColor=col(.78, .44, .24), EmissiveColor=col(.78, .44, .24, .2), Smoothness=.6), part("frame", "BoxMesh", Size=vec((w + .04, h + .04, .016))),
                part("red", "PBS_Metallic", AlbedoColor=col(.69, .23, .27), EmissiveColor=col(.69, .23, .27, .4), Smoothness=.5), part("knob", "BoxMesh", Size=vec((.045, .045, .02))), *extra]},
            *([slot("board", "Frame", (0, 0, 0), part("board_r", "MeshRenderer", Mesh="@frame"))] if board else []),
            slot("label", "Name", (0, -low - .012, -.004), part("label_t", "TextRenderer", Text=title, Size=.28, Color=col(1, .71, .35))),
            *(slot(f"link{i}", "Link", (0, -low - .037 - .022 * i, -.004), part(f"link{i}_t", "TextRenderer", Text=f"<u>{facts.short(x)}</u>", Size=.17, Color=col(.6, .8, 1)),
                   part(f"link{i}_c", "BoxCollider", Size=vec((.012 + .0088 * len(facts.short(x)), .02, .008))), part(f"link{i}_h", "Hyperlink", URL=x, OpenOnce=False, Reason=facts.WHY)) for i, x in enumerate(links)),
            *([slot("under", "Facts", (0, -low - .035 - .022 * len(links), -.004), part("under_t", "TextRenderer", Text="\n".join(map(plain, under)), Size=.15, Color=col(.93, .9, .85), VerticalAlign="Top"))] if under else []),
            slot("shut", "Close", (w / 2 + .02, h / 2 + .02, -.008), part("shut_r", "MeshRenderer", Mesh="@knob"), part("shut_c", "BoxCollider", Size=vec((.05, .05, .03))),
                 part("shut_b", "TouchButton", AcceptPhysicalTouch=True, AcceptRemoteTouch=True), part("shut_d", "ButtonDestroy", Target="@top")),
            slot("cross", "Text", (w / 2 + .02, h / 2 + .02, -.0195), part("cross_t", "TextRenderer", Text="✕", Size=.3, Color=col(1, .95, .88))), *parts(slot, part, col)]}
        r = self.w.call("bulk_build", undoable=False, spec={"slots": [{**s, "active": False} if s["id"] in folded else s for s in spec["slots"]]})
        if r.get("memberErrors"):
            self.w.call("destroy", id=r["ids"]["top"], undoable=False)
            raise RuntimeError(f"{r['memberErrors']}")
        ids = r["ids"]
        avatar.tie(self.w, ids["top"])
        self.w.call("run_batch", ops=[{"tool": "edit_list", "args": {"id": ids[c], "member": "Materials", "values": [{"$ref": ids[m]}], "undoable": False}} for c, m in (*([("board_r", "frame_m")] if board else []), ("shut_r", "red"), *paint)])
        return ids

    def drop(self, piece):
        with self.lock:
            self.pieces, self.plots, self.players = [p for p in self.pieces if p is not piece], [p for p in self.plots if p is not piece], [p for p in self.players if p is not piece]
            if self.sound is piece:
                self.sound = None
            if self.meter is piece:
                self.meter = None
        try:
            self.w.call("destroy", id=piece["id"], undoable=False)
        except Exception:  # somebody has closed it
            pass

    def away(self, plots=False, players=False, meter=False):
        """Take down the pictures, or the plots, or the players, or the analyser."""
        if players:
            self.turn += 1
        for p in list([self.meter] * bool(self.meter) if meter else self.players if players else self.plots if plots else self.pieces):
            self.drop(p)

    def hush(self):
        """All sounds end. The players stay, back at the beginning."""
        self.turn += 1
        with self.lock:
            p, self.sound = self.sound, None
            those = list(self.players)
        if p and p not in those:
            self.drop(p)
        for p in those:
            try:
                self.w.call("call_method", target=p["player"], method="Stop", args=[])
            except Exception:  # somebody has closed it
                pass

    def playing(self):
        """Whether one of the players sounds now, whoever has started it."""
        for p in list(self.players):
            try:
                if self.w.call("reflect_get", target=p["player"], path="IsPlaying")["value"]:
                    return True
            except Exception:
                pass
        return False

    def clear(self):
        self.away()
        self.away(plots=True)
        self.hush()
        for p in [p for p in self.players if not p["made"] or p.get("brief")]:  # what people gave her is shown only while she is there to answer for it
            self.drop(p)

    def ids(self):
        """The slots of what she shows: for her own ears none of it is a sound of the world."""
        return [p["id"] for p in [*self.pieces, *self.plots, *self.players, *([self.sound] if self.sound and self.sound not in self.players else [])]]

    def show(self, entries):
        """Hang pictures, without holding up the talk."""
        a, home = self.isk().album, self.isk().home
        threading.Thread(target=lambda: [self.hang(a.folder / e["file"], e, home) for e in entries], daemon=True).start()

    def show_with(self, e, under):
        """One picture with these lines under it."""
        a, home = self.isk().album, self.isk().home
        threading.Thread(target=self.hang, args=(a.folder / e["file"], e, home, under), daemon=True).start()

    @staticmethod
    def full(file, to):
        """A picture as sharp as it was given to her, if its original is there; else the one her eyes saw. Without hidden notes in the file, such as where a photo was taken."""
        for p in album.originals(file):
            try:
                subprocess.run([str(HERE / "voice/.venv/bin/python"), str(HERE / "flatten.py"), str(p), str(to), "full"], check=True, capture_output=True, timeout=60)
                return to
            except (OSError, subprocess.SubprocessError) as x:
                trouble("показ, оригинал не открылся:", x)
        return file

    def framed(self, url, at, turn, w, h, title, scale=(1, 1, 1), under=(), links=()):
        return self.build(self.names()[0], at, turn, w, h, title, [], lambda slot, part, col: [
            slot("image", "Image", (0, 0, -.0095), part("tex", "StaticTexture2D", URL=url), part("image_m", "UnlitMaterial", Texture="@tex"), part("quad", "QuadMesh", Size={"x": w, "y": h}),
                 part("image_r", "MeshRenderer", Mesh="@quad"), part("export", "TextureExportable", Texture="@tex"))], [("image_r", "image_m")], scale, under, links)

    def pin(self, file, title, change, size):
        """Hang a plot, without holding up her answer. A changed one takes the place of the old, wherever somebody has carried it. A new one takes the place of the last, unless that was carried away: then both stay. A board with formulas and a plot are two things: they hang on both sides of her."""
        threading.Thread(target=self._pin, args=(file, title, change, size, self.isk().home), daemon=True).start()

    def easel(self, high, wide=WIDE * LARGE, side=1):
        """Where a plot of this size belongs now: (position, rotation). A narrow one begins at the same edge, near her. side: 1 is the usual one, -1 its mirror image."""
        x, y, z, turn = BEYOND if side < 0 or self.bubble() else ASIDE  # the panel with the message is always as large as the bubble
        near = max(0, WIDE * LARGE - wide) / 2
        x, z = x - near * math.cos(math.radians(turn)), z + near * math.sin(math.radians(turn))
        return self.spot(x * side, max(y, high / 2 + FLOOR), z, turn * side)

    def carried(self, plot):
        """(where a plot is now, whether somebody has carried it there)"""
        t = self.w.call("get_slot_transform", id=plot["id"])["global"]
        if not plot["at"]:  # from before, and nobody knows
            return t, True
        return t, math.dist([t["position"][k] for k in "xyz"], plot["at"]) > .3

    def aside(self):
        """Her bubble has come or gone: what hangs beside her makes room for it or comes closer, unless somebody has carried it away."""
        try:
            with self.lock:
                self.look()
                for p in [p for p in self.plots if not self.carried(p)[1]]:
                    at, turned = self.easel(p["high"], p["wide"], p["side"])
                    self.w.call("update_slot", id=p["id"], position=dict(zip("xyz", at)), rotation=dict(zip("xyzw", turned)))
                    p["at"] = at
                for p in self.beside():
                    at, turned = self.shelf(p["side"], p["level"])
                    self.w.call("update_slot", id=p["id"], position=dict(zip("xyz", at)), rotation=dict(zip("xyzw", turned)))
                    p["at"] = at
        except Exception as x:
            trouble("график не подвинулся:", x)

    def glowing(self, film, at, turn, w, h, title, scale):
        """A panel of light, still folded; run() of the hologram opens it. h: of the picture alone."""
        top, slots, paint = self.holo.parts(film, w, h)
        return self.build(self.names()[0], at, turn, w, h + self.holo.foot(film), title, top, lambda *_: slots, paint, scale, board=False, folded=hologram.LATER)

    def _pin(self, file, title, change, size, home):
        try:
            film = self.holo and self.holo.paint(self.w, file)
            with self.lock:
                self.look()
                w = min(WIDE, size[0] * GRAIN)
                h = seen = w * size[1] / size[0]
                h += self.holo.foot(film) if film else 0
                large = min(LARGE, TALL / h)
                kind, scale = pathlib.Path(file).parent.name, (large,) * 3  # "boards" or "plots"
                old = next((p for p in reversed(self.plots) if p["kind"] == kind), None)
                side = -1 if any(p["side"] == 1 and p is not old and not self.carried(p)[1] for p in [*self.plots, *self.players, *[self.meter] * bool(self.meter)]) else 1
                t, moved = self.carried(old) if old else (None, False)
                if old and not moved:
                    side = old["side"]
                at, turned = self.easel(h * large, w * large, side)
                if old:
                    if change:
                        at, turned, scale = [t["position"][k] for k in "xyz"], [t["rotation"][k] for k in "xyzw"], [t["scale"][k] for k in "xyz"]
                    if change or not moved:
                        self.drop(old)
                while len(self.plots) >= PLOTS:
                    self.drop(self.plots[0])
                label = plain(title)[:80]
                if film:
                    try:
                        ids = self.glowing(film, at, turned, w, seen, label, scale)
                    except Exception as x:
                        trouble("голограмма не вышла:", x, 300)
                        film = None
                if not film:
                    ids = self.framed(self.w.call("import_file", world=None, path=str(file))["url"], at, turned, w, seen, label, scale)
                self.plots.append({"id": ids["top"], "kind": kind, "side": side, "title": title, "home": home, "high": h * scale[1], "wide": w * scale[0], "at": at if not (old and change) else old["at"]})
            if film:
                self.holo.play(self.w, film, ids, (w, seen), at, self.names()[0])
            print("показывает график:", title, flush=True)
        except Exception as x:  # she goes on without it
            trouble("показ не вышел:", x, 300)

    def hang(self, file, e, home, under=None):
        """under: lines below the picture; by itself, what its file tells."""
        try:
            if under is None:
                first = next(iter(album.originals(file)), None)
                under = facts.lines(e, facts.study(first) if first else {}) if "given" in e else ()
            with tempfile.TemporaryDirectory(prefix="soulkit_show_") as d, self.lock:
                file = self.full(file, pathlib.Path(d) / "full.jpg")
                self.look()
                for p in [p for p in self.pieces if p["file"] == e["file"]]:  # again: it comes back to her side
                    self.drop(p)
                while len(self.pieces) >= MOST:
                    self.drop(self.pieces[0])
                place = next(n for n in range(MOST) if n not in {p["place"] for p in self.pieces})
                w, h = measure(file)
                w, h = SIZE * w / max(w, h), SIZE * h / max(w, h)
                url, title = self.w.call("import_file", world=None, path=str(file))["url"], plain(e.get("title")) or e["at"]
                x, z, turn = PLACES[place]
                at, turned = self.spot(x, HEIGHT, z, turn)
                ids = self.framed(url, at, turned, w, h, title, under=under, links=facts.links(e) if under else ())
                self.pieces.append({"id": ids["top"], "file": e["file"], "title": title, "home": home, "place": place})
            print("показывает снимок:", title, flush=True)
        except Exception as x:  # she goes on without it
            trouble("показ не вышел:", x, 300)

    def play(self, e):
        """Let a sound be heard once she has finished speaking. One in which somebody speaks comes without a player: it is there for the one who gave it, who has asked for it now, and not for whoever presses a button later."""
        self.hush()
        threading.Thread(target=self._play, args=(self.sounds().folder / pathlib.Path(e["file"]).name, e, self.isk().home, self.turn, e.get("kind") == "speech"), daemon=True).start()

    def sing(self, made, brief=False):
        """A sound she has made herself, see soundlab.py. brief: nobody has asked for it, so its player goes by itself after a while."""
        self.hush()
        e = {"file": made["file"].name, "title": made["title"], "measured": {"seconds": made["seconds"]}, "made": True, "loop": made.get("loop"), "of": made.get("pictures"), "chirps": captions.chirps(made.get("form"))}
        threading.Thread(target=self._play, args=(made["file"], e, self.isk().home, self.turn, brief), daemon=True).start()

    def one(self, words, shot=None):
        """The picture these words name, if everybody may see it, as (file, title) for a sound made of it; without words the one that is being shown, hangs there, or came last."""
        isk, may = self.isk(), self.pictures()
        named = re.search(r"№\s*(\d+)|^\W*(\d+)\W*$", words)
        found = [e for e in may if e["n"] == int(named[1] or named[2])] if named else fit(words, may)
        if found is None:
            if shot and shot.get("file") and not shot.get("private") and not ("given" in shot and (facts.barred(shot) or facts.adult(shot))):
                return pathlib.Path(shot["file"]), plain(shot.get("given")) or "то, что мне дали"
            hang = [p["file"] for p in self.pieces if p["home"] == isk.home]
            found = [e for e in may if hang and e["file"] == hang[-1]] or may[-1:]
        return (isk.album.folder / found[0]["file"], (plain(found[0].get("title")) or found[0]["at"]) if isk.mind == "ollama" else "из альбома") if found else None

    def imported(self, file):
        if file not in self.urls:
            if file.suffix.lower() in GOOD:
                self.urls[file] = self.w.call("import_file", world=None, path=str(file))["url"]
            else:
                with tempfile.TemporaryDirectory(prefix="soulkit_play_") as d:
                    ogg = pathlib.Path(d) / "sound.ogg"
                    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(file), "-vn", "-map_metadata", "-1", "-c:a", "libvorbis", "-q:a", "6", str(ogg)], check=True, timeout=120, capture_output=True)
                    self.urls[file] = self.w.call("import_file", world=None, path=str(ogg))["url"]
        return self.urls[file]

    def shelf(self, side, level):
        """Where a player hangs: its near edge is beside her or her speech bubble, the second above it, the third farther out."""
        x, y, z, turn = NEAR[side < 0 or bool(self.bubble())]
        out = LOUDER * player.WIDE * (1.5 if level == 2 else .5) + (.1 if level == 2 else 0)
        return self.spot((x + out * math.cos(math.radians(turn))) * side, y + (level == 1) * (player.HIGH * LOUDER + .08), z - out * math.sin(math.radians(turn)), turn * side)

    def beside(self):
        """The players and the analyser that hang where they were hung."""
        return [p for p in [*self.players, *[self.meter] * bool(self.meter)] if not self.carried(p)[1]]

    def free(self, here):
        """(side, level) for one more."""
        side = here[0]["side"] if here else -1 if any(p["side"] == 1 and not self.carried(p)[1] for p in self.plots) else 1
        return side, next(n for n in range(PLAYERS) if n not in {p["level"] for p in here})

    def watch(self):
        """The analyser of the room, beside her. It hears by itself and stays until somebody closes it; asked for again, it comes back to her side."""
        threading.Thread(target=self._watch, args=(self.isk().home,), daemon=True).start()

    def _watch(self, home):
        try:
            with self.lock:
                self.look()
                if self.meter:
                    self.drop(self.meter)
                here = self.beside()
                while len(here) >= PLAYERS:
                    self.drop(here.pop(0))
                side, level = self.free(here)
                at, turned = self.shelf(side, level)
                ids = player.build(self.w, "Анализатор звука", 0, "", "", {}, self.names()[3], "room", at, turned, (LOUDER,) * 3, room=True)
                self.meter = {"id": ids["top"], "home": home, "at": at, "side": side, "level": level}
                avatar.tie(self.w, ids["top"])
            print("показывает анализатор", flush=True)
        except Exception as x:
            trouble("анализатор не вышел:", x, 400)

    def panel(self, file, url, e, title, home):
        """A player for this sound beside her, or the one that is there already. Returns its entry."""
        tag = (MADE if e.get("made") else "") + e["file"]
        if old := next((p for p in self.players if p["file"] == e["file"] and p["made"] == bool(e.get("made"))), None):
            return old
        x = player.decoded(file)
        with tempfile.TemporaryDirectory(prefix="soulkit_player_") as d:
            player.png(player.drawn(x), pathlib.Path(d) / "sound.png")
            picture = self.w.call("import_file", world=None, path=str(pathlib.Path(d) / "sound.png"))["url"]
        icons = {k: self.urls.get(k) or self.urls.setdefault(k, self.w.call("import_file", world=None, path=str(player.SIGNS / f"{k}.png"))["url"]) for k in player.ICONS}
        here = self.beside()
        while len(here) >= PLAYERS:
            self.drop(oldest := next(p for p in here if p is not self.meter))
            here.remove(oldest)
        while len(self.players) >= CARRIED:
            self.drop(self.players[0])
        side, level = self.free(here)
        at, turned = self.shelf(side, level)
        ids = player.build(self.w, title, len(x) / player.RATE, url, picture, icons, self.names()[2], tag, at, turned, (LOUDER,) * 3)
        avatar.tie(self.w, ids["top"])
        self.players.append({"id": ids["top"], "clip": ids["clip"], "player": ids["player"], "title": title, "home": home, "file": e["file"], "made": bool(e.get("made")), "of": e.get("of"), "at": at, "side": side, "level": level})
        return self.players[-1]

    def shell(self, url, e, title, home):
        x, y, z = SHELL
        ids = self.build(self.names()[1], *self.spot(x, y, z, 20), .16, .1, "♪ " + title, [
            part_("clip", "StaticAudioClip", URL=url), part_("player", "AudioClipPlayer", Clip="@clip"),
            part_("out", "AudioOutput", Source="@player", Volume=.5, MinDistance=1.0, MaxDistance=25.0, DistanceSpace="Global", DopplerLevel=0.0)],
            lambda slot, part, col: [slot("shell", "Shell", (0, 0, -.02), part("ball", "IcoSphereMesh", Radius=1.0, Subdivisions=3), part("glow", "PBS_Metallic", AlbedoColor=col(1, .54, .16), EmissiveColor=col(1, .54, .16, .9), Smoothness=.6),
                                          part("shell_r", "MeshRenderer", Mesh="@ball"), scale=(.035, .035, .02))], [("shell_r", "glow")])
        return {"id": ids["top"], "clip": ids["clip"], "player": ids["player"], "file": e["file"], "title": title, "home": home, "made": bool(e.get("made"))}

    def _play(self, file, e, home, turn, brief=False):
        """brief: its player goes some time after it is over, unless somebody has taken it or plays it again."""
        piece, guest = None, False
        try:
            url, title = self.imported(file), plain(e["title"]) or "то, что я слышала"
            self.after()
            with self.lock:
                if turn != self.turn:
                    return
                self.look()
                if brief:
                    for p in [p for p in self.beside() if p.get("brief")]:  # his last whim makes room for the new one
                        self.drop(p)
                if not brief or len(self.beside()) < PLAYERS:  # a whim drives away nothing that people have asked for
                    try:
                        old = list(self.players)
                        piece = self.panel(file, url, e, title, home)
                    except Exception as x:  # then as it was before there were players
                        trouble("плеер не вышел:", x, 400)
                if guest := bool(brief and piece and piece not in old):
                    piece["brief"] = True
                whim, brief = brief, not piece
                piece = self.sound = piece or self.shell(url, e, title, home)
            for _ in range(200):
                if "clip" not in piece or self.w.call("reflect_get", target=piece["clip"], path="IsAssetAvailable")["value"]:
                    break
                time.sleep(.05)
            else:
                raise RuntimeError("the sound does not load")
            if turn != self.turn:
                return
            if e.get("loop") and not whim:
                self.w.call("reflect_set", target=piece["player"], path="Loop", value=True)
            words = captions.hung(self.w, piece, file, self.isk().home) if e.get("chirps") and "level" in piece else None
            self.w.call("call_method", target=piece["player"], method="Play", args=[])
            if words:
                words.start(lambda: turn == self.turn)
            print("включает звук:", title, flush=True)
            end = time.time() + float((e.get("measured") or {}).get("seconds") or 60) + 1.5
            while time.time() < end and turn == self.turn and self.sound is piece:
                time.sleep(.5)
        except Exception as x:
            trouble("звук не включился:", x, 300)
        with self.lock:
            ended = piece and self.sound is piece
            if ended:
                self.sound = None
        if piece and (ended or brief) and piece not in self.players:
            self.drop(piece)
        elif guest:
            self.leaves(piece)

    def leaves(self, piece):
        """The player of a whim goes LINGER seconds after its last sound. Whoever carries it away keeps it."""
        quiet = time.time()
        try:
            while piece in self.players and time.time() - quiet < LINGER:
                time.sleep(min(1, LINGER / 4))
                with self.lock:  # not while they are being moved
                    if piece in self.players and self.carried(piece)[1]:
                        piece.pop("brief", None)
                        return
                if self.w.call("reflect_get", target=piece["player"], path="IsPlaying")["value"]:
                    quiet = time.time()
            with self.lock:
                if piece in self.players:
                    self.drop(piece)
        except Exception as x:
            trouble("плеер прихоти:", x, 300)


def part_(id, kind, **m):
    return {"id": id, "type": kind, "members": m}


def note(eyes, plate):
    """For the system prompt: that she can do it."""
    out = ""
    if eyes:
        out += ("Ты можешь показать людям снимок из своего альбома: он повиснет рядом с тобой, и его увидят все. Для этого закончи ответ знаком с номером из записей альбома, например [показать: №5], а чтобы снять снимки, знаком [убрать]. ")
    if plate:
        out += "Звук, который тебе давали послушать, ты можешь включить для всех знаком с его номером, например [включить: №2]. "
    return out + ("Эти знаки никто не видит. Ставь их, когда просят или соглашаются на твоё предложение. Вслух номеров не называй. Секретного ты так не показываешь.\n" if out else "")
