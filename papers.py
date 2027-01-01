"""Her notes for reading and mending in the console (F4): her soul, diary, people, wishes, words, pictures and the settings, in plain words and without any JSON.

Papers finds, reads and changes; Desk is where one stands and what the keys do. Both draw nothing: see console.py. Nothing but single values is changed, and each keeps its kind, so a file cannot be broken here.
Every change is made by her own main thread between two answers (see live.py), and only if she has not changed the same thing meanwhile. Ctrl+Z takes back what was done since F4 was first pressed; no copies are kept on the disk, because they would survive "forget me"."""
import datetime, json, os, pathlib, re, shutil, subprocess, tempfile

import catchwords, character, circle, console, dials, dnd, features, ham, models, red, rights, smiley, steps, typed, wakes

HERE = pathlib.Path(__file__).resolve().parent
SHELF = {  # what stands under which heading. {}: ru or en, whichever she speaks
    "Люди": (("profiles", "Люди", "карточки: что ей рассказали, просьбы, секреты, напоминания"), ("notebook", "Блокнотик", "что кого попросили записать"), ("letters.json", "Передать другим", "весточки от одних людей другим")),
    "Она сама": (("state.json", "Настроение и желания", "что она чувствует и чего хочет сейчас"), ("soul.md", "Душа", "кто она, во что верит, как говорит"), ("beliefs.json", "Во что верит сама", "вопросы и к чему она склоняется"), ("healing.json", "Что болит и заживает", "обиды и как они проходят"),
                 ("sulks.json", "Понарошку дуется", "на кого и за что"), ("smileys.txt", "Любимые смайлы", "по одному на строку: смайл, два пробела, когда ставить; или /смайлы в консоли"), ("catchwords.txt", "Словечки", "коронные фразы, по одной на строку: фраза, два пробела, когда говорить; или /словечки в консоли"), ("herald.json", "Новости обновлений", "кто и как рассказывает, когда искинов несколько; или /новости в консоли"), ("character.json", "Паспорт", "имя, вид, облик; узнает, когда проснётся снова")),
    "Её память": (("diary.md", "Дневник", "что она записала о своих днях"), ("album/album.jsonl", "Альбом", "снимки и что она о них думает"), ("noises/noises.jsonl", "Сделанные звуки", "что она смастерила, когда и для кого"), ("wisdom.json", "Чему научилась", "уроки от людей"), ("dictionary.json", "Словарь", "слова, которые ей объяснили"), ("memes.json", "Мемы", "шутки, которым её научили; лишнее можно убрать"), ("places.json", "Места", "где что находится в мире; лишнее можно убрать"),
                  ("diary_months.md", "Итоги месяцев", ""), ("diary_years.md", "Итоги лет", "")),
    "Игры": (("stories.json", "Все игры", "истории понарошку, новые и старые"), (HERE / "games" / "dnd" / "adventures_{}.txt", "Приключения", "готовые истории для D&D, можно дописать свои"),
             (HERE / "games" / "dnd" / "companions_{}.txt", "Спутники", "кого она даёт в отряд: имя | класс | облик | характер"), (HERE / "games" / "dnd" / "lessons_{}.txt", "Подсказки новичку", "правила простыми словами; действуют, когда она проснётся снова"),
             (HERE / "games" / "red" / "adventures_{}.txt", "Заказы (киберпанк)", "готовые истории, можно дописать свои"), (HERE / "games" / "red" / "companions_{}.txt", "Спутники (киберпанк)", "имя | роль | облик | характер"), (HERE / "games" / "red" / "lessons_{}.txt", "Подсказки (киберпанк)", "правила простыми словами; действуют, когда она проснётся снова")),
    "Радио": ((HERE / "radio" / "{}.md", "Радио", "слова и урок для новичков"), (HERE / "radio" / "exam" / "d_{}.txt", "Экзамен", "вопросы для радиолюбителей")),
    "Уроки": (("school.json", "Кто что прошёл", "темы, верные решения и когда повторить"), (HERE / "lessons" / "maths" / "1_equations.txt", "Уравнения и логарифмы", "объяснения и задачи, оба языка рядом"), (HERE / "lessons" / "maths" / "2_trigonometry.txt", "Углы и переменный ток", "объяснения и задачи, оба языка рядом")),
    "Настройки": ((HERE / "config.json", "Настройки", "общие для всех; многое действует, когда она проснётся снова"), ("config.json", "Свои настройки", "только её, поверх общих"))}
SKILLS = {  # the switches of features.py as people read them: group: name=title=hint
    "Разговор": """chat=Беседа=разговор нескольких людей и его кнопки;stories=Игры в истории=роли, D&D, киберпанк;duet=Беседа двух искинов=«поговорите между собой», «подеритесь», «устройте рэп-баттл»;telepathy=Телепатия=молча, с мерцанием над головой: «пошепчитесь», а потом «о чём шептались?»;doze=Дремлет без людей=когда ушёл последний человек, поболтает и молча ждёт следующего;smileys=Смайлы из знаков=ставит в конце ответа, например :3, вслух не читает;jokes=Любит числа=сама вспоминает забавное о числах и из Википедии;claims=Проверяет громкие слова=прежде чем согласиться с чем-то удивительным
sulks=Понарошку дуется=на пустые просьбы, до слова «прости»;letters=Весточки=передаёт слова от одних людей другим;translator=Переводчик=переводит людям, которые не знают языка друг друга;tone=Интонация=замечает, как сказано, и догадывается об иронии""",
    "Внутри": """diary=Дневник=пишет и перечитывает конец перед каждым ответом;mood=Настроение=силы, тепло и желания меняются от разговоров;wisdom=Мудрость=чему научилась у людей;beliefs=Своя вера=вопросы, на которые ищет ответ сама
healing=Заживление обид=понемногу каждую ночь;dictionary=Словарь=слова, которые объяснили люди;memes=Мемы=узнаёт их, понимает и изредка шутит ими;places=Места=помнит, где что находится и где она сейчас;looks=Помнит облик=как люди выглядят на снимках;album=Альбом=снимки, мысли о них и что записано в файлах""",
    "Знания": """teacher=Уроки=математика и электротехника;radio=Радио=экзамен, позывные, локаторы;plots=Графики=чертит кривые;formulas=Формулы=доски с формулами;wikipedia=Википедия=может посмотреть в ней;web=Гуглит=ищет в интернете, если есть ключ Tavily или свой SearXNG;friends=Друзья=зовёт в друзья в Контактах, нужен свой аккаунт;manual=Инструкция=объясняет SoulKITx и помогает его поставить""",
    "Под рукой": """calculator=Калькулятор=;dice=Честный жребий=монетка, кубики;watch=Секундомер=и обратный отсчёт;reminders=Напоминания=;notebook=Блокнотик=записывает, что просят, и читает обратно;fonts=Шрифты=меняет буквы на своём табло;colours=Расцветка=меняет цвет и фактуру своих панелей;remember=Ищет в памяти=в своих записях о прошлом""",
    "В мире": """voice=Голос=говорит вслух;hearing=Слух=кнопка «Говорить»;metrics=Метрики=кнопка: нагрузка, память и температуры компьютера;plate=Пьедестал=слушает звуки и музыку;music=Шкатулка=играет мелодии;sounds=Звуковая мастерская=волны, шумы, морзянка, SSTV, язык искинов;epic=Голос с эхом=как в соборе;inventory=Инвентарь=хранит вещи с пьедестала и достаёт их снова;showing=Показывает=вешает снимки и включает звуки;roam=Гуляет сам=телепортируется, когда захочет: к новичкам, к людям, прочь от обидчиков;size=Рост=растёт и уменьшается по просьбе;claude_builds=Стройка=Claude строит по её просьбе, за деньги"""}
SKILLS = {g: [tuple(x.split("=")) for x in t.replace("\n", ";").split(";")] for g, t in SKILLS.items()}
STANDS = {True: "включено", "auto": "авто", False: "выключено"}  # Enter goes from one to the next
AUTO = "Спит и не занимает места в уме, а просыпается, когда о нём заговорят или ИИ сам решит, что оно нужно. "
OWN = "voice", "hearing", "plate", "claude_builds", "wikipedia", "sulks", "roam"  # these stand in config.json by themselves and not under "features"
PROFILE = {"callsign": "", "friend": False, "language": ""}  # what a profile may have, shown even before it is there
FIELDS = dict(line.split("=") for line in """friend=друг хоста: знает настоящие имена;language=любимый язык: ru или en;at=когда;text=текст;file=файл;secret=секрет;id=номер;name=имя;key=чья карточка;by=от кого;view=что видно;thought=мысль;seen=что сказала тогда;world=мир;since=с какого дня;title=название;message=что сказали;in_frame=в кадре
liked=что понравилось;selfie=селфи;how=как;alike=похоже на;people=люди;host=хост;given=передано;gender=род;last=в последний раз;was=было раньше;call=как называть;species=вид;facts=что рассказал;other_names=прежние имена;first_seen=знакомы с;last_seen=виделись
days=дней вместе;messages=сообщений;limits=просьбы и границы;threads=о чём спросить потом;style=как с ним говорить;feelings=что чувствует к нему;meetings=встречи;beliefs=во что он верит;date=день;why=почему;told=рассказано;timezone=часовой пояс;callsign=позывной;steps=шаги
q=вопрос;sure=уверенность;moved=что повлияло;fave=на полке любимых;stage=стадия;said=сказано;looks=облик;word=слово;means=значит;phrase=где она там;about=что там есть;wide=большое;spot=у какого места;x=x, в стороны;y=y, вверх;z=z, вперёд;meme=мем;words=слова;sees=что на картинке;from=откуда;fits=когда к месту;taste=её мнение;files=снимки;prints=отпечатки картинок;rests=отдыхает до;laughs=сколько раз смеялись;with=с кем;size=какое;open=открыто;aloud=услышано вслух;past=что было;deep=глубоко;waits=ждёт;sorry=попросили прощения;forgiven=прощено
healed=зажило;tries=попыток;photo=фотография;place=место;mine=её роль;began=началось;on=идёт сейчас;alone=наедине;thanked=поблагодарила;confirmed=подтвердилось;doubt=сомнение;to=кому;energy=силы;warmth=тепло;mood=настроение;feeling=чувство;interest=увлечение
wishes=желания;born=родилась;latin=имя латиницей;cases=имя по падежам;kinds=вид по падежам;manner=манера;body_note=о теле;voice_note=о голосе;voice_text=слова образца голоса;first_wish=первое желание;lines=готовые фразы;greeting=приветствие;boops=на бупы
too_many_boops=когда бупов много;boop_sulk=на бупы, когда дуется;good_night=спокойной ночи;peace=помирились;questions=вопросы;lessons=уроки;wrong=ошибки;selves=вторые половинки;personas=роли в играх;games=игры;gulp=игра «Ам!» (нужны и «Игры в истории»);due=срок;confided=тайный дневник
reminders=напоминания;topic=тема;ask=спросить;local=по его часам;set=записано;repeat=повтор;left=осталось раз;facts_=сведения;called=название;out=куда ушло;game=герои и правила;until=до;earlier=прошлые приключения;maths=математика;topics=темы;right=верных решений;again=когда повторить;now=нынешняя тема;step=сколько раз вспомнил;map=где кто был;camera=камера;users=люди в мире;pos=место;yaw=куда смотрит, градусы: 0 север, 90 восток;pitch=наклон вверх, градусы;hand=какая лапа""".replace("\n", ";").split(";"))
FATES = {"won": "побеждён, лежит здесь", "lost": "победил и ушёл", "peace": "помирились", "fled": "остался позади", "gone": "сбежал"}
GAME = dict(line.split("=") for line in """system=правила;deadly=насмерть;scene=нынешняя сцена;tale=приключение;heroes=герои;foes=враги;waiting=ждут начала боя;met=побеждённые и ушедшие;loot=при нём;learn=с подсказками;played=уже сыграли;hp=здоровье;max=полное здоровье;id=кто это;name=имя;look=облик;npc=характер;class=ремесло;level=уровень;temp=защита поверх здоровья
abilities=способности;str=сила;dex=ловкость;con=телосложение;int=интеллект;wis=мудрость;cha=харизма;skills=навыки;weapons=оружие;shield=щит;items=зелья;potion=зелий лечения;gold=золото;things=вещи;slots=ячейки заклинаний
far=поодаль;title=название;hook=завязка;scenes=сцены;end=развязка;prize=награда""".replace("\n", ";").split(";"))  # what is shown of a game with rules, in this order; the rest is the program's own bookkeeping
RED = dict(line.split("=") for line in """hp=здоровье;max=полное здоровье;id=кто это;name=имя;look=облик;npc=характер;class=роль;level=ранг;sp=броня на теле;head=броня на голове;armour=какая броня;luck=удача;humanity=человечность;abilities=способности
int=интеллект;ref=реакция;dex=ловкость;tech=техника;cool=хладнокровие;will=воля;move=скорость;body=тело;emp=эмпатия;skills=навыки;weapons=оружие;ware=хром;form=биоскульпт;injuries=травмы;tied=перевязано;items=расходники;potion=инъекторов;grenade=гранат;gold=эдди;things=вещи
far=далеко ли: 0 рядом, 1 поодаль, 2 далеко""".replace("\n", ";").split(";"))  # the same for a game of the dark future, see red.py
RED = {**{k: v for k, v in GAME.items() if k in ("system", "deadly", "scene", "tale", "heroes", "foes", "waiting", "met", "loot", "learn", "played")}, **RED, **{k: GAME[k] for k in ("title", "hook", "scenes", "end", "prize")}}
RULES, LABELS = {"dnd": dnd, "red": red}, {"dnd": GAME, "red": RED}
TEXTS = ".md", ".txt"
HEAD = "text", "q", "word", "meme", "title", "view", "name", "message", "place"  # what a note is called by, the first that is there
WHEN = "at", "since", "date", "last"
NEW = {"facts": True, "limits": True, "threads": True, "beliefs": True, "confided": False}  # lists in a profile whose notes may be added even to an empty one; whether they know secrets
MISSING = object()


class Refused(Exception):
    """Why something cannot be changed, for the person to read."""


def inside(path):
    """Whether this stands in a game with rules, and what of it: the path from the game on, or None."""
    return path[path.index("game") + 1:] if "game" in path else None


def rules(doc, path):
    """The rules of the game this stands in: dnd or red."""
    g = get(doc, path[:path.index("game") + 1]) if "game" in path else None
    return RULES.get(g.get("system") if isinstance(g, dict) else "", dnd)


def titled(k, R=dnd):
    """What something in a game is called."""
    return LABELS["red" if R is red else "dnd"].get(k) or (dnd.name(red.SKILLS[k]) if R is red and k in red.SKILLS else name(k))


def tables(R, of):
    """The things one of which this value names."""
    last, over = of[-1], of[-2] if len(of) > 1 else ""
    if R is red and (last in ("armour", "form") or over in ("ware", "injuries") or last == "id" and "injuries" in of):
        return {"armour": red.ARMOUR, "form": red.FORMS, "ware": red.WARE}.get(last if last in ("armour", "form") else over, red.INJURIES)
    if last == "id":
        return R.MONSTERS
    return R.CLASSES if last == "class" else R.WEAPONS if over == "weapons" else R.SKILLS if over == "skills" and R is dnd else None


def spoken(path, x, R=dnd):
    """A value of a game as people say it: «воин» for fighter."""
    of = inside(path)
    if not of or not small(x):
        return words(x)
    if R is red and of[-1] == "far":
        return red.WHERE[min(int(x), 2)]
    table = tables(R, of)
    return dnd.name(table[x]) if table and x in table else str(x + 1) if of == ("scene",) else words(x)


def ruled(doc, path, new):
    """Puts a value into a game with rules, so that the rules can still count with it."""
    of, last, where, R = inside(path), path[-1], get(doc, path[:-1]), rules(doc, path)
    g = get(doc, path[:path.index("game") + 1])
    g.pop("back", None)  # a turn taken back would take this back too
    if last == "hp" and "met" in of and isinstance(new, int) and 0 < new <= where["max"]:  # up again: he stands there and waits
        g["met"].remove(where)
        g.setdefault("waiting", []).append({**{k: x for k, x in where.items() if k not in ("fate", "behind")}, "hp": new})
        return
    if last == "id" and "injuries" not in of:
        if not (m := R.find(str(new), R.MONSTERS.values())):
            raise Refused("такого врага нет. Есть: " + ", ".join(R.name(m) for m in kinds(R)))
        R.become(where, m, [f for k in ("foes", "waiting", "met") for f in g.get(k, [])])
        return
    limit = lambda low, high: new if isinstance(new, int) and low <= new <= high else (_ for _ in ()).throw(Refused(f"здесь нужно целое число от {low} до {high}"))
    if last != "id" and (table := tables(R, of)) or last == "id" and (table := red.INJURIES):
        if not (x := R.find(str(new), table.values())):
            raise Refused("такого нет. Есть: " + ", ".join(R.name(v) for v in table.values()))
        new = x["id"]
    if len(of) == 3 and of[0] == "heroes" and last in ("class", "level"):
        h, first = where, red.FIRST_RANK if R is red else 1
        if last == "level":
            limit(first, R.TOP)
            if R is red:
                h["level"] = new
                return
        fresh = R.hero(h["name"], new if last == "class" else h["class"], h.get("look", ""))
        t = R.Table({**g, "heroes": {"x": fresh}})
        while fresh["level"] < (new if last == "level" else h["level"]):
            t.grow()
        keep = ("things", "gold", "items", "npc", "away") + (("weapons", "skills", "shield", "abilities") if last == "level" and h["level"] < 4 and new < 4 else ("weapons", "skills", "shield") if last == "level" else ())
        fresh.update({k: h[k] for k in keep if k in h})
        fresh["double"] = False
        h.clear()
        h.update(fresh)
        R.Table(g).lone()
        return
    if last == "hp":
        limit(0, where["max"])
        if R is red and new and of[0] == "heroes":
            for k in ("edge", "edge_told", "out"):
                where.pop(k, None)
    elif last == "max":
        limit(1, 500)
        where["hp"] = min(where["hp"], new)
    elif len(of) > 1 and of[-2] == "abilities":
        limit(1, 12 if R is red else 30)
        if R is red:
            where[last] = new
            h = get(doc, path[:-2])
            h["max"] = red.health(h)
            h["hp"], h["luck"] = min(h["hp"], h["max"]), min(h["luck"], h["abilities"]["luck"])
            return
    elif len(of) > 1 and of[-2] == "skills":
        limit(0, 10)
    elif last == "luck":
        limit(0, where["abilities"]["luck"])
    elif last == "humanity":
        limit(1, 100)
    elif last in ("sp", "head"):
        limit(0, 30)
    elif last == "far" and R is red:
        limit(0, 2)
    elif last == "armour" and R is red:
        where["armour"] = new
        where["sp"], where["head"] = [red.stops(where)] * 2
        return
    elif last in ("gold", "potion", "temp", "grenade"):
        limit(0, 100000 if last == "gold" else 99)
    elif len(of) > 1 and of[-2] == "slots":
        limit(0, R.slots(get(doc, path[:-2]))[last])
    elif last == "scene":
        new = limit(1, len(g["tale"]["scenes"]) + 1 if g.get("tale") else 1) - 1
    elif last == "name" and not str(new).strip():
        raise Refused("без имени нельзя")
    where[last] = new


def kinds(R=dnd):
    """All the enemies there are, from the weakest on."""
    return sorted(R.MONSTERS.values(), key=lambda m: int(m["xp"]))


def small(x):
    return not isinstance(x, (dict, list))


def belongings(loot, R=dnd):
    loot = loot or {}
    return ", ".join([f"{R.MONEY} {loot.get('gold')}"] * bool(loot.get("gold")) + (loot.get("things") or [])) or "ничего"


def player(story, key, hero):
    """Whose hero this is."""
    return "выдуманный спутник" if hero.get("npc") else f"играет {((story.get('with') or {}).get(key) or {}).get('name') or key}" + (", ушёл из игры" if hero.get("away") else "")


def words(x):
    """A single value in plain words."""
    return "да" if x is True else "нет" if x is False else "" if x is None else str(x)


def name(k):
    return FIELDS.get(k, str(k).replace("_", " "))


def when(d):
    return next((str(d[k])[:16].replace("T", " ") for k in WHEN if isinstance(d.get(k), str) and d[k]), "")


def head(x):
    """A whole note in one line."""
    if small(x):
        return words(x)
    if isinstance(x, list):
        return ", ".join(head(v) for v in x) if x and all(map(small, x)) else f"записей: {len(x)}" if x else "пусто"
    if "place" in x and "phrase" in x:
        return x["place"] + (f": {x['about']}" if x.get("about") else "")
    if "meme" in x and "means" in x:
        return f"{x['meme']}: {x['means']}"
    if "word" in x and "means" in x:
        return f"{x['word']}: {x['means']}"
    if x.get("q"):
        return f"{x['q']} → {x.get('view') or 'ещё не решила'}"
    return next((words(x[k]) for k in HEAD if small(x.get(k)) and x.get(k)), "") or ", ".join(f"{name(k)}: {words(v)}" for k, v in x.items() if small(v) and v not in ("", None))[:300] or "пусто"


def get(doc, path):
    try:
        for p in path:
            doc = doc[p]
        return doc
    except (KeyError, IndexError, TypeError):
        return MISSING


def write(file, text):
    """All or nothing, and as private as it was."""
    mode = file.stat().st_mode & 0o777 if file.exists() else 0o600
    tmp = file.with_name(file.name + ".tmp")
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode), "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, file)


class Papers:
    def __init__(self, home):
        self.home, self.done = pathlib.Path(home), []  # done: (file, text before, text after), for Ctrl+Z; before None: there was no file. Behind them the Papers of her other self, if the same press changed those

    def read(self, file):
        text = file.read_text(encoding="utf-8")
        return [json.loads(l) for l in text.splitlines() if l.strip()] if file.suffix == ".jsonl" else json.loads(text)

    def dump(self, file, doc, before, change):
        """The file with the change. Where the old value stands in it only once, nothing else moves; otherwise it is written anew as the program itself does."""
        if file.suffix == ".jsonl":
            return "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in doc)
        if change:
            key, old, new = change
            one, other = (f"{json.dumps(key, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}" for v in (old, new))
            if before.count(one) == 1:
                try:
                    if json.loads(text := before.replace(one, other)) == doc:
                        return text
                except ValueError:
                    pass
        return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"

    # for her main thread

    def put(self, file, path, old, new):
        """new: the new value; MISSING takes the note out of its list. old MISSING: a note is added to the list at this path."""
        before = file.read_text(encoding="utf-8")
        doc = self.read(file)
        change = None
        if old is MISSING:
            there = get(doc, path)
            if there is MISSING and len(path) == 1 and isinstance(doc, dict):
                there = doc[path[0]] = []
            if not isinstance(there, list):
                raise Refused("этого списка уже нет")
            there.append(new)
            if inside(path):
                ruled(doc, (*path, len(there) - 1), new)
        else:
            if file.parent.name == "profiles" and path == ("callsign",):
                doc = {**PROFILE, **doc}
                if new and not (found := [c for c, _, _ in ham.calls(new.strip(), True)][:1]):
                    raise Refused("это не похоже на позывной: латинские буквы и цифра, как ES1ABC")
                new = found[0] if new else ""
            if get(doc, path) != old:
                raise Refused("она сама это только что изменила. Посмотри ещё раз")
            where, last = get(doc, path[:-1]), path[-1]
            if new is MISSING:
                if inside(path) and len(where) == 1 and path[-2] in ("weapons", "scenes", "heroes"):
                    raise Refused("последнее отсюда убрать нельзя")
                del where[last]
            elif inside(path):
                ruled(doc, path, new)
            else:
                where[last], change = new, isinstance(last, str) and (last, old, new)
        text = self.dump(file, doc, before, change)
        write(file, text)
        self.done.append((file, before, text))

    def rewrite(self, file, old, new):
        """A whole text, from the editor. What she has added at its end meanwhile stays."""
        now = file.read_text(encoding="utf-8") if file.exists() else ""
        if now != old:
            if not now.startswith(old):
                raise Refused("она сама изменила этот текст, пока ты писал")
            new = new.rstrip("\n") + "\n" + now[len(old):]
        if file.suffix == ".json":
            json.loads(new)
        write(file, new)
        self.done.append((file, now, new))

    def undo(self):
        """Returns the name of the file."""
        if not self.done:
            raise Refused("возвращать нечего")
        file, before, after, *both = self.done[-1]
        if file.read_text(encoding="utf-8") != after:
            raise Refused("после этого она сама тут писала, вернуть нельзя")
        if before is None:
            file.unlink()
        else:
            write(file, before)
        self.done.pop()
        for other in both:  # of her other self, changed by the same press
            other.undo()
        return file.name

    def able(self, k):
        """How the switch of this skill stands: True, False or "auto"."""
        cfg = character.settings(self.home)
        return cfg.get(k, k == "sulks") is not False if k in OWN and k != "wikipedia" else features.state(cfg, k)

    def switch(self, k, on):
        """In her own settings, over the shared ones."""
        file = self.home / "config.json"
        before = file.read_text(encoding="utf-8") if file.exists() else None
        doc = json.loads(before) if before else {}
        if k in OWN:
            doc[k] = on
        else:
            doc["features"] = {**(doc.get("features") or {}), k: on}
        write(file, text := self.dump(file, doc, before, None))
        self.done.append((file, before, text))

    # what there is

    def shelf(self):
        """[(heading, file, title, hint)], only what she has."""
        out, tongue = [], "en" if self.home.name.endswith("_en") else "ru"
        for group, those in SHELF.items():
            for f, title, hint in those:
                f = self.home / f if isinstance(f, str) else f.with_name(f.name.replace("{}", tongue))
                if f.exists() and (f.is_dir() or f.stat().st_size > 3):
                    out.append((group, f, title, hint))
        return out

    def game(self):
        """The last game with rules that has heroes: (file, its place in it, the story), or None."""
        file = self.home / "stories.json"
        try:
            those = [(s.get("last") or "", i, s) for i, s in enumerate(self.read(file)) if (s.get("game") or {}).get("heroes")]
            return (file, max(those, key=lambda x: x[:2])[1], max(those, key=lambda x: x[:2])[2]) if those else None
        except (OSError, ValueError, AttributeError, TypeError):
            return None


def spoken_number(path, x):
    """The scenes are counted from one by people and from nothing by the program."""
    return x + 1 if inside(path) == ("scene",) else x


OFF = ("выключить",)  # where «[выключить искина]» leads


class Row:
    """One line to choose. go: where Enter leads; path: where its value stands in the file."""

    def __init__(self, text, label="", note="", go=None, path=None, value=MISSING, secret=False, line=0, group=""):
        self.group = group  # the heading it stands under
        self.text, self.label, self.note, self.go, self.path, self.value, self.secret, self.line = text, label, note, go, path, value, secret, line


class Desk:
    """send(what, then): lets her main thread do something, then(words) tells how it went. show(file): opens a picture. edit(file, line): opens the editor, returns the new text or None."""

    def __init__(self, homes, send, show, edit, choose=None, off=None, powers=list, command=None):
        self.command, self.told = command, []  # command(line, over): what the console does with it, see commands.py; told: what it answered at length
        self.off, self.powers, self.wish = off, powers, off  # off: switches this being off and says so, or None; powers(): the other rows about power, see power.py; wish: what a yes would do
        self.all, self.which = [Papers(h) for h in homes], 0
        self.send, self.show, self.edit, self.choose = send, show, edit, choose  # choose(kind, id): another model, see models.py; kind "gender": "he" or "she"
        self.body = character.me.home if character.me.home in homes else homes[0]  # whose rights.json counts for both selves
        self.trail, self.at, self.said, self.line, self.sure, self.rows = [], 0, "", None, None, []  # trail: [(title, file, path, where one stood before)]; line: what is being typed; sure: the row to be deleted at the second press
        self.look()

    papers = property(lambda self: self.all[self.which])

    def title(self):
        return " › ".join([console.his("Её записи") + (f" ({self.papers.home.name})" if len(self.all) > 1 else ""), *(t for t, *_ in self.trail)])

    def look(self):
        """Reads anew what is shown."""
        try:
            self.rows = self.find()
            if not self.trail or self.asks() or self.skills() or self.models() or self.dials() or self.commands() or self.rights() and len(self.trail[-1][2]) > 1:  # our own words, and not those of a file
                for r in self.rows:
                    r.text, r.label, r.note, r.group = map(console.his, (r.text, r.label, r.note, r.group))
        except (OSError, ValueError, KeyError, TypeError) as e:
            self.rows, self.said = [], f"не открывается: {e!r}"[:200]
        self.at = max(0, min(self.at, len(self.rows) - 1))

    def find(self):
        if not self.trail:
            return [*self.table(), *(Row(title, note=hint, go=(title, f, ()), group=group) for group, f, title, hint in self.papers.shelf()),
                    Row("Умения", note="включено, авто или выключено; действует, когда она проснётся снова", go=("Умения", self.papers.home / "config.json", ("features",)), group="Настройки"),
                    *([Row("Он или она", character.me.get("gender"), "Enter меняет сразу: голос, слова и характер; память остаётся", path=("character_is",), value="she" if character.me.he else "he", group="Настройки")] if character.me.either and character.me.home == self.papers.home else []),
                    Row("Какая лапа", steps.TITLES[steps.handed(self.body)], "Enter меняет: левша, правша или обе; какой машет", path=("hand",), value=steps.handed(self.body), group="Настройки"),
                    Row("Права", note="кому, кроме хоста, можно обновлять, перезапускать и выключать; действуют сразу", go=("Права", rights.home_of(self.body), ("rights",)), group="Настройки"),
                    Row("Числа и режимы", note="болтовня, шёпот, сон, статус, шрифт и другие; действуют сразу", go=("Числа и режимы", self.papers.home / "config.json", ("dials",)), group="Настройки"),
                    *([Row("Команды", note="всё, что понимает консоль; то же в чате и голосом", go=("Команды", self.papers.home / "config.json", ("commands",)), group="Настройки")] if self.command else []),
                    Row("Модели", note="text to text, image to text, голос и слух; меняются сразу, новые появляются сами", go=("Модели", self.papers.home / "config.json", ("models",)), group="Настройки"),
                    *(Row(x.text, x.label, x.note, go=(x.asks, self.papers.home / "config.json", OFF) if x.asks else None, path=("power",), value=x, group=x.group) for x in self.powers()),
                    *([Row("[выключить искина]", note="сначала дневник, потом сон; разбудить: ./start.sh", go=("Выключить?", self.papers.home / "config.json", OFF), group="Искин")] if self.off else [])]
        _, file, path, _ = self.trail[-1]
        if path == OFF:
            return [Row("нет", path=OFF, value=False), Row("да", path=OFF, value=True)]
        if self.skills():
            return [Row(STANDS[self.papers.able(k)], title, hint, path=(k,), value=self.papers.able(k), group=group) for group, those in SKILLS.items() for k, title, hint in those]
        if self.rights():
            has = rights.load(self.body)
            if len(path) > 1:
                own = bool((character.settings(self.body).get("resonite") or {}).get("command"))
                return [Row("можно" if r in has.get(path[1], {}).get("may", ()) else "нельзя", title, path=(path[1], r), value=r in has.get(path[1], {}).get("may", ())) for r, (_, _, title, computer) in rights.ALL.items() if own or not computer] + ([Row("решает сам" if circle.welcome(self.body, path[1]) else "нельзя", "Приглашать к себе домой", path=(path[1], "home"), value=circle.welcome(self.body, path[1]))] if own else [])
            those = sorted(rights.known(self.body).items(), key=lambda x: x[0] not in has)  # those who have any first, then the last one met
            return [Row(name, note=", ".join(rights.ALL[r][2].lower() for r in has[k]["may"]) if k in has else "", go=(name, file, ("rights", k)), group="Уже можно" if k in has else "Остальные знакомые") for k, (name, _) in those]
        if self.dials():
            return [Row(dials.shown(k, dials.get(self.body, k)), d.title, d.hint, path=(k,), value=dials.get(self.body, k)) for k, d in dials.ALL.items()]
        if self.commands():
            import commands  # it asks many modules for their words, and some of them ask this one
            return [Row(c.names[0] + (f" {c.more}" if c.more else ""), note=c.hint, value=c) for c in commands.ALL if not c.real or character.settings(self.body).get("body") == "user"]
        if path == ("told",):
            return [Row(x) for x in self.told]
        if self.models():
            cfg = character.settings(self.papers.home)
            return [Row(x["name"], "● выбрана" if x["now"] else "·", x["note"], path=(kind,), value=x["id"], group=title) for kind, title in models.TITLES.items() for x in models.choices(cfg, kind)]
        if file.is_dir():
            if file.name == "notebook":
                head = lambda f: next((l.lstrip("# ") for l in f.read_text(errors="replace").splitlines() if l.startswith("#")), f.stem)
                return [Row(head(f), go=(head(f), f, ())) for f in sorted(file.glob("*.txt"))]
            out = []
            for f in sorted(file.glob("*.json")):
                try:
                    d = json.loads(f.read_text())
                    out.append((str(d.get("last_seen") or ""), Row(", ".join(d.get("call") or []) or d.get("name") or f.stem, note=f"{d.get('name') or f.stem} · сообщений {d.get('messages', 0)} · виделись {str(d.get('last_seen') or 'никогда')[:16]}", go=((d.get("call") or [d.get("name") or f.stem])[0], f, ()))))
                except (OSError, ValueError, AttributeError, TypeError):
                    out.append(("", Row(f.stem, note="карточка не читается", go=(f.stem, f, ()))))
            return [r for _, r in sorted(out, key=lambda x: x[0], reverse=True)]
        if file.suffix in TEXTS:
            return self.parts(file)
        doc = get(self.papers.read(file), path)
        if doc is MISSING:
            raise KeyError("этого больше нет")
        out = []
        if isinstance(doc, list):
            for i, x in enumerate(doc):
                out.append(self.row(file, (*path, i), "", x))
            if file.suffix == ".jsonl" or out and all(when(x) for x in doc if isinstance(x, dict)) and any(isinstance(x, dict) for x in doc):
                out.reverse()  # the newest first
            return out
        if not isinstance(doc, dict):
            return [self.row(file, path, "", doc)]
        if file.parent.name == "profiles" and not path:
            doc = {**PROFILE, **doc}
        said = {k[1:]: v for k, v in doc.items() if str(k).startswith("_") and small(v)}  # explanations in config.json
        of = inside(path) if file.name == "stories.json" else None
        if of is not None and of != ("heroes",) and of[-1:] != ("abilities",):
            R = rules(self.papers.read(file), path)
            doc = {k: doc[k] for k in ([*LABELS["red"], *red.SKILLS] if R is red else GAME) if k in doc and (k not in ("slots", "injuries") or doc[k])}
        for k, v in doc.items():
            if of is not None:
                out.append(self.row(file, (*path, k), v.get("name", k) if of == ("heroes",) else titled(k, rules(self.papers.read(file), path)), v, player(get(self.papers.read(file), path[:1]), k, v) if of == ("heroes",) else ""))
            elif not str(k).startswith("_"):
                out.append(self.row(file, (*path, k), k if file.name == "sulks.json" and not path else name(k) if file.name != "config.json" else k, v, said.get(k, "")))
            if of is not None and k == "id" and "injuries" not in of:
                out[-1].note = R.about(R.MONSTERS[v]) + "; + и − меняют"
        return out

    def asks(self):
        """Whether one stands before «Выключить?»."""
        return bool(self.trail) and self.trail[-1][2] == OFF

    def answer(self, yes):
        self.back()
        self.said = console.his(self.wish()) if yes else "ничего не изменено"
        self.look()

    def skills(self):
        """Whether one stands before her switches."""
        return bool(self.trail) and self.trail[-1][1:3] == (self.papers.home / "config.json", ("features",))

    def rights(self):
        """Whether one stands before the people who may do something, or before what one of them may."""
        return bool(self.trail) and self.trail[-1][2][:1] == ("rights",) and self.trail[-1][1].name == rights.FILE

    def models(self):
        """Whether one stands before the list of models."""
        return bool(self.trail) and self.trail[-1][1:3] == (self.papers.home / "config.json", ("models",))

    def dials(self):
        """Whether one stands before her numbers and modes, see dials.py."""
        return bool(self.trail) and self.trail[-1][2] == ("dials",)

    def commands(self):
        """Whether one stands before the commands of the console."""
        return bool(self.trail) and self.trail[-1][2] == ("commands",)

    def phrases(self):
        """"phrases" or "faces" before a list of catchwords or smileys: there Insert adds and Delete takes away. Or None."""
        return {catchwords.NAME: "phrases", smiley.NAME: "faces"}.get(self.trail[-1][1].name) if self.trail and not self.trail[-1][2] else None

    def phrase(self, words, took=None):
        """Changes such a list by what would stand behind its command; Ctrl+Z turns it back."""
        file, which = self.trail[-1][1], self.phrases()
        def job():
            before = file.read_text(encoding="utf-8")
            if took and before.splitlines()[took[0] - 1:took[0]] != [took[1]]:
                raise Refused("список за это время изменился, посмотри ещё раз")
            said = dials.phrases(file.parent, which, words)
            if (after := file.read_text(encoding="utf-8")) != before:
                self.papers.done.append((file, before, after))
            return said
        self.do(job)

    def dial(self, key, value):
        """One of her dials; Ctrl+Z turns it back. value(): what it shall be, asked when her main thread has time."""
        def job():
            files = dials.files(self.body, key)
            before = {f: f.read_text(encoding="utf-8") if f.exists() else None for f in files}
            new = value()
            self.choose("dial", (key, new)) if self.choose else dials.put(self.body, key, new)
            after = {f: f.read_text(encoding="utf-8") for f in files if f.exists()}
            first, *more = [(f, before[f], x) for f, x in after.items() if x != before[f]] or [None]
            if first:
                others = [Papers(f.parent) for f, _, _ in more]  # of the other self, changed by the same press
                for one, what in zip(others, more):
                    one.done.append(what)
                self.papers.done.append((*first, *others))
            return f"{dials.ALL[key].title}: {dials.shown(key, new)}"
        self.do(job)

    def run(self, line):
        """A line for the console, from the page of commands."""
        said = self.command(line, lambda words: (setattr(self, "said", words.splitlines()[0][:200] if words else ""), console.refresh()))
        if "\n" in said:
            self.told = said.splitlines()
            self.trail.append((line.split()[0], self.papers.home / "config.json", ("told",), self.at))
            self.at = 0
            self.look()
        self.said = said.splitlines()[0][:200] if said else "принято"

    def table(self):
        """Who sits at the gaming table: straight from the first page to everybody's health."""
        if not (last := self.papers.game()):
            return []
        file, i, s = last
        g, out, R = s["game"], [], RULES.get(s["game"].get("system"), dnd)
        for k, h in sorted(g["heroes"].items(), key=lambda x: bool(x[1].get("npc"))):
            r = self.row(file, (i, "game", "heroes", k), h["name"], h, player(s, k, h))
            r.go = (f"{h['name']} ({r.note})", *r.go[1:])
            out.append(r)
        for where in ("foes", "waiting", "met"):
            for n, f in enumerate(g.get(where, [])):
                r = self.row(file, (i, "game", where, n), f["name"], f)
                r.text = (f"{R.name(R.MONSTERS[f['id']])}, " if f["of"] != R.name(R.MONSTERS[f["id"]]) else "") + f"здоровье {f['hp']} из {f['max']}, при нём {belongings(f.get('loot'), R)}"
                r.note = ("побеждён, остался позади" if f.get("behind") and f["fate"] == "won" else FATES.get(f["fate"], "")) if where == "met" else "ВРАГ" + (", ждёт начала боя" if where == "waiting" else ", побеждён" if f["hp"] <= 0 else "")
                out.append(r)
        out.append(Row("Ход игры", note="приключение, сцены, отряд" + ("" if g.get("waiting") or any(f["hp"] > 0 for f in g["foes"]) else "; врагов сейчас нет, поставить: /враг гоблин 2"), go=("Ход игры", file, (i, "game"))))
        for r in out:
            r.group = str(s.get("title") or "Игра") + ("" if s.get("on") else ", отложена")
        return out

    def row(self, file, path, label, x, note=""):
        R = rules(self.papers.read(file), path) if inside(path) is not None else dnd
        if small(x):
            return Row(spoken(path, x, R) or "—", label, note, path=path, value=x)
        if inside(path):
            told = f"{R.name(R.CLASSES[x['class']])} {x['level']} {'ранга' if R is red else 'уровня'}, здоровье {x['hp']} из {x['max']}" if isinstance(x, dict) and "class" in x else ", ".join(f"{titled(k, R)} {v}" for k, v in x.items()) if path[-1] in ("abilities", "items") or path[-1] == "skills" and isinstance(x, dict) else dnd.name(red.INJURIES[x["id"]]) + (", перевязано" if x.get("tied") else "") if len(path) > 1 and path[-2] == "injuries" else ", ".join(dnd.name(red.INJURIES[i["id"]]) for i in x) if path[-1] == "injuries" else belongings(x, R) if path[-1] == "loot" else ", ".join(spoken((*path, i), v, R) for i, v in enumerate(x)) or "пусто" if isinstance(x, list) and all(map(small, x)) else head(x)
            return Row(told, label, note, go=(label or head(x)[:40], file, path), path=path, value=x)
        flat = isinstance(x, dict) and when(x) or ""
        title = label or (head(x)[:40] + ("…" if len(head(x)) > 40 else ""))
        return Row(head(x), label, note or flat, go=(title, file, path), path=path, value=x, secret=isinstance(x, dict) and x.get("secret") is True)

    def parts(self, file):
        """A text by its headings."""
        out, now, start, title = [], [], 1, ""
        def over():
            if title or any(l.strip() for l in now):
                out.append(Row("\n".join(now).strip() or "—", title, line=start, value=None))
        for n, l in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
            if file.suffix == ".txt" and l.startswith("#"):
                continue  # an explanation for whoever opens the file
            if file.suffix == ".txt" and not l.startswith("== ") and not title and l.strip():
                out.append(Row(l, line=n, value=None))
            elif m := re.match(r"==\s+(.*)" if file.suffix == ".txt" else r"#+\s+(.*)", l):
                over()
                now, start, title = [], n, m[1]
            else:
                now.append(l)
        over()
        return out[::-1] if file.name.startswith("diary") else out

    # what the keys do

    def here(self):
        rows = self.rows  # her main thread may just be reading them anew
        return rows[min(self.at, len(rows) - 1)] if rows else None

    def list_(self):
        """The list one stands in, or None."""
        if not self.trail or self.asks() or self.skills() or self.models() or self.dials() or self.commands() or self.trail[-1][2] == ("told",) or self.rights() or self.trail[-1][1].is_dir() or self.trail[-1][1].suffix in TEXTS:
            return None
        _, file, path, _ = self.trail[-1]
        try:
            doc = get(self.papers.read(file), path)
        except (OSError, ValueError):
            return None
        return doc if isinstance(doc, list) else None

    def feed(self, data, over=False):
        """What the keyboard sent. Returns False when it is time to close."""
        if self.line:
            for what, *more in self.line.feed(data, over):
                if what == "escape":
                    self.line, self.said = None, "ничего не изменено"
                elif what == "send" or what == "newest":
                    self.write(more[0] if more else "")
                elif what == "notes":
                    return False
            return True
        for key in self.keys.split(data, over):
            if key == "notes" or key == "escape" and not self.trail:
                return False
            if not isinstance(key, typed.Pasted):
                self.press(key)
        return True

    keys = property(lambda self: self.__dict__.setdefault("_keys", typed.Line()))

    def press(self, key):
        if key != "delete":
            self.sure = None
        self.said, r, page = "", self.here(), 10
        match key:
            case "before": self.at = max(0, self.at - 1)
            case "after": self.at = min(max(0, len(self.rows) - 1), self.at + 1)
            case "page up": self.at = max(0, self.at - page)
            case "page down": self.at = min(max(0, len(self.rows) - 1), self.at + page)
            case "home" | "oldest": self.at = 0
            case "end" | "newest": self.at = max(0, len(self.rows) - 1)
            case "escape" | "left" | "rub": self.back()
            case "send" | "right": self.enter(r, key)
            case "delete": self.delete(r)
            case "insert": self.add()
            case "undo": self.do(lambda: f"вернула как было: {self.papers.undo()}")
            case "talk" if len(self.all) > 1:
                self.which, self.trail, self.at = (self.which + 1) % len(self.all), [], 0
                self.look()
            case " ": self.picture()
            case "д" | "Д" | "y" | "Y" | "н" | "Н" | "n" | "N" if self.asks(): self.answer(key in "дДyY")
            case "+" | "=": self.step(r, 1)
            case "-" | "−": self.step(r, -1)

    def number(self, r):
        """(file, where it stands) of the number that + and - change: the row itself, or on the first page the health of whom one stands on. Or None."""
        if r and r.go and not self.trail and isinstance(r.value, dict) and "hp" in r.value:
            return r.go[1], (*r.path, "hp")
        if r and self.trail and r.path and r.path[-1] == "id" and inside(r.path) and "injuries" not in r.path:
            return self.trail[-1][1], r.path  # who an enemy is: the next kind, or the one before
        return (self.trail[-1][1], r.path) if r and self.trail and r.path and isinstance(r.value, (int, float)) and not isinstance(r.value, bool) else None

    def step(self, r, way):
        if r and self.dials():
            return self.dial(r.path[0], lambda: dials.step(self.body, r.path[0], way))
        if not (at := self.number(r)):
            self.said = "+ и − меняют только числа"
            return
        file, path = at
        def job():
            R = rules(self.papers.read(file), path)
            now = get(self.papers.read(file), path)  # several presses may wait for her together
            if path[-1] == "id":
                those = kinds(R)
                at = next(i for i, m in enumerate(those) if m["id"] == now) + way
                if not 0 <= at < len(those):
                    return "дальше врагов нет: это " + ("самый слабый" if way < 0 else "самый сильный")
                self.papers.put(file, path, now, R.name(those[at]))
                return f"теперь это {R.name(those[at])}, здоровье и удары тоже его"
            new = round(now + way * .1, 3) if isinstance(now, float) else now + way
            self.papers.put(file, path, now, spoken_number(path, new))
            if "met" in path and path[-1] == "hp":
                return "снова на ногах и ждёт начала боя"
            return f"{titled(path[-1], R) if inside(path) else name(path[-1])}: {spoken(path, get(self.papers.read(file), path), R)}"
        self.do(job)

    def back(self):
        if self.trail:
            *_, self.at = self.trail.pop()
            self.look()

    def enter(self, r, key="send"):
        if not r:
            return
        if r.path == ("power",) and not r.go:
            return self.do(r.value.do)
        if r.go:
            title, file, path = r.go
            if path == OFF:
                self.wish = r.value.do if r.path == ("power",) else self.off
            if not path and file.suffix == ".json":  # a file with one list in it: straight to the list
                try:
                    doc = self.papers.read(file)
                    if isinstance(doc, dict) and len(doc) == 1 and isinstance(next(iter(doc.values())), list):
                        path = (next(iter(doc)),)
                except (OSError, ValueError):
                    pass
            self.trail.append((title, file, path, self.at))
            self.at = 0
            return self.look()
        if key != "send":
            return
        if not self.trail and r.path == ("character_is",):
            return self.do(lambda: self.choose("gender", r.value) if self.choose else "менять можно, только когда она не спит")
        if not self.trail and r.path == ("hand",):
            return self.do(lambda: steps.TITLES[steps.turn(self.body, steps.HANDS[(steps.HANDS.index(r.value) + 1) % 3])])
        if self.asks():
            return self.answer(r.value)
        if self.models():
            return self.do(lambda: self.choose(r.path[0], r.value) if self.choose else "менять модели можно, только когда она не спит")
        if self.trail[-1][2] == ("told",):
            return
        if self.dials() and dials.ALL[r.path[0]].unit == dials.CHOICE:
            return self.step(r, 1)
        if self.dials() or self.commands():
            self.line, self.adding = typed.Line(), False
            return self.line.put(r.value.names[0] + (" " if r.value.more else "") if self.commands() else r.text)
        file = self.trail[-1][1]
        if file.suffix in TEXTS:
            return self.text(file, r.line)
        if self.rights():
            (key, right), person = r.path, self.trail[-1][0]
            def turn():
                if right == "home":
                    circle.put(self.body, key, person, not r.value)
                    return f"{person}: приглашать домой: {'нельзя' if r.value else 'решает сам'}"
                rights.put(self.body, key, person, {right}, not r.value)
                return f"{person}: {rights.ALL[right][2].lower()}: {'нельзя' if r.value else 'можно'}"
            return self.do(turn)
        if self.skills() and r.value == "auto":
            return self.change(r, False)
        if isinstance(r.value, bool):
            return self.change(r, "auto" if self.skills() and r.value and r.path[0] in wakes.AUTO else not r.value)
        self.line = typed.Line()
        self.line.put(spoken(r.path, r.value) if r.path else words(r.value))
        self.adding = False

    def text(self, file, line):
        old = file.read_text(encoding="utf-8")
        new = self.edit(file, line)
        if new is None or new == old:
            self.said = "ничего не изменено" if new is not None else self.said or "редактор не открылся"
            return
        if not new.strip():
            self.said = "пустым этот текст не сохраняю"
            return
        def save():
            try:
                self.papers.rewrite(file, old, new)
            except (Refused, OSError, ValueError) as e:  # an hour of writing must not be lost
                copy = file.with_name(f"unsaved_{datetime.datetime.now():%H%M%S}_{file.name}")
                write(copy, new)
                raise Refused(f"{e}. Твой текст лежит в {copy.name}")
            return "сохранено"
        self.do(save)

    def write(self, text):
        """Enter, after typing."""
        if self.adding and self.phrases():
            self.line = None
            return self.phrase("+ " + text.strip()) if text.strip() else None
        if self.adding:
            self.line = None
            return self.do(lambda f=self.trail[-1][1], p=self.trail[-1][2], n=self.note(text): self.papers.put(f, p, MISSING, n) or "добавлено") if text else None
        r, new = self.here(), text
        if self.commands():
            self.line = None
            return self.run(text.strip()) if text.strip().startswith("/") else setattr(self, "said", "ничего не сделано")
        if self.dials():
            try:
                new = dials.parse(r.path[0], text, r.value)
            except ValueError:
                self.said = f"здесь нужно {dials.need(r.path[0])}"
                return self.line.put(text)
            self.line = None
            return self.dial(r.path[0], lambda: new)
        if isinstance(r.value, (int, float)):
            try:
                new = float(text.replace(",", "."))
                new = int(new) if new == int(new) else new
            except (ValueError, OverflowError):
                self.said = "здесь нужно число"
                return self.line.put(text)
        self.line = None
        if r.value is None and not new or (text == spoken(r.path, r.value) if r.path else new == r.value):
            self.said = "ничего не изменено"
            return
        self.change(r, new)

    def change(self, r, new):
        file = self.trail[-1][1]
        if self.skills():  # one being: both of her selves can the same
            def turn():
                others = [p for p in self.all if p is not self.papers]
                for p in (*others, self.papers):
                    p.switch(r.path[0], new)
                self.papers.done[-1] += tuple(others)
                return f"{r.label}: {STANDS[new]}. " + (AUTO if new == "auto" else "") + console.his("Подействует, когда она проснётся снова")
            return self.do(turn)
        def save():
            self.papers.put(file, r.path, r.value, new)
            if "met" in r.path and r.path[-1] == "hp" and new:
                self.back()  # he does not lie there any more
                return "снова на ногах и ждёт начала боя"
            return "сохранено"
        self.do(save)

    def delete(self, r):
        those = self.erased()
        if self.phrases() and r and r.line:
            if self.sure != (self.at, r.text):
                self.sure, self.said = (self.at, r.text), "Удалить эту строку? Нажми Delete ещё раз"
                return
            self.sure = None
            mod = catchwords if self.phrases() == "phrases" else smiley
            return self.phrase("- " + next(iter(mod.parsed(r.text)), r.text), (r.line, r.text))
        if those is None or not r or r.path is None or not self.trail and not inside(r.path):
            self.said = "удалить можно только запись из списка"
        elif self.sure != (self.at, r.path):
            self.sure, self.said = (self.at, r.path), (f"Убрать из игры: {r.label}, {r.note}?" if isinstance(r.value, dict) and "hp" in r.value else "Удалить эту запись?") + " Нажми Delete ещё раз"
        else:
            self.sure, file = None, self.trail[-1][1] if self.trail else r.go[1]
            if file.suffix == ".jsonl":
                self.said = "снимки отсюда не удаляю: к записи относится и сама картинка"
                return
            self.do(lambda: self.papers.put(file, r.path, r.value, MISSING) or "удалено. Ctrl+Z вернёт")

    def erased(self):
        """Where something can be deleted: a list, and the heroes of a game."""
        if not self.trail:
            r = self.here()
            return self.rows if r and r.path and inside(r.path) else None
        return self.rows if self.trail[-1][1].name == "stories.json" and self.trail[-1][2][-1:] == ("heroes",) else self.list_()

    def may_add(self):
        if self.phrases():
            return True
        those = self.list_()
        if those is None or self.trail[-1][1].suffix == ".jsonl":
            return False
        return bool(those) and isinstance(those[-1], str) or self.trail[-1][1].name == "stories.json" and self.trail[-1][2][-1:] == ("things",) or self.trail[-1][1].parent.name == "profiles" and self.trail[-1][2][-1:] and self.trail[-1][2][-1] in {*NEW, "style", "feelings", "call", "species"}

    def add(self):
        if not self.may_add():
            self.said = "сюда добавить нельзя: добавляю в списки фраз и в карточку человека"
            return
        self.line, self.adding = typed.Line(), True

    def note(self, text):
        those, last = self.list_() or [], self.trail[-1][2][-1]
        if last not in NEW or those and isinstance(those[-1], str):
            return text.strip()
        now = f"{datetime.datetime.now():%Y-%m-%d %H:%M}"
        return {"text": text, "secret": False, "since": now} if NEW[last] else {"date": now, "text": text}

    def picture(self):
        """Space: the picture this is about."""
        r, (_, file, path, _) = self.here(), self.trail[-1] if self.trail else (0, pathlib.Path(), (), 0)
        d = r and isinstance(r.value, dict) and r.value or file.suffix == ".jsonl" and get(self.papers.read(file), path[:1])
        if file.suffix != ".jsonl" or not isinstance(d, dict) or not d.get("file"):
            return
        shown = file.parent / pathlib.Path(d["file"]).name
        self.said = "открываю картинку" if shown.exists() and self.show(shown) else "картинка не открывается"

    def do(self, what):
        self.said = console.his("сохраню, как только она освободится")
        def job():
            try:
                self.said = what()
            except (Refused, OSError, ValueError, KeyError, IndexError, TypeError) as e:
                self.said = "не вышло: " + (str(e) if isinstance(e, Refused) else repr(e)[:200])
            self.look()
        self.send(job)

    def hint(self):
        """The keys that do something here."""
        if self.line:
            return "Enter сохранить · Esc не менять · Alt+Enter новая строка"
        r, md = self.here(), bool(self.trail) and self.trail[-1][1].suffix in TEXTS
        those = self.erased()
        return " · ".join(filter(None, ("↑↓ выбрать", "Enter " + ("открыть" if r.go else "открыть в редакторе" if md else "выбрать" if self.models() else "набрать" if self.commands() else "переключить" if isinstance(r.value, bool) or self.skills() else "исправить") if r else "", "+ − здоровье" if (n := self.number(r)) and not self.trail else "+ − изменить" if n or r and self.dials() else "", "Esc назад" if self.trail else "Esc закрыть",
                                       "Space картинка" if self.trail and self.trail[-1][1].suffix == ".jsonl" else "Insert добавить" if self.may_add() else "", "Delete удалить" if self.phrases() and r or those and (not self.trail or self.trail[-1][1].suffix != ".jsonl") else "", "Tab другая половинка" if len(self.all) > 1 else "", "Ctrl+Z вернуть" if self.papers.done else "")))


def show(file):
    """In the usual program for pictures."""
    try:
        subprocess.Popen(["xdg-open", str(file)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        return True
    except OSError:
        return False


def editor(file, line):
    """The command that opens a file at this line: the person's own choice, or else what is there."""
    own = (os.environ.get("VISUAL") or os.environ.get("EDITOR") or "").split()
    tool = own or next(([t] for t in ("mcedit", "nano", "vim", "vi") if shutil.which(t)), None)
    if not tool:
        return None
    kind = pathlib.Path(tool[0]).name
    return [*tool, *([f"+{line}"] if kind in ("nano", "vim", "vi", "nvim", "mcedit", "emacs", "micro") else []), str(file)]


def edit(file, line, run):
    """The text as it comes out of the editor, or None. run(command): lends it the terminal. She never reads a half-written text: a copy is edited."""
    with tempfile.TemporaryDirectory(prefix="soulkit_") as d:  # only its owner can look into it
        copy = pathlib.Path(d) / file.name
        copy.write_text(file.read_text(encoding="utf-8"), encoding="utf-8")
        command = editor(copy, line)
        if not command or not run(command):
            return None
        return copy.read_text(encoding="utf-8")
