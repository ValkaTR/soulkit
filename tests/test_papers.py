"""Her notes in the console: read and mended without JSON, never broken, never against her own hand; and the terminal comes back from the editor."""
import standin
import fcntl, json, os, pathlib, pty, re, select, shutil, stat, struct, subprocess, sys, tempfile, termios, time
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
import papers, people

home, UP, DOWN = pathlib.Path(tempfile.mkdtemp()), "before", "after"
(home / "profiles").mkdir(); (home / "album").mkdir()
prof = home / "profiles/U-kot.json"
prof.write_text(json.dumps({"name": "Kot", "call": ["Котя"], "messages": 7, "last_seen": "2026-12-28 10:00", "facts": [{"text": "любит рыбу", "secret": False, "since": "2026-12-01"}, {"text": "боится огурцов", "secret": True, "since": "2026-12-02"}], "limits": [], "style": ["коротко"]}, ensure_ascii=False, indent=2) + "\n"); prof.chmod(0o600)
(home / "soul.md").write_text("# Душа\nмышка\n\n## Характер\n- добрая\n"); (home / "diary.md").write_text("\n### 2026-12-26 14:19\nдождь\n\n### 2026-12-27 10:00\nснег\n")
(home / "state.json").write_text(json.dumps({"energy": .5, "mood": "игриво", "wishes": []}, ensure_ascii=False, indent=2)); (home / "beliefs.json").write_text(json.dumps({"questions": [{"q": "Есть ли душа?", "view": "есть", "sure": 1}]}, ensure_ascii=False))
(home / "album/album.jsonl").write_text('{"file": "a.jpg", "at": "2026-12-26 10:00", "title": "Кот"}\n{"file": "b.jpg", "at": "2026-12-27 10:00", "view": "ёлка", "fave": false}\n'); (home / "album/b.jpg").write_bytes(b"x")
(home / "config.json").write_text('{\n  "_mind": "which mind",\n  "mind": "ollama", "deep": {"a": 1, "b": [1, 2]}\n}\n')
jobs, seen, text = [], [], [None]
D = papers.Desk([home], jobs.append, lambda f: seen.append(f) or True, lambda f, line: seen.append((f.name, line)) or text[0])
def go(*keys):
    for k in keys: assert D.feed(k.encode()) is True
    return D
ENTER, ESC, DEL, INS, UNDO, SPACE, DN = "\r", "\x1b[D", "\x1b[3~", "\x1b[2~", "\x1a", " ", "\x1b[B"
def work():
    assert jobs and "освободится" in D.said
    while jobs: jobs.pop(0)()
def into(*titles):
    D.trail, D.at, D.line = [], 0, None; D.look()
    for t in titles: D.at = next(i for i, r in enumerate(D.rows) if t in (r.label, r.text) or t in r.text); go(ENTER)
load = lambda: json.loads(prof.read_text())

# the shelf, a person, a fact: open, mend, add, delete, take back
assert [(r.group, r.text) for r in D.rows][:4] == [("Люди", "Люди"), ("Она сама", "Настроение и желания"), ("Она сама", "Душа"), ("Она сама", "Во что верит сама")] and not any("EN" in r.text for r in D.rows) and "вопрос" not in D.title()
into("Люди"); assert D.rows[0].text == "Котя" and "сообщений 7" in D.rows[0].note
into("Люди", "Котя", "что рассказал"); assert D.rows[0].text == "боится огурцов" and D.rows[0].secret and D.rows[1].text == "любит рыбу" and D.title() == "Её записи › Люди › Котя › что рассказал"
go(DN, ENTER); assert D.rows[0].label == "текст"; go(ENTER); assert D.line.text == "любит рыбу"; go(" и сыр", ENTER); work()
assert load()["facts"][0]["text"] == "любит рыбу и сыр" and D.said == "сохранено" and stat.S_IMODE(prof.stat().st_mode) == 0o600 and D.rows[0].text == "любит рыбу и сыр"
go(DN, ENTER); work(); assert load()["facts"][0]["secret"] is True  # yes and no change at once
go(UNDO); work(); go(UNDO); work(); assert load()["facts"][0] == {"text": "любит рыбу", "secret": False, "since": "2026-12-01"} and "profiles" not in D.said
go(ESC); go(DEL); assert "ещё раз" in D.said and not jobs; go(DN); go(DEL); assert not jobs; go(DEL); work(); assert len(load()["facts"]) == 1; go(UNDO); work(); assert len(load()["facts"]) == 2
into("Люди", "Котя", "просьбы и границы"); assert D.rows == []; go(INS, "не звать котиком", ENTER); work(); x = load()["limits"][0]; assert x["text"] == "не звать котиком" and x["secret"] is False and x["since"]
into("Люди", "Котя", "как с ним говорить"); go(INS, "тепло", ENTER); work(); assert load()["style"] == ["коротко", "тепло"]
into("Люди", "Котя"); D.at = next(i for i, r in enumerate(D.rows) if r.label == "позывной"); go(ENTER, "котик", ENTER); work(); assert "не похоже" in D.said and "callsign" not in load()  # there before it is told
go(ENTER, "es1abc", ENTER); work(); assert load()["callsign"] == "ES1ABC" and D.said == "сохранено"; go(ENTER, *"\x7f" * 6, ENTER); work(); assert load()["callsign"] == ""
P = people.People(home, "ValkaTR"); assert P.load("U-kot")["limits"][0]["text"] == "не звать котиком" and len(P.load("U-kot")["facts"]) == 2  # and she can read it

# numbers stay numbers; Escape changes nothing; she was quicker
into("Настроение и желания", "силы"); assert D.line.text == "0.5"; go("x", ENTER); assert "нужно число" in D.said and D.line; go("\x15" + "0,8", ENTER); work(); assert json.loads((home / "state.json").read_text())["energy"] == .8
into("Настроение и желания", "настроение"); go("!!"); D.feed(b"\x1b"); D.feed(b"", True); assert D.line is None and not jobs and "не изменено" in D.said
into("Настроение и желания", "настроение"); (home / "state.json").write_text('{"energy": 0.8, "mood": "сонно", "wishes": []}'); go("!", ENTER); work(); assert "сама это только что изменила" in D.said and "сонно" in (home / "state.json").read_text()
into("Во что верит сама"); assert D.rows[0].text == "Есть ли душа? → есть" and not D.may_add() and "Insert" not in D.hint(); go(INS); assert D.line is None

# settings keep their look, and their explanations stand beside them
into("Свои настройки"); assert D.rows[0].label == "mind" and D.rows[0].note == "which mind"; go(ENTER, "\x15claude", ENTER); work(); assert (home / "config.json").read_text() == '{\n  "_mind": "which mind",\n  "mind": "claude", "deep": {"a": 1, "b": [1, 2]}\n}\n'

# her skills: one switch for each, in plain words, for both of her selves; it holds from her next start
import character, features
names = [k for g in papers.SKILLS.values() for k, *_ in g]; assert sorted(names) == sorted([*features.ALL, *papers.OWN]) and all(len(x) == 3 and x[1] for g in papers.SKILLS.values() for x in g)
into("Умения"); assert D.title() == "Её записи › Умения" and [r.label for r in D.rows[:2]] == ["Беседа", "Игры в истории"] and all(r.value is papers.Papers(home).able(r.path[0]) for r in D.rows) and "переключить" in D.hint() and "Delete" not in D.hint()
kept, off = (home / "config.json").read_text(), [r.label for r in D.rows if not r.value]; assert "Гуляет сам" in off
def flip(title): D.at = next(i for i, r in enumerate(D.rows) if r.label == title); go(ENTER); work(); return D.rows[D.at]
r = flip("Графики"); assert r.text == "авто" and "Спит" in D.said and features.state(character.settings(home), "plots") == "auto" and features.on(character.settings(home), "plots"); go(UNDO); work(); flip("Графики")
assert flip("Графики").text == "выключено" and "выключено" in D.said and json.loads((home / "config.json").read_text()) == {**json.loads(kept), "features": {"plots": False}} and not features.on(character.settings(home), "plots") and features.on(character.settings(home), "radio")
assert flip("Голос").value is False and character.settings(home)["voice"] is False and flip("Графики").text == "включено"; go(UNDO); work(); assert D.rows[D.at].text == "выключено"; [(go(UNDO), work()) for _ in range(3)]; assert (home / "config.json").read_text() == kept and [r.label for r in D.rows if not r.value] == off
go(DEL); go(INS); assert not jobs and D.line is None
two = pathlib.Path(tempfile.mkdtemp()); pair = papers.Desk([home, two], lambda job: job(), None, None); pair.trail, pair.at = [("Умения", home / "config.json", ("features",), 0)], 0; pair.look(); pair.feed(ENTER.encode())
assert not any(features.on(character.settings(h), "chat") for h in (home, two)) and stat.S_IMODE((two / "config.json").stat().st_mode) == 0o600; pair.feed(UNDO.encode()); assert not (home / "config.json").read_text().count("features") and not (two / "config.json").exists()

# pictures: the newest first, Space shows one, none is deleted here
into("Альбом"); assert D.rows[0].text == "ёлка"; go(SPACE); assert seen[-1] == home / "album/b.jpg"; go(DEL); go(DEL); assert not jobs and "не удаляю" in D.said; go(ENTER); go(SPACE); assert len(seen) == 2
D.at = next(i for i, r in enumerate(D.rows) if r.label == "на полке любимых"); go(ENTER); work(); assert json.loads((home / "album/album.jsonl").read_text().splitlines()[1])["fave"] is True

# texts: by their headings; what she adds to her diary meanwhile stays; nothing typed is lost
into("Душа"); assert [r.label for r in D.rows] == ["Душа", "Характер"] and D.rows[1].line == 4; text[0] = "# Душа\nмышка\n"; go(DN, ENTER); assert seen[-1] == ("soul.md", 4); work(); assert (home / "soul.md").read_text() == text[0]
text[0] = " \n"; go(ENTER); assert not jobs and "пустым" in D.said; text[0] = None; go(ENTER); assert not jobs
into("Дневник"); assert D.rows[0].text == "снег"; text[0] = "\n### 2026-12-26 14:19\nливень\n"; go(ENTER); (home / "diary.md").open("a").write("\n### 2026-12-28 10:00\nновое\n"); work(); got = (home / "diary.md").read_text(); assert "ливень" in got and "новое" in got and "снег" not in got
text[0] = "моё"; go(ENTER); (home / "diary.md").write_text("совсем другое"); work(); assert "unsaved_" in D.said and next(home.glob("unsaved_*")).read_text() == "моё" and (home / "diary.md").read_text() == "совсем другое"
D.trail, D.at = [], 0; D.look(); assert D.feed(b"\x1bOS") is False and D.feed("щ".encode()) is True and D.feed(b"\x1b[200~left\x1b[201~") is True
(home / "beliefs.json").write_text("{битый"); into("Во что верит сама"); assert D.rows == [] and "не открывается" in D.said; go(ENTER, DEL, INS)

# the list stands still while one goes through it; what is too long for its line stands below
import io, types, console as c
s = c.Screen(io.StringIO()); bare = lambda t: re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", t); R = papers.Row
def sheet(rows, at, high=20, room=60): s.pane = types.SimpleNamespace(rows=rows, here=lambda: rows[at] if rows else None, title=lambda: "Записи"); out = [bare(x) for x in s.sheet(high, room)]; assert len(out) == high and all(c.width(x) <= room for x in out), out; return out
short, long = [R(f"строка {n}", note="пояснение") for n in range(9)], [R("слово " * (5 + 30 * (n % 2)) + f"конец {n}", "имя" * (n % 3), "2026-12-28", secret=n % 4 == 0) for n in range(50)]
for rows in (short, long): assert len({tuple(x[2:] for x in sheet(rows, at)[:12]) for at in range(9)}) == 1
got = sheet(long, 1); assert any("конец 1" in x for x in got[13:]) and got[2].startswith("▌ ") and not any("пояснение" in x for x in sheet(short, 1)[11:])
s.top = 0; assert "конец 48" in " ".join(sheet(long, 48)) and any(x.startswith("▌ ") for x in sheet(long, 48)) and "пусто" in " ".join(sheet([], 0))

# a game with rules: in plain words, and never against the rules
import dnd
g = dnd.begin(); g["heroes"] = {"host": dnd.hero("Бобик", "fighter"), "npc1": {**dnd.hero("Бруно", "cleric", "барсук"), "npc": "ворчун"}}; g.update(back={"x": 1}, learn=["host"], tale={"title": "Т", "hook": "з", "scenes": ["а", "б", "в"], "end": "ф", "prize": "п"})
g["foes"] = [{"id": "goblin warrior", "of": "Зуб", "name": "Зуб", "hp": 5, "max": 10, "far": False, "on": {}}]
(home / "stories.json").write_text(json.dumps([{"id": 1, "title": "D&D: Т", "with": {"host": {"name": "ValkaTR", "as": ""}}, "past": [], "open": [], "on": True, "last": "2026-12-29 05:20", "game": g}], ensure_ascii=False, indent=2) + "\n")
game = lambda: json.loads((home / "stories.json").read_text())[0]["game"]; hero = lambda: game()["heroes"]["host"]
def put(label, typed_):
    D.at = next(i for i, r in enumerate(D.rows) if r.label == label); go(ENTER); assert D.line, label; go("\x15" + typed_, ENTER)
    if jobs: work()
    return D.said
into("Бобик"); assert D.title() == "Её записи › Бобик (играет ValkaTR)" and D.rows[0].label == "здоровье" and D.rows[0].text == "12"  # two steps from the first page to the health
into("Зуб"); assert D.rows[0].text == "5"; go(ESC); assert [r.label or r.text for r in D.rows[:4]] == ["Бобик", "Бруно", "Зуб", "Ход игры"] and D.rows[0].group == "D&D: Т" and D.rows[4].group == "Люди" and "здоровье 5 из 10" in D.rows[2].text and D.rows[2].note == "ВРАГ" and [r.note for r in D.rows[:2]] == ["играет ValkaTR", "выдуманный спутник"]
D.at = 0; assert "+ − здоровье" in D.hint() and "Delete" in D.hint(); go("-", "-", "\x1bOm"); assert len(jobs) == 3; work(); assert hero()["hp"] == 9 and D.said == "здоровье: 9"; go("\x1bOk", "+", "+"); work(); assert hero()["hp"] == 12; go("+"); work(); assert "от 0 до 12" in D.said and hero()["hp"] == 12
assert "при нём ничего" in D.rows[2].text; D.at = 2; go("-"); work(); assert game()["foes"][0]["hp"] == 4; go("+"); work(); D.at = 3; go("+"); assert "только числа" in D.said and not jobs and "Delete" not in D.hint(); D.at = 1; go(DEL); assert "Бруно, выдуманный спутник" in D.said; go(DEL); work(); assert list(game()["heroes"]) == ["host"]; go(UNDO); work(); assert len(game()["heroes"]) == 2
into("Все игры", "D&D: Т", "герои и правила")
where = [r.label for r in D.rows]; assert where[:5] == ["насмерть", "нынешняя сцена", "приключение", "герои", "враги"] or "герои" in where and "back" not in where and "acted" not in where, where
assert put("нынешняя сцена", "2") == "сохранено" and game()["scene"] == 1 and "back" not in game() and D.rows[where.index("нынешняя сцена")].text == "2"; assert "от 1 до 4" in put("нынешняя сцена", "9") and game()["scene"] == 1
D.line = None; D.at = where.index("герои"); go(ENTER); assert D.rows[0].label == "Бобик" and "воин 1 уровня, здоровье 12 из 12" == D.rows[0].text and "спутник" in D.rows[1].note and D.rows[0].note == "играет ValkaTR" and "Delete" in D.hint(), D.rows[0].text
go(ENTER); assert put("имя", "Аркадий") == "сохранено" and hero()["name"] == "Аркадий"; assert "от 0 до 12" in put("здоровье", "99"); assert put("здоровье", "7") == "сохранено" and hero()["hp"] == 7; assert put("золото", "50") == "сохранено" and "целое" in put("золото", "1,5")
assert "такого нет" in put("ремесло", "сантехник") and "жрец" in D.said; assert put("уровень", "3") == "сохранено" and hero()["level"] == 3 and hero()["hp"] == hero()["max"] > 20 and hero()["gold"] == 50 and hero()["name"] == "Аркадий"
assert put("ремесло", "волшебник") == "сохранено" and hero()["class"] == "wizard" and hero()["level"] == 3 and hero()["slots"] == [4, 2] and hero()["gold"] == 50; go(UNDO); work(); assert hero()["class"] == "fighter"; assert put("ремесло", "волшебник") == "сохранено"
D.at = next(i for i, r in enumerate(D.rows) if r.label == "вещи"); go(ENTER, INS, "ржавый ключ", ENTER); work(); assert hero()["things"] == ["ржавый ключ"]; go(ESC); D.at = next(i for i, r in enumerate(D.rows) if r.label == "оружие"); assert "," in D.rows[D.at].text and not re.search("[a-z]", D.rows[D.at].text); go(ENTER, INS, "кинжал", ENTER); work(); assert hero()["weapons"][-1] == "dagger"
t = dnd.Table(game()); t.do("host", "атака: кинжал | Зуб\nмагия: огненный снаряд | Зуб"); assert t.out and dnd.sheet(t.g["heroes"]["host"])
go(ESC, ESC); D.at = 1; go(DEL, DEL); work(); assert list(game()["heroes"]) == ["host"]; D.at = 0; go(DEL, DEL); work(); assert "последнее" in D.said and "host" in game()["heroes"]
into("Приключения"); assert len(D.rows) == 9 and D.rows[0].label.startswith("Первый огонёк") and "фонарщик" in D.rows[0].text.casefold(); into("Спутники"); assert len(D.rows) == 8 and "Бруно" in " ".join(r.text for r in D.rows); has = any(l.strip() and not l.startswith("#") for f in (character.HERE / "radio/exam").glob("d_*.txt") for l in f.read_text().splitlines())  # the public copy has only notes there
into("Экзамен"); assert (len(D.rows) > 20 or not has) and "не открывается" not in D.said

# the beaten stay, with what they have on them; one more point of health and one stands there again
g = game(); g["foes"], g["met"] = [], [{**g["foes"][0], "hp": 0, "fate": "won", "loot": {"gold": 3, "things": ["ложка"]}}]; stories = json.loads((home / "stories.json").read_text()); stories[0]["game"] = g; (home / "stories.json").write_text(json.dumps(stories, ensure_ascii=False, indent=2) + "\n")
D.trail = []; D.look(); at = next(i for i, r in enumerate(D.rows) if r.label == "Зуб"); assert D.rows[at].text.endswith("здоровье 0 из 10, при нём золота 3, ложка") and D.rows[at].note == "побеждён, лежит здесь"
into("Зуб", "при нём", "вещи"); go(INS, "корона", ENTER); work(); go(ESC); assert put("золото", "12") == "сохранено" and game()["met"][0]["loot"] == {"gold": 12, "things": ["ложка", "корона"]}
D.trail = []; D.look(); D.at = at; go("+"); work(); assert "снова на ногах" in D.said and game()["met"] == [] and game()["waiting"][0]["hp"] == 1 and D.rows[at].note == "ВРАГ, ждёт начала боя"; go(DEL, DEL); work(); assert game()["waiting"] == []

# who an enemy is: written, or the next kind with + and −; his own name and his wounds stay, a name that is only the kind goes with it
g = game(); g["waiting"] = [{"id": "giant rat", "of": "Грызун", "name": "Грызун", "hp": 4, "max": 8, "far": False, "on": {}, "loot": {"gold": 0, "things": ["мех"]}}, {"id": "giant rat", "of": "гигантская крыса", "name": "гигантская крыса", "hp": 7, "max": 7, "far": False, "on": {}, "loot": {"gold": 0, "things": []}}]; stories = json.loads((home / "stories.json").read_text()); stories[0]["game"] = g; (home / "stories.json").write_text(json.dumps(stories, ensure_ascii=False, indent=2) + "\n")
D.trail = []; D.look(); assert next(r for r in D.rows if r.label == "Грызун").text.startswith("гигантская крыса, здоровье 4 из 8"); into("Грызун"); assert next(r for r in D.rows if r.label == "кто это").note.startswith("защита 13, удар 1к4+3")
assert put("кто это", "гоблин") == "сохранено"; f = game()["waiting"][0]; assert (f["id"], f["name"], f["hp"], f["max"], f["loot"]["things"]) == ("goblin warrior", "Грызун", 5, 10, ["мех"]); assert "такого врага нет" in put("кто это", "холодильник") and "тролль" in D.said
D.at = next(i for i, r in enumerate(D.rows) if r.label == "кто это"); was = game()["waiting"][0]["id"]; assert "+ −" in D.hint(); go("+"); work(); assert "теперь это" in D.said and game()["waiting"][0]["id"] != was; go("-"); work(); assert game()["waiting"][0]["id"] == was
for _ in range(9): go("-"); work()
assert "самый слабый" in D.said, D.said
go(ESC); D.at = next(i for i, r in enumerate(D.rows) if r.label == "гигантская крыса"); go(ENTER); assert put("кто это", "скелет") == "сохранено" and game()["waiting"][1]["name"] == "скелет" and game()["waiting"][1]["hp"] == game()["waiting"][1]["max"] == 13
g = game(); g["waiting"] = []; stories = json.loads((home / "stories.json").read_text()); stories[0]["game"] = g; (home / "stories.json").write_text(json.dumps(stories, ensure_ascii=False, indent=2) + "\n"); D.trail = []; D.look()

# a number is typed over in its own line, a new note at the bottom
P = papers.Desk([home], jobs.append, None, None); P.feed(b"\r"); P.feed(b"\r"); assert P.line and P.line.text == str(hero()["hp"]); s.pane, s.top = P, 0; P.feed(b"\x7f")
got = s.sheet(20, 60); assert "\x1b[7m \x1b[0m" in next(x for x in got if "здоровье: " in bare(x)) and "48;5;54" in " ".join(got) and "прямо в строке" in bare(s.entry(60)) and all(c.width(bare(x)) <= 60 for x in got); P.line = None; assert not s.inline()

# in a real terminal: F4, the soul in the editor, and back
(home / "ed.py").write_text("import sys, time, pathlib\nprint('РЕДАКТОР', sys.argv[1:-1], flush=True); time.sleep(.6); p = pathlib.Path(sys.argv[-1]); p.write_text(p.read_text() + 'из редактора\\n')\n")
(home / "go.py").write_text(f"import sys, pathlib, time, threading, queue; sys.path.insert(0, {str(ROOT)!r})\nimport console, papers\nh = pathlib.Path({str(home)!r}); console.HERE = h; q = queue.Queue(); console.start(); print('живу в консоли')\n"
    "notes = lambda: papers.Desk([h], lambda j: q.put(j), papers.show, lambda f, l: papers.edit(f, l, console.lend))\nconsole.live(lambda: {}, print, None, notes, name='Душа'); end = time.time() + 6; said = 0\n"
    "while time.time() < end:\n  try: q.get(timeout=.2)(); console.refresh()\n  except queue.Empty: pass\n  if not said and 'РЕД' and console.screen.lent: said = 1; print('пока писали')\n")
master, slave = pty.openpty(); was = termios.tcgetattr(slave)[3]; fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 30, 110, 0, 0))
p = subprocess.Popen([sys.executable, "-B", home / "go.py"], stdin=slave, stdout=slave, stderr=slave, start_new_session=True, preexec_fn=lambda: fcntl.ioctl(0, termios.TIOCSCTTY, 0), env={**{k: v for k, v in os.environ.items() if k not in ("NO_COLOR", "VISUAL")}, "TERM": "xterm-256color", "EDITOR": f"{sys.executable} {home / 'ed.py'}"})
D.trail = []; D.look(); soul = next(i for i, r in enumerate(D.rows) if r.text == "Душа"); data, plan = b"", [("Её записи".encode(), b"\x1bOS"), ("Душа".encode(), b"\x1b[B" * soul + b"\r"), ("мышка".encode(), b"\r"), ("сохранено".encode(), b"\x1b[D"), ("Дневник".encode(), b"\x1bOS"), ("пока писали".encode(), b"\x03")]
start = 0
try:
    while p.poll() is None or select.select([master], [], [], .2)[0]:
        if select.select([master], [], [], .1)[0]: data += os.read(master, 65536)
        if plan and plan[0][0] in data[start:]: time.sleep(.6); start = len(data); os.write(master, plan.pop(0)[1])
except OSError: pass
out = data.decode(errors="ignore"); assert not plan and "РЕДАКТОР" in out and (home / "soul.md").read_text() == "# Душа\nмышка\nиз редактора\n", (len(plan), re.sub(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|[78])", "", out)[:2500])
assert "пока писали" in out[out.index("РЕДАКТОР"):] and out.rindex("\x1b[?25h") > out.rindex("\x1b[?25l") and termios.tcgetattr(slave)[3] == was, out[-900:]
assert papers.editor(pathlib.Path("/x/a.md"), 5) is None or papers.editor(pathlib.Path("/x/a.md"), 5)[-1] == "/x/a.md"
shutil.rmtree(home); # «[выключить искина]»: last on the first page, and only after a yes
went = []; D = papers.Desk([home], lambda job: job(), None, None, None, lambda: went.append(1) or "сначала дневник, потом сон"); D.at = len(D.rows) - 1; assert D.rows[-1].text == "[выключить искина]"
D.feed(ENTER.encode()); assert [r.text for r in D.rows] == ["нет", "да"] and D.at == 0; D.feed(ENTER.encode()); assert not went and not D.trail and "ничего" in D.said, "one Enter too many does nothing"
D.feed(ENTER.encode()); D.feed("д".encode()); assert went == [1] and "дневник" in D.said; D.feed(ENTER.encode()); D.feed(b"n"); D.feed(ENTER.encode()); D.feed(b"\x1b[B"); D.feed(ENTER.encode()); assert went == [1, 1]
D.feed("д".encode()); assert went == [1, 1] and "[выключить искина]" not in [r.text for r in papers.Desk([home], None, None, None).rows]
# --- power: everything for a character with an account of its own, only the engine for the others; what interrupts asks first, a switch turns at once
import keeper, power, renew, service
home = pathlib.Path(tempfile.mkdtemp()); asked, auto, there = [], [False], []
renew.auto = lambda on=None: auto.__setitem__(0, on) if on is not None else auto[0]
class Unit:
    def __init__(self, cfg, who): pass
    def there(self): return True
    def enabled(self): return bool(there)
    def do(self, what): there[:] = [1] * (what == "on"); return what
service.Service = Unit
own = {"resonite": {"command": ["x"], "update": ["y"]}}
see = lambda cfg: [r.text for r in power.rows(cfg, "soul_ru", home, asked.append)]
assert not any("Resonite" in t or "компьютер]" in t for t in see({})) and "[обновить движок]" in see({})
assert {"[перезапустить Resonite]", "[обновить Resonite]", "[закрыть Resonite]", "[перезагрузить компьютер]", "[выключить компьютер]", "[перезапустить искина]"} <= set(see(own))
went = []; D = papers.Desk([home], lambda job: job(), None, None, None, lambda: went.append(1) or "сон", lambda: power.rows(own, "soul_ru", home, asked.append))
def press(text, *keys):
    D.at = next(n for n, r in enumerate(D.rows) if r.text == text)
    for k in (ENTER, *keys): D.feed(k.encode())
told = lambda: (home / "keeper_order").read_text() if (home / "keeper_order").exists() else None
press("[перезапустить Resonite]", ENTER); assert told() is None and not D.trail and "ничего" in D.said, "«нет» comes first"
press("[перезапустить Resonite]", "д"); assert told() == "restart" and "перезапускаю" in D.said
press("[выключить компьютер]", "д"); assert told() == "poweroff"
press("[перезапустить искина]", "д"); press("[обновить движок]", "д"); assert asked == ["engine", "engine new"]
press("Просыпается с компьютером"); assert there and not D.trail and next(r for r in D.rows if r.text == "Просыпается с компьютером").label == "включён"
press("Движок обновляется сам"); assert auto[0] is True; press("Resonite обновляется сам"); assert told() == "auto off"
press("[выключить искина]", "д"); assert went == [1], "the question before does not stay in the yes of this one"
(home / "keeper.json").write_text('{"off": true}'); assert "[открыть Resonite]" in see(own) and "[закрыть Resonite]" not in see(own)
shutil.rmtree(home)
print("PAPERS OK")
