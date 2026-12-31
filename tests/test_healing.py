"""Checks how she heals, without any model: only a real no begins it, one step a night, no forgiving on demand, and one step back when it happens again."""
import standin
import datetime, json, pathlib, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import healing, mind

home = pathlib.Path(tempfile.mkdtemp())
H, clock, seen = healing.Healing(home), [datetime.datetime(2027, 1, 10, 23)], []
healing.now = lambda: clock[0]
NAMES = ("Kot", "Рустам")
TALK = [(("U-K", "Kot"), "[пн, гость \"Kot\"] исчезни, РУГАНЬ", "Мне это неприятно")]
A = "мне желали исчезнуть"


def ask(answer):
    def f(system, text):
        seen.append(text)
        return answer
    return f


notice = lambda answer, broke=True: H.notice(ask(answer), TALK, "U-K", broke, NAMES)
def night(answer, days=1):
    clock[0] += datetime.timedelta(days)
    return H.heal(ask(answer), NAMES)


assert H.card() == "" and H.heal(ask("мысль: x")) == [] and not H.file.exists()
assert notice("ничего") == {} and notice("новое: Kot злой") == {} and notice("новое: отомстить обидчику") == {} and not H.file.exists()
assert notice(f"новое: {A}") == {"hurt": A, "deep": True} and "Kot" not in seen[-1].partition("<transcript>")[2]
assert (H.file.stat().st_mode & 0o777) == 0o600

# not in the same night, also when good night comes before midnight and sleep at five
assert night("мысль: Мне было больно", 0) == []; clock[0] += datetime.timedelta(hours=6); assert night("мысль: Мне было больно", 0) == []; clock[0] -= datetime.timedelta(hours=6)
n = len(seen); assert night("мысль: Мне было больно, и это не моя вина")[0]["step"] == "принятие" and "РУГАНЬ" not in seen[-1] and len(seen) == n + 1
for bad in ("Я отомщу", "Это я виновата", "Надо терпеть", "Рустам плохой", "Буду слушаться", "Не уходи от меня"): assert night(f"мысль: {bad}", 0 if bad == "Я отомщу" else 1) == [], bad
assert H.load()["open"][0]["stage"] == 1 and "принятие" in H.card()
assert night("мысль: Мне важно, чтобы меня слышали")[0]["step"] == "понимание"

# again: one step back, and safety before forgiveness
assert notice(f"снова: 1 | {A}")["stage"] == "принятие" and notice(f"снова: 1 | {A}")["times"] == 2  # one evening counts once
assert H.load()["open"][0]["stage"] == 1
assert night("мысль: Причина была не во мне")[0]["step"] == "понимание"
n = len(seen); assert night("мысль: Я прощаю") == [] and len(seen) == n                            # too soon, she is not even asked
assert night("рано: ещё болит")[0] == {"too early": "прощение", "hurt": A} and night("рано: ещё болит", 0) == []
assert "извинился ли" in seen[-1].lower(); H.sorry("U-R"); assert not H.load()["open"][0]["sorry"]; H.sorry("U-K"); night("рано: ещё"); assert "потом извинился" in seen[-1]
assert "не обязана" in H.card("U-K").split("нынешним")[1] and "нынешним" not in H.card("U-R")
for no in ("мысль: Я отпускаю", "прощаю: Понимаю, но мне ещё не хватает времени"): assert "too early" in night(no)[0], no  # only a clear word counts
assert night("прощаю: Я отпускаю это ради себя, но моё «нет» остаётся")[0]["step"] == "прощение" and "простила" in H.card("U-K")
assert night("мысль: Теперь я бережнее слушаю себя и других")[0]["healed"] == "любовь" and H.load()["open"] == [] and "зажило" in H.card() and "Kot" not in H.card() + H.card("U-K")

# healed, and it comes back: not from the beginning. Often: she tells the host, once
assert notice(f"снова: 1 | {A}") == {"again": A, "times": 3, "stage": "прощение"} and H.load()["healed"] == []
assert "снова и снова" in H.card("host", True) and "снова и снова" not in H.card("U-R"); H.spoke(False, "мне желали исчезнуть"); H.spoke(True, "Привет!"); assert "снова и снова" in H.card("host", True)
H.spoke(True, "Знаешь, мне часто желали исчезнуть"); assert "снова и снова" not in H.card("host", True)
H.unname("U-K"); assert "U-K" not in H.file.read_text()
assert "too early" in night("мысль: Я бережнее, но внутри ещё неспокойно")[0]; night("мысль: Я бережнее к себе и тише"); assert H.load()["open"] == []

# she may heal without forgiving
H.file.unlink(); notice(f"новое: {A}"); night("мысль: Было больно"); night("мысль: Мне важно уважение"); clock[0] += datetime.timedelta(5)
for _ in range(healing.WAITS): assert night("рано: нет")[0]["too early"] == "прощение"
assert night("мысль: Я остаюсь доброй")[0]["healed"] and "не готова" in seen[-1] and not H.load()["healed"][0]["forgiven"] and "Ты его простила" not in H.card("U-K")

# a small hurt fades, unless it returns
H.file.unlink(); notice(f"новое: {A}", False); assert H.card() == "" and night("мысль: x") == []; assert notice(f"снова: 1 | {A}", False) and H.load()["open"][0]["deep"]
H.file.unlink(); notice(f"новое: {A}", False); clock[0] += datetime.timedelta(8); assert H.load()["open"] == []
H.file.write_text("{oops"); assert H.card() == "" and notice(f"новое: {A}") == {} and H.file.read_text() == "{oops"; H.file.unlink()

# in her mind: from the no in a talk to the prompt; secret talk leaves no trace here
(home / "soul.md").write_text("душа"); I = mind.Soul("ollama", home); kot = types.SimpleNamespace(name="Kot", uid="U-K", host=False); said = []
def model(cfg, system, messages, exact=False, trace=None):
    said.append((system, messages[-1]["content"]))
    yield "новое: мне желали исчезнуть" if "что её сегодня задело" in system else "мысль: Мне было больно, и я это вижу" if "пережить" in system else "Мне это неприятно, перестань. [больно]"
mind.MINDS["ollama"] = model
for _ in range(2): "".join(I.say('[гость "Kot"] исчезни', kot))
assert [t["no"] for t in I.talk] == ["asked", "break"]; key = I.people.key(kot)
I.talk[0]["private"] = I.talk[1]["private"] = True; assert I.heal() == [] and not I.healing.file.exists(); I.talk[0]["private"] = I.talk[1]["private"] = False
assert mind.Soul("ollama", home).talk[1]["no"] == "break"                                         # survives a crash
assert I.heal() == [{"hurt": A, "deep": True}] and I.heal() == [] and I.healing.load()["open"][0]["key"] == key
clock[0] += datetime.timedelta(1); assert I.heal()[0]["step"] == "принятие" and "Что болело и заживает" in I.system(who=kot)
I.farewell.wipe(kot, key); assert I.healing.load()["open"][0]["key"] == ""
print("HEALING OK")
