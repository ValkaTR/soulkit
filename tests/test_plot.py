"""Checks her plots without a model and without Resonite: the numbers are right, nothing but mathematics gets in, gnuplot draws, a plot can be changed, and it hangs in the world until it is taken away. In both languages. Needs gnuplot, bwrap, NumPy and SciPy."""
import standin
import contextlib, io, json, math, pathlib, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import live, mind, plot as P, points, showing, tongue
E = tongue.family("en").plot
near = lambda a, b, k=1e-3: abs(a - b) <= k * max(abs(b), 1e-9)

# --- one name written in two ways
form = P.spelled({"values": {"τ": "20 мин", "Т_0": "80"}, "curves": [{"y": "T_0*exp(-t/tau) + pi"}], "lines": [{"at": "2*tau"}], "to": "5*tau"}); assert form["curves"][0]["y"] == "Т_0*exp(-t/τ) + pi" and form["lines"][0]["at"] == "2*τ" and form["to"] == "5*τ"
assert P.spelled({"values": {"tau": "1", "τ": "2"}, "curves": [{"y": "tau+τ"}]})["curves"][0]["y"] == "tau+τ" and P.spelled({"curves": [{"y": "2*tau"}]})["curves"][0]["y"] == "2*tau"

board = {30.0, 80.0, 20.0, 60.0, 12.0}
assert P.strays({"values": {"tau": "40 мин"}}, board) == "tau = 40 мин" and P.strays({"values": {"τ": "40 мин"}}, board) and not P.strays({"values": {"tau": "30 мин", "T_0": "90 °C"}}, board) and not P.strays({"values": {"tau": "1800 с"}}, board) and not P.strays({"values": {"tau": "40 мин"}}, {12.0}) and not P.strays({}, board)
assert P.signs("T_0 = 80 °C, tau = 30 мин, tau_1 = 5, Omega = 2, total, stau") == "T_0 = 80 °C, τ = 30 мин, τ_1 = 5, Ω = 2, total, stau"

# --- units
for t, v in {"10 mH": .01, "100 µF": 1e-4, "10 мкФ": 1e-5, "1 kΩ": 1e3, "2,5 мс": .0025, "400 V": 400, "5 m": 5, "100n": 1e-7, "3 min": 180, "1e-3": 1e-3, "-5 °": -5, "20°C": 20, "20 °C": 20, "9.81 m/s^2": 9.81, "4200 J/(kg*K)": 4200, "2 years": 2 * points.YEAR}.items():
    assert near(points.quantity(t), v), t
assert points.quantity("2*pi*f") is points.quantity("2pi") is points.quantity("2 pi*f") is None and [points.scale(u) for u in ("ms", "мс", "m", "min", "kHz", "years", "%", "мкс")] == [1e-3, 1e-3, 1, 60, 1e3, points.YEAR, 1, 1e-6]
assert points.eng(.005, "s") == "5 ms" and points.eng(1592, "Гц") == "1.592 кГц" and P.unit("u(t), kV") == "kV" and P.unit("t [ms]") == "ms" and P.unit("x") == ""

# --- the numbers
D = lambda **g: P.drawing(P.full(P.cleaned(g)))
curve = lambda d, n=0: [c for p in d["panels"] for c in p["curves"]][n]
def value(c, x): return min(zip(c["xs"], c["ys"]), key=lambda p: abs((p[0] if p[0] is not None else 1e99) - x))[1]
d = D(recipe="three_phase"); assert len(d["panels"][0]["curves"]) == 3 and d["span"] == [0, 40] and near(max(curve(d)["ys"]), 400 * math.sqrt(2 / 3)) and near(value(curve(d), 5), 326.6, .01)
assert all(abs(sum(v)) < 1e-3 for v in zip(*(curve(d, n)["ys"] for n in range(3))))  # three phases together are nothing
assert D(recipe="three_phase", values={"f": 60})["under"].startswith("f = 60 Гц,  T = 16.67 мс,  U_ф = 230.9 В,  U_л = 400 В (действующие),  U_m = 326.6 В (пик фазы)") and near(D(recipe="three_phase", values={"f": "60 Hz"})["span"][1], 33.333)
# whichever voltage is named, in whatever way, the others follow and each says which it is
for vs in ({"U_ф": "115 В"}, {"U": "115 В (фазное)"}, {"U_ф": 115}, {"U": "115 В, фазное"}, {"Uph": "115 V"}, {"U_л": "199.2 В"}, {"U": "199.2 В"}): assert "U_ф = 115 В,  U_л = 199.2 В (действующие),  U_m = 162.6 В" in D(recipe="three_phase", values=vs)["under"], vs
assert "U_ф = 115 В" in D(recipe="rectifier", values={"U_ф": "115 В"})["under"] and P.merged({"recipe": "three_phase", "values": {"U": "400 В"}}, P.cleaned({"change": True, "values": {"U_ф": "115 В"}}))["values"] == {"U": "199.2 В"}
with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):  # somebody doubts it: she gets the real numbers, for a while
    X = P.Plots(t); assert not X.doubted("тут ошибка"); X.shows, X.at = "U_m = 162.6 В", time.time(); assert "162.6" in X.doubted("амплитуда неправильная, проверь") and "162.6" in X.doubted("что-то не так") and not X.doubted("красиво! не такой уж сложный"); X.at = 0; assert not X.doubted("тут ошибка")
EN = tongue.family("en").plot; assert "U_ph = 115 V,  U_LL = 199.2 V (RMS),  U_m = 162.6 V (phase peak)" in EN.drawing(EN.full(EN.cleaned({"recipe": "three_phase", "values": {"U_ph": "115 V"}})))["under"]
d = D(recipe="decay"); assert [c["name"][:7] for c in d["panels"][0]["curves"]] == ["^{238}U", "^{235}U", "^{234}U"] and near(value(curve(d), 4.468e9), 50, .01) and "x" in d["log"]
assert near(value(curve(D(recipe="decay", isotopes=["йод-131"])), 8.0252), 50, .01) and near(value(curve(D(recipe="decay", isotopes=["14C"])), 5700), 50, .01) and "8.025 сут" in curve(D(recipe="decay", isotopes=["I-131"]))["name"]
d = D(recipe="rlc"); w, a = math.sqrt(1e7 - 500**2), 500
exact = lambda t: 100 * (1 - math.exp(-a * t) * (math.cos(w * t) + a / w * math.sin(w * t)))
assert len(d["panels"]) == 2 and all(abs(y - exact(x / 1e3)) < .01 for x, y in zip(curve(d)["xs"], curve(d)["ys"])) and "f_0 = 503.3 Гц" in d["under"] and "колебательный" in d["title"]
d = D(recipe="rlc", values={"R": "200"}); assert "апериодический" in d["title"] and "R = 200 Ом" in d["under"] and max(curve(d)["ys"]) <= 100.01
assert "критический" in D(recipe="rlc", values={"R": "2", "L": "1", "C": "1"})["title"]
d = D(recipe="filter"); assert near(value(curve(d), 1591.5), -3.01, .01) and near(value(curve(d, 1), 1591.5), -45, .01)
d = D(recipe="rectifier"); u = curve(d, 3)["ys"]; assert near(sum(u) / len(u), 540.2, .002)
d = D(recipe="pwm"); assert set(curve(d, 2)["ys"]) == {270, -270}
d = D(title="t", x="x", **{"from": "-5", "to": 5}, curves=["y = tan(x)", {"y": "2x^2"}]); assert None in curve(d)["ys"] and near(value(curve(d, 1), 3), 18, .01)
d = D(title="t", x="t, ms", y="u, kV", to=20, values='{"U": "10 kV"}', curves=[{"y": "table(t, 0,0, 0.01,U, 0.02,0)"}], lines=[{"at": "5 kV"}]); assert near(max(curve(d)["ys"]), 10) and d["panels"][0]["lines"][0]["at"] == 5
d = D(title="t", x="t, s", to="2", equations={"N": "-N"}, start={"N": "8"}); assert near(value(curve(d), 1), 8 / math.e, .01)
d = D(title="t", x="x", to="3", curves=["sum(sin((2k-1)*x)/(2k-1), k, 1, 50)"]); assert near(value(curve(d), 1.5), math.pi / 4, .02)
assert curve(D(title="t", x="I, mA", y="U, V", curves=[{"name": "b", "points": [[0, 1.5], [10, 1.2]]}]))["xs"] == [0, 10]

d = D(recipe="rc"); assert near(value(curve(d), 100), 12 * (1 - 1 / math.e), .01) and near(max(curve(d, 1)["ys"]), 12) and "τ = 100 мс" in d["under"]
d = D(title="t", x="t, мин", y="T, °C", to="60", values={"T₀": "90 °C", "T_комн": "20°C", "τ": "15 мин"}, curves=["T_комн + (T₀ - T_комн)*exp(-t/τ)"]); assert near(value(curve(d), 15), 20 + 70 / math.e, .01) and d["span"] == [0, 60]
d = D(title="t", x="t, ms", to="5", values={"C": "10 uF", "R": "20 Ohm", "E": "1 V"}, curves=["E*exp(-t/R/C)"]); assert "C = 10 µF" in d["under"] and "R = 20 Ω" in d["under"]

d = D(recipe="rc_discharge", values={"C": "470 uF", "R": "220 Ohm", "E": "24 V"}); assert near(min(curve(d, 1)["ys"]), -109.1, .01) and near(value(curve(d), 103.4), 24 / math.e, .01)
d = D(recipe="decay", isotopes=["U-238"]); assert d["x"] == "t, 10^{9} лет" and near(value(curve(d), 4.468), 50, .01) and d["span"][1] == 27
d = D(title="t", x="t, ms", to="60", y="U, V", values={"V0": "28 V", "dU": "7 V", "tau": "5 ms", "ts": "10 ms", "n": "2"}, curves=["where(t < ts, V0, V0 - dU*exp(-(t-ts)/tau))", "V0*sin(n*t/tau)", {"y": ""}], lines=[{"at": "τ = 5 ms", "on": "x"}]); assert len(d["panels"][0]["curves"]) == 2 and near(min(curve(d)["ys"]), 21, .01) and d["panels"][0]["lines"][0] == {"on": "x", "at": 5, "name": "τ"}
d = D(title="t", x="t, ms", to="50", values={"tau": "8 ms"}, equations={"u": "-u/tau"}, start={"u": "5 V"}); assert near(value(curve(d), 8), 5 / math.e, .01)

d = D(recipe="three_phase", curves=[{"name": "i_a(t)", "y": "10*sin(2*pi*f*t)"}]); assert [p["y"] for p in d["panels"]] == ["u(t), В", "i(t), А"]  # nobody asked for the axis
d = D(title="t", x="f, кГц", y="A", curves=[{"name": "A", "style": "bars", "points": [[1, 1.27], [3, .42], [5, .25]]}]); assert P.reach(d["panels"][0], False)[0] == 0 and d["span"][0] < 1 and "impulses" in P.script(d, "x")[0]
assert points.quantity("0.3 с⁻¹") == .3 == points.quantity("0.3 1/с")

# --- what her mind once got wrong
for g, why in (({"x": "t, ms", "y": "u(t), V", "to": "1000", "values": {"R": "1 kOhm"}, "curves": [{"name": "u(t)", "y": "12*(1-exp(-t/100))"}]}, "одни числа"), ({"x": "t, мин", "to": "60", "curves": ["20+70*exp(-t/10)"]}, "одни числа"),
               ({"x": "t, мин", "to": "35", "values": {"Tk": "20 °C", "tau": "8"}, "curves": ["Tk + 70*exp(-t/tau)"]}, "tau нет единицы"), ({"x": "t, ms", "to": "35", "values": {"tau": "8"}, "equations": {"u": "-u/tau"}}, "tau нет единицы"),
               ({"x": "t, ms", "to": "500", "values": {"R": "1 kOhm", "C": "1 uF"}, "curves": [{"y": "1000/R*exp(-t/(R*C))", "axis": "i, mA"}]}, "пересчитываешь"), ({"x": "t, ms", "to": "100", "curves": ["table(t, 0, 1, 50, 2, 100, 3)"]}, "SI units")):
    try: D(**{"title": "a", **g}); assert False, g
    except P.Wrong as e: assert why in str(e), (g, str(e))

# --- nothing else gets in, and what is wrong is told
for f, why in {'__import__("os").system("id")': "cannot", "().__class__": "cannot", "t.real": "cannot", "open(1)": "unknown function", "[1]": "cannot", "(lambda: 1)()": "cannot", "q*t": "unknown name q", "9^9^9^9": "too big", "v_t": "unknown name", "ln(-1-t)": "no values", "1/(1+j*t)": "abs(", "log(t)": "log10", "sin(": "cannot read", "": "ни одной кривой"}.items():
    try: D(title="t", x="t, s", to="1", curves=[{"name": "a", "y": f}]); assert False, f
    except P.Wrong as e: assert why in str(e), (f, str(e))
for g, why in (({}, "ни одной кривой"), ({"curves": ["t"]}, "title"), ({"title": "a", "x": "t", "curves": ["t"]}, "to"), ({"title": "a", "x": "t", "to": "-1", "curves": ["t"]}, "must grow"), ({"title": "a", "x": "t", "to": "1", "log": "x", "curves": ["t"]}, "above zero"),
               ({"recipe": "decay", "isotopes": ["Fe-56"]}, "Fe-56"), ({"recipe": "rlc", "values": {"R": "big"}}, "R должно"), ({"recipe": "soup"}, "soup"), ({"title": "a", "x": "t", "to": 1, "curves": ["t"] * 9}, "больше 8"), ({"title": "a", "x": "t", "curves": [{"points": [[1, "x"]]}]}, "пар чисел")):
    try: D(**g); assert False, g
    except P.Wrong as e: assert why in str(e), (g, str(e))
evil = """a'; system("touch /tmp/x") `id` \\n$(id) {x} @&~ u_1^{2}\n!ls"""
r = P.rich(evil); assert r.startswith("'") and r.endswith("'") and "\n" not in r and "'" not in r[1:-1].replace("''", "") and "_{1}^{2}" in r
assert P.flat("^{238}U u_1(t)") == "238U u1(t)"

# --- drawing and changing
home = pathlib.Path(tempfile.mkdtemp()); X, hung, quiet = P.Plots(home), [], contextlib.redirect_stdout(io.StringIO())
hang = lambda f, title, change: hung.append((f, title, change))
with quiet as console:
    out = X.use({"recipe": "three_phase", "title": evil}, False, hang); assert out.startswith("Готово") and "326.6" in out, out
    f = hung[0][0]; assert f.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n" and P.size(f)[0] == 1600 and {x.suffix for x in home.glob("plots/*")} == {".png", ".gp", ".dat", ".json"} and f.stat().st_mode & 0o77 == 0 and (home / "plots").stat().st_mode & 0o77 == 0
    assert "f = 60 Гц" in X.use({"change": True, "values": {"f": "60 Гц"}}, False, hang) and hung[1][2]
    out = X.use({"change": "true", "curves": [{"name": "i_1(t)", "y": "U/50*sin(2*pi*f*t)", "axis": "i(t), А"}], "remove": ["u_3(t)"]}, False, hang); assert "i_1(t)" in out and "f = 60" in out and "u_2(t)" in out and "u_3(t)" not in out
    n = len(hung); assert X.use({"recipe": "rlc"}, True, hang).startswith("Ничего") and X.use({}, False, hang).startswith("Ошибка") and X.use({"curves": 5, "values": 3}, False, hang).startswith("Ошибка") and len(hung) == n and X.fresh()
    assert P.Plots(home / "new").use({"change": True}, False, hang).startswith("Ошибка")
    out = E.Plots(pathlib.Path(tempfile.mkdtemp())).use({"recipe": "decay", "isotopes": ["uranium"]}, False, hang); assert out.startswith("Done") and not tongue.RUSSIAN.search(out + E.note() + str(E.tool()))
with contextlib.redirect_stdout(io.StringIO()):
    assert "^{234}U" in X.use({"recipe": "decay", "isotopes": ["U-238"]}, False, hang, "построй распад урана") and "^{234}U" not in X.use({"recipe": "decay", "isotopes": ["U-238"]}, False, hang, "построй распад урана-238")
assert "график:" in console.getvalue()
for t in ("построй график синуса", "начерти трёхфазную систему", "нарисуй y = x^2", "покажи переходный процесс", "построй мне трёхфазную систему", "как заряжается RC цепь"): assert P.wanted(t), t
for t in ("please plot me three-phase system", "draw a sine", "plot me a decay uranium", "bode of this filter"): assert E.wanted(t), t
for t in ("привет, как дела?", "расскажи про кота"): assert not P.wanted(t), t

# --- her mind: the form is there when plots are spoken of, and not in between
home = pathlib.Path(tempfile.mkdtemp()); (home / "soul.md").write_text("Ты Душа."); (home / "config.json").write_text(json.dumps({"mind": "ollama", "ollama": {"model": "m", "host": "http://localhost:9", "num_ctx": 1}}))
plan, seen, read = [], [], []
def model(cfg, system, messages, exact=False, trace=None):
    seen.append([t[0] for t in cfg["tools"]]); step = plan.pop(0)
    if isinstance(step, str): yield step; return
    trace["calls"], trace["back"] = step, lambda results: [read.append(r) or {"role": "tool", "content": r} for r in results]
mind.MINDS["ollama"] = model; I = mind.Soul("ollama", home); KOT = live.Who("Kot", "U-Kot")
def say(text, *steps):
    plan[:], seen[:] = steps, []
    return "".join(I.say(f"[вс, Kot] {text}", KOT)).strip()
say("построй график", "Не могу."); assert "plot" not in seen[0]  # she is not in the world
I.easel, hung[:] = hang, []
with contextlib.redirect_stdout(io.StringIO()):
    say("Привет!", "Привет!"); assert "plot" in seen[0] or not P.wanted("Не могу.")
    say("Как дела?", "Хорошо. Хочешь, начерчу график?"); assert "plot" not in seen[0]
    assert say("Да, давай", [("plot", {"recipe": "rlc"})], "Готово!") == "Готово!" and "plot" in seen[0] and len(hung) == 1
    say("Красиво", "Спасибо."); assert "plot" in seen[0]
    bad = [("plot", {"recipe": "soup"})]; assert say("график", *[bad] * 5, "Не вышло. <tool_call>\n<function=plot>") == "Не вышло."
    # «how long» wants the working on the board and a plot: her calculator reminds her until the board is there
    read.clear(); hung.clear(); sums, desk = [(I.toolbox()[0][0], {"expression": "20*ln(3/2)"})], [("formula", {"title": "Чай", "lines": [r"t=\tau\ln\frac{3}{2}"]})]
    curve_ = [("plot", {"title": "Чай", "x": "t, мин", "y": "T, °C", "var": "t", "to": "60", "values": {"Т_0": "80 °C", "τ": "30 мин"}, "curves": ["20 + (T_0-20)*exp(-t/tau)"]})]  # τ and tau, a Russian Т and a Latin T
    say("Я заварил чай. Как долго он будет остывать?", sums, desk, sums, curve_, sums, "Минут восемь."); assert "8.1" in read[0] and "напиши решение" in read[0] and "plot" in read[1] and "начерти график" in read[2] and read[3].startswith("Готово") and "начерти" not in read[4] and "напиши" not in read[4] and len(hung) == 2, read
    # a plot with another number than the board is sent back once
    read.clear(); hung.clear(); desk[0][1]["lines"] = [r"t=30\cdot\ln\frac{80-20}{60-20}\approx 12"]; other = [("plot", {**curve_[0][1], "values": {"Т_0": "80 °C", "τ": "40 мин"}})]
    say("Я заварил чай. Как долго он будет остывать?", desk, other, curve_, "12 минут."); assert "τ = 40 мин" in read[1] and "12, 20, 30, 60, 80" in read[1] and read[2].startswith("Готово") and len(hung) == 2, read
    say("Я заварил чай. Как долго он будет остывать?", desk, other, other, "12 минут."); assert len(hung) == 4
    read.clear(); say("Сколько будет 20 на 3?", sums, "Восемь."); assert "доске" not in read[0]
    I.plots.at = 0; say("Пока", "Пока."); say("Ну всё", "Да."); assert "plot" not in seen[0]

# --- in the world
class World:
    def __init__(self): self.n, self.slots = 0, {}
    def call(self, tool, world=True, **a):
        if tool == "ls": return {"children": []}
        if tool == "bulk_build":
            self.n += 1; top = a["spec"]["slots"][0]; self.slots[f"S{self.n}"] = {k: dict(top[k]) for k in ("position", "rotation", "scale")}
            return {"ids": {**{x["id"]: x["id"] for s in a["spec"]["slots"] for x in (s, *s["components"])}, "top": f"S{self.n}"}}
        if tool == "destroy": del self.slots[a["id"]]
        if tool == "get_slot" and a["id"] not in self.slots: raise live.Gone("No element")
        if tool == "get_slot_transform": return {"global": self.slots.get(a["id"]) or {"position": dict(x=0, y=0, z=0), "rotation": dict(x=0, y=0, z=0, w=1), "scale": dict(x=1, y=1, z=1)}}
        if tool == "update_slot": self.slots[a["id"]].update({k: v for k, v in a.items() if k != "id"})
        return {"url": "local://x"}
w = World(); G = showing.Gallery(w, ("face", True), lambda: I); size = (1600, 1000)
with contextlib.redirect_stdout(io.StringIO()) as console:
    pin = lambda title, change=False: G._pin(f, title, change, size, home)
    pin("one"); G.check(); G.learn(); assert [p["title"] for p in G.plots] == ["one"] and "«one»" in G.note("", KOT) and G.ids() == ["S1"], console.getvalue()
    pin("two"); assert list(w.slots) == ["S2"]  # the new one takes the place of the old
    w.slots["S2"]["position"] = dict(x=5, y=1, z=5); w.slots["S2"]["scale"] = dict(x=2, y=2, z=2)
    pin("two, 60 Hz", True); assert list(w.slots) == ["S3"] and w.slots["S3"]["position"]["x"] == 5 and w.slots["S3"]["scale"]["x"] == 2  # where somebody has carried it
    pin("three"); assert list(w.slots) == ["S3", "S4"] and w.slots["S4"]["position"]["x"] == showing.ASIDE[0]  # the one carried away stays
    what, which, _ = G.asked("убери график", KOT); assert (what, which) == ("away", ["plots"]); G.away(plots=True); assert not w.slots and not G.plots
    seen = [True]; G.bubble = lambda: seen[0]; X = lambda: w.slots[G.plots[-1]["id"]]["position"]["x"]
    pin("beyond her bubble"); assert X() == showing.BEYOND[0]; seen[0] = False; G.aside(); assert X() == showing.ASIDE[0]; seen[0] = True; G.aside(); assert X() == showing.BEYOND[0]
    w.slots[G.plots[-1]["id"]]["position"]["x"] = 9; G.aside(); assert X() == 9  # somebody has carried it away
    G._pin(f, "high", True, (1000, 2000), home); G.away(plots=True); G._pin(f, "high", False, (1000, 2000), home); top = w.slots[G.plots[-1]["id"]]
    assert abs(top["scale"]["y"] * showing.WIDE * 2 - showing.TALL) < 1e-9 and top["position"]["y"] - showing.TALL / 2 >= showing.FLOOR - 1e-9
    seen[0] = False; G._pin(f, "narrow", False, (560, 300), home); top = w.slots[G.plots[-1]["id"]]; assert top["position"]["x"] < showing.ASIDE[0] - .3 and abs(G.plots[-1]["wide"] - 560 * showing.GRAIN * showing.LARGE) < 1e-9
    import pathlib; G.away(plots=True); board, chart = pathlib.Path("/x/boards/a.png"), pathlib.Path("/x/plots/b.png"); at = lambda: {p["title"]: (p["kind"], round(p["at"][0], 2)) for p in G.plots}
    G._pin(board, "formulas", False, size, home); G._pin(chart, "tea", False, size, home); right = showing.ASIDE[0]; assert at() == {"formulas": ("boards", right), "tea": ("plots", -showing.BEYOND[0])}, at()  # both stay, on both sides of her
    G._pin(chart, "tea 2", False, size, home); assert at() == {"formulas": ("boards", right), "tea 2": ("plots", -showing.BEYOND[0])}; G._pin(board, "formulas 2", False, size, home); assert at() == {"tea 2": ("plots", -showing.BEYOND[0]), "formulas 2": ("boards", right)}
    seen[0] = True; G.aside(); assert {x for _, x in at().values()} == {showing.BEYOND[0], -showing.BEYOND[0]}; seen[0] = False; G.aside()
    pin("four"); G.clear(); assert not w.slots
assert "показывает график: one" in console.getvalue() and "не вышел" not in console.getvalue()
print("ok")
