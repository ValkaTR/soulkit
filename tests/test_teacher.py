"""Checks without a model that the lessons are sound in both languages, that answers are understood and judged rightly, and that a course goes its way."""
import standin
import pathlib, random, re, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import amounts as A, formula as F, teacher as T, tongue
E = tongue.family("en").teacher

# --- numbers as people write and say them
def one(t): return [(round(a.value, 6), a.unit) for a in A.find(t)[1]]
for t, want in {"650 мА": [(650, "mA")], "0,65 А": [(.65, "A")], "двенадцать вольт": [(12, "V")], "минус три": [(-3, None)], "x = 2 и x = -3": [(2, None), (-3, None)], "x1=2, x2=-3": [(2, None), (-3, None)], "ноль целых шесть десятых ампера": [(.6, "A")],
                "ноль целых ноль шесть": [(.06, None)], "корень из двух": [(1.414214, None)], "5√2": [(7.071068, None)], "3·10⁻³ А": [(.003, "A")], "пи/3": [(1.047198, None)], "2pi": [(6.283185, None)], "1/3": [(.333333, None)], "полтора киловатта": [(1.5, "kW")], "два с половиной ома": [(2.5, "Ohm")],
                "1 500 Ом": [(1500, "Ohm")], "30 градусов": [(30, "deg")], "30°": [(30, "deg")], "5 в ответе": [(5, None)], "5 в": [(5, "V")], "двадцать пять тысяч": [(25000, None)], "сто пятьдесят и тридцать": [(150, None), (30, None)], "minus three point five amps": [(-3.5, "A")], "two hundred and thirty volts": [(230, "V")],
                "one half": [(.5, None)], "три четвертых": [(.75, None)], "314 радиан в секунду": [(314, "rad/s")], "1500 об/мин": [(1500, "rpm")], "5 мВт": [(5, "mW")], "5 МВт": [(5, "MW")], "10 микрофарад": [(10, "uF")], "3±1": [(4, None), (2, None)], "кот": [], "": [], "у меня x2 и всё": []}.items():
    assert one(t) == want, (t, one(t))
assert [a.name for a in A.find("икс равен пяти, игрек равен минус два")[1]] == ["x", "y"]
for bad in ("__import__('os')", "9**9**9**9", "x", "sqrt(-1)", "1/0", "(" * 200, "a.b", "open('x')"):
    try: A.reckon(bad); assert False, bad
    except A.Wrong: pass

# --- every task in both languages, with many different numbers
rows = T.lessons("maths"); assert len(rows) >= 21 and len({t["id"] for t in rows}) == len(rows)
S, dice, drawn = T.School(), random.Random(4), []
for t in rows:
    for lang in ("ru", "en"):
        for text in (t["name"][lang], t["idea"][lang], t["life"][lang], t["block"][lang]): assert bool(tongue.RUSSIAN.search(text)) == (lang == "ru"), text
        lines = S.lines(t, lang); assert 1 <= len(lines) <= F.LINES, t["id"]; drawn.append((t["name"][lang], lines))
        assert re.search(t["words"], t["name"][lang], re.I), (t["id"], lang)  # it can be asked for by its name
        assert S.named(t["name"][lang]) is t, ("found as another", t["id"], lang)
    assert len(t["tasks"]) >= 2, t["id"]
    for raw in t["tasks"]:
        for lang in ("ru", "en"):
            seen = set()
            for i in range(120):
                task = T.make(raw, lang, dice); seen.add((task["ask"], task["show"])); where = (t["id"], lang, task)
                for text in (task["ask"], task["show"], task["hint"], *task["solve"], *(x for _, x in task["trap"])): assert not re.search(r"<\S|>|\[\w+\]|\bnan\b|\binf\b", text), where
                assert bool(tongue.RUSSIAN.search(task["ask"])) == (lang == "ru") and bool(tongue.RUSSIAN.search(task["hint"])) == (lang == "ru"), where
                told = T.answer(task, lang); found = T.given(told); assert found and T.judged(task, found) == ("right", ""), (told, found, where)
                if len(task["right"]) == 1:
                    if task["unit"]: assert T.judged(task, T.given(T.shown(task["right"][0], lang))) == ("right", ""), where  # without its unit
                    assert T.judged(task, T.given(f"{task['right'][0] * 1.3 + 1:.4f}"))[0] != "right", where
                    for v, text in task["trap"]:
                        if not T.close(v, task["right"][0], task["near"]): assert T.judged(task, T.given(f"{v:.9g}"))[0] in ("wrong", "unit"), (v, where)
                if i == 0: drawn.append((t["name"][lang], [*lines[:3], {"text": task["ask"]}, *([task["show"]] if task["show"] else [])])); drawn.append(("", [*([task["show"]] if task["show"] else []), *task["solve"]]))
                last = F.plain(task["solve"][-1]); assert "\\" not in last and "{" not in last, last
            assert len(seen) > 3, (t["id"], raw["with"])

# --- judging
task = {"kind": "answer", "right": [.65], "unit": "A", "near": .02, "trap": [(.5, "ловушка")]}
for t, want in {"0,65 А": "right", "650 мА": "right", "0.65": "right", "примерно 0,66": "right", "650": "unit", "0,65 В": "unit", "-0,65 А": "wrong", "6,5 А": "wrong", "0,5": "wrong", "150/230 = 0,652 А": "right", "у меня получилось ноль целых шестьдесят пять сотых ампера": "right"}.items():
    assert T.judged(task, T.given(t))[0] == want, (t, T.given(t), T.judged(task, T.given(t)))
assert T.judged(task, T.given("0,5 А"))[1] == "ловушка" and "знак" in T.judged(task, T.given("-0,65 А"))[1] and "порядок" in T.judged(task, T.given("6,5 А"))[1]
roots = {"kind": "roots", "right": [-3, 2], "unit": None, "near": .02, "trap": []}
for t, want in {"2 и -3": "right", "-3; 2": "right", "x1 = 2, x2 = -3": "right", "минус три и два": "right", "2": "part", "2 и 3": "wrong", "7": "wrong"}.items(): assert T.judged(roots, T.given(t))[0] == want, t
pair = {"kind": "answer", "right": [4, 1], "unit": None, "near": .02, "trap": []}
assert T.judged(pair, T.given("4 и 1"))[0] == "right" and T.judged(pair, T.given("y = 1, x = 4"))[0] == "right" and "местами" in T.judged(pair, T.given("x = 1, y = 4"))[1] and T.judged(pair, T.given("4"))[0] == "part"
for t in ("почему 230?", "а что такое 5 вольт?", "привет, у меня сегодня три кота, две собаки и ещё целая гора всяких дел", "зачем делить на 2", ""): assert not T.given(t), t
for t in ("5", "думаю, 5 ампер", "это 5?", "может быть, минус два"): assert T.given(t), t

# --- a course
home = tempfile.mkdtemp(); S = T.School(home, random.Random(2)); clock = [1_800_000_000.0]
def say(t, k="kot", s=None):
    s = s or S; told = s.note(k, t, "ru", clock[0]); board = s.board(k); return told, s.owed(k), board
leaks = lambda n: re.search(rf"(?<![\d,]){re.escape(right())}(?![\d,])", n.replace(S.now["kot"]["task"]["ask"], "").replace(S.topic(S.now["kot"]["topic"])["idea"]["ru"], ""))
right = lambda k="kot", s=None: T.answer((s or S).now[k]["task"], "ru")
for t in ("привет", "я ненавижу уроки математики", "мне 5 лет", "научи меня рисовать", "не хочу учить математику", "кто тебя научил математике?", ""): assert not S.on("kot", clock[0]) and not say(t)[1] and not S.now, t
assert "Если к месту" in say("люблю математику")[0] and "верно" not in say("что такое логарифм?")[0] and "в какую степень" in say("что такое логарифм?")[0] and not S.now
n, w, b = say("Душа, научи меня математике"); assert "уровень" in n and "1. " in w and b and S.solving("kot") and "не знаешь" in n and S.now["kot"]["mode"] == "check"
known = 9
while S.now["kot"]["mode"] == "check":
    s = S.now["kot"]; i = s["index"]; ans = right(); assert not leaks(n)
    n, w, b = say(ans if i < known else "не знаю")
    assert ("Верно!" in w) == (i < known), w
assert "Проверка окончена" in w and S.of("kot")["now"] == rows[known]["id"] and S.now["kot"]["stage"] == "done"
n, w, b = say("дальше"); assert rows[known]["idea"]["ru"] in n and b[0] == rows[known]["name"]["ru"] and "«дальше»" in w
n, w, b = say("а почему так?"); assert rows[known]["idea"]["ru"] in n and not w
n, w, b = say("не понял"); assert "другими словами" in n and b
n, w, b = say("дальше"); assert "Задача: " in w and not leaks(n) and S.solving("kot") and any(isinstance(x, dict) for x in b[1])
n, w, b = say("подсказка"); assert "Подсказка: " in w and not leaks(n)
n, w, b = say("а что такое ток?"); assert "ещё ждёт" in w and S.solving("kot"); assert not say("а что такое напряжение?")[1]
n, w, b = say(right()); assert "Верно!" in w and S.now["kot"]["right"] == 1 and S.now["kot"]["clean"] == 0
n, w, b = say("123456"); assert "Пока неверно" in w and S.solving("kot"); ans = right(); n, w, b = say("654321"); assert f"Ответ: {ans}." in w and b[0] == "Решение" and not S.solving("kot") and f"Ответ" not in n
say("дальше"); n, w, b = say(right()); n, w, b = say(right()); assert "пройдена" in w and S.now["kot"]["stage"] == "done"
n, w, b = say("покажи список тем"); assert "✓ " in w and T.master.HUSH in w and rows[0]["name"]["ru"] in w
n, w, b = say("какой у меня прогресс?"); assert f"{known + 1} из {len(rows)}" in w
n, w, b = say("хватит"); assert "сохранено" in w and not S.now
again = T.School(home, random.Random(3)); assert again.kept["kot"]["maths"]["now"] == rows[known + 1]["id"]  # another day
clock[0] += 86400 * 1.5; n, w, b = say("продолжим урок математики", s=again); assert "Повторим." in w and again.now["kot"]["mode"] == "review" and again.now["kot"]["topic"] == rows[known]["id"]
n, w, b = say(right(s=again), s=again); assert "Повторение окончено" in w and again.of("kot")["topics"][rows[known]["id"]]["step"] == 1
assert rows[known + 1]["idea"]["ru"] in say("дальше", s=again)[0]; n, w, b = say("научи меня закону Ома", s=again); assert "Закон Ома" in n and b[0] == "Закон Ома"
clock[0] += T.KEEP + 1; assert not again.on("kot", clock[0]) and not say("5", s=again)[0]
clock[0] += 86400 * 30; n, w, b = say("давай продолжим урок математики", s=again); assert len(again.now["kot"]["queue"]) == T.REVIEWS and "Повторим" in w; first = again.now["kot"]["topic"]
say("1234567", s=again); n, w, b = say("7654321", s=again); assert "Ответ: " in w and "Задача: " in w and b[0] == "Решение" and again.of("kot")["topics"][first]["step"] == 0
n, w, b = say("научи меня математике с нуля", "anna", again); assert rows[0]["idea"]["ru"] in n; assert not say("дальше", None, again)[0]
import json; d = json.loads(again.file.read_text()); d["kot"]["maths"]["now"] = "sine"; again.file.write_text(json.dumps(d)); say("хватит", s=again); assert say("какой прогресс по математике?", s=again)[1].endswith("Сейчас тема «Синусоида».")  # mended by hand
again.forget("kot"); assert "kot" not in T.School(home).kept and "anna" in T.School(home).kept
G = T.School(None, random.Random(1)); say("научи меня математике с нуля", s=G)  # to the very end, never wrong
for _ in range(400):
    n, w, b = say(right(s=G) if G.solving("kot") else "дальше", s=G)
    if not G.now: break
assert "Все темы" in w and all(G.of("kot")["topics"][t["id"]]["again"] for t in rows)
n = E.School(None, random.Random(1)); told = n.note("kot", "teach me maths", "en", 5.0); w = n.owed("kot"); assert "Task: " in w and not tongue.RUSSIAN.search(told + w), told + w
for t in ("I don't know",) * 9: told = n.note("kot", t, "en", 6.0); w = n.owed("kot"); n.board("kot"); assert not tongue.RUSSIAN.search(told + w), told + w
assert not n.note("kot", "continue", "en", 9e9)
W = S.words; S.tails["x"] = "Задача: 1"; f = W("x"); assert "".join([f.feed("Молодец! Реши вот это: два плюс два. "), f.feed("Ещё.", True)]).strip() == "Молодец!"; S.tails.clear()

G = T.School(None, random.Random(6)); say("проверь мой уровень по математике", s=G); n, w, b = say("а зачем вообще делить?", s=G); assert "только проверка" in w; was = G.now["kot"]["asked"]; say("дальше", s=G); assert G.now["kot"]["asked"] == was + 1
n, w, b = say("а можно с нуля?", s=G); assert rows[0]["idea"]["ru"] in n and G.now["kot"]["mode"] == "lesson"; say("дальше", s=G); q = G.now["kot"]["task"]["ask"]; n, w, b = say("дальше", s=G); assert "Сначала эта" in w and q in w

# --- the boards: all of them can be drawn
if F.ready():
    # the letters are those of LaTeX, Cyrillic ones in an index too
    import ziamath
    font = F.letters(); wide = lambda x: ziamath.Latex(x, size=46, font=font).getsize()[0]; assert font.endswith("latinmodern-math.otf") and wide(r"U_\text{л}") > wide("U") + 5 and "CMU Serif" in F.words_at(0, 0, "x")
    import concurrent.futures as C
    folder = pathlib.Path(tempfile.mkdtemp())
    with C.ThreadPoolExecutor(8) as pool: list(pool.map(lambda x: F.draw(*x[1], folder / f"{x[0]}.png"), enumerate(drawn)))
    assert len(list(folder.glob("*.png"))) == len(drawn)
    for bad in (r"\frac{1", "x" * 500, ""):
        try: F.draw("", [bad], folder / "bad.png"); assert False, bad
        except F.Wrong: pass
    B = F.Boards(home); hung = []; assert "Готово" in B.use({"title": "Проба", "lines": "$x^2$"}, False, lambda *a: hung.append(a)) and hung and "тайный" in B.use({"lines": ["x"]}, True, None) and "Ошибка" in B.use({"lines": []}, False, None)
assert F.plain(r"x_{1,2}=\frac{-b\pm\sqrt{b^2-4ac}}{2a}") == "x1,2=(−b±√(b²−4ac))/2a" and F.plain(r"\sin 30^\circ=0{,}5\ \text{А}") == "sin 30°=0,5 А" and F.plain(r"\begin{cases}x+y=7\\x-y=1\end{cases}") == "x+y=7; x−y=1", F.plain(r"x_{1,2}=\frac{-b\pm\sqrt{b^2-4ac}}{2a}")
print("OK")
