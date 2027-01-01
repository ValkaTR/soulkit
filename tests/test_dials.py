"""Every number and mode can be changed in words, aloud, in the console and in F4, and it is the same one everywhere: dials.py, commands.py. No Resonite, no model."""
import standin
import builtins, contextlib, io, json, pathlib, re, sys, tempfile, types
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
import commands as C, contact, dials as D, live, papers, presence, service

# nothing that is read from config.json as a number is missing in the list
SWITCHES = {"wikipedia", "physics", "compass", "caretaker"}
found = {k for f in ROOT.glob("*.py") for k in re.findall(r'(?:setting\(|settings\([^()]*(?:\([^()]*\))?[^()]*\)\.get\()"(\w+_(?:minutes|chance|lines|usd|jobs|angle|size|waits|distance|at))"', f.read_text(encoding="utf-8"))}
assert len(found) > 12 and not (found - SWITCHES - set(D.ALL)), found - set(D.ALL)
for d in D.ALL.values():
    for l, n in (("ru", d.title), ("en", d.en)):
        assert D.asked(("настройка " if l == "ru" else "setting ") + n)[1] == d.key, (d.key, n)
    assert D.shown(d.key, d.usual) and D.shown(d.key, d.usual, "en") and D.need(d.key) and D.parse(d.key, "по умолчанию") == d.usual

key = lambda t: (o := D.asked(t, ("Душа",))) and (o[1:3] if o[0] == "dial" else o)
for t, r in {"настройка болтовня 15": ("chatter_minutes", 15), "Душа, поставь настройку сон на 4:30.": ("sleep_at", "04:30"), "шепчитесь каждые десять минут": ("whisper_minutes", 10), "настройка шёпот никогда": ("whisper_minutes", 0), "болтай каждые полчаса": None,
             "ложись спать в 3 часа ночи": ("sleep_at", "03:00"), "настройка причуды 50 процентов": ("whim_chance", .5), "настройка статус невидимый": ("status", "invisible"), "настройка новости по очереди": ("news", "roles"), "set the setting chatter to fifteen": ("chatter_minutes", 15),
             "настройка размер букв 60": ("letters", 60), "настройка голограммы выкл": ("holograms", False), "настройка размер камеры 1.5": ("camera_size", 1.5), "setting sleep at 4:30": ("sleep_at", "04:30")}.items():
    o = key(t); assert (o and (o[0], D.parse(*o))) == r, (t, o)
assert key("какая у тебя настройка болтовня?") == ("chatter_minutes", None) and key("настройка громкость 5") == (None, None) and D.asked("какие у тебя настройки?") == ("list",) == D.asked("what settings do you have?")
assert key("добавь словечко «Сыр мне в уши!», когда удивлена") == ("phrases", "+ Сыр мне в уши!  когда удивлена") and key("убери словечко номер два") == ("phrases", "- 2") and key("какие у тебя смайлы?") == ("faces", "")
for t in ("иди спать", "ложись спать", "болтай со мной", "шепчитесь", "расскажи про настройки звука", "какая у тебя настройка громкости в Resonite?", "поставь чайник", "как твой дневник?", "настройки у меня сбились", ""): assert not D.asked(t), t
for k, bad in (("chatter_minutes", "999"), ("duet_lines", "никогда"), ("sleep_at", "25:00"), ("news", "громко"), ("whim_chance", "много")):
    try: D.parse(k, bad); assert False, (k, bad)
    except ValueError: pass
assert contact.is_order("настройка болтовня 15")

# commands
run = lambda t: (o := C.asked(t, ("Душа",))) and o[1]
for t, r in {"/усни": "/усни", "команда усни": "/усни", "Душа, команда «метрики»": None, "слэш метрики": "/метрики", "команда шатдаун": "/shutdown", "command sleep": "/sleep", "/враг гоблин 2": "/враг гоблин 2", "команда враг гоблин два": "/враг гоблин 2", "команда мрачные истории": "/dark",
             "команда болтает ерунду": None, "команда у нас отличная": None, "команда": None, "/me машет": "/me", "1/2": None, "усни": None}.items(): assert run(t) == r, (t, run(t))
source = (ROOT / "live.py").read_text(encoding="utf-8"); source = source[source.index("def ordered("):source.index("def door(self):")]
named = {n for m, n in re.findall(r"in \(?\*?(\w+)\.([A-Z]+)", source)}
used = [getattr(sys.modules.get(m) or __import__(m), n) for m, n in re.findall(r"\b([a-z]+)\.(SWITCH|COMMAND|STOP|SLEEP|END|AGAIN|AUTOSTART|ENEMY|PAW|SKILL|TURNS)\b", source)]
assert len(used) > 20 and all(C.find(x) for those in used for x in those)
for c in C.ALL:
    for n in c.names: assert C.find(n) is c, n
find = lambda t: C.waits(*C.asked(t))
assert find("/shutdown") and find("/служба остановить") and not find("/служба журнал") and not find("/усни") and find("/перезагрузка") and not find("/тело")

# the same value from all four sides
root = pathlib.Path(tempfile.mkdtemp()); a, b = root / "a_ru", root / "a_en"
for h, d in ((a, {"selves": {"en": "a_en"}}), (b, {"self_of": "a_ru"})): h.mkdir(); (h / "character.json").write_text(json.dumps(d)); (h / "config.json").write_text('{"mine": 1}')
says, board, out = [], [], io.StringIO()
def world(**k):
    x = live.Life.__new__(live.Life); x.__dict__.update(lang="ru", flesh=types.SimpleNamespace(home=a), duet=None, w=types.SimpleNamespace(name=""), tell=lambda t, **k: says.append(t), bubble=lambda t, **k: board.append(t), remarked=5, asked_for=(None, 0), asker=None); return x
H = live.House.__new__(live.House); H.life = L = world(); H.real = H.outside = False; given = []; H.give = lambda e: given.append(e) or e[3](); H.selves = {"ru": types.SimpleNamespace(home=a, cfg={}, me=types.SimpleNamespace(name="Душа"))}
L.isk = types.SimpleNamespace(command=H.command, people=types.SimpleNamespace(key=lambda w: None), cfg={})
now = lambda k="chatter_minutes": D.get(a, k)
with contextlib.redirect_stdout(out):
    L.turned(D.asked("настройка болтовня 15")); assert now() == 15 and D.get(b, "chatter_minutes") == 15 and says[-1] == "Готово. «Болтовня»: 15 мин." and json.loads((a / "config.json").read_text())["mine"] == 1
    H.typed("/настройка болтовня 20"); assert now() == 20 and "«Болтовня»: 20 мин" in out.getvalue()
    L.commanded(*C.asked("команда настройка болтовня двадцать пять")); assert now() == 25 and "25 мин" in says[-1]
    desk = papers.Desk([a, b], lambda job: job(), None, None, None, None, list, H.command); go = lambda title: (setattr(desk, "trail", []), desk.look(), setattr(desk, "at", next(i for i, r in enumerate(desk.rows) if title in (r.text, r.label))), desk.press("send"))
    go("Числа и режимы"); at = lambda k: setattr(desk, "at", list(D.ALL).index(k)); at("chatter_minutes"); assert desk.here().text == "25 мин"
    desk.press("+"); assert now() == 26 == D.get(b, "chatter_minutes") and desk.here().text == "26 мин"; desk.press("send"); assert desk.line.text == "26 мин"; desk.write("каждые 9 минут"); assert now() == 9
    desk.line = None; desk.press("undo"); assert now() == 26 == D.get(b, "chatter_minutes"), desk.said
    at("status"); desk.press("send"); assert presence.mode(a) != presence.USUAL; at("sleep_at"); desk.press("-"); assert now("sleep_at") == "04:45"; desk.press("send"); desk.write("99"); assert desk.line and "4:30" in desk.said; desk.line = None
    for k in D.ALL: at(k); desk.press("+"); desk.press("-"); assert not desk.said.startswith("не вышло"), (k, desk.said)
    assert all(desk.hint() and desk.list_() is None for k in D.ALL if not at(k))
    # what belongs to the world goes with it
    L.dial("status", "busy"); assert L.remarked == 0
    L.turned(("list",)); assert "Болтовня: 26 мин" in board[-1]; L.turned(D.asked("настройка громкость 5")); assert "не знаю" in says[-1]
    L.turned(D.asked("добавь словечко Сыр мне в уши!, когда удивлена")); assert "Сыр мне в уши!" in (a / "catchwords.txt").read_text()
    # money and the big switch ask first; only then it is done
    L.turned(D.asked("настройка деньги claude 7")); assert now("claude_daily_usd") == 3 and "Точно" in says[-1] and L.asked_for[0].startswith("/настройка")
    L.commanded(C.find("настройка"), L.asked_for[0], True); assert now("claude_daily_usd") == 7
    off = []; service.off = lambda *a: off.append(a) or "сначала дневник"
    L.commanded(*C.asked("/shutdown")); assert not off and "Точно" in says[-1]; L.commanded(C.find("/shutdown"), L.asked_for[0], True); assert off and says[-1] == "сначала дневник"
    L.commanded(None, "/абвгд"); assert "не знаю" in says[-1]
    # F4, the page of commands
    go("Команды"); desk.at = 0; desk.press("send"); assert desk.line.text == "/команды"; desk.write("/команды"); assert len(desk.rows) > 15 and "/усни" not in desk.said; desk.press("escape"); assert desk.commands()
    desk.press("send"); desk.write("/настройка болтовня 30"); assert now() == 30 and "30 мин" in desk.said
    # the lists of faces and catchwords: Insert and Delete, twice
    import catchwords, smiley
    for mod, line, name in ((smiley, ">:3 задумала шалость", ">:3"), (catchwords, "Пик-пик  радость", "Пик-пик")):
        mod.begin(a, "ru"); f = a / mod.NAME; title = next(t for g, x, t, h in papers.Papers(a).shelf() if x == f); go(title); n = len(desk.rows); assert "Insert добавить" in desk.hint() and "Delete удалить" in desk.hint()
        desk.press("insert"); desk.write(line); assert name in mod.parsed(f.read_text()) and len(desk.rows) == n + 1, desk.said
        desk.at = next(i for i, r in enumerate(desk.rows) if name in r.text); desk.press("delete"); assert name in mod.parsed(f.read_text()); desk.press("delete"); assert name not in mod.parsed(f.read_text()) and len(desk.rows) == n, desk.said
        desk.press("undo"); assert name in mod.parsed(f.read_text()), desk.said
        desk.press("insert"); desk.write("  "); assert len(desk.rows) == n + 1
for l in D.SAYS.values(): assert l.keys() == D.SAYS["ru"].keys()
print("ok")
