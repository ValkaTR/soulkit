"""Checks the faces of signs: they survive the tidying of a small mind, are never spoken, and a time of day is no face."""
import standin
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import tempfile
import guards, live, mouth, smiley as S

home = pathlib.Path(tempfile.mkdtemp())
ALL = [*S.parsed(S.USUAL["ru"]), *S.MORE]; assert list(S.parsed(S.USUAL["ru"])) == list(S.parsed(S.USUAL["en"])) and len(ALL) == 24
for face in ALL:
    assert guards.tidy(f"Иду. {face}") == f"Иду. {face}" and S.drop(f"Иду. {face}") == "Иду." and S.drop(face) == "", face
assert guards.tidy("**Иду** \U0001F600 :3") == "Иду :3" and S.plain("Иду \U0001F600") == "Иду "
assert guards.tidy("Не я. [~(__^>") == guards.tidy("Не я. [~(__^>]") == "Не я. ~(__^>" and guards.tidy("Вот [показать: №5]") == "Вот [показать: №5]"
for text in ("Сейчас 12:30.", "Счёт 2:3.", "a:D1", "Без лиц."):
    assert S.drop(text) == text, text
assert mouth.sentences("Мяу. Иду к вам! =o.o=", final=True)[0] == ["Мяу. Иду к вам!", "=o.o="]

# a list of one's own: unicode, blanks within, drawn emoji; read anew when the file has changed
own = {"ʕ•ᴥ•ʔ": "уютно", "( ͡° ͜ʖ ͡°)": "хитро", "\U0001F42D": "мышь", "(ಠ_ಠ)": "", "#_#": "устал"}
assert "Иду" == guards.tidy("Иду \U0001F42D")
(home / S.NAME).write_text("# это пояснение\n\n" + "".join(f"{f}  {w}\n" for f, w in own.items()) + "слово  не смайл\n.  тоже\n")
assert S.faces(home) == own and "ʕ•ᴥ•ʔ уютно, " in S.note(home) and ":3" not in S.note(home)
for face in own: assert guards.tidy(f"Иду. {face}") == f"Иду. {face}" and S.drop(f"Иду. {face}") == "Иду.", face
assert S.parsed("ʕ•ᴥ•ʔ уютно и тепло\n:3\tрад") == {"ʕ•ᴥ•ʔ": "уютно и тепло", ":3": "рад"}

# the console
t = lambda rest: S.typed(home, rest)
assert "  1  ʕ•ᴥ•ʔ  уютно" in t("") and t("+ :3 рад") == "добавлен :3" and S.faces(home)[":3"] == "рад" and t("- ʕ•ᴥ•ʔ") == "убран ʕ•ᴥ•ʔ" and "ʕ•ᴥ•ʔ" not in S.faces(home)
assert t("- 1").startswith("убран ( ͡°") and t("- 99") == t("- :X") == S.SAYS["ru"]["none"] and t("+ привет") == t("+ .") == S.SAYS["ru"]["bad"] and t("-_- скучно") == "добавлен -_-" and S.faces(home)["-_-"] == "скучно"
assert t("заново") == S.SAYS["ru"]["usual"] and S.faces(home) == S.parsed(S.USUAL["ru"]) and "reset" in S.typed(home, "", "en")
fresh = pathlib.Path(tempfile.mkdtemp()); assert not (fresh / S.NAME).exists() and S.typed(fresh, "") and S.faces(fresh) == S.parsed(S.USUAL["ru"]) and (fresh / S.NAME).exists()
H = live.House.__new__(live.House); import types, io, contextlib
H.selves = {"ru": types.SimpleNamespace(home=fresh, me=types.SimpleNamespace(name="Мила"))}
with contextlib.redirect_stdout(io.StringIO()) as out: H.typed("/смайлы + ʕ•ᴥ•ʔ уютно")
assert out.getvalue() == "смайлы: добавлен ʕ•ᴥ•ʔ\n" and "ʕ•ᴥ•ʔ" in S.faces(fresh)

# the voice: whoever has written the words, no face is read aloud, and numbers are
import mouth, queue, smiley, threading
for t, r in {"Мяу. :3": "Мяу.", ":3": "", "Слышно? :3": "Слышно?", "Привет:3": "Привет", "Да! :З": "Да!", "=^.^=": "", "Счёт 2:3.": "Счёт 2:3.", "Встреча в 12:30": "Встреча в 12:30", "Ответ: 3": "Ответ: 3", "Их 3!": "Их 3!"}.items(): assert smiley.spoken(t) == r, (t, smiley.spoken(t))
M = mouth.Mouth.__new__(mouth.Mouth); M.dead, M.busy, M.lock, M.todo, M.talk = False, 0, threading.Lock(), queue.Queue(), 0
for t in ("Мяу, где тут уголок? :3", ":3", "..."): M.say(t)
assert M.todo.qsize() == M.busy == 1 and M.todo.get()[1] == "Мяу, где тут уголок?"
