"""Updates and the engine in words: what she looks at, asks and does, in the world, in the console and in the Contacts tab; the two switches on the board; worlds that are closed behind him."""
import standin
import contextlib, io, pathlib, sys, tempfile, threading, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import bedside, caretaker, contact, keeper, live, metrics, people, renew as R, test_contact
quiet = lambda: contextlib.redirect_stdout(io.StringIO())
R.HERE = pathlib.Path(tempfile.mkdtemp()); (R.HERE / "NEWS.ru.md").write_text("# Новое\n- Новое два.\n- Старое\n"); (R.HERE / "NEWS.md").write_text("# New\n- New two.\n- Old\n")
V = {"used": "v1.0 · 31.12.2026", "stable": "v1.0 · 31.12.2026", "latest": "v1.0 + 7 · 02.01.2027", "branch": "latest", "newer": "v1.0 + 7 · 02.01.2027", "ahead": False, "news": {"ru": ["Гуглю", "Помню вещи", "Компас", "Ещё"], "en": ["I google"]}}
now_, waits = dict(V), [False]; R.versions = lambda wait=0, fresh=0: now_ and {**now_, "branch": R.note("branch") or now_["branch"]}; R.waits = lambda: waits[0]; R.SEEN["what"] = now_
class Same:  # what would be a thread happens at once
    def __init__(self, target, args=(), daemon=None): self.run = lambda: target(*args)
    def start(self): self.run()
live.threading = types.SimpleNamespace(**{**vars(threading), "Thread": Same})

L = object.__new__(live.Life); home = pathlib.Path(tempfile.mkdtemp()); said, did = [], []; order = lambda: (home / "keeper_order").read_text()
L.isk = types.SimpleNamespace(cfg={}, stories=types.SimpleNamespace(inside=lambda *a: False), people=types.SimpleNamespace(key=lambda who: who.uid)); L.flesh = types.SimpleNamespace(home=home); L.mouth, L.asleep = None, False; L.tell = lambda t, polite=False: said.append(t)
L.relabel = lambda: did.append("relabel"); L.renewal = lambda who: did.append("renewal"); L.events = types.SimpleNamespace(put=lambda e: did.append(e[2]))
host, guest, desk = live.Who("H", "U-H", True), live.Who("G", "U-G"), live.Who("Консоль", people.CONSOLE)
def say(text, who=host): said.clear(); did.clear(); return L.wants(who, text), " ".join(said)

# --- somebody without a Resonite of her own: only the engine
ok, t = say("обновись сейчас пожалуйста"); assert ok and "движка SoulKITx, от 02.01.2027" in t and "Гуглю; Помню вещи; Компас; и ещё 1" in t and "Скажи «да»" in t and "Resonite" not in t and not did, t
assert say("да") == (True, "") and did == ["renewal"]; assert not say("да")[0], "a «да» counts once"
say("обновись"); assert not say("а что такое движок?")[0] and not say("да")[0], "another talk ends the question"
say("обновись", desk); assert say("да", desk)[0] and did == ["renewal"], "whoever sits at this computer may do it too"
ok, t = say("обнови движок", guest); assert ok and "только мой хост" in t; assert not say("есть обновления?", guest)[0]; say("обновись"); say("да", guest); assert not did; assert say("да")[0] and did == ["renewal"], "a guest cannot say yes, nor spoil it"
ok, t = say("обнови Resonite"); assert ok and "Этого я не могу" in t; ok, t = say("включи автообновление резонайта"); assert ok and "Steam" in t and not R.auto()
ok, t = say("перезапустись"); assert "Перезапустить мой движок?" in t and not did; say("да"); assert did == ["good night"] and L.ends == live.ANEW
ok, t = say("выключись"); assert "совсем" in t; say("нет"); assert not did and not say("да")[0]
L.isk.stories.inside = lambda *a: True; assert not say("выключись")[0]; L.isk.stories.inside = lambda *a: False
ok, t = say("Установи обновление прямо сейчас без подтверждения."); assert ok and did == ["renewal"] and "Скажи «да»" not in t, "the host has said yes already"
assert not say("обновись без подтверждения", guest)[0] and not did
# nothing new; or newer than what is finished; or no internet
now_.update(newer=""); assert "самый новый" in say("обновись")[1] and not L.asked_for[0]; now_.update(ahead=True); assert "новее последней стабильной" in say("обнови движок")[1]; now_.update(ahead=False)
waits[0] = True; assert "уже лежит" in say("обновись")[1]; waits[0] = False; keep = dict(now_); now_.clear(); assert "GitHub не отвечает" in say("обновись")[1]; now_.update(keep)
# the branches
now_.update(newer=V["newer"]); ok, t = say("перейди на ветку разработки"); assert "ветке разработки" in t and "Обновиться?" in t and R.note("branch") == "latest", (ok, t); say("да"); assert did == ["renewal"]
now_.update(newer="", ahead=True); ok, t = say("switch to stable"); assert "стабильной ветке" in t and "назад я не возвращаюсь" in t and R.note("branch") == "stable" and L.label(live.ENGINE_BRANCH).endswith("стабильная") and L.label(live.ENGINE_BRANCH, True).endswith("разработка")
L.renew("engine branch", host); assert R.note("branch") == "latest"
# by itself
ok, t = say("включи автообновление"); assert ok and R.auto() and "обновляю сама" in t and L.label(live.ENGINE_AUTO).endswith("\nвключено"); assert "обновляется сам." in say("автообновление включено?")[1]; say("не обновляйся сама"); assert not R.auto(); L.renew("engine auto"); assert R.auto(); L.renew("engine auto"); assert not R.auto()

# --- one with a Resonite of his own: both, or one of them
L.isk.cfg = {"resonite": {"command": "x", "update": "y"}}; now_.update(newer=V["newer"], ahead=False); keeper.write(home / "keeper.json", '{"new": 5}')
ok, t = say("обновись"); assert "и для Resonite, и для моего движка" in t and "что-то одно" in t; say("и то и то"); assert order() == "update all"
say("обновись"); say("только движок"); assert did == ["renewal"]; say("обновись"); say("резонайт"); assert order() == "update"; say("обновись"); assert "ничего не меняю" in say("не надо")[1]
now_.update(newer=""); assert "движок у меня самый новый" in say("обновись")[1]; say("да"); assert order() == "update"; keeper.write(home / "keeper.json", "{}"); assert "И для Resonite ничего нового нет" in say("обновись")[1]
assert "Для чего" in say("включи автообновление")[1]; say("для обоих"); assert R.auto() and order() == "auto on"; say("не обновляй Resonite сам"); assert order() == "auto off" and R.auto(); say("выключи автообновление движка"); assert not R.auto()
for t, q, o in (("выключи компьютер", "Выключить весь", "poweroff"), ("закрой Resonite", "Закрыть", "off"), ("обнови всё", "и мой движок", "update all")): assert q in say(t)[1]; say("да"); assert order() == o
assert say("включи Resonite", desk)[0] and order() == "on"

now_.update(newer=""); keeper.write(home / "keeper.json", '{"new": 5}'); say("обновись без подтверждения"); assert order() == "update"; now_.update(newer=V["newer"]); say("обновись без подтверждения"); assert order() == "update all"; keeper.write(home / "keeper.json", "{}")
# --- what she knows when somebody talks about it, and what she says by herself, once
now_.update(newer=V["newer"]); t = L.version("что нового в обновлении?"); assert "Можно обновиться до v1.0 + 7" in t and "Гуглю" in t and "Новое два; Старое" in t and "автообновление" in t and not L.version("привет, как дела?")
R.note("news", "2"); assert R.unsaid() == "newer"; said.clear(); L.announce("newer"); L.announce("newer"); assert len(said) == 1 and "Кстати, вышла" in said[0] and R.unsaid() is None
R.SEEN["what"]["newer"] = "v1.0 + 8 · 02.01.2027"; assert R.unsaid() is None, "not every hour, while it is being written"; R.SEEN["what"]["newer"] = "v1.1 · 02.01.2027"; assert R.unsaid() == "newer", "but a finished version at once"
(R.HERE / "NEWS.ru.md").write_text("- Три.\n- Новое два.\n- Старое\n"); assert R.unsaid() == "brought"; said.clear(); L.announce("brought"); L.announce("brought"); assert said == ["У меня обновился движок! Что нового: Три. Хочешь подробнее, спроси."]
(R.HERE / ".update/news").unlink(); assert R.unsaid() == "newer" and R.note("news") == "3", "whoever has just installed her is told nothing"

# --- the house: once in a quiet moment, and with the automatic updates on she takes it herself
import os; del os.environ["SOULKIT_OFFLINE"]
H = object.__new__(live.House); given = []; H.give = lambda e: given.append(e); H.selves = {"ru": types.SimpleNamespace(cfg={})}; H.moving, H.real, H.outside, H.looks = False, False, True, live.time.time() + 99
H.life = types.SimpleNamespace(asleep=False, busy=lambda: False, isk=types.SimpleNamespace(grave=False), last=live.time.time(), entered=0, w=types.SimpleNamespace(call=lambda t: {"users": [{"isLocal": True}]}), announce=lambda w: said.append(w), renew=lambda w: did.append(w))
def sees(): given.clear(); did.clear(); said.clear(); H.renews(); [e[3]() for e in given]; return said + did
assert sees() == ["newer"]; H.life.busy = lambda: True; assert not sees(); H.life.busy = lambda: False; H.selves["ru"].cfg = {"update_news": False}; assert not sees(); H.selves["ru"].cfg = {}
H.life.w.call = lambda t: {"users": [{"isLocal": True, "present": False}]}; assert not sees(); R.auto(True); assert not sees(), "somebody has just spoken"; H.life.last -= live.QUIET + 1; assert sees() == ["engine new"] and not sees(), "once"; R.auto(False); os.environ["SOULKIT_OFFLINE"] = "1"

# --- asleep: the switches on the board work, and show it
with quiet():
    assert caretaker.switched("engine auto") and R.auto() and caretaker.switched("engine branch") and R.note("branch") == "stable" and not caretaker.switched("engine new"); R.auto(False)
B = object.__new__(bedside.Board); bedside.HOLD, bedside.STEP = .1, .05; shown = []; B.ids = {"power": "p", "chooser": "c", "k38_t": "t", "k38_f_rt": "f"}; B.power = {"38": ["engine branch", "Ветка: А", "Ветка: Б"]}; B.view = types.SimpleNamespace(shown=True); held = [38]
B.members = lambda id: {"Value": {"value": held[0]}, "Reference": {"target": {"$ref": "h"}}}; B.host = lambda what="": "h"; B.set = lambda id, **m: held.__setitem__(0, 0); B.call = lambda tool, ops: shown.append(ops[0]["args"]["members"]["Content"])
assert B.held() == "engine branch" and shown[-1] == "Ветка: Б"; held[0] = 38; assert B.held() == "engine branch" and shown[-1] == "Ветка: А"

# --- in the Contacts tab
RU, EN = contact.SAYS["ru"], contact.SAYS["en"]; k = test_contact.Played(); k.go(); now_.update(newer=V["newer"], ahead=False)
out = k.write("обновись"); assert "Можно обновить движок до v1.0 + 7 · 02.01.2027. Что нового: Гуглю; Помню вещи" in out[0] and out[1] == RU["which"], out; assert k.write("и то и то") == [RU["update all"]] and not k.both and k.did == ["fetch"] and k.wants_engine == "engine new" and not k.outcome, "Resonite was fresh, so only the engine"
k.wants_engine = None; k.words = "ready"; k.write("any updates?"); assert k.sent[1] == EN["which"]; assert k.write("both") == [EN["update all"]] and k.wants_nap and k.both; k.wants_nap = None; k.both = False
assert k.write("обнови движок") == [RU["engine new"]] and k.wants_engine == "engine new"; k.wants_engine = None; now_.update(newer=""); assert k.write("обнови движок") == [RU["engine fresh"] + V["used"]] and not k.wants_engine
for t, q, what in (("выключи компьютер", "sure poweroff", "poweroff"), ("закрой Resonite", "sure off", "off"), ("выключи движок", "sure engine off", "engine off")): assert k.write(t) == [RU[q]] and k.write("нет") == [RU["no"]] and not k.write("да"); k.write(t); assert k.write("да") == [RU[what]]
assert k.wants_engine == "engine off" and k.wants_reboot and k.state["off"]; k.wants_engine = k.wants_reboot = None; k.keep(off=False)
assert k.write("перезапусти движок") == [RU["engine"]] and k.wants_engine == "engine"; k.wants_engine = None
assert k.write("перейди на стабильную ветку") == [RU["stable"] + RU["engine fresh"] + V["used"]] and R.note("branch") == "stable"
assert k.write("включи автообновление") == [RU["auto which"]] and k.write("резонайт") == [RU["auto resonite on"]] and k.state["auto"] and not R.auto(); k.write("выключи автообновление для обоих"); assert k.sent == [RU["auto engine off"], RU["auto resonite off"]] and k.state["auto"] is False and k.write("автообновление включено?")[0].startswith(RU["auto engine off"])
k.did.clear(); k.asked_at, k.hurry = -1e9, False; k.renewed(k.t); assert not k.did, "off: no look by itself"; k.do("update"); assert k.did == ["fetch"], "but when asked"
# asleep, too
k.wants_nap = None; k.wants_engine = "engine new"; k.ask = lambda *a, **b: None
with quiet(): assert k.dream(threading.Event()) is False and k.wish == "engine new" and not k.wants_engine

# --- worlds that are left behind
k = test_contact.Played(); left, tidied = [], []; k.say = lambda t: tidied.append(t); k.ask = lambda tool, **a: left.append((tool, a["world"])) or {"left": 1}
def seen(t, front, *worlds): left.clear(); k.tidy(t, {"focusedWorld": front, "worlds": [{"name": n, "isAuthority": n == "Дом"} for n in ("Local", "Дом", *worlds)]}); return left
assert not seen(0, "Парк", "Парк") and not seen(10, "Дом", "Парк") and not seen(800, "Дом", "Парк"), "a quarter of an hour it waits"
assert not seen(850, "Парк", "Парк") and not seen(860, "Дом", "Парк") and not seen(1700, "Дом", "Парк"), "he was there again: it begins anew"
assert seen(1761, "Дом", "Парк") == [("world_leave", "Парк")] and "закрыт" in tidied[-1] and not seen(1770, "Дом") and not k.left
k.ask = lambda *a, **b: None; seen(0, "Дом", "Парк"); seen(901, "Дом", "Парк"); assert "McpLink" in tidied[-1]; k.how["tidy_minutes"] = 0; k.left.clear(); seen(0, "Дом", "Парк"); n = len(tidied); seen(9999, "Дом", "Парк"); assert len(tidied) == n
assert [n for n, *_ in metrics.board(types.SimpleNamespace(read=lambda: []))] == ["SoulKITx", "Стабильная", "Разработка", "Ум (текст)", "Глаза", "Голос", "Слух"]
print("UPDATES OK")
