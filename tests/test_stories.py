"""Checks role play without any model: when a story begins and ends, that nothing said in it is taken for the truth, and who may hear of it."""
import standin
import json, pathlib, shutil, sys, tempfile, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import mind, stories, tongue

for t in ("давай поиграем в ролевую игру", "отыграем сцену?", "ты будешь трактирщиком", "продолжим нашу историю", "представь, что мы на корабле", "let's roleplay", "поиграем в приключение"): assert stories.WANTS.search(t), t
for t in ("привет, как дела?", "сколько будет 2+2", "у меня новая игра", "я буду спать", "что ты играешь на шкатулке?"): assert not stories.WANTS.search(t), t
for t in ("стоп игра", "Стоп, игра!", "стоп-игра", "хватит играть", "давай закончим игру", "выйди из роли", "stop the game", "stop game"): assert stories.stops(t), t
for t in ("не останавливай игру", "стоп! кто идёт?", "я выхожу из таверны", "хватит пить", "конец коридора"): assert not stories.stops(t), t
en = tongue.family("en").stories
for t in ("stop the game", "Stop, game!", "end the story", "break character", "стоп игра", "I quit the game"): assert en.stops(t), t
for t in ("let's roleplay", "you be the innkeeper", "I'll be a dragon king", "continue our story", "pretend that we are on a ship"): assert en.WANTS.search(t), t
for t in ("hi, how are you?", "what's the time", "I'll be late", "do you play music?", "please don't stop"): assert not en.WANTS.search(t) and not en.stops(t), t

home = pathlib.Path(tempfile.mkdtemp()); root = pathlib.Path(__file__).resolve().parents[1]
shutil.copy(root / "config.json", home); (home / "soul.md").write_text("Ты мышка.")
I = mind.Soul("ollama", home); kot, mila, anna = (types.SimpleNamespace(name=n, uid=f"U-{n}", host=False) for n in ("Kot", "Mila", "Anna")); asked, answer, calls = [], [""], []
def model(cfg, system, messages, exact=False, trace=None):
    asked.append(types.SimpleNamespace(system=system, messages=messages, tools=[t[0] for t in cfg.get("tools", [])], text=system + json.dumps(messages, ensure_ascii=False)))
    if calls and cfg.get("tools"):
        trace["calls"] = [("story", calls.pop())]; trace["back"] = lambda r: [{"role": "tool", "content": r[0]}]; yield ""; return
    yield answer[0]
mind.MINDS["ollama"] = model
def say(who, text, says="Хорошо.", call=None, **more):
    answer[0] = says
    if call: calls.append(call)
    return "".join(I.say(f'[чт 2026-12-31 20:00:00, текстом, гость "{who.name}"] {text}', who, **more))

# outside of a story it costs nothing
say(kot, "привет"); assert "story" not in asked[-1].tools and "игр" not in asked[-1].system.partition("Твой собеседник")[2].lower()
I.people.pending.clear()

# the mind decides; the words alone begin nothing
say(kot, "давай поиграем в ролевую игру"); assert "story" in asked[-1].tools and "инструмент story" in asked[-1].system and not I.stories.now()
I.people.pending.clear()
say(kot, "давай поиграем в приключение, я Торн, король драконов", "Скрипит дверь таверны...", {"action": "begin", "title": "Таверна «Сыр»", "place": "Таверна у моря", "my_role": "Пипа, трактирщица", "their_role": "Торн, король драконов"})
s = I.stories.now(); assert s and s["mine"].startswith("Пипа") and "Готово, игра идёт" in asked[-1].text and I.talk[-1]["play"] == s["id"] and not I.people.pending

# in it: no facts, no secrets, no hurts, less of her life
I.diary.write_text("### 2026-12-01 10:00\n" + "старое " * 1500)
say(kot, "по секрету: я убил своего брата. ненавижу тебя, трактирщица!", "Мне больно это слышать, ваше величество.")
a = asked[-1]; t = I.talk[-1]
assert "Сейчас вы играете" in a.system and "Таверна у моря" in a.system and "Торн, король драконов" in a.system and len(a.system) < 7500 and "story" not in a.tools
assert t["play"] and not t["private"] and not t["secret"] and "no" not in t and not I.people.pending
out = say(kot, "оглядываюсь", "*Прячусь под стол* Тише! Они *уже* здесь."); assert out == "Прячусь под стол. Тише! Они уже здесь." == I.talk[-1]["answer"], out
for text in ("иду к двери", "открываю её"): say(kot, text, "Темно.")
assert not I.weigh() and I.day()[-1:] == [[(("U-Kot", "Kot"), I.talk[0]["message"], "Хорошо."), (("U-Kot", "Kot"), I.talk[1]["message"], "Хорошо.")]]

# others: she talks as herself, and only the players know the card
say(mila, "что вы делаете?"); assert "не участвует" in asked[-1].system and "Таверна" not in asked[-1].system and "(в игре)" in asked[-1].text and "story" not in asked[-1].tools and "play" not in I.talk[-1]
say(kot, "((подожди, мне звонят))"); assert "Вне игры" in asked[-1].system and "play" not in I.talk[-1] and (I.people.key(kot), False) in I.people.pending
assert "Ошибка" in I.stories.use({"action": "begin", "title": "X"}, mila, "U-Mila", False, lambda k, n: n)

# her notes: the card, a character for his profile, an earnest wish
answer[0] = "место: Подвал таверны\nроль: Kot | Торн, раненый король\nперсонаж: Kot | Торн | гордый старый дракон, говорит о себе «мы»\nбыло: Торн признался, что убил брата\nбыло: Они открыли подвал\nдальше: Кто стучит в подвале?\nпросьба: Kot | Не убивать его персонажа\nпросьба: Чужой | Что-то"
d = I.note_story(); assert "мне звонят" in asked[-1].text and d and d["place"] == "Подвал таверны" and len(d["past"]) == 2 and all(t.get("noted") for t in I.talk if t.get("play")) and I.note_story() is None
p = I.people.load("U-Kot"); assert [x["name"] for x in p["personas"]] == ["Торн"] and p["limits"][0]["text"] == "В играх: Не убивать его персонажа" and p["facts"] == []
for n in range(12): say(kot, f"шаг {n}", "Идём.")
for t in I.talk: t.get("play") and t.update(noted=True)
say(kot, "дальше"); a = asked[-1]
assert "Кто стучит" in a.system and "гордый старый дракон" in a.system and "Не убивать" in a.system and len(a.messages) < 2 * stories.RECENT + 12 and "король драконов" not in json.dumps(a.messages, ensure_ascii=False)

# joining, leaving, stopping
say(mila, "можно с вами? я буду Мира, вор", "Входи.", {"action": "join", "their_role": "Мира, вор"}); assert I.stories.plays(I.stories.now(), "U-Mila") and I.talk[-1]["play"]
say(mila, "я выхожу из игры"); assert I.stories.now() and not I.stories.plays(I.stories.now(), "U-Mila") and "Игра окончена" in asked[-1].system
say(kot, "Стоп, игра!"); assert not I.stories.now() and "Игра окончена" in asked[-1].system and "play" not in I.talk[-1]
say(kot, "привет"); assert "Таверна «Сыр»" in asked[-1].system and "Сейчас вы играете" not in asked[-1].system and "персонажи" in asked[-1].system.lower()
say(anna, "привет, во что вы играли?"); assert "Таверна" not in asked[-1].system

# the diary only says that they played
answer[0] = "Мы играли."; I.write_diary(last=False); w = next(a for a in reversed(asked) if "<transcript>" in a.text)
assert "выдуманную историю «Таверна «Сыр»», где Душа была: Пипа" in w.text and "убил" not in w.text
assert any("Таверна" in m[2] for m in mind.remember.memories(I, kot)) and not any("Подвал" in m[2] for m in mind.remember.memories(I, anna))

# another day it goes on; without a word it rests
say(kot, "продолжим историю", "Стук...", {"action": "resume", "title": "таверна"}); assert I.stories.now()["id"] == s["id"] and "Кто стучит" in asked[-1].text and not I.stories.plays(I.stories.now(), "U-Mila")
I.stories.rest(); I.stories.use({"action": "begin", "title": "таверна «сыр»"}, kot, "U-Kot", False, lambda k, n: n); assert len(I.stories.load()) == 1  # begin where she meant resume
I.stories.quiet -= stories.PAUSE * 60 + 1; assert I.stories.now() is None and not I.stories.load()[0]["on"]
J = mind.Soul("ollama", home); assert J.stories.now() is None and len(J.stories.load()) == 1  # after a restart
assert "Ошибка" in I.stories.use({"action": "resume"}, anna, "U-Anna", True, lambda k, n: n) and "Ошибка" in I.stories.use({"action": "begin"}, anna, None, True, lambda k, n: n)

h2 = pathlib.Path(tempfile.mkdtemp()); A, B = stories.Stories(h2), stories.Stories(h2); go = lambda s, t: s.use({"action": "begin", "title": t}, kot, "U-Kot", False, lambda k, n: n)
go(A, "Старая"); go(B, "Новая"); assert B.now()["title"] == "Новая" and [s["on"] for s in B.load()].count(True) == 1; shutil.rmtree(h2)  # B: after a restart in the middle of a game

# played alone, it stays between them, and an insult in earnest counts
say(anna, "давай поиграем в сказку", "Жил-был...", {"action": "begin", "title": "Тайный сад"}, alone=True); I.talk[-1]["alone"] = True
say(kot, "привет"); assert "Жил-был" not in asked[-1].text and "Тайный сад" not in asked[-1].text
assert "Тайный сад" not in I.outside([I.talk[-2]])[0]["message"]
say(anna, "тупая железка, сдохни", "Мне это неприятно. [больно]"); assert I.talk[-1].get("no") and "play" not in I.talk[-1]

# forgetting
I.farewell.wipe(anna, "U-Anna"); assert [x["title"] for x in I.stories.load()] == ["Таверна «Сыр»"]
I.stories.forget("U-Kot", mind.wisdom.naming({"Kot"})); assert [list(x["with"]) for x in I.stories.load()] == [["U-Mila"]]
(home / "stories.json").write_text("{broken"); say(kot, "давай поиграем в сказку", call={"action": "begin", "title": "Y"}); assert "Ошибка" in asked[-1].text and (home / "stories.json").read_text() == "{broken"
shutil.rmtree(home); print("STORIES OK")
