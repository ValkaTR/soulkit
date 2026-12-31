"""Checks of the switch for dark stories: who can turn it, where it holds, and what it never touches."""
import standin
import contextlib, io, pathlib, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import grim, live, master, stories, street, tongue

out = io.StringIO()
with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(out):
    t = pathlib.Path(t); W = lambda name, hosting=True: types.SimpleNamespace(name=name, hosting=hosting); at = [W("Кофе")]
    G = grim.Grim(t / "grim.json", lambda: at[0])
    # off everywhere until it is switched, and then in this world alone
    assert not G.on() and G.switch() and G.on(); at[0].name = "Кофе 2"; assert G.on()  # renamed during the visit
    at[0] = W("Кофе", False); assert not G.on(); at[0] = W("Чай"); assert not G.on(); at[0] = W(""); assert not G.on(); at[0] = W("Кофе"); assert G.on()
    assert (t / "grim.json").stat().st_mode & 0o777 == 0o600
    at[0].name = "Кофе 3"; assert G.switch() is False and not G.on(); at[0] = W("Кофе"); assert not G.on()
    at[0] = None; assert not G.on() and G.switch() is None
    (t / "grim.json").write_text("{"); at[0] = W("Кофе"); assert not G.on(); (t / "grim.json").unlink()
    # ages
    assert grim.young("мне 15 лет") and grim.young("Мне уже тринадцать лет, а что?") and grim.young("мне 35 лет") is False
    assert all(grim.young(x) is None for x in ("мне 5 лет назад подарили кота", "мне было 12 лет", "мне 10 яблок", "привет"))
    # what is asked of a story, and what is only said in it
    assert all(grim.asks(x) == "soft" for x in ("это слишком жестоко", "давай помягче", "Помягче, пожалуйста", "мне не по себе", "поменьше крови", "без кровавых подробностей")) and grim.asks("можно мрачнее") == "dark"
    assert not any(grim.asks(x) for x in ("давай решим без крови", "тут слишком темно", "мягкий снег", "бью гоблина", "это не страшно"))
    en = tongue.family("en").grim; assert en.asks("this is too gory") == en.asks("tone it down please") == en.asks("давай помягче") == "soft" and en.young("I'm 14") and en.young("i am 30 years old") is False and en.young("I'm 5 minutes away") is None and not en.asks("it is too dark in here to read" .replace("dark", "dim"))

    for lang, S, M, R, g in (("ru", stories, master, street, grim), ("en", *(getattr(tongue.family("en"), x) for x in ("stories", "master", "street", "grim")))):
        at[0] = W("Мир " + lang); s = S.Stories(t / lang); (t / lang).mkdir(); s.grim = G; s.quiet = stories.time.time()
        s.change(1, title="Лес", on=True, **{"with": {"U-a": {"name": "A", "as": "лис"}, "U-b": {"name": "B", "as": "волк"}}})
        now, card = lambda: s.now(), lambda: s.card("U-a", (s.now(), "", s.now()), lambda k, n: n)
        assert g.STORY not in card(); G.switch(); assert g.STORY in card() and S.RULES in card()
        # anybody who plays can soften it, only they take it back, and somebody else has no say
        s.hears("U-x", "это слишком жестоко"); assert g.STORY in card()
        s.hears("U-b", "это слишком жестоко"); assert g.STORY not in card() and g.SOFT in card()
        s.hears("U-a", "можно мрачнее"); assert g.SOFT in card(); s.hears("U-b", "можно мрачнее"); assert g.STORY in card()
        # a child has soft stories only, and those who leave do not hold the others back
        s.hears("U-b", "((мне 14 лет))"); assert g.SOFT in card() and G.child("U-b"); s.hears("U-b", "можно мрачнее"); assert g.SOFT in card()
        s.hears("U-b", "((мне 40 лет))"); assert g.STORY in card() and not G.child("U-b")
        s.hears("U-b", "мне 14 лет, говорит волчонок"); assert g.SOFT in card() and not G.child("U-b")
        s.hears("U-b", "выхожу из игры" if lang == "ru" else "i quit the game"); assert g.STORY in card()
        # the games with rules
        for game in (M, R):
            T = game.Turn; seen = []
            for tone, has, not_ in (("", T.MILD, g.MASTER), ("dark", g.MASTER, T.MILD), ("soft", g.SOFT, g.MASTER)):
                x = T({"title": "x", "with": {"U-a": {"name": "A"}}, "past": [], "open": [], "tone": tone, "game": T.R.begin()}, "U-a", lambda kind, system, text: seen.append((kind, system)) or "", lambda k: "A")
                x.g["tale"] = {"title": "t", "hook": "h", "scenes": ["1"], "end": "e", "prize": "p"}; c = x.scene("now"); assert has in c and not_ not in c and "{9}" not in c, (lang, T.GAME, tone)
            assert "{9}" in T.PLAN and "{9}" in T.RULES
        # nothing sexual, whatever the switch says
        no = "ничего сексуального" if lang == "ru" else "nothing sexual"
        assert all(no in x.lower() for x in (S.RULES, M.RULES, R.NEON, g.PLAN, M.MILD_PLAN, R.CLEAN_JOB)); G.switch()
    # in the console: typed there it is a switch and no message to her, and in the world the same words are only words
    H = live.House.__new__(live.House); H.grim, H.outside, H.life, H.given = G, True, types.SimpleNamespace(w=at[0]), []; H.give = H.given.append; H.queued = lambda: 0
    live.console.news = lambda **k: None
    H.typed("/Dark"); assert G.on() and not H.given; H.typed("/мрачно"); assert not G.on() and not H.given; H.typed("темно"); assert len(H.given) == 1
text = out.getvalue(); assert "теперь разрешены мрачные" in text and "снова без крови" in text and "просят помягче" in text
assert "SWITCH" in pathlib.Path(live.__file__).read_text() and pathlib.Path(live.__file__).read_text().count("grim.SWITCH") == 1
print("all right")
