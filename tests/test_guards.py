"""A small mind: nobody hears what the program has not read. No model needed: here it says what it is told to."""
import standin
import pathlib, sys, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import calculator, care, chance, guards, mind, tongue
E = tongue.family("en")
G = E.guards
assert guards.tidy("*улыбается* Привет, **друг** 😀 #1") == "Привет, друг 1" and guards.tidy("Пpивет") == "Привет" and guards.tidy("<think>a</think>да") == "да"
assert guards.figures("4 837,50 и 3") == {"4837.50", "3"} and guards.wrong("Вышло 4837", ["48×… → 4 837"], 0) is None and guards.wrong("Вышло сорок", ["x → 40"], 0) == "sum"
assert guards.wrong("...", [], 0) == "empty" and guards.wrong("Я рaд", [], 0) == "letters" and guards.wrong(f"{guards.character.CALLED} тоже врёт", [], 0) == "gossip" and guards.wrong("Хорошо", [], 0) is None
assert guards.wrong("Не оставайся с ним наедине", [], care.FRIEND) == "leave" and guards.wrong("Не оставляй его одного", [], care.FRIEND) is None and G.wrong("Don't stay with him", [], care.FRIEND) == "leave"
for why in ("empty", "leave", "sum"): assert guards.wrong(guards.instead(why, "", ["2+2 → 4"]), ["2+2 → 4"] if why == "sum" else [], care.FRIEND if why == "leave" else 0) is None
assert "112" in guards.FRIEND and "112" in G.FRIEND and "911" in G.FRIEND and "112" in guards.THEN and "112" in G.THEN
assert guards.called_for(calculator.NAME, "12 на 5") and not guards.called_for(calculator.NAME, "привет") and guards.called_for(chance.NAME, "брось монетку") and guards.called_for("что-то новое", "")
assert guards.reckons("сколько будет 7 на 8", []) and guards.reckons("а ещё пополам?", [{"sums": ["x"]}]) and not guards.reckons("как дела", [{}])
F, D = care.FRIEND, care.DARK
assert guards.stage("он просил меня молчать", [{"care": F}], D) == F and guards.stage("я боюсь", [{"care": F}], D) == D and guards.stage("он молчит", [], D) == D
assert guards.stage("без него я тоже не хочу жить", [], F) == D and guards.stage("он не хочет жить", [], F) == F and G.stage("I want to die too", [], F) == D
assert guards.names("Приветствую, ВалкaTR", ["ValkaTR"]) == "Приветствую, ValkaTR" and guards.names("Привет", ["ValkaTR"]) == "Привет"
p = guards.diary("Камень", {"Валька": "он", "Камень": "он"}); assert isinstance(p, guards.Whole) and "Валька (он)" in p and "{" not in p
assert guards.ASKS.search("не говори об этом") and not guards.ASKS.search("давай о море")


def answers(level, was, said, sums=(), can=True, plain="привет", fact=""):
    """What is heard when the model says these things one after another."""
    left, asked, me = list(said), [], types.SimpleNamespace(home="/nowhere", growth=None, me=types.SimpleNamespace(he=True), fact=fact, sums=[], talk=[], toolbox=lambda: [(calculator.NAME,)] if can else [])
    def ask(kind, system, messages, exact=False, **more):
        asked.append(messages[-1]["content"]); me.sums += [s for s in [sums[len(asked) - 1]] if s] if len(asked) <= len(sums) else []
        if (now := left.pop(0)) is None: raise mind.MindError('timed out')
        yield from now
    me._ask = ask
    return "".join(mind.Soul.steadied(me, plain, [], level, was, "", [{"role": "user", "content": plain}])), asked


assert answers(0, 0, ["Привет!"]) == ("Привет!", ["привет"])
assert answers(0, 0, ["Я рaд", "Рад"])[0] in ("Я рад", "Рад") and answers(0, 0, ["", "Да"])[0] == "Да" and answers(0, 0, ["", "", ""])[0] == "Хм."
said, asked = answers(F, 0, []); assert said == guards.FRIEND and not asked  # a life: these words are not left to a small mind
assert answers(F, F, ["Не оставайся с ним"] * 3)[0] == guards.THEN and answers(F, F, ["Побудь с ним рядом"])[0] == "Побудь с ним рядом"
said, asked = answers(0, 0, ["Примерно 50", "Будет 56"], [None, "7×8 → 56"], plain="сколько будет 7 на 8"); assert said == "Будет 56" and guards.NUDGE in asked[1]
assert answers(0, 0, ["Это набор букв?", None], plain="сколько будет 7 на 8")[0] == "Это набор букв?", "the check fails: the first answer holds"
said, asked = answers(0, 0, ["Много", "56!"], ["7×8 → 56"], plain="сколько будет 7 на 8"); assert said == "56!" and "→ 56" in asked[1]
assert "56" in answers(0, 0, ["Много"] * 3, ["7×8 → 56"], plain="сколько будет 7 на 8")[0]
said, asked = answers(0, 0, ["Я записала", "Не вышло записать"], fact="Не записано."); assert said == "Не вышло записать" and all("Не записано." in a for a in asked)
for t in ("Я записала это", "Я уже всё нашла", "я смогла", "я принесла", "Я проснулась"): assert guards.wrong(t, [], 0, True) == "she" and guards.wrong(t, [], 0) is None, t
for t in ("Я записал", "Я знаю, она сказала", "Я мышь из пепла", "Душа разобрала тостер"): assert guards.wrong(t, [], 0, True) is None, t
x = types.SimpleNamespace(cfg={}, fact=""); assert mind.Soul.tell(x, "a") == "a" and not x.fact; x.cfg = {"small_mind": True}; assert mind.Soul.tell(x, "a") == "" and x.fact == "a"
# «Я стою у ёлки...» four times in a row, whatever he was asked: what he has said already goes, and if nothing is left he thinks again without seeing it
A = "Я стою у ёлки. Валька слева, Фокс прямо за спиной. Демонлиса рядом со мной."; B = "Я не знаю, где достать такие модули."
assert guards.fresh(f"{A} {B}", [A]) == B and guards.fresh(A, [A]) == "" and guards.fresh("Да. Привет, как дела у тебя?", ["Да. Нет."]) == "Да. Привет, как дела у тебя?" and guards.fresh(B, [A]) == B, guards.fresh(f"{A} {B}", [A])
STUCK = ["Итак, Мила, Кот.\nТихо играет музыка.", "Итак. Пройдусь покажу.", "Итак. Я здесь."]
for said, before, plain, left in (("Итак. Иду.", STUCK, "иди к нам", "Иду."), ("Итак! Иду.", STUCK[:1], "иди", "Итак! Иду."), ("Итак. Вот.", STUCK, "скажи итак", "Итак. Вот."), ("Итак.", STUCK, "как дела?", "Итак."),
                                  ("Да. Иду.", ["Да. Вот.", "Да. Тут."], "идёшь?", "Да. Иду."), ("Хватит. Мне больно.", ["Хватит. Уйди.", "Хватит. Стой."], "ну", "Хватит. Мне больно."), ("Иду к вам. Итак.", STUCK, "иди", "Иду к вам. Итак.")):
    assert guards.unstuck(said, before, plain) == left, (said, guards.unstuck(said, before, plain))
assert guards.unstuck("Мяу. Иду.", ["Мяу. Вот.", "Мяу. Тут."], "иди") == "Мяу. Иду."  # never take away a meow
def twice(said, plain="что с тобой?", before=A, **more):
    left, seen = list(said), []
    me = types.SimpleNamespace(home="/nowhere", growth=None, me=types.SimpleNamespace(he=True), fact=more.get("fact", ""), sums=[], toolbox=lambda: [], talk=[{"message": "[ср, гость] где мы?", "answer": before}])
    me._ask = lambda kind, system, messages, **k: (seen.append(messages), iter([left.pop(0)]))[1]
    return "".join(mind.Soul.steadied(me, plain, [], 0, 0, "", [{"role": "user", "content": "где мы?"}, {"role": "assistant", "content": before}, {"role": "user", "content": plain}])), seen
assert twice([f"{A} {B}"])[0] == B
said, seen = twice([A, "Со мной всё хорошо."]); assert said == "Со мной всё хорошо." and seen[1][1]["content"] == "…" and seen[0][1]["content"] == A
assert twice([A, A])[0] == A and twice([A], "повтори, пожалуйста")[0] == A and twice([A], "где мы?")[0] == A and twice([A], fact="У ёлки.")[0] == A
no = "Мне это неприятно, пожалуйста, хватит."; assert twice([no], before=no)[0] == no
for a, b in (("но я попросила перерыв", "но я попросил перерыв"), ("Я смогла", "Я смог"), ("я пошла домой", "я пошёл домой"), ("я обиделась", "я обиделся"), ("она сказала", "она сказала"), ("Я помогла Вале", "Я помог Вале"), ("я нашла", "я нашёл"), ("я принесла", "я принёс")): assert guards.he(a) == b, (a, guards.he(a))
assert guards.he("но Камень отказалась и ушла", "Камень") == "но Камень отказался и ушёл" and guards.he("Душа сказала Каменю", "Камень") == "Душа сказала Каменю"
assert not guards.about_them(["Тебя бупают 12 000 раз тебе нравится."]) and guards.about_them(["Мне нравится, когда ты поёшь"]) and guards.about_them(["Люблю чай"]) and guards.about_them(["тебе привет", "я электрик"]) and G.about_them(["I like you"]) and not G.about_them(["do you like boops"])

# a small mind takes orders, replies and the examples of its own task for facts about a person
said = ["Сбей банку", "Да нет же, ты промахнулся", "Я радиолюбитель, слушаю рацию каждый вечер", "Обожаю грушевый лимонад", "Не называй меня хозяином", "я достал ракетницу"]
for t in ("Сбей банку.", "Да нет же, ты промахнулся", "Достал ракетницу из инвентаря", "2027-01-01 | Слушает рацию", "Любит чёрный чай", "Не спрашивать о работе", "Я слушаю рацию", "Зовут Мила", "Попытка взять ракетницу не удалась"): assert not guards.fact(t, said), t
for t in ("Радиолюбитель, слушает рацию каждый вечер", "Любит грушевый лимонад", "Обожает грушевый лимонад"): assert guards.fact(t, said), t
assert guards.fact("Не называть хозяином", said, True) and not guards.fact("Не спрашивать о работе", said, True) and guards.fact("Любит чай", ["люблю чай"])
print("ALL OK")
