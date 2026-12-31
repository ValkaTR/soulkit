"""The inside of her plots, a program of its own: reads a form as JSON, writes the points of the curves. plot.py starts it for every plot and stops it when it takes too long.

NumPy and SciPy do the mathematics. Strangers can tell her what to plot, so a formula is read here and not run as Python: only numbers, names of the form and the functions in F, nothing else exists. Also here: what a unit means, in either language."""
import ast, functools, json, re, resource, sys

SECONDS, MEMORY, LONGEST, POINTS, TERMS = 8, 2 * 2**30, 1500, 4000, 400
SIGNS = {"×": "*", "·": "*", "⋅": "*", "÷": "/", "−": "-", "–": "-", "^": "**", "²": "**2", "³": "**3", "√": "sqrt", "π": "pi", "≤": "<=", "≥": ">=", "≠": "!=", **{c: str(n) for n, c in enumerate("₀₁₂₃₄₅₆₇₈₉")}}
PREFIX = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "μ": 1e-6, "m": 1e-3, "k": 1e3, "M": 1e6, "G": 1e9, "п": 1e-12, "н": 1e-9, "мк": 1e-6, "м": 1e-3, "к": 1e3, "М": 1e6, "Г": 1e9}
BASE = "s|V|A|W|VA|var|Hz|F|H|Ohm|ohm|Ω|Ω|J|N|Pa|eV|T|m|с|В|А|Вт|ВА|вар|Гц|Ф|Гн|Ом|Дж|Н|Па|эВ|Тл|м"
UNIT = re.compile(rf"(мк|[pnuµμmkMGпнмкМГ])({BASE})")
YEAR = 31556926
SPECIAL = {"cm": 1e-2, "см": 1e-2, **{w: k for k, ws in ((60, "min minutes minute мин минуты минут"), (3600, "h hour hours hr ч час часы часов часа"), (86400, "d day days д сут дн день дни дней дня"), (YEAR, "y yr year years a лет год годы года г")) for w in ws.split()}}


class Wrong(Exception):
    pass


def scale(unit):
    """How many of the unit without its prefix make one: ms is 0.001, a minute 60. What is no such unit counts as itself."""
    unit = (unit or "").strip()
    if unit in SPECIAL:
        return float(SPECIAL[unit])
    return PREFIX[m[1]] if not re.fullmatch(BASE, unit) and (m := UNIT.fullmatch(unit)) else 1.0


def quantity(text):
    """"10 mH" as 0.01; None if it is no number with a unit."""
    m = re.fullmatch(r"\s*([-+−]?\d+(?:[.,]\d+)?(?:[eE][-+]?\d+)?)(?:\s*([^\W\d_]+|%|°[CFС]?)|\s+(?!pi\b)((?:1/)?[^\W\d_][\w/·*^²³⁻()°-]*))?\s*", str(text))
    if not m:
        return None
    n, unit = float(m[1].replace(",", ".").replace("−", "-")), m[2] or ""
    if unit in ("pi", "e", "j"):  # 2pi is a formula
        return None
    if unit in ("k", "M", "G", "n", "u", "p", "µ", "μ", "к", "мк"):  # 10k, 100n
        return n * PREFIX[unit]
    return n * scale(unit)


def eng(v, unit):
    """0.005 s as "5 ms"."""
    ru = bool(re.search("[а-яё]", unit, re.I))
    for prefix, k in (("Г" if ru else "G", 1e9), ("М" if ru else "M", 1e6), ("к" if ru else "k", 1e3), ("", 1), ("м" if ru else "m", 1e-3), ("мк" if ru else "µ", 1e-6), ("н" if ru else "n", 1e-9), ("п" if ru else "p", 1e-12)):
        if abs(v) >= k * .9999:
            return f"{v / k:.4g} {prefix}{unit}"
    return f"{v:.3g} {unit}"


def tidy(text):
    """School notation as Python: 2x, x^2."""
    for a, b in SIGNS.items():
        text = text.replace(a, b)
    text = re.sub(r"\bif\s*\(", "where(", text.strip())
    return re.sub(r"(?<![\w.])(\d+(?:\.\d+)?)\s*(?=\(|(?![eE][+-]?\d)[^\W\d_])", r"\1*", text)


def functions(np):
    from scipy import special

    def table(x, *a):
        if len(a) < 4 or len(a) % 2:
            raise Wrong("table(x, x0, y0, x1, y1, ...) needs pairs")
        xs, ys = np.array(a[::2], float), np.array(a[1::2], float)
        if (np.diff(xs) < 0).any():
            raise Wrong("in table the x values must grow")
        if np.ndim(x) and 50 * np.max(np.abs(x)) < np.max(np.abs(xs)):
            raise Wrong("the x values in table lie far outside of the axis: they are in SI units like everything in a formula, 10 ms is 0.01")
        return np.interp(x, xs, ys)

    turn = lambda x: np.mod(x, 2 * np.pi) / (2 * np.pi)
    many = lambda f: lambda *a: functools.reduce(f, a)
    whole = lambda f: lambda *a: f(*(np.real(x) for x in a))
    return {"sqrt": lambda x: np.sqrt(x) if np.iscomplexobj(x) else np.where(np.real(x) < 0, np.nan, np.sqrt(np.abs(x))), "cbrt": whole(np.cbrt), "abs": np.abs, "exp": np.exp, "ln": np.log, "log10": np.log10, "log2": np.log2, "db": lambda x: 20 * np.log10(np.abs(x)),
            "sin": np.sin, "cos": np.cos, "tan": np.tan, "asin": np.arcsin, "acos": np.arccos, "atan": np.arctan, "atan2": np.arctan2, "sinh": np.sinh, "cosh": np.cosh, "tanh": np.tanh, "rad": np.deg2rad, "deg": np.rad2deg,
            "arg": lambda x: np.angle(x), "phase": lambda x: np.rad2deg(np.unwrap(np.angle(x))) if np.ndim(x) else np.rad2deg(np.angle(x)), "re": np.real, "im": np.imag,
            "min": many(np.minimum), "max": many(np.maximum), "floor": np.floor, "ceil": np.ceil, "round": np.round, "sign": np.sign, "mod": np.mod,
            "step": lambda x: np.where(np.real(x) >= 0, 1.0, 0.0), "square": lambda x: np.where(turn(x) < .5, 1.0, -1.0), "saw": lambda x: 2 * turn(x) - 1, "tri": lambda x: 2 / np.pi * np.arcsin(np.sin(x)),
            "where": lambda c, a, b: np.where(c, a, b), "table": table, "erf": special.erf, "gamma": special.gamma, "besselj": whole(special.jv), "factorial": lambda x: special.gamma(np.real(x) + 1)}


OPS = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.Mod, ast.USub, ast.UAdd, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Eq, ast.NotEq)


class Formula:
    """A formula that has been looked through and may be calculated again and again."""

    def __init__(self, text, names, F, np):
        text = str(text)
        if len(text) > LONGEST:
            raise Wrong("the formula is too long")
        self.names, self.F, self.np = names, F, np
        try:
            tree = ast.parse(tidy(text), mode="eval").body
        except (SyntaxError, ValueError, RecursionError):
            raise Wrong(f"cannot read the formula {text[:80]!r}: write it like U*sin(2*pi*f*t), without '='") from None
        self.code = compile(ast.fix_missing_locations(ast.Expression(self.go(tree, ()))), "formula", "eval")
        self.space = {"__builtins__": {}, "sum": self.sum, "both": np.logical_and, "either": np.logical_or, **F}

    def sum(self, f, a, b):
        a, b = int(round(float(a))), int(round(float(b)))
        if b - a >= TERMS:
            raise Wrong(f"a sum has at most {TERMS} terms")
        out = 0.0
        for n in range(a, b + 1):
            out = out + f(float(n))
        return out

    def go(self, n, own):
        call = lambda name, *a: ast.Call(ast.Name(name, ast.Load()), list(a), [])
        match n:
            case ast.Constant(value=int() | float() as v) if not isinstance(v, bool):
                try:
                    return ast.Constant(float(v))
                except OverflowError:
                    raise Wrong("a number is too big") from None
            case ast.Name(id=name):
                if name not in self.names and name not in own:
                    raise Wrong(f"unknown name {name}; known: {', '.join(sorted(self.names))}. Give its number in values")
                return ast.Name("v_" + name, ast.Load())
            case ast.UnaryOp(op=op, operand=x) if isinstance(op, OPS):
                return ast.UnaryOp(op, self.go(x, own))
            case ast.BinOp(op=op, left=a, right=b) if isinstance(op, OPS):
                return ast.BinOp(self.go(a, own), op, self.go(b, own))
            case ast.Compare(ops=ops, left=a, comparators=bs) if all(isinstance(o, OPS) for o in ops):
                xs = [self.go(x, own) for x in (a, *bs)]
                out = [ast.Compare(x, [o], [y]) for x, o, y in zip(xs, ops, xs[1:])]
                while len(out) > 1:
                    out = [call("both", *out[:2]), *out[2:]]
                return ast.BinOp(out[0], ast.Mult(), ast.Constant(1.0))
            case ast.BoolOp(op=op, values=xs):
                out = [self.go(x, own) for x in xs]
                while len(out) > 1:
                    out = [call("both" if isinstance(op, ast.And) else "either", *out[:2]), *out[2:]]
                return ast.BinOp(out[0], ast.Mult(), ast.Constant(1.0))
            case ast.Call(func=ast.Name(id="sum"), args=[f, ast.Name(id=k), a, b], keywords=[]):
                return call("sum", ast.Lambda(ast.arguments([], [ast.arg("v_" + k)], None, [], [], None, []), self.go(f, (*own, k))), self.go(a, own), self.go(b, own))
            case ast.Call(func=ast.Name(id=name), args=args, keywords=[]):
                if name == "log":
                    raise Wrong("write ln(x) or log10(x)")
                if name not in self.F:
                    raise Wrong(f"unknown function {name}; there are: {', '.join(self.F)}, sum(f, n, 1, 20)")
                return call(name, *(self.go(a, own) for a in args))
        raise Wrong("this formula cannot be calculated: only numbers, names and functions")

    def __call__(self, space):
        try:
            with self.np.errstate(all="ignore"):
                return eval(self.code, {**self.space, **{"v_" + k: v for k, v in space.items()}})
        except (TypeError, ValueError) as e:
            raise Wrong(f"wrong arguments in a formula ({str(e)[:80]})") from None


def real(y, np):
    y = np.asarray(y)
    if np.iscomplexobj(y):
        if np.nanmax(np.abs(y.imag), initial=0) > 1e-9 * (np.nanmax(np.abs(y.real), initial=0) + 1e-300):
            raise Wrong("the values are complex: write abs(...), phase(...) in degrees, re(...) or im(...)")
        y = y.real
    return y.astype(float)


def gaps(y, np):
    """Where a curve jumps through infinity, like tan, it is broken and not drawn as a line up and down."""
    y = np.where(np.isfinite(y) & (np.abs(y) < 1e150), y, np.nan)
    good = np.abs(y[np.isfinite(y)])
    if len(good) > 10 and (limit := 4 * np.percentile(good, 85)) > 0:
        jump = np.flatnonzero((y[:-1] * y[1:] < 0) & (np.minimum(np.abs(y[:-1]), np.abs(y[1:])) > limit / 4) & (np.maximum(np.abs(y[:-1]), np.abs(y[1:])) > limit))
        if len(jump):
            y[jump] = np.nan
            y[np.abs(y) > limit] = np.nan
    return y


def points(d):
    import numpy as np
    F = functions(np)
    space = {"pi": np.pi, "e": np.e, "j": 1j}
    values = {}
    for name, text in d.get("values", {}).items():
        v = quantity(text)
        if v is None:
            v = complex(Formula(text, space, F, np)(space))
            v = v.real if not v.imag else v
        space[name] = values[name] = v
    number = lambda text: q if (q := quantity(text)) is not None else float(real(Formula(text, space, F, np)(space), np))
    a, b = (number(t) for t in d["span"])
    if not (np.isfinite(a) and np.isfinite(b) and a < b):
        raise Wrong(f"the x axis must grow: from {a:g} to {b:g}")
    if d.get("log") and a <= 0:
        raise Wrong("a logarithmic x axis must begin above zero")
    x, var = np.geomspace(a, b, POINTS) if d.get("log") else np.linspace(a, b, POINTS), d["var"]
    if var in values:
        raise Wrong(f"{var} is the letter of the x axis and cannot be a value too")
    out = {"values": {k: v for k, v in values.items() if isinstance(v, float)}, "span": [a, b], "curves": []}
    now = {**space, var: x}
    if equations := d.get("equations"):
        from scipy.integrate import solve_ivp
        names = list(equations)
        if bad := [n for n in names if n in space or n == var]:
            raise Wrong(f"{bad[0]} is both unknown and given")
        fs = [Formula(equations[n], {**space, var: 0, **dict.fromkeys(names)}, F, np) for n in names]
        start = [number(d.get("start", {}).get(n, 0)) for n in names]
        side = lambda t, s: [float(np.real(f({**space, var: t, **dict(zip(names, s))}))) for f in fs]
        r = solve_ivp(side, (a, b), start, method="LSODA", t_eval=x, rtol=1e-7, atol=1e-9 * max(1e-3, *map(abs, start)), max_step=(b - a) / 200)
        if not r.success or r.y.shape[1] != len(x):
            raise Wrong("the equations have no solution over the whole axis: perhaps it runs to infinity")
        now.update(zip(names, r.y))
    for c in d["curves"]:
        if c.get("points"):
            xs, ys = (np.array(v, float) for v in zip(*c["points"]))
        else:
            ys = gaps(np.broadcast_to(real(Formula(c["y"], now, F, np)(now), np), x.shape).copy(), np)
            xs = np.broadcast_to(real(Formula(c["x"], now, F, np)(now), np), x.shape) if c.get("x") else x
            if not np.isfinite(ys).any():
                raise Wrong(f"the curve {c['y'][:60]!r} has no values here")
        out["curves"].append([[float(f"{v:.8g}") if np.isfinite(v) else None for v in p] for p in (xs, ys)])
    out["lines"] = [number(t) for t in d.get("lines", [])]
    return out


def main():
    resource.setrlimit(resource.RLIMIT_AS, (MEMORY, MEMORY))
    resource.setrlimit(resource.RLIMIT_CPU, (SECONDS, SECONDS))
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
    try:
        out = points(json.load(sys.stdin))
    except Wrong as e:
        out = {"error": str(e)}
    except (MemoryError, OverflowError, RecursionError):
        out = {"error": "too big or too hard to calculate"}
    except Exception as e:
        out = {"error": f"this cannot be calculated ({type(e).__name__})"}
    print(json.dumps(out))


if __name__ == "__main__":
    main()
