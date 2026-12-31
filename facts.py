"""What a picture that was given to her tells about itself: its file name (origin.py reads artist and title from it), its size, and the hidden notes in the file, EXIF and the like. She can show that under the picture, tell it, and wipe the notes out of her copy.

exiftool reads and wipes; it runs in a sandbox (bwrap), for the files come from strangers.
Names and user numbers in the notes never reach her mind, she only learns that there are some: VRChat writes into every screenshot who took it, and that is for people to tell, not for a file. The one who brought the picture may ask to see them: then they stand under it in the world, and still not in her mind.
Where a photo was taken is told only to the one who brought it, and only if that person asks for it."""
import datetime, functools, json, os, pathlib, re, shutil, subprocess, tempfile

import album, finder, geo, origin, people, photo

NAME = "picture_info"
BARRED = pathlib.Path(__file__).resolve().parent / "blocked_artists.txt"  # one artist or file name per line; # begins a remark. Read anew each time
WANTED = re.compile(r"\bexif|метаданн|\bgps\b|координат|геометк|локаци|в как\w+ (?:это )?(?:город|стран)\w*|что за (?:город|стран)|где (?:это |она |оно |он )?(?:был[аои]? )?(?:снят|сдела)|место съ[её]мки|чем (?:это )?(?:снят|сня)|какой камер|какая камер|(?:размер|имя|название|вес)\w* файл|разрешени|сколько весит|(?:скрыт|личн|приватн)\w+ (?:данн|замет|информ)|в каком (?:это )?мире|что (?:это )?за мир|какой это мир|где это (?:было|мы)|кто (?:это |её |его )?(?:снял|сфотографировал|фотографировал|фотограф)|кто (?:это |её |его )?(?:нарисовал|рисовал|автор|художни)|художник|автор\w* (?:картин|рисун|арт)|откуда (?:эта |этот |это )?(?:картин|рисун|арт|фото)|(?:сотри|удали|очисти|вычисти|убери)\w* .{0,30}(?:данн|exif|gps|мест|метк|координат)", re.I)
PLACE = re.compile(r"\bgps\b|город|стран[аеы]\b|координат|геометк|локаци|место|местоположен|где .{0,20}(?:снят|сдела)", re.I)  # the person asks for exactly this
NAMES = re.compile(r"(?:скрыт|личн|приватн)\w+ (?:данн|замет|информ)|метаданн|\bexif|\bимя(?! файла)|\bимена|\bник(?:а|и|ом)?\b|автор|фотограф|кто .{0,20}(?:снял|снимал)|\bвсе данн", re.I)  # and here for the names


SIGNED = ("Author", "AuthorID", "Artist", "Creator", "OwnerName", "By-line", "XPAuthor", "Copyright", "SerialNumber")  # fields that say whose it is


WARNED = re.compile(r"спрятан|скрыт|\bсотр|\bст[её]р|\bстир|координат|\bgps|метаданн", re.I)  # she has spoken of what the file hides
TASK = re.compile(r"сотр\w*|стер\w*|стёр\w*|стир\w*|удал\w*|убер\w*|очист\w*|скрыт\w*|данн\w*|мест\w*|координат\w*|город\w*|стран\w*|снят\w*|снять|снима\w*|съ[её]м\w*|лучше|совет\w*|улучш\w*|художник\w*|автор\w*|нарисов\w*|камер\w*|файл\w*|размер\w*|имя|названи\w*|exif|gps|кто|что|чем|где|как\w*|мир\w*|сво\w*|принес\w*|принёс\w*|тот|того|той|там|оттуда|отсюда|нее|неё|нём|нем|вот|для|мне|мой|тут|вон|под|над|при|про|без|или|еще|ещё|уже|так|был|она|они|нам|нас|вас|вам|его|раз|дай|пожалуйста", re.I)  # what is asked for, and not which picture
WHO_DREW = re.compile(r"кто .{0,20}(?:рисов|автор|художни)|художник|\bавтор|чья .{0,15}(?:работ|картин|рук)|чей .{0,15}(?:рисун|арт)|откуда .{0,15}(?:картин|рисун|арт)", re.I)
WIPE = re.compile(r"(?:сотр|удал|очист|вычист|убер)\w* .{0,30}(?:данн|exif|gps|мест|метк|координат|заметк|локаци)", re.I)
SHOWS = re.compile(r"\bпокаж|\bповес|\bубер", re.I)  # showing.py does that
YES = re.compile(r"^\W*(?:да|ага|угу|конечно|верно|правильно|именно|точно|она|её|ее|эту|эта|стирай|сотри|давай)\b(?!.*\bне\b)", re.I)
PLAIN = re.compile(r"фот\w*|сним\w*|картин\w*|изображен\w*|скрин\w*|рисун\w*|последн\w*|мо[йяеёию]\w*|эт[аоиу]\w*|его|её|ее|она|оно", re.I)  # words that do not say which picture


@functools.cache
def ready():
    return bool(shutil.which("exiftool") and shutil.which("bwrap"))


def wanted(text):
    return bool(WANTED.search(text) or WHO_DREW.search(text))


def exiftool(folder, *args):
    """Run it where it sees nothing but its own programs and this one folder."""
    return subprocess.run(["bwrap", "--unshare-all", "--die-with-parent", "--clearenv", "--setenv", "PATH", "/usr/bin:/usr/bin/vendor_perl:/usr/bin/site_perl", "--setenv", "LC_ALL", "C.UTF-8", "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib", "/lib64", "--symlink", "usr/bin", "/bin",
                           "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--bind", str(folder), "/pictures", "--chdir", "/pictures", "exiftool", *args], capture_output=True, text=True, timeout=30)


def number(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def notes(file):
    """Everything exiftool finds, by the names of the fields. Not to be passed on as it is."""
    with tempfile.TemporaryDirectory(prefix="soulkit_facts_") as d:
        shutil.copyfile(file, pathlib.Path(d) / "picture")
        got = json.loads(exiftool(d, "-json", "-n", "picture").stdout)[0]
    try:  # VRCX, a companion of VRChat, puts its own notes into the description
        more = json.loads(str(got.get("Description") or ""))
        got["vrcx"] = more if isinstance(more, dict) and ("world" in more or "players" in more) else {}
    except ValueError:
        got["vrcx"] = {}
    return got


def tidy(v, most=60):
    return " ".join(str(v or "").replace("<", " ").split())[:most]


def hidden(file):
    """The names and numbers in the notes, as lines for the one who brought the picture. Never for her mind."""
    try:
        got = notes(file)
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return []
    known = lambda v: v if isinstance(v, dict) else {}
    a, w, there = known(got["vrcx"].get("author")), known(got["vrcx"].get("world")), got["vrcx"].get("players")
    who = [t for t in dict.fromkeys(tidy(v) for v in (got.get("Author"), a.get("displayName"), *(got.get(k) for k in SIGNED[2:]))) if t]
    ids = [t for t in dict.fromkeys(tidy(v) for v in (got.get("AuthorID"), a.get("id"), got.get("WorldID"), w.get("id"))) if t]
    there = [t for p in there if (t := tidy(known(p).get("displayName")))] if isinstance(there, list) else []
    return ([f"Имя в файле: {', '.join(who)}"[:160]] if who else []) + [f"ID: {t}" for t in ids] + ([f"Кто был рядом: {', '.join(there[:12])}" + (f" +{len(there) - 12}" if len(there) > 12 else "")] if there else [])


def study(file):
    """{"kind", "size", "bytes", "camera", "taken", "how", "place", "world", "names"}: what is known. Only these fields: the rest of the notes is not passed on."""
    file = pathlib.Path(file)
    out = {"bytes": file.stat().st_size}
    if not ready():
        return out
    try:
        got = notes(file)
    except (OSError, ValueError, IndexError, subprocess.SubprocessError) as e:
        print("сведения о файле не вышли:", repr(e)[:200], flush=True)
        return out
    word = lambda *names: next((t for n in names if (t := tidy(got.get(n)))), "")
    w, h = number(got.get("ImageWidth")), number(got.get("ImageHeight"))
    out |= {"kind": word("FileType").removeprefix("Extended "), **({"size": [int(w), int(h)]} if w and h else {})}
    make, model = word("Make"), word("Model")
    if camera := model if model.lower().startswith(make.lower()) else f"{make} {model}".strip():
        out |= {"camera": camera, "device": True}  # a real camera or phone, and not a program
    elif word("CreatorTool", "Software"):
        out["camera"] = word("CreatorTool", "Software")
    if m := re.match(r"(\d{4}):(\d\d):(\d\d) (\d\d:\d\d)", word("DateTimeOriginal", "CreateDate", "DateTime")):
        if m[1] > "1900":
            out["taken"] = f"{m[1]}-{m[2]}-{m[3]} {m[4]}"
    how = []
    if t := number(got.get("ExposureTime")):
        how.append(f"1/{round(1 / t)} s" if t < .5 else f"{t:g} s")
    how += [f"{sign}{v:g}{end}" for sign, key, end in (("f/", "FNumber", ""), ("ISO ", "ISO", ""), ("", "FocalLength", " mm")) if (v := number(got.get(key)))]
    if how:
        out["how"] = ", ".join(how)
    a, b = number(got.get("GPSLatitude")), number(got.get("GPSLongitude"))
    if a is not None and b is not None and (a or b) and abs(a) <= 90 and abs(b) <= 180:
        out["place"] = [round(a, 6), round(b, 6)]
    world = got["vrcx"].get("world")
    if world := word("WorldDisplayName") or tidy(world.get("name") if isinstance(world, dict) else ""):
        out["world"] = world
    if got["vrcx"] or got.get("WorldID"):
        out["vrchat"] = True
    if got["vrcx"] or any(got.get(k) for k in SIGNED):
        out["names"] = True
    return out


def hides(f):
    return any(k in f for k in ("place", "names", "camera", "taken", "world", "how", "vrchat"))


def wipe(file):
    """Take all notes out of a picture without touching a single pixel. Only how it is to be turned and its colours stay. Returns whether that worked."""
    file = pathlib.Path(file)
    with tempfile.TemporaryDirectory(prefix="soulkit_wipe_") as d:
        shutil.copyfile(file, pathlib.Path(d) / "picture")
        r = exiftool(d, "-all=", "--icc_profile:all", "-tagsfromfile", "@", "-Orientation", "-o", "clean", "picture")
        clean = pathlib.Path(d) / "clean"
        if r.returncode or not clean.exists() or not clean.stat().st_size:
            print("заметки в файле не стёрлись:", r.stderr.strip()[-200:], flush=True)
            return False
        if hides(study(clean)):
            return False
        new = file.with_name(file.name + ".new")
        shutil.copyfile(clean, new)
        os.chmod(new, 0o600)
        os.replace(new, file)
    return True


# --- in words

def weight(n):
    return f"{n / 1e6:.1f} МБ" if n >= 1e6 else f"{max(1, round(n / 1e3))} КБ"


def day(seconds):
    return f"{datetime.datetime.fromtimestamp(seconds):%Y-%m-%d %H:%M}"


def name(e):
    """The file name as it was. Pictures from before it was kept have it without its ending."""
    return " ".join(re.sub(r"<[^>]*>", "", str(e.get("name") or e.get("given") or "")).replace("<", " ").split())[:160]


def adult(e):
    """The site has marked it as a picture for adults: not for a wall that everybody sees."""
    return bool((e.get("found") or {}).get("adult"))


def barred(e):
    """Somebody has asked that this picture, or anything by this artist, is not shown around. She may still remember it and talk about it."""
    try:
        no = {t for line in BARRED.read_text().splitlines() if (t := line.partition("#")[0].strip().casefold())}
    except FileNotFoundError:
        return False
    o, whole = source(e), name(e).casefold()
    return bool(no & {x.casefold() for x in (whole, origin.ENDING.sub("", whole), str(e.get("file", "")), o.get("artist", ""), o.get("poster", ""), *o.get("others", [])) if x})


def source(e):
    """Who made it and where it was posted: from the file name, or as FuzzySearch has found it."""
    return origin.read(name(e)) or e.get("found") or {}


def seek(book, e, f):
    """Ask FuzzySearch who drew it, once. For photos and screenshots there is nobody to find, and a secret picture stays here. Returns why it could not be asked, or ""."""
    if "given" not in e or source(e) or "found" in e or f.get("device") or elsewhere(e, f):
        return ""
    if e.get("secret") is not False or e.get("private"):
        return " Имя файла о художнике ничего не говорит, а искать секретную картинку в чужой базе ты не станешь: её пришлось бы туда отправить. Так и скажи."
    if not finder.ready():
        return " Имя файла о художнике ничего не говорит. Не гадай, кто это, скажи, что не знаешь."
    found = finder.find(book.folder / e["file"])
    if found is not None:
        e["found"] = found
        if e.get("shot"):
            e["shot"]["found"] = found
        else:
            book.change({e["file"]: {"found": found}})
        return ""
    return " Имя файла о художнике ничего не говорит, а база картинок FuzzySearch сейчас не ответила. Скажи, что посмотреть не вышло и можно спросить позже. Не гадай, кто это."


def lines(e, f, more=False):
    """What stands under a picture in the world. more: also what the camera wrote into it. The place never stands here by itself."""
    o = source(e)
    out = [name(e)[:90], " · ".join(x for x in (f.get("kind"), "{}×{}".format(*f["size"]) if "size" in f else "", weight(f["bytes"]) if "bytes" in f else "") if x)]
    out += [f"{k}: {v[:80]}" for k, v in (("Дата", day(o["date"]) if "date" in o else ""), ("Похоже, художник" if o.get("sure") is False or o.get("others") and not o.get("named") else "Художник", o.get("artist", "")), ("Ещё выложили", ", ".join(o.get("others", []))), ("Выложил", o.get("poster", "")), ("Название", o.get("title", "")), ("Сайт", o.get("site", ""))) if v]
    if more:
        out += [f"{k}: {v}" for k, v in (("Снято", f.get("taken")), ("Камера", f.get("camera")), ("Съёмка", f.get("how")), ("Снято в мире", f.get("world"))) if v]
    return [x for x in out if x]


WHY = "Откуда эта картинка"  # stands in the question of Resonite whether to open the link
PAGES = {"DeviantArt": "https://www.deviantart.com/", "FurAffinity": "https://www.furaffinity.net/user/"}  # of the one who posted it


def links(e):
    """What can be pressed beside those lines: the page of the picture, and of the one who posted it, for a picture may be gone from there. Only addresses made here, from a number or a plain name."""
    o = source(e)
    who = str(o.get("poster") or o.get("artist") or "")
    out = [o.get("link") or "", PAGES[o["site"]] + who if "found" not in e and o.get("site") in PAGES and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._~-]*", who) else ""]
    return [x for x in out if re.fullmatch(r"https://[a-z0-9.]+/[A-Za-z0-9/._~-]+", x)]


def short(link):
    """As it stands there to be read."""
    return re.sub(r"^https://(?:www\.)?|/$", "", link)


def elsewhere(e, f):
    """The other virtual world a screenshot was taken in, or "". The file name tells it too, for many programs strip the notes."""
    return "VRChat" if f.get("camera", "").startswith("VRChat") or f.get("vrchat") or re.match(r"VRChat_\d{4}-\d\d-\d\d", name(e)) else ""


def kept(e, f):
    """What of it goes into her album, to remember the day by: {"app", "world", "taken", "camera"}. VRChat has the date in the file name too."""
    m = re.match(r"VRChat_(\d{4}-\d\d-\d\d)_(\d\d)-(\d\d)", name(e))
    out = {"app": elsewhere(e, f), "world": f.get("world"), "taken": f.get("taken") or (f"{m[1]} {m[2]}:{m[3]}" if m else None), "camera": f.get("camera") if f.get("device") else None}
    return {k: v for k, v in out.items() if v}


def catch_up(book):
    """Pictures given to her before she could read such things: write down now what their names and kept files tell. Returns how many."""
    found = {}
    for e in book.entries():
        if "given" in e and "taken" not in e:
            file = next(iter(album.originals(book.folder / e["file"])), None)
            if known := kept(e, study(file) if file else {}):
                found[e["file"]] = {"taken": known}
    if found:
        book.change(found)
    return len(found)


def told(e, f):
    """The same for her mind, in one line, with what she should be careful about."""
    o, out = origin.read(name(e)) or {}, []
    if app := elsewhere(e, f):
        out.append(f"Это снимок из {app}, другого виртуального мира со своими мирами и аватарами. Он сделан не в Resonite и не здесь, и тебя там не было")
    if not o and e.get("found"):
        x = e["found"]
        out.append(("По базе картинок FuzzySearch" if x.get("sure") else "По базе картинок FuzzySearch есть только похожая, это может быть и не она") + (f": это нарисовал кто-то из тех, у кого она выложена, а кто из них, точно неизвестно: {', '.join([x['artist'], *x['others']])}. Назови их всех. Ссылка есть на {x.get('site', '')}" if x.get("others") and not x.get("named") else f": художник {x['artist']}, сайт {x.get('site', '')}" if x.get("named") else f": выложил {x['artist']}, скорее всего, это и есть художник, сайт {x.get('site', '')}") + (f", {day(x['date'])[:10]}" if "date" in x else "") + (f", её выложили и {', '.join(x['others'])}" if x.get("others") and x.get("named") else "") + (". Ссылку вслух не читай: она стоит под картинкой, когда ты её показываешь. Можешь предложить показать" if x.get("link") else ""))
    elif not o and e.get("found") == {}:
        out.append("Художник неизвестен: в имени файла его нет, и база картинок FuzzySearch её не знает")
    if o.get("artist"):
        who = o.get("poster") or o["artist"]
        out.append(f"По имени файла это с сайта {o['site']}: " + (f"художник {o['artist']}, выложил {who}" if "poster" in o else f"выложил {who}, обычно это и есть художник, но не всегда" if o["site"] == "FurAffinity" else f"художник {who}") + (f", название «{o['title']}»" if o.get("title") else "") + (f", {day(o['date'])[:10]}" if "date" in o else ""))
    about = ", ".join(x for x in (f.get("kind"), "{}×{}".format(*f["size"]) if "size" in f else "", weight(f["bytes"]) if "bytes" in f else "") if x)
    out += [f"Файл «{name(e)}»" + (f": {about}" if about else "")] if name(e) or about else []
    notes = [f"{k} {f[x]}" for k, x in (("снято", "taken"), ("камера или программа:", "camera"), ("съёмка:", "how"), ("снято в мире", "world")) if f.get(x)]
    out += ["В самом файле записано: " + ", ".join(notes)] if notes else []
    if f.get("place"):
        out.append("В файле записано и место съёмки. Скажи человеку, что оно там есть: по нему можно найти, где это. Само место тебе не показано; его увидит только тот, кто принёс снимок, если сам попросит. Предложи стереть")
    if f.get("names"):
        out.append("В файле записано чьё-то имя или номер автора. Какое, тебе не показано, и гадать не надо; предупреди, что оно там есть. Кто принёс картинку, может попросить показать его под ней или стереть")
    return ". ".join(out) + "." if out else ""


def secrets(f):
    return " и ".join(t for k, t in (("place", "место, где это снято"), ("names", "чьё-то имя или номер автора")) if f.get(k))


def owed(f, answer):
    """The warning about what is hidden in the file, if she has forgotten it in her answer. A mind may forget; somebody's address must not depend on that."""
    private = secrets(f)
    return f" Кстати, в этом файле спрятано {private}. Если попросишь, я это сотру." if private and not WARNED.search(answer) else ""


def on_plate(e, f):
    """For her answer when a picture has just been given to her."""
    known = told(e, f)
    if not known:
        return ""
    out = f"Что известно о файле: {known} Числа и имя файла не перечисляй. Художника или мир, где это снято, назови, если известны.\n"
    if f.get("device"):
        out += f"Это снято на {f['camera']}. Говорить об этом или нет и нравится ли тебе такая камера, решаешь ты сама; хвалить её не нужно. Чего о ней не знаешь, не выдумывай.\n"
    if private := secrets(f):
        out += f"Это важно, обязательно скажи в этом ответе одним предложением: в файле спрятано {private}, и ты можешь это стереть, если попросят.\n"
    return out


def drawn_by(book, shot, who, key, words, secret):
    """Somebody gives her a picture and asks who drew it: what stands beside those words. "" if that is not asked, or the file name tells it already."""
    if "given" not in shot or not WHO_DREW.search(words):
        return ""
    e, f = just_given(shot, who, key, 0, secret), shot.get("facts") or {}
    if source(e) or f.get("device") or elsewhere(e, f):
        return ""
    unasked = seek(book, e, f)
    return "\n\n[Это не слова человека, а сведения от программы о художнике этой картинки. Она посмотрела за тебя. Спрашивают о художнике, поэтому начни с ответа из этих сведений и назови имена, если они тут есть. Надпись на самой картинке чаще всего имя персонажа, за художника её не принимай:\n" + told(e, f) + unasked + "]"


def hint():
    return "\nСпрашивают, что известно о картинке. Что записано в её файле, узнавай инструментом picture_info каждый раз заново, а не по памяти: тому, кто принёс снимок, он скажет больше, чем другим, и место съёмки тоже.\n"


def whereabouts(place):
    """In words: "Tallinn, 5 км, Эстония", or "" far from everything. The names of towns are in Latin letters."""
    t = geo.nearest(*place)
    if not t:
        return ""
    parts = [t["town"] + (f" ({t['km']} км)" if t["km"] >= 3 else "")]
    if "city" in t:
        parts.append(f"{t['city_km']} км от {t['city']}")
    return ", ".join([*parts, geo.country(t["country"], "en" if "страна".isascii() else "ru")])


def tool():
    return NAME, ("Сведения о картинке, которую тебе приносили на тарелке: имя файла, размер, художник и название из имени файла, а у фотографий камера, дата и есть ли в файле место съёмки. do: tell, узнать; show, ещё и повесить картинку в мире с подписью; wipe, стереть из твоей копии все скрытые заметки и повесить чистую; advise, измерить резкость, свет и наклон, чтобы посоветовать, как снимать лучше. Стирай и советуй, только когда об этом просят."), {
        "type": "object", "properties": {"do": {"type": "string", "enum": ["tell", "show", "wipe", "advise"]}, "picture": {"type": "string", "description": "Номер «№5» или слова о картинке. Не указывай, если речь о последней или о той, что показывают сейчас"}}, "required": ["do"]}


def called(e):
    return f"№{e['n']} «{e.get('title') or name(e)[:60]}»"


def near(a, b):
    """Two words with the same beginning: сад, сада."""
    n = min(5, max(3, min(len(a), len(b)) - 2))
    return a[:n] == b[:n] and abs(len(a) - len(b)) < 5


def recent(e):
    """Brought within the last half an hour."""
    try:
        return datetime.datetime.now() - datetime.datetime.strptime(e.get("at", ""), "%Y-%m-%d %H:%M") < datetime.timedelta(minutes=30)
    except ValueError:
        return False


def choose(which, may, own, spoken_of, key, sure):
    """The pictures that may be meant, the newest first: one if it is clear, several if the words fit them equally well, none if nothing fits. sure: something is about to be changed, so nothing is guessed, and the person's own ones come first."""
    if m := re.search(r"(?:№|#|\bno\b\.?|\bn\b)\s*(\d+)", which, re.I) or re.fullmatch(r"\W*(\d{1,4})\W*", which):
        return [e for e in may if e["n"] == int(m[1])]
    said = [w for w in re.findall(r"\w{3,}", which.casefold().replace("_", " ")) if not PLAIN.fullmatch(w)]
    if not said:  # "it": the one this person has just brought or asked about
        file, seen = (spoken_of.get(key) or (None, 0))[:2]
        last = own[-1] if own and own[-1]["n"] > seen and recent(own[-1]) else next((e for e in may if e["file"] == file), None)
        return [last] if last else may[-1:] if not sure else own if len(own) == 1 else []
    if exact := [e for e in may if which.strip().casefold() in (name(e).casefold(), str(e.get("title", "")).casefold())]:
        return exact[::-1]
    for among in ([own, may] if sure else [may]):
        points = []
        for e in among:
            has = lambda *texts: re.findall(r"[^\W_]{3,}", " ".join(str(t or "") for t in texts).casefold())
            strong, weak = has(e.get("title"), name(e), e.get("by")), has(e.get("view"), e.get("message"), (e.get("taken") or {}).get("world"))
            points.append((sum(3 if any(near(w, x) for x in strong) else any(near(w, x) for x in weak) for w in said), e["n"], e))
        points = sorted((p for p in points if p[0]), key=lambda p: p[:2], reverse=True)
        if points:
            return [e for n, _, e in points if n == points[0][0]]
    return []


def named(words, may, own, sure):
    """The pictures the person's own words fit equally well: her mind may have settled on one of them without saying so."""
    said = [w for w in re.findall(r"[^\W_]{3,}", words.casefold()) if not PLAIN.fullmatch(w) and not TASK.fullmatch(w) and not (s := people.stems(w.replace("ё", "е"))) & (people.EVERYDAY | album.COMMON)]
    return choose(" ".join(said), may, own, {}, None, sure) if said else []


def new_message(book):
    book.turn = book.__dict__.get("turn", 0) + 1
    book.__dict__.get("unclear", {}).clear()


def beforehand(book, words, who, key, alone, show, secret):
    """What her prompt says when a message is about an older picture. The program finds it, hangs it and measures it by itself: a mind sometimes answers without looking. "" if it is not clear that this is wanted; then she has the tool."""
    new_message(book)
    last, asked = book.__dict__.get("used", {}).get(key), book.__dict__.get("unsure", {}).pop(key, None)
    last = last[1] if last and last[0] == book.turn - 1 else None
    may = [e for e in book.entries() if e.get("secret") is False or alone and e.get("key") == key]
    about = bool(named(words, may, [], False) or re.search(r"№\s*\d", words))
    do, which = None, ""
    if asked and YES.search(words) and not about:
        do, which = "wipe", f"№{asked['n']}"
    elif WIPE.search(words):
        do = "wipe"
    elif photo.wanted(words):
        do = "advise" if about or (book.__dict__.get("spoken_of") or {}).get(key) or any(e.get("key") == key and recent(e) for e in may[-1:]) else None
    elif about and (wanted(words) or last and len(words.split()) <= 5 and not SHOWS.search(words)):  # "а сад?", but not a story about a garden
        do = "tell" if wanted(words) else last
    if not do:
        return ""
    if m := re.search(r"№\s*(\d+)", words):
        which = which or m[0]
    return "\n\n[Это не слова человека, а сведения от программы. Она уже нашла картинку, о которой речь, и сделала, о чём просили. Отвечай по ним:\n" + use(book, {"do": do, "picture": which}, who, key, alone, words, show, None, secret) + "]"


def just_given(shot, who, key, number, secret):
    """A picture that is being shown right now, as an entry of the album: it is written there only after her answer."""
    return {"n": number, "file": pathlib.Path(shot["file"]).name, "at": f"{datetime.datetime.now():%Y-%m-%d %H:%M}", "by": who.name if who else "", "id": who.uid if who else None, "key": key, "secret": secret,
            **{k: shot[k] for k in ("given", "name") if shot.get(k)}, "shot": shot}


def use(book, given, who, key, alone, words, show, shot=None, secret=False):
    """What her mind reads. book: her album; key: whose words these are; words: what was said; show(entry, lines): hangs a picture, None while she cannot; shot: a picture that is being shown with these words."""
    do, all_ = given.get("do"), book.entries()
    if shot:
        all_ = [e for e in all_ if e["file"] != pathlib.Path(shot["file"]).name] + [just_given(shot, who, key, len(all_) + 1, secret)]
    mine = lambda e: bool(who) and (key is not None and e.get("key") == key or bool(who.host) and e.get("id") is None and "id" in e)
    may = [e for e in all_ if ("given" in e or do == "advise") and (e.get("secret") is False and not e.get("private") or mine(e) and alone) and (book.folder / e["file"]).exists()]
    if not may:
        return "Картинок, о которых можно рассказать, нет: сведения бывают только у тех, что приносили на тарелке."
    hangs = lambda e: bool(show) and e.get("secret") is False and not e.get("private") and not barred(e) and not adult(e)
    spoken_of = book.__dict__.setdefault("spoken_of", {})
    now = words, book.__dict__.get("turn", 0)
    if book.__dict__.get("unclear", {}).get(key) == now:  # she has just hung them and wants to pick one herself
        return "Ты уже показала несколько похожих. Не выбирай сама, спроси, какая из них нужна."
    book.__dict__.setdefault("used", {})[key] = book.__dict__.get("turn", 0), do
    own = [x for x in may if mine(x)]
    e, meant = choose(str(given.get("picture") or ""), may, own, spoken_of, key, do == "wipe"), [] if shot else named(words, may, own, do in ("wipe", "advise"))
    if meant and (not str(given.get("picture") or "").strip() or len(meant) > 1 and (not e or e[0] in meant)):
        e = meant
    if len(e) > 1:
        book.__dict__.setdefault("unclear", {})[key] = now
        seen = [x for x in e if hangs(x)][:3]
        for x in seen:
            show(x, [called(x)])
        return "Подходит несколько картинок: " + ", ".join(f"{called(x)} от {x.get('at', '')[:10]}" for x in e[:8]) + ". " + ("Сейчас рядом с тобой повиснут " + ", ".join(map(called, seen)) + ", номера стоят под ними. " if seen else "") + "Больше ничего не делай, скажи об этом и спроси, какая нужна."
    if not e:
        return "Непонятно, о какой картинке речь. Повтори с номером или, если и так неясно, спроси человека: " + ", ".join(map(called, may[:-9:-1])) + "."
    e = e[0]
    # clear without showing it: it lies on the plate, was just brought, was the talk of an earlier message, or the person has said its number
    before = spoken_of.get(key) or (None, 0, None)
    clear = bool(e.get("shot")) or e is all_[-1] and recent(e) and not meant or before[0] == e["file"] and before[2] != now or bool(re.search(rf"№\s*{e['n']}\b", words))
    spoken_of[key] = e["file"], max(x["n"] for x in may), now
    file = next(iter(album.originals(book.folder / e["file"])), None)
    f, unasked = study(file) if file else {}, ""
    if WHO_DREW.search(words):
        unasked = seek(book, e, f)
    open_ = e.get("secret") is False and not e.get("private") and not barred(e) and not adult(e)
    def recalled():
        """Hang what she has remembered, so that people see whether it is the right one."""
        if clear:
            return ""
        if hangs(e):
            show(e, lines(e, f) if "given" in e else [called(e)])
            return "Ты вспомнила эту картинку по словам и могла ошибиться, поэтому сейчас она повиснет рядом с тобой. Начни с того, какую вспомнила, чтобы тебя могли поправить. "
        return f"Ты вспомнила эту картинку по словам и могла ошибиться, а повесить её нельзя. Начни с того, какую вспомнила: название и что её показали {e.get('at', '')[:10]}, чтобы тебя могли поправить. "
    if do == "advise":
        if not mine(e):
            return f"{called(e)} принёс {e['by']}, а спрашивает другой человек. Разбирать чужой снимок без просьбы того, кто его принёс, не надо; так и скажи, по-доброму."
        return f"{called(e)}. " + recalled() + (photo.report(file or book.folder / e["file"], f.get("how", ""), "given" in e and not elsewhere(e, f), bool(origin.read(name(e)))) or "Измерить этот снимок не вышло. Скажи, что видишь сама, и что это только впечатление.")
    if do == "wipe":
        if not (mine(e) or who and who.host):
            return f"Не стёрто: решает тот, кто принёс картинку, это {e['by']}. Скажи об этом."
        if not file:
            return "Стирать нечего: самого файла у тебя нет, а в твоей копии заметок не бывает."
        if not hides(f):
            return f"{called(e)}: в этом файле нет скрытых заметок, стирать нечего. Так и скажи."
        if not clear:
            book.__dict__.setdefault("unsure", {})[key] = e
            return recalled() + f"Просят стереть скрытые заметки в файле, такие как место съёмки, это не о том, что нарисовано. Пока ничего не стёрто: стёртое не вернуть. Спроси только одно: из этой ли картинки стереть, {called(e)}, и дождись ответа."
        if not wipe(file):
            return "Не стёрлось: файл такого вида не поддаётся. Скажи об этом честно и не обещай, что он чистый."
        f = study(file)
        if e.get("shot"):
            e["shot"]["facts"] = f
        if show and open_:
            show(e, lines(e, f))
        return f"Готово, {called(e)}: из твоей копии стёрты все скрытые заметки, сама картинка не изменилась ни на точку. " + ("Чистая сейчас повиснет рядом с тобой, её можно взять и сохранить. " if show and open_ else "") + "Предупреди: в той копии, что человек уже загрузил в Resonite, заметки остались, её ты изменить не можешь."
    out = f"{called(e)}. " + ("" if mine(e) else f"Принёс её {e['by']}, а спрашивает не он, а {who.name if who else 'кто-то другой'}. ") + told(e, f) + unasked
    if not file:
        out += " Сам файл не сохранился, поэтому размера и скрытых заметок ты не знаешь."
    place = f.get("place") if mine(e) and PLACE.search(words) else None
    if place:
        out += f" Место съёмки, этот человек принёс снимок сам и сам попросил: {place[0]}, {place[1]}. Назови координаты числами. " + (f"По списку городов ближайший к этому месту: {town}. Назови город и страну, это примерно." + (" Рядом граница, страна может быть и соседней." if geo.nearest(*place)["border"] else "") if (town := whereabouts(place)) else "Городов поблизости нет, а какая это страна, не гадай.")
    asked = bool(f.get("names") and mine(e) and NAMES.search(words))
    if (do == "show" or asked) and show and open_:
        show(e, lines(e, f, more=True) + (["GPS: {}, {}".format(*place), *([f"Примерно: {t}"] if (t := whereabouts(place)) else [])] if place else []) + (hidden(file) if asked else []))
        out += " Картинка с этой подписью сейчас повиснет рядом с тобой."
        out += "" if clear else " Скажи сначала, какую картинку вспомнила, чтобы тебя могли поправить."
        out += " Имена и номера из файла тоже стоят под ней, потому что попросил тот, кто принёс; тебе они не видны, а всем, кто рядом, видны. Скажи об этом: закрыть картинку можно крестиком." if asked else ""
    elif do == "show" and adult(e):
        out += " Повесить её нельзя: на сайте она помечена как картинка для взрослых. Рассказать, кто художник, можно."
    elif do == "show" and barred(e):
        out += " Повесить её нельзя: этого художника или эту картинку просили не показывать. Рассказать можно."
    else:
        out += " " + recalled()
    return out + " Скажи коротко, своими словами."
