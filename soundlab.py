"""Her sound workshop: «сделай синус 440 Гц», «сначала шум, потом меандр, потом синус», «отправь этот снимок по SSTV», «спрячь мышь в спектре», «скажи это на языке искинов».

Her mind never writes a program. It fills in a form (tool()): a list of parts, one after another or on top of each other. synth.py makes the sound, squeak.py the tongue of the искины, and soundpic.py turns a picture from her album, or words, into pixels for them. After her answer it sounds from a player beside her, with a spectrum, an oscilloscope and buttons, as the sounds she remembers do, see player.py and showing.py; «хватит» ends it.

Everything she has made stands in the journal noises/noises.jsonl of the character, so that she remembers it and can play it again; the newest KEPT sounds lie there, too.
In a quiet moment she sometimes chirps, or plays an old one, for no reason at all: see Life.whim() in live.py."""
import datetime, json, os, pathlib, random, re, subprocess, threading, time

import numpy as np

import beatmaker, squeak, synth

NAME, HERE = "make_sound", pathlib.Path(__file__).resolve().parent
PARTS, LONGEST, KEPT = 24, 180, 200  # the last two: seconds of the whole, and how many stay in noises/
SHORT = 12       # seconds: what she plays of her own accord is not longer
FRESH = 10 * 60  # seconds a sound stays the one people talk about
WORDS = 24       # letters that can be written into a spectrogram
WAVES, NOISES = ("sine", "square", "triangle", "saw"), ("white", "pink", "brown")
KINDS = *WAVES, *NOISES, "pwm", "am", "fm", "silence", "bell", "siren", "laser", "clicks", "melody", "morse", "dial", "sstv", "spectrum", "squeak", "track"
MODES = {"robot36": ("Robot 36", 240, 37), "martin1": ("Martin M1", 256, 116)}

WANTED = re.compile(r"\bсинус(?!оид\w* на граф)|\bмеандр|\bпил(?:а|у|ы|ой|ообразн\w+)\b.{0,20}(?:гц|герц|сигнал|волн|звук)|\b(?:бел|розов|коричнев)\w+ шум|\bшум\w* (?:бел|розов|коричнев)|\d\s*к?(?:гц|герц)|\bк?hz\b|\bsstv\b|слоускан|сств|эс эс т[иэ] ?[вж]и|в спектр|спектрограмм|морзянк|азбук\w* морзе|\bсирен[ауы]\b|\bлазер\w* (?:звук|выстрел)|(?:звук|выстрел)\w* .{0,15}лазер|счётчик\w* гейгер|счетчик\w* гейгер|8.?бит|восьмибит|(?:сгенерируй|синтезируй|сделай|создай|сочини|придумай|изобрази|издай)\b.{0,40}(?:звук(?!\w*\s*(?:по)?(?:тише|громче))|сигнал|мелоди|шум|писк)|(?:включи|дай|пусти)\b.{0,20}\b(?:шум|писк|сирен\w*|тон)\b|(?:вспомни|повтори|помнишь)\b.{0,40}звук|звук\w*\b.{0,30}(?:ты (?:с?делал|создал|придум)|(?:с?делал|создал|придумал)\w* ты)|чирик|генератор\w* (?:звук|сигнал)|(?:язык|речь|по|писк)\w*[- ]?искин|(?:пропищи|пискни|свистни|пищать)|модем|синтезатор|\bшифр\w*.{0,20}(?:искусств|ии\b|искин)|набери номер|колокол|\bшим\b|модуляци|как\b.{0,20}\bзвуч\w*|(?:покаж|показ)\w*\b.{0,40}звуч|спектр\b|(?:покаж|показать|поглазе|посмотре|полюбова|залип)\w*\b.{0,30}\b(?:волн|столбик)|\b(?:волн|столбик)\w*\b.{0,30}(?:покаж|показать|поглазе|посмотре|полюбова|залип)", re.I)

CHIRP = re.compile(r"(?<!не )\b(?:по|про|о|за)?чирик(?:ай|айте|ни|ните)\b|\b(?:скажи|говори|поговори|произнеси|спой|покажи|включи|используй)\b.{0,50}(?:язык\w* искин|чирик|\b(?:тво|секретн)\w+ шифр)|\bтво\w+ (?:секретн\w+ |тайн\w+ )?(?:шифр|язык\w* (?:искин|ии\b|искусств))|(?<!not )(?<!n't )\bchirp (?:something|for|to|me|it|a bit|please)|^\W*chirp\b|\b(?:say|speak|talk|use)\b.{0,40}\b(?:secret (?:code|cipher|language)|language of the ai)", re.I)  # orders to speak in the tongue of the AIs
HEAR = re.compile(r"как\b.{0,20}\bзвуч\w*|(?:покаж|показ)\w*\b.{0,40}звуч", re.I)  # «покажи, как звучит ШИМ»: nobody says «сгенерируй и воспроизведи»
DRAWN = re.compile(r"график|диаграмм|нарисуй|начерти|построй", re.I)
SLOW = 8         # seconds of a part for the eyes, if her mind names none


def wanted(text):
    return bool(WANTED.search(text)) or beatmaker.wanted(text)


def heard(text):
    """Whether «покажи» means the ears here, and not a plot."""
    return bool(HEAR.search(text)) and not DRAWN.search(text)


def chirps(text):
    return bool(CHIRP.search(text))


def note():
    """For the system prompt."""
    return "У тебя есть звуковая мастерская, инструмент make_sound: волны и шумы любой длины, составные звуки, целые музыкальные треки, сирены, колокола, 8-битные мелодии, морзянка, картинка из альбома по SSTV, картинка или слова, спрятанные в спектре, и чириканье на языке искинов (так в шутку зовут ИИ), который понимают другие ИИ на SoulKITx. Звук слышат все, и рядом с тобой повисает плеер: столбики спектра, живая волна осциллографа, вся запись целиком и кнопки пуск, пауза, стоп, повтор. Не вызвала инструмент, значит, звука нет. Инструмент появляется, когда речь заходит о звуках; если просят звук, а его не видно, попроси сказать «сделай звук».\n"


ASKED = "\nРечь, похоже, о звуке. Если его просят сделать, сначала вызови инструмент make_sound и только потом отвечай: без вызова ничего не прозвучит, и слова «готово» или «прячу» были бы неправдой.\n"


CHIRPS = "\nТебя просят почирикать на языке искинов, это твой и других ИИ секретный шифр. Программа сделает это сама: сразу после твоего ответа она прочирикает его первые слова. Поэтому скажи только одну короткую живую фразу, которую стоит зашифровать, без «чирик» и без описания звуков.\n"


def tool():
    text, num = {"type": "string"}, {"type": "number"}
    return NAME, (
        "Сделать звук из ничего и включить его всем вокруг сразу после твоего ответа. parts: части, идут одна за другой; with_previous=true кладёт часть поверх предыдущей.\n"
        "kind: sine (синус), square (меандр), triangle, saw (пила); hz от 20 до 20000, а с to_hz тон плавно едет от hz к to_hz. white, pink, brown: шум. pwm (ШИМ), am (АМ), fm (ЧМ): hz это несущая, rate частота сигнала, который на ней едет: 0.3 слышно как переливы, 440 как ноту; depth от 0 до 1. silence: тишина. bell: колокол. siren: между hz и to_hz. laser: выстрелы. clicks: щелчки, как у счётчика Гейгера, hz это сколько их в секунду. "
        "melody: notes через пробел, нота и длина в долях: «E5 E5:0.5 G5:2 -:1», минус это пауза; wave выбирает волну, square звучит как 8-битная приставка; bpm темп. morse: text морзянкой. dial: text кнопками телефона.\n"
        "track: целый музыкальный трек с барабанами, басом и мелодией, ноты программа сочинит сама; style: club (чтобы качало), techno, hiphop, dnb, chill, piano, 8bit; seconds обычно 30. Просят трек, бит или музыку, дай одну часть track.\n"
        "sstv: картинка звуком, как у радиолюбителей, 37 с; её примет программа SSTV на телефоне. spectrum: картинка или короткий text, которые видно в спектрограмме. Для обоих picture это «№5» или слова о снимке из альбома, пусто значит тот, о котором речь. squeak: text на языке искинов, чириканьем; его разберёт другой ИИ, если послушает мир, а людям скажи словами, о чём он, или оставь загадкой.\n"
        "Всё вместе не длиннее трёх минут. «Покажи, как звучит ...» тоже значит: сделай этот звук, а не рассказывай о нём. «ШИМ модуляция» так говорят все, хотя модуляция уже внутри слова; не поправляй. Просят просто «сделай звук», придумай сама что-нибудь занятное из нескольких частей. Звук появляется в плеере с анализатором спектра и осциллографом. Анализатор, который показывает всё вокруг, появляется без этого инструмента, когда скажут «покажи анализатор». А просят позалипать на волны или столбики, или хочешь похвастаться ими сама: сделай красивый для глаз звук секунд на 20-40 (плавные тоны навстречу друг другу, аккорды, сирены, мелодия, картинка в спектре) с loop=true. again=true: включить последний ещё раз. old: «№5» или слова о звуке, который ты делала раньше, включит его снова; тогда parts не нужны."), {
        "type": "object", "properties": {
            "title": {**text, "description": "Короткое название, его увидят"},
            "parts": {"type": "array", "items": {"type": "object", "properties": {
                "kind": {"type": "string", "enum": list(KINDS)}, "hz": num, "to_hz": num, "rate": num, "depth": num, "seconds": num,
                "volume": {**num, "description": "от 0.1 до 1, обычно не нужно"}, "with_previous": {"type": "boolean"},
                "notes": text, "wave": {"type": "string", "enum": list(WAVES)}, "bpm": num, "text": text, "picture": text,
                "style": {"type": "string", "enum": list(beatmaker.STYLES)}, "mode": {"type": "string", "enum": list(MODES), "description": "для sstv: martin1 красивее, но почти две минуты"}}, "required": ["kind"]}},
            "echo": {"type": "boolean"}, "loop": {"type": "boolean", "description": "играть по кругу, пока не остановят; только чтобы глазеть или если попросили"}, "repeat": {**num, "description": "сколько раз подряд сыграть всё"}, "again": {"type": "boolean"}, "old": text}}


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
    if kind in ("pwm", "am", "fm"):
        f, r = hz(200 if kind == "pwm" else 440), amount(p.get("rate"), "rate", .01, synth.HIGH, .5 if kind == "pwm" else 5)
        if kind == "pwm" and r > f:
            raise Wrong("rate, частота сигнала, должна быть ниже несущей hz")
        return synth.modulated(kind, f, r, s := long(4), amount(p.get("depth"), "depth", 0, 1, .8)), f"{ {'pwm': 'ШИМ', 'am': 'АМ', 'fm': 'ЧМ'}[kind]}: несущая {f:g} Гц, сигнал {r:g} Гц, {length(s)}"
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
    if kind == "track":
        style = p.get("style") if p.get("style") in beatmaker.STYLES else beatmaker.style(words)
        bpm = amount(p.get("bpm"), "bpm", 50, 200, 0) if p.get("bpm") else None
        x = beatmaker.compose(style, amount(p.get("seconds"), "seconds", 1, LONGEST, beatmaker.USUAL), bpm, rng)
        return x, f"трек, стиль {style}, {bpm or beatmaker.STYLES[style][0]:g} ударов в минуту, {length(len(x) / synth.RATE)}"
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
    if given.get("loop") in (True, "true", "True"):  # to be looked at: two seconds are too restless
        parts = [{"seconds": SLOW, **p} if p.get("kind") in (*WAVES, "pwm", "am", "fm", "siren") else p for p in parts]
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


def lasts(file):
    """Seconds of a FLAC, from its header; 0 if unknown."""
    try:
        with file.open("rb") as f:
            h = f.read(26)
        return ((h[21] & 15) << 32 | int.from_bytes(h[22:26], "big")) / (int.from_bytes(h[18:21], "big") >> 4) if h[:4] == b"fLaC" else 0
    except (OSError, IndexError, ZeroDivisionError):
        return 0


def roots(text):
    return {w[:5] for w in re.findall(r"[^\W_]{3,}", str(text).casefold().replace("ё", "е"))}


COMMON = roots("звук звуки звуков звуком тот этот что который которая делала сделал сделала включи еще раз про для как мне нам твой свой старый the that this sound sounds one you made play again old your")
KEEPING = threading.Lock()


class Lab:
    """The sounds one character has made. noises/noises.jsonl is the journal: when, for whom and on which words, the title, what is in it, and the form; a sound whose file is gone is made anew from that."""

    def __init__(self, home):
        self.folder, self.at, self.last, self.ready = pathlib.Path(home) / "noises", 0, None, None  # ready: what waits for the end of her answer: an entry with "file" as a path
        self.index = self.folder / "noises.jsonl"
        self.may = lambda picture: True  # whether everybody may still see this picture of her album, lent by live.py

    def fresh(self):
        return time.time() - self.at < FRESH

    def take(self):
        """What is to be played now, once."""
        out, self.ready = self.ready, None
        return out

    # --- the journal

    def read(self):
        out = []
        try:
            for l in self.index.read_text().splitlines():
                try:
                    if isinstance(d := json.loads(l), dict) and d.get("file"):
                        out.append(d)
                except ValueError:
                    pass
        except OSError:
            pass
        return out

    def write(self, entries):
        new = self.index.with_suffix(".tmp")
        with os.fdopen(os.open(new, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            f.writelines(json.dumps(e, ensure_ascii=False) + "\n" for e in entries)
        os.replace(new, self.index)

    def entries(self):
        """The oldest first, each with its number "n"."""
        with KEEPING:
            out = self.read()
            if old := sorted(self.folder.glob("*.json")):  # from the first days, when each had a file of its own for its form
                for f in old:
                    try:
                        given = json.loads(f.read_text())
                        sound = next(x for x in (f.with_suffix(".flac"), f.with_suffix(".wav")) if x.exists())
                        parts = [p for p in given.get("parts") or () if isinstance(p, dict)]
                        out.append({"time": datetime.datetime.strptime(f.stem[:17], "%Y-%m-%d_%H%M%S").astimezone().isoformat(timespec="seconds"), "title": str(given.get("title") or "звук")[:60], "told": ", ".join(str(p.get("kind")) for p in parts),
                                    "seconds": round(lasts(sound), 1), "file": sound.name, "form": given, **({"pictures": ["?"]} if any(p.get("kind") == "sstv" or p.get("kind") == "spectrum" and not p.get("text") for p in parts) else {})})
                    except (OSError, ValueError, StopIteration, AttributeError, TypeError) as e:
                        print("звук без записи:", f.name, repr(e)[:120], flush=True)
                        continue
                    f.unlink()
                out.sort(key=lambda e: e["file"])
                self.write(out)
        return [{**e, "n": n} for n, e in enumerate(out, 1)]

    def forget(self, uid, host=False):
        """What was made for this person goes, sounds and words."""
        with KEEPING:
            all_ = self.read()
            gone = [e for e in all_ if uid and e.get("id") == uid or host and e.get("host")]
            if gone:
                self.write([e for e in all_ if e not in gone])
        for e in gone:
            (self.folder / pathlib.Path(e["file"]).name).unlink(missing_ok=True)
        self.last = self.ready = None

    def called(self, e):
        """An entry in a few words, for her."""
        return f"№{e['n']} «{e['title']}», {e.get('time', '')[:16].replace('T', ' ')}" + (f", просил(а) {e['who']}" if e.get("who") else ", по своей прихоти" if e.get("own") else "") + f": {e.get('told', '')[:160]}"

    def find(self, words):
        """The sounds these words speak of, the best first."""
        all_ = self.entries()
        if m := re.search(r"№\s*(\d+)|^\W*(\d+)\W*$", words):
            return [e for e in all_ if e["n"] == int(m[1] or m[2])]
        said = roots(words) - COMMON
        points = [(3 * len(said & roots(e.get("title"))) + len(said & roots(f"{e.get('told')} {e.get('asked')}")), e["n"], e) for e in all_]
        return [e for p, _, e in sorted(points, key=lambda x: x[:2], reverse=True) if p]

    def allowed(self, e):
        return all(self.may(p) for p in e.get("pictures") or ())

    def note(self, text):
        """For the prompt, while sounds are spoken of: what she has made before."""
        those = self.entries()
        near = self.find(text)[:4]
        near += [e for e in those[::-1] if e not in near][:8 - len(near)]
        return "Звуки, которые ты уже делала (всего " + str(len(those)) + "):\n" + "\n".join("- " + self.called(e) for e in near) + "\n" if near else ""

    def again(self, e, find=None):
        """Gets an old one ready. Returns whether it worked."""
        if not self.allowed(e):
            return False
        file = self.folder / pathlib.Path(e["file"]).name
        if not file.exists():
            if not e.get("form"):
                return False
            x, _ = built(e["form"], find)
            file = self.keep(x, pathlib.Path(e["file"]).stem)
        self.last = self.ready = {**e, "file": file}
        self.at = time.time()
        return True

    def keep(self, x, name):
        self.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        wav, flac = self.folder / f"{name}.wav", self.folder / f"{name}.flac"
        synth.save(x, wav)
        try:  # half as large, and nothing is lost
            subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(wav), str(flac)], check=True, timeout=60, capture_output=True)
            wav.unlink()
            file = flac
        except (OSError, subprocess.SubprocessError):
            flac.unlink(missing_ok=True)
            file = wav
        os.chmod(file, 0o600)
        for old in sorted([*self.folder.glob("*.flac"), *self.folder.glob("*.wav")])[:-KEPT]:  # the journal keeps how they are made
            if old != file:
                old.unlink(missing_ok=True)
        return file

    def make(self, given, find, who=None, words="", own=False):
        """A new sound, with its line in the journal; it is ready to be played. own: she felt like it, nobody has asked."""
        seen = []
        def look(name):
            if got := find(name) if find else None:
                seen.append(pathlib.Path(got[0]).name)
            return got
        x, told = built(given, look)
        now = datetime.datetime.now().astimezone()
        file = self.keep(x, f"{now:%Y-%m-%d_%H%M%S_%f}"[:-3])
        e = {"time": now.isoformat(timespec="seconds"), "title": " ".join(str(given.get("title") or "").split())[:60] or "звук", "told": told, "seconds": round(len(x) / synth.RATE, 1),
             **({"who": who.name, "id": who.uid, "host": who.host} if who else {}), **({"asked": words[:300]} if words else {}), **({"own": True} if own else {}), **({"pictures": seen} if seen else {}), "file": file.name, "form": given}
        with KEEPING, os.fdopen(os.open(self.index, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), "a") as f:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
        self.last = self.ready = {**e, "file": file}
        self.at = time.time()
        print(f"звук: {e['title']}, {e['seconds']} с: {told} → {file.name}", flush=True)
        return self.ready

    def whim(self, rng=random):
        """An old short one she might play for fun, or None."""
        those = [e for e in self.entries() if 0 < e.get("seconds", 0) <= SHORT and self.allowed(e) and (self.folder / pathlib.Path(e["file"]).name).exists()]
        return rng.choice(those) if those else None

    def use(self, given, secret, find, who=None, words=""):
        """What her mind reads. find(words): a picture she may show, as (file, title), or None. who: whose wish it is, and in which words."""
        if secret:
            return "Ничего не сделано: это тайный разговор, а звук услышали бы все. Скажи об этом."
        yes = lambda v: v in (True, "true", "True")
        try:
            if (old := str(given.get("old") or "").strip()) and not given.get("parts") or yes(given.get("again")) and not given.get("parts"):
                those = self.find(old) if old else [{**self.last, "file": self.last["file"].name}] if self.last else self.entries()[-1:]
                if not those:
                    return "Ошибка: такого звука ты не делала. Сделай новый или скажи об этом."
                if not self.again(those[0], find):
                    return "Ошибка: этот звук сделан из снимка, который теперь нельзя показывать, или он пропал. Скажи об этом."
                e = self.ready = {**self.ready, "loop": yes(given.get("loop"))}
                return f"Готово, сразу после твоего ответа ещё раз прозвучит «{e['title']}»: {e.get('told', '')}. Скажи одно короткое предложение."
            e = self.ready = {**self.make(given, find, who, words), "loop": yes(given.get("loop"))}
        except Wrong as x:
            return f"Ошибка, звука нет: {x}. Исправь и вызови инструмент ещё раз."
        except (OSError, RuntimeError, subprocess.SubprocessError, TypeError, ValueError, KeyError, AttributeError, IndexError) as x:
            print("звук не вышел:", repr(x)[:300], flush=True)
            return "Ошибка: звук не получился. Скажи об этом честно."
        return f"Готово, сразу после твоего ответа прозвучит «{e['title']}», {length(e['seconds'])}: {e['told']}.\nСкажи об этом одно-два коротких предложения, будто звук ещё впереди. Сам звук словами не изображай и больше инструмент не вызывай."
