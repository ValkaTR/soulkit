"""Checks without a model and without Resonite how characters tell the news of an update together: one, two or a hundred of them, every way ends, nobody talks into another's words, and the whole list is heard once."""
import standin
import collections, json, pathlib, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import duet, herald, live, tongue

clock = [1e9]; herald.time = types.SimpleNamespace(time=lambda: clock[0])
K = duet.Peer("c", {"name": "Камень", "full": "KamenAI", "names": ["Камень", "Камня", "Камнем"]}); me = ("Душа", "Душу", "Душой", "Soul"), "SoulAI"
for t, r in {"новости по очереди": ("roles", "", False), "новости с мнениями": ("opinion", "", False), "новости коротко": ("short", "", False), "новости рассказывает Камень": ("crier", "KamenAI", False), "Душа, новости рассказываешь ты": ("crier", "SoulAI", False), "назначь глашатаем Камня": ("crier", "KamenAI", False),
             "новости как попало": ("random", "", False), "покажи новости по очереди": ("roles", "", True), "один рассказывает новости, другой поддакивает": ("echo", "", False), "the news in turns": ("roles", "", False), "Kamen": None, "какие новости?": None, "расскажи новости": None, "Камень, расскажи новости": None, "что нового?": None, "новости в мире коротко": None, "не рассказывай новости по очереди": None, "привет": None}.items():
    assert herald.asked(t, me, [K]) == r, (t, herald.asked(t, me, [K]))
assert [herald.typed(t, me, [K]) for t in ("роли", "Камень", "проба мнения", "ы")] == [("roles", "", False), ("crier", "KamenAI", False), ("opinion", "", True), None]
assert {herald.pick(n) for n in range(40)} == set(herald.MODES) and herald.pick(57) == herald.pick("57")
assert herald.SAYS["ru"].keys() == herald.SAYS["en"].keys() and all(set(x["set"]) == {*herald.MODES, herald.RANDOM} for x in herald.SAYS.values())
NEWS = ["Первое.", "Второе.", "Третье.", "Четвёртое."]

def play(n, mode, wakes=lambda i: 0, crier="", goes=None, news=NEWS, ticks=600):
    """A world with n characters, a second at a time; a speech lasts four. Returns [(who, words)]."""
    cards, heard, until, those = {}, [], collections.Counter(), []
    def mouse(i):
        name = f"M{i:03}"; card = {"name": name, "full": name}
        def say(began, words, shown=""):
            assert not [x for x in until if until[x] > clock[0] and x != name], ("two at once", mode, n, name, words, heard[-3:])
            until[name] = clock[0] + 4; heard.append((name, words or shown)); began()
        def opine(began, around, prompt, usual, chirp, done):
            assert "{" not in prompt and "е." in prompt and "{" not in usual; x = around.replace("{}", f"мнение {name}" if "ТЫ об этом думаешь, честно" in prompt else usual); done(x); say(began, x)
        H = herald.Herald(name, tempfile.gettempdir() + "/nobody", "ru", lambda **m: cards.__setitem__(name, duet.Peer(name, {**card, **m})), lambda: [p for k, p in cards.items() if k != name], lambda: until[name] > clock[0], say, say, opine)
        H.news = lambda: None; return name, H
    start = clock[0]; those = [mouse(i) for i in range(n)]
    for t in range(ticks):
        clock[0] += 1
        for i, (name, H) in enumerate(those):
            if goes == i and t == 30: cards.pop(name, None); H.gone = True
            if getattr(H, "gone", False): continue
            if t == wakes(i): H.begin("7", news, mode, crier)
            H.step()
        if t > max(wakes(i) for i in range(n)) and not any(H.run for _, H in those if not getattr(H, "gone", False)): return heard
    raise AssertionError(("never ends", mode, n, heard))

for mode in herald.MODES:
    for n in (1, 2, 3, 5, 10):
        h = play(n, mode); text = " ".join(w for _, w in h); assert text.count("Первое") == 1 and text.count("Третье") == 1, (mode, n, h)
        assert len(h) <= herald.MOST + herald.CHORUS and (mode != "crier" or len(h) == 1) and (n == 1 or mode == "crier" or len(h) > 1), (mode, n, h)
    h = play(100, mode, ticks=400); assert len(h) <= 6 and " ".join(w for _, w in h).count("Первое") == 1, (mode, h)
h = play(2, "roles"); assert [a for a, _ in h] == ["M000", "M001", "M000"] and "по очереди" in h[0][1]
h = play(100, "echo"); assert len(h) == 4 and "уже 100" in h[-1][1], h
h = play(3, "opinion"); assert [a for a, _ in h] == ["M000", "M001", "M002"] and all("мнение" in w for _, w in h[1:])
# the other wakes minutes later, or never comes, or leaves in the middle
for mode in herald.MODES:
    h = play(2, mode, lambda i: i * 200); assert h[0][0] == "M000" and "Первое" in h[0][1] and len(h) == (1 if mode == "crier" else 2), (mode, h)
assert "Первое" in play(2, "crier", crier="M001")[0][1] and [a for a, _ in play(2, "crier", crier="M001")] == ["M001"]
assert [a for a, _ in play(2, "crier", crier="Nobody")] == ["M000"], "the crier is not there: the news are told all the same"
h = play(2, "roles", goes=1, ticks=900); assert " ".join(w for _, w in h).count("Третье") == 1
assert [a for a, _ in play(2, "roles", news=NEWS[:1])] == ["M000", "M001"]

# the choice goes over to the other characters of the same host, and to nobody else's; a rehearsal calls them in
home = pathlib.Path(tempfile.mkdtemp()); worn = []
H = herald.Herald("A", home, "ru", lambda **m: worn.append(m), lambda: [P], lambda: False, None, None); H.host = "U-1"
card = {"name": "B", "host": "U-2", "herald": {"mode": "roles", "at": clock[0]}, "news": {"key": "trial x", "mode": "echo", "state": "ready"}}
P = duet.Peer("b", card); H.join(lambda: NEWS); assert herald.load(home)["mode"] == "random" and not H.run
P = duet.Peer("b", {**card, "host": "U-1"}); H.join(lambda: NEWS); assert herald.load(home)["mode"] == "roles" and H.run["mode"] == "echo" and H.run["key"] == "trial x" and any("herald" in m for m in worn)
H.run = None; H.join(lambda: NEWS); assert not H.run, "once"
for bad in (None, [], {"mode": "x", "at": "y"}, {"mode": "echo", "at": 9e99}): assert herald.pref(bad)["at"] == 0
# in her life
L = live.Life.__new__(live.Life); L.hearth = lambda: home; assert "коротко" in L.heralds("новости коротко") and herald.load(home)["mode"] == "short" and L.heralds("привет") is None and "первый" not in L.heralds("новости рассказываешь ты")
# chirped or spoken, and the thought goes onto the card either way
got = []; L.w, L.events, L.mouth, L.quiet_at = None, types.SimpleNamespace(put=lambda e: e[3]()), None, 0
L.isk = types.SimpleNamespace(off=lambda: False, opinion=lambda p: "Обновление так себе! :3", has=lambda n: True); L.tell = lambda t, **k: got.append(("says", t)); L.bubble = lambda t, **k: got.append(("shows", t)); L.chirped = lambda t: got.append(("chirps", t)) or {"seconds": 3}
L.gallery = types.SimpleNamespace(sing=lambda made, brief: got.append(("sings", brief)))
L.opines(lambda: got.append("began"), "{} И все кивают.", "x", "Плюс один!", False, lambda t: got.append(t)); assert got == ["Обновление так себе! :3 И все кивают.", ("says", "Обновление так себе! :3 И все кивают."), "began"]
got.clear(); L.opines(lambda: got.append("began"), "{}", "x", "", True, lambda t: None); assert got == [("chirps", "Обновление так себе!"), ("shows", "Обновление так себе! :3"), ("sings", True), "began"] and L.quiet_at > live.time.time() + 4
L.gallery = None; got.clear(); L.opines(lambda: None, "{}", "x", "", True, lambda t: None); assert got[0][0] == "says"
print("herald: ok")
