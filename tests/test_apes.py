"""What characters keep in mind about people: apes.py. No model."""
import standin
import pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import apes
for l, love in (("ru", "любим"), ("en", "love")):
    big, small = apes.card("/nowhere", l), apes.card("/nowhere", l, True)
    assert love in big and love in small and len(small) < 700 < len(big) < 2300 and big.endswith("\n\n"), (len(small), len(big))
with tempfile.TemporaryDirectory() as d:
    f = pathlib.Path(d) / apes.FILE
    f.write_text("Свой текст\n"); assert apes.card(d) == "Свой текст\n\n"
    f.write_text("  \n"); assert apes.card(d) == ""
assert all(len(f) == 2 and all(f) for f in apes.FINDS) and not apes.Finds().hears("a", "привет, люди!")[0]
for l, a, b, c in (("ru", "люди тупые, ничего не изменится", "ответов нет. просто живу дальше", "ну и что ты предложишь?"), ("en", "people are stupid", "nothing ever changes", "what do you suggest?")):
    F = apes.Finds(); h = lambda t, n: F.hears("a", t, l, n)
    assert h(a, 1) == (True, apes.HEAR[l]) and apes.FINDS[0][l == "en"] in h(b, 2)[1] and h("..", 3) == (True, "") and apes.FINDS[1][l == "en"] in h(c, 4)[1] and not F.hears("b", "..", l, 5)[0]
    assert h("спать, пока" if l == "ru" else "good night", 6) == (True, "") and not h("..", 9999)[0]
for t in ("все люди любят сыр", "ненавижу понедельники", "в этом нет смысла, возьми другой болт", "I love people", "общество любителей сыра", "годами собираю марки"): assert not apes.WEARY.search(t), t
print("ok")
