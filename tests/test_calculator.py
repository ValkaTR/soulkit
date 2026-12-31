"""Checks her calculator without a model: what it calculates, that nothing but mathematics gets in, and that her mind gets the results and goes on speaking."""
import standin
import concurrent.futures, contextlib, io, json, pathlib, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import calculator as C, live, mind, tongue
E = tongue.family("en").calculator

RIGHT = {"4837*2911": "14080507", "0.1+0.2": "0.3", "10/4": "2.5", "-0.05": "-0.05", "10/3": "10/3 ≈ 3.333333333", "80*15/100": "12", "2(3+4)": "14", "5!": "120", "(2+3)!": "120", "√(16)×2": "8", "7 % 3": "1", "round(2.5)": "3", "round(10/3, 2)": "3.33",
         "2^1000": "about 1.071508607E+301, a whole number", "sin(rad(30))": "0.5", "root(-8,3)": "-2", "primes(360)": "2^3 * 3^2 * 5", "isprime(97)": "true", "0.1+0.2=0.3": "true", "2^100>3^60": "true",
         "2x+3=7": "x = 2", "x^2-5x+6=0": "x = 2 or x = 3", "solve([x+y=3, x-y=1])": "x = 2, y = 1", "solve(a*x=b, x)": "x = b/a", "x^2+1=0": "x = -I or x = I", "x^5-x+1=0": "x = about -1.167303978; besides, 4 complex", "solve(cos(x)=x)": "0.7390851332", "sin(x)=1/2": "every further period",
         "integrate(x^2, x, 0, 3)": "9", "diff(x^3, x)": "3*x^2", "integrate(1/x, x)": "ln(x)", "integrate(x^x, x, 0, 1)": "about 0.78343051", "sum(1/n^2, n, 1, oo)": "pi^2/6 ≈ 1.644934067", "limit(sin(x)/x, x, 0)": "1",
         'days("2026-12-27", "2027-05-01")': "125", 'date("2026-12-27", 100)': "2027-04-06 (Tuesday)"}
WRONG = {"1/0": "division by zero", "tan(pi/2)": "undefined", "2,5*2": "a dot in decimals", "15% of 80": "/100", "log(100)": "log10", "foo(2)": "unknown function", "speed*2": "unknown name", "9^9^9^9": "не справился", "": "нет выражения", "x"*600: "too long",
         '__import__("os").system("id")': "cannot", "().__class__": "cannot", "x.func": "cannot", "open(\"/etc/passwd\")": "unknown function", "[x for x in y]": "cannot", "lambda: 1": "cannot", '"a"*9': "cannot", "days(open, 1)": "unknown name"}
with concurrent.futures.ThreadPoolExecutor(4) as pool:
    for (t, want), out in zip(RIGHT.items(), pool.map(C.calculate, RIGHT)):
        assert out.startswith(f"{t} → ") and (out.endswith(f"→ {want}") or want in out and len(want) > 9), (t, out)
    for (t, want), out in zip(WRONG.items(), pool.map(C.calculate, WRONG)):
        assert out.startswith("Ошибка") and want in out, (t, out)
assert C.calculate(None).startswith("Ошибка") and E.calculate("2+2") == "2+2 → 4" and E.calculate("1/0") == "Error: division by zero"
assert not tongue.RUSSIAN.search(E.note() + str(E.tool())) and all(w in C.tool()[1] for w in ("integrate", "days", "rad"))

# --- her mind: she calculates, sees the result and answers
home = pathlib.Path(tempfile.mkdtemp()); (home / "soul.md").write_text("Ты Душа."); (home / "config.json").write_text(json.dumps({"mind": "ollama", "log_messages": True, "ollama": {"model": "m", "host": "http://localhost:9", "num_ctx": 1}}))
plan, seen = [], []
def model(cfg, system, messages, exact=False, trace=None):
    seen.append((cfg, messages)); step = plan.pop(0)
    if isinstance(step, str): yield step; return
    words, calls = step
    if words: yield words
    trace["calls"], trace["back"] = calls, lambda results: [{"role": "assistant", "content": words}, *({"role": "tool", "content": r} for r in results)]
mind.MINDS["ollama"] = model; I = mind.Soul("ollama", home); KOT = live.Who("Kot", "U-Kot")
def say(*steps):
    plan[:], seen[:] = steps, []
    return "".join(I.say("[вс, Kot] сколько?", KOT)).strip()
assert say("Привет!") == "Привет!" and len(seen) == 1 and seen[0][0]["tools"][0][0] == "calculate"
with contextlib.redirect_stdout(io.StringIO()) as console:
    assert say(("Сейчас посчитаю.", [("calculate", {"expression": "17*23"}), ("calculate", {"expression": "1/0"})]), "Будет 391!") == "Сейчас посчитаю. Будет 391!"
assert console.getvalue().splitlines() == ["калькулятор: 17*23 → 391", "калькулятор: 1/0 → Ошибка: division by zero"]
assert [m["content"] for m in seen[1][1][-2:]] == ["17*23 → 391", "Ошибка: division by zero"] and I.talk[-1]["answer"].endswith("391!")
line = [json.loads(x) for f in (home / "logs").glob("*.jsonl") for x in f.read_text().splitlines()][-1]
assert line["sums"][0] == "17*23 → 391" and "back" not in line and "calls" not in line, line
assert say(("", [("shell", {"expression": "1"})]), ("", [("calculate", "x")]), "Не вышло.") == "Не вышло." and "такого инструмента нет" in seen[1][1][-1]["content"] and "нет выражения" in seen[2][1][-1]["content"]
# not for ever
assert say(*[("", [("calculate", {"expression": "1+1"})])] * C.ROUNDS, "Два.") == "Два." and [c["may_call"] for c, _ in seen] == [True] * C.ROUNDS + [False]
# no other work of her mind gets the calculator
plan[:], seen[:] = ["ок"], []; list(I._ask("facts", "s", [{"role": "user", "content": "x"}])); assert "tools" not in seen[0][0]
# what she said before she calculated is not said twice
CALL = ("calculate", {"expression": "1+1"})
assert say(("Ого! Мощно.", [CALL]), "Ого!  Мощно. Вышло два.") == "Ого! Мощно. Вышло два." and say(("Ого! Мощно.", [CALL]), "Ого, вышло два.") == "Ого! Мощно. Ого, вышло два." and say(("Ого!", [CALL]), "Ого!") == "Ого!"
for k in (1, 3, 99):
    a, t = C.Again("Ого! Мощно."), "Ого! Мощно. Два."; assert "".join(a.feed(t[i:i + k]) for i in range(0, len(t), k)) + a.rest() == " Два."

# --- now and then a number catches her fancy
for t in ("у неё 800 лошадиных сил", "восемьсот лошадиных сил", "прошёл 12 км", "кошка весит 6 кг", "200 тысяч полигонов", "живу на 9 этаже", "мы съели 3 пиццы"): assert C.TEMPTING.search(t) and not C.NOT_NOW.search(t), t
for t in ("привет", "встретимся в 5", "сейчас 2026 год", "у меня 2 брата", "я купил машину"): assert not C.TEMPTING.search(t), t
for t in ("дедушка умер, ему было 80 лет", "посчитай 15 кг на 3", "у меня 3 дня болезнь", "мне грустно уже 2 недели"): assert C.NOT_NOW.search(t), t
for t in ("it has 800 horsepower", "I walked 12 km", "it eats 600 watts"): assert E.TEMPTING.search(t) and not E.NOT_NOW.search(t), t
def joy(chance): (home / "config.json").write_text(json.dumps({"joy_chance": chance})); return C.Joy(home)
J = joy(1); assert "любопытство" in J.card("у неё 800 лошадиных сил") and not J.card("а у моей 900 лошадиных сил")  # not twice in a row
J.last -= C.AGAIN; assert not J.card("привет") and not J.card("умер в 80 лет") and J.card("прошёл 12 км")
assert not any(joy(0).card("прошёл 12 км") for _ in range(50)) and joy("often").chance() == .4 and 25 < sum(bool(joy(.4).card("прошёл 12 км")) for _ in range(100)) < 56
print("CALCULATOR OK")
