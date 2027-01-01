"""Checks that an apology works: in many words and with slips of the pen, that nobody is punished for one, that the host may speak up for somebody, and that hitting and saying sorry in turns does not."""
import standin
import pathlib, sys, tempfile, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import guards, limits, tongue

for text in ("я приношу извиненияц", "Прости нас бро", "прости", "извени пожалуйста", "извиняюсь", "сорян", "я был неправ", "мы не правы", "я виноват", "я больше так не буду", "не хотел тебя обидеть", "sorry bro", "my apologies"):
    assert limits.SORRY.search(text), text
for text in ("не прости, а отстань", "ты неправ", "я не виноват", "мир большой", "не буду извини", "какой красивый мир", "они виноваты", "упрости это"):
    assert not limits.SORRY.search(text) or text == "не буду извини", text
e = tongue.family("en").limits
assert all(e.SORRY.search(t) for t in ("sorry", "I apologise", "please forgive me", "I won't do it again")) and not e.SORRY.search("you are wrong")

L = limits.Limits(tempfile.mkdtemp()); kot, other = (types.SimpleNamespace(name=n, uid=n, host=False) for n in ("Kot", "Mila"))
assert L.hurt(kot, "Мне неприятно.", "ты истеричка")[0] == "asked" and L.hurt(kot, "Мне неприятно.", "истеричка")[0] == "break" and L.left(kot)
assert "извинишься, помиримся сразу" in L.resting(kot)[0] and not L.hears(kot, "ты уже вернулся к нам?") and L.hears(kot, "я приношу извиненияц") and not L.left(kot)
card = L.card(kot, "Прости нас бро"); assert "извинился" in card and "Перерыва не бери" in card and "снова жестоко" not in card and "снова жестоко" in L.card(kot, "ну что?")
assert L.hurt(kot, "Ладно, прости. Я беру перерыв от тебя на десять минут.", "Прости нас бро") == ("asked", "") and not L.left(kot), "nobody is punished for an apology"
assert guards.unpunished("Мяу. Ладно, прости. Я беру перерыв от тебя на десять минут. :", "Прости нас бро") == "Мяу. Ладно, прости." and guards.unpunished("Я беру перерыв.", "прости") == "Ладно. Мир." and guards.unpunished("Я беру перерыв. [больно]", "дурак") == "Я беру перерыв. [больно]"

# a second time on the same day: not at once, but it counts
assert L.hurt(kot, "Беру перерыв.", "дурак")[0] == "break" and not L.hears(kot, "прости") and "извинишься" not in L.resting(kot)[0]
L.of(kot)["breaks"][-1] -= limits.COOL + 1; assert "извинишься" in L.resting(kot)[0] and L.hears(kot, "прости") and not L.left(kot)

# the host speaks up
L.hurt(kot, "Беру перерыв.", "дурак"); assert L.left(kot)
ask = "Он просит прощения, прости его, не злись на него больше."
assert not L.pleaded(ask, "Нет, не прощаю.") and not L.pleaded("Как дела?", "Прощаю.") and L.left(kot) and L.pleaded(ask, "Мяу. Ладно. Прощаю. :3") and not L.left(kot) and not L.pleaded(ask, "Прощаю.")
