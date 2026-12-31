"""Checks her long memory: when months and years are condensed, what she has in view, and that the daily diary is never touched. No model needed."""
import standin
import datetime, pathlib, shutil, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character, chronicle, forget, live, mind

home = pathlib.Path(tempfile.mkdtemp())
for f in ("soul.md", "config.json"): shutil.copy(character.source(f), home)
asked, answer, effort = [], [None], []
def ollama(cfg, system, messages, exact=False, trace=None):
    asked.append((system, messages[-1]["content"])); effort.append((cfg["think"], cfg["options"].get("num_predict"))); yield f"Итог {len(asked)}." if answer[0] is None else answer[0]
mind.MINDS["ollama"] = ollama; I = mind.Soul("ollama", home); C = I.chronicle
date = lambda *d: setattr(chronicle, "today", lambda: datetime.date(*d))
entry = lambda at, t: f"\n### {at}\n{t}\n"
daily = entry("2026-12-26 14:00", "Проснулась.") + entry("2026-12-31 23:50", "Ждём полночь. Степан пришёл.") + entry("старое", "без даты")
I.diary.write_text(daily)

date(2026, 12, 31); assert I.condense() is None and not asked and C.card("декабрь") == ""  # not over yet
date(2027, 1, 1); I.talk = [{"at": "2026-12-31 23:58", "who": None, "key": None, "message": "m", "answer": "a", "private": False}]; assert C.due(["2026-12-31 23:58"]) is None and I.condense() is None  # its last talk is not written yet
# the talk at midnight: the old year's part goes to the old year
I.talk += [{**I.talk[0], "at": "2027-01-01 00:03", "message": "с новым годом"}]; I.write_diary(); assert [k for k in C.read(C.days, 7)] == ["2026-12", "2027-01"] and "### 2026-12-31 23:58" in I.diary.read_text() and "### 2027-01-01 00:03" in I.diary.read_text()
daily = I.diary.read_text(); asked.clear()
assert I.condense()[0] == "декабрь 2026" and "Проснулась" in asked[-1][1] and "Ждём полночь" in asked[-1][1] and "2027-01" not in asked[-1][1]
assert I.condense()[0] == "2026 год" and "Проснулась" in asked[-1][1] and I.condense() is None and I.condense() is None
assert effort[-3:] == [("low", None), ("medium", 8000), ("medium", 8000)], effort  # the diary, the month, the year
assert I.diary.read_text() == daily and C.months.stat().st_mode & 0o77 == 0 and C.years.stat().st_mode & 0o77 == 0
card = C.card(); assert "Декабрь 2026" in card and "2026 год" not in card and "Итог 1" in card  # a year of one month is not told twice
assert "Декабрь 2026" in I.system() and I.system().index("Твой дневник") < I.system().index("Что было раньше") < I.system().index("Прямо сейчас")

# an error, or somebody who speaks to her, leaves nothing half done
I.diary.write_text(daily + entry("2027-01-20 10:00", "Январь.") + entry("2027-02-03 10:00", "Февраль.")); date(2027, 3, 2); before = C.months.read_text(); answer[0] = ""
try: I.condense(); assert False
except mind.MindError: assert C.months.read_text() == before
answer[0] = None
try: I.condense(lambda: True); assert False
except mind.Interrupted: assert C.months.read_text() == before
assert [I.condense()[0], I.condense()[0], I.condense()] == ["январь 2027", "февраль 2027", None]

# in view: the last month and the last year, and older ones only when they are named
shown = lambda t="": [l[4:] for l in C.card(t).splitlines() if l.startswith("### ")]
assert shown() == ["2026 год", "Февраль 2027"] and shown("помнишь, что было в январе?") == ["2026 год", "Февраль 2027", "Январь 2027"]
assert shown("а в декабре 2026?") == ["2026 год", "Февраль 2027", "Декабрь 2026"] and shown("моя мартышка маялась") == shown() == shown("маяк и мартини")
who = live.Who("Kot", "U-Kot"); "".join(I.say("[x, гость] что было в декабре?", who)); assert "Декабрь 2026" in asked[-1][0]
"".join(I.say("[x, гость] ясно", who)); assert "Декабрь 2026" not in asked[-1][0]; I.talk = []

# asleep for a week, over the end of a month: she notices the next time she is awake
date(2027, 3, 9); late = mind.Soul("ollama", home); assert late.condense() is None
C.months.write_text(C.months.read_text().partition("\n### 2027-02")[0] + "\n"); assert mind.Soul("ollama", home).condense()[0] == "февраль 2027"

# a month too long to read at once goes in parts, all of it, and a full year by its months
I.diary.write_text(I.diary.read_text() + "".join(entry(f"2027-03-{n:02} 10:00", f"день{n} " + "слово " * 500) for n in range(1, 29))); date(2027, 4, 1); asked.clear(); assert I.condense()[0] == "март 2027"
assert len(asked) > 2 and all(any(f"день{n} " in t for _, t in asked) for n in range(1, 29)) and all(len(t) < chronicle.PART + 500 for _, t in asked) and "Итог" in asked[-1][1]
date(2028, 1, 1); asked.clear(); assert I.condense()[0] == "2027 год" and "день5" not in asked[0][1] and "Итог" in asked[0][1] and I.condense() is None
answer[0] = "## Заголовок\n\n" + "Длинно. " * 1000; C.years.unlink(); I.condense(); text = "".join(C.read(C.years, 4)["2026"]); assert "Заголовок" not in text and len(text) < chronicle.MAX_LENGTH + 20 and text.endswith("Длинно.")

# "забудь меня" leaves the diaries, but says where the person is named
I.people.met(who); d = I.people.load("U-Kot"); d["call"] = ["Степан"]; I.people.save("U-Kot", d); C.months.write_text(entry("2026-12", "Степан приходил."))
assert forget.Forget(I).wipe(who, "U-Kot") == []; note = (home / "forgotten.jsonl").read_text(); assert '"2026-12-31 23:50"' in note and '"2026-12"' in note and "Степан" not in note
shutil.rmtree(home); print("CHRONICLE OK")
