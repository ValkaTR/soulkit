"""Checks the faces of signs: they survive the tidying of a small mind, are never spoken, and a time of day is no face."""
import standin
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import guards, mouth, smiley as S

for face in S.FACES:
    assert guards.tidy(f"Иду. {face}") == f"Иду. {face}" and S.drop(f"Иду. {face}") == "Иду." and S.drop(face) == "", face
assert guards.tidy("**Иду** \U0001F600 :3") == "Иду :3" and S.plain("Иду \U0001F600") == "Иду "
for text in ("Сейчас 12:30.", "Счёт 2:3.", "a:D1", "Без лиц."):
    assert S.drop(text) == text, text
assert mouth.sentences("Мяу. Иду к вам! =o.o=", final=True)[0] == ["Мяу. Иду к вам!", "=o.o="]
