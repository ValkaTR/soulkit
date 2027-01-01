"""rights.py: who besides the host may restart, update and shut down what; given and taken in words, in the Contacts tab and in the console."""
import standin
import contextlib, io, json, os, pathlib, sys, tempfile, threading, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bedside, character, contact, keeper, live, papers, people, rights
with contextlib.redirect_stdout(io.StringIO()):
    end, os._exit = os._exit, lambda code: None  # that test ends the program
    from test_friends import Lives, told
    os._exit = end
    from test_updates import R as renew, V, now_, waits
RU, EN = contact.SAYS["ru"], contact.SAYS["en"]; MILA, KOT = "U-Mila", "U-Kot"
quiet = lambda: contextlib.redirect_stdout(io.StringIO())

# --- what the words mean
def a(t): r = rights.asked(t, ("Душа", "Soul")); return r and (r[0], r[1], r[2])
for t, r in {"разреши миле обновлять тебя и перезапускать компьютер": ("give", ["миле"], {"engine new", "reboot"}), "разреши Миле обновлять": ("give", ["Миле"], {"engine new"}), "Душа, разреши, пожалуйста, Миле перезапускать и выключать компьютер": ("give", ["Миле"], {"reboot", "poweroff"}),
             "разреши Миле и Коту усыплять тебя": ("give", ["Миле", "Коту"], {"sleep"}), "разреши Коту всё": ("give", ["Коту"], set(rights.ALL)), "разреши Коту всё, кроме выключать компьютер": ("give", ["Коту"], set(rights.ALL) - {"poweroff"}), "Миле можно перезапускать Resonite": ("give", ["Миле"], {"restart"}),
             "дай Миле право менять настройки обновлений": ("give", ["Миле"], {"settings"}), "больше не разрешай Миле обновлять Resonite и движок": ("take", ["Миле"], {"engine new", "update"}), "запрети Миле": ("take", ["Миле"], set(rights.ALL)), "Миле больше нельзя тебя усыплять": ("take", ["Миле"], {"sleep"}),
             "Allow Mila to update you and restart the computer": ("give", ["Mila"], {"engine new", "reboot"}), "let Mila shut your computer down": ("give", ["Mila"], {"poweroff"}), "Don't let Mila shut down the computer": ("take", ["Mila"], {"poweroff"}), "Mila may no longer turn your computer off": ("take", ["Mila"], {"poweroff"}),
             "что можно Миле?": ("show", ["Миле"], set()), "кому что можно?": ("show", [], set()), "можно ли Миле тебя обновлять?": ("show", ["Миле"], set()), "what may Mila do?": ("show", ["Mila"], set()), "show permissions": ("show", [], set())}.items(): assert a(t) == r, (t, a(t))
for t in ("разреши мне обнять тебя", "разреши Миле погладить тебя", "дай Миле сыр", "компьютер нельзя перезагружать", "тебе нельзя перезапускать компьютер", "можно тебя обновить?", "let's update you", "let me restart you", "what can you do?", "разреши Миле не обновлять тебя", "Миле можно верить", "обновись", "Mila says you may restart", "что можно?", ""): assert a(t) is None, (t, a(t))

# --- the file, the people, the answers
home = pathlib.Path(tempfile.mkdtemp()); (home / "profiles").mkdir()
for uid, name, call in ((MILA, "Mila_77", ["Мила"]), (KOT, "Kot", []), ("U-Kota", "Kota", [])): (home / "profiles" / f"{uid}.json").write_text(json.dumps({"name": name, "call": call}))
def say(t, lang="ru", own=True):
    with quiet(): return rights.do(home, rights.asked(t), rights.known(home), lang, own)
assert say("кому что можно?") == rights.SAYS["ru"]["none"] and say("разреши Миле обновлять тебя") == "Хорошо. Mila_77 теперь может: обновлять мой движок." and rights.of(home, MILA) == {"engine new"} and (home / rights.FILE).stat().st_mode & 0o777 == 0o600
for order, ok in {"engine new": 1, "which": 1, "engine": 0, "reboot": 0, "both": 0, "update": 0, "auto engine on": 0, "branch stable": 0, None: 0}.items(): assert rights.may(home, MILA, order) == bool(ok), order
assert "Всего можно: обновлять мой движок, перезагружать компьютер." in say("разреши Миле перезагружать компьютер") and not rights.may(home, KOT, "reboot") and not rights.may(home, "host", "reboot") and not rights.may(home, None, "reboot")
assert "Осталось: обновлять мой движок" in say("запрети Миле перезагружать компьютер") and say("что можно Миле?") == "Mila_77 может: обновлять мой движок." and "Kot:" in say("что можно Kot?")
assert "Kot " in say("разреши Kot усыплять тебя") and rights.of(home, KOT) == {"sleep"} and not rights.of(home, "U-Kota"), "the whole name comes first"
before = rights.load(home); assert {"Kot или Kota" in (x := say("разреши Коту перезагружать компьютер")), "Kota или Kot" in x} == {True, False} and "Не знаю" in say("разреши Васе и Миле перезагружать компьютер") and "только завтра" in say("разреши Миле перезагружать компьютер только завтра") and rights.load(home) == before, "in doubt nothing changes"
assert say("что можно построить?") is None and "нет своего компьютера" in say("разреши Миле перезагружать компьютер", own=False) and rights.load(home) == before
assert "Nothing else is allowed" in say("forbid Mila to update you", "en") and MILA not in rights.load(home); (home / rights.FILE).write_text("{oops"); assert rights.load(home) == {} and not rights.may(home, KOT, "sleep"); (home / rights.FILE).unlink()

# --- in the world: only what was allowed, and a «да» only from whoever was asked
L = object.__new__(live.Life); said, did = [], []
L.isk = types.SimpleNamespace(cfg={"resonite": {"command": "x", "update": "y"}}, stories=types.SimpleNamespace(inside=lambda *a: False), people=types.SimpleNamespace(key=lambda who: "host" if who.host else who.uid)); L.flesh = types.SimpleNamespace(home=home); L.lang, L.mouth, L.asleep = "ru", None, False
L.tell = lambda t, polite=False: said.append(t); L.others_known = lambda: [("U-New", "Vanya")]; L.renewal = lambda who: did.append("renewal"); L.relabel = lambda: None; L.events = types.SimpleNamespace(put=lambda e: did.append(e)); L.respawn = lambda: did.append("respawn")
host, mila, kot = live.Who("H", "U-H", True), live.Who("Mila_77", MILA), live.Who("Kot", KOT); order = home / "keeper_order"
def w(who, t):
    said.clear(); did.clear(); order.unlink(missing_ok=True)
    with quiet(): return L.wants(who, t), " ".join(said)
def none(who, t): ok, s = w(who, t); return not order.exists() and not did
assert not w(mila, "разреши Миле перезагружать компьютер")[0] and not rights.load(home), "nobody helps himself"
assert "только мой хост" in w(mila, "перезагрузи компьютер")[1]; assert w(host, "разреши Миле обновлять тебя и перезагружать компьютер")[0] and "Vanya" in w(host, "разреши Ване усыплять тебя")[1]
assert "весь компьютер" in w(mila, "перезагрузи компьютер")[1] and none(kot, "да") and none(host, "да"), "somebody else's yes is none"; w(mila, "да"); assert order.read_text() == "reboot"
assert "Тебе можно: обновлять мой движок, перезагружать компьютер" in w(mila, "выключи компьютер")[1] and none(mila, "да") and none(mila, "усни") and "только мой хост" in w(kot, "усни")[1]
now_.update(newer=V["newer"]); keeper.write(home / "keeper.json", '{"new": 5}'); ok, t = w(mila, "обновись"); assert ok and "движка" in t and "Resonite" not in t, t; w(mila, "да"); assert did == ["renewal"]
assert "Тебе можно" in w(mila, "обнови Resonite")[1] or not w(mila, "обнови Resonite")[0]; assert none(mila, "включи автообновление движка")
w(host, "запрети Миле обновлять движок"); w(mila, "перезагрузи компьютер"); w(host, "запрети Миле всё"); assert none(mila, "да"), "taken away before the yes"
w(host, "разреши Kot усыплять тебя"); w(kot, "усни"); assert did[0][1:] == (kot, "good night", True); w(host, "разреши Kot респавнить тебя"); w(kot, "респавнись"); assert did == ["respawn"]
L.isk.stories.inside = lambda *a: True; assert not w(host, "разреши Миле усыплять тебя")[0]; L.isk.stories.inside = lambda *a: False

# --- the board: each button by itself, also while he sleeps
L.metrics = L.pressing = None; went = []; L.press = lambda who, k: went.append(k); L.w = types.SimpleNamespace()
L.gauge(kot, live.SLEEP); L.pressing = None; did.clear(); L.gauge(kot, live.REBOOT)
assert went == [live.SLEEP] and did and did[0][2] == "paper"
k = Lives(home); G = bedside.Guarded(None, {"resonite": {"service": "x"}}, "U-H"); G.trusted = lambda id, what: rights.may(home, rights.key(id), what); G.ids = {"chooser": "c"}
pressing = ["U-H"]; G.call = lambda t, **a: {"members": {"Reference": {"id": "r", "target": {"$ref": "user"}}}} if t == "get_component" else {"value": pressing[0]}
assert G.host("reboot") and G.host("wake"); pressing[0] = KOT; assert G.host("wake") and not G.host("reboot") and not G.host("engine"); pressing[0] = MILA; assert not G.host("wake"); pressing[0] = None; assert not G.host("wake")
B = object.__new__(bedside.Bed); B.host, B.field, B.world, B.trusted = "U-H", "f", "w", G.trusted; B.asked = lambda *a, **k: {"value": pressing[0]}
for uid, ok in ((None, 0), (MILA, 0), (KOT, 1), ("U-H", 1)): pressing[0] = uid; assert B.touched() == bool(ok), uid

# --- in the Contacts tab
(home / rights.FILE).unlink(); k = Lives(home)
with quiet():
    assert "Mila_77 теперь может" in k.write("разреши Миле перезагружать компьютер")[0]; assert k.friend("выключи компьютер") == [] and k.mail(), "what is not allowed is a letter for his mind"
    assert k.friend("перезагрузи компьютер") == [RU["sure"]] and not k.sent and not k.did and not k.mail(); assert k.write("да") == [] or not k.wants_reboot; assert not k.wants_reboot; k.mail()
    assert k.friend("да") == [RU["reboot"]] and k.wants_reboot; k.wants_reboot = None; assert k.friend("да") == [] and k.mail(), "a yes counts once"
    k.friend("reboot the computer"); assert k.friend("no") == [EN["no"]] and not k.wants_reboot
    k.friend("перезагрузи компьютер"); k.write("запрети Миле перезагружать компьютер"); k.friend("да"); assert not k.wants_reboot; k.mail()
    k.asleep = True; assert k.friend("проснись") == [RU["night"]]; k.write("разреши Миле будить тебя"); k.mail(); assert k.friend("проснись") == [RU["wake"]] and not k.mail(); k.asleep = False
    assert k.friend("разреши Миле всё") == [] and k.mail() and rights.of(home, MILA) == {"sleep"}; assert "Mila_77 может: усыплять" in k.write("кому что можно?")[0]

# --- in the console: F4, «Права», without any file to mend
me = character.me.home; D = papers.Desk([home], lambda job: job(), None, None); D.body = home; row = lambda t: next(i for i, r in enumerate(D.rows) if r.text.startswith(t) or r.label.startswith(t))
D.at = next(i for i, r in enumerate(D.rows) if "Права" in (r.text, r.label)); D.feed(b"\r"); assert D.rows[0].text == "Mila_77" and "усыплять" in D.rows[0].note and {r.text for r in D.rows} == {"Mila_77", "Kot", "Kota"}, [(r.text, r.note) for r in D.rows]
D.feed(b"\r"); assert [r.value for r in D.rows].count(True) == 1; n = next(i for i, r in enumerate(D.rows) if r.path[1] == "engine"); D.at = n; D.feed(b"\r"); assert rights.of(home, MILA) == {"sleep", "engine"} and D.rows[n].value is True and "можно" in D.said
D.feed(b"\r"); D.at = next(i for i, r in enumerate(D.rows) if r.path[1] == "sleep"); D.feed(b"\r"); assert rights.load(home) == {}; D.feed(b"\x1b[3~"); D.feed(b"\x1b", True); D.feed(b"\x1b", True); assert not D.trail
print("RIGHTS OK", flush=True)
os._exit(0)

# her eyes and ears, as people say it
P_ = {"U-1": ("MrKot", {"MrKot", "Мистер Котта"}), "U-2": ("Mila", {"Mila", "Мила"})}
for text, who in (("Я разрешаю мистер Котта включать автослух.", "U-1"), ("разреши Мистеру Котте включать авто слух и автоглаза", "U-1"), ("разреши Котте автослух", "U-1"), ("allow Mila to switch on your auto ears", "U-2")):
    a = rights.asked(text); assert a and a[0] == "give" and a[2] == {"senses"} and not a[3] and [k for k, _ in rights.find(a[1][0], P_)] == [who], (text, a)
for text in ("Я просто пошутила: разреши, мистер Котта включать тебе автослух.", "Прошу тебя разреши Котте включать автозвук", "Слушай, я хочу. Разреши Мистеру Котте включать тебе авто слух!"):
    a = rights.asked(text); assert a and a[0] == "give" and a[2] == {"senses"} and not a[3] and [k for k, _ in rights.find(a[1][0], P_)] == ["U-1"], (text, a)
garbled = "Ты не разрешила мистер Котта включать тебе автозвук включи разрешита включать тебе автозвук. Ой, автослух."
assert not rights.asked(garbled) and "автослух" in rights.missed(garbled) and "ничего не изменила" in rights.missed(garbled) and not rights.missed("Мама не разрешает мне мороженое") and not rights.missed("включи музыку")
assert not rights.asked("Мне мама говорит, не разрешай себе лишнего") and rights.asked("Сегодня так: запрети Миле автослух")[0] == "take"
