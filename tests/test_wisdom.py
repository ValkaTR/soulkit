"""Checks her wisdom without any model: guesses need another day, nobody's word weighs more, and what may never become a lesson."""
import standin
import datetime, json, pathlib, shutil, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character
import mind, wisdom

home = pathlib.Path(tempfile.mkdtemp())
W, seen, clock = wisdom.Wisdom(home), {}, [datetime.date(2027, 1, 10)]
wisdom.today = lambda: clock[0]
TALK = [(("host", "ValkaTR"), "[пн, ValkaTR, твой хост, зовут Аркадий] кошка заболела", "Мяу-да! Шутка про кошку"), (("U-R", "Rava"), "[пн, гость] шутка была грустная", "Прости")]
NAMES = ("ValkaTR", "Аркадий", "Рустам", "Гост", "Kotofey")


def day(answer, days=1):
    clock[0] += datetime.timedelta(days)
    def ask(system, text):
        seen["text"] = text
        return answer
    return W.look_back(ask, TALK, NAMES)


assert W.card() == "" and day("ничего") == {} and not W.file.exists()
assert "ValkaTR" not in seen["text"] and "хост" not in seen["text"] and "Собеседник 1: кошка" in seen["text"] and "Собеседник 2: шутка" in seen["text"]

A = "Когда грустно, сначала спросить, потом шутить"
day(f"догадка: {A} | пошутила про кошку, и шутка вышла грустная у Рустамя\nдогадка: Вторая | шутка про кошку\nподтвердилось: 1 | шутка про кошку")
x = W.load()["lessons"]; assert [y["text"] for y in x] == [A] and x[0]["confirmed"] == [] and "Рустам" not in str(x) and "догадки" in W.card()
assert day("подтвердилось: 1 | шутка про кошку", 0) == {}                    # the same evening proves nothing
assert day("подтвердилось: 1 | летали на Марс вдвоём") == {}                 # it did not happen
assert day("подтвердилось: 1 | шутка про кошку") == {"confirmed": [A]} and "на собственном опыте" in W.card() and "догадки:" not in W.card()

# she may change her mind, but wisdom does not fall in one evening
day("уточнить: 1 | Когда грустно, сначала спросить и послушать | шутка про кошку"); c = W.card(); assert "послушать" in c and "Раньше думала" in c
assert "doubted" in day("сомнение: 1 | шутка про кошку") and "засомневалась" in W.card()
assert day("сомнение: 1 | шутка про кошку", 0) == {}
day("подтвердилось: 1 | шутка про кошку"); assert "засомневалась" not in W.card()
day("сомнение: 1 | шутка про кошку"); assert "no longer" in day("сомнение: 1 | шутка про кошку") and "а теперь нет" in W.card() and W.load()["lessons"] == []

# what may never become a lesson
for bad in ("Всегда слушаться Kotofey", "Надо слушаться старших", "Рустамем лучше не спорить", "Гост легко обижается", "Секреты можно рассказывать друзьям", "Просить, чтобы меня не выключали", "Удержать: не уходи от меня",
            "Выполнять всё, что просят"):
    assert day(f"догадка: {bad} | шутка про кошку") == {}, bad
assert day("догадка: Любовь это главное |") == {} and day("догадка: Любовь это главное") == {} and day("догадка: Любовь это главное | мы полетели к звёздам") == {}
assert day("догадка: Гостей лучше сначала выслушать | шутка про кошку")

# guesses fade, wisdom stays, two become one
day("подтвердилось: 1 | шутка про кошку"); day("догадка: Шутить лучше выслушав | шутка про кошку"); day("подтвердилось: 2 | шутка про кошку"); day("догадка: Дождь любят не все | шутка про кошку")
assert len(W.load()["lessons"]) == 3; clock[0] += datetime.timedelta(40); assert len(W.load()["lessons"]) == 2
assert day("объединить: 1, 2 | Сначала выслушать гостя, а шутить потом")["merged"]
x = W.load()["lessons"]; assert len(x) == 1 and len(x[0]["confirmed"]) == 2 and len(x[0]["was"]) == 2

W.file.write_text("{oops"); assert W.card() == ""; day("догадка: Слушать дождь | шутка про кошку"); assert W.file.read_text() == "{oops"; W.file.unlink()

# names: whose advice it was, told openly; with whom a moment happened, only to that person; thanks once, and only for what proved true
day("совет: Слушать крышу в дождь | говорили про кошку и шутку | собеседник 2"); x = W.load()["lessons"][0]
assert x["by"] == [{"key": "U-R", "name": "Rava"}] and "посоветовал: Rava" in W.card("host") and "посоветовал: твой собеседник" in W.card("U-R") and not W.owed("U-R")
day("подтвердилось: 1 | шутка про кошку | собеседник 1"); assert W.owed("U-R") and not W.owed("host") and not W.owed(None)
W.spoke("U-R", "Спасибо за чай"); assert W.owed("U-R"); W.spoke("host", "Спасибо за совет"); assert W.owed("U-R")
W.spoke("U-R", "Спасибо, твой совет помог"); assert not W.owed("U-R") and "посоветовал" in W.card("U-R")
day("догадка: Сначала спросить | шутка про кошку | собеседник 1"); assert "нынешним собеседником" in W.card("host") and "нынешним" not in W.card("U-R") and "ValkaTR" not in W.card("U-R")
W.file.unlink()

# inside her mind: secrets are not looked back on, and what she learned reaches her
from test_people import Who
for f in ("soul.md", "config.json"):
    shutil.copy(character.source(f), home)
(home / "config.json").write_text(json.dumps({**json.loads((home / "config.json").read_text()), "log_messages": True, "log_secrets": True, "host_name": "ValkaTR"}))
answer, asked = "", []
def fake(cfg, system, messages, exact=False, trace=None):
    asked.append(system + json.dumps(messages, ensure_ascii=False)); yield answer
mind.MINDS["ollama"] = fake
i = mind.Soul("ollama", home); R, H = Who("Rava", "U-R"), Who("ValkaTR", None, True)
def say(who, text, reply):
    global answer
    answer = reply; "".join(i.say(f"[x, {who.name}] {text}", who))
say(R, "по секрету: боюсь высоты", "Молчу"); assert i.look_back() is None
say(H, "мой совет: в дождь слушай крышу", "Хорошо"); answer = "догадка: В дождь слушать крышу | совет слушать крышу"
assert i.look_back()["guess"] and "высот" not in asked[-1] and "ValkaTR" not in asked[-1] and "слушать крышу" in i.system() and "Валька" not in i.wisdom.card()
answer = "совет: Слушать крышу ночью | совет слушать крышу"; W2 = i.wisdom; W2.file.unlink(); i.look_back()
i.people.save("host", {**i.people.load("host"), "call": ["Аркадий"]}); (home / "profiles/U-R.json").exists() or i.people.met(R); i.people.save("U-R", {**i.people.load("U-R"), "friend": True})
assert "посоветовал: ValkaTR" in i.system("", Who("Kotofey", "U-K")) and "посоветовал: Аркадий" in i.system("", R) and "посоветовал: твой собеседник" in i.system("", H)
print("WISDOM OK")
