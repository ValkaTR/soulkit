"""Reads the numbers and units in what people say or type, in Russian and in English: «650 мА», "minus three", «корень из двух», "x = 2 or x = -3", «ноль целых шесть десятых ампера».

reckon() is a small calculator for the tasks of teacher.py and the answers of strangers: numbers and a few functions, nothing else exists in it."""
import ast, math, re


class Wrong(Exception):
    pass


# --- units: canonical name: (what it measures, how much of the basic one, as written in Russian, in English)

UNITS = {"V": ("voltage", 1, "В", "V"), "A": ("current", 1, "А", "A"), "Ohm": ("resistance", 1, "Ом", "Ω"), "W": ("power", 1, "Вт", "W"), "VA": ("apparent", 1, "ВА", "VA"), "var": ("reactive", 1, "вар", "var"), "F": ("capacity", 1, "Ф", "F"),
         "H": ("inductance", 1, "Гн", "H"), "Hz": ("frequency", 1, "Гц", "Hz"), "s": ("time", 1, "с", "s"), "J": ("energy", 1, "Дж", "J"), "C": ("charge", 1, "Кл", "C"), "m": ("length", 1, "м", "m"), "N": ("force", 1, "Н", "N"),
         "g": ("mass", 1e-3, "г", "g"), "min": ("time", 60, "мин", "min"), "h": ("time", 3600, "ч", "h"), "Wh": ("energy", 3600, "Вт·ч", "Wh"), "mm2": ("area", 1e-6, "мм²", "mm²"), "m2": ("area", 1, "м²", "m²"), "dB": ("level", 1, "дБ", "dB"),
         "deg": ("angle", math.pi / 180, "°", "°"), "rad": ("angle", 1, "рад", "rad"), "rad/s": ("turning", 1, "рад/с", "rad/s"), "rpm": ("turning", math.pi / 30, "об/мин", "rpm"), "%": ("part", .01, "%", "%"), "Nm": ("moment", 1, "Н·м", "N·m"),
         "m/s": ("speed", 1, "м/с", "m/s"), "rho": ("resistivity", 1, "Ом·мм²/м", "Ω·mm²/m")}
PREFIXES = {"p": (1e-12, "п", "p"), "n": (1e-9, "н", "n"), "u": (1e-6, "мк", "µ"), "m": (1e-3, "м", "m"), "k": (1e3, "к", "k"), "M": (1e6, "М", "M"), "G": (1e9, "Г", "G")}
SCALED = "V A Ohm W VA var F H Hz s J C m N g Wh".split()
UNITS |= {"cm": ("length", .01, "см", "cm")}
UNITS |= {p + u: (UNITS[u][0], UNITS[u][1] * f, r + UNITS[u][2], e + UNITS[u][3]) for u in SCALED for p, (f, r, e) in PREFIXES.items() if p + u not in UNITS}

WRITTEN = {}  # as people type it -> canonical name
for u, (_, _, r, e) in UNITS.items():
    WRITTEN.setdefault(r, u), WRITTEN.setdefault(e, u)
WRITTEN |= {"Ohm": "Ohm", "ohm": "Ohm", "kOhm": "kOhm", "kohm": "kOhm", "MOhm": "MOhm", "mOhm": "mOhm", "uF": "uF", "uH": "uH", "uA": "uA", "uV": "uV", "us": "us", "μF": "uF", "μH": "uH", "μA": "uA", "μV": "uV", "μs": "us", "сек": "s", "sec": "s", "мсек": "ms", "msec": "ms", "квт": "kW", "кв": "kV", "гц": "Hz", "ом": "Ohm", "ком": "kOhm",
            "Мом": "MOhm", "мом": "mOhm", "вт": "W", "мвт": "mW", "ма": "mA", "мв": "mV", "мкф": "uF", "мкФ": "uF", "мкгн": "uH", "мгн": "mH", "гн": "H", "дб": "dB", "DB": "dB", "db": "dB", "ква": "kVA", "ва": "VA", "квар": "kvar", "кВАр": "kvar", "ВАр": "var", "кВАР": "kvar", "ВАР": "var", "VAr": "var", "kVAr": "kvar", "град": "deg", "deg": "deg", "degrees": "deg", "degree": "deg",
            "мм2": "mm2", "mm2": "mm2", "мм^2": "mm2", "mm^2": "mm2", "м2": "m2", "м^2": "m2", "проц": "%", "rad": "rad", "rpm": "rpm", "RPM": "rpm", "об": "rpm", "Нм": "Nm", "Nm": "Nm", "мс": "ms", "Ω": "Ohm", "Ом*мм2/м": "rho", "Ом·мм2/м": "rho", "Ом*мм²/м": "rho"}
STEMS = (("вольт-?ампер", "VA"), ("вар(?:а|ов)?\\b", "var"), ("вольт", "V"), ("ампер", "A"), ("ом(?:а|ов|ам|ах)?\\b", "Ohm"), ("ватт?-?\\s?час", "Wh"), ("ватт?", "W"), ("фарад", "F"), ("генри", "H"), ("герц", "Hz"), ("секунд", "s"), ("джоул", "J"), ("кулон", "C"), ("метр", "m"), ("ньютон", "N"), ("грамм", "g"),
         ("volt-?\\s?amp", "VA"), ("vars?\\b", "var"), ("volts?\\b", "V"), ("amp", "A"), ("ohms?\\b", "Ohm"), ("watt-?\\s?hour", "Wh"), ("watts?\\b", "W"), ("farad", "F"), ("henr", "H"), ("hertz", "Hz"), ("seconds?\\b", "s"), ("joule", "J"), ("coulomb", "C"), ("met(?:er|re)s?\\b", "m"), ("newtons?\\b", "N"), ("grams?\\b", "g"))
LONG = (("пико|pico", "p"), ("нано|nano", "n"), ("микро|micro", "u"), ("милли|мили|milli", "m"), ("кило|kilo", "k"), ("мега|mega", "M"), ("гига|giga", "G"), ("", ""))
SAID = [(re.compile(rf"(?:{a}){s}\w*", re.I), p + u) for a, p in LONG for s, u in STEMS]
SAID = [(re.compile(r"(?:ом|ohms?|Ω)\w*\s*(?:[*·x]|на)?\s*(?:мм|mm)\s*\^?[2²]\s*(?:/|на)\s*(?:м|m)\b", re.I), "rho"), (re.compile(r"квадратн\w+ миллиметр\w*|миллиметр\w* квадратн\w+|square millimet\w+", re.I), "mm2"), (re.compile(r"сантиметр\w*|centimet\w+", re.I), "cm"), (re.compile(r"градус\w*|degrees?\b", re.I), "deg"), (re.compile(r"радиан\w*\s*(?:в|/)\s*с(?:ек\w*)?\b|radians? (?:per|a) second", re.I), "rad/s"), (re.compile(r"радиан\w*|radians?\b", re.I), "rad"),
        (re.compile(r"оборот\w* в минуту|revolutions per minute|turns (?:per|a) minute", re.I), "rpm"), (re.compile(r"децибел\w*|decibels?\b", re.I), "dB"), (re.compile(r"процент\w*|percent\b", re.I), "%"), (re.compile(r"минут\w*|minutes?\b", re.I), "min"), (re.compile(r"час(?:а|ов)?\b|hours?\b", re.I), "h"), *SAID]
SHORT = re.compile("|".join(re.escape(x) + (r"(?![^\W\d_])" if x[-1].isalpha() else "") for x in sorted(WRITTEN, key=len, reverse=True)))
WORDS = set("в а с ч м г н".split())  # as small letters these are words, too: a unit only at the end of a phrase


def unit(text):
    """The unit text begins with: (canonical, how long it is), or (None, 0)."""
    blank = len(text) - len(text.lstrip())
    rest = text[blank:]
    for pattern, u in SAID:
        if m := pattern.match(rest):
            return u, blank + m.end()
    if m := SHORT.match(rest):
        return WRITTEN[m[0]], blank + m.end()
    m = re.match(r"([авсчмгн])(?=\s*(?:[.,;!?)]|$|(?:и|или)\s))", rest)
    return ({"а": "A", "в": "V", "с": "s", "ч": "h", "м": "m", "г": "g", "н": "N"}[m[1]], blank + 1) if m else (None, 0)


# --- numbers in words

RU = dict(zip("ноль один два три четыре пять шесть семь восемь девять десять одиннадцать двенадцать тринадцать четырнадцать пятнадцать шестнадцать семнадцать восемнадцать девятнадцать".split(), range(20)))
RU |= {"нуль": 0, "ноля": 0, "нуля": 0, "нулю": 0, "одна": 1, "одно": 1, "одну": 1, "одного": 1, "одной": 1, "две": 2, "двух": 2, "двум": 2, "трёх": 3, "трех": 3, "трём": 3, "трем": 3, "четырёх": 4, "четырех": 4, "пяти": 5, "шести": 6, "семи": 7, "восьми": 8, "девяти": 9, "десяти": 10}
RU |= dict(zip("двадцать тридцать сорок пятьдесят шестьдесят семьдесят восемьдесят девяносто".split(), range(20, 100, 10))) | dict(zip("сто двести триста четыреста пятьсот шестьсот семьсот восемьсот девятьсот".split(), range(100, 1000, 100)))
EN = dict(zip("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(), range(20))) | dict(zip("twenty thirty forty fifty sixty seventy eighty ninety".split(), range(20, 100, 10)))
NUMBER = RU | EN
BIG = {"тысяча": 1000, "тысячи": 1000, "тысяч": 1000, "тысячу": 1000, "миллион": 10**6, "миллиона": 10**6, "миллионов": 10**6, "thousand": 1000, "million": 10**6}
PARTS = {**dict.fromkeys("десятая десятых десятые".split(), 1), **dict.fromkeys("сотая сотых сотые".split(), 2), **dict.fromkeys("тысячная тысячных тысячные".split(), 3)}
FRACTIONS = {"вторая": 2, "вторых": 2, "треть": 3, "третья": 3, "третьих": 3, "трети": 3, "четверть": 4, "четверти": 4, "четвёртая": 4, "четвертая": 4, "четвёртых": 4, "четвертых": 4, "пятая": 5, "пятых": 5, "шестая": 6, "шестых": 6, "half": 2, "halves": 2, "third": 3, "thirds": 3, "quarter": 4, "quarters": 4, "fifth": 5, "fifths": 5, "sixth": 6, "sixths": 6}
POINT = set("целых целая целые запятая точка point".split())


def whole(words, i):
    """A whole number from the words at i on: (value, where it ends); (None, i) if there is none."""
    total = part = None
    last = 10**9
    j = i
    while j < len(words):
        w = words[j]
        if w in NUMBER:
            n = NUMBER[w]
            size = 1 if n < 10 else 10 if n < 20 else 10 if n < 100 else 100
            if n < 20 and last <= 10 and not (last == 10 and n in range(1, 10) and words[j - 1] in NUMBER and NUMBER[words[j - 1]] >= 20) or size >= last and n >= 20:
                break
            part, last = (part or 0) + n, 1 if n < 20 else size
        elif w == "hundred" and part and part < 10:
            part, last = part * 100, 100
        elif w in BIG and (part or part is None and w[0] in "тм"):
            total, part, last = (total or 0) + (part or 1) * BIG[w], None, 10**9
        elif w == "and" and j > i and words[j - 1] == "hundred" and j + 1 < len(words) and words[j + 1] in NUMBER:
            pass
        else:
            break
        j += 1
    return (None, i) if total is None and part is None else ((total or 0) + (part or 0), j)


def digits(text):
    """The same text with its numbers in figures."""
    out, at = "", 0
    found = list(re.finditer(r"[^\W\d_]+", text))
    words, i = [m[0].casefold() for m in found], 0
    while i < len(words):
        w, value, j = words[i], None, i
        if w in ("полтора", "полторы"):
            value, j = "1.5", i + 1
        elif w in ("половина", "половину", "половине", "half"):
            value, j = "0.5", i + 1
        elif w in ("треть", "четверть") or w in ("third", "quarter") and i and words[i - 1] == "a":
            value, j = f"(1/{FRACTIONS[w]})", i + 1
        else:
            n, j = whole(words, i)
            if n is not None:
                value = str(n)
                if j < len(words) and words[j] in POINT:
                    k = j + 1 + (words[j + 1:j + 2] == ["и"])
                    if words[j] == "point":
                        tail = ""
                        while k < len(words) and EN.get(words[k], 10) < 10:
                            tail, k = tail + str(EN[words[k]]), k + 1
                        if tail:
                            value, j = f"{n}.{tail}", k
                    else:
                        zeros = 0
                        while k < len(words) and words[k] in ("ноль", "нуль") and k + 1 < len(words) and words[k + 1] in RU:
                            zeros, k = zeros + 1, k + 1
                        m, e = whole(words, k)
                        if m is not None:
                            deep = PARTS.get(words[e] if e < len(words) else "")
                            value, j = f"{n}." + "0" * zeros + (str(m).rjust(deep, "0") if deep else str(m)), e + bool(deep)
                        elif words[j].startswith("цел"):
                            j += 1
                elif j < len(words) and words[j] in PARTS:
                    value, j = f"0.{str(n).rjust(PARTS[words[j]], '0')}", j + 1
                elif j + 1 < len(words) and words[j:j + 2] == ["с", "половиной"] or words[j:j + 3] == ["and", "a", "half"]:
                    value, j = f"{n}.5", j + (2 if words[j] == "с" else 3)
                elif j < len(words) and words[j] in FRACTIONS and n:
                    value, j = f"({n}/{FRACTIONS[words[j]]})", j + 1
        if value is None:
            i += 1
            continue
        out, at = out + text[at:found[i].start()] + value, found[j - 1].end()
        i = j
    return out + text[at:]


SUPER = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺", "0123456789-+")
TURNED = [(re.compile(a, re.I), b) for a, b in ((r"\bкорень\s+(?:квадратный\s+)?из\b|\bквадратный корень из\b|\b(?:the )?square root of\b|\broot of\b|\bsqrt\b", "√"), (r"(?<![^\W\d])(?:пи|pi)(?!\w)", "π"), (r"\b(?:минус|minus|negative)\b\s*", "-"), (r"\b(?:плюс|plus)\b", "+"), (r"\b(?:умножить на|помножить на|умноженное на|times|multiplied by)\b", "*"),
          (r"\b(?:разделить на|делить на|делённое на|деленное на|divided by|over)\b", "/"), (r"\bв квадрате\b|\bsquared\b", "^2"), (r"\bв кубе\b|\bcubed\b", "^3"), (r"\bв степени\b|\bto the power(?: of)?\b", "^"))]
VARIABLE = re.compile(r"\b(?:[xyхуXYХУ][ _]?[12₁₂]|(?:[xyхуXYХУ]|икс|игрек)\s+(?:один|два|перв\w+|втор\w+|one|two)(?=\s*(?:=|равн|is\b)))\s*(=|рав[не]\w*|is\b)?\s*", re.I)


def tidy(text):
    text = VARIABLE.sub(lambda m: "x = " if m[0][0].casefold() in "xхи" else "y = ", (text or "").replace("−", "-").replace("–", "-").replace("—", ", "))
    text = re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺]+", lambda m: "^" + m[0].translate(SUPER), re.sub(r"(м|m)²", r"\g<1>2", text))
    for a, b in TURNED[:4]:
        text = a.sub(b, text)
    text = digits(text)
    for a, b in TURNED[4:]:
        text = a.sub(b, text)
    text = re.sub(r"(?<![\d.,])(\d{1,3}(?:[  ]\d{3})+)(?![\d])", lambda m: re.sub(r"\s", "", m[1]), text)
    text = re.sub(r"(?<=\d),(?=\d)", ".", text)
    return re.sub(r"([-+]?[\d.]+)\s*±\s*([\d.√]+)", r"\1+\2 , \1-\2", text)


# --- calculating

def degrees(f):
    return lambda x: f(math.radians(x))


FUNCTIONS = {"sqrt": math.sqrt, "abs": abs, "ln": math.log, "lg": math.log10, "log10": math.log10, "log": lambda x, b: math.log(x, b), "exp": math.exp, "sin": math.sin, "cos": math.cos, "tan": math.tan, "asin": math.asin, "acos": math.acos, "atan": math.atan, "atan2": math.atan2,
             "sind": degrees(math.sin), "cosd": degrees(math.cos), "tand": degrees(math.tan), "asind": lambda x: math.degrees(math.asin(x)), "acosd": lambda x: math.degrees(math.acos(x)), "atand": lambda x: math.degrees(math.atan(x)), "round": lambda x, n=0: round(x, int(n)), "floor": math.floor, "min": min, "max": max}
TWO = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b, ast.Div: lambda a, b: a / b, ast.Mod: lambda a, b: a % b, ast.Pow: lambda a, b: math.pow(a, b)}
TESTS = {ast.Eq: lambda a, b: abs(a - b) <= 1e-9 * max(1, abs(a), abs(b)), ast.NotEq: lambda a, b: abs(a - b) > 1e-9 * max(1, abs(a), abs(b)), ast.Lt: lambda a, b: a < b, ast.LtE: lambda a, b: a <= b, ast.Gt: lambda a, b: a > b, ast.GtE: lambda a, b: a >= b}


def reckon(text, **known):
    """The value of an expression, a float. Raises Wrong."""
    text = re.sub(r"√\s*(\d+(?:\.\d+)?|π)", r"sqrt(\1)", text.replace("×", "*").replace("·", "*").replace("−", "-")).replace("√", "sqrt").replace("π", "pi").replace("^", "**")
    text = re.sub(r"(?<![\w.])(\d+(?:\.\d+)?|pi)\s*(?=\(|(?![eE][+-]?\d|and\b|or\b)[A-Za-z])", r"\1*", text.strip()).replace(")(", ")*(")

    def go(n):
        match n:
            case ast.Constant(value=bool()):
                pass
            case ast.Constant(value=int() | float()):
                return float(n.value)
            case ast.Name(id=x):
                if x in known:
                    return float(known[x])
                if x in ("pi", "e"):
                    return getattr(math, x)
            case ast.UnaryOp(op=ast.USub(), operand=x):
                return -go(x)
            case ast.UnaryOp(op=ast.UAdd(), operand=x):
                return go(x)
            case ast.BinOp(op=op, left=a, right=b) if type(op) in TWO:
                return TWO[type(op)](go(a), go(b))
            case ast.Compare(ops=ops, left=a, comparators=bs) if all(type(o) in TESTS for o in ops):
                row = [go(a), *map(go, bs)]
                return float(all(TESTS[type(o)](x, y) for o, x, y in zip(ops, row, row[1:])))
            case ast.BoolOp(op=ast.And(), values=xs):
                return float(all(go(x) for x in xs))
            case ast.BoolOp(op=ast.Or(), values=xs):
                return float(any([go(x) for x in xs]))
            case ast.Call(func=ast.Name(id=f), args=args, keywords=[]) if f in FUNCTIONS:
                return float(FUNCTIONS[f](*map(go, args)))
        raise Wrong(text)

    try:
        if len(text) > 300:
            raise Wrong("too long")
        out = go(ast.parse(text, mode="eval").body)
    except (SyntaxError, ValueError, ZeroDivisionError, OverflowError, TypeError, RecursionError, MemoryError) as e:
        raise Wrong(f"{text}: {e}") from None
    if isinstance(out, complex) or not math.isfinite(out):
        raise Wrong(text)
    return out


# --- what somebody says

SUM = re.compile(r"[-+]?\s*(?:[(√]|sqrt|(?:sin|cos|tan|lg|ln)\s*\(|\d|\.\d|π)(?:sqrt|(?:sin|cos|tan|lg|ln)(?=\s*\()|[eE][-+]?\d+|[\d.√π()*/×·^\s]|(?<=[\d)π\s])[-+](?=\s*[\d(√π])|(?<=\^)[-+]|(?<=\^\()[-+])*", re.I)


class Amount:
    def __init__(self, value, unit, start, end, name=""):
        self.value, self.unit, self.start, self.end, self.name = value, unit, start, end, name

    def __repr__(self):
        return f"{self.name and self.name + ' = '}{self.value:g} {self.unit or ''}".strip()


def find(text):
    """(the text as it was read, the amounts in it). An amount that stands in letters of a word, like in «x2», is none."""
    text, out, at = tidy(text), [], 0
    while m := SUM.search(text, at):
        if m.start() and (text[m.start() - 1].isalnum() or text[m.start() - 1] == "_"):
            at = m.start() + 1 if m[0][:1] in "-+(" else re.compile(r"[\d.]+|.", re.S).match(text, m.start()).end()
            continue
        part, value = m[0].rstrip(" .+-*/×·^("), None
        while part:
            try:
                value = reckon(part)
                break
            except Wrong:
                shorter = re.sub(r"(?:[\d.]+|sqrt|.)\s*$", "", part, flags=re.S)
                part = shorter.rstrip(" .+-*/×·^(") if len(shorter) < len(part) else part[:-1]
        if value is None:
            at = m.start() + 1
            continue
        end = m.start() + len(part)
        u, more = unit(text[end:])
        before = re.search(r"([xyхуXYХУ]|икс|игрек)\s*(?:=|рав[не]\w*|is\b)\s*$", text[:m.start()])
        out.append(Amount(value, u, m.start(), end + more, "" if not before else "x" if before[1].casefold() in ("x", "х", "икс") else "y"))
        at = end + max(more, 0) or m.end()
    return text, out


def measure(value, u):
    """In the basic unit."""
    return value * UNITS[u][1] if u else value


def written(u, lang):
    return UNITS[u][2 if lang == "ru" else 3]
