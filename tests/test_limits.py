"""Checks her right to say no: the hidden sign, first a request and then a break, apologies, trouble, and that others are not affected. No model needed."""
import standin
import json, pathlib, shutil, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character
import limits, live, mind, state

clock = [1e6]
limits.time = types.SimpleNamespace(time=lambda: clock[0])
home = pathlib.Path(tempfile.mkdtemp())
for f in ("soul.md", "config.json"): shutil.copy(character.source(f), home)
kot, mila, valka = live.Who("Kot", "U-Kot"), live.Who("Mila", "U-Mila"), live.Who("ValkaTR", "U-V", True)
I = mind.Soul("ollama", home); L = I.limits; seen = {}; reply = [""]

# the sign never gets out, however it is cut; other signs and ordinary brackets pass
for whole in ("Мне это неприятно. [больно]", "Мне это неприятно.[Больно]", "Беру перерыв на 10 минут [перерыв]"):
    for size in (1, 2, 5, 99):
        s = limits.Sign(); out = "".join(s.feed(whole[i:i + size]) for i in range(0, len(whole), size)) + s.feed("", True)
        assert s.seen and "[" not in out and out == whole.partition("[")[0].strip(), (size, out)
for whole in ("Играю! [играть: Дождь]", "Раз, два\n три [сноска, и очень длинная] вот."):
    s = limits.Sign(); assert "".join(map(s.feed, whole)) + s.feed("", True) == whole and not s.seen

def fake(cfg, system, messages, exact=False, trace=None):
    seen["system"] = system
    yield from reply[0]
mind.MINDS["ollama"] = fake
def say(text, answer, who=kot):
    reply[0] = answer
    return "".join(I.say(f"[x, гость] {text}", who))

assert say("ты просто бот?", "Может быть!") == "Может быть!" and not L.asked(kot) and "[больно]" in seen["system"]
assert say("гадость", "Мне это неприятно. [больно]") == "Мне это неприятно." and L.asked(kot) and not L.left(kot)
assert I.talk[-1]["answer"] == "Мне это неприятно."
say("привет", "Привет!", mila); assert "попросила перестать" not in seen["system"]
out = say("гадость", "Хватит. [больно]"); assert "попросила перестать" in seen["system"] and "перерыв" in out and "10 минут" in out and L.left(kot) == 10
assert not L.hears(kot, "эй") and L.hears(mila, "эй") and L.hears(valka, "эй")
assert L.resting(kot)[1] and not L.resting(kot)[1] and "10 минут" in L.resting(kot)[0]

# her own words count without the sign, but not every mention of the word
ann, bob = live.Who("Ann", "U-Ann"), live.Who("Bob", "U-Bob")
for t in ("Мне неприятно, когда шумят.", "Мне не больно!", "Сделай перерыв в работе.", "Тебе неприятно?"): say("м", t, ann); assert not L.asked(ann), t
say("гадость", "Мне это неприятно. Перестань.", ann); assert L.asked(ann) and not L.left(ann)
assert "перерыв" in say("гадость", "Мне это неприятно. Перестань.", ann) and L.left(ann)
say("гадость", "Я возьму перерыв от этого разговора.", bob); assert L.left(bob)

# a call for help ends the break, also for what comes next
assert L.hears(kot, "мне очень плохо, помоги") and not L.left(kot) and L.hears(kot, "спасибо") and "о помощи" in L.card(kot)
L.of(kot).update(trouble=0, until=clock[0] + 600)
# an apology ends the break, once a day; the next cruelty starts a new one at once
assert not L.hears(kot, "не прости, а отстань") and L.hears(kot, "Прости меня") and not L.left(kot) and "извинился" in L.card(kot, "Прости меня")
assert say("гадость", "Беру перерыв. [больно]") == "Беру перерыв." and L.left(kot) and not L.hears(kot, "прости")
clock[0] += 10 * 60 + 1; assert L.hears(kot, "эй") and L.asked(kot)
clock[0] += limits.WARNED; assert not L.asked(kot)
# a sign without words still says something; the host is no exception
assert "неприятно" in say("гадость", "[больно]", valka); say("гадость", "Перерыв. [больно]", valka); assert L.left(valka)
# 0: no breaks at all
(home / "config.json").write_text(json.dumps({**json.loads((home / "config.json").read_text()), "break_minutes": 0}))
say("гадость", "Нет. [больно]", mila); say("гадость", "Нет. [больно]", mila); assert not L.left(mila) and L.asked(mila) and "перерыв на" not in L.card(mila)
assert [limits.count(n) for n in (.2, 1, 3, 10, 12, 21)] == ["1 минуту", "1 минуту", "3 минуты", "10 минут", "12 минут", "21 минуту"]

# she may write down that she is hurt, but no wish or thought grows out of it
S = state.State(home)
d = S.reflect(lambda *a: "чувство: немного обижена | со мной говорили жестоко\nмысль: какая обида\nжелание: маленькое | чтобы обида прошла | обида", [("[x] м", "о")], "")
assert d == {"feeling": "немного обижена | со мной говорили жестоко"}, d
d = S.reflect(lambda *a: "чувство: обижена | он ушёл, а я скучаю", [("[x] м", "о")], ""); assert not d

# in the world: told aloud once, then only shown; her own friends still get answers
W = live.Life.__new__(live.Life); W.isk, did = I, []
W.tell, W.bubble = lambda t, **k: did.append("said"), lambda t, **k: did.append("shown")
for _ in range(3): W.rest(valka, "эй")
assert did == ["said", "shown", "shown"]
shutil.rmtree(home); print("LIMITS OK")
