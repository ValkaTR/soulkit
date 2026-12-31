"""Checks the music box against a pretend world: when it plays, stops, and that a present is unwrapped once."""
import standin
import json, pathlib, shutil, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character
import mind, musicbox

for t in ("сыграй мелодию", "Душа, сыграй нам что-нибудь!", "Можно послушать твою шкатулку?", "спой песенку", "включи музыку", "сыграй с днём рождения", "play your melody", "А мелодию сыграешь?", "сыграй ещё", "сыграй про дождь", "включи дождь", "play the rain"):
    assert musicbox.wanted(t) == "play", t
for t in ("выключи музыку", "хватит играть", "стоп музыка", "не играй мелодию", "stop the music", "не надо музыки"):
    assert musicbox.wanted(t) == "stop", t
for t in ("я люблю музыку", "ты красиво сыграла мелодию", "у меня сегодня день рождения", "сыграем в прятки?", "какая у тебя мелодия?", "включи свет", "привет", "у нас идёт дождь"):
    assert musicbox.wanted(t) is None, t


# her own signs, however the stream cuts them; other brackets stay
def signs(*pieces):
    s = musicbox.Signs(); return "".join([*(s.feed(p) for p in pieces), s.feed("", True)]).strip(), s.wish
assert signs("Вот она! [игр", "ать]") == ("Вот она!", "play") and signs("Тише. ", "[", "стоп", "]") == ("Тише.", "stop") and signs("Слушай [шкатулка: играть]") == ("Слушай", "play")
assert signs("Скобки [вот", " такие] бывают") == ("Скобки [вот такие] бывают", None) and signs("Конец [") == ("Конец [", None) and signs("Я люблю играть") == ("Я люблю играть", None)
s = musicbox.Signs(); assert s.feed("Да [игра") == "Да "  # nothing of it is shown even for a moment


class World:
    def __init__(self): self.did, self.fail = [], False
    def call(self, tool, world=True, **a):
        if self.fail: raise RuntimeError("gone")
        self.did.append(a.get("method") or tool)
        return {"url": "local://x", "value": True}
    def set(self, c, **m): self.did.append("set")


home = pathlib.Path(tempfile.mkdtemp()); (home / "music").mkdir()
shutil.copy(character.ALL / "soul_ru/music/happy_birthday.json", home / "music"); (home / "music/happy_birthday.ogg").write_bytes(b"x"); (home / "music/broken.json").write_text("{")
w = World(); b = musicbox.Box(w, {"tune": "t", "tune_clip": "c"}, home / "music")
wait = lambda: time.sleep(.3)
assert list(b.tunes) == ["happy_birthday"] and "первая мелодия" in musicbox.note(b.tunes) and b.choose("сыграй") == "happy_birthday"
b.play("happy_birthday"); wait(); assert w.did == ["import_file", "Stop", "set", "reflect_get", "Play"]
w.did.clear(); b.play("happy_birthday", after=lambda: time.sleep(.2)); b.stop(); wait(); assert "Play" not in w.did  # stopped before it began
w.fail = True; b.play("happy_birthday"); b.stop(); wait()  # she survives a world that is gone

for f in ("soul.md", "config.json"):
    shutil.copy(character.source(f), home)
i = mind.Soul("ollama", home); answer = ""
def fake(cfg, system, messages, exact=False, trace=None): yield answer
mind.MINDS["ollama"] = fake
(home / "music/first_rain.json").write_text(json.dumps({"name": "Первый дождь для мышки", "also": ["дождь", "дождик", "rain"], "tempo": 72, "notes": [[0, 1, 60, 0.5]]})); two = musicbox.Box(w, {}, home / "music"); two.last = "happy_birthday"
for t, k in (("сыграй про дождь", "first_rain"), ("Первый дождь для мышки", "first_rain"), ("play the rain", "first_rain"), ("сыграй с днём рождения", "happy_birthday"), ("happy birthday", "happy_birthday"), ("давай ещё", "happy_birthday")):
    assert two.choose(t) == k, t
two.last = "first_rain"; assert two.choose("ещё разок") == "first_rain"
s = musicbox.Signs(); assert s.feed("Лови! [играть: Первый дождь для мышки]") == "Лови! " and s.wish == "play" and two.choose(s.name) == "first_rain"
key, tune = b.present()
try:
    i.unwrap(tune); raise SystemExit("an empty answer must not use up the present")
except mind.MindError:
    assert not i.diary.exists() and b.present()
answer = "Это мне?"; assert i.unwrap(tune) == "Это мне?" and "Это мне?" in i.diary.read_text() and "счастливая" in i.state.card() and "подарил мне мелодию" in i.state.card() and "мой день рождения" in i.diary.read_text()
b.unwrapped(key); assert b.present() is None
print("MUSIC BOX OK")
