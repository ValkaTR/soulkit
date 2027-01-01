"""The meme with the 64 squares: moodmap.py. No model."""
import standin
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import moodmap as M, tongue

assert len(M.CELLS) == 64 and all(c["kind"] in "!~+=" and all(c[k].strip() for k in ("en", "ru", "says_en", "says_ru", "means_ru", "means_en")) for c in M.CELLS)
assert len({c["en"] for c in M.CELLS}) == len({c["ru"] for c in M.CELLS}) == 64 and all(x in {c["en"].casefold() for c in M.CELLS} for x in M.COMMON | M.RARE) and not M.COMMON & M.RARE
def ask(*lines, print_=None, before=""):
    b = M.Board(); return [(on, [c["en"] for c in cells]) for i, l in enumerate(lines) for on, cells in [b.hears("a", l, print_ if not i else None, before if not i else "", 1000 + i)]]
for c in M.CELLS:  # once the talk is about it, each name is known, in both languages
    for n in (c["en"].title(), c["ru"]): assert c["en"] in ask("мем с лысыми головами", "я " + n)[1][1], n
assert ask("я сегодня паломник депрессии")[0] == (True, ["DEPRESSION PILGRIM"]) and ask("I am OBLIVION SEEKER and NIHILIST")[0][0] and ask("знаешь мем где Didn't consent to being born. Filing a complaint?")[0][0]
assert ask("это мем про лысых", "я пустота и ещё звонила мама")[1][1] == ["THE VOID", "CALLED MOM"] and ask("the wojak board")[0][0] and ask("смотри", print_=M.PRINT)[0][0]
assert ask("это я", before="Тут Oblivion Seeker, Burnout Warrior, Anxiety Monk.")[0][0]
for t in ("привет", "мою посуду", "doing the dishes", "звонила мама", "в игре есть пещера", "я пошёл на закат смотреть", "обратно к работе", "the hermit crab is cute", "какой у тебя любимый мем?", "it is what it is", "пришли картинку", "я циник", "what is the void in C?", "I went for a run", "в комнате пустота"):
    assert not ask(t)[0][0], t
assert not ask("смотри", print_="f" * 64)[0][0] and [x[0] for x in ask("мем с лысыми головами", *["ну"] * 9)] == [True] * 9 + [False]
b = M.Board(); b.hears("a", "мем с лысыми головами", now=1); assert not b.hears("b", "я пустота", now=2)[0] and not b.hears("a", "я пустота", now=9999)[0]
for l in ("ru", "en"):
    cells = M.named("THE VOID, CALLED MOM", True)
    small, big, shown = M.card(True, cells, l, True), M.card(True, cells, l), M.card(True, [], l, shown=True)
    assert not M.card(False, cells, l) and cells[0]["says_" + l] in small and cells[1]["means_" + l] in small and len(small) < 2200 and len(big) < 3600 and all(c["means_" + l] in shown for c in M.CELLS) and len(shown) < 9000, (len(small), len(big), len(shown))
    assert len(M.card(True, [], l, True)) < 2900 and M.SAYS[l].keys() == M.SAYS["ru"].keys()
print("ok")
