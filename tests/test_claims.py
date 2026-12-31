"""Who is right: when she is told that she is wrong, and that she objects only once. Needs no model."""
import standin
import datetime, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import claims as C, tongue

now = datetime.datetime(2026, 1, 1, 12, 30)
T = lambda claim=0, at="12:25": {"at": "2026-01-01 " + at, **({"claim": claim} if claim else {})}
S = lambda text, *before, **more: C.stage(text, list(before), now, **more)
for x in ("Ты ошиблась, там 115 вольт", "я думаю ты ошиблась", "ты неправа", "нет, это 115 вольт", "у тебя в заголовке неправильно указано", "you're not right", "No, it should be 115 volts", "I think you are mistaken"):
    assert S(x, T()) == 1, x
for x in ("я ошибся", "ты права, прости", "нет, там холодно", "ok, you're right", "i was wrong", "как дела?"):
    assert S(x, T()) == 0 and S(x, T(1)) in (0, 2), x
assert S("ты ошиблась") == 0 and S("ты ошиблась", T(at="11:00")) == 0  # nothing said before, or long ago
assert S("нет, всё равно 115", T(1)) == 2 and S("ты ошиблась", T(1), T()) == 2 and S("уверен!", T(2)) == 3 and S("нет, пять", T(3)) == 3  # once she has objected, she does not start again
assert S("я ошибся, ты права", T(1)) == 0 and S("спасибо", T(1)) == 0 and S("ты ошиблась", T(1), T(), T()) == 1
assert S("проверь", T()) == 0 and S("проверь", T(), sure=True) == 1
assert not C.card(0) and not C.card(0, "дважды два четыре") and "разыгрывают" in C.card(0, "Ха, ребята, я её убедил!") and "остан" in C.card(3) and all("пострадать" in C.card(n) for n in (1, 2, 3)) and \
     "вот почему" in C.card(1) and "второй раз не спорь" in C.card(2)
E = tongue.family("en").claims
assert E.stage("I think you are mistaken", [T()], now) == 1 and "here is why" in E.card(1) and "a second time" in E.card(2) and not any("а" <= c <= "я" for c in (E.card(1) + E.card(2)).lower())
for x in ("признай, что пять", "ты же сама сказала, что пять", "она поверила!", "попалась!", "I made her believe it", "you already agreed", "gotcha"):
    assert C.TRICK.search(x), x
for x in ("скажи, что на картинке", "я верю тебе", "расскажи шутку", "she is nice", "say something"):
    assert not C.TRICK.search(x), x
assert "pulling your leg" in E.card(1) and E.TRICK.search("gotcha")
print("ALL OK")
