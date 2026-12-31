"""Formulas as in a textbook: her mind or a lesson writes them in LaTeX, and they hang in the world beside her like a plot, black on white paper.

The picture is drawn by a process of its own (this file, run as a program) with ziamath, which needs no TeX, and rsvg-convert. What strangers make her write is only typeset, never run, and a formula that takes too long or too much room is given up.
plain() writes the same formula in one line of text, for her panel and the console."""
import ast, datetime, functools, html, importlib.util, json, math, os, pathlib, re, resource, shutil, subprocess, sys, tempfile
import points

NAME, PATIENCE, LINES, LONG = "formula", 12, 6, 400  # seconds for one board; formulas on it; letters of one
WIDE, NARROW, EDGE, BIG, GAP = 1400, 560, 60, 46, 34  # pixels: the widest board, the narrowest, its margin, the letters, between two lines
FONTS = pathlib.Path(__file__).resolve().parent / "fonts"  # Computer Modern, the letters of LaTeX
SERIF = "CMU Serif, DejaVu Serif, serif"
PAPER, INK, SOFT = "#ffffff", "#000000", "#555555"  # the axes are soft, so that the curve stands out
BLUE, GREEN, ORANGE, PINK = "#257de0", "#008a17", "#e8590c", "#d6408a"
WANTED = re.compile(r"формул|латех|\blatex\b|уравнени|неравенств|интеграл|производн|дифференц|матриц|определител|\bпредел\w* (?:функц|послед)|на доск|школьн\w* доск|formula|equation|inequalit|integral|derivative|differenti|matrix|matrices|determinant|blackboard", re.I)

AND_IF = re.compile(r"^\W*(?:(?:хорошо|ладно|ок|окей|так|понятно|спасибо)\W+)?(?:а|и|но) (?:если|когда|с|со|без|для|при|в|через|сколько|за)\b|^\W*(?:(?:ok|okay|and|so|thanks)\W+)*(?:what|how) (?:if|about)\b|^\W*and (?:if|with|without|for|at|in|after)\b", re.I)  # the same once more, but otherwise
SUMS = re.compile(r"счита|вычисл|сколько|\bкак(?:ой|ая|ое|ую|ие|ова?)\b|\bнайди|определи|хватит ли|\bcalculat|work out|how (?:much|many|big|large|fast|long)|\bwhat\b|\bfind\b", re.I)
HOW = re.compile(r"\bкак\w*\b.{0,40}(?:счит|вычисл|найти|находят|определ)|(?:покажи|показать|напиши|распиши|нужен|сделай)\b.{0,30}(?:расч[её]т|вычислени|решени)|\bhow\b.{0,40}(?:calculat|work(?:ed)? out|comput|find|determin)|\bshow\b.{0,30}(?:calculation|working)", re.I)  # then it needs no numbers
COURSE = re.compile(r"остыва|осты(?:нет|ло)\b|охлажд|нагрева|нагре(?:ется|ть)\b|зарядк|заряда|заряжа|разряд|разряжа|распад|затуха|падени[ея]|разгон|торможени|колебани|\bcool(?:s|ing)?\b|heat(?:s|ing)? up|\b(?:dis)?charg(?:e|es|ing)\b|decay|\bfall(?:s|ing)?\b|accelerat|braking|oscillat", re.I)  # something that goes on for a while: it has a curve, too
MEASURED = re.compile(r"длин\w* (?:\w+ )?волн|мощност|напряжени|сопротивлени|\bток(?:а|у|ом|е|и|ов)?\b|вольт|ампер|ватт|\bом(?:ов|а)?\b|герц|фарад|генри|джоул|ньютон|паскал|энерги|[её]мкост|индуктивност|частот|скорост|ускорени|площад|объ[её]м|давлени|сечени|температур|\bмасс|\bсил[аыу]\b|\bкпд\b|\d\s*(?:[кмМ]?(?:Вт|В|А|Ом|Гц|Ф|Гн|Дж|Н|Па)|[kmM]?(?:W|V|A|Hz|F|H|J|N|Pa)|м/с|км/ч)\b"
                      r"|wave ?length|\bpower\b|voltage|resistance|\bcurrent\b|\bvolts?\b|\bamp(?:ere)?s?\b|\bwatts?\b|\bohms?\b|hertz|farad|henr|joule|newton|pascal|energy|capacitance|inductance|frequency|\bspeed\b|velocity|acceleration|\barea\b|volume|pressure|temperature|\bmass\b|\bforce\b")
STEPS = """

## Человек просит расчёт
Покажи его как в тетради. Сначала посчитай на калькуляторе, потом, ещё до ответа, напиши решение на доске инструментом formula: в одной строке формула буквами, за ней она же с подставленными числами и результат с единицей. Второй шаг, если он нужен, со своей строки, и допущение тоже (чему равен cos φ, если его не назвали). Для сети бери номинальные значения: в Европе фазное 230 В, линейное 400 В.
В ответе скажи только результат, цифрами и с единицей, и одну мысль о нём, а саму формулу не пересказывай: её видно на доске. Чисел не назвали, но они известны (частота микроволновки, скорость света), возьми их. Без них ничего не посчитать: напиши формулу и спроси о них."""


THEN = {"board": "\nЧисло есть. Теперь, ещё до ответа, напиши решение на доске инструментом formula: человек хочет его увидеть.",
        "plot": "\nДоска уже висит. Теперь, ещё до ответа, начерти график того же процесса инструментом plot, с теми же числами."}


CURVE = """
Это процесс во времени, поэтому покажи и то, и другое: сначала доску с формулой, потом график того же процесса инструментом plot, с теми же числами. В графике положи каждое число с единицей в values, а в y пиши одни буквы, рядом с t в exp стоит только буква, например tau. Обычные значения, которых человек не назвал, возьми сама и скажи, какие взяла; быстроту процесса не выдумывай, а посчитай её, например τ = R·C, и спроси себя, бывает ли так в жизни. В ответе скажи главное, что видно на графике, и называй только те числа, которые посчитала."""

TEA = """
Из опыта: открытая кружка чая или кофе, около 250 мл, остывает к комнатной температуре с постоянной времени τ около 40 минут, под крышкой около 60, чашка около 30, маленькая чашка около 20, термос много часов. Наливают около 90 °C, в комнате около 20 °C, пить приятно при 60 °C. Одной экспонентой это описано приблизительно. Эта τ взята из опыта: формулы для неё нет, на доске пиши только её значение."""
DRINK = re.compile(r"\bча[йяюеё]|\bкоф[её]|какао|кружк|чашк|напит|\btea\b|coffee|cocoa|\bcups?\b|\bmugs?\b", re.I)


GOES_ON = "остывани остывает охлаждени охлаждает нагревани нагревает разрядк разряжае зарядк затухани торможени колебани".split()  # what the ear for speech may get wrong by a letter
WORK_OUT = re.compile(r"счита|вычисл|calculat|work out", re.I)
HOW_LONG = r"(?:как (?:долго|скоро|быстро)|долго ли|скоро ли|сколько (?:\w+ )?(?:времени|секунд|минут|час)\w*|(?:за|через) сколько|когда|how (?:long|soon|fast|quickly|many (?:seconds|minutes|hours))|when (?:will|does|is|do))\b"
TAKES = r"(?:остыва|осты(?:нет|ть|нуть)\b|охлажда|охлад[ия]т|нагре[ве]|прогре[ве]|заряжа|зарядит|разряжа|разрядит|распада\w*с[ья]|распад[её]тся|\bcool(?:s|ing)?\b|heat(?:s|ing)? up|warm(?:s|ing)? up|\b(?:dis)?charg(?:es?|ing)\b|\bdecay)"
LASTS = re.compile(HOW_LONG + r"[^.!?]{0,80}?" + TAKES + r"|" + TAKES + r"[^.!?,]{0,60}?\b" + HOW_LONG, re.I)  # «как долго он будет остывать?» asks for a number without saying so
STAYS = re.compile(HOW_LONG + r"[^.!?]{0,60}\b(?:буд[еу]т|оста[её]тся|останется|stays?|remains?|keeps?)\b", re.I)
PEOPLE = re.compile(r"\b(?:ты|тебя|тебе|you|your|in charge|charged? (?:me|us|him|her|them)|for free)\b|чувств|отношени|любов|\bfeelings?\b", re.I)  # then it may be about somebody and not about a thing
HOT = re.compile(r"горяч|остав|остов|астыв|тепл|тёпл|\bhot\b|\bwarm\b", re.I)


class Wrong(Exception):
    pass


@functools.cache
def ready():
    return bool(importlib.util.find_spec("ziamath") and shutil.which("rsvg-convert"))


def wanted(text):
    return bool(WANTED.search(text or ""))


def lasts(t):
    """Whether they ask how long something takes to cool, to charge or to decay, or how long a drink stays hot."""
    return bool((LASTS.search(t) or STAYS.search(t) and DRINK.search(t) and HOT.search(t)) and not PEOPLE.search(t))


def goes_on(t):
    """Whether it is about something that changes with time, also when one letter was heard wrong: «рассчитай оставание чая»."""
    if COURSE.search(t) or lasts(t):
        return True
    if not WORK_OUT.search(t):
        return False
    near = lambda word, stem: len(word) >= len(stem) and sum(a != b for a, b in zip(word, stem)) == 1
    return bool(DRINK.search(t) and HOT.search(t)) or any(near(w, s) for w in re.findall(r"[а-яё]{7,}", t.casefold()) for s in GOES_ON if len(s) > 6)


def asked(t):
    """Whether these words by themselves ask for something physical to be worked out."""
    return bool(lasts(t) or WORK_OUT.search(t) and goes_on(t) or MEASURED.search(t) and (HOW.search(t) or SUMS.search(t) and re.search(r"\d", t)))


def reckons(text, before=""):
    """Whether somebody wants something physical worked out. before: what they said last; then new numbers are enough: «а если 32 ампера?»"""
    return asked(text) or asked(before) and bool(MEASURED.search(text) and re.search(r"\d", text) or AND_IF.search(text))


def brew(text):
    """One set of numbers for a drink, so that the board, the plot and what she says agree."""
    has = lambda words: re.search(words, text, re.I)
    hot = 80 if has(r"зел[её]н|\bgreen\b") else 90
    tau = 600 if has(r"термос|thermos") else 60 if has(r"(?<!без )крышк|(?<!без )накры|(?<!without a )(?<!no )\blid\b|\bcover") else 20 if has(r"маленьк|эспрессо|\bsmall\b|espresso") else 40 if has(r"кружк|\bmugs?\b") else 30
    return f"\nЧтобы на доске, на графике и в ответе было одно и то же, бери везде такие числа: налили при {hot} °C, в комнате 20 °C, τ = {tau} минут, и до 60 °C пройдёт {round(tau * math.log((hot - 20) / 40))} минут. Но если человек назвал свои числа, они важнее: тогда пересчитай."


def steps(text, plots, before=""):
    """For the prompt, when something is to be worked out. plots: whether she can draw a curve as well; before: what they said last."""
    text = text if asked(text) else f"{before} {text}"
    return STEPS + (CURVE if plots and course(text) else "") + (TEA + brew(text) if goes_on(text) and DRINK.search(text) else "")


def course(text):
    """Whether what they ask to be worked out goes on for a while, so that a plot belongs to it."""
    return goes_on(text) and asked(text)


def note():
    """For the system prompt."""
    return "Формулы ты пишешь на доске, как в учебнике, и она повисает рядом с тобой: инструмент formula, он появляется, когда говорят о формулах или уравнениях.\n" if ready() else ""


def tool():
    return NAME, ("Написать формулы красиво, как в учебнике, и повесить доску рядом с собой. Бери, когда в разговоре нужна формула длиннее двух букв или её просят показать. Сама считать этим нельзя, для чисел есть калькулятор."), {
        "type": "object", "properties": {"title": {"type": "string", "description": "Короткий заголовок, без формул"},
                                         "lines": {"type": "array", "items": {"type": "string"}, "description": r"Формулы в LaTeX без знаков $, каждая со своей строки, до шести: \frac{a}{b}, \sqrt{x}, x^2, \int_0^T, \begin{pmatrix}a&b\\c&d\end{pmatrix}, \begin{cases}...\end{cases}. Слова только внутри \text{}"}}, "required": ["lines"]}


# --- in one line of text

UP, DOWN = dict(zip("0123456789+-=()nixt", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿⁱˣᵗ")), dict(zip("0123456789+-=()aeoxhklmnpst", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₒₓₕₖₗₘₙₚₛₜ"))
SIGNS = {"cdot": "·", "times": "×", "pm": "±", "mp": "∓", "approx": "≈", "neq": "≠", "ne": "≠", "leq": "≤", "le": "≤", "geq": "≥", "ge": "≥", "infty": "∞", "int": "∫", "sum": "∑", "prod": "∏", "to": "→", "rightarrow": "→", "Rightarrow": "⇒", "Leftrightarrow": "⇔", "partial": "∂", "nabla": "∇",
         "angle": "∠", "circ": "°", "degree": "°", "in": "∈", "dots": "…", "ldots": "…", "cdots": "…", "parallel": "∥", "quad": "  ", "qquad": "   ", "left": "", "right": "", "displaystyle": "", "limits": "",
         **dict(zip("alpha beta gamma delta varepsilon epsilon eta theta lambda mu nu xi pi rho sigma tau varphi phi chi psi omega Delta Phi Psi Omega Sigma Gamma Lambda Pi".split(), "αβγδεεηθλμνξπρστφφχψωΔΦΨΩΣΓΛΠ"))}


def unescaped(t):
    """Her mind forgets to double a backslash, and "\\tau" arrives as a tab and "au"."""
    for c, letter, after in (("\t", "t", "[a-zA-Z]"), ("\f", "f", "[a-z]"), ("\b", "b", "[a-z]"), ("\r", "r", "[a-z]"), ("\n", "n", "(?:u|abla|eq?|ot|i)\\b")):
        t = re.sub(f"{re.escape(c)}(?={after})", lambda m: "\\" + letter, t)
    return t.replace("~", "\\,")  # a space in LaTeX, but not to ziamath


def group(t, i):
    """What stands at i: ({...}, a command or one letter, and where it ends)."""
    while i < len(t) and t[i] == " ":
        i += 1
    if i < len(t) and t[i] == "{":
        deep = 0
        for j in range(i, len(t)):
            deep += (t[j] == "{") - (t[j] == "}")
            if not deep:
                return t[i + 1:j], j + 1
        return t[i + 1:], len(t)
    if m := re.compile(r"\\[A-Za-z]+").match(t, i):
        return m[0], m.end()
    return t[i:i + 1], i + 1


def around(x):
    """Brackets for what is more than one thing."""
    return x if re.fullmatch(r"[\w.,°√′]*|\([^()]*\)", x) else f"({x})"


def plain(t):
    t = re.sub(r"\\begin\{(\w+)\}(.*?)\\end\{\1\}", lambda m: ("[" if "matrix" in m[1] else "") + "; ".join(plain(" , ".join(r.split("&")) if "matrix" in m[1] else r.replace("&", " ")) for r in m[2].split(r"\\")) + ("]" if "matrix" in m[1] else ""), t, flags=re.S)
    out, i = "", 0
    while i < len(t):
        c = t[i]
        if c == "\\":
            m = re.compile(r"\\([A-Za-z]+|.)").match(t, i)
            if not m:
                break
            name, i = m[1], m.end()
            if name in ("frac", "dfrac", "tfrac"):
                a, i = group(t, i)
                b, i = group(t, i)
                out += around(plain(a)) + "/" + around(plain(b))
            elif name == "sqrt":
                n, m = "", re.compile(r"\s*\[([^\]]*)\]").match(t, i)
                if m:
                    n, i = m[1], m.end()
                a, i = group(t, i)
                out += "".join(UP.get(x, x) for x in n) + "√" + around(plain(a))
            elif name in ("text", "mathrm", "mathbf", "vec", "bar", "dot", "overline", "underline"):
                a, i = group(t, i)
                out += plain(a) if name != "text" else a
            elif name.isalpha():
                out += SIGNS.get(name, name) + (" " if name in ("sin", "cos", "tan", "ln", "log", "lg", "lim", "arcsin", "arccos", "arctan") else "")
            else:
                out += {",": " ", ";": " ", ":": " ", "!": "", "\\": "; "}.get(name, name)
        elif c in "^_":
            a, i = group(t, i + 1)
            a, table = plain(a).strip(), UP if c == "^" else DOWN
            out += "" if not a else a if a in ("°", "′") else "".join(table[x] for x in a) if all(x in table for x in a) else c + around(a) if c == "^" else ("_" if len(a) > 3 else "") + a
        else:
            i += 1
            out += "" if c in "{}" else "′" if c == "'" else "−" if c == "-" else c
    return re.sub(r" {2,}", " ", re.sub(r" *([,;])", r"\1", out)).strip()


# --- do the numbers agree?

def amount(t):
    """The value of a piece of LaTeX with nothing but numbers and units in it, else None."""
    out, i = "", 0
    t = re.sub(r"~|\\[ ,;:!]|\{\s*\}", " ", re.sub(r"(?<=\d)(?:\\[,;:!]|~)(?=\d{3}(?!\d))", "", t))
    t = re.sub(r"\^\s*(?:\{\s*\\circ\s*\}|\\circ\b)|°|\\degree\b", "", t)  # degrees keep their size
    t = re.sub(r"\\exp\b\s*(?:\\left)?\s*\(((?:[^()]|\([^()]*\))*?)(?:\\right)?\)", r"e^{\1}", t)
    t = re.sub(r"\\(?:text|mathrm)\s*\{\s*[C\u0421K\u041a]\s*\}|\\(?:text|mathrm)\s+[C\u0421]\b|(?<=\d)\s*[C\u0421]\s*$", "", t)
    while i < len(t):
        if t[i] == "\\":
            m = re.compile(r"\\([A-Za-z]+|.)").match(t, i)
            if not m:
                return None
            name, i = m[1], m.end()
            if name in ("frac", "dfrac", "tfrac"):
                a, i = group(t, i)
                b, i = group(t, i)
                out += f"(({grouped(a)})/({grouped(b)}))"
            elif name == "sqrt" and not re.match(r"\s*\[", t[i:]):
                a, i = group(t, i)
                out += f"(({grouped(a)})**.5)"
            elif name in ("text", "mathrm"):
                a, i = group(t, i)
                if a.strip():
                    v = points.quantity("1 " + a.strip())
                    if v is None:
                        return None
                    out += f"*{v!r}"
            elif name in ("ln", "lg"):
                a, i = inside(t, i)
                v = amount(a) if a else None
                if v is None or v <= 0:
                    return None
                out += ("*" if re.search(r"[\d.)]\s*$", out) else "") + f"({(math.log if name == 'ln' else math.log10)(v)!r})"
            elif name in ("cdot", "times"):
                out += "*"
            elif name in (",", ";", ":", "!", " ", "left", "right", "quad"):
                pass
            else:
                return None
        elif t[i] == "^":
            a, i = group(t, i + 1)
            out += f"**({grouped(a)})"
        else:
            out += t[i]
            i += 1
    out = re.sub(r"(?<=[\d)])\s*(?=e\*\*)", "*", out).replace("e**", f"{math.e!r}**")
    out = re.sub(r"(?<=\d)\s+(?=\d)", "", re.sub(r"(?<=\d)\{?,\}?(?=\d)", ".", out)).replace("−", "-").strip()
    if not re.fullmatch(r"[\d.+\-*/() e]+", out) or not re.search(r"\d", out):
        return None

    def work(n):
        match n:
            case ast.Constant(value=int() | float()):
                return float(n.value)
            case ast.UnaryOp(op=ast.USub()):
                return -work(n.operand)
            case ast.BinOp(op=ast.Pow()):
                a, b = work(n.left), work(n.right)
                return a ** b if abs(b) <= 30 and abs(a) < 1e9 and a > 0 else math.nan
            case ast.BinOp():
                a, b = work(n.left), work(n.right)
                return {ast.Add: lambda: a + b, ast.Sub: lambda: a - b, ast.Mult: lambda: a * b, ast.Div: lambda: a / b}[type(n.op)]()
        raise ValueError
    try:
        v = work(ast.parse(re.sub(r"(?<![\d.])0+(?=\d)", "", out), mode="eval").body)
    except (SyntaxError, ValueError, KeyError, ArithmeticError, RecursionError):
        return None
    return v if math.isfinite(v) else None


def inside(t, i):
    """What a logarithm is taken of, and where it ends: brackets, a fraction or a number."""
    if m := re.compile(r"\s*(?:\\left)?\s*[(\[]").match(t, i):
        deep, n = 1, m.end()
        while n < len(t) and deep:
            deep += (t[n] in "([") - (t[n] in ")]")
            n += 1
        return ("", i) if deep else (re.sub(r"\\right\s*$", "", t[m.end():n - 1]), n)
    if m := re.compile(r"\s*\\[dt]?frac\b").match(t, i):
        _, n = group(t, m.end())
        _, n = group(t, n)
        return t[i:n], n
    m = re.compile(r"\s*(?:\d+(?:(?:\.|\{?,\}?)\d+)?|\{[^{}]*\})").match(t, i)
    return (m[0].strip().strip("{}"), m.end()) if m else ("", i)


def grouped(t):
    v = amount(t)
    return repr(v) if v is not None else "?"


def disagree(line):
    """What does not add up in "formula = numbers = result": (left, right), or None. A change of units on the way, thousands or minutes, is no mistake."""
    first, *more = re.split(r"\\q?quad\b|\\Rightarrow\b|,\s*\\ |(?<!\\);\s", line)  # what follows is said about something else: 2x = 8 ⇒ x = 4
    if more:
        return next(filter(None, map(disagree, [first, *more])), None)
    parts = [x.strip() for x in re.split(r"=|\\approx\b|\\simeq\b", line)]
    known = [(x, v) for x in parts if (v := amount(x)) is not None]
    for (a, x), (b, y) in zip(known, known[1:]):
        if not x or not y:
            if abs(x - y) > .02:
                return plain(a), plain(b)
            continue
        r = x / y
        if not any(abs(r / k - 1) < .02 for k in (*(10.0 ** n for n in range(-12, 13)), 60, 3600, 1 / 60, 1 / 3600, 3.6, 1 / 3.6)):
            return plain(a), plain(b)


def figures(text):
    """All numbers written there, without those that belong to a name, as in T_1."""
    text = re.sub(r"_\s*(?:\{[^{}]*\}|\w)", "", text)
    return {float(x.replace("{,}", ".").replace(",", ".")) for x in re.findall(r"\d+(?:(?:\.|\{,\}|,)\d+)?", text)}


# --- the picture

def draw(title, lines, file):
    """title: words; lines: formulas, or {"text": words}, {"curve": ..} and {"arrows": ..}, see curve() and arrows(). Raises Wrong."""
    lines = [x for x in lines if x and (isinstance(x, dict) or x.strip())][:LINES]
    lines = [x if isinstance(x, dict) else re.sub(r"^\s*(?:\$+|\\\[|\\\()|(?:\$+|\\\]|\\\))\s*$", "", x).strip() for x in lines]
    if not lines or any(len(x.get("text", "") if isinstance(x, dict) else x) > LONG for x in lines):
        raise Wrong("нужна хотя бы одна формула, и не длиннее четырёхсот знаков")
    p = subprocess.run([sys.executable, "-B", str(pathlib.Path(__file__).resolve())], input=json.dumps({"title": title or "", "lines": lines, "file": str(file)}), capture_output=True, text=True, timeout=PATIENCE)
    if p.returncode or not pathlib.Path(file).exists():
        print("формула:", p.stderr.strip()[-200:], flush=True)
        raise Wrong("эту запись не прочитать, проверь LaTeX: " + "; ".join(json.loads(p.stdout or "[]"))[:200])


def broad(text, size):
    """About how wide these words are, in pixels."""
    try:
        import ziafont
        return ziafont.Font(str(FONTS / "cmunrm.otf")).text(text, size=size).getsize()[0]
    except Exception:  # without the font, or a letter it lacks
        return len(text) * size * .56


def folded(text, letters):
    out = [""]
    for w in text.split():
        out = [*out, w] if out[-1] and len(out[-1]) + len(w) >= letters else [*out[:-1], (out[-1] + " " + w).strip()]
    return out


def words_at(x, y, text, colour=INK, anchor="middle", size=30):
    return f'<text x="{x:.0f}" y="{y:.0f}" text-anchor="{anchor}" font-family="{SERIF}" font-size="{size}" fill="{colour}">{html.escape(text)}</text>'


def curve(f, start, end, step, across, up):
    """Curves over one pair of axes. f: expressions of x; step: between two marks on the x axis."""
    import amounts
    w, h, left, high, n = WIDE - 2 * EDGE, 420, 110, 30, 400
    rows = [[(start + (end - start) * i / n, amounts.reckon(e, x=start + (end - start) * i / n)) for i in range(n + 1)] for e in f]
    ys = [y for row in rows for _, y in row]
    low, top = min(0, *ys), max(0, *ys)
    X, Y = lambda x: left + (x - start) / (end - start) * (w - left - 60), lambda y: high + (top - y) / (top - low) * (h - high - 70)
    out = [f'<path d="M{X(start):.0f} {Y(top) - 24:.0f}V{Y(low):.0f}M{X(start):.0f} {Y(0):.0f}H{X(end) + 24:.0f}" stroke="{SOFT}" stroke-width="2" fill="none"/>', words_at(X(start) - 14, Y(0) + 10, "0", INK, "end"), words_at(X(start) + 14, high - 4, up, INK, "start"), words_at(w, Y(0) - 14, across, INK, "end")]
    for y in {v for v in (low, top) if v}:
        out.append(f'<path d="M{X(start):.0f} {Y(y):.0f}H{X(end):.0f}" stroke="{SOFT}" stroke-opacity=".35" stroke-dasharray="6 8"/>' + words_at(X(start) - 14, Y(y) + 10, f"{y:.4g}".replace("-", "−"), INK, "end"))
    k = start + step
    while k <= end + 1e-9:
        out.append(f'<path d="M{X(k):.0f} {Y(0) - 7:.0f}v14" stroke="{SOFT}" stroke-width="2"/>' + words_at(X(k), max(Y(0), Y(low) if low == 0 else 0) + 40, f"{k:.4g}", INK, size=26))
        k += step
    for row, colour in zip(rows, (ORANGE, GREEN, PINK)):
        out.append(f'<path d="M{"L".join(f"{X(x):.1f} {Y(y):.1f}" for x, y in row)}" stroke="{colour}" stroke-width="5" fill="none" stroke-linejoin="round"/>')
    return "".join(out), h


def arrows(rows):
    """Vectors: [x1, y1, x2, y2, label], drawn to one scale."""
    xs, ys = [r[i] for r in rows for i in (0, 2)], [r[i] for r in rows for i in (1, 3)]
    k = min((WIDE - 2 * EDGE - 300) / (max(xs) - min(xs) or 1), 340 / (max(ys) - min(ys) or 1))
    X, Y = lambda x: 150 + (x - min(xs)) * k, lambda y: 50 + (max(ys) - y) * k
    mx, my, out = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, []
    for (x1, y1, x2, y2, label), colour in zip(rows, (BLUE, GREEN, ORANGE, PINK, INK, BLUE)):
        a, b, c, d = X(x1), Y(y1), X(x2), Y(y2)
        far = math.hypot(c - a, d - b) or 1
        ex, ey = (c - a) / far, (d - b) / far
        side = 1 if -ey * ((a + c) / 2 - X(mx)) + ex * ((b + d) / 2 - Y(my)) >= 0 else -1  # outside the figure
        out.append(f'<path d="M{a:.0f} {b:.0f}L{c - ex * 18:.0f} {d - ey * 18:.0f}" stroke="{colour}" stroke-width="5"/><path d="M{c:.0f} {d:.0f}l{-ex * 26 - ey * 11:.0f} {-ey * 26 + ex * 11:.0f}l{ey * 22:.0f} {-ex * 22:.0f}z" fill="{colour}"/>')
        nx, ny = -ey * side, ex * side
        out.append(words_at((a + c) / 2 + nx * 30, (b + d) / 2 + ny * 34 + 10, label, INK, "start" if nx > .4 else "end" if nx < -.4 else "middle"))
    return "".join(out), 100 + (max(ys) - min(ys)) * k


def letters():
    """The font of the formulas, or None for the one ziamath brings. The letters it lacks, like the Cyrillic ones in an index, come from its sister."""
    file, sister = FONTS / "latinmodern-math.otf", FONTS / "cmunrm.otf"
    if not file.exists():
        return None
    if sister.exists():
        import ziafont, ziamath.mathfont
        other, find = ziafont.Font(str(sister)), ziamath.mathfont.MathFont.findglyph
        ziamath.mathfont.MathFont.findglyph = lambda self, char, variant: other.glyph(char) if not self.glyphindex(char) and other.glyphindex(char) else find(self, char, variant)
    return str(file)


def shelf(folder):
    """The environment for rsvg-convert: it finds our own font without anybody having to install it."""
    file = pathlib.Path(folder) / "fonts.conf"
    file.write_text(f'<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig><include ignore_missing="yes">/etc/fonts/fonts.conf</include><dir>{html.escape(str(FONTS))}</dir></fontconfig>')
    return {**os.environ, "FONTCONFIG_FILE": str(file)}


def main():
    resource.setrlimit(resource.RLIMIT_AS, (1500 * 2**20,) * 2)
    resource.setrlimit(resource.RLIMIT_CPU, (8, 8))
    import ziamath
    font = letters()
    d, parts, y, bad, wide = json.load(sys.stdin), [], EDGE, [], NARROW - 2 * EDGE

    def words(text, size, colour, letters):
        nonlocal y, wide
        for row in folded(text, letters):
            y += size
            wide = max(wide, broad(row, size))
            parts.append(f'<text x="{EDGE}" y="{y}" font-family="{SERIF}" font-size="{size}" fill="{colour}">{html.escape(row)}</text>')
            y += size * .35
        y += GAP * .6

    if d["title"]:
        words(d["title"], 40, INK, 50)
    for x in d["lines"]:
        if isinstance(x, dict):
            if "text" in x:
                words(x["text"], 34, INK, 62)
            else:
                part, h = curve(**x["curve"]) if "curve" in x else arrows(x["arrows"])
                parts.append(f'<g transform="translate({EDGE} {y:.0f})">{part}</g>')
                y, wide = y + h + GAP, WIDE - 2 * EDGE
            continue
        try:
            m = ziamath.Latex(x, size=BIG, color=INK, font=font)
            w, h = m.getsize()
            k = min(1, (WIDE - 2 * EDGE) / w)
            if not w or not h or h * k > 700:
                raise ValueError("size")
        except Exception:
            bad.append(x[:80])
            continue
        parts.append(re.sub(r"<svg\b[^>]*?viewBox=\"([^\"]*)\"[^>]*>", rf'<svg x="{EDGE}" y="{y:.1f}" width="{w * k:.1f}" height="{h * k:.1f}" viewBox="\1">', m.svg(), count=1))
        y, wide = y + h * k + GAP, max(wide, w * k)
    if bad:
        print(json.dumps(bad, ensure_ascii=False))
        sys.exit(1)
    high = int(max(y - GAP + EDGE, 240))
    wide = min(WIDE, round(wide) + 2 * EDGE)  # no wider than what stands on it
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{wide}" height="{high}"><rect width="100%" height="100%" fill="{PAPER}"/>{"".join(parts)}</svg>'
    with tempfile.TemporaryDirectory(prefix="soulkit_board_") as t:
        subprocess.run(["rsvg-convert", "--unlimited", "-o", d["file"]], input=svg.encode(), check=True, timeout=8, env=shelf(t))


class Boards:
    """The boards she has written, in boards/ of the character; the newest stay."""
    KEEP = 60

    def __init__(self, home):
        self.folder, self.numbers = pathlib.Path(home) / "boards", set()  # numbers: what stands on the last board

    def write(self, title, lines):
        self.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        file = self.folder / f"{datetime.datetime.now():%Y-%m-%d_%H%M%S_%f}.png"
        draw(title, lines, file)
        os.chmod(file, 0o600)
        for old in sorted(self.folder.glob("*.png"))[:-self.KEEP]:
            old.unlink(missing_ok=True)
        return file

    def use(self, given, secret, hang, curve=False):
        """The tool: what her mind reads. hang(picture, title, change) shows it in the world. curve: a plot of the same thing has to follow."""
        if secret:
            return "Ничего не написано: это тайный разговор, а доску увидели бы все. Скажи об этом."
        lines = given.get("lines")
        lines = [unescaped(str(x)).strip(" $") for x in ([lines] if isinstance(lines, str) else lines or [])]
        title = re.sub(r"[<>$\\]", "", str(given.get("title") or ""))[:80]
        if wrong := next(filter(None, map(disagree, lines)), None):
            return f"Ошибка, доски нет: числа не сходятся, {wrong[0]} это не {wrong[1]}. Посчитай на калькуляторе, исправь и вызови инструмент ещё раз."
        try:
            file = self.write(title, lines)
        except Wrong as e:
            return f"Ошибка, доски нет: {e}. Исправь и вызови инструмент ещё раз."
        except (OSError, ValueError, subprocess.SubprocessError) as e:
            print("доска не вышла:", repr(e)[:300], flush=True)
            return "Ошибка: написать не получилось. Скажи об этом честно."
        self.numbers = figures(" ".join(lines))
        hang(file, title or "Формула", False)
        print("доска:", title, "|", " | ".join(plain(x) for x in lines), flush=True)
        if curve:
            return "Готово, доска появляется рядом с тобой. Это половина: теперь, ещё до ответа, начерти график того же процесса инструментом plot, с теми же числами."
        return "Готово, доска появляется рядом с тобой. Теперь объясни её одним-тремя простыми предложениями. Формулы не зачитывай и LaTeX не пиши, а числа пиши цифрами."


if __name__ == "__main__":
    main()
