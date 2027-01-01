"""The terminal output: plain without a terminal, exact widths, nothing dangerous from people, and a terminal left in order."""
import standin
import contextlib, datetime, io, os, pathlib, pty, re, select, shutil, subprocess, sys, tempfile, time, types
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
import caretaker, character, console as c, live, state, tongue

# without a terminal everything is as plain as before
now, out = datetime.datetime(2026, 1, 2, 3, 4, 5), io.StringIO()
with contextlib.redirect_stdout(out):
    assert not c.start(); c.heard("[пт, Kot] привет", "Kot", "привет", False); c.heard("[пт, Kot] ага", "Kot", "ага", False, True); c.spoke("Душа", "Буп!", False); c.spoke("Душа", "Привет")
    c.pressed(now, 'гость "Kot"', "Kot", "boop"); c.crossed("Kot", True); c.thinking("said"); c.thought("said", 1, 1, {}, None); c.live(dict); c.goodbye(None); c.restore()
assert out.getvalue().splitlines() == ["[пт, Kot] привет", "[пт, Kot] ага (молча)", "душа: Привет", '[03:04:05, гость "Kot"] boop'], out.getvalue()

# words of people cannot steer the terminal
assert c.clean("a\x1b[2Jb\x1b]0;title\x07c\u202ed\x9b\re\x00") == "abcde"
for text in ("слово " * 40, "оченьдлинноеслово" * 20, "🐭мышь" * 30, "    отступ и ещё много слов дальше " * 4, "", "a\nb", "漢" * 50):
    for room in (20, 33, 80):
        rows = c.wrap(text, room); assert all(c.width(r) <= room for r in rows), (text, room, rows)
        assert re.sub(r"\s", "", "".join(rows)) == re.sub(r"\s", "", text)
assert c.width(c.fit("漢字漢字", 5)) == 5 and c.cut("абв", 3) == "абв" and c.plain("<color=red>[RU] Кофе 🐭</color>\u200b") == "[RU] Кофе"
assert all(len(rows) in (9, 12) for rows in c.LETTERS.values()) and len({len(r) for r in c.MOUSE}) == 1 and len(c.big("Душа")) == 3 and c.big("Bob") is None
assert c.count(1, "буп", "бупа", "бупов") == "1 буп" and c.count(12, "буп", "бупа", "бупов") == "12 бупов" and c.count(23, "буп", "бупа", "бупов") == "23 бупа"

# each kind of line finds its subject
class Tty(io.StringIO):
    isatty = lambda self: True
bare = lambda text: re.sub(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|[78])", "", text).replace("\r", "")
def shown(f):
    s = c.Screen(Tty()); c.screen = s
    try: f(s)
    finally: c.screen = None
    return bare(s.out.getvalue())
for line, subject, rest in (("дневник: Был дождь", "дневник", "Был дождь"), ("голос готов", "голос", "голос готов"), ("claude: add_slot {\"a\": 1}", "Claude", "add_slot"), ("claude: done  Готов куб ($0.2, 4 с)", "Claude", "готово. Готов куб"), ("claude: failed said нет", "предупреждение", "Claude: не получилось"),
                            ("пьедестал, не вышло: ValueError('x')", "предупреждение", "пьедестал: не вышло"), ("[03:04:05] смотритель: Жду", "смотритель", "Жду"), ("карточка Kot: + дождь", "карточка", "Kot: + дождь"), ("карточка подождёт: со мной заговорили", "карточка", "карточка подождёт"), ("что-то новое", "·", "что-то новое"),
                            ('состояние: {"mood": "рада"}', "настроение", "настроение: рада"), ("словарь: {битый", "словарь", "{битый"), ("мир переименовали: «a» → «b»", "жизнь", "мир переименовали"), ("звук не сохранился: x", "предупреждение", "пьедестал: звук")):
    got = shown(lambda s: s.printed(line)); assert re.search(rf"\s{re.escape(c.named(subject, False))} [│┃] {re.escape(rest)}", got), (line, got)
# one exchange in one piece: the words, how she came to the answer, the answer. Other thoughts wait until after it
def talk(s): c.thinking("said"); assert "ответ" in s.doing()[0]; c.thought("said", 3.2, .8, {"tokens_in": 8000, "tokens_out": 192}, None, 16384); c.spoke("Душа", "Привет")
def whole(s): c.heard("", "Kot", "съешь меня", False); s.printed("кубик: 14 из 20"); c.thought("state", 1, None, {}, "interrupted"); s.printed("добыча: на воле → внутри"); talk(s); c.heard("", "Kot", "ой", False)
got = shown(whole); order = [got.index(x) for x in ("───", "съешь меня", "*кубик* │ 14 из 20", "*добыча* │ на воле → внутри", "*инфо* │ 3,2 с · первое слово через 0,8 с", "[Душа] ┃ Привет", "настроение: прервана", "[Kot] ┃ ой")]
assert order == sorted(order) and "контекст 50%" in got and sum(x.startswith("───") for x in got.split("\n")) == 3, got
assert sum(x.startswith("───") for x in shown(lambda s: (talk(s), c.heard("", "Kot", "ой", False))).split("\n")) == 1  # never two lines in a row
assert "*инфо* │ 1,0 с" in shown(lambda s: (c.thought("said", 1, None, {}, None), s.printed("слух готов")))
# F2: only the conversation and what went wrong; again, and everything is back
keep, c.HERE = c.HERE, pathlib.Path(tempfile.mkdtemp())
s = c.Screen(Tty()); c.screen = s
s.printed("голос готов"); c.heard("", "Kot", "привет, мышь", True); c.spoke("Душа", "Привет, Kot"); s.printed("дневник: Был Kot"); s.printed("пьедестал, не вышло: ValueError('x')"); s.printed("  File x", True)
def after(f): n = len(s.out.getvalue()); f(); return bare(s.out.getvalue()[n:])
got = after(s.turn); assert all(x in got for x in ("только разговор", "привет, мышь", "Привет, Kot", "пьедестал: не вышло", "File x")) and not any(x in got for x in ("голос готов", "Был Kot", "голосом")), got
assert (c.HERE / ".console").read_text() == "talk" and "F2  Показать всё" in bare(s.keys(120))
assert after(lambda: s.printed("слух готов")) == "" and "ещё" in after(lambda: c.heard("", "Kot", "ещё", False))
got = after(s.turn); assert all(x in got for x in ("всё вместе", "голос готов", "Был Kot", "слух готов", "ещё")) and got.index("голос готов") < got.index("привет, мышь") < got.index("ещё") and (c.HERE / ".console").read_text() == "all"
c.screen = None; shutil.rmtree(c.HERE); c.HERE = keep
# PgUp: the history stands still while more comes, and at the end everything is there once
c.HERE = pathlib.Path(tempfile.mkdtemp()); s = c.Screen(Tty()); c.screen = s; s.source = dict; size = c.shutil.get_terminal_size; c.shutil.get_terminal_size = lambda *a: os.terminal_size((90, 23))
class Glass:
    """A terminal, as far as the console needs one."""
    def __init__(g): g.rows, g.y, g.kept, g.top, g.gone = [""] * 23, 0, 0, (0, 22), []
    def feed(g, text):
        for t in re.findall(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b.|[^\x1b]", text, re.S):
            if t == "\n":
                if g.y == g.top[1]: g.gone.append(g.rows.pop(g.top[0])); g.rows.insert(g.top[1], "")
                else: g.y = min(22, g.y + 1)
            elif t == "\x1b7": g.kept = g.y
            elif t == "\x1b8": g.y = g.kept
            elif t == "\x1b[J": g.rows[g.y:] = [""] * (23 - g.y)
            elif t == "\x1b[2K": g.rows[g.y] = ""
            elif t == "\x1b[H": g.y = 0
            elif m := re.fullmatch(r"\x1b\[(\d+);1H", t): g.y = int(m[1]) - 1; g.rows[g.y] = "" if g.y > 19 else g.rows[g.y]
            elif m := re.fullmatch(r"\x1b\[(\d+);(\d+)r", t): g.top, g.y = (int(m[1]) - 1, int(m[2]) - 1), 0
            elif t == "\x1b[r": g.top, g.y = (0, 22), 0
            elif m := re.fullmatch(r"\x1b\[(\d+)A", t): g.y -= int(m[1])
            elif t[0] not in "\x1b\r": g.rows[g.y] += t
glass, fed = Glass(), 0
def look():
    global fed
    text = s.out.getvalue(); glass.feed(text[fed:]); fed = len(text); return [m[0] for r in glass.rows for m in [re.search(r"строка \d+", r)] if m]
line = lambda n: f"строка {n}"
s.raw(["панель"])
for n in range(60): s.printed(line(n))
assert look() == [line(n) for n in range(41, 60)], look()
s.scroll(1); assert look() == [line(n) for n in range(22, 42)] and "ниже ещё" in glass.rows[20], (look(), glass.rows)
for n in range(60, 65): s.printed(line(n))
s.foot(); assert look() == [line(n) for n in range(22, 42)] and "5 новых" in glass.rows[20]
s.scroll(2); look(); assert "панель" in glass.rows[0]; s.scroll(1); assert look()[0] == line(0)
s.scroll(-1); assert look()[-1] == line(36); s.scroll(0); assert look() == [line(n) for n in range(46, 65)] and s.view is None and "Душа" not in glass.rows[0]
s.printed(line(65)); assert look() == [line(n) for n in range(47, 66)] and [x for x in map(lambda r: re.search(r"строка \d+", r), glass.gone) if x][-1][0] == line(46)
s.scroll(-1); assert s.view is None; s.scroll(1); s.turn(); assert s.view is None and look() == []; s.turn(); assert look()[-1] == line(65)
t = s.typing; t.feed("мышь".encode()); s.foot(); look(); assert "❯ мышь" in glass.rows[21]
for text, at in (("", 0), ("привет", 3), ("漢字 " * 60, 90), ("а" * 500, 0), ("а" * 500, 500), ("a\nb", 1)):
    t.text, t.at = text, at
    for room in (30, 90): assert c.width(bare(s.entry(room))) <= room, (text, room)
# looked at from a new terminal of the same size: it must be told anew which lines stand still
t.text, t.at = "", 0; glass = Glass(); s.keyed([("redraw",)]); assert look() == [line(n) for n in range(47, 66)]
for n in range(66, 75): s.printed(line(n)); s.foot()
assert look() == [line(n) for n in range(56, 75)] and sum("❯" in r for r in glass.rows) == 1 and "❯" in glass.rows[21] and sum("♥" in r for r in glass.rows) == 1, glass.rows
c.shutil.get_terminal_size = size; c.screen = None; shutil.rmtree(c.HERE); c.HERE = keep

# the line for typing
import typed
T = typed.Line(); f = lambda text, **k: T.feed(text if isinstance(text, bytes) else text.encode(), **k)
assert f("прт") == [] and f("\x1b[D\x1b[Dи") == [] and T.text == "пирт" and f("\x1b[H\x1b[3~\x1b[Fы") == [] and T.text == "ирты" and f("\r") == [("send", "ирты")] and T.text == ""
raw = "ё🐭".encode(); assert f(raw[:1]) == [] and T.text == "" and f(raw[1:4]) == [] and T.text == "ё" and f(raw[4:]) == [] and T.text == "ё🐭"
f("\x15один два три"); f("\x17"); assert T.text == "один два " and T.cut == "три"; f("\x1b[1;5D\x19"); assert T.text == "один тридва "; f("\x01\x0b"); assert T.text == ""
f("второе\r"); f("черновик"); f("\x1b[A"); assert T.text == "второе"; f("\x1b[A\x1b[A\x1b[A"); assert T.text == "ирты"; f("!\x1b[B\x1b[B"); assert T.text == "черновик"; f("\x1b[B"); assert T.text == "черновик"
assert f("\x15\x1b[") == [] and f("5~") == [("page up",)] and f("\x1b[6~\x1b[1;5H\x1bOQ\x1b[13~\r") == [("page down",), ("oldest",), ("talk",), ("door",), ("newest",)]
assert f("\x1b") == [] and f("", over=True) == [("escape",)] and f("a") == [] and T.text == "a" and f("\x1b[200~раз\r\nдва\x1b[31m") == [] and T.text == "a" and f("\x1b[201~") == [] and T.text == "aраз\nдва"
f("\x15" + "я" * 9000); assert len(T.text) == typed.LONGEST

# the lines at the bottom fill the window exactly, whatever is in them
s = c.Screen(Tty()); s.now = {"name": "Душа RU", "world": "<b>Кофе 🐭 漢字</b>" * 5, "people": 4, "mood": "озорная", "energy": .5, "context": .83, "card": (30, 32), "money": 16.7}
for room in (30, 80, 101, 166, 240): assert c.width(bare(s.state(room))) == c.width(bare(s.keys(room))) == room, room
assert "$16.70" in bare(s.state(240))

# what live.py tells it: a state.json broken by hand is reported once
home = pathlib.Path(tempfile.mkdtemp()); (home / "state.json").write_text("{")
L = object.__new__(live.Life); L.isk = types.SimpleNamespace(can=lambda _: True, home=home, state=state.State(home)); L.selves = {"ru": L.isk}; L.w = types.SimpleNamespace(name="Кофе"); L.asleep = L.answering = False; L.mouth = None; L.here = {"U-1": "Kot"}
with contextlib.redirect_stdout(io.StringIO()) as out: a, b = L.shown(), L.shown()
assert out.getvalue().count("state.json") == 1 and "mood" in a and "mood" not in b and a["people"] == 1 and a["money"] is None
(home / "state.json").unlink(); L.answering = True; d = L.shown(); assert d["mood"] and d["doing"] == c.DOING["answering"] and L.shown()["mood"]
# her English self keeps her wishes under English words, and the same bound function goes on asking
import json
english = tongue.family("en").state; size = next(k for k, v in english.WISHES.items() if v[1] is None); assert size == "dream"
(home / "state.json").write_text(json.dumps({"energy": .5, "warmth": .6, "at": "", "mood": "", "feeling": None, "thought": None, "interest": None, "wishes": [{"size": size, "text": "to feel rain", "why": "", "since": "2026-01-01", "steps": []}]}))
before = (home / "state.json").read_text(); ask = L.shown; L.isk = types.SimpleNamespace(can=lambda _: True, home=home, state=english.State(home)); L.selves = {"ru": L.isk}
with contextlib.redirect_stdout(io.StringIO()) as out: d = ask()
assert out.getvalue() == "" and d["mood"] and (home / "state.json").read_text() == before

# in a real terminal: the welcome, the bottom lines, and everything in order again even after a violent end
(home / "live.py").write_text(f"import sys, os, time; sys.path.insert(0, {str(ROOT)!r})\nimport caretaker, console, pathlib\nconsole.HERE = pathlib.Path(__file__).parent; caretaker.ask = lambda t, **k: {{'focusedWorld': 'Кофе'}} if t == 'session_info' else {{'users': [1, 2]}}; console.start(); caretaker.welcome([]); print('голос готов'); console.live(lambda: {{'people': 3}}, lambda t: print('пришло:', repr(t)), lambda: print('дверь: нажата'), name='Душа'); time.sleep(2.5); print('живу в мире Кофе'); os.kill(os.getpid(), 9)\n")
(home / "go.py").write_text(f"import sys, pathlib; sys.path.insert(0, {str(ROOT)!r})\nimport caretaker, console\ncaretaker.HERE = pathlib.Path({str(home)!r})\n"
                            "console.start(); caretaker.Caretaker([]).run()\n")
master, slave = pty.openpty(); import fcntl, struct, termios; was = termios.tcgetattr(slave)[3]; fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 120, 0, 0))
p = subprocess.Popen([sys.executable, "-B", home / "go.py"], stdin=slave, stdout=slave, stderr=slave, start_new_session=True, preexec_fn=lambda: fcntl.ioctl(0, termios.TIOCSCTTY, 0), env={**{k: v for k, v in os.environ.items() if k != "NO_COLOR"}, "TERM": "xterm-256color"}); data, sent, quiet = b"", False, None
with contextlib.suppress(OSError):
    while p.poll() is None or select.select([master], [], [], .2)[0]:
        if select.select([master], [], [], .1)[0]: data += os.read(master, 65536)
        if not sent and "Только разговор".encode() in data:
            for _ in range(20):
                if not termios.tcgetattr(slave)[3] & termios.ECHO: break
                time.sleep(.05)
            quiet = not termios.tcgetattr(slave)[3] & termios.ECHO; os.write(master, b"\x1bOQ"); time.sleep(.3); os.write(master, "привеь\x7fт\x1b[200~, мышь\nкак ты\x1b[201~\r".encode() + b"\x1bOR\x1b[5~"); time.sleep(.3); os.write(master, b"\x1b[6~\x1b[6~\x1bOQ"); sent = True
assert quiet and termios.tcgetattr(slave)[3] == was  # her keys are not echoed; after the violent end everything is as it was
os.close(slave); assert (home / ".console").read_text() == "all"
p.wait(20); text = data.decode(); plain = bare(text)
assert "Проверка" in plain and "открыт мир «Кофе», в нём 2 человека" in plain and "голос готов" in plain and "живу в мире Кофе" in plain and "только разговор" in plain and "гостей 3" in plain and "закончила" in plain, plain
assert "'привет, мышь\\nкак ты'" in plain and "*дверь* │ нажата" in plain and text.rindex("\x1b[?2004l") > text.rindex("\x1b[?2004h"), plain
assert "\x1b[1;37r" in text and text.rindex("\x1b[r") > text.rindex("\x1b[1;37r") and text.rindex("\x1b[?25h") > text.rindex("\x1b[?25l")
assert all(c.width(r) <= 120 for r in plain.split("\n") if "║" in r) and len({c.width(r) for r in plain.split("\n") if r.startswith(" ║")}) == 1
shutil.rmtree(home)
print("CONSOLE OK")
