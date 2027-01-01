"""contact.py: the host writes in the Contacts tab. Nothing real is sent or restarted."""
import standin
import json, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import contact, keeper


class Played(keeper.Keeper):
    def __init__(self, home=None):
        self.t, self.box, self.news, self.sent, self.did, self.heard, self.worlds, self.words = 1.8e9, [], [], [], [], [], ["Stone Home"], "fresh"
        super().__init__(home or tempfile.mkdtemp(), {"host_id": "U-Host", "resonite": {"command": "x", "update": "u"}}, self.heard.append)
        self.chat.numbers = lambda: "Процессор: 5%"
    clock, seen, there = lambda self: self.t, False, ["U-Kamen"]
    old, letters, requests, told = False, [], [], []
    body, elsewhere = True, None  # elsewhere: the only world where the host really is; the lists of others keep them too
    def dressed(self, world): return self.body
    def ask(self, tool, **a):
        if tool == "contact_messages":
            those = self.box if a["user"] == "U-Host" else self.news
            assert a["markRead"] == (a["user"] == "U-Host")
            return {"messages": [m for m in those if contact.when(m["sent"]) > contact.when(a["after"])]}
        if tool == "contact_news":
            if self.old: return None
            return {"messages": [m for m in self.letters if contact.when(m["sent"]) > contact.when(a["after"])], "requests": self.requests}
        if tool == "contact_befriend": self.requests = [x for x in self.requests if x["user"] != a["user"]]; self.did.append(("friend", a["user"])); return {"state": "friend"}
        if tool == "session_info": return {"focusedWorld": self.worlds[0] if self.worlds else "Local", "worlds": [{"name": n, "isAuthority": n != "Чужой"} for n in ("Userspace", "Local", *self.worlds)]}
        if tool == "contact_leave": self.did.append("home " + a["world"]); return {"left": 1}
        if tool == "contact_join" and a.get("dry"): return {"can": self.seen or bool(a.get("message"))}
        if tool == "contact_join" and a["user"] != "U-Host": self.did.append(("visit", a["user"])); return {"joined": True}
        if tool == "contact_join": self.did.append(("join", a.get("message"))); return {"joined": bool(a.get("message")) or self.seen}
        if tool == "users": return {"users": [{"id": i, "isLocal": i == "U-Kamen", "rootSlot": {"$ref": "root of " + i}, "present": not (i == "U-Host" and self.elsewhere and a["world"] != self.elsewhere)} for i in self.there]}
        if tool == "call_method": self.did.append((a["method"], a["target"], a["world"])); return {}
        if a["user"] != "U-Host": self.told.append((a["user"], a["text"])); return {"sent": True}
        self.sent.append(a.get("text") or a["world"]); return {"sent": True}
    def again(self, why): self.did.append("restart")
    def stop(self): self.did.append("stop")
    def updater(self, what, limit=0): self.did.append(what); return self.words in ("fresh", "ready"), self.words
    thread = lambda self, work: work()
    def write(self, text, kind="Text", ago=0):
        self.box.append({"id": str(len(self.box)), "type": kind, "text": text if kind == "Text" else None, "sent": contact.stamp(self.t + 1.5 - ago)[:26] + "7Z"})
        return self.go()
    def mail(self): return contact.friends.take(self.home, self.t)
    def go(self):
        self.t += 5; self.sent.clear(); self.did.clear(); self.chat.look()
        if self.outcome: self.outcome, what = None, self.outcome; self.chat.result(what)
        return self.sent


RU, EN = contact.SAYS["ru"], contact.SAYS["en"]; assert RU.keys() == EN.keys()
k = Played(); k.box.append({"id": "x", "type": "Text", "text": "перезапусти Resonite", "sent": contact.stamp(k.t - 60)}); assert not k.go() and not k.did, "what stood there before he could read is no command"
for text in ("пригласи меня", "Камень, пригласи меня пожалуйста", "Пришли приглашение", "кинь инвайт"): assert k.write(text) == ["Stone Home", RU["invited"]], text
assert k.write("invite me") == ["Stone Home", EN["invited"]] and k.write("", "InviteRequest") == ["Stone Home", EN["invited"]]
assert not k.go(), "each message counts once"
k.worlds = ["Чужой"]; assert k.write("пригласи меня") == [RU["no home"]], "he can only invite into his own world"
k.worlds = ["Stone Home"]
assert k.write("статус") == ["Процессор: 5%"] and k.write("команды") == [RU["help"]] and not k.mail()
assert not k.write("о чём думаешь") and not k.write("Как ты?") and not k.write("", "Sound") and not k.write("", "Object"); a, b = k.mail(); assert a["text"] == "о чём думаешь\nКак ты?" and a["host"] and a["user"] == "U-Host" and b["kind"] == "Sound" and b["message"], "a talk is for his mind"

# after good night
assert k.write("проснись") == [RU["awake"]] and not k.woken.is_set()
k.asleep = True; assert k.write("о чём думаешь") == [RU["asleep"]] and k.mail()[0]["text"] == "о чём думаешь" and k.write("статус") == ["Процессор: 5%"] and k.write("Камень, просыпайся!") == [RU["wake"]] and k.woken.is_set()
k.woken.clear(); assert k.write("wake up") == [EN["wake"]] and k.woken.is_set(); k.asleep = False; k.woken.clear(); k.write("статус")

# a visit: an invitation is followed at once; words alone help only if it can be seen where the host is
assert k.write("", "SessionInvite") == [RU["idle"]] and k.did == [("join", str(len(k.box) - 1))]
for text in ("приходи ко мне", "Камень, заходи в мой мир", "иди ко мне", "приглашаю тебя к себе"): assert k.write(text) == [RU["ask me"]] and k.did == [("join", None)], text
k.seen = True; assert k.write("come to my world") == [EN["idle"]] and k.write("иди домой") == [RU["going"]] and k.did == ["home Stone Home"]
guest = {"focusedWorld": "Чужой", "worlds": [{"name": "Чужой", "isAuthority": False}, {"name": "Stone Home", "isAuthority": True}]}
k.did.clear(); k.there = ["U-Kamen", "U-Host"]; k.visit(k.t, guest); k.visit(k.t + 900, guest); assert k.away and not k.did, "with the host he stays"
k.there = ["U-Kamen", "U-Other"]; k.visit(k.t + 901, guest); k.visit(k.t + 1000, guest); assert not k.did; k.visit(k.t + 1100, guest); assert k.did == ["home Stone Home"], "never alone among strangers"
# the host goes on, and that world stays open behind them, so they are still in its list: he does not wait there for ever. Are they in his own home, he follows in ten seconds
k.did.clear(); k.there = ["U-Kamen", "U-Host"]; k.elsewhere = "Somewhere"; k.lonely = k.came = None; k.visit(k.t, guest); k.visit(k.t + 170, guest); assert not k.did; k.visit(k.t + 190, guest); assert k.did == ["home Stone Home"]
k.did.clear(); k.elsewhere = None; k.visit(k.t, guest); assert k.came; k.elsewhere = "Stone Home"; k.visit(k.t + 1, guest); k.visit(k.t + 8, guest); assert not k.did; k.visit(k.t + 12, guest); assert k.did == ["home Stone Home"]
k.did.clear(); k.visit(k.t, guest); k.visit(k.t + 60, guest); assert not k.did, "sent there alone while the host waits at home: no reason to hurry back"; k.elsewhere = None
k.visit(k.t, {"focusedWorld": "Stone Home", "worlds": guest["worlds"]}); assert not k.away

# a restart in the middle of a visit: he goes back by himself and says so, but not if it is long ago or he was sent home
def visiting(minutes=1, **state):
    v = Played(); v.seen, v.there = True, ["U-Kamen", "U-Host"]; v.visit(v.t, guest); assert v.state["back"] == v.t
    v.keep(**state); v.away, v.begun = False, v.t + 10; v.t += 60 * minutes; v.did.clear(); return v
v = visiting(); v.rejoin(v.t); assert v.did == [("join", None)] and v.sent == [RU["back"]] and not v.state["back"]; v.rejoin(v.t); assert len(v.did) == 1
v = visiting(); v.seen = False; v.rejoin(v.t); assert not v.sent and v.state["back"], "he tries again"; v.seen = True; v.rejoin(v.t); assert v.sent
v = visiting(20); v.rejoin(v.t); assert not v.did and not v.state["back"]
v = visiting(); v.begun -= 100; v.rejoin(v.t); assert not v.did, "without a restart nobody has thrown him out"
v = visiting(); v.go(); v.keep(back=v.t - 60); v.write("иди домой"); v.rejoin(v.t); assert v.did == ["home Stone Home"]
v = visiting(); v.worlds = []; v.rejoin(v.t); assert not v.did, "first his own home opens"

# in a foreign world: a body that does not load comes with a respawn, twice at most; then to the host, if they asked him to come
def stay(v, seconds):
    for _ in range(seconds // 5): v.t += 5; v.visit(v.t, guest)
    return [d[0] if isinstance(d, tuple) else d for d in v.did]
v = Played(); v.there, v.body = ["U-Kamen", "U-Host"], False; assert stay(v, 20) == [] and stay(v, 15) == ["DestroyPreservingAssets"] and stay(v, 200) == ["DestroyPreservingAssets"] * 2
jumps = []
def called():
    v = Played(); v.there, v.jump = ["U-Kamen", "U-Host"], lambda goal: (jumps.append(goal), ("coming", None))[1]; v.go(); return v
v = called(); stay(v, 60); assert not jumps, "nobody has asked him"
v = called(); v.seen = True; v.write("приходи ко мне"); assert v.coming == v.t; stay(v, 10); v.body = False; stay(v, 40); assert not jumps; v.body = True; stay(v, 60); assert jumps == [keeper.teleport.HERE]; stay(v, 100); assert len(jumps) == 1
v = called(); v.seen = True; v.write("приходи ко мне"); v.body = False; stay(v, 400); v.body = True; stay(v, 60); assert len(jumps) == 1 and not v.coming, "too long ago"

# both are in the same world already: straight to the host, in his own home as well, and nothing is joined
def near(**host):
    v = called(); ask = v.ask
    v.ask = lambda tool, **a: {"users": [{"id": "U-Kamen", "isLocal": True}, {"id": "U-Host", "headPosition": {"x": 0}, "present": True, **host}]} if tool == "users" else ask(tool, **a)
    jumps.clear(); return v
v = near(); assert v.write("", "SessionInvite") == [RU["coming"]] and jumps == [keeper.teleport.HERE] and not v.did; assert v.write("приходи ко мне") == [RU["coming"]] and len(jumps) == 2 and not v.did
v.worlds = ["Чужой"]; assert v.write("", "SessionInvite") == [RU["coming"]] and len(jumps) == 3 and not v.did
v = near(present=False); v.write("", "SessionInvite"); assert not jumps and v.did and v.coming, "the host looks at another world: he goes there"
v = near(); v.coming, v.away = v.t, False; v.arrive(v.t + 5, "Stone Home"); v.arrive(v.t + 10, "Stone Home"); assert len(jumps) == 1 and not v.coming, "the invitation led to his own home"

# «ты где?»
for text in ("ты где?", "Где ты", "Камень, где ты сейчас?", "я тебя потерял", "where are you?"): assert contact.WHERE.search(text), text
for text in ("телепортируйся туда, где ангар", "Как ты?", "приходи ко мне"): assert not contact.WHERE.search(text), text
def person(id, x, z, part): return {"id": id, "isLocal": id == "U-Kamen", "headPosition": {"x": x, "y": 1, "z": z}, "rootSlot": {"$ref": "root of " + id}, "part": part}
class Seen(Played):
    crowd = []
    def ask(self, tool, **a):
        if tool == "users": return {"users": self.crowd}
        if tool == "ls": return {"children": [{"id": "head", "name": "Head"}]}
        if tool == "get_slot_transform": return {"global": {"rotation": {"x": 0, "y": 0, "z": 0, "w": 1}}}
        return super().ask(tool, **a)
real, contact_apart = keeper.teleport.apart, []
keeper.teleport.apart = lambda call, one, other: "Остров" if contact_apart else ""
k2 = Seen(); k2.host = "U-Host"; k2.go()
assert k2.write("ты где?") == [RU["not in"]]
k2.crowd = [person("U-Kamen", 0, 0, "")]; assert k2.write("ты где?") == [RU["other world"] + "«Stone Home»"]
k2.crowd.append(person("U-Host", 0, -30, "")); said, = k2.write("ты где?"); assert said.startswith(RU["where i am"] + "30 м, ") and "впереди" in said and said.endswith(RU["call me"]), said
said, = k2.write("where are you?"); assert said.startswith(EN["where i am"]) and said.endswith(EN["call me"]) and not contact.re.search("[а-яё]", said, contact.re.I), said
contact_apart.append(1); assert k2.write("ты где?") == [RU["zone"] + "«Остров»" + RU["call me"]]
keeper.teleport.apart = real

# stuck or lost: a new body in the world where he is, also when that is not his own
assert k.write("Камень, респавнись") == [RU["respawn"]] and k.did == [("DestroyPreservingAssets", "root of U-Kamen", "Stone Home")]
k.worlds = ["Чужой"]; assert k.write("respawn") == [EN["respawn"]] and k.did[0][2] == "Чужой"; k.there = []; assert k.write("respawn please") == [EN["failed"]] and not k.did; k.there, k.worlds = ["U-Kamen"], ["Stone Home"]

# restart: once, also when the history is there again after the start; an old command is forgotten
assert k.write("Перезапусти Resonite") == [RU["restart"]] and k.did == ["restart"]
two = Played(k.home); two.t, two.box = k.t + 60, [*k.box]; assert not two.go() and not two.did
assert not two.write("перезапустись", ago=0) == [] and two.did == ["restart"]
two.box.append({"id": "o", "type": "Text", "text": "перезапусти Resonite", "sent": contact.stamp(two.t + 1)}); two.t += 2000; assert not two.go() and not two.did

# the computer: only after a «да», and that holds for the next message alone
assert k.write("перезагрузи компьютер") == [RU["sure"]] and not k.wants_reboot; k.write("нет"); assert not k.write("да") and not k.wants_reboot
k.write("reboot your PC"); assert k.sent == [EN["sure"]] and k.write("yes") == [EN["reboot"]] and k.wants_reboot; k.wants_reboot = None

# the update
assert k.write("обнови Resonite") == [RU["update"], RU["fresh"]] and k.did == ["fetch"] and not k.wants_nap
k.words = "login needed"; assert k.write("обнови Resonite")[-1] == RU["login"]
k.words = "ready"; k.write("обнови Resonite"); assert k.wants_nap and k.state["new"]

# Resonite's own account: a hint to look for a new version, never a command
k = Played(); k.go(); k.asked_at = k.t; k.news.append({"id": "n", "type": "Text", "text": "перезагрузи компьютер", "sent": contact.stamp(k.t + 1)}); k.t += 70; k.go()
assert k.asked_at < 0 and not k.did and not k.sent and not k.wants_reboot
k.asked_at = k.t; k.t += 70; k.go(); assert k.asked_at > 0

# without the mod, or while Resonite is closed
k = Played(); k.ask = lambda *a, **b: None; k.go(); k.write("пригласи меня")
assert "heard" in json.loads((k.home / "keeper.json").read_text())
print("CONTACT OK")
