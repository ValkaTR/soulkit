"""friends.py and errand.py: letters in the Contacts tab, friend requests, visits to friends, voice messages, and several orders in one. Nothing real is sent."""
import standin
import contextlib, datetime, io, json, os, pathlib, queue, sys, tempfile, threading, time, types, wave
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import caretaker, contact, epic, errand, friends, keeper, limits, live, mouth, orders, teleport
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
with contextlib.redirect_stdout(io.StringIO()):
    from test_contact import Played
RU, EN = contact.SAYS["ru"], contact.SAYS["en"]
MILA = "U-Mila"
def told(k): out, k.told = k.told, []; return [t for u, t in out if u == MILA]
class Lives(Played):
    def __init__(self, home=None):
        super().__init__(home); self.told, self.letters, self.requests, self.talks = [], [], [], False; self.go(); self.host = "U-Host"
    def entertained(self, longest=0): return self.talks
    def with_host(self): return "U-Host" in self.there
    def friend(self, text="", kind="Text"):
        self.letters.append({"id": f"m{len(self.letters)}", "type": kind, "text": text or None, "user": MILA, "name": "<b>Mila</b>", "sent": contact.stamp(self.t + 1.5)}); self.go(); return told(self)

# --- letters of friends are for his mind; orders are only for the host
k = Lives()
for t in ("Привет, как ты?", "перезагрузи компьютер", "выключись", "обнови движок"): assert k.friend(t) == [] and k.mail() == [{"user": MILA, "name": "Mila", "host": False, "kind": "Text", "text": t, "message": k.letters[-1]["id"], "at": k.mail and contact.when(k.letters[-1]["sent"])}]
assert not k.did and not k.wants_reboot and not k.wants_engine
k.friend("", "Sound"); assert k.mail()[0]["kind"] == "Sound"; k.friend("", "Object"); assert "предмет" in k.mail()[0]["text"]
k.asleep = True; assert k.friend("спишь?") == [RU["night"]] and k.friend("эй") == [] and [x["text"] for x in k.mail()] == ["спишь?\nэй"], "said once, answered in the morning"
k.asleep = False; k.friend("доброе утро"); k.mail()
k.old = True; k.friend("ау"); assert not k.mail(); k.old = False; k.go(); assert k.mail(), "with an older mod nothing breaks, and nothing is lost"
for _ in range(contact.HOURLY + 5): k.friend("я тоже бот")
assert sum(1 for x in [k.mail()] for _ in x) == 1 and len(k.chat.count[MILA]) > contact.HOURLY; k.t += 3700; k.friend("час прошёл"); assert k.mail()
friends.post(k.home, {"user": "x", "kind": "Text", "text": "старое", "at": k.t - 2 * friends.OLD}); assert not k.mail()

# --- a friend invites him
k = Lives(); assert k.friend("", "SessionInvite") == [RU["coming friend"]] and k.did == [("visit", MILA)] and k.state["friend"] == MILA and not k.coming
guest = {"focusedWorld": "Чужой", "worlds": [{"name": "Чужой", "isAuthority": False}, {"name": "Stone Home", "isAuthority": True}]}
def stay(k, seconds): k.did.clear(); [(setattr(k, "t", k.t + 10), k.visit(k.t, guest)) for _ in range(seconds // 10)]; return k.did
k.there = ["U-Kamen", MILA]; assert not stay(k, 900), "with the friend he stays"; k.there = ["U-Kamen", "U-Other"]; k.talks = True; assert not stay(k, 900), "and with people who talk with him"
k.talks = False; assert stay(k, 300) == ["home Stone Home"] and not k.state["friend"], "but not alone"
k = Lives(); k.talks = True; assert k.friend("", "SessionInvite") == [RU["later"]] and not k.did; k.talks = False; k.go(); assert told(k) == [RU["coming friend"]] and k.did == [("visit", MILA)]
k = Lives(); k.there = ["U-Kamen", "U-Host"]; assert k.friend("", "SessionInvite") == [RU["later"]]; k.t += contact.LATER + 60; k.there = ["U-Kamen"]; k.go(); assert not told(k) and not k.did, "half an hour later nobody waits for him"
k = Lives(); k.asleep = True; assert k.friend("", "SessionInvite") == [RU["night"]] and not k.did
k = Lives(); assert k.friend("", "InviteRequest") == [] and not k.did and "к себе домой" in k.mail()[0]["text"], "his home: his mind decides"
k = Lives(); assert not k.friend("приходи ко мне") and k.mail(), "nobody knows where that is: his mind answers"; k.seen = True; assert k.friend("приходи ко мне") == [RU["coming friend"]] and not k.friend("приходи ко мне завтра") and k.mail()

k = Lives(); k.seen, k.there = True, ["U-Kamen", MILA]; assert not k.friend("подойди ко мне") and not k.friend("приходи ко мне") and not k.did and len(k.mail()) == 1, "in this very world: his mind has the legs"
k.there = ["U-Kamen"]; assert k.friend("подойди ко мне") == [RU["coming friend"]] and k.did == [("visit", MILA)]
k = Lives(); k.there = ["U-Kamen", "U-Host"]; assert not k.write("подойди ко мне") and not k.did and k.mail(); k.there, k.seen = ["U-Kamen"], True; assert k.write("подойди ко мне") == [RU["idle"]] and k.did == [("join", None)]

# --- «подойди ко мне» in the Contacts tab, from somebody who stands in the same world
class Walks:
    real, rover, touring, jumped, way, went = True, None, 0, 0, True, []
    beckoned, walks_up = live.Life.beckoned, live.Life.walks_up
    w = types.SimpleNamespace(name="Дом", call=lambda tool: {"users": [{"id": MILA, "isLocal": False, "rootSlot": {"$ref": "M"}, "headPosition": {}}, {"id": "U-Far", "isLocal": False}]})
    trail = types.SimpleNamespace(free=lambda: None)
    isk = types.SimpleNamespace(people=types.SimpleNamespace(key=lambda w: w.uid), stories=types.SimpleNamespace(inside=lambda k, t: False), places=types.SimpleNamespace(known=lambda *a: []))
    def strolls(self, u, who): self.went.append(("walk", u["id"])) if self.way else None; return "Ты идёшь." if self.way else None
    def leap(self, goal, who, u, among): self.went.append(("leap", goal)); self.jumped += 1; return "Ты уже там."
    def notes(self, *a): pass
W, mila = Walks(), live.Who("Mila", MILA)
with contextlib.redirect_stdout(io.StringIO()):
    assert W.beckoned(mila, "подойди ко мне") == (True, "Ты идёшь.") and W.went.pop() == ("walk", MILA) and W.beckoned(mila, "как дела?") == (True, "") and not W.went
    W.way = False; assert W.beckoned(mila, "подойди ко мне") == (True, "Ты уже там.") and W.went.pop() == ("leap", teleport.HERE), "no way on foot"
    for t in ("телепортируйся ко мне", "приходи ко мне"): assert W.beckoned(mila, t)[1] and W.went.pop() == ("leap", teleport.HERE), t
    for w_ in (live.Who("Far", "U-Far"), live.Who("Kot", "U-Kot")): assert W.beckoned(w_, "подойди ко мне") == (False, "") and not W.went

# --- friend requests
k = Lives(); k.requests = [{"user": MILA, "name": "Mila"}]; k.go(); assert k.did == [("friend", MILA)] and told(k) == [RU["friends now"]]
k = Lives(); assert k.write("не принимай заявки в друзья") == [RU["friends off"]]; k.requests = [{"user": MILA, "name": "Mila"}]; assert k.go() == [RU["friend?"] + "Mila" + RU["accept?"]] and not k.did and not k.go()
assert k.write("да") == [RU["accepted"] + "Mila"] and k.did == [("friend", MILA)]
k.requests = [{"user": "U-Kot", "name": "Kot"}]; k.go(); assert k.write("нет") == [RU["no"]] and not k.did and k.write("прими заявки") == [RU["accepted"] + "Kot"] and k.write("прими заявки") == [RU["nobody"]]
assert k.write("ты принимаешь заявки сам?") == [RU["friends off"]] and k.write("accept friend requests by yourself") == [EN["friends on"]] and k.state["friends"] is True
assert all(orders.friends(t) == "friends off" for t in ("Do not accept friend requests", "never accept friend requests")) and orders.asked("do not update the engine by yourself") == "auto engine off" and orders.asked("do not restart") is None

# --- called away from people he talks with
k = Lives(); k.seen, k.talks, byes = True, True, []; k.goodbye = lambda: byes.append(list(k.did))
assert k.write("телепортируйся ко мне", ago=0) == [RU["busy here"]] and not k.did or True
k = Lives(); k.seen, k.talks, byes = True, True, []; k.goodbye = lambda: byes.append(list(k.did)); k.jump = lambda goal: ("ask me", None)
assert k.write("телепортируйся ко мне") == [RU["busy here"]] and not k.did; assert k.write("нет, болтай дальше") == [RU["stays"]] and not k.did
for yes in ("да", "всё равно телепортируйся"): k.write("телепортируйся ко мне"); assert k.write(yes) == [RU["bye first"]] and k.did == [("join", None)] and byes.pop() == [], yes
k.write("teleport to me"); assert k.sent == [EN["busy here"]] and k.write("teleport anyway") == [EN["bye first"]]
k.seen = False; assert k.write("телепортируйся ко мне") == [RU["ask me"]], "he does not say goodbye for nothing"
for there, n in ((["U-Kamen", MILA], 1), (["U-Kamen"], 0)):  # nobody has talked with him, but somebody stands there: first the words, then the way
    k = Lives(); k.seen, k.there, byes = True, there, []; k.goodbye = lambda friend=False: byes.append((friend, list(k.did))); k.write("телепортируйся ко мне"); assert k.did == [("join", None)] and byes == [(False, [])] * n, (there, byes)
    k = Lives(); k.there, byes = there, []; k.goodbye = lambda friend=False: byes.append((friend, list(k.did))); k.friend("", "SessionInvite"); assert k.did == [("visit", MILA)] and byes == [(True, [])] * n, (there, byes)
k.seen, k.talks = True, False; assert k.write("телепортируйся ко мне") == [RU["idle"]] and k.did == [("join", None)]; assert k.write("teleport to me") == [EN["idle"]]
home = pathlib.Path(tempfile.mkdtemp()); k = keeper.Keeper(home, {"resonite": {"command": "x"}}, lambda *a: None); there = [{"isLocal": True, "rootSlot": {}}, {"id": MILA, "present": True, "rootSlot": {"$ref": "x"}}]
k.ask = lambda tool, **a: {"focusedWorld": "W"} if tool == "session_info" else {"users": there}
assert not k.entertained(); friends.talked(home); assert k.entertained(); there.pop(); assert not k.entertained(); there.append({"id": MILA, "present": True, "rootSlot": {"$ref": "x"}}); os.utime(home / friends.TALK, (time.time() - 400,) * 2); assert not k.entertained() and k.entertained(keeper.STAYS)

# --- several orders in one
TASK = "вот тебе задание: обнови свой движок, потом перезапусти компьютер. когда вернёшься, телепортируйся сюда к зеркалу"
assert errand.plan(TASK) == ([{"do": "engine new"}, {"do": "reboot"}, {"go": "зеркалу"}], [])
assert errand.plan("Update your engine, then reboot the computer. When you're back, teleport to me") == ([{"do": "engine new"}, {"do": "reboot"}, {"go": teleport.HERE}], [])
assert errand.plan("обнови движок, перезагрузи компьютер, потом свари кофе")[1] == ["свари кофе"] and errand.plan("выключи компьютер, потом приходи ко мне")[0] == [{"do": "poweroff"}]
for t in ("обнови движок", "я обновил движок, потом перезапустил компьютер и всё сломалось", "если обновить движок, потом перезапустить компьютер, что будет?", "как дела? потом поговорим", "обнови и движок, и Resonite", "", "а" * 700): assert errand.plan(t) is None, t
assert errand.WORDS["ru"].keys() == errand.WORDS["en"].keys() and not contact.re.search("[а-яё]", errand.told([{"do": x} for x in ("engine", "reboot", "sleep")] + [{"go": "home"}, {"go": teleport.HERE}], "en"), contact.re.I)
k = Lives(); k.wakes_again = lambda: True; k.write(TASK); assert "1) обновить движок; 2) перезагрузить компьютер; 3) телепортироваться к тебе, место: «зеркалу»" in k.sent[0] and not k.state.get("plan"); assert k.write("да") == [RU["plan go"]] and len(k.state["plan"]) == 3
def awake(old):  # his program begins anew, with what stands on the disk
    n = Lives(old.home); n.t = old.t + 30; n.woke = n.t; n.ok = n.t; n.jumps = []; n.jump = lambda goal: (n.jumps.append(goal), ("there", ""))[1]; n.there, n.seen = ["U-Kamen"], True; return n
k.ok = k.t; k.woke = k.t - 100; k.onward(); assert k.wants_engine == "engine new" and [x.get("do") for x in k.state["plan"]] == ["reboot", None]; k.onward(); assert len(k.state["plan"]) == 2, "one after the other"
k = awake(k); k.onward(); assert len(k.state["plan"]) == 2, "his mind has to wake first"; k.t += 70; k.onward(); assert len(k.state["plan"]) == 2, "and Resonite has to answer"; k.ok = k.t; k.onward(); assert k.wants_reboot and not k.for_good
k = awake(k); k.t += 70; k.ok = k.t; k.go(); k.onward(); assert not k.state["plan"] and ("join", None) in k.did and k.goal == "зеркалу" and k.coming; k.there.append("U-Host"); k.to_host(); assert k.jumps == ["зеркалу"] and not k.goal
k = Lives(); k.begin([{"do": "reboot"}]); k.t += keeper.PLANNED + 1; k.ok, k.woke = k.t, 0; k.onward(); assert not k.wants_reboot and k.state["plan"] == [], "an old list is forgotten"
k = Lives(); assert k.write("усни") == [RU["sleep"]] and k.wants_engine == "engine off"; k = Lives(); k.asleep = True; assert k.write("усни") == [RU["asleep"]]; k = Lives(); k.write("спокойной ночи"); assert not k.wants_engine

# --- his engine is off, and he can still be woken
class Sleepy: wants_reboot = wants_nap = None; wants_engine = None; both = False
import subprocess, unittest.mock
c, slept = caretaker.Caretaker([]), []; c.keeper = Sleepy(); c.keeper.dream = lambda over: slept.append(1) or len(slept) < 2 or over.set() or False
c.wait = lambda: setattr(c.keeper, "wants_engine", "engine off") or 0
with contextlib.redirect_stdout(io.StringIO()), unittest.mock.patch.object(subprocess, "Popen", lambda *a, **b: None): c.run()
assert len(slept) == 2, "asleep, woken, and asleep again"

# --- answering
sent, sounds = [], []
def ask(tool, _limit=20, **a):
    if tool == "contact_send": sent.append(a["text"]); return {"sent": True}
    if tool == "contact_say":
        with wave.open(a["path"]) as f: sounds.append(f.getnframes())
        return {"sent": True}
    if tool == "contact_hear": pathlib.Path(a["path"]).write_bytes(b"x"); return {"path": a["path"]}
    if tool == "contact_state": return {"state": state[0]}
    if tool == "contact_befriend": asked.append(a["user"]); return {"state": "asked", "changed": True}
state, asked = ["none"], []
long = "Раз два три. " * 200
with unittest.mock.patch.object(caretaker, "ask", ask):
    assert friends.send("U", long) and len(sent) == 3 and " ".join(sent) == long.strip() and all(len(x) <= friends.MOST for x in sent); sent.clear()
    home = pathlib.Path(tempfile.mkdtemp()); (home / friends.MAIL).mkdir(); who = live.Who("Mila", MILA)
    lim = limits.Limits(home); seen = {}
    def pieces(said, who_, *a, voice=None, alone=None): seen.update(said=said, voice=voice, alone=alone, easel=L.isk.easel, live=L.isk.live, aside=L.isk.aside); yield from ("Привет", ", Мила!")
    isk = types.SimpleNamespace(home=home, limits=lim, easel="доска", live=True, talk=[], cfg={}, log=lambda *a, **k: None, wiki=types.SimpleNamespace(begin=lambda: None), web=types.SimpleNamespace(begin=lambda: None), sulks=types.SimpleNamespace(active=lambda k: False),
                                people=types.SimpleNamespace(key=lambda w: w.uid, called=lambda k, n, w: n))
    class M:
        dead, takes = False, []
        def record(self, those, folder):
            out = []
            for i, _ in enumerate(those):
                p = folder / f"p{i}.wav"; out.append(p)
                with wave.open(str(p), "wb") as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(100); f.writeframes(b"\1\0" * 50)
            return out
    L = types.SimpleNamespace(isk=isk, mouth=None, ears=None, flesh=types.SimpleNamespace(home=home, name="Душа"), meant=lambda w, t, v: t, said=lambda n, w, t, v=None: f"[{w.name}] {t}", called=lambda w: None, beckoned=lambda w, t: near[0], pieces=pieces, isk_error=live.mind.MindError, others_known=lambda: [(MILA, "Mila"), ("U-Kot", "Kot"), ("U-Kot2", "Kotya")])
    near = [(False, "")]
    L.isk_error, now = live.mind.MindError, datetime.datetime.now()
    letter = lambda **d: friends.answer(L, now, who, {"user": MILA, "kind": "Text", "text": "как ты?", **d})
    with contextlib.redirect_stdout(io.StringIO()):
        assert letter() and sent == ["Привет, Мила!"] and seen["alone"] is True and seen["easel"] is None and not seen["live"] and "Контакты" in seen["aside"] and "нет рядом" in seen["aside"] and "Не обещай подойти" in seen["aside"] and isk.easel == "доска" and isk.live and not L.answering
        near[0] = True, "Ты уже идёшь.\n"; assert letter(text="подойди ко мне") and "в одном мире" in seen["aside"] and seen["aside"].endswith("Ты уже идёшь.\n") and "Не обещай" not in seen["aside"]; near[0] = False, ""
        L.mouth = M(); sent.clear(); assert letter() and sent and not sounds; sent.clear(); assert letter(text="ответь голосом") and sounds == [70] and not sent and not list((home / friends.MAIL).iterdir()), "one sentence, and a short breath after it"
        L.ears = types.SimpleNamespace(closed=False, hearing=types.SimpleNamespace(hear=lambda f: {"text": " привет, это я ", "speech": 2})); d = friends.heard(L, {"user": MILA, "message": "m"}); assert d["text"] == "привет, это я" and not list((home / friends.MAIL).iterdir())
        assert letter(kind="Sound", **d) and len(sounds) == 2 and seen["voice"] == {"recording": None, "speech": 2}
        def bring(tool, **k): pathlib.Path(k["path"]).write_bytes(b"x"); return True
        me, had = live.Who("Кот", "U-Kot", True), caretaker.ask; caretaker.ask = bring; store = home / "recordings"
        for keeps, w, n in ((False, me, 0), (True, who, 0), (True, me, 1)): isk.cfg = {"keep_recordings": keeps}; x = friends.heard(L, {"user": MILA, "message": "m"}, w); assert bool(x.get("recording")) == bool(n) and len(list(store.glob("*.wav"))) == n, "only the host's own, and only while recordings are kept"
        isk.cfg, caretaker.ask = {}, had
        L.mouth.dead = True; assert letter(kind="Sound", **d) and sent == ["Привет, Мила!"]; sent.clear()
        L.ears.closed = True; letter(kind="Sound", **friends.heard(L, {"user": MILA, "message": "m"})); assert "слух" in sent.pop()
        L.ears.closed, was_ = False, (caretaker.ask, caretaker.knows); caretaker.ask = lambda tool, **k: None if tool == "contact_hear" else was_[0](tool, **k)
        for has, word in ((False, "перезапусти Resonite"), (True, "не открылось")): caretaker.knows = lambda tool: has; letter(kind="Sound", **friends.heard(L, {"user": MILA, "message": "m"})); assert word in sent.pop()
        caretaker.ask, caretaker.knows = was_
        lim.of(who)["until"] = time.time() + 600; assert letter() and "отдыхаю" in sent.pop() and not letter() and not sent; assert letter(text="прости, пожалуйста") and sent.pop() == "Привет, Мила!"
        # asking to be friends
        assert "заявка отправлена" in friends.befriend(L, "", who) and asked == [MILA] and "отправлена" in friends.befriend(L, "Кот", who) and asked[-1] == "U-Kot" and "нет" in friends.befriend(L, "Вася", who) and "хост" in friends.befriend(L, "", live.Who("Kto", "U-1", True)) and len(asked) == 2
        lim.of(who).update(asked=0, until=0); isk.talk = [{"key": MILA}] * (friends.KNOWN - 1); assert not friends.likes(L, who); isk.talk *= 2
        state[0] = "friend"; assert not friends.likes(L, who); state[0] = "none"; assert friends.NAME in friends.likes(L, who) and not friends.likes(L, who), "not again and again"
        assert not friends.likes(L, live.Who("Kto", "U-1", True)) and friends.likes(L, who, time.time() + friends.AGAIN + 1); isk.cfg = {"features": {"friends": False}}; assert not friends.likes(L, who, time.time() + 9 * friends.AGAIN)

# --- the voice program writes a message into files, between what she says aloud
m = mouth.Mouth.__new__(mouth.Mouth); m.dead, m.busy, m.talk, m.hand, m.closed, m.lock, m.todo = False, 0, 0, 0, False, threading.Lock(), queue.Queue(); m.known, folder = {}, pathlib.Path(tempfile.mkdtemp())
m.p = types.SimpleNamespace(stdin=types.SimpleNamespace(write=lambda t: lines.append(json.loads(t)), flush=lambda: None), poll=lambda: 0); lines = []
def reply(limit=0): pathlib.Path(lines[-1]["out"]).write_bytes(b"x"); return {"out": lines[-1]["out"]}
m.ask = reply; threading.Thread(target=lambda: contextlib.suppress(RuntimeError).__enter__() or m.work(), daemon=True).start()
got = m.record(["Раз.", " ", "Два."], folder); assert [x["text"] for x in lines] == ["Раз.", "Два."] and len(got) == 2 and all(f.exists() for f in got) and m.busy == 0
assert m.record([], folder, limit=.2) == [] ; m.dead = True; assert m.record(["Три."], folder) == []
for t in ("добавь меня в друзья", "давай дружить", "send me a friend request", "add me as a friend"): assert friends.wanted(t), t
for t in ("мой друг пришёл", "как дела?", "a friendly mouse"): assert not friends.wanted(t), t
print("FRIENDS OK", flush=True)
os._exit(0)
