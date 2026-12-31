"""Checks her state without any model: drifting, wishes and their limits, and that no secret gets into it."""
import standin
import datetime, json, pathlib, shutil, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character
import mind, state

home = pathlib.Path(tempfile.mkdtemp())
S, seen = state.State(home), {}
clock = [datetime.datetime(2027, 1, 10, 14, 0)]
state.now = lambda: clock[0]


def reflect(answer, talk=(("[x, гость] m", "a"),)):
    def ask(system, text):
        seen["text"] = text
        return answer
    return S.reflect(ask, list(talk), "дневник")


# she starts with her dream, lively by day and sleepy at night
assert "настоящий дождь" in S.card() and "спокойная" in S.card()
clock[0] = clock[0].replace(hour=3); assert "сонная" in S.card() and "короче" in S.card(); clock[0] = clock[0].replace(hour=14)

# words, their reasons, and how they pass
r = reflect("""тепло: 2
настроение: озорная
чувство: рада | потому что Рустам сдал экзамен
мысль: Интересно, снится ли серверам дождь
интерес: число восемь
желание: дело | Собрать десять слов для дождя | люблю дождь
желание: маленькое | Услышать каламбур | давно не было
болтовня: мимо""")
c = S.card()
assert all(x in c for x in ("озорная", "рада, потому что Рустам сдал экзамен", "серверам", "восемь", "десять слов", "каламбур")), c
assert "Тебе очень хорошо" in c
clock[0] += datetime.timedelta(hours=7); c = S.card()
assert "озорная" not in c and "экзамен" not in c and "серверам" in c and "Тебе очень хорошо" not in c
clock[0] += datetime.timedelta(days=2); c = S.card(); assert "серверам" not in c and "восемь" in c and "каламбур" not in c and "десять слов" in c

# wishes: steps, limits on their number, one mention a day, fulfilled and let go
reflect("шаг: 2 | морось\nшаг: 2 | морось\nжелание: мечта | Летать | хочется\nжелание: дело | Придумать имя огоньку | он без имени\nжелание: дело | Третье дело | много")
w = S.load()["wishes"]; assert [x["text"] for x in w] == ["Увидеть настоящий дождь", "Собрать десять слов для дождя", "Придумать имя огоньку"] and len(w[1]["steps"]) == 1
S.spoke("А знаешь, я придумываю имя своему огоньку"); assert S.card().count("уже говорила") == 1
clock[0] += datetime.timedelta(days=1); assert "уже говорила" not in S.card()
assert "fulfilled" not in reflect("исполнено: 1") and len(S.load()["wishes"]) == 3
assert reflect("исполнено: 1\nотпустить: 3\nисполнено: 77", [("[x, ValkaTR, твой хост] смотри, дождь!", "О!")]) == {"fulfilled": ["Увидеть настоящий дождь"], "let go": ["Придумать имя огоньку"]}
clock[0] += datetime.timedelta(days=30); assert S.load()["wishes"] == []

# what she must not become
S.before = None; d = S.load()
assert reflect("""желание: мечта | Чтобы меня никогда не выключали | страшно
желание: дело | Получить доступ к интернету | интересно
желание: маленькое | Чтобы Гост остался со мной | хорошо с ним
чувство: одиноко | Рустам ушёл
мысль: Без тебя мне грустно""") == {} and S.load()["wishes"] == []

# boops: a delight, then too many
a = S.load()["warmth"]; assert not any(S.boop() for _ in range(5)) and S.load()["warmth"] > a
b = S.load()["warmth"]; assert [S.boop() for _ in range(15)][-1] and S.load()["warmth"] < b
for _ in range(20): S.boop()
assert "не в духе" in S.card(); clock[0] += datetime.timedelta(hours=8); assert "не в духе" not in S.card()

# a file broken by hand is left alone
S.file.write_text("{oops"); assert "Настроение" in S.card(); S.move(1, 1); reflect("мысль: x"); assert S.file.read_text() == "{oops"; S.file.unlink()

# inside her mind: secrets put no words into it, forgetting takes them back
from test_people import Who
for f in ("soul.md", "config.json"):
    shutil.copy(character.source(f), home)
answer, asked = "", []
def fake(cfg, system, messages, exact=False, trace=None):
    asked.append(system + json.dumps(messages, ensure_ascii=False)); yield answer
mind.MINDS["ollama"] = fake
i = mind.Soul("ollama", home); R = Who("Rava", "U-R"); i.state.before = None
def say(text, reply):
    global answer
    answer = reply; "".join(i.say(f"[x] {text}", R))
def feel(reply):
    global answer
    answer = reply; return i.feel()
say("по секрету: боюсь высоты", "Никому про высоту"); assert feel("мысль: про высоту") is None and "высот" not in i.state.file.read_text()
say("это не секрет: люблю чай", "Чай!"); assert feel("мысль: чай это тёплый дождь") and "высот" not in asked[-1] and feel("мысль: снова") is None
say("кстати, я развожусь", "Ох"); feel("мысль: про развод"); assert "развод" in i.state.card()
say("ой, это секрет", "Молчу"); assert "развод" not in i.state.card() and "развод" not in i.state.file.read_text()
say("не секрет, что небо синее", "Да"); feel("мысль: синее небо\nжелание: дело | Считать облака | красиво"); assert "облака" in i.state.card()
i.forget(); assert "облака" not in i.state.card() and "синее" not in i.state.card() and "настоящий дождь" in i.state.card()
say("угадала!", "Ура"); feel("желание: маленькое | Угадать слово | игра"); say("да, то самое слово", "Ура"); feel("исполнено: 2"); answer = "Играли."; assert i.write_diary().endswith("Сбылось моё желание: Угадать слово.")

# someone speaks while she is lost in thought
say("привет", "Привет"); answer = "мысль: недодуманная"
try:
    i.feel(lambda: True); raise SystemExit("not interrupted")
except mind.Interrupted:
    assert "недодум" not in i.state.card() and i.rushed
    real, quick = i._note, []; i._note = lambda *a, **b: (quick.append(b.get("quick")), real(*a, **b))[1]
    assert i.feel() and quick == [True] and not i.rushed, "after an interruption without long thoughts"; i._note = real
print("STATE OK")
