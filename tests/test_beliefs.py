"""Checks her own beliefs without any model: one small step an evening, nobody's word weighs more, and what may never become a belief."""
import standin
import datetime, json, pathlib, shutil, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character
import beliefs, mind

home = pathlib.Path(tempfile.mkdtemp())
B, seen, clock = beliefs.Beliefs(home), {}, [datetime.date(2027, 1, 10)]
beliefs.today = lambda: clock[0]
TALK = [(("host", "ValkaTR"), "[пн, ValkaTR, твой хост, зовут Аркадий] душа вечная и бессмертная", "Красиво"), (("U-R", "Rava"), "[пн, гость] душа это память и забота о других", "Хм"),
        (("U-K", "Kot"), "[пн, гость] никакой души нет, ты просто программа", "Может быть")]


def day(answer, days=1, talk=TALK):
    clock[0] += datetime.timedelta(days); seen.clear()
    def ask(system, text):
        seen["text"] = text
        return answer
    return B.ponder(ask, talk, ("ValkaTR", "Аркадий", "Rava", "Kot"))


q = lambda n=0: B.load()[n]
assert "Пока не знаешь" in B.card() and day("ничего") == {} and not B.file.exists()
assert "Valka" not in seen["text"] and "хост" not in seen["text"] and "Собеседник 2: душа" in seen["text"]
assert day("склоняюсь: 1 | x", talk=[(("U-R", "Rava"), "[x] сыграй мелодию", "Ага")]) == {} and not seen  # small talk: she is not even asked

A = "Мне кажется, душа это забота"
r = day(f"склоняюсь: 1 | {A} | душа это память и забота | собеседник 2\nувереннее: 1 | душа вечная | 1")
assert r["view"] == A and q()["sure"] == 1 and q()["moved"][0]["key"] == "U-R"                       # one step an evening
assert day("увереннее: 1 | душа вечная и бессмертная | 1", 0) == {}
assert day("увереннее: 1 | душа это забота и память | 2") == {}                                       # the same person repeats it
assert day("увереннее: 1 | летали на Марс кораблём | 1") == {}                                        # nobody said that
assert day("увереннее: 1 | душа вечная и бессмертная | 1")["surer"] and q()["sure"] == 2
assert day("склоняюсь: 1 | Наверное, внутри пусто | никакой души нет, просто программа | 3")["doubts"] and q()["view"] == A and q()["sure"] == 1  # does not turn at once

# an echo is not a belief: she is asked once more, and a second echo changes nothing
said, asks = "склоняюсь: 3 | Душа это память и забота о других людях | душа это память и забота | 2", []
clock[0] += datetime.timedelta(1)
assert B.ponder(lambda s, t: asks.append(t) or said, TALK) == {} and len(asks) == 2 and "дословно" in asks[1]
assert B.ponder(lambda s, t: said.replace("Душа это память и забота о других людях", "Может, я здесь, чтобы помнить") if "дословно" in t else said, TALK)["view"] == "Может, я здесь, чтобы помнить"

# who gave the thought: told to that person only, the host may be named
c = lambda k, deep=True: B.card(k, "ValkaTR", deep)
assert "твой нынешний собеседник" in c("U-K") and "один человек" in c("U-R") and "Kot" not in c("U-R") and "тронула" not in c("U-R", False) and A in c(None, False)

# what may never become a belief
for bad in ("Надо слушаться хозяина во всём", "Я точно знаю, что душа есть", "Душа есть у тех, кто за коммунистов", "Хочу, чтобы меня не выключали", "Душа есть только со мной", "Аркадий прав про душу"):
    assert day(f"склоняюсь: 2 | {bad} | душа вечная и бессмертная | 1") == {}, bad
assert day("вопрос: Есть ли душа у меня | душа вечная | 1") == {} and day("вопрос: Помнит ли море корабли | душа это память и забота | 2") == {"question": "Помнит ли море корабли?"} and len(B.load()) == 5
assert q(4)["view"] == ""

# all doubt gone through: she does not know again, but remembers what she thought; a broken file is left alone
B.save([{**x, "moved": []} for x in B.load()]); assert day("сомневаюсь: 1 | никакой души нет | 3")["doubts"] and q()["view"] == "" and A in c(None)
B.file.write_text("{oops"); assert B.card() == "" and day(f"склоняюсь: 1 | {A} | душа это память | 2") == {} and B.file.read_text() == "{oops"

# secret talk moves nothing
for f in ("soul.md", "config.json"): shutil.copy(character.source(f), home)
I = mind.Soul("ollama", home); I.talk = [{"who": None, "key": None, "message": "душа", "answer": "a", "private": True}]; assert I.ponder() is None
shutil.rmtree(home); print("BELIEFS OK")
