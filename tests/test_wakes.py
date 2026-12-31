"""Checks wakes.py: skills on «авто» leave nothing in the prompt, wake by words or by the mind's own choice within the same answer, and fall asleep again. No model, no Resonite."""
import standin
import json, pathlib, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character, features, live, mind, tongue, wakes

character.choose("soul_ru")
read, plan = [], []


def ask(cfg, system, messages, exact=False, trace=None):
    read.append((system, [t[0] for t in cfg.get("tools") or []], messages))
    if plan:
        trace["calls"], trace["back"] = [plan.pop(0)], lambda results: [{"role": "user", "content": r} for r in results]
    else:
        yield "Хорошо."


mind.MINDS["ollama"] = ask
ME = live.Who("ValkaTR", "U-ValkaTR", True)


def one(**settings):
    home = pathlib.Path(tempfile.mkdtemp())
    (home / "soul.md").write_text("Ты Проба.\n")
    (home / "config.json").write_text(json.dumps(settings))
    isk = mind.Soul("ollama", home)
    isk.log, isk.live, isk.easel = lambda *a, **k: None, True, lambda *a: "ok"
    return isk


def say(isk, text="Привет, как дела?"):
    read.clear()
    "".join(isk.say(f"[понедельник 2026-12-28 10:00:00, текстом, ValkaTR] {text}", ME))
    return read[-1]


# --- the switch
C = {"features": {"plots": "auto", "diary": "auto"}, "wikipedia": "auto"}
assert features.state(C, "plots") == "auto" and features.on(C, "plots") and features.state(C, "wikipedia") == "auto" and features.state({"wikipedia": False}, "wikipedia") is False
assert features.state(C, "diary") is True, "what belongs to her inside cannot doze"
assert set(wakes.AUTO) <= {*features.ALL, "wikipedia"} and wakes.HINTS.keys() == set(wakes.AUTO)

# --- everything asleep: no tool but one, and a prompt as short as with everything off
sleepy = dict.fromkeys((k for k in wakes.AUTO if k != "wikipedia"), "auto")
isk = one(features=sleepy, wikipedia="auto")
system, tools, _ = say(isk)
assert tools == [wakes.NAME] and system == say(one(features=dict.fromkeys(sleepy, False), wikipedia=False))[0], tools
assert not isk.can("calculator") and isk.has("calculator") and "calculator" in isk.asleep()

# --- words wake it, and only it; the next message still finds it awake; later it sleeps
tools = say(isk, "Сколько будет 17*23?")[1]
assert "calculate" in tools and "roll" not in tools and "calculator" not in isk.asleep(), tools
assert "calculate" in say(isk, "Спасибо!")[1]
isk.wakes.until["calculator"] = time.time() - 1
assert say(isk, "Как спалось?")[1] == [wakes.NAME]
assert "wikipedia" in say(isk, "Посмотри в Википедии про сыр")[1]

# --- her own decision holds for the same answer
isk = one(features=sleepy, wikipedia="auto")
plan[:] = [(wakes.NAME, {"skill": "dice"}), ("roll", {"options": ["чай", "кофе"]})]
say(isk, "Не могу решить: чай или кофе?")
assert [("roll" in t) for _, t, _ in read] == [False, True, True] and "проснулось" in read[1][2][-1]["content"], [t for _, t, _ in read]
assert any(w in read[2][2][-1]["content"] for w in ("чай", "кофе")) and isk.can("dice")
for name, tool in (("plots", "plot"), ("formulas", "formula"), ("stories", "story")):
    isk = one(features=sleepy); plan[:] = [(wakes.NAME, {"skill": name})]; say(isk, "Ну удиви меня")
    assert tool in read[-1][1], (name, read[-1][1])
isk = one(features=sleepy, small_mind=True); isk.chosen = {"dice"}; isk.wakes.rouse("dice"); isk.asking = ME, True, False
assert "roll" in [t[0] for t in isk.toolbox()], "a small mind, too, gets what it has chosen itself"

# --- what cannot be woken
for wrong in ("polts", None, "diary", "radio"):
    assert isk.wake_skill(wrong) == wakes.NONE, wrong
assert isk.wake_skill("dice") == wakes.ALREADY
isk.explain = lambda name: "" if name == "epic" else None
assert "epic" not in isk.asleep() and isk.wake_skill("epic") == wakes.NONE, "without a voice there is no echo"
isk = one(features={**sleepy, "dice": False}); assert "dice" not in isk.asleep() and isk.wake_skill("dice") == wakes.NONE
say(isk, "Кинь кубик"); assert not isk.can("dice"), "off is off"
assert wakes.NAME not in say(one())[1], "nobody sleeps: nothing new in the box"

# --- what is in use stays awake; her note is written anew when something wakes or falls asleep
isk, news = one(features=sleepy), []
isk.renew = lambda: news.append(set(isk.up))
isk.rouse(ME, "Напомни мне завтра"); isk.rouse(ME, "Ага"); assert news == [{"reminders"}] and isk.can("reminders")
isk.wakes.until.clear(); isk.rouse(ME, "Ага"); assert news[-1] == set()
isk.watch.left = 5; isk.rouse(ME, "Ага"); assert isk.can("watch")
isk.rouse(ME, "Смотри", True); assert isk.can("album") and isk.can("looks")

# --- which words wake what, in both languages
for text, name in {"Сколько будет 5 + 5": "calculator", "Передай Ане привет": "letters", "Построй график синуса": "plots", "Сыграй что-нибудь": "music", "Научи меня математике": "teacher", "Remind me at five": "reminders", "Tell him I said hi": "letters",
                   "What is a mouse?": "wikipedia", "Flip a coin": "dice", "Что такое КСВ?": "radio", "Какая температура процессора?": "metrics", "Let's play a story": "stories"}.items():
    assert name in wakes.called(text), text
for text in ("Привет!", "Как дела?", "Good morning", "Я сегодня гулял с собакой", "Спасибо, спокойной ночи"):
    assert not wakes.called(text), (text, wakes.called(text))
en = tongue.family("en"); assert "asleep" in en.wakes.tool(["dice"])[1] and "coin" in en.wakes.tool(["dice"])[1]
print("ALL OK")
