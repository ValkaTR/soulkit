"""The inside of her calculator, a program of its own: reads an expression, writes {"result"} or {"error"} as JSON. calculator.py starts it for every sum and stops it when it takes too long.

SymPy does the mathematics. Strangers can tell her what to calculate and SymPy's own reader would run any Python, so the expression is read here: only numbers, single letters and the functions in F, nothing else exists. Everything written here is for her mind, in either language."""
import ast, datetime, json, re, resource, sys

SECONDS, MEMORY, LONGEST, DIGITS = 6, 1500 * 2**20, 500, 30
SIGNS = {"×": "*", "·": "*", "⋅": "*", "÷": "/", "−": "-", "–": "-", "^": "**", "²": "**2", "³": "**3", "√": "sqrt", "π": "pi", "∞": "oo", "≤": "<=", "≥": ">=", "≠": "!=", "\u0445": "x", "\u0443": "y"}


class Wrong(Exception):
    pass


def tidy(text):
    """School notation as Python: 2x, 5!, x^2 = 4."""
    for a, b in SIGNS.items():
        text = text.replace(a, b)
    text = re.sub(r"(?<![<>=!])=(?!=)", "==", text.strip())
    text = re.sub(r"(?<![\w.])(\d+(?:\.\d+)?)\s*(?=\(|(?![eE][+-]?\d)[A-Za-z])", r"\1*", text)
    while (new := re.sub(r"(\b\d+|\b[A-Za-z]\w*(?:\([^()]*\))?|\([^()]*\))!(?!=)", r"factorial(\1)", text)) != text:
        text = new
    return text


def functions(S):
    def whole(*a):
        if not all(x.is_Integer for x in a):
            raise Wrong("this function needs whole numbers")
        return a

    def letter(x):
        if not isinstance(x, S.Symbol):
            raise Wrong("the variable must be a single letter")
        return x

    def log(x, base=None):
        if base is None:
            raise Wrong("write ln(x), log10(x) or log(x, base)")
        return S.log(x, base)

    def rounded(x, n=S.Integer(0)):
        k = S.Integer(10) ** whole(n)[0]
        return S.sign(x) * S.floor(abs(x) * k + S.Rational(1, 2)) / k

    def integrate(f, x, *ab):
        if len(ab) not in (0, 2):
            raise Wrong("integrate(f, x) or integrate(f, x, from, to)")
        return S.integrate(f, (letter(x), *ab))

    def solve(eqs, *of):
        eqs = eqs if isinstance(eqs, list) else [eqs]
        if all(e in (True, False) for e in eqs):
            return "true for every value" if all(eqs) else "no solutions"
        eqs = [e for e in eqs if e is not S.true]
        if S.false in eqs:
            return "no solutions"
        of = [letter(x) for x in of] or sorted(set().union(*(e.free_symbols for e in eqs)), key=str)
        if not of:
            raise Wrong("there is no unknown in this equation")
        if any(isinstance(e, S.core.relational.Relational) and not isinstance(e, S.Eq) for e in eqs):
            return S.reduce_inequalities(eqs, of if len(of) > 1 else of[0])
        if len(eqs) == 1 and S.simplify(eqs[0].lhs - eqs[0].rhs if isinstance(eqs[0], S.Eq) else eqs[0]) == 0:
            return "true for every value"
        try:
            found = S.solve(eqs, of, dict=True)
        except NotImplementedError:
            found = None
        if found and any(e.has(S.sin, S.cos, S.tan) for e in eqs):
            return show(found, S) + "; and the same again in every further period"
        if found:
            return found
        if len(eqs) == len(of) == 1 and found is not None:
            f = eqs[0].lhs - eqs[0].rhs if isinstance(eqs[0], S.Eq) else eqs[0]
            if f.free_symbols == {of[0]} and f.is_polynomial(of[0]):  # these always have roots, but SymPy knows no formula for some
                return [{of[0]: v} for v in S.Poly(f, of[0]).nroots(n=12)]
        if found is not None:
            return "no solutions found"
        if len(eqs) > 1 or len(of) > 1:
            raise Wrong("this system is too hard")
        f, near = eqs[0].lhs - eqs[0].rhs if isinstance(eqs[0], S.Eq) else eqs[0], []
        for start in (0.1, 1, -1, 3, -3, 10, -10, 100, -100):
            try:
                r = S.nsolve(f, of[0], start)
            except (ValueError, ZeroDivisionError, TypeError):
                continue
            if r.is_real and all(abs(r - x) > 1e-9 for x in near):
                near.append(r)
        if not near:
            raise Wrong("no solution found")
        return "found numerically, there may be more: " + "; ".join(f"{of[0]} ≈ {S.N(r, 10)}" for r in sorted(near))

    def day(x):
        try:
            return datetime.date.fromisoformat(x)
        except (TypeError, ValueError):
            raise Wrong('dates are written in quotes, like "2026-12-31"') from None

    def date(a, n):
        d = day(a) + datetime.timedelta(int(whole(n)[0]))
        return f"{d} ({d:%A})"

    def average(*a):
        return sum(a, S.Integer(0)) / len(a)

    return {"sqrt": S.sqrt, "cbrt": S.cbrt, "root": lambda x, n: S.real_root(x, n), "abs": S.Abs, "exp": S.exp, "ln": lambda x: S.log(x), "log": log, "log10": lambda x: S.log(x, 10), "log2": lambda x: S.log(x, 2),
            "sin": S.sin, "cos": S.cos, "tan": S.tan, "asin": S.asin, "acos": S.acos, "atan": S.atan, "sinh": S.sinh, "cosh": S.cosh, "tanh": S.tanh, "rad": S.rad, "deg": S.deg,
            "factorial": S.factorial, "binomial": S.binomial, "gcd": lambda *a: S.gcd(list(whole(*a))), "lcm": lambda *a: S.lcm(list(whole(*a))), "floor": S.floor, "ceil": S.ceiling, "round": rounded, "min": S.Min, "max": S.Max, "average": average,
            "isprime": lambda n: S.isprime(*whole(n)), "primes": lambda n: S.factorint(*whole(n)),
            "solve": solve, "simplify": S.simplify, "expand": S.expand, "factor": S.factor, "diff": lambda f, x, n=S.Integer(1): S.diff(f, letter(x), whole(n)[0]), "integrate": integrate, "limit": lambda f, x, a: S.limit(f, letter(x), a),
            "sum": lambda f, n, a, b: S.summation(f, (letter(n), a, b)), "product": lambda f, n, a, b: S.product(f, (letter(n), a, b)),
            "days": lambda a, b: S.Integer((day(b) - day(a)).days), "date": date}


def read(text, S):
    F, names = functions(S), {"pi": S.pi, "e": S.E, "E": S.E, "I": S.I, "oo": S.oo, "phi": S.GoldenRatio}
    two = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b, ast.Div: lambda a, b: a / b, ast.Pow: lambda a, b: a**b, ast.Mod: lambda a, b: S.Mod(a, b), ast.FloorDiv: lambda a, b: S.floor(a / b)}
    compare = {ast.Eq: S.Eq, ast.NotEq: S.Ne, ast.Lt: S.Lt, ast.LtE: S.Le, ast.Gt: S.Gt, ast.GtE: S.Ge}

    def number(x):
        if not isinstance(x, S.Expr):
            raise Wrong("only numbers and letters can be calculated with")
        return x

    def go(n):
        match n:
            case ast.Constant(value=bool()):
                raise Wrong("not a number")
            case ast.Constant(value=int(v)):
                return S.Integer(v)
            case ast.Constant(value=float()):
                return S.Rational(ast.get_source_segment(text, n).replace("_", ""))  # 0.1 is one tenth, exactly
            case ast.Name(id=name):
                if name in names:
                    return names[name]
                if len(name) == 1:
                    return S.Symbol(name)
                raise Wrong(f"unknown name {name}; variables are single letters")
            case ast.UnaryOp(op=ast.USub(), operand=x):
                return -number(go(x))
            case ast.UnaryOp(op=ast.UAdd(), operand=x):
                return number(go(x))
            case ast.BinOp(op=op, left=a, right=b) if type(op) in two:
                a, b = number(go(a)), number(go(b))
                if isinstance(op, (ast.Div, ast.Mod, ast.FloorDiv)) and b.is_zero:
                    raise Wrong("division by zero")
                return two[type(op)](a, b)
            case ast.Compare(ops=[op], left=a, comparators=[b]) if type(op) in compare:
                return compare[type(op)](number(go(a)), number(go(b)))
            case ast.Call(func=ast.Name(id=name), args=args, keywords=[]):
                if name not in F:
                    raise Wrong(f"unknown function {name}; there are: {', '.join(F)}")
                if name in ("days", "date"):
                    args = [a.value if isinstance(a, ast.Constant) and isinstance(a.value, str) else go(a) for a in args]
                else:
                    args = [go(a) for a in args]
                    if name != "solve" and any(not isinstance(a, S.Expr) for a in args):
                        raise Wrong(f"{name} takes numbers and expressions only")
                try:
                    return F[name](*args)
                except TypeError as e:
                    raise Wrong(f"{name}: wrong arguments") from e
            case ast.List(elts=xs) if xs:
                return [go(x) for x in xs]
            case ast.Tuple():
                raise Wrong("one expression at a time, and a dot in decimals: 2.5")
        raise Wrong("this cannot be calculated")

    try:
        tree = ast.parse(text, mode="eval").body
    except (SyntaxError, ValueError):
        raise Wrong("cannot read this expression; percent is written as /100") from None
    out = go(tree)
    if isinstance(out, S.core.relational.Relational) and out.free_symbols:  # an equation by itself
        out = F["solve"](out)
    return out


def show(x, S):
    """Short enough to be said: exactly, and about how much it is."""
    if x is None or isinstance(x, (str, bool)):
        return str(x).lower() if isinstance(x, bool) else x
    if x in (S.true, S.false):
        return str(x).lower()
    if isinstance(x, list):
        more = ""
        if all(isinstance(y, dict) and len(y) == 1 and not next(iter(y.values())).free_symbols for y in x):  # one unknown: people mostly mean the real ones
            real = [y for y in x if abs(S.im(S.N(next(iter(y.values())), 15))) < 1e-12]
            if real and len(real) < len(x):
                x, more = real, f"; besides, {len(x) - len(real)} complex"
        return " or ".join(show(y, S) for y in x) + more
    if isinstance(x, dict):
        if all(isinstance(k, int) for k in x):
            return " * ".join(f"{k}^{n}" if n > 1 else str(k) for k, n in x.items())
        return ", ".join(f"{k} = {show(v, S)}" for k, v in x.items())
    if x is S.zoo or x is S.nan or x.has(S.zoo, S.nan):
        raise Wrong("undefined, like a division by zero")
    if x in (S.oo, -S.oo):
        return "infinity" if x is S.oo else "minus infinity"
    if x.is_Integer:
        if abs(x) < 10**DIGITS:
            return str(x)
        return f"about {S.N(x, 10)}, a whole number"
    if x.is_Rational:
        q = x.q
        for p in (2, 5):
            while q % p == 0:
                q //= p
        if q == 1 and x.q <= 10**12 and abs(x) < 10**15:  # it ends: 0.375
            n = next(n for n in range(41) if 10**n % x.q == 0)
            s = str(abs(x.p) * 10**n // x.q).rjust(n + 1, "0")
            return ("-" if x < 0 else "") + f"{s[:-n]}.{s[-n:]}"
        return (f"{x} ≈ " if len(str(x.q)) + len(str(x.p)) < 25 else "about ") + str(S.N(x, 10))
    text = str(x).replace("**", "^").replace("log(", "ln(")
    if x.has(S.Integral, S.Sum, S.Product, S.Limit) and x.free_symbols:
        raise Wrong("no formula found for this")
    if not x.free_symbols and x.is_number:
        if all(y.is_Rational for y in x.as_real_imag()):
            return text
        about = S.N(x, 10)
        if about.has(S.Integral):  # SymPy could not, so point by point
            import mpmath
            if not isinstance(x, S.Integral) or len(x.limits) != 1 or len(x.limits[0]) != 3:
                raise Wrong("this integral is too hard")
            t, a, b = x.limits[0]
            about = S.Float(mpmath.quad(lambda v: S.N(x.function.subs(t, S.Float(v))), [mpmath.mpf(str(S.N(a))), mpmath.mpf(str(S.N(b)))]), 8)
        if not about.is_number or about.has(S.Integral, S.Sum, S.Product, S.nan, S.zoo):
            raise Wrong("this is too hard for the calculator")
        return f"{text} ≈ {about}" if len(text) < 80 and not x.has(S.Integral, S.Sum, S.Product, S.Float) else f"about {about}"
    if len(text) > 400:
        raise Wrong("the result is too long to say")
    return text


def main():
    resource.setrlimit(resource.RLIMIT_AS, (MEMORY, MEMORY))
    resource.setrlimit(resource.RLIMIT_CPU, (SECONDS, SECONDS))
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
    text = sys.stdin.read()
    try:
        if len(text) > LONGEST:
            raise Wrong("the expression is too long")
        import sympy
        sys.set_int_max_str_digits(0)
        out = {"result": show(read(tidy(text), sympy), sympy)}
    except Wrong as e:
        out = {"error": str(e)}
    except (MemoryError, OverflowError, RecursionError):
        out = {"error": "too big or too hard for the calculator"}
    except Exception as e:  # SymPy has many
        out = {"error": f"the calculator cannot do this ({type(e).__name__})"}
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
