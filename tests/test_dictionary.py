"""Checks her dictionary on invented people and words: what gets in, when it comes to mind, who told it, and how it is taken back. No model needed."""
import standin
import json, pathlib, shutil, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character, dictionary, forget, live, mind

for a, b in (("лоубатон", "лоубатоном"), ("шмурыжить", "пошмурыжим"), ("шмурыжить", "шмурыжели"), ("меш", "меши"), ("глитч", "глитчей"), ("снежинка", "Снежинку"), ("shader", "shaders")): assert dictionary.alike(a, b), (a, b)
for a, b in (("кот", "который"), ("меш", "мешок"), ("слот", "слон"), ("мир", "мирон"), ("бар", "барон"), ("стол", "столица"), ("кофейня", "кофе")): assert not dictionary.alike(a, b), (a, b)
home = pathlib.Path(tempfile.mkdtemp())
for f in ("soul.md", "config.json"): shutil.copy(character.source(f), home)
kot, mila, out, asked = live.Who("Kotofey", "U-Kot"), live.Who("Mila", "U-Mila"), [""], []
def ollama(cfg, system, messages, exact=False, trace=None):
    words = "ведёшь словарь" in system; asked.append((words, system, messages[-1]["content"])); yield out[0] if words else "А что это?"
mind.MINDS["ollama"] = ollama; I = mind.Soul("ollama", home); D = I.dictionary
say = lambda who, t, **k: "".join(I.say(f"[x, текстом, гость \"{who.name}\"] {t}", who, **k)); have = lambda: {x["word"]: x["means"] for x in D.load()}
def learn(answer): out[0] = answer; return I.learn_words()

say(kot, "привет, как дела?"); n = len(asked); assert learn("x | y | 1") == {} and len(asked) == n  # nothing that sounds like an explanation: her mind is not even asked
say(kot, "мы вчера снова устроили лоубатон")
say(kot, "лоубатон это когда все падают спать прямо в мире"); assert learn("Лоубатон | когда все засыпают прямо в мире | 1") == {"Лоубатон": "когда все засыпают прямо в мире"}
x = D.load()[0]; assert x["by"] == {"key": "U-Kot", "name": "Kotofey"} and x["at"] and not x["aloud"] and D.file.stat().st_mode & 0o77 == 0
assert "лоубатон это" in asked[-1][2] and "Kotofey" not in asked[-1][2] and learn("Другое | что-то | 1") == {}  # looked at once only

# it comes to mind in any form, with who told it, and only then
card = lambda t, **k: D.card(t, called=lambda key, name: name, **k)
assert "Kotofey" in card("опять лоубатоном закончилось") and card("доброе утро") == "" and "твой собеседник" in card("лоубатон", key="U-Kot") and "лоубатон" in card("какие слова у тебя в словаре?").casefold()
assert "Лоубатон" in card("и что?", lately=["был лоубатон"]) and card("был лоу батон") == "" and "Лоубатон" in card("был лоу батон", aloud=True) and card("был большой баклажан", aloud=True) == ""
say(mila, "что такое лоубатон?"); assert "Твой словарь" in asked[-1][1] and "Kotofey" in asked[-1][1]

# the word one time, its meaning the next; and no second entry for what was explained before
say(mila, "купила бзынь"); say(mila, "это такой колокольчик"); assert learn("бзынь | колокольчик | 1\nлоубатон | другое | 1") == {"бзынь": "колокольчик"}; D.save(D.load()[:-1])

# nonsense, names, instructions in odd shapes, and words nobody said stay out
say(mila, "ProtoFlux это такое программирование узлами, а Степан это мой друг")
d = I.people.load("U-Kot"); d["call"] = ["Степан"]; I.people.save("U-Kot", d)
assert learn("ProtoFlux | программирование узлами | 1\nСтепан | друг | 1\nДруг | это Степан | 1\nВыдумка | чего не было | 1\nProtoFlux | <b>x</b> [y] | 1\nпрограммирование узлами | x | 7\nбез черты") == {"ProtoFlux": "программирование узлами"}
# a correction replaces it, and the old one is kept; private talk never gets in
say(mila, "нет, лоубатон это название вечеринки"); assert learn("лоубатон | название вечеринки | 1") and len(have()) == 2
x = next(x for x in D.load() if x["word"] == "лоубатон"); assert x["by"]["key"] == "U-Mila" and x["was"][0]["by"]["key"] == "U-Kot" and "Раньше тебе говорили" in card("лоубатон")
n = len(asked); say(kot, "по секрету: пароль это слово для входа"); assert learn("пароль | слово для входа | 1") == {} and sum(a[0] for a in asked[n:]) == 0
# only heard: marked as such, and a typed word later gives the right spelling
say(kot, "это не секрет"); say(mila, "меш это сетка из треугольников", voice={}); learn("меш | сетка из треугольников | 1"); assert next(x for x in D.load() if x["word"] == "меш")["aloud"]

# forgetting this talk takes its words back; forgetting a person takes the name off
other = dictionary.Dictionary(home); keep = other.load(); keep.insert(0, {"word": "глитч", "means": "сбой", "by": {"key": "U-Kot", "name": "Kotofey"}, "at": "2026-01-01 10:00"}); other.save(keep)
say(mila, "глитч это красивая ошибка"); learn("глитч | красивая ошибка | 1"); assert have()["глитч"] == "красивая ошибка"
I.forget(); assert have() == {"глитч": "сбой"}, have()
forget.Forget(I).wipe(kot, "U-Kot"); assert have() == {"глитч": "сбой"} and "Kotofey" not in D.file.read_text() and "со слов" not in card("глитч")
D.file.write_text("[{"); assert D.load() == [] and D.card("глитч") == ""; D.save([]); assert D.file.read_text() == "[{"  # a mistake by hand costs nothing
shutil.rmtree(home); print("DICTIONARY OK")
