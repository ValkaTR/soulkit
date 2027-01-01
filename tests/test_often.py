"""How often faces and catchwords come: often.py. No model."""
import standin
import json, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import dials as D, often as O, smiley

h = pathlib.Path(tempfile.mkdtemp()); (h / "config.json").write_text("{}")
say = lambda t: D.do(h, D.asked(t), "ru")
assert O.hint(h, "ru") == "" and D.get(h, O.FACES) == O.OWN, "as before, until somebody wants it otherwise"
assert "часто" in say("ставь смайлы чаще") and "всегда" in say("чаще ставь смайлы") and "Так и есть" in say("ставь смайлы чаще") and "часто" in say("смайлы реже" if D.asked("смайлы реже") else "ставь смайлы реже")
assert "закончи ответ" in O.hint(h, "ru", throw=lambda: .5) and "обойдись без смайлов" in O.hint(h, "ru", throw=lambda: .9) and O.hint(h, "ru", faces=False) == "" and "словеч" not in O.hint(h, "ru")
assert O.bans(O.hint(h, "en", throw=lambda: .9), "en") and not O.bans(O.hint(h, "en", throw=lambda: 0), "en") and not O.bans("", "ru")
assert "никогда" in say("не говори словечки") and all("без своих словечек" in O.hint(h, "ru") for _ in range(20)); assert "всегда" in say("настройка частота словечек всегда") and all("вставь" in O.hint(h, "ru") for _ in range(20))
assert "как сама хочет" in say("настройка смайлы по умолчанию") and "смайл" not in O.hint(h, "ru")
for t in ("не ставь чайник", "говори чаще", "ставь музыку", "пиши мне чаще"): assert not D.asked(t), t
assert all(map(O.typed, ("чаще", "реже", "никогда", "often", "как сама хочет"))) and not any(map(O.typed, ("", ":3", "- :D", "+ :D смешно", "заново")))
# without faces nothing of them is left, in whatever pieces the answer comes
for t, r in {"Тут! :3": "Тут!", "Ой :3 и =^.^= вот": "Ой и вот", "Мышка ~(__^>": "Мышка", "a  b\nc >.<\nd 3 > 2, 5:30": "a  b\nc\nd 3 > 2, 5:30", "Привет.": "Привет.", ":3": ""}.items():
    for n in (1, 2, 5, 99):
        w = O.Without(True); assert "".join(w.feed(t[i:i + n]) for i in range(0, len(t), n)) + w.feed("", final=True) == r, (t, n)
w = O.Without(False); assert w.feed("a :3") == "a :3" and w.feed("", final=True) == ""
print("ok")
