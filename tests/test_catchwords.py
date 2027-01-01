"""Checks the catchwords of a character: the list in its file, the console, the note for the mind, and that the guard against repetition lets them pass."""
import standin
import contextlib, io, pathlib, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import catchwords as C, guards, live

home = pathlib.Path(tempfile.mkdtemp()); t = lambda rest, lang="ru": C.typed(home, rest, lang)
assert C.load(home) == {} and C.note(home) == "" and "пока ни одного" in t("") and (home / C.NAME).exists() and C.load(home) == {}, "the examples are only examples"
assert t("+ Сыр мне в уши!  сильное удивление") == "добавлено «Сыр мне в уши!»" and t("Итак.  часто, в начале") and C.load(home) == {"Сыр мне в уши!": "сильное удивление", "Итак.": "часто, в начале"}
assert "- «Сыр мне в уши!»: сильное удивление\n" in C.note(home) and "обходишься" in C.note(home) and "word for word" in C.note(home, "en") and "  1  Сыр мне в уши!" in t("")
assert t("+ 123") == t("+ " + "ы" * 90) == C.SAYS["ru"]["bad"] and t("- 9") == C.SAYS["ru"]["none"] and C.parsed("# нет\nБежим! — когда страшно\nОй\tбольно\nПросто фраза") == {"Бежим!": "когда страшно", "Ой": "больно", "Просто фраза": ""}
before = ["Итак. Иду.", "Итак. Курю.", "Итак. Стою."]; assert guards.unstuck("Итак. Сижу.", before, "") == "Сижу." and guards.unstuck("Итак. Сижу.", before, "", C.theirs(home)) == "Итак. Сижу."
assert t("- итак") == "убрано «Итак.»" and t("- 1") == "убрано «Сыр мне в уши!»" and not C.load(home) and C.SAYS["ru"].keys() == C.SAYS["en"].keys()
H = live.House.__new__(live.House); H.selves = {"ru": types.SimpleNamespace(home=home, me=types.SimpleNamespace(name="Мила"))}
with contextlib.redirect_stdout(io.StringIO()) as out: H.typed("/словечки + Пик!  радость")
assert out.getvalue() == "словечки: добавлено «Пик!»\n" and C.load(home) == {"Пик!": "радость"}
print("catchwords: ok")
