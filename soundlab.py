"""Her sound workshop: «сделай синус 440 Гц», «сначала шум, потом меандр, потом синус», «отправь этот снимок по SSTV», «спрячь мышь в спектре», «скажи это на языке искинов».

Her mind never writes a program. It fills in a form (tool()): a list of parts, one after another or on top of each other. synth.py makes the sound, squeak.py the tongue of the искины, and soundpic.py turns a picture from her album, or words, into pixels for them. After her answer it comes out of the small shell beside her, as the sounds she remembers do, see showing.py; «хватит» ends it.

Everything she has made stays in noises/ of the character, the newest KEPT of them, each with its form."""
import datetime, json, os, pathlib, re, subprocess, time

import numpy as np

import squeak, synth

NAME, HERE = "make_sound", pathlib.Path(__file__).resolve().parent
PARTS, LONGEST, KEPT = 24, 180, 200  # the last two: seconds of the whole, and how many stay in noises/
FRESH = 10 * 60  # seconds a sound stays the one people talk about
WORDS = 24       # letters that can be written into a spectrogram
WAVES, NOISES = ("sine", "square", "triangle", "saw"), ("white", "pink", "brown")
KINDS = *WAVES, *NOISES, "silence", "bell", "siren", "laser", "clicks", "melody", "morse", "dial", "sstv", "spectrum", "squeak"
MODES = {"robot36": ("Robot 36", 240, 37), "martin1": ("Martin M1", 256, 116)}

WANTED = re.compile(r"\bсинус(?!оид\w* на граф)|\bмеандр|\bпил(?:а|у|ы|ой|ообразн\w+)\b.{0,20}(?:гц|герц|сигнал|волн|звук)|\b(?:бел|розов|коричнев)\w+ шум|\bшум\w* (?:бел|розов|коричнев)|\d\s*к?(?:гц|герц)|\bк?hz\b|\bsstv\b|слоускан|сств|эс эс т[иэ] ?[вж]и|в спектр|спектрограмм|морзянк|азбук\w* морзе|\bсирен[ауы]\b|\bлазер\w* (?:звук|выстрел)|(?:звук|выстрел)\w* .{0,15}лазер|счётчик\w* гейгер|счетчик\w* гейгер|8.?бит|восьмибит|(?:сгенерируй|синтезируй|сделай|создай|сочини|придумай|изобрази|издай)\b.{0,40}(?:звук(?!\w*\s*(?:по)?(?:тише|громче))|сигнал|мелоди|шум|писк)|(?:включи|дай|пусти)\b.{0,20}\b(?:шум|писк|сирен\w*|тон)\b|генератор\w* (?:звук|сигнал)|(?:язык|речь|по|писк)\w*[- ]?искин|(?:пропищи|пискни|прочирикай|свистни|пищать)|модем|синтезатор|набери номер|колокол", re.I)


def wanted(text):
    return bool(WANTED.search(text))


def note():
    """For the system prompt."""
    return "У тебя есть звуковая мастерская, инструмент make_sound: волны и шумы любой длины, составные звуки, сирены, колокола, 8-битные мелодии, морзянка, картинка из альбома по SSTV, картинка или слова, спрятанные в спектре, и чириканье на языке искинов (так в шутку зовут ИИ), который понимают другие ИИ на SoulKITx. Звук слышат все. Не вызвала инструмент, значит, звука нет. Инструмент появляется, когда речь заходит о звуках; если просят звук, а его не видно, попроси сказать «сделай звук».\n"


ASKED = "\nРечь, похоже, о звуке. Если его просят сделать, сначала вызови инструмент make_sound и только потом отвечай: без вызова ничего не прозвучит, и слова «готово» или «прячу» были бы неправдой.\n"


def tool():
    text, num = {"type": "string"}, {"type": "number"}
    return NAME, (
        "Сделать звук из ничего и включить его всем вокруг сразу после твоего ответа. parts: части, идут одна за другой; with_previous=true кладёт часть поверх предыдущей.\n"
        "kind: sine (синус), square (меандр), triangle, saw (пила); hz от 20 до 20000, а с to_hz тон плавно едет от hz к to_hz. white, pink, brown: шум. silence: тишина. bell: колокол. siren: между hz и to_hz. laser: выстрелы. clicks: щелчки, как у счётчика Гейгера, hz это сколько их в секунду. "
        "melody: notes через пробел, нота и длина в долях: «E5 E5:0.5 G5:2 -:1», минус это пауза; wave выбирает волну, square звучит как 8-битная приставка; bpm темп. morse: text морзянкой. dial: text кнопками телефона.\n"
        "sstv: картинка звуком, как у радиолюбителей, 37 с; её примет программа SSTV на телефоне. spectrum: картинка или короткий text, которые видно в спектрограмме. Для обоих picture это «№5» или слова о снимке из альбома, пусто значит тот, о котором речь. squeak: text на языке искинов, чириканьем; его разберёт другой ИИ, если послушает мир, а людям скажи словами, о чём он, или оставь загадкой.\n"
        "Всё вместе не длиннее трёх минут. Просят просто «сделай звук», придумай сама что-нибудь занятное из нескольких частей. again=true: включить последний ещё раз."), {
        "type": "object", "properties": {
            "title": {**text, "description": "Короткое название, его увидят"},
            "parts": {"type": "array", "items": {"type": "object", "properties": {
                "kind": {"type": "string", "enum": list(KINDS)}, "hz": num, "to_hz": num, "seconds": num,
                "volume": {**num, "description": "от 0.1 до 1, обычно не нужно"}, "with_previous": {"type": "boolean"},
                "notes": text, "wave": {"type": "string", "enum": list(WAVES)}, "bpm": num, "text": text, "picture": text,
                "mode": {"type": "string", "enum": list(MODES), "description": "для sstv: martin1 красивее, но почти две минуты"}}, "required": ["kind"]}},
            "echo": {"type": "boolean"}, "repeat": {**num, "description": "сколько раз подряд сыграть всё"}, "again": {"type": "boolean"}}}


class Wrong(Exception):
    pass


def amount(v, name, low, high, usual=None):
    """A number, also as «1 кГц» or «500 мс»."""
    if v in (None, ""):
        if usual is None:
            raise Wrong(f"не хватает {name}")
        return usual
    m = re.fullmatch(r"\s*(-?\d+(?:[.,]\d+)?)\s*(\D*)", str(v))
    if not m:
        raise Wrong(f"{name} должно быть числом, а не «{str(v)[:30]}»")
    unit = m[2].strip().casefold()
    x = float(m[1].replace(",", ".")) * (1000 if unit in ("кгц", "khz", "k", "к") else .001 if unit in ("мс", "ms") else 60 if unit in ("мин", "min", "минут", "минуты", "минута") else 1)
    if not low <= x <= high:
        if name.endswith("hz") and x > high:
            raise Wrong(f"{x / 1000:g} кГц не услышит никто, даже мышь: можно до {high / 1000:g} кГц. Возможно, человек имел в виду {x / 1000:g} Гц; переспроси или сделай так и скажи об этом")
        raise Wrong(f"{name} может быть от {low:g} до {high:g}, а не {x:g}")
    return x


def pixels(*what):
    p = subprocess.run([str(HERE / "voice/.venv/bin/python"), str(HERE / "soundpic.py"), *map(str, what)], capture_output=True, timeout=60)
    if p.returncode:
        raise RuntimeError(p.stderr.decode(errors="replace").strip()[-200:])
    return p.stdout


def bright(raw, rows):
    wide = int.from_bytes(raw[:2], "big")
    return np.frombuffer(raw[2:], np.uint8).reshape(rows, wide) / 255


def length(s):
    out = f"{s:.1f} с".replace(".0 ", " ")
    return out.replace(".", ",") if out.endswith(chr(0x441)) else out


def part(p, find, rng):
    """(the sound of one part, what it is in words)"""
    kind, hz = str(p.get("kind") or "").strip().casefold(), lambda usual, name="hz": amount(p.get(name), name, synth.LOW, synth.HIGH, usual)
    long = lambda usual: amount(p.get("seconds"), "seconds", .02, LONGEST, usual)
    words = " ".join(str(p.get("text") or "").split())
    if kind in WAVES:
        f, to, s = hz(440), hz(0, "to_hz") if p.get("to_hz") not in (None, "", 0) else None, long(2)
        called = {"sine": "синус", "square": "меандр", "triangle": "треугольник", "saw": "пила"}[kind]
        return synth.tone(kind, f, s, to), f"{called} {f:g}{f'→{to:g}' if to else ''} Гц, {length(s)}"
    if kind in NOISES:
        return synth.noise(kind, s := long(2), rng), f"{ {'white': 'белый', 'pink': 'розовый', 'brown': 'коричневый'}[kind]} шум, {length(s)}"
    if kind == "silence":
        return np.zeros(round(long(1) * synth.RATE)), "тишина"
    if kind == "bell":
        return synth.bell(f := hz(660), s := long(4)), f"колокол, {length(s)}"
    if kind == "siren":
        return synth.siren(hz(500), hz(1100, "to_hz"), s := long(6)), f"сирена, {length(s)}"
    if kind == "laser":
        return synth.laser(hz(3000), hz(200, "to_hz"), s := long(1.1)), f"лазер, {length(s)}"
    if kind == "clicks":
        return synth.clicks(amount(p.get("hz"), "hz", .2, 200, 8), s := long(5), rng), f"щелчки, {length(s)}"
    if kind == "melody":
        notes = []
        for n in re.split(r"[\s,;|]+", str(p.get("notes") or "").strip()):
            name, _, beats = n.partition(":")
            if not n:
                continue
            if (f := synth.pitch(name)) is None:
                raise Wrong(f"ноты «{name}» не бывает; пиши C5, F#4, Bb3 или «-»")
            notes.append((f, amount(beats, "длина ноты", .05, 16, 1)))
        if not notes:
            raise Wrong("у мелодии нет нот, дай notes")
        beat = 60 / amount(p.get("bpm"), "bpm", 30, 400, 140)
        if sum(b for _, b in notes) * beat > LONGEST:
            raise Wrong("мелодия длиннее трёх минут")
        return synth.melody(notes, p.get("wave") if p.get("wave") in WAVES else "square", beat), f"мелодия, нот: {sum(bool(f) for f, _ in notes)}"
    if kind in ("morse", "dial", "squeak"):
        if not words:
            raise Wrong(f"для {kind} нужен text")
        if kind == "squeak":
            return squeak.say(words), f"язык искинов: «{words[:squeak.MOST]}»"
        x = synth.keyed(words[:120], hz(700)) if kind == "morse" else synth.dialled(words[:40])
        if not len(x):
            raise Wrong(f"в «{words[:30]}» нет ничего, что можно так передать")
        return x, f"морзянка: «{words[:120]}»" if kind == "morse" else f"набор номера {words[:40]}"
    if kind == "spectrum" and words and not p.get("picture"):
        if len(words) > WORDS:
            raise Wrong(f"в спектр помещается до {WORDS} букв")
        return synth.painted(bright(pixels("words", words, 100, 1500), 100), 1500, 7000), f"в спектре написано «{words}»"
    if kind in ("sstv", "spectrum"):
        got = find(str(p.get("picture") or "")) if find else None
        if not got:
            raise Wrong("такого снимка в альбоме нет или его нельзя показывать. Скажи об этом или возьми другой")
        file, title = got
        if kind == "spectrum":
            return synth.painted(bright(pixels("grey", file, 200, 750), 200)), f"в спектре спрятан снимок «{title}»"
        mode = p.get("mode") if p.get("mode") in MODES else "robot36"
        called, high, _ = MODES[mode]
        return synth.sstv(np.frombuffer(pixels("colour", file, 320, high), np.uint8).reshape(high, 320, 3), mode), f"снимок «{title}» по SSTV, режим {called}"
    raise Wrong(f"kind «{kind[:20]}» не бывает, выбери из списка")


def built(given, find, rng=None):
    """(the whole sound, what is in it in words)"""
    parts, rng = given.get("parts"), rng or np.random.default_rng()
    if isinstance(parts, str):
        try:
            parts = json.loads(parts)
        except ValueError:
            parts = None
    parts = [parts] if isinstance(parts, dict) else parts
    if not isinstance(parts, list) or not parts or not all(isinstance(p, dict) for p in parts):
        raise Wrong("нет ни одной части, дай parts")
    if len(parts) > PARTS:
        raise Wrong(f"частей может быть до {PARTS}")
    at = end = 0
    laid, told = [], []
    for p in parts:
        x, words = part(p, find, rng)
        v = amount(p.get("volume"), "volume", 0, 100, 1)
        x = x * min(1, max(.05, v / 100 if v > 1 else v))
        over = p.get("with_previous") in (True, "true", "True") and laid
        at = at if over else end
        end = max(end, at + len(x))
        if end > LONGEST * synth.RATE:
            raise Wrong("всё вместе длиннее трёх минут, сделай короче")
        laid.append((at, x))
        told.append(("вместе с этим " if over else "") + words)
    out = np.zeros(end)
    for a, x in laid:
        out[a:a + len(x)] += x
    times = round(amount(given.get("repeat"), "repeat", 0, 1000, 1)) or 1
    times = max(1, min(times, int(LONGEST * synth.RATE / max(end, 1))))
    out = np.tile(out, times)
    if given.get("echo") in (True, "true", "True"):
        out = synth.echoed(out)
        told.append("с эхом")
    if times > 1:
        told.append(f"всё {times} раз подряд")
    return synth.finish(out), "; ".join(told)


class Lab:
    """The sounds one character has made."""

    def __init__(self, home):
        self.folder, self.at, self.last, self.ready = pathlib.Path(home) / "noises", 0, None, None  # ready: what waits for the end of her answer: {"file", "title", "seconds"}

    def fresh(self):
        return time.time() - self.at < FRESH

    def take(self):
        """What is to be played now, once."""
        out, self.ready = self.ready, None
        return out

    def keep(self, x, given):
        self.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        name = f"{datetime.datetime.now():%Y-%m-%d_%H%M%S_%f}"[:-3]
        wav, flac = self.folder / f"{name}.wav", self.folder / f"{name}.flac"
        synth.save(x, wav)
        try:  # half as large, and nothing is lost
            subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(wav), str(flac)], check=True, timeout=60, capture_output=True)
            wav.unlink()
            file = flac
        except (OSError, subprocess.SubprocessError):
            flac.unlink(missing_ok=True)
            file = wav
        (self.folder / f"{name}.json").write_text(json.dumps(given, ensure_ascii=False, indent=1))
        for f in self.folder.glob(name + ".*"):
            os.chmod(f, 0o600)
        for old in sorted(self.folder.glob("*.json"))[:-KEPT]:
            for f in self.folder.glob(old.stem + ".*"):
                f.unlink(missing_ok=True)
        return file

    def use(self, given, secret, find):
        """What her mind reads. find(words): a picture she may show, as (file, title), or None."""
        if secret:
            return "Ничего не сделано: это тайный разговор, а звук услышали бы все. Скажи об этом."
        if given.get("again") in (True, "true", "True") and not given.get("parts"):
            if not self.last or not self.last["file"].exists():
                return "Ошибка: повторять нечего, звуков ещё не было. Сделай новый."
            self.ready, self.at = self.last, time.time()
            return f"Готово, сразу после твоего ответа ещё раз прозвучит «{self.last['title']}». Скажи одно короткое предложение."
        try:
            x, told = built(given, find)
            title = " ".join(str(given.get("title") or "").split())[:60] or "звук"
            file = self.keep(x, given)
        except Wrong as e:
            return f"Ошибка, звука нет: {e}. Исправь и вызови инструмент ещё раз."
        except (OSError, RuntimeError, subprocess.SubprocessError, TypeError, ValueError, KeyError, AttributeError, IndexError) as e:
            print("звук не вышел:", repr(e)[:300], flush=True)
            return "Ошибка: звук не получился. Скажи об этом честно."
        seconds = len(x) / synth.RATE
        self.last = self.ready = {"file": file, "title": title, "seconds": seconds}
        self.at = time.time()
        print(f"звук: {title}, {seconds:.1f} с →", file.name, flush=True)
        return f"Готово, сразу после твоего ответа прозвучит «{title}», {length(seconds)}: {told}.\nСкажи об этом одно-два коротких предложения, будто звук ещё впереди. Сам звук словами не изображай и больше инструмент не вызывай."
