"""Advice for people who like to take photos: photometer.py measures a picture, here it is put into words for her mind. Only for the one who brought the picture, and only when that person asks: not everybody who shows a photo wants a lesson.
The numbers speak of technique alone. Whether she likes a picture is her own affair."""
import json, pathlib, re, subprocess

HERE = pathlib.Path(__file__).resolve().parent
WANTED = re.compile(r"как .{0,25}(?:снять|снимать|сфотографировать|фотографировать)|(?:совет|подскаж|улучш|исправ)\w* .{0,30}(?:фот|сним|съ[её]м|кадр)|(?:фот|сним|съ[её]м|кадр)\w* .{0,30}(?:совет|улучш|исправ|не так|получше|критик)|(?:оцени|покритикуй|разбери) .{0,20}(?:фот|сним|кадр)|что не так с .{0,15}(?:фот|сним|кадр)|научи .{0,25}(?:фотогр|снимать)", re.I)
SHORT = re.compile(r"как .{0,20}лучше|улучш|\bсовет|оцени|что .{0,10}не так|покритикуй|критик", re.I)  # enough while a picture is being shown


def wanted(text, showing=False):
    return bool(WANTED.search(text) or showing and SHORT.search(text))


def measure(file):
    """The numbers of photometer.py, or None."""
    try:
        r = subprocess.run([str(HERE / "voice/.venv/bin/python"), str(HERE / "photometer.py"), str(file)], check=True, capture_output=True, text=True, timeout=40)
        return json.loads(r.stdout.strip().splitlines()[-1])
    except (OSError, ValueError, IndexError, subprocess.SubprocessError) as e:
        print("фото не измерилось:", repr(e)[:200], flush=True)
        return None


def of_shot(shot):
    """The report on a picture that is being shown right now."""
    import album, facts, origin  # they need this file themselves
    file, e, f = pathlib.Path(shot["file"]), {k: shot[k] for k in ("given", "name") if shot.get(k)}, shot.get("facts") or {}
    return report(next(iter(album.originals(file)), file), f.get("how", ""), "given" in shot and not facts.elsewhere(e, f), bool(origin.read(facts.name(e))))


def hint():
    return "\nПросят совета о снимке. Измерь его инструментом picture_info, do=advise, и советуй по тому, что он скажет.\n"


def places(cells, fits):
    """Which parts of the picture, in words."""
    rows, sides = ("вверху", "посередине", "внизу"), ("слева", "в центре", "справа")
    return ", ".join(f"{rows[y]} {sides[x]}" for y in range(3) for x in range(3) if cells[y][x] is not None and fits(cells[y][x]))


def findings(m, camera=True):
    """(what is good, what could be better and how), lists of sentences. camera: a real one, with light and hands; else a picture from a virtual world."""
    good, better = [], []
    edge, cells = m["edge"], [c for row in m["cells"] for c in row if c is not None]
    if m["shaken"] is not None:
        way = {0: "вбок", 90: "вверх-вниз"}.get(m["shaken"], "наискосок")
        better.append(f"Кадр смазан в одну сторону, {way}: двигалась камера или то, что снимали. " + ("Поможет выдержка короче, опора для рук, два-три кадра подряд." if camera else "Поможет замереть на миг перед снимком или поставить камеру в воздухе."))
    elif cells and min(cells) > 2.2:
        better.append("Резкого места в кадре нет, всё мягкое: фокус не попал. " + ("Поможет коснуться на экране главного или навести на него точку фокуса; ближе нескольких сантиметров многие камеры не видят." if camera else "Поможет навести фокус камеры на главное или выключить размытие."))
    elif cells and max(cells) > 2.5 and max(cells) > 2.5 * max(min(cells), .5):
        better.append(f"Резко здесь: {places(m['cells'], lambda c: c < 1.5) or places(m['cells'], lambda c: c <= min(cells) + .3)}. Мягко здесь: {places(m['cells'], lambda c: c > 2.2)}. Если главное попало в резкое, это красиво и так задумано; если оно в мягком, фокус ушёл мимо, и его стоит наводить на главное.")
    elif edge is not None and edge < 1.5:
        good.append("кадр резкий")
    if camera and (m["grain"] or 0) >= 3:
        better.append(("Сильное зерно" if m["grain"] >= 6 else "Заметно зерно") + ": камере не хватало света, и она усилила сигнал. Поможет больше света, ISO ниже или выдержка длиннее с опорой.")
    elif camera and m["grain"] is not None and m["grain"] < 1.5:
        good.append("чисто, без зерна")
    if m["white"] >= .02:
        better.append("Есть места, выгоревшие до чистого белого, деталей в них уже не вернуть. Поможет сделать кадр чуть темнее при съёмке: светлые тени потом можно вытянуть, а белое нет.")
    if m["middle"] < 40:
        better.append("Кадр в целом тёмный. Если это не настроение вечера, поможет больше света на главном или экспозиция чуть светлее.")
    elif m["middle"] > 205 and m["white"] < .02:
        better.append("Кадр в целом очень светлый. Если это не нарочно, поможет экспозиция чуть темнее.")
    elif m["white"] < .005 and m["black"] < .05:
        good.append("свет хорошо распределён, ничего не выгорело и не провалилось в черноту")
    if m["span"] < 80:
        better.append("Мало разницы между светлым и тёмным, кадр вяловатый, как в тумане. Поможет свет сбоку, а не в лоб, или чуть больше контраста потом.")
    if m["lean"] is not None and 1 <= abs(m["lean"]) <= 9:
        better.append(f"Кадр немного наклонён {'по часовой стрелке' if m['lean'] > 0 else 'против часовой стрелки'}, это видно по длинным прямым линиям. Поможет сетка на экране или поворот потом. Если наклон нарочно, он обычно сильнее.")
    elif m["lean"] is not None and abs(m["lean"]) < 1:
        good.append("горизонт ровный")
    return good, better


def report(file, how="", camera=True, drawn=False):
    """For her mind, or "" if nothing could be measured."""
    m = measure(file)
    if not m:
        return ""
    good, better = findings(m, camera)
    return ("Просят совета, как снимать лучше. Технику кадра измерила программа, это не догадка:\n"
            + (f"- Хорошо: {'; '.join(good)}.\n" if good else "") + "".join(f"- {b}\n" for b in better) + ("" if better else "- Явных технических ошибок нет.\n")
            + (f"- Настройки камеры: {how}.\n" if how else "")
            + ("- По имени файла это работа художника. Если это рисунок, измерения к нему не относятся, и советов по съёмке не давай.\n" if drawn else "")
            + "Ответь как добрый товарищ по увлечению: сначала что удалось, честно и по делу, потом один, самое большее два совета, самых важных, каждый с причиной и с тем, что попробовать в следующий раз. Размытый фон, темнота или наклон бывают задуманы: сомневаешься, спроси. "
              "Чисел не называй, если о них не спросят: «чуть наклонён», а не градусы. О том, как построен кадр, говори только то, что видишь сама. Нравится ли тебе снимок, решаешь ты, это отдельно от техники.\n")
