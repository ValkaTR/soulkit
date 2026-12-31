"""Her plots: «построй трёхфазную систему», «покажи переходный процесс в RLC-цепи», «как распадается уран». An engineer's drawing with units on the axes, a fine grid and a legend, hung in the world beside her.

Her mind never writes a program. It fills in a form (tool()): the axes, the curves as formulas or as differential equations, the numbers with their units. points.py calculates the points in a process of its own, script() writes the gnuplot script, and gnuplot runs without the network and without a view of the files of this PC.
For what people ask often there are recipes(): the right formulas are there already, and half-lives come from nuclides.json (IAEA LiveChart, December 2026) and not from her memory.

Every plot stays in plots/ of the character: the picture, the script and the points, so that it can be drawn again or changed by hand: gnuplot <name>.gp"""
import ast, datetime, functools, importlib.util, json, math, os, pathlib, re, shutil, subprocess, sys, tempfile, time, unicodedata

import points

NAME, HERE, PATIENCE = "plot", pathlib.Path(__file__).resolve().parent, 12
CURVES, PANELS, LINES = 8, 3, 8
FRESH = 15 * 60  # seconds a plot stays the one people talk about
COLOURS = "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#7a7a7a"  # in this order they stay apart for the colour-blind, too
INK, SOFT = "#191919", "#555555"
WIDTH, FONT, LETTER = 1600, 23, 14.5  # in pixels; LETTER: about how wide one is

WANTED = re.compile(r"график|построй|постройте|построить|тр[её]хфазн|\brlc?\b|\brc\b|\blc\b|фильтр|выпрямител|\bшим\b|затухан|колебан|характеристик|\bграф\b|диаграмм|осциллограмм|крив(?:ую|ые|ая|ой)|начерти|чертёж|нарисуй|изобрази|зависимост|функци|переходн\w+ процесс|\bа[чф]х\b|\bфчх\b|\bос[ьи]\b|спектр|синусоид|распад|gnuplot|\bplot|\by\s*=", re.I)

GONE = re.compile(r"\b(?:убери|убирай|спрячь|унеси|сними)\b.{0,40}\b(?:график|диаграмм|черт[её]ж)", re.I)


@functools.cache
def ready():
    return bool(shutil.which("gnuplot") and shutil.which("bwrap") and importlib.util.find_spec("scipy"))


def wanted(text):
    return bool(WANTED.search(text))


def note():
    """For the system prompt."""
    return ("Ты умеешь чертить графики: функции, электротехнику, физику, химию, решения дифференциальных уравнений. Готовый график повисает рядом с тобой, его видят все. Для этого есть инструмент plot; не вызвала его, значит, графика нет, и говорить, что он готов, нельзя. Инструмент появляется, когда говорят о графиках: если просят начертить, а его не видно, попроси человека сказать слово «график».\n") if ready() else ""


def tool():
    text = {"type": "string"}
    named = {"type": "object", "additionalProperties": text}
    return NAME, (
        "Начертить график по формулам и повесить его рядом с собой. Для математики, физики и техники, не для рисунков.\n"
        "recipe, готовые графики с верными формулами, бери их, когда подходят: three_phase (трёхфазное напряжение; values f и одно из двух: U_ф, если названо фазное, или U_л, если линейное; 115 и 230 В это обычно фазное, 200 и 400 В линейное), decay (распад изотопов; isotopes), rlc (переходный процесс в последовательной RLC-цепи; values E, R, L, C), rc и rc_discharge (заряд и разряд конденсатора через резистор, напряжение и ток; values E, R, C), "
        "filter (частотная характеристика RC или LC фильтра; values R, C, L), rectifier (трёхфазный выпрямитель; values U_ф или U_л, f), pwm (синусоидальная ШИМ; values U, f, fc, m). Для них хватит recipe и чисел, которые назвал человек.\n"
        "Иначе заполни сама: title, x, y, from, to, curves, values. Числа с единицами клади в values, а формулы пиши буквами: values E, R, C и y: E*(1-exp(-t/(R*C))). Формулы всегда в единицах СИ: t в секундах, даже если ось «t, мс», «t, мин» или «t, лет», ось пересчитает программа. "
        "Запись: + - * / ^, pi, e, j (мнимая), sin cos tan asin atan exp ln log10 db sqrt abs phase min max step square saw tri erf besselj(n,x), where(t<1, a, b), sum(f, k, 1, 20), table(t, t0,y0, t1,y1, ...) это ломаная по точкам.\n"
        "Если известны не формулы, а дифференциальные уравнения, дай equations, производную каждой неизвестной по x, и start; неизвестные можно брать в curves.\n"
        "Изменить последний график («сделай 60 Гц», «добавь ток»): change=true и только то, что меняется; кривая с новым name добавится. Убрать весь график этим инструментом нельзя, он уходит сам, когда об этом просят."), {
        "type": "object", "properties": {
            "recipe": {"type": "string", "enum": ["three_phase", "decay", "rlc", "rc", "rc_discharge", "filter", "rectifier", "pwm"]},
            "change": {"type": "boolean"},
            "title": {**text, "description": "Заголовок"},
            "x": {**text, "description": "Подпись оси с единицей: «t, мс», «f, Гц»"}, "y": {**text, "description": "Подпись оси с единицей: «u(t), В»"},
            "var": {**text, "description": "Буква оси x в формулах, обычно t или x"},
            "from": {**text, "description": "Начало оси x, в её единицах"}, "to": {**text, "description": "Конец оси x"},
            "log": {"type": "string", "enum": ["", "x", "y", "xy"], "description": "Логарифмические оси"},
            "values": {**named, "description": 'Числа с единицами: {"R": "10 Ом", "L": "10 мГн"}'},
            "curves": {"type": "array", "items": {"type": "object", "properties": {
                "name": {**text, "description": "Для легенды: u_1(t)"}, "y": {**text, "description": "Формула без знака ="}, "x": {**text, "description": "Формула x, только для параметрической кривой"},
                "axis": {**text, "description": "Своя подпись оси, если величина другая: «i(t), А». Тогда кривая ляжет на отдельное поле ниже"},
                "style": {"type": "string", "enum": ["line", "dashed", "limit", "bars"], "description": "limit: граница допуска; bars: столбики для спектра, их высоты дай в points"},
                "points": {"type": "array", "items": {"type": "array", "items": {"type": "number"}}, "description": "Вместо формулы: точки [x, y], которые назвал человек, или столбики"}}}},
            "equations": {**named, "description": '{"i": "(E-R*i-u)/L", "u": "i/C"}'}, "start": {**named, "description": "Начальные значения"},
            "lines": {"type": "array", "items": {"type": "object", "properties": {"at": text, "name": text, "on": {"type": "string", "enum": ["x", "y"]}}}, "description": "Прямые на заданном значении: пределы, отметки"},
            "isotopes": {"type": "array", "items": text, "description": "U-238, C-14; если назван только элемент, пиши элемент: уран"},
            "remove": {"type": "array", "items": text, "description": "Имена кривых, которые убрать"}}}


class Wrong(Exception):
    pass


# --- recipes: forms that are filled in already

@functools.cache
def nuclides():
    return json.loads((HERE / "nuclides.json").read_text())


ELEMENTS = {"уран": "U", "углерод": "C", "плутоний": "Pu", "цезий": "Cs", "йод": "I", "иод": "I", "кобальт": "Co", "радон": "Rn", "радий": "Ra", "торий": "Th", "калий": "K", "стронций": "Sr", "полоний": "Po", "тритий": "H-3", "америций": "Am", "технеций": "Tc"}
KNOWN = {"U": ("U-238", "U-235", "U-234"), "C": ("C-14",), "Pu": ("Pu-238", "Pu-239", "Pu-240", "Pu-241"), "Cs": ("Cs-137", "Cs-134"), "I": ("I-131",), "Co": ("Co-60",), "Rn": ("Rn-222",), "Ra": ("Ra-226",), "Th": ("Th-232", "Th-230"), "K": ("K-40",), "Sr": ("Sr-90",), "Po": ("Po-210",), "Am": ("Am-241",), "Tc": ("Tc-99m",)}
TIMES = ((points.YEAR, "лет"), (86400, "сут"), (3600, "ч"), (60, "мин"), (1, "с"), (1e-3, "мс"), (1e-6, "мкс"), (1e-9, "нс"))


def isotopes(names):
    out = []
    for n in names:
        n = str(n).strip()
        m = re.fullmatch(r"([^\W\d_]+)?[\s-]*(\d+)(m?)[\s-]*([^\W\d_]+)?", n)
        word = (m[1] or m[4] or "") if m else n
        symbol = next((s for w, s in ELEMENTS.items() if word.lower().startswith(w[:5])), word[:1].upper() + word[1:].lower() if len(word) < 3 else word)
        for one in ([f"{symbol}-{m[2]}{m[3]}"] if m else [symbol] if "-" in symbol else KNOWN.get(symbol, (symbol,))):
            if one not in nuclides():
                raise Wrong(f"в таблице периодов полураспада нет {one}: он стабильный или назван неверно; пиши так: U-238")
            out += [one] if one not in out else []
    return out[:6]


def power(v):
    """4468000000 as 4.468·10^{9}."""
    if .01 <= abs(v) < 1e5 or not v:
        return f"{v:.4g}"
    n = math.floor(math.log10(abs(v)))
    return f"{v / 10**n:.4g}·10^{{{n}}}"


def number(values, name):
    v = points.quantity(values[name])
    if v is None or v <= 0:
        raise Wrong(f"{name} должно быть положительным числом с единицей")
    return v


DOUBTS = re.compile(r"неправильн|неверн|ошиб|не так\b|не то\b|не сходится|проверь|перепутал|странн|\bwrong|incorrect|mistake|not right|\berror|double.?check|check (?:it|that|this|again)|doesn't (?:match|add up)", re.I)
PHASE, LINE = re.compile(r"[Uu]_?\{?(?:ф\w*|ph\w*)\}?", re.I), re.compile(r"[Uu]_?\{?(?:л\w*|l|ll|line\w*)\}?", re.I)
IN_PHASE = re.compile(r"фаз|phase", re.I)


def line_voltage(values):
    """The recipes for three phases reckon with the voltage between two wires, U. Whoever names that of one phase, by its name or in words, gets it converted here and not in her head."""
    out = {}
    for k, x in values.items():
        text = re.sub(r"\s*\(.*?\)|\s*,.*", "", str(x)).strip() if re.search("[(,].*[^\\W\\d_]{3}", str(x)) else x
        if PHASE.fullmatch(k) or (k == "U" or LINE.fullmatch(k)) and IN_PHASE.search(str(x)):
            text = complete(text, "1 В")
            out["U"] = points.eng(number({"U_ф": text}, "U_ф") * math.sqrt(3), "В")
        else:
            out["U" if LINE.fullmatch(k) else k] = text
    return out


def voltages(values):
    """How they stand under the title: which voltage is which, for one U looks like another."""
    u = number(values, "U")
    return f"U_ф = {points.eng(u / math.sqrt(3), 'В')},  U_л = {points.eng(u, 'В')} (действующие)"


def seconds_axis(span):
    """How a time axis of so many seconds is labelled."""
    return "t, мин" if span >= 600 else "t, с" if span >= 1 else "t, мс" if span >= 1e-3 else "t, мкс"


def complete(value, usual):
    """A bare number gets the unit it is meant in, without a prefix: R = 60 is 60 ohms."""
    value, unit = str(value).strip(), usual.rpartition(" ")[2] if " " in usual else ""
    if m := points.UNIT.fullmatch(unit):
        unit = m[2]
    return points.eng(float(value), unit) if unit and re.fullmatch(r"\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", value) else value


def recipe(name, values, among=()):
    v = lambda d: {k: complete(values.get(k) or x, x) for k, x in d.items()}
    match name:
        case "three_phase":
            vs = v({"U": "400 В", "f": "50 Гц"})
            return {"title": "Трёхфазная система напряжений", "x": seconds_axis(2 / number(vs, "f")), "y": "u(t), В", "span": ["0", "2/f"], "values": vs, "hidden": ["U"], "facts": [f"T = {points.eng(1 / number(vs, 'f'), 'с')}", voltages(vs), f"U_m = {points.eng(number(vs, 'U') * math.sqrt(2 / 3), 'В')} (пик фазы)"],
                    "curves": [{"name": f"u_{n + 1}(t)", "y": "U*sqrt(2/3)*sin(2*pi*f*t" + ("" if not n else f" - {2 * n}*pi/3") + ")"} for n in range(3)]}
        case "decay":
            names = isotopes(among or ["U"])
            T = {n: nuclides()[n][2] for n in names}
            unit, u = next(((k, u) for k, u in TIMES if min(T.values()) >= k), TIMES[-1])
            wide = max(T.values()) > 30 * min(T.values())
            written = lambda n: "^{%s}%s" % (n.split("-")[1], n.split("-")[0])
            return {"title": "Радиоактивный распад: " + ", ".join(map(written, names)), "x": f"t, {u}", "y": "N/N_0, %", "span": [f"{float(f'{min(T.values()) / unit / 100:.0e}') * unit!r}" if wide else "0", f"{float(f'{max(T.values()) / unit * (10 if wide else 6):.2g}') * unit!r}"], "log": "x" if wide else "",
                    "curves": [{"name": f"{written(n)}, T_{{1/2}} = {power(T[n] / unit)} {u}", "y": f"100*2^(-t/{T[n]!r})"} for n in names], "lines": [{"at": "50", "name": "половина", "on": "y"}]}
        case "rlc":
            vs = v({"E": "100 В", "R": "10 Ом", "L": "10 мГн", "C": "10 мкФ"})
            R, L, C = (number(vs, k) for k in "RLC")
            w, z = 1 / math.sqrt(L * C), R / 2 * math.sqrt(C / L)
            span = min(6 / (z * w), 40 * 2 * math.pi / w) if z < 1 else 6 / (w * (z - math.sqrt(z * z - 1)))
            how = "колебательный" if z < .999 else "критический" if z < 1.001 else "апериодический"
            return {"title": f"Переходный процесс в RLC-цепи: {how}", "x": seconds_axis(span), "y": "u_C(t), В", "span": ["0", f"{span:.2g}"], "values": vs, "facts": [f"f_0 = {points.eng(w / 2 / math.pi, 'Гц')}", f"ζ = {z:.3g}"],
                    "equations": {"i": "(E - R*i - u)/L", "u": "i/C"}, "curves": [{"name": "u_C(t)", "y": "u"}, {"name": "i(t)", "y": "i", "axis": "i(t), А"}], "lines": [{"at": "E", "name": "E", "on": "y"}]}
        case "rc" | "rc_discharge":
            vs = v({"E": "12 В", "R": "1 кОм", "C": "100 мкФ"})
            tau = number(vs, "R") * number(vs, "C")
            out_ = name == "rc_discharge"
            return {"title": "Разряд конденсатора через резистор" if out_ else "Заряд конденсатора через резистор", "x": seconds_axis(6 * tau), "y": "u_C(t), В", "span": ["0", f"{6 * tau:.2g}"], "values": vs, "facts": [f"τ = {points.eng(tau, 'с')}"],
                    "curves": [{"name": "u_C(t)", "y": "E*exp(-t/(R*C))" if out_ else "E*(1 - exp(-t/(R*C)))"}, {"name": "i(t)", "y": ("-" if out_ else "") + "E/R*exp(-t/(R*C))", "axis": "i(t), мА" if number(vs, "E") / number(vs, "R") < 1 else "i(t), А"}], "lines": [*([] if out_ else [{"at": "E", "name": "E", "on": "y"}]), {"at": repr(tau), "name": "τ", "on": "x"}]}
        case "filter":
            vs = v({"R": "1 кОм", "C": "100 нФ", **({"L": ""} if values.get("L") else {})})
            R, C = number(vs, "R"), number(vs, "C")
            f = 1 / (2 * math.pi * (math.sqrt(number(vs, "L") * C) if "L" in vs else R * C))
            h = "1/(1 + j*2*pi*f*R*C" + (" - (2*pi*f)^2*L*C" if "L" in vs else "") + ")"
            low = math.floor(math.log10(f)) - 2
            return {"title": "Частотная характеристика " + ("LC-фильтра" if "L" in vs else "RC-фильтра"), "var": "f", "x": "f, Гц", "y": "|H|, дБ", "log": "x", "span": [f"1e{low}", f"1e{low + 5}"], "values": vs, "facts": [f"f_0 = {points.eng(f, 'Гц')}"],
                    "curves": [{"name": "|H|", "y": f"db({h})"}, {"name": "arg H", "y": f"phase({h})", "axis": "φ, °"}], "lines": [{"at": repr(f), "name": "f_0", "on": "x"}]}
        case "rectifier":
            vs = v({"U": "400 В", "f": "50 Гц"})
            phase = [f"U*sqrt(2/3)*sin(2*pi*f*t - {2 * n}*pi/3)" for n in range(3)]
            return {"title": "Трёхфазный мостовой выпрямитель", "x": seconds_axis(1 / number(vs, "f")), "y": "u(t), В", "span": ["0", "1/f"], "values": vs, "hidden": ["U"], "facts": [f"T = {points.eng(1 / number(vs, 'f'), 'с')}", voltages(vs), f"U_d = {points.eng(number(vs, 'U') * 3 * math.sqrt(2) / math.pi, 'В')}"],
                    "curves": [*({"name": f"u_{n + 1}(t)", "y": p} for n, p in enumerate(phase)), {"name": "u_d(t)", "y": f"max({', '.join(phase)}) - min({', '.join(phase)})"}], "lines": [{"at": "3*sqrt(2)/pi*U", "name": "U_d", "on": "y"}]}
        case "pwm":
            vs = v({"U": "540 В", "f": "50 Гц", "fc": "1 кГц", "m": "0.8"})
            if number(vs, "fc") / number(vs, "f") > 100:
                raise Wrong("fc больше ста раз выше f: импульсы сольются, возьми fc меньше")
            tri, ref = "tri(2*pi*fc*t)", "m*sin(2*pi*f*t)"
            return {"title": "Синусоидальная ШИМ", "x": seconds_axis(1 / number(vs, "f")), "y": "Управление", "span": ["0", "1/f"], "values": vs,
                    "curves": [{"name": "Несущая", "y": tri}, {"name": "Задание", "y": ref}, {"name": "u(t)", "y": f"U/2*where({ref} > {tri}, 1, -1)", "axis": "u(t), В"}, {"name": "Первая гармоника", "y": f"U/2*{ref}", "axis": "u(t), В"}]}
    raise Wrong(f"рецепта {name} нет")


# --- the form

KEYS = "recipe change title x y var from to log values curves equations start lines isotopes remove".split()
bare = lambda t: re.sub(r"\W", "", str(t or "")).casefold()


def listed(given, key, kind):
    """What a mind means when it does not keep to the form."""
    v = given.get(key)
    if isinstance(v, str) and v.strip()[:1] in "[{":
        try:
            v = json.loads(v)
        except ValueError:
            pass
    if kind is dict:
        return {str(k): str(x) for k, x in v.items() if x is not None} if isinstance(v, dict) else {}
    return v if isinstance(v, list) else [v] if v else []


def letters(name):
    """A name as it can stand in a formula: T₀ is T0."""
    name = unicodedata.normalize("NFKC", "".join(points.SIGNS.get(c, c) if c in "₀₁₂₃₄₅₆₇₈₉" else c for c in str(name).strip()))
    if not name.isidentifier():
        raise Wrong(f"имя {name[:30]} не годится для формулы: бери буквы, например T_0")
    return name


def cleaned(given):
    out = {k: given[k] for k in KEYS if given.get(k) not in (None, "", [], {})}
    for k in ("values", "equations", "start"):
        if k in out:
            out[k] = listed(given, k, dict)
    out |= {k: listed(given, k, list) for k in ("curves", "lines", "isotopes", "remove") if k in out}
    curves = []
    for c in out.get("curves", []):
        c = dict(c) if isinstance(c, dict) else {"y": str(c)}
        if isinstance(c.get("y"), str) and (m := re.match(r"\s*([^=<>!?]{1,30}?)\s*=(?!=)\s*(.+)", c["y"], re.S)):
            c = {**c, "name": c.get("name") or m[1], "y": m[2]}
        if c.get("points") or str(c.get("y") or "").strip():
            curves.append(c)
    if "curves" in out:
        out["curves"] = curves
    for k in ("values", "equations", "start"):
        if k in out:
            out[k] = {letters(n): x for n, x in out[k].items()}
    if "values" in out and (out.get("recipe") in ("three_phase", "rectifier") or given.get("change") and not curves):
        out["values"] = line_voltage(out["values"])
    if "lines" in out:
        out["lines"] = [x if isinstance(x, dict) else {"at": x} for x in out["lines"]]
        for x in out["lines"]:
            if m := re.match(r"\s*([^=]{1,30}?)\s*=\s*(.+)", str(x.get("at") or "")):  # «τ = 103 ms»
                x |= {"name": x.get("name") or m[1], "at": m[2]}
    return out


def merged(old, new):
    """The last form with what is to be changed."""
    out = {**old, **{k: v for k, v in new.items() if k not in ("change", "remove", "values", "curves", "start", "equations", "lines")}}
    for k in ("values", "start", "equations"):
        if k in old or k in new:
            out[k] = {**old.get(k, {}), **new.get(k, {})}
    for k, of in (("curves", "name"), ("lines", "name")):
        if k in old or k in new:
            fresh = {bare(c.get(of)): c for c in new.get(k, []) if bare(c.get(of))}
            out[k] = [{**c, **fresh.pop(bare(c.get(of)))} if bare(c.get(of)) in fresh else c for c in old.get(k, [])]
            out[k] += [c for c in new.get(k, []) if not bare(c.get(of)) or bare(c.get(of)) in fresh]
    gone = {bare(n) for n in [*old.get("remove", []), *new.get("remove", [])]} - {bare(c.get("name")) for c in new.get("curves", [])}
    return {**out, **({"remove": sorted(gone)} if gone else {})}


GREEK = dict(zip("αβγδεζηθκλμνξρστφχψωΔΩΦ", "alpha beta gamma delta epsilon zeta eta theta kappa lambda mu nu xi rho sigma tau phi chi psi omega Delta Omega Phi".split()))
LONG = {name: letter for letter, name in GREEK.items() if name not in ("nu", "mu", "xi", "chi", "eta", "psi", "rho")}  # the others may be words or somebody's names
ALIKE = str.maketrans("АВЕКМНОРСТХасеорху", "ABEKMHOPCTXaceopxy")  # Russian letters that look like Latin ones


def spelled(form):
    """She writes τ among the values and tau in the formula, or a Russian Т and a Latin T: the formula gets the name that has a value."""
    way = lambda n: "".join(GREEK.get(c, c) for c in unicodedata.normalize("NFKC", n)).translate(ALIKE)
    known = {**form.get("values", {}), **form.get("start", {}), **form.get("equations", {}), str(form.get("var") or "t"): 0}
    names = {way(n): n for n in known}
    fix = lambda t: re.sub(r"[^\W\d]\w*", lambda m: m[0] if m[0] in known else names.get(way(m[0]), m[0]), t) if isinstance(t, str) else t
    out = {**form, **{k: fix(form[k]) for k in ("from", "to") if k in form}, **{k: {n: fix(x) for n, x in form[k].items()} for k in ("equations", "start") if k in form}}
    return {**out, **{k: [{**c, f: fix(c[f])} if f in c else c for c in form[k]] for k, f in (("curves", "y"), ("lines", "at")) if k in form}}


def strays(given, board):
    """The numbers of a plot that contradict the board it belongs to: "τ = 40 мин", or None. board: all numbers written there."""
    for name, v in given.get("values", {}).items() if len(board) > 2 else ():
        n = re.match(r"\s*(\d+(?:[.,]\d+)?)", str(v))
        if GREEK.get(name, name) == "tau" and n and not any(math.isclose(float(n[1].replace(",", ".")) * k, b, rel_tol=.02) for b in board for k in (1, 60, 1 / 60, 1000, 1 / 1000)):
            return f"{name} = {v}"


def signs(text):
    """tau -> τ, for people."""
    return re.sub(r"(?<![^\W_])(?:" + "|".join(LONG) + r")(?![^\W\d_])", lambda m: LONG[m[0]], text)


def full(given):
    """The form with the recipe filled in."""
    form = dict(given)
    if given.get("recipe"):
        ready_ = recipe(given["recipe"], given.get("values", {}), given.get("isotopes", ()))
        ready_["curves"] = [{**c, "ours": True} for c in ready_["curves"]]
        form = merged(ready_, {**{k: v for k, v in given.items() if k != "remove"}, "values": {k: v for k, v in given.get("values", {}).items() if k not in ready_.get("values", {})}})
    gone = set(given.get("remove", []))
    form["curves"] = [c for c in form.get("curves", []) if not {bare(c.get("name"))} & gone]
    return spelled(form)


def unit(label):
    """"u(t), kV" -> kV."""
    m = re.search(r"(?:,\s*|\[|\()([^\s,\[\]()]+)[\])]?\s*$", str(label))
    return m[1] if m else ""


def beside(text, var):
    """The names that stand with var inside the same brackets, for every place where var is: exp(-t/tau) gives [{"tau"}]."""
    try:
        tree = ast.parse(points.tidy(str(text)), mode="eval").body
    except (SyntaxError, ValueError, RecursionError):
        return []  # points.py will tell her
    out = []

    def go(n):
        """The names here outside of inner calls."""
        if isinstance(n, ast.Call):
            for x in n.args:
                if var in (names := go(x)) and getattr(n.func, "id", "") != "table":  # points.py looks at tables
                    out.append(names - {var})
            return set()
        return {n.id} if isinstance(n, ast.Name) else set().union(*map(go, ast.iter_child_nodes(n)))
    if var in (names := go(tree)):
        out.append(names - {var})
    return out


def sensible(form, var, k, main):
    """What a mind easily gets wrong and would then praise: numbers in the units of the axis where SI units are meant, and units converted by hand."""
    values, equations = form.get("values", {}), {} if form.get("recipe") else form.get("equations", {})
    united = {n for n, v in values.items() if not re.fullmatch(r"\s*[-+−]?[\d.,]+(?:[eE][-+]?\d+)?\s*", v)}
    theirs = [c for c in form["curves"] if not c.get("points") and not c.get("ours")]
    if k != 1:
        places = [(c.get("y"), names, united | set(form.get("equations", {}))) for c in theirs for names in beside(c.get("y"), var)]
        for text, names, enough in places + [(t, set(re.findall(r"[^\W\d]\w*", t)), united) for t in equations.values()]:  # in an equation the time is hidden in the derivative
            if not names & enough:
                bare_ = sorted(names & set(values))
                raise Wrong(f"у числа {bare_[0]} нет единицы: {var} в формуле в единицах СИ, поэтому напиши в values число с единицей, например «8 мин» или «10 ms»" if bare_ else
                            f"в формуле {str(text)[:60]} рядом с {var} одни числа, и неясно, в чём они: {var} здесь в единицах СИ, а не в единицах оси. Положи число с единицей в values и напиши формулу буквами, например values tau = «100 ms» и exp(-t/tau)")
    for c in theirs:
        if values and (k != 1 or points.scale(unit(c.get("axis") or main)) != 1) and re.search(r"(?<![\w.])(?:1000(?:000)?|1e-?[369]|10\s*(?:\^|\*\*)\s*\(?-?[369]\)?)(?![\w.])", str(c.get("y", ""))):
            raise Wrong(f"в формуле {str(c['y'])[:80]} ты пересчитываешь единицы сама. Не надо: оставь чистую формулу в единицах СИ, а для «мА» или «кВ» хватит подписи оси")


OWN = {"u": "u(t), В", "v": "u(t), В", "i": "i(t), А", "p": "p(t), Вт"}


def apart(curves, main):
    """A current is never drawn on the axis of a voltage: it gets one of its own."""
    letter = lambda t: (m[1].lower().replace("v", "u") if (m := re.match(r"\s*([uviUVIpP])(?![^\W\d_])", str(t or ""))) else None)
    return [{**c, "axis": OWN[letter(c.get("name"))]} if not c.get("axis") and letter(main) and letter(c.get("name")) not in (None, letter(main)) else c for c in curves]


def shorter(label, values):
    """(How many times smaller the numbers get, the label that says so): 5000000000 years is 5 of "10^{9} years"."""
    most = max((abs(v) for v in values if v is not None), default=0)
    if not most or .001 <= most < 1e5:
        return 1, label
    n = 3 * math.floor(math.log10(most) / 3)
    u = unit(label)
    return 10.0**n, (label[:label.rindex(u)] + f"10^{{{n}}} {u}" + label[label.rindex(u) + len(u):]) if u else f"{label}, 10^{{{n}}}"


def drawing(form):
    """All that is to be drawn, calculated: {"title", "under", "x", "log", "span", "values", "panels": [{"y", "curves", "lines"}]}."""
    curves = form["curves"]
    if not curves and form.get("equations"):
        curves = [{"name": k, "y": k} for k in form["equations"]]
    if not curves:
        raise Wrong("нет ни одной кривой: заполни curves или возьми recipe")
    if len(curves) > CURVES:
        raise Wrong(f"кривых больше {CURVES}, это уже не прочесть")
    if not form.get("title") or not form.get("x"):
        raise Wrong("нужны title и подпись оси x с единицей")
    x, log = str(form["x"]), str(form.get("log") or "")
    k, var = points.scale(unit(x)), str(form.get("var") or "").strip()
    if not var:
        first = re.match(r"\s*([^\W\d_])(?![^\W_])", x)
        var = first[1] if first else "t"
    main = str(form.get("y") or curves[0].get("axis") or curves[0].get("name") or "y")
    curves = apart(curves, main)
    sensible({**form, "curves": curves}, var, k, main)
    measured = [p for c in curves for p in c.get("points") or []]
    for p in measured:
        if not (isinstance(p, (list, tuple)) and len(p) == 2 and all(isinstance(n, (int, float)) and math.isfinite(n) for n in p)):
            raise Wrong("points: список пар чисел [x, y]")
    ends = list(form.get("span") or ([repr(f(p[0] for p in measured) * k) for f in (min, max)] if measured else ["0", ""]))
    for n, key in enumerate(("from", "to")):
        if key in form:
            t = str(form[key])
            plain = re.fullmatch(r"\s*[-+−]?\d+(?:[.,]\d+)?(?:[eE][-+]?\d+)?\s*", t)
            q = points.quantity(t)
            ends[n] = t if q is None else repr(q * k if plain or bare(t).endswith(bare(unit(x))) and not unit(x) in points.SPECIAL and k == 1 else q)
    if not ends[1]:
        raise Wrong("нужен конец оси x: to")
    lines = [l for l in form.get("lines", []) if isinstance(l, dict) and l.get("at") not in (None, "")][:LINES]
    at = [q if (q := points.quantity(l["at"])) is not None else None for l in lines]
    asked = {"var": var, "span": ends, "log": "x" in log, "values": form.get("values", {}), "equations": form.get("equations", {}), "start": form.get("start", {}),
             "curves": [{"points": c["points"]} if c.get("points") else {"y": str(c.get("y", "")), **({"x": str(c["x"])} if c.get("x") else {})} for c in curves], "lines": [repr(a) if a is not None else str(l["at"]) for l, a in zip(lines, at)]}
    try:
        r = subprocess.run([sys.executable, "-I", "-B", str(HERE / "points.py")], input=json.dumps(asked), capture_output=True, text=True, timeout=PATIENCE, env={"OPENBLAS_NUM_THREADS": "1", "PATH": "/usr/bin"})
        got = json.loads(r.stdout)
    except (subprocess.TimeoutExpired, ValueError):
        raise Wrong("слишком долго или слишком трудно считать") from None
    if "error" in got:
        raise Wrong(got["error"])
    panels, xs_moved = [], any(c.get("x") for c in curves)
    for c, (xs, ys) in zip(curves, got["curves"]):
        label = str(c.get("axis") or main)
        p = next((p for p in panels if bare(p["y"]) == bare(label)), None)
        if not p:
            panels.append(p := {"y": label, "curves": [], "lines": []})
        ky, kx = (1, 1) if c.get("points") else (points.scale(unit(label)), k)
        name = signs(str(c.get("name") or c.get("y") or label))[:60]
        p["curves"].append({"name": name, "style": ("bars" if c.get("style") == "bars" else "points") if c.get("points") else "line" if c.get("style") == "bars" else c.get("style") or "line", "formula": str(c.get("y") or ""), "xs": [None if v is None else v / kx for v in xs], "ys": [None if v is None else v / ky for v in ys]})
    if len(panels) > PANELS:
        raise Wrong(f"разных осей y больше {PANELS}")
    for l, v in zip(lines, got["lines"]):
        if l.get("on") == "x":
            for n, p in enumerate(panels):
                p["lines"].append({"on": "x", "at": v / k, "name": str(l.get("name") or "") if not n else ""})
        else:
            p = next((p for p in panels if l.get("axis") and bare(p["y"]) == bare(l["axis"])), panels[0])
            p["lines"].append({"on": "y", "at": v / points.scale(unit(p["y"])), "name": str(l.get("name") or "")})
    under = [f"{n} = {str(form['values'][n]).strip() if points.quantity(form['values'][n]) is not None else format(v, '.4g')}" for n, v in got["values"].items() if n not in form.get("hidden", ())] + form.get("facts", [])
    wide = [v / k for v in got["span"]]
    if xs_moved:
        all_x = [v for p in panels for c in p["curves"] for v in c["xs"] if v is not None]
        wide = [min(all_x), max(all_x)]
        wide = [wide[0] - .04 * (wide[1] - wide[0]), wide[1] + .04 * (wide[1] - wide[0])]
    under = re.sub(r"\bu(?=[FHAVsW]\b)", "µ", ",  ".join(under)).replace("Ohm", "Ω")[:150]
    under = signs(under)
    if any(c["style"] == "bars" for p in panels for c in p["curves"]) and "x" not in log:  # none of them on the frame
        wide = [wide[0] - .04 * (wide[1] - wide[0]), wide[1] + .04 * (wide[1] - wide[0])]
    if "x" not in log:
        n, x = shorter(x, wide)
        wide = [v / n for v in wide]
        for p in panels:
            for c in p["curves"]:
                c["xs"] = [v if v is None else v / n for v in c["xs"]]
            for l in p["lines"]:
                l["at"] /= n if l["on"] == "x" else 1
    for p in panels if "y" not in log else []:
        n, p["y"] = shorter(p["y"], [v for c in p["curves"] for v in c["ys"]])
        for c in p["curves"]:
            c["ys"] = [v if v is None else v / n for v in c["ys"]]
        for l in p["lines"]:
            l["at"] /= n if l["on"] == "y" else 1
    return {"title": str(form["title"])[:110], "under": under, "x": x[:60], "log": log, "span": wide, "panels": panels}


# --- gnuplot

def rich(text):
    """A text of somebody else for gnuplot: x_1, x^{2} and nothing more. It goes into single quotes, where nothing is ever executed."""
    out, text = "", " ".join(re.sub(r"[\x00-\x1f\x7f]", " ", str(text)).split())
    for m in re.finditer(r"([_^])(?:\{([^{}]*)\}|([-+−]?[^\W_]+))|(.)", text):
        if m[1]:
            inside = m[2] if m[2] is not None else m[3]
            out += m[1] + "{" + re.sub(r"[\\{}^_@&~]", "", inside) + "}"
        else:
            out += "\\" + m[4] if m[4] in "\\{}^_@&~" else m[4]
    return "'" + out.replace("'", "''") + "'"


def flat(text):
    """The same as plain words: for a label in the world."""
    return re.sub(r"[_^]\{([^{}]*)\}", r"\1", str(text)).replace("_", "").replace("^", "")


def reach(panel, log):
    """From where to where the y axis goes."""
    ys = [v for c in panel["curves"] for v in c["ys"] if v is not None and (v > 0 or not log)] + [l["at"] for l in panel["lines"] if l["on"] == "y"]
    if not log and any(c["style"] == "bars" for c in panel["curves"]):
        ys.append(0)
    if not ys:
        raise Wrong("на логарифмической оси нет положительных значений")
    a, b = min(ys), max(ys)
    if log:
        return a / 1.5, b * 1.5
    if b - a <= 1e-9 * max(abs(a), abs(b), 1e-300):
        d = abs(a) * .5 or 1
        return a - d, b + d
    d = b - a
    return (0 if 0 <= a < .35 * b else a - .07 * d), (0 if b <= 0 and -b < .35 * -a and a < 0 else b + .07 * d)


def script(d, name):
    """(The gnuplot script, how high the picture is)."""
    panels, many = d["panels"], len(d["panels"])
    rows = [math.ceil(sum(len(flat(c["name"])) * LETTER + 110 for c in p["curves"]) / (WIDTH * .82)) if len(p["curves"]) > 1 else 0 for p in panels]
    top, bottom, field, gap = 118 if d["under"] else 84, 108, {1: 720, 2: 470, 3: 360}[many], 26
    high = top + bottom + sum(field + r * 38 + gap for r in rows)
    out = [f"# gnuplot {name}.gp", f"set terminal pngcairo size {WIDTH},{high} enhanced font 'DejaVu Sans,{FONT}' background '#ffffff'", f"set output '{name}.png'", "set encoding utf8", "set style textbox opaque fillcolor '#ffffff' noborder margins .3,.3", "set multiplot",
           f"set border 31 lc rgb '{SOFT}' lw 1.2", "set grid xtics ytics mxtics mytics lt 1 lc rgb '#c4c4c4' lw 1.1, lt 1 lc rgb '#e6e6e6' lw .8", f"set tics textcolor rgb '{INK}'", "set mxtics", "set mytics",
           f"set label 1 {rich(d['title'])} at screen .5,{1 - 42 / high:.4f} center font 'DejaVu Sans Bold,{FONT + 5}' textcolor rgb '{INK}'"]
    if d["under"]:
        out.append(f"set label 2 {rich(d['under'])} at screen .5,{1 - 88 / high:.4f} center font 'DejaVu Sans,{FONT - 3}' textcolor rgb '{SOFT}'")
    out += ["set logscale x", "set mxtics 10", "set format x '10^{%T}'"] if "x" in d["log"] else []
    out += [f"set xrange [{d['span'][0]!r}:{d['span'][1]!r}]"]
    y, index, hue = top, 0, 0
    for n, (p, r) in enumerate(zip(panels, rows)):
        log = "y" in d["log"] and n == 0
        a, b = reach(p, log)
        y += gap + r * 38
        out += ["", f"set tmargin at screen {1 - y / high:.4f}", f"set bmargin at screen {1 - (y + field) / high:.4f}", "set lmargin at screen .105", "set rmargin at screen .965"]
        y += field
        out += [f"set label 3 {rich(p['y'][:60])} at screen .02,{1 - (y - field / 2) / high:.4f} center rotate by 90 textcolor rgb '{INK}'", f"set yrange [{a!r}:{b!r}]", *(["set logscale y", "set mytics 10", "set format y '10^{%T}'"] if log else ["unset logscale y", "set mytics", "set format y '%g'"]),
                "set ytics 45" if unit(p["y"]) in ("°", "deg") and 60 < b - a < 500 else "set ytics autofreq", *([f"set label 4 {rich(d['x'])} at screen .535,{28 / high:.4f} center textcolor rgb '{INK}'"] if n == many - 1 else []), *(["set format x ''"] if n == 0 and many > 1 else []), *(["set format x '10^{%T}'" if "x" in d["log"] else "set format x '%g'"] if n == many - 1 else []),
                f"set key at graph 1,{1 + 8 / field:.4f} right bottom horizontal Left reverse samplen 2.2 spacing 1.15 textcolor rgb '{INK}'" if r else "unset key", "unset arrow"]
        if not log and a < 0 < b:
            out.append(f"set arrow from graph 0,first 0 to graph 1,first 0 nohead back lc rgb '{SOFT}' lw 1.4")
        for m, l in enumerate(p["lines"]):
            v, tag = f"{l['at']!r}", 10 + 10 * n + m
            if l["on"] == "y":
                out.append(f"set arrow from graph 0,first {v} to graph 1,first {v} nohead front dt (10,7) lc rgb '{SOFT}' lw 2")
                where = f"at graph 1.006,first {v} left" if len(flat(l["name"])) < 4 else f"at graph .99,first {v} right offset 0,.75"  # a short name fits beside the frame
                out += [f"set label {tag} {rich(l['name'][:40])} {where} front boxed textcolor rgb '{INK}'"] if l["name"] else []
            elif d["span"][0] <= l["at"] <= d["span"][1]:
                out.append(f"set arrow from first {v},graph 0 to first {v},graph 1 nohead front dt (10,7) lc rgb '{SOFT}' lw 2")
                out += [f"set label {tag} {rich(l['name'][:40])} at first {v},graph .05 left offset .6,0 front boxed textcolor rgb '{INK}'"] if l["name"] else []
        parts = []
        for c in p["curves"]:
            colour = INK if c["style"] == "limit" else COLOURS[hue % len(COLOURS)]
            hue += c["style"] != "limit"
            how = {"dashed": "with lines dt (12,6) lw 3.2", "limit": "with lines dt (12,6) lw 2.6", "points": "with linespoints pt 7 ps 1.5 lw 2", "bars": "with impulses lw 12"}.get(c["style"], "with lines lw 3.2")
            parts.append(f"'{name}.dat' index {index} using 1:2 {how} lc rgb '{colour}' title {rich(c['name'])}")
            index += 1
        out += ["plot " + ", \\\n     ".join(parts), "unset label"]
    return "\n".join([*out, "unset multiplot", ""]), high


def data(d):
    """The points as gnuplot reads them: a block for every curve."""
    show = lambda v: "NaN" if v is None else f"{v:.8g}"
    line = lambda t: " ".join(str(t).split())
    return "\n\n\n".join(f"# {line(c['name'])}: {line(d['x'])} | {line(p['y'])}\n" + "\n".join(f"{show(x)} {show(y)}" for x, y in zip(c["xs"], c["ys"])) for p in d["panels"] for c in p["curves"]) + "\n"


def paint(d, folder, name):
    """Draw it. Returns the picture. gnuplot sees its own program files and the one folder, and no network."""
    text, _ = script(d, name)
    (folder / f"{name}.gp").write_text(text)
    (folder / f"{name}.dat").write_text(data(d))
    inside = ["bwrap", "--unshare-all", "--die-with-parent", "--clearenv", "--setenv", "HOME", "/tmp", "--setenv", "PATH", "/usr/bin", "--setenv", "LC_ALL", "C.UTF-8", "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib", "/lib64",
              "--ro-bind", "/etc/fonts", "/etc/fonts", "--ro-bind-try", "/var/cache/fontconfig", "/var/cache/fontconfig", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--bind", str(folder), "/plot", "--chdir", "/plot", "gnuplot", f"{name}.gp"]
    r = subprocess.run(inside, capture_output=True, text=True, timeout=30)
    picture = folder / f"{name}.png"
    if r.returncode or not picture.exists() or not picture.stat().st_size:
        raise RuntimeError(f"gnuplot: {r.stderr[-300:]}")
    return picture


def size(file):
    """(width, height) of a PNG."""
    b = file.read_bytes()[:24]
    return int.from_bytes(b[16:20]), int.from_bytes(b[20:24])


def told(d):
    """What she knows about her plot."""
    out = []
    near = lambda v, ys: 0.0 if abs(v) < 1e-6 * max(map(abs, ys)) else v
    for p in d["panels"]:
        for c in p["curves"]:
            xs, ys = zip(*((x, v) for x, v in zip(c["xs"], c["ys"]) if v is not None))
            out.append(f"{c['name']}" + (f" = {c['formula'][:120]}" if c["formula"] and c["formula"] != c["name"] else "") + f" [{p['y']}]: от {near(min(ys), ys):.4g} до {near(max(ys), ys):.4g}, при {xs[len(xs) // 2]:.4g} это {near(ys[len(ys) // 2], ys):.4g}, при {xs[-1]:.4g} это {near(ys[-1], ys):.4g}")
    return f"«{flat(d['title'])}». {d['under'] + '. ' if d['under'] else ''}Ось {d['x']}: от {d['span'][0]:.4g} до {d['span'][1]:.4g}. Кривые: " + "; ".join(out)


class Plots:
    """The plots of one character."""

    def __init__(self, home):
        self.folder, self.at, self.shows = pathlib.Path(home) / "plots", 0, ""  # at: when the last one was drawn; shows: told() of it

    def last(self):
        try:
            return json.loads(max(self.folder.glob("*.json")).read_text())
        except (OSError, ValueError):
            return None

    def fresh(self):
        return time.time() - self.at < FRESH

    def doubted(self, text):
        """For the prompt, when somebody says that something is wrong with her last plot: its real numbers, so that she looks before she agrees."""
        if not (self.shows and self.fresh() and DOUBTS.search(text)):
            return ""
        return (f"\n\n## Человек сомневается в твоём графике\nВот что на нём: {self.shows}.\nЭти числа посчитала программа по формулам, а не ты в уме. Сравни их со словами человека. "
                "Подумай, с какой соседней величиной он мог спутать (действующее и амплитудное, фазное и линейное). Число верно: на округление не ссылайся и ничего не перерисовывай. "
                "Неверны исходные данные, или человек хочет другую величину: исправь график.\n")

    def draw(self, given, words=""):
        """(What is drawn, its picture, whether it is the last one changed). words: what the person said."""
        given = cleaned(given)
        if words and given.get("isotopes"):  # "uranium" is all of it that matters, not only the one that comes to her mind
            given["isotopes"] = [m[1] if (m := re.fullmatch(r"([A-Z][a-z]?)-?(\d+)m?", str(n).strip())) and m[1] in KNOWN and m[2] not in words else n for n in given["isotopes"]]
        change = given.pop("change", False) in (True, "true", "True")
        if change:
            if not (old := self.last()):
                raise Wrong("менять нечего, графиков ещё нет: заполни форму целиком")
            given = merged(old, given)
        d = drawing(full(given))
        self.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        name = f"{datetime.datetime.now():%Y-%m-%d_%H%M%S_%f}"[:-3]
        with tempfile.TemporaryDirectory(prefix="soulkit_plot_") as t:
            picture = paint(d, pathlib.Path(t), name)
            for f in (picture, picture.with_suffix(".gp"), picture.with_suffix(".dat")):
                shutil.copyfile(f, self.folder / f.name)
        (self.folder / f"{name}.json").write_text(json.dumps(given, ensure_ascii=False, indent=1))
        for f in self.folder.glob(name + ".*"):
            os.chmod(f, 0o600)
        self.at, self.shows = time.time(), told(d)
        return d, self.folder / f"{name}.png", change

    def use(self, given, secret, hang, words=""):
        """What her mind reads. hang(picture, title, change) shows it in the world."""
        if secret:
            return "Ничего не начерчено: это тайный разговор, а график увидели бы все. Скажи об этом."
        try:
            d, picture, change = self.draw(given, words)
        except Wrong as e:
            return f"Ошибка, ничего не начерчено: {e}. Исправь форму и вызови инструмент ещё раз."
        except (OSError, RuntimeError, subprocess.SubprocessError, TypeError, ValueError, KeyError, AttributeError) as e:
            print("график не вышел:", repr(e)[:400], flush=True)
            return "Ошибка: начертить не получилось. Скажи об этом честно."
        hang(picture, flat(d["title"]), change)
        print("график:", flat(d["title"]), "→", picture.name, flush=True)
        return ("Готово, график появляется рядом с тобой: " + told(d) + ".\nСначала проверь числа: похожи ли крайние значения на правду? Если нет, исправь формулу с change=true. Потом скажи о нём одно-три коротких предложения: что на нём видно интересного. Чисел, которых здесь нет, не называй; формулы вслух не читай. Больше инструмент не вызывай, если график такой, как просили.")
