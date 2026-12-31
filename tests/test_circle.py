"""circle.py: friends of the host, the language somebody likes, and who is invited to a character's own home. Also: the Contacts tab of the host is never touched."""
import standin
import contextlib, io, json, os, pathlib, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import caretaker, circle as C, contact, friends, live, messenger, papers, people, rights
with contextlib.redirect_stdout(io.StringIO()):
    end, os._exit = os._exit, lambda code: None
    from test_friends import Lives, told
    os._exit = end
MILA, KOT = "U-Mila", "U-Kot"; quiet = lambda: contextlib.redirect_stdout(io.StringIO())

# --- the words
for t, r in {"Мила мой друг": ("friend", "Мила"), "Душа, Кот тоже мой хороший друг": ("friend", "Кот"), "Mila is my friend": ("friend", "Mila"), "Мила больше не мой друг": ("no friend", "Мила"), "Mila is no longer my friend": ("no friend", "Mila"), "не приглашай Милу к себе домой": ("never", "Милу"), "никого не приглашай домой": ("never", "*"), "don't invite Mila to your home": ("never", "Mila"),
             "можешь приглашать кого хочешь к себе": ("may", "*"), "you may invite Mila to your place": ("may", "Mila"), "пригласи Милу в гости": ("now", "Милу"), "invite Mila to your home": ("now", "Mila")}.items(): assert C.asked(t, ("Душа",)) == r, (t, C.asked(t, ("Душа",)))
for t in ("он мой друг", "это мой друг", "ты мой друг", "Мила мой друг?", "пригласи меня к себе", "пригласи Милу сюда", "мой друг пришёл", ""): assert C.asked(t) is None, t
assert messenger.asked("пригласи Милу сюда") and not messenger.asked("пригласи Милу к себе домой")
for t, r in {"говори со мной по-английски": "en", "давай на русском": "ru", "Я не говорю по-русски": "en", "I don't speak Russian": "en", "my language is Russian": "ru", "I prefer English": "en", "не говори со мной по-английски": "", "я учу английский": "", "как сказать это по-английски": "", "привет": ""}.items(): assert C.wish(t) == r, t
assert [C.language(x) for x in ("en", "Английский", "русский", "ru", "", None, "klingon")] == ["en", "en", "ru", "ru", "", "", ""]

# --- trusted.json goes, and its people keep what they had
home = pathlib.Path(tempfile.mkdtemp()); (home / "profiles").mkdir()
for uid, name, call in ((MILA, "Mila_77", ["Мила"]), (KOT, "Kot", ["Митя"])): (home / f"profiles/{uid}.json").write_text(json.dumps({"name": name, "call": call, "gender": "", "other_names": [], "first_seen": "2026-01-01", "last_seen": "2026-01-01 10:00", "days": 1, "messages": 3}))
(home / "trusted.json").write_text(json.dumps({"Kot": KOT, "Stranger": "", "Gone": "U-Gone"}))
with quiet(): P = people.People(home, "Host", "U-H")
kot, mila, host = live.Who("Kot", KOT), live.Who("Mila_77", MILA), live.Who("H", "U-H", True)
assert not (home / "trusted.json").exists() and P.friend(kot) and not P.friend(mila) and not P.friend(live.Who("Stranger", "U-S")) and P.friends_list() == "Kot (Митя)" and "друг" in P.label(kot) and "гость" in P.label(mila)
assert P.called(KOT, "Kot", kot) == "Митя" and P.called(KOT, "Kot", mila) == "Kot", "real names only among friends"
say = lambda t, invite=None: C.do(home, C.asked(t), rights.known(home), "ru", invite)
assert "Mila_77 твой друг" in say("Мила мой друг") and P.friend(mila) and "больше не считаю Mila_77" in say("Мила больше не мой друг") and not P.friend(mila) and say("Вася мой друг") is None
(home / "trusted.json").write_text("{oops")
with quiet(): people.People(home, "Host", "U-H")
assert (home / "trusted.json").exists(), "what cannot be read is not thrown away"; (home / "trusted.json").unlink()

# --- the language: noted after the second message, changed only on request, used where the words do not tell
L = object.__new__(live.Life); L.isk = types.SimpleNamespace(people=P); L.minds = lambda: [L.isk]; L.wrote = {}; went = []; L.become = went.append
with quiet():
    assert L.talks(mila, "hello, how are you today?") == "en" and not P.language(mila) and L.talks(mila, "ok") is None; assert L.talks(mila, "what are you doing there?") == "en" and P.language(mila) == "en" == C.prefers(home, MILA)
    assert L.talks(mila, "привет, как дела?") == "ru" and P.language(mila) == "en" and L.talks(mila, ":)") == "en"; assert L.talks(mila, "говори со мной по-русски") == "ru" and P.language(mila) == "ru" and L.talks(kot, "ok") is None
    new = live.Who("New", "U-New"); assert L.talks(new, "I prefer English") == "en" and P.language(new) == "en" and not P.file("U-New").exists(); P.met(new); assert json.loads(P.file("U-New").read_text())["language"] == "en" and not P.tongues.get("U-New")
    L.turns_to(new); L.turns_to(kot); assert went == ["en"]
# "

# --- his home: his own decision, and the host's word above it
tools = []; mods = {"session_info": {"focusedWorld": "Чужой", "worlds": [{"name": "Чужой"}, {"name": "Home", "isAuthority": True}]}, "contact_state": {"state": "friend"}, "contact_invite": {"sent": True}, "contact_leave": {"left": 1}, "users": {"users": []}}
real = caretaker.ask; caretaker.ask = lambda tool, _limit=0, **a: (tools.append((tool, a)), mods.get(tool))[1]
L.flesh = types.SimpleNamespace(home=home); L.others_known = lambda: []; L.isk.cfg = {"host_id": "U-H"}; did = lambda: [t for t, _ in tools if t in ("contact_invite", "contact_leave")]
def ask(name="", who=mila):
    tools.clear()
    with quiet(): return friends.invite(L, name, who)
t = ask(); assert "Готово" in t and "не дома" not in t and did() == ["contact_invite", "contact_leave"] and ("contact_invite", {"user": MILA, "world": "Home"}) in tools, (t, tools)
mods["users"] = {"users": [{"id": "U-H", "present": True}]}; assert "не дома" in ask() and did() == ["contact_invite"], "she does not leave the host for a guest"
say("не приглашай Милу к себе домой"); assert "хост просил" in ask() and not did() and "Готово" in ask("Kot") and "Готово" in ask("Мила", host); say("никого не приглашай домой"); assert "хост просил" in ask("", kot); say("можешь приглашать кого хочешь к себе"); assert "Готово" in ask() and "Готово" in ask("", kot)
mods["contact_state"] = {"state": "none"}; assert "ещё не друзья" in ask() and not did(); mods["contact_state"] = {"state": "friend"}; mods["contact_invite"] = None; assert "Ошибка" in ask(); assert "не знаешь" in ask("Вася")
assert friends.home_tool()[0] == friends.HOME and all(C.ASKS.search(t) for t in ("можно к тебе в гости?", "invite me", "can I come over?")) and not C.ASKS.search("как дела"); caretaker.ask = real

# --- in the Contacts tab; and never in that of the host
k = Lives(home); assert k.write("Мила мой друг") == [C.SAYS["ru"]["friend"].format("Mila_77")] and P.friend(mila)
assert "не приглашаю" in k.write("не приглашай Милу к себе домой")[0] and not C.welcome(home, MILA); say("можешь приглашать Милу домой"); assert C.welcome(home, MILA)
k = Lives(home); k.host = k.chat.host = "U-Kamen"; k.chat.theirs, k.chat.checks = None, 0; before = len(k.letters); k.requests = [{"user": MILA, "name": "Mila"}]
with quiet(): assert k.friend("привет") == [] and not k.mail() and not k.did and k.chat.theirs is True, "this Resonite belongs to the host"
# --- F4
D = papers.Desk([home], lambda job: job(), None, None); D.body = home; D.trail = [("Mila_77", home / rights.FILE, ("rights", MILA), 0)]
(home / "config.json").write_text(json.dumps({"resonite": {"command": "x"}})); D.look(); D.at = len(D.rows) - 1; assert D.rows[-1].path[1] == "home" and D.rows[-1].value is True, [r.path for r in D.rows]; D.feed(b"\r"); assert not C.welcome(home, MILA) and D.rows[-1].value is False; D.feed(b"\r"); assert C.welcome(home, MILA)
print("CIRCLE OK", flush=True)
os._exit(0)
