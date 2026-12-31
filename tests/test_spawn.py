"""Checks of /враг in the console: enemies for a game with rules, in both games and both languages."""
import standin
import contextlib, io, pathlib, sys, tempfile, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import live, master, stories, tongue

for lang in ("ru", "en"):
    S, M = (stories, master) if lang == "ru" else (tongue.family("en").stories, tongue.family("en").master)
    for kind in ("dnd", "red"):
        R, home = M.GAMES[kind].R, pathlib.Path(tempfile.mkdtemp()); s = S.Stories(home); game = lambda: s.load()[0]["game"]
        assert ("ещё нет" if lang == "ru" else "no game") in s.spawn("x")
        g = R.begin(); g["heroes"]["host"] = R.hero("Валя", next(iter(R.CLASSES)), ""); s.change(1, title="Лес", on=False, last="2026-12-29 20:00", game=g, **{"with": {"host": {"name": "V", "as": ""}}})
        weak = sorted(R.MONSTERS.values(), key=lambda m: int(m["xp"])); low, top = R.name(weak[0]), R.name(weak[-1])
        assert low in s.spawn("") and top in s.spawn("") and not game().get("waiting")
        # into a game that rests: they wait, and even the strongest comes as it is
        assert ("отложена" if lang == "ru" else "rests") in s.spawn(f"{low} 2"); assert len(game()["waiting"]) == 2 and not game()["foes"] and len(game()["came"]) == 2
        s.spawn(top); assert len(game()["waiting"]) == 3 and game()["waiting"][2]["hp"] == game()["waiting"][2]["max"] and "weak" not in game()["waiting"][2]
        s.spawn(f"{low} | Кривозуб"); assert game()["waiting"][3]["name"] == "Кривозуб"
        s.spawn(f"{low} 9"); assert len(game()["waiting"]) == 6; assert ("шестеро" if lang == "ru" else "six") in s.spawn(low)
        assert s.load()[0]["last"] == "2026-12-29 20:00"
        # she tells of them once, with the next answer
        T = M.of(game())({**s.load()[0]}, "host", lambda k, system, text: "ничего" if lang == "ru" else "nothing", lambda k: "Валя"); T.g["tale"] = {"title": "t", "hook": "h", "scenes": ["1", "2", "3"], "end": "e", "prize": "p"}
        with contextlib.redirect_stdout(io.StringIO()): T.play("осматриваюсь" if lang == "ru" else "i look around", "...")
        mark = "Только что появились" if lang == "ru" else "Just now there appeared"; assert mark in T.card and "Кривозуб" in T.card and "came" not in T.g
        with contextlib.redirect_stdout(io.StringIO()): U = M.of(T.g)({**s.load()[0], "game": T.g}, "host", lambda *a: "ничего" if lang == "ru" else "nothing", lambda k: "Валя").play("жду", "...")
        assert mark not in U.card
        # away with those who wait; into a fight that is on they come at once, however strong the hero is
        s.spawn("убрать" if lang == "ru" else "remove"); assert not game().get("waiting") and not game()["foes"] and low in s.spawn("ъъъ") and not game().get("waiting")
        s.spawn(low); g = game(); g["foes"], g["round"], g["acted"] = g.pop("waiting"), 1, []; s.change(1, game=g)
        out = s.spawn(f"{top} 2"); assert len(game()["foes"]) == 3 and not game().get("waiting") and ("вступили" if lang == "ru" else "joined") in out, out

# typed in the console it is done between two answers, and never a message to her
H = live.House.__new__(live.House); got, asked = [], []; isk = lambda n, on: types.SimpleNamespace(stories=types.SimpleNamespace(now=lambda: {"game": {"x": 1}} if on else None, spawn=lambda t: asked.append((n, t)) or "да")); en, ru = isk("en", True), isk("ru", False)
H.selves, H.life, H.give = {"ru": ru, "en": en}, types.SimpleNamespace(isk=ru), got.append
with contextlib.redirect_stdout(io.StringIO()) as out:
    for t in ("/враг гоблин 2", "/ENEMY", "/враги"): H.typed(t)
    assert not asked and [e[2] for e in got] == ["paper"] * 3; [e[3]() for e in got]
assert asked == [("en", "гоблин 2"), ("en", ""), ("en", "")] and out.getvalue().count("игра: да") == 3  # the self whose game is on
print("all right")
