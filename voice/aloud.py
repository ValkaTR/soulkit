"""Writes out what her voice cannot read: numbers with their units, in the right Russian case, callsigns, Q-codes, and Estonian, which the voice model does not know, in Russian letters.
Only for the ears: on her panel everything stays as she wrote it. words(text, before) returns the text for the voice and its language."""
import collections, functools, math, pathlib, re

QUESTIONS = pathlib.Path(__file__).resolve().parents[1] / "radio" / "exam"

# --- Russian numbers
CASES = "nom gen dat ins pre".split()
ONES = {1: ("один", "одного", "одному", "одним", "одном"), 2: ("два", "двух", "двум", "двумя", "двух"), 3: ("три", "трёх", "трём", "тремя", "трёх"), 4: ("четыре", "четырёх", "четырём", "четырьмя", "четырёх")}
SMALL = "ноль один два три четыре пять шесть семь восемь девять десять одиннадцать двенадцать тринадцать четырнадцать пятнадцать шестнадцать семнадцать восемнадцать девятнадцать".split()
TENS = "_ _ двадцать тридцать сорок пятьдесят шестьдесят семьдесят восемьдесят девяносто".split()
HUNDREDS = "_ сто двести триста четыреста пятьсот шестьсот семьсот восемьсот девятьсот".split()
BIG = ((10 ** 9, ("миллиард", "миллиарда", "миллиардов", "миллиард"), "m"), (10 ** 6, ("миллион", "миллиона", "миллионов", "миллион"), "m"), (1000, ("тысяча", "тысячи", "тысяч", "тысяч"), "f"))
ORDINAL = dict(enumerate("нулевой первый второй третий четвёртый пятый шестой седьмой восьмой девятый десятый одиннадцатый двенадцатый тринадцатый четырнадцатый пятнадцатый шестнадцатый семнадцатый восемнадцатый девятнадцатый".split()))
ORDINAL |= dict(zip(range(20, 100, 10), "двадцатый тридцатый сороковой пятидесятый шестидесятый семидесятый восьмидесятый девяностый".split()))
ORDINAL |= dict(zip(range(100, 1000, 100), "сотый двухсотый трёхсотый четырёхсотый пятисотый шестисотый семисотый восьмисотый девятисотый".split())) | {1000: "тысячный", 2000: "двухтысячный"}
MONTHS = "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split()
PREPOSITIONS = {"gen": "из от до без около более менее больше меньше для после кроме свыше против среди с со".split(), "dat": ["к", "ко"], "ins": "между над под перед".split(), "pre": "о об при".split()}


PLAIN = set("когда тогда всегда сразу меня тебя себя много мало тоже либо даже если зато пока сюда туда около или потому этого была было были".split())  # tell nothing about the number before them


def soft(word, case):
    """пять, двадцать, пятьдесят, сорок."""
    if case == "nom":
        return word
    if word in ("сорок", "девяносто", "сто"):
        return {"сорок": "сорока", "девяносто": "девяноста", "сто": "ста"}[word]
    if word.endswith("десят"):
        head = word[:-5]
        return soft(head, case) + ("десятью" if case == "ins" else "десяти")
    if word == "восемь":
        return "восемью" if case == "ins" else "восьми"
    return word + "ю" if case == "ins" else word[:-1] + "и"


def small(n, case, sex):
    """1 to 999."""
    out, at = [], CASES.index(case)
    if n >= 100:
        h, n = n // 100, n % 100
        if case == "nom" or h == 1:
            out.append(soft(HUNDREDS[h], case))
        else:
            out.append((ONES[h][at] if h in ONES else soft(SMALL[h], case)) + {"gen": "сот", "dat": "стам", "ins": "стами", "pre": "стах"}[case])
    if n >= 20:
        out.append(soft(TENS[n // 10], case))
        n %= 10
    if n in ONES:
        w = ONES[n][at]
        if n == 1 and sex != "m":
            w = {"f": ("одна", "одной", "одной", "одной", "одной"), "n": ("одно", *ONES[1][1:]), "a": ("одну", "одной", "одной", "одной", "одной")}[sex][at]
        elif n == 2 and sex in "fa" and case == "nom":
            w = "две"
        out.append(w)
    elif n:
        out.append(soft(SMALL[n], case))
    return out


def form(n):
    """0: один метр, 1: два метра, 2: пять метров."""
    return 2 if n % 100 in range(11, 15) or n % 10 not in (1, 2, 3, 4) else 0 if n % 10 == 1 else 1


def number(n, case="nom", sex="m"):
    if not n:
        return {"nom": "ноль", "gen": "ноля", "dat": "нолю", "ins": "нолём", "pre": "ноле"}[case]
    if n >= 10 ** 12:
        return " ".join(SMALL[int(c)] for c in str(n))
    out = []
    for size, names, s in BIG:
        k, n = divmod(n, size)
        if k:
            if k > 1:
                out += small(k, case, s)
            stem = names[3]
            out.append(names[form(k)] if case == "nom" else (names[1] if form(k) == 0 else names[2]) if case == "gen" else
                       (stem + {"dat": "е", "ins": "ей", "pre": "е"}[case] if s == "f" else stem + {"dat": "у", "ins": "ом", "pre": "е"}[case]) if form(k) == 0 else stem + {"dat": "ам", "ins": "ами", "pre": "ах"}[case])
    return " ".join(out + (small(n, case, sex) if n else []))


def ordinal(n, end="nom"):
    """end: nom gen dat ins pre, or f, fo (первой), n."""
    last = n if n in ORDINAL else n % 100 if n % 100 in ORDINAL and n % 100 else n % 10 or n % 100 or n % 1000
    if last not in ORDINAL:
        return number(n)
    before, w = n - last, ORDINAL[last]
    ends = {"gen": "ого", "dat": "ому", "ins": "ым", "pre": "ом", "f": "ая", "fo": "ой", "n": "ое"}
    if end != "nom":
        w = {"gen": "третьего", "dat": "третьему", "ins": "третьим", "pre": "третьем", "f": "третья", "fo": "третьей", "n": "третье"}[end] if last == 3 else w[:-2] + ends[end]
    return (number(before) + " " if before else "") + w


# --- units: one, two, five of them, and the beginning of the other cases
def unit(one, two=None, five=None, sex="m"):
    stem = one[:-1] if sex == "f" else one
    return one, two or stem + ("ы" if sex == "f" else "а"), five or (stem if sex == "f" else one + "ов"), stem, sex


def hertz(w):
    return unit(w, five=w)


UNITS = {"ГГц": hertz("гигагерц"), "МГц": hertz("мегагерц"), "кГц": hertz("килогерц"), "Гц": hertz("герц"), "мГц": hertz("миллигерц"), "МВт": hertz("мегаватт"), "кВт": hertz("киловатт"), "мВт": hertz("милливатт"), "Вт": hertz("ватт"),
         "кВ": hertz("киловольт"), "мВ": hertz("милливольт"), "В": hertz("вольт"), "мА": hertz("миллиампер"), "А": hertz("ампер"), "МОм": hertz("мегаом"), "кОм": hertz("килоом"), "Ом": hertz("ом"), "дБ": hertz("децибел"),
         "км": unit("километр"), "см": unit("сантиметр"), "мм": unit("миллиметр"), "м": unit("метр"), "кг": unit("килограмм"), "г": unit("грамм"), "мс": unit("миллисекунда", sex="f"), "мин": unit("минута", sex="f"),
         "сек": unit("секунда", sex="f"), "с": unit("секунда", sex="f"), "ч": unit("час"), "ГБ": hertz("гигабайт"), "МБ": hertz("мегабайт"), "КБ": hertz("килобайт"), "%": unit("процент"), "°C": unit("градус"), "°": unit("градус"),
         "€": ("евро",) * 4 + ("m",), "$": unit("доллар")}
UNITS |= {a: UNITS[b] for a, b in (("GHz", "ГГц"), ("MHz", "МГц"), ("Mhz", "МГц"), ("mhz", "МГц"), ("Мгц", "МГц"), ("мгц", "МГц"), ("kHz", "кГц"), ("KHz", "кГц"), ("КГц", "кГц"), ("mHz", "мГц"), ("Hz", "Гц"), ("kW", "кВт"), ("W", "Вт"), ("V", "В"), ("km", "км"), ("cm", "см"), ("mm", "мм"),
                                   ("GB", "ГБ"), ("MB", "МБ"), ("KB", "КБ"), ("°С", "°C"), ("Кб", "КБ"), ("Мб", "МБ"))}
for a, w in (("м", "милли"), ("мк", "микро"), ("н", "нано"), ("п", "пико"), ("к", "кило"), ("", "")):
    UNITS |= {a + "Ф": unit(w + "фарада", five=w + "фарад", sex="f"), a + "Гн": (w + "генри",) * 4 + ("m",), a + "ВА": hertz(w + "вольт-ампер")}
UNITS |= {"мкА": hertz("микроампер"), "мОм": hertz("миллиом"), "мкВ": hertz("микровольт"), "мкс": unit("микросекунда", sex="f"), "нс": unit("наносекунда", sex="f"), "Н": unit("ньютон"), "кН": unit("килоньютон"), "Дж": unit("джоуль", "джоуля", "джоулей"), "кДж": unit("килоджоуль", "килоджоуля", "килоджоулей"), "Кл": unit("кулон"),
          "квар": hertz("киловар"), "вар": hertz("вар"), "рад": hertz("радиан"), **{a: tuple(x + rest for x in UNITS[b][:4]) + (UNITS[b][4],) for a, b, rest in (("Вт·ч", "Вт", "-час"), ("кВт·ч", "кВт", "-час"))},
          "рад/с": tuple(x + " в секунду" for x in ("радиан", "радиана", "радиан", "радиан")) + ("m",), "об/мин": tuple(x + " в минуту" for x in ("оборот", "оборота", "оборотов", "оборот")) + ("m",), "м/с": tuple(x + " в секунду" for x in ("метр", "метра", "метров", "метр")) + ("m",),
          "мм²": ("квадратный миллиметр", "квадратных миллиметра", "квадратных миллиметров", "квадратный миллиметр", "m"), "м²": ("квадратный метр", "квадратных метра", "квадратных метров", "квадратный метр", "m"), "Ом·мм²/м": ("ом-миллиметр в квадрате на метр",) * 4 + ("m",)}
UNITS["км/с"] = tuple(x + " в секунду" for x in ("километр", "километра", "километров", "километр")) + ("m",)
UNITS["Н·м"] = unit("ньютон-метр")
ALONE = r"(?=\s*(?:[.,;:)!?…]|$|(?:и|или|до)\s+\d))"  # «5 В», but «в 5 с половиной»
UNIT = "|".join(re.escape(u) + (ALONE if u in ("с", "ч", "г") else r"(?![^\W_])") for u in sorted(UNITS, key=len, reverse=True))
NUMBER = r"\d+(?:[.,]\d+)?"


def called(u, n, case, broken=False):
    """The name of a unit beside this number. broken: after a decimal."""
    one, two, five, stem, sex = UNITS[u]
    if u == "€" or broken:
        return two
    if case == "nom":
        return (one, two, five)[form(n)]
    if form(n) == 0:
        return {"gen": two, "dat": stem + ("е" if sex == "f" else "у"), "ins": stem + ("ой" if sex == "f" else "ом"), "pre": stem + "е"}[case]
    return five if case == "gen" else stem + {"dat": "ам", "ins": "ами", "pre": "ах"}[case]


def frequency(whole, part):
    """As it is said on the air: 145,500 is сто сорок пять, пятьсот; 446,00625 четыреста сорок шесть, ноль ноль шесть, двадцать пять."""
    out = [number(int(whole))]
    for p in (part[:3], part[3:]):
        if p.strip("0"):
            out.append(" ".join(["ноль"] * (len(p) - len(p.lstrip("0"))) + [number(int(p))]))
        elif p and not out[1:]:
            out.append("ноль " * len(p))
    return ", ".join(x.strip() for x in out)


def decimal(whole, part):
    if len(part) > 3:
        return number(int(whole)) + " запятая " + " ".join(SMALL[int(c)] for c in part)
    a, b, name = int(whole), int(part), ("десят", "сот", "тысячн")[len(part) - 1]
    return f"{number(a, sex='f')} {'целая' if form(a) == 0 else 'целых'} {number(b, sex='f')} {name}{'ая' if form(b) == 0 else 'ых'}"


# --- dates
WRITTEN = r"(?<![\w.,-])(?:(?P<y1>\d{4})-(?P<m1>\d\d)-(?P<d1>\d\d)|(?P<d2>\d{1,2})(?P<sep>[./])(?P<m2>\d\d)(?P=sep)(?P<y2>\d{4}|\d\d))(?![\d]|[.,/-]\d)"
DATE = re.compile(WRITTEN + r"(?:\s?(?:года|г\.?)(?![^\W_]))?")
DAY = re.compile(r"(?<![\w.,-])(?P<d>\d{1,2})\s+(?P<m>" + "|".join(MONTHS) + r")(?:\s+(?P<y>[12]\d{3})(?:\s?(?:года|г\.?))?)?(?![^\W_])", re.I)
DAY_CASE = {**dict.fromkeys("с со до от ото после около кроме для".split(), "gen"), "к": "dat", "ко": "dat", "перед": "ins", "о": "pre", "об": "pre", **dict.fromkeys("по на за про".split(), "n")}
IS_DAY = re.compile(r"(?:\b(?:сегодня|завтра|послезавтра|вчера|позавчера)(?: уже| ещё| у нас)*(?: было| будет)?(?: \w+,)?|\bэто|\bдат[аы]|\bчисло|\bнаступ\w+|[:—–-])\s*$", re.I)  # the day itself, not something on that day
HAPPENS = re.compile(r"\b\w+(?:л|ла|ло|ли|лся|лась|лось|лись|ю|юсь|у|усь|ем|емся|им|имся|ет|ется|ит|ится|ут|утся|ют|ются|ят|ятся|ат|ть|ться)\s*$", re.I)
VERSION = re.compile(r"(?<![\w.,])\d+(?:\.\d+){2,}(?![\w]|\.\d)")
OF_TWO = re.compile(r"(\bверси\w+ (?:[A-Za-z]\w* )?|\bSoulKITx (?:v ?)?|\bv ?)(\d+)\.(\d+)(?![\d,]|\.\d)", re.I)  # «версия 1.1» is no fraction


def day(m):
    """(day, month, year) of a date in figures, or None if there is no such day."""
    d, mo, y = (int(m["d1"]), int(m["m1"]), int(m["y1"])) if m["y1"] else (int(m["d2"]), int(m["m2"]), int(m["y2"]) + (2000 if len(m["y2"]) == 2 else 0))
    return (d, mo, y) if 0 < d < 32 and 0 < mo < 13 and 1000 <= y < 3000 else None


def dates(text):
    """31.12.2026: тридцать первое декабря две тысячи двадцать шестого года; «до 31.12.2026»: до тридцать первого."""
    def said(d, month, y, m, usual):
        before = text[:m.start()]
        last = (re.findall(r"([^\W\d_]+)\s*$", before) or [""])[0].casefold()
        case = DAY_CASE.get(last) or ("n" if IS_DAY.search(before) else "gen" if HAPPENS.search(before) or re.match(r"\s+[а-яё]", text[m.end():]) else usual)
        return f"{ordinal(d, case)} {month}" + (f" {ordinal(y, 'gen')} года" if y else "")

    def figures(m):
        return said(x[0], MONTHS[x[1] - 1], x[2], m, "n") + ("." if m[0].endswith("г.") and not text[m.end():].strip() else "") if (x := day(m)) else m[0]
    text = DATE.sub(figures, text)
    text = DAY.sub(lambda m: said(int(m["d"]), m["m"], int(m["y"] or 0), m, "gen") if 0 < int(m["d"]) < 32 else m[0], text)
    text = OF_TWO.sub(lambda m: m[1] + number(int(m[2])) + " точка " + number(int(m[3])), text)
    return VERSION.sub(lambda m: " точка ".join(number(int(x)) for x in m[0].split(".")), text)


def russian(text):
    text = distinct(dates(text), number)
    t = re.sub(r"(?<=\d)[ \u00a0\u202f](?=\d{3}(?!\d))", "", re.sub(r"(?<!\d)(\d{1,3})((?:[ \u00a0\u202f]\d{3})+)(?!\d)", lambda m: m[1] + re.sub(r"\D", "", m[2]), text))
    t = re.sub(r"^\s*(\d{1,2})[).]\s+(?=\S)", lambda m: number(int(m[1])).capitalize() + ". ", t)
    t = re.sub(r"\b([01]?\d|2[0-3]):([0-5]\d)(?::[0-5]\d)?\b", lambda m: number(int(m[1])) + " " + ("ноль ноль" if m[2] == "00" else ("ноль " if m[2][0] == "0" else "") + number(int(m[2]))), t)
    t = t.replace("≈", " примерно ")
    t = signs(t, LETTERS_RU, number, "дробь")
    t = re.sub(r"№\s*(?=\d)", "номер ", t)
    t = re.sub(r"(?<=\d)\s*[×xх]\s*(?=\d)", " на ", t)
    t = re.sub(r"(?<![\w.,])(\d+)\s?[–—-]\s?(\d+)(?![\w,.-]*\d)", lambda m: f"от {m[1]} до {m[2]}" if int(m[1]) < int(m[2]) else f"{m[1]} {m[2]}", t)
    t = re.sub(r"(?:(?<=\s)|^|(?<=\())[-−–](?=\d)", "минус ", t)
    t = re.sub(r"\+\s*(?=\d)", " плюс ", t)
    t = re.sub(r"(?<=\d)\s*=\s*", " равно ", t)
    t = re.sub(r"\$\s?(\d+(?:[.,]\d+)?)", r"\1 $", t)
    t = re.sub(r"(\d+)/(\d+)", r"\1 дробь \2", t)
    ends = {"й": "nom", "ый": "nom", "ой": "nom", "го": "gen", "ого": "gen", "му": "dat", "ому": "dat", "м": "pre", "ом": "pre", "я": "f", "ая": "f", "е": "n", "ое": "n"}
    t = re.sub(r"\b(\d+)-(" + "|".join(sorted(ends, key=len, reverse=True)) + r")\b", lambda m: ordinal(int(m[1]), ends[m[2]]), t)
    t = re.sub(r"\b(1\d{3}|20\d\d)\s?(годах|годом|году|года|год|г\.?)(?![^\W_])", lambda m: ordinal(int(m[1]), {"год": "nom", "года": "gen", "годом": "ins", "годах": "pre"}.get(m[2], "pre")) + " " + (m[2] if len(m[2]) > 2 else "году"), t)

    def say(m):
        before, raw, u, after = m["before"] or "", m["n"], m["unit"], m["after"] or ""
        whole, _, part = raw.replace(",", ".").partition(".")
        n, next_ = int(whole), after.strip().casefold()
        case = next((c for c, words in PREPOSITIONS.items() if before.strip().casefold() in words), "nom")
        if not u and next_:
            case = "pre" if re.search(r"[ая]х$", next_) else "ins" if re.search(r"[ая]ми$", next_) else "dat" if re.search(r"[ая]м$", next_) and case == "dat" else case
        if part:
            if u and "герц" in UNITS[u][0] and len(part) > 2:
                return f"{before}{frequency(whole, part)} {UNITS[u][2]}"
            return before + decimal(whole, part) + (" " + called(u, n, "nom", True) if u else "")
        sex = UNITS[u][4] if u else "m"
        if not u and len(next_) > 3 and next_ not in PLAIN and n % 100 not in (11, 12):  # «2 минуты» has another ending than «2 метра»
            sex = "f" if n % 10 == 2 and re.search(r"[ыи]$", next_) and case == "nom" else {"а": "f", "я": "f", "у": "a", "ю": "a", "о": "n", "е": "n"}.get(next_[-1], "m") if n % 10 == 1 else "m"
        if len(raw) > 1 and raw[0] == "0":
            return before + " ".join(SMALL[int(c)] for c in raw) + (" " + called(u, n, case) if u else "")
        return before + number(n, case, sex) + (" " + called(u, n, case) if u else "")
    word = r"(?P<before>(?<![^\W_])[^\W\d_]+\s+)?"
    t = re.sub(word + rf"(?<![\w.,])(?P<n>{NUMBER})(?:\s?(?P<unit>{UNIT}))?(?!\d)(?=(?P<after>\s+[а-яё]+)?)", say, t)
    return re.sub(rf"{NUMBER}", lambda m: " " + number(int(re.sub(r"\D.*", "", m[0]))) + " ", t)


LETTERS_RU = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "а бэ цэ дэ е эф жэ аш и йот ка эль эм эн о пэ ку эр эс тэ у вэ дубль-вэ икс игрек зет".split()))

SAID = {"CQ": "си кью"}
# as on the air: every letter by itself. Only these dots make the voice pause at each one, commas and spaces run together
APART = "... "
CALLSIGN = re.compile(r"(?:[A-Z0-9]{1,3}/)?[A-Z]{1,2}\d[A-Z]{1,4}(?:/[A-Z0-9]{1,3})?|[A-R]{2}\d\d[A-X]{2}")
FIGURES = set("ноль один два три четыре пять шесть семь восемь девять зиро уан ту три фор файв сикс севен эйт найн zero one two three four five six seven eight nine 0 1 2 3 4 5 6 7 8 9".split())
ALPHABET = FIGURES | set("""альфа браво чарли дельта эко фокстрот гольф хотел индия джульетт кило лима майк новембер оскар папа квебек ромео сьерра танго юниформ виктор виски эксрей янки зулу
анна борис центр дмитрий елена фёдор галина харитон иван йот константин леонид михаил николай ольга павел щука роман сергей татьяна ульяна жук василий знак игрек зинаида эхо сиерра сиера экс-рей
alfa alpha bravo charlie delta echo foxtrot golf hotel india juliett juliet kilo lima mike november oscar papa quebec romeo sierra tango uniform victor whiskey x-ray yankee zulu""".split())
ON_AIR = r"рапорт|сигнал|слыш|приним|\breport|\bsignal|\bcopy|\bread(?:ing)? you|\bQSO\b|\b73\b|на при[её]ме"
NOT_REPORT = r"(?!\d|[.,]\d|\s*(?:мин|сек|раз|час|лет|год|дн|%|проц|метр|градус|из\b|[кмМгГ]?Гц|[kMG]?Hz|min|sec|time|hour|year|of\b))"


def distinct(text, number):
    """What is said on the air one by one: a spelled callsign, and the report 59, which is five nine and neither fifty-nine nor «from five to nine»."""
    def run(m):
        them = re.findall(r"[^\W_]+(?:-[^\W_]+)?", m[0])
        return APART.join(number(int(w)) if w.isdigit() else w for w in them) if FIGURES & {w.casefold() for w in them} else m[0]
    one = r"(?:" + "|".join(sorted(map(re.escape, ALPHABET), key=len, reverse=True)) + r")(?![^\W_])"
    text = re.sub(rf"(?<![\w-]){one}(?:[\s,-]+{one}){{3,}}", run, text, flags=re.I)
    if re.search(ON_AIR, text, re.I) or re.search(CALLSIGN.pattern, text) or re.search(r"\b5-9\b(?!\s*[а-яёa-z]{3})", text, re.I):
        text = re.sub(r"(?<![\d.,-])([1-5])[ -]([1-9])(?:[ -]?(9))?(?!-)" + NOT_REPORT, lambda m: APART.join(number(int(c)) for c in m.groups() if c), text)
        text = re.sub(r"(?<![\d.,-])5(9)(9)?(?!-)" + NOT_REPORT, lambda m: APART.join(number(int(c)) for c in "5" + m[1] + (m[2] or "")), text)
    return text


def slow(text):
    """Whether something in it is said one by one: then the pauses are to be even and not long."""
    return bool(re.search(r"\w\.\.\. [^\W_]+(?:-\w+)?(?:\.\.\. |[.,!?]|\s|$)", text))


def signs(t, letters, number, slash):
    """Callsigns, locators, types of transistors, Q-codes: letter by letter. KT315, ES1ABC/8, QTH."""
    def spell(m):
        if letters is LETTERS_RU and m[0] in SAID:
            return SAID[m[0]]
        out = []
        for run in re.findall(r"[A-Z]|\d+|/", m[0]):
            out.append(letters[run] if run in letters else slash if run == "/" else number(int(run)) if run[0] != "0" else " ".join(number(int(c)) for c in run))
        return (APART if CALLSIGN.fullmatch(m[0]) else " ").join(out)
    t = re.sub(r"(?<![\w/])(?=[A-Z0-9/]*[A-Z])(?=[A-Z0-9/]*\d)[A-Z0-9]+(?:/[A-Z0-9]+)*(?![\w])", spell, t)
    t = re.sub(r"(?<!\w)(?:Q[A-Z]{2}|(?![A-Z]*[AEIOUY])[A-Z]{2,5})(?!\w)", spell, t) if letters is LETTERS_RU else t
    return re.sub(r"(?<=[A-Za-zА-ЯЁа-яё])(?=\d)|(?<=\d)(?=[A-Za-z]{4,})", " ", t)


# --- English
EN = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
EN_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
EN_UNITS = {"GHz": "gigahertz", "MHz": "megahertz", "Mhz": "megahertz", "kHz": "kilohertz", "KHz": "kilohertz", "mHz": "millihertz", "Hz": "hertz", "kW": "kilowatts", "mW": "milliwatts", "W": "watts", "kV": "kilovolts", "V": "volts", "mA": "milliamps", "A": "amps", "km": "kilometres", "cm": "centimetres",
            "mm": "millimetres", "m": "metres", "kg": "kilograms", "%": "percent", "°C": "degrees", "°": "degrees", "GB": "gigabytes", "MB": "megabytes", "KB": "kilobytes", "dB": "decibels",
            "mV": "millivolts", "µV": "microvolts", "µA": "microamps", "Ω": "ohms", "kΩ": "kiloohms", "MΩ": "megaohms", "mΩ": "milliohms", "F": "farads", "mF": "millifarads", "µF": "microfarads", "nF": "nanofarads", "pF": "picofarads", "H": "henrys", "mH": "millihenrys", "µH": "microhenrys",
            "s": "seconds", "ms": "milliseconds", "µs": "microseconds", "ns": "nanoseconds", "N": "newtons", "N·m": "newton metres", "J": "joules", "kJ": "kilojoules", "VA": "volt-amps", "kVA": "kilovolt-amps", "Wh": "watt hours", "kWh": "kilowatt hours", "rad": "radians", "rad/s": "radians per second", "rpm": "turns per minute",
            "m/s": "metres per second", "mm²": "square millimetres", "m²": "square metres", "Ω·mm²/m": "ohm square millimetres per metre"}


def count(n):
    if n < 20:
        return EN[n]
    if n < 100:
        return EN_TENS[n // 10] + ("-" + EN[n % 10] if n % 10 else "")
    for size, name in ((10 ** 9, "billion"), (10 ** 6, "million"), (1000, "thousand"), (100, "hundred")):
        if n >= size:
            return (count(n // size) if n < 10 ** 12 else " ".join(EN[int(c)] for c in str(n // size))) + f" {name}" + (" " + count(n % size) if n % size else "")


EN_MONTHS = "January February March April May June July August September October November December".split()
EN_DAY = re.compile(r"(?<![\w.,-])(?P<d>\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?(?P<m>" + "|".join(EN_MONTHS) + r")\b(?:,?\s+(?P<y>[12]\d{3})\b)?")
EN_MONTH = re.compile(r"\b(?P<m>" + "|".join(EN_MONTHS) + r")\s+(?P<d>\d{1,2})(?:st|nd|rd|th)?\b(?!:)(?:,?\s+(?P<y>[12]\d{3})\b)?")


def nth(n):
    """31: thirty-first."""
    head, dash, last = count(n).rpartition("-")
    odd = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth", "nine": "ninth", "twelve": "twelfth"}
    return head + dash + odd.get(last, last[:-1] + "ieth" if last.endswith("y") else last + "th")


def year(y):
    a, b = divmod(y, 100)
    return count(y) if y % 1000 < 10 else count(a) + " " + ("hundred" if not b else ("oh " if b < 10 else "") + count(b))


def english_dates(text):
    """31.12.2026: December thirty-first, twenty twenty-six."""
    said = lambda d, month, y, of=False: (f"{nth(d)} of {month}" if of else f"{month} {nth(d)}") + (f", {year(y)}" if y else "")
    text = re.sub(WRITTEN, lambda m: said(x[0], EN_MONTHS[x[1] - 1], x[2]) if (x := day(m)) else m[0], text)
    text = EN_DAY.sub(lambda m: ("" if re.search(r"\bthe\s*$", text[:m.start()], re.I) else "the ") + said(int(m["d"]), m["m"], int(m["y"] or 0), True) if 0 < int(m["d"]) < 32 else m[0], text)
    text = EN_MONTH.sub(lambda m: said(int(m["d"]), m["m"], int(m["y"] or 0)) if 0 < int(m["d"]) < 32 else m[0], text)
    return VERSION.sub(lambda m: " point ".join(count(int(x)) for x in m[0].split(".")), text)


def english(text):
    t = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", distinct(english_dates(text), count))
    t = re.sub(r"(?<!\d)(\d{1,3})((?:[ \u00a0\u202f]\d{3})+)(?!\d)", lambda m: m[1] + re.sub(r"\D", "", m[2]), t)
    t = re.sub(r"^\s*(\d{1,2})[).]\s+(?=\S)", lambda m: count(int(m[1])).capitalize() + ". ", t)
    t = re.sub(r"\b([01]?\d|2[0-3]):([0-5]\d)\b", lambda m: count(int(m[1])) + " " + ("o'clock" if m[2] == "00" else ("oh " if m[2][0] == "0" else "") + count(int(m[2]))), t)
    t = signs(t, {c: c for c in LETTERS_RU}, count, "slash")
    t = re.sub(r"№\s*(?=\d)|#(?=\d)", "number ", t)
    t = re.sub(r"(?:(?<=\s)|^)[-−–](?=\d)", "minus ", t)
    t = re.sub(r"(?<=\d)\s?[–-]\s?(?=\d)", " to ", t)
    t = re.sub(r"\$\s?(\d+)", r"\1 dollars", re.sub(r"\+\s*(?=\d)", " plus ", t))
    one = lambda m: (count(int(m[1])) + (" point " + " ".join(EN[int(c)] for c in (m[2].rstrip("0") or "0")) if m[2] else "")
                     + (" " + (EN_UNITS[m[3]].rstrip("s") if m[1] == "1" and not m[2] and m[3] and "hertz" not in EN_UNITS[m[3]] and m[3] != "°" else EN_UNITS[m[3]]) if m[3] else ""))
    t = re.sub(r"\b(1[1-9]|20)(\d\d)\b(?!\s?(?:" + "|".join(map(re.escape, EN_UNITS)) + r")\b)(?=\s*(?:$|[.,;:!?)]))", lambda m: m[0] if m[2] == "00" or m[0][:3] == "200" else count(int(m[1])) + " " + ("oh " if m[2][0] == "0" else "") + count(int(m[2])), t)
    return re.sub(r"(?<![\w.])(\d+)(?:\.(\d+))?(?:\s?(" + "|".join(re.escape(u) for u in sorted(EN_UNITS, key=len, reverse=True)) + r")(?![A-Za-z]))?", one, t)


# --- formulas, for the voice stumbles over e^(−k·t)
GREEK = {"α": "альфа", "β": "бета", "γ": "гамма", "δ": "дельта", "Δ": "дельта", "ε": "эпсилон", "η": "эта", "θ": "тэта", "λ": "лямбда", "μ": "мю", "ν": "ню", "ξ": "кси", "π": "пи", "ρ": "ро", "σ": "сигма", "Σ": "сигма", "τ": "тау", "φ": "фи", "Φ": "фи", "χ": "хи", "ψ": "пси", "Ψ": "пси", "ω": "омега", "Ω": "омега"}
GREEK_EN = dict(zip(GREEK, "alpha beta gamma delta delta epsilon eta theta lambda mu nu xi pi rho sigma sigma tau phi phi chi psi psi omega omega".split()))
SIGNS_RU = {"=": "равно", "+": "плюс", "-": "минус", "*": "на", "/": "делить на", "^": "в степени", "2": "в квадрате", "3": "в кубе", "of": "от", "≈": "примерно", "≤": "не больше", "≥": "не меньше", "≠": "не равно", "±": "плюс-минус", "√": "корень из", "∞": "бесконечность",
            "cos": "косинус", "sin": "синус", "tg": "тангенс", "tan": "тангенс", "ln": "натуральный логарифм", "lg": "логарифм", "log": "логарифм", "exp": "экспонента", "sqrt": "корень из"}
SIGNS_EN = {"=": "equals", "+": "plus", "-": "minus", "*": "times", "/": "over", "^": "to the power of", "2": "squared", "3": "cubed", "of": "of", "≈": "about", "≤": "at most", "≥": "at least", "≠": "is not equal to", "±": "plus or minus", "√": "the square root of", "∞": "infinity",
            "cos": "cosine", "sin": "sine", "tg": "tangent", "tan": "tangent", "ln": "natural logarithm of", "lg": "logarithm of", "log": "logarithm of", "exp": "exponential of", "sqrt": "the square root of"}
UNDER = {"л": "линейное", "ф": "фазное"}  # U_л, as in his trade
HIGH, LOW = dict(zip("⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ⁿˣᵗ", "0123456789+-nxt")), dict(zip("₀₁₂₃₄₅₆₇₈₉", "0123456789"))
V = "A-Za-z" + "".join(GREEK)  # letters that stand for something
TOGETHER = r"(?<![A-Za-z])(?:kt|mc|mv|hf|ab|ac|RC|LC|UI|IR)(?![A-Za-z])"  # two such letters, and no word
FORMULA = re.compile(rf"\^|(?<![^\W_])[{V}]_\w|(?<![^\W\d_])[{V}]\([{V}]\)|(?<![^\W\d_])[{V}]\s*[=≈·×*/]|[=≈·×*/]\s*[{V}](?![^\W\d_])|(?<![^\W\d_])[{V}][{''.join(HIGH)}]")


def formulas(text, before="Russian"):
    """A formula in words: «тэ от тэ равно двадцать плюс шестьдесят на е в степени минус тэ делить на сорок». Other sentences only lose the signs that nobody can say."""
    ru = bool(re.search("[а-яё]", text, re.I)) or before != "English" and not any(w not in SIGNS_RU for w in re.findall(r"[A-Za-z]{2,}", re.sub(TOGETHER, "", text)))
    say, greek = (SIGNS_RU, GREEK) if ru else (SIGNS_EN, GREEK_EN)
    t = text
    if FORMULA.search(t):
        t = re.sub(rf"(?<=[{V})])[{''.join(HIGH)}]+", lambda m: "^(" + "".join(HIGH[c] for c in m[0]) + ")", t)
        t = re.sub(rf"(?<=[{V}])[{''.join(LOW)}]+", lambda m: "_" + "".join(LOW[c] for c in m[0]), t)
        t = re.sub(TOGETHER, lambda m: " ".join(m[0]), t)
        t = re.sub(rf"(?<![^\W\d_])(cos|sin|tg|tan|ln|lg|log|exp|sqrt)(?![^\W\d_])", lambda m: f" {say[m[0]]} ", t)
        t = re.sub(rf"(?<![^\W\d_])([{V}])\(([{V}])\)", rf"\1 {say['of']} \2", t)
        t = re.sub(rf"([{V}])_\{{?(\w+)\}}?", lambda m: f"{m[1]} {number(int(m[2])) if ru and m[2].isdigit() else UNDER.get(m[2], m[2]) if ru else m[2]}", t)
        t = re.sub(r"\^\s*[({]?\s*([23])\s*[)}]?(?![\w.,]*[\w(])", lambda m: f" {say[m[1]]} ", t)
        t = t.replace("^", f" {say['^']} ")
        t = re.sub(rf"(?<=[\w)°%])\s+[-–]\s+(?=[\d({V}])|(?:(?<=[\s(={{])|^)[-–](?=\s?[\d({V}])", f" {say['-']} ", t)
        t = re.sub(rf"(?<=[\d{V})])\s*/\s*(?=[\d{V}(])|(?<=\))\s*/|/\s*(?=\()", f" {say['/']} ", t)
        t = re.sub(r"\s*[·×*]\s*", f" {say['*']} ", t)
        t = re.sub(r"[()\[\]{}]", " ", t).replace("=", f" {say['=']} ").replace("+", f" {say['+']} ")
        if ru:
            unit = lambda m: re.search(r"\d\s?$", m.string[:m.start()]) and m[0] in UNITS
            t = re.sub(r"(?<![^\W\d_])[A-Za-z](?![^\W_])", lambda m: m[0] if unit(m) else f" {LETTERS_RU[m[0].upper()]} ", t)
    t = t.replace("−", f" {say['-']} ")
    t = re.sub(r"[≈≤≥≠±√∞]", lambda m: f" {say[m[0]]} ", t)
    t = re.sub(rf"(?<![^\W\d_])(?<!\d)(?<!\d )[{''.join(GREEK)}](?![^\W\d_])|Δ(?=\w)", lambda m: f" {greek[m[0]]} ", t)
    return t if t == text else re.sub(r" +([.,;:!?])", r"\1", re.sub(r" {2,}", " ", t))


# --- Estonian
ET = "null üks kaks kolm neli viis kuus seitse kaheksa üheksa".split()
SOUNDS = {"a": "а", "b": "б", "c": "к", "d": "д", "e": "э", "f": "ф", "g": "г", "h": "х", "i": "и", "j": "й", "k": "к", "l": "л", "m": "м", "n": "н", "o": "о", "p": "п", "q": "к", "r": "р", "s": "с", "š": "ш", "z": "з", "ž": "ж", "t": "т", "u": "у", "v": "в", "w": "в", "õ": "ы", "ä": "э", "ö": "ё", "ü": "ю", "x": "кс", "y": "ю"}

CONSONANTS = set("bcdfghjklmnpqrsšzžtvwx")


def arv(n):
    """A number in Estonian."""
    if n < 10:
        return ET[n]
    if n < 20:
        return "kümme" if n == 10 else ET[n - 10] + "teist"
    if n < 100:
        return ET[n // 10] + "kümmend" + (" " + ET[n % 10] if n % 10 else "")
    for size, one, many in ((10 ** 6, "miljon", " miljonit"), (1000, "tuhat", " tuhat"), (100, "sada", "sada")):
        if n >= size:
            k = n // size
            return (one if k == 1 else arv(k) + many) + (" " + arv(n % size) if n % size else "")


def estonian(text):
    """In Russian letters: õhtu is ыхту, mõõdetakse is мыыдэтаксэ, läheb is ляхэб, voltides is вольтидэс, ühendada is ухэндада, kuuleb is куулеб."""
    t = re.sub(r"(?<!\d)(\d{1,3})((?:[ \u00a0\u202f]\d{3})+)(?!\d)", lambda m: m[1] + re.sub(r"\D", "", m[2]), text)
    t = re.sub(r"^\s*(\d{1,2})[).]\s+(?=\S)", lambda m: arv(int(m[1])) + ". ", t)
    t = re.sub(r"(\d+)[.,](\d+)", lambda m: arv(int(m[1])) + " koma " + " ".join(ET[int(c)] for c in m[2]), t)
    t = re.sub(r"\d+", lambda m: arv(int(m[0])) if len(m[0]) < 10 else " ".join(ET[int(c)] for c in m[0]), t)
    for a, b in (("MHz", "megahertsi"), ("kHz", "kilohertsi"), ("Hz", "hertsi"), ("%", " protsenti")):
        t = t.replace(a, b)

    def word(m):
        w, out = m[0].lower(), ""
        for a, b in (("ja", "я"), ("jä", "я"), ("ju", "ю"), ("jü", "ю"), ("jo", "ё"), ("jö", "ё"), ("jõ", "йы"), ("je", "е")):
            w = w.replace(a, b)
        for i, c in enumerate(w):
            before = w[i - 1] if i else ""
            if c == "ä" and before in CONSONANTS:
                out += "я"
            elif c in "öü" and before not in CONSONANTS:  # ё and ю without a consonant before them are йо and йу: ööd would be йод
                out += "" if out[-1:] == SOUNDS[c] else {"ö": "э", "ü": "у"}[c]
            elif c == "e" and before == "l":
                out += "е"
            elif c == "l" and w[i + 1:i + 2] in CONSONANTS - {"l"}:
                out += "ль"
            else:
                out += SOUNDS.get(c, c)
        out = re.sub(r"(?<=[аэоуыёю])и(?![аэоуыи])", "й", out.replace("ёё", "ё").replace("юю", "ю"))
        return out.capitalize() if m[0][0].isupper() else out
    return re.sub(r"[A-Za-zÕÄÖÜõäöüŠšŽž]+", word, t)


@functools.lru_cache(2)
def known(lang):
    """The words of the exam in one language; without the questions, a list made from them."""
    for file in (QUESTIONS / f"d_{lang}.txt", pathlib.Path(__file__).with_name(f"words_{lang}.txt")):
        try:
            if words := re.findall(r"[^\W\d_]{2,}", re.sub(r"(?m)^#.*", "", file.read_text().casefold())):  # a list without questions has only notes
                return frozenset(words)
        except OSError:
            pass
    return frozenset()


COMMON = set("ja ei on see mis kas tere aitäh palun head õhtu hommikust päev päeva öö jah nägemist kuidas läheb mina sina meie teie eesti tallinn raadio tänan üks kaks kolm neli viis".split())

ENGLISH = set("the and you your yes hello hi hey thanks thank my it is are was what how who why with this that of to for good oh".split())  # no Estonian phrase has them


def is_estonian(word):
    w = word.casefold()
    return bool(re.search("[õäöü]", w)) or w in COMMON or w in known("et") and w not in known("en")


@functools.lru_cache(2)
def shapes(lang):
    """Which letters follow which in one language: learned from the words of the exam."""
    three, two = collections.Counter(), collections.Counter()
    for w in known(lang):
        w = f"^{w}$"
        three.update(w[i:i + 3] for i in range(len(w) - 2))
        two.update(w[i:i + 2] for i in range(len(w) - 2))
    return three, two


def looks(word):
    """Above 0: rather Estonian by its letters than English. For words that no list knows: sooviksin, tellida, ajale."""
    w, out = f"^{word.casefold()}$", 0
    for i in range(len(w) - 2):
        for lang, sign in (("et", 1), ("en", -1)):
            three, two = shapes(lang)
            out += sign * math.log((three[w[i:i + 3]] + .3) / (two[w[i:i + 2]] + 9))
    return out


def speaks_estonian(phrase):
    """A whole phrase in Latin letters: its words are judged together."""
    them = re.findall(r"[A-Za-zÕÄÖÜõäöüŠšŽž]{2,}", phrase)
    if len(them) == 1:
        w = them[0]
        return bool(re.search("[õäöü]", w, re.I)) or not w[0].isupper() and w.casefold() not in known("en") and (is_estonian(w) and len(w) > 4 or looks(w) > 3) or w.casefold() in COMMON - known("en") and len(w) > 3
    if re.search(r"[a-z]?['’](?:m|s|re|ll|ve|d|t)\b", phrase, re.I) or ENGLISH & {w.casefold() for w in them}:
        return False
    return sum(looks(w) + 2 * is_estonian(w) for w in them) > 3


def words(text, before="Russian"):
    """before: the language of the sentence before, for one that has no letters."""
    latin = re.findall(r"[A-Za-zÕÄÖÜõäöüŠšŽž]{2,}", text)
    if re.search("[а-яё]", text, re.I):
        text = re.sub(r"(?<![^\W_])[A-Za-zÕÄÖÜõäöüŠšŽž]{2,}(?:[ ,.!?]+[A-Za-zÕÄÖÜõäöüŠšŽž]+)*(?![^\W_])", lambda m: estonian(m[0]) if speaks_estonian(m[0]) else m[0], text)
        return russian(text), "Russian"
    if latin and not re.search(r"\b(?:" + "|".join(EN_MONTHS) + r")\b", text) and (speaks_estonian(text) or sum(map(is_estonian, latin)) * 2 >= len(latin)) and not (len(latin) == 1 and latin[0].isupper()):
        return estonian(text), "Russian"
    if latin or before == "English":
        return english(text), "English"
    return russian(text), "Russian"
