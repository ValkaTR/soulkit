"""Checks without a model and without Resonite that characters without people fall silent, and that what they say to each other is learned from nowhere."""
import standin
import json, pathlib, queue, random, sys, tempfile, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import afk, duet, live, mind, solitude as S

U = lambda id, state=None: {"id": id, "name": id, "isLocal": False, "state": state}
state = lambda u: u.get("state")
assert S.here([U("U-Kot")], {"U-Kamen"}, state) and not S.here([U("U-Kamen")], {"U-Kamen"}, state) and not S.here([], set(), state)
assert S.here([U("a", (afk.STILL, 9))], set(), state) and not any(S.here([U("a", (k, 9))], set(), state) for k in (afk.ELSEWHERE, afk.ASLEEP, afk.OFF)), "whoever watches without moving is here"
s = S.Solitude(random.Random(1)); assert s.look(True, 0) is None
got = [(t, x) for t in range(3, 9 * 3600, 3) if (x := s.look(False, t))]; assert [x for _, x in got] == ["left", "doze", "peep"] and got[0][0] - 3 == S.BANTER and got[1][0] - 3 == S.DOZE and S.PEEP[0] <= got[2][0] - 3 <= S.PEEP[1] + 3, got
assert s.dozes and s.look(True, 1e5) == "wake" and not s.dozes and s.look(True, 1e5) is None
assert s.look(False, 1e5) is None and s.look(True, 1e5 + 60) is None and s.look(False, 1e5 + 70) is None, "somebody was away for a moment"
s = S.Solitude(); assert s.look(False, 50) == "doze" and s.dozes, "woken in an empty world"
assert S.leads("A", ["B", "C"]) and S.leads("A", []) and sum(S.leads(str(n), [str(m) for m in range(100) if m != n]) for n in range(100)) == 1

# --- in her life
L = live.Life.__new__(live.Life); did = []; folk = [U("U-Kot"), U("U-Kamen")]
L.w = types.SimpleNamespace(call=lambda tool, **a: {"users": [{**u, "present": True, "headPosition": dict(x=1, y=1, z=0)} for u in folk]} if tool == "users" else {"global": {"position": dict(x=0, y=1, z=0)}}, lost=None)
L.isk = types.SimpleNamespace(can=lambda n: True, mind="ollama", grave=False, off=lambda: False, limits=types.SimpleNamespace(left=lambda w: 0)); L.lang, L.body, L.ids = "ru", None, {"root": "me"}
L.absences = types.SimpleNamespace(state=lambda id, mood="": None); L.sociable = lambda: True; L.events = queue.Queue(); L.partner = None
kam = duet.Peer("c", {"name": "Камень", "full": "Я", "uid": "U-Kamen", "host": "U-Kot"}); L.herald = types.SimpleNamespace(host="U-Kot", run=None)
L.duet = types.SimpleNamespace(peers={"c": kam}, now=None, stop=lambda: did.append("stop"), begin=lambda peer, k, n, topic: {"id": "x", "kind": k, "left": n - 1, "topic": topic})
L.tell = lambda t, **k: did.append(("says", t)); L.bubble = lambda t, **k: did.append(("shows", t)); L.eyelids = lambda shut: did.append(("lids", shut)); L.replies = lambda *a, **k: did.append("chats"); S.CHATS = 100
assert L.near().uid == "U-Kot" and not L.solitary() and not did
folk.pop(0); assert L.near() is None, "another character is no person"
def wait(s): L.alone_at = 0; L.lonely.since and setattr(L.lonely, "since", L.lonely.since - s); return L.solitary()
assert not wait(0) and not did and not wait(20) and did == ["chats"]; assert wait(200) and did[1] == "stop" and did[2][1] in S.SAYS["ru"]["night"] and did[3] == ("lids", True) and len(did) == 4
L.lonely.peeps = 0; assert wait(0) and did[-1][0] == "shows" and wait(0) and len(did) == 5
folk.append(U("U-Kot")); assert not wait(0) and did[-1] == ("lids", False)
d = live.Desk.__new__(live.Desk); assert d.solitary() is False

# --- in her memory
with tempfile.TemporaryDirectory() as t:
    i = mind.Soul.__new__(mind.Soul); i.home, i.cfg, i.duet = pathlib.Path(t), {"turns": 16}, False; i.keep = lambda: None
    T = lambda m, kin=False: {"at": "", "who": live.Who("Kot", "U-Kot"), "key": "U-Kot", "message": "[x] " + m, "answer": "да", "secret": False, "private": False, "alone": False, "aloud": False, "touched": False, "picture": None, **(mind.KIN if kin else {})}
    i.talk = [T("люблю сыр"), T("поспорьте"), *(T(f"чушь {n}", True) for n in range(20)), T("хватит")]
    assert [x["message"][4:] for x in i.unwritten()] == ["люблю сыр", "поспорьте", "хватит"] and len(i.day()[0]) == 3
    i.mind, i.heard, i.open_to, i.wrong = "ollama", (None, None), lambda who: False, lambda keys: []; i.people = types.SimpleNamespace(key=lambda w: "U-Kot", host_name="Kot")
    seen = lambda: " ".join(m["content"] for m in i.messages(live.Who("Kot", "U-Kot")))
    assert "люблю сыр" in seen() and "чушь 19" in seen() and "чушь 3" not in seen(), "chatter does not push out the words of people"
    i.duet = True; assert "люблю сыр" not in seen() and "чушь 16" in seen()
    i.log("said", text="x"); i.duet = False; i.log("said", text="y"); a, b = [json.loads(l) for l in next((i.home / "logs").iterdir()).read_text().splitlines()]; assert a["kin"] and "kin" not in b
print("ok")
