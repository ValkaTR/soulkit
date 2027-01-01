"""Checks when she counts as alone with somebody, and that she stops when others come near. No model and no Resonite needed."""
import standin
import datetime, json, pathlib, queue, sys, tempfile, threading, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import live, mouth, pages

home = pathlib.Path(tempfile.mkdtemp())
at = lambda x, z=0: {"x": x, "y": 1, "z": z}
user = lambda name, x=None, **k: {"name": name, "id": "U-" + name, "isHost": False, "isLocal": False, "present": True, "rootSlot": {"$ref": name}, **({"headPosition": at(x)} if x is not None else {}), **k}
SERVER = {"name": "server", "id": "U-S", "isHost": True, "isLocal": False, "present": False}


class World:
    def __init__(self): self.users, self.reach, self.did, self.text, self.views = [], None, [], {}, {}
    def call(self, tool, **a):
        self.did.append((tool, a))
        if tool == "users":
            if self.users is None: raise live.Gone("?")
            return {"users": self.users}
        if tool == "get_slot": return {"children": [{"name": "Head", "id": "h"}, {"name": "View", "id": "view " + a["id"]}] if a["id"] != "Half" else []}
        if tool == "get_slot_transform":  # the view is where the head is, unless it was moved
            name = a["id"].removeprefix("view ")
            return {"global": {"position": self.views.get(name) or next((u["headPosition"] for u in self.users if u["name"] == name and "headPosition" in u), at(0)), "rotation": {}}}
        if tool == "run_batch":
            for o in a["ops"]:
                m = o["args"]["members"]
                if "MaxDistance" in m: self.reach = m["MaxDistance"]
                else: self.text[o["args"]["id"]] = m["Content"]
        if tool == "reflect_get": return {"value": True}
        return {}
    def set(self, *a, **k): pass


w = World(); L = live.Life.__new__(live.Life)
L.w, L.ids, L.body, L.mouth = w, {"root": "root", **{f"sound{k}": f"s{k}" for k in range(live.mouth.PLAYERS)}}, None, None
L.isk = types.SimpleNamespace(can=lambda name: True, has=lambda name: False, rouse=lambda *a: None, cfg={}, home=home, secrets_near=True, talk=[], easel=None, stories=types.SimpleNamespace(leads=lambda *a: False, inside=lambda *a: False), school=types.SimpleNamespace(note=lambda *a: "", on=lambda *a: False), radio=types.SimpleNamespace(note=lambda *a: "", exam=types.SimpleNamespace(on=lambda *a: False)))
L.views, L.reach, L.whispering, L.hushed, L.quiet, L.answering, L.quiet_at = {}, live.VOICE, None, False, threading.RLock(), False, 0
L.pages = pages.Pages(w, "text", "number", "back", "forth", "close")
def distance(m): (home / "config.json").write_text(json.dumps({"private_distance": m}))
H, K = live.Who("Valka", "U-Valka", True), live.Who("Kot", "U-Kot")
VALKA = user("Valka", 1, isLocal=True)

# who counts, and how far
w.users = [SERVER, VALKA, user("Kot", 2)]
distance(10); assert L.alone(K) and not L.alone(H)
w.users[2] = user("Kot", 10.5); assert L.alone(H)
w.users[2] = user("Kot", 9.5); assert not L.alone(H)
w.users.append(user("Mila", 30)); w.users[2] = user("Kot", 20); assert L.alone(H) and L.alone(K)
w.users[3] = user("Mila", 3); assert not L.alone(H) and not L.alone(K)
w.users[3] = user("Mila"); assert not L.alone(H)  # still loading
w.users[3] = user("Mila", 30, present=False); assert L.alone(H); w.users[3] = user("Mila", 5, present=False); assert not L.alone(H)  # away from the keyboard is still here
w.users = None; assert not L.alone(H)

# third person: the body is far, the eyes and ears are here
w.users = [SERVER, VALKA, user("Kot", 40)]; assert L.alone(H); w.views["Kot"] = at(4); assert not L.alone(H) and L.alone(K); w.views["Kot"] = at(35); assert L.alone(H); w.views.clear()
w.users[2] = user("Half", 40); assert not L.alone(H)  # not all of them is there yet

# read anew each time; anything strange means the whole world
w.users = [SERVER, VALKA, user("Kot", 20)]
distance(30); assert not L.alone(H); distance(15); assert L.alone(H)
for m in (0, None, "10", True, -5, float("nan"), float("inf")): distance(m); assert not L.alone(H), m
(home / "config.json").write_text('{"private_dist'); assert not L.alone(H)
w.users = [SERVER, VALKA]; assert L.alone(H)

# her voice does not carry to those farther off
distance(10); w.users = [SERVER, VALKA, user("Kot", 20)]
assert L.whisper(H) and w.reach == 10 and L.whispering is H
w.users[2] = user("Kot", 5); assert not L.whisper(H) and w.reach == live.VOICE and L.whispering is None
w.users = [SERVER, VALKA]; assert L.whisper(H) and w.reach == live.VOICE
distance(100); w.users = [SERVER, VALKA, user("Kot", 200)]; assert L.whisper(H) and w.reach == live.VOICE; distance(10)

# her panel shows everybody what was sent, but not a secret while somebody is near
L.isk.same = lambda a, b: a.uid == b.uid
w.users = [SERVER, VALKA, user("Kot", 5)]; assert L.may_show(H, "привет") and not L.may_show(H, "по секрету: боюсь высоты")
L.isk.talk = [{"who": H, "secret": True}]; assert not L.may_show(H, "и темноты") and L.may_show(K, "привет")  # it is still the same secret
w.users[2] = user("Kot", 20); assert L.may_show(H, "и темноты"); L.isk.talk = []


# somebody comes in the middle of an answer
class Voice:
    busy, dead = 0, False
    def __init__(self): self.said, self.hushes = [], 0
    def say(self, s, keep=False, epic=False): self.said.append(s); self.busy = 1
    def hush(self): self.hushes += 1; self.busy = 0


def talk(secret_near, private, come):
    """come: after which piece of the answer somebody appears; 9: while she is still saying it."""
    w.users, L.mouth, L.isk.secrets_near = [SERVER, VALKA], Voice(), secret_near
    L.pages.clear(); L.pages.add("старый ответ")
    def pieces(said, who, signs, shot, voice, *more):
        L.whisper(who)
        for n, p in enumerate(("Под маяком. ", "Зарыт сундук. ", "Там карта. ")):
            yield p
            if n == come:
                w.users = [SERVER, VALKA, user("Kot", 3)]; check()
        L.isk.talk = [{"private": private, "secret": False}]
    def check():
        if (who := L.whispering) and not L.alone(who): L.interrupted()
        L.pages.guard(L.alone)
    L.isk.people = types.SimpleNamespace(zones={}, zone=lambda k: None, label=lambda who: "x", names=lambda who: [], key=lambda who: "k"); L.isk.reminders = types.SimpleNamespace(wanted=lambda *a: False); L.isk.sulks = types.SimpleNamespace(active=lambda k: None); L.isk.watch = types.SimpleNamespace(drop=lambda: None, go=lambda *a: False); L.isk.joy = types.SimpleNamespace(card=lambda t: ""); L.isk.wiki = types.SimpleNamespace(card=lambda t: "", begin=lambda: None); L.isk.web = types.SimpleNamespace(begin=lambda: None); L.pieces = pieces
    L.isk.lab = types.SimpleNamespace(take=lambda: None); L.turn_to = lambda who: None; L.box = types.SimpleNamespace(choose=lambda t: None, tunes={}); L.music = None
    L.answer(datetime.datetime.now(), H, "где сундук?")
    if come == 9:
        w.users = [SERVER, VALKA, user("Kot", 3)]; check()
    return w.text["text"], " ".join(L.mouth.said), L.mouth.hushes, [p["text"] for p in L.pages.pages]


text, said, hushed, kept = talk(True, True, 0); assert "Тсс" in text and "сундук" not in text + said + str(kept) and hushed == 1 and kept[0] == "старый ответ"
text, said, hushed, kept = talk(True, True, 9); assert "Тсс" in text and hushed == 1 and "сундук" not in str(kept) and kept[0] == "старый ответ"
text, said, hushed, kept = talk(True, False, 9); assert "карта" in text and not hushed  # it touched no secret after all
text, said, hushed, kept = talk(False, False, 0); assert "карта" in text + said and not hushed  # ordinary talk goes on
text, said, hushed, kept = talk(True, True, None); assert "карта" in text and not hushed

# the voice itself: stops the sound, forgets the rest, and speaks again afterwards
m = mouth.Mouth.__new__(mouth.Mouth); m.words = {}; moved = []
m.w, m.ids, m.moves = w, {f"{k}{n}": f"{k}{n}" for k in ("clip", "player") for n in range(live.mouth.PLAYERS)}, lambda on, player=None: moved.append(on); m.out = mouth.Players(m.w, m.ids)
m.todo, m.ready, m.busy, m.turn, m.dead, m.talk, m.lock, m.known = queue.Queue(), queue.Queue(), 0, 0, False, 0, threading.Lock(), {(s, False): (s, 5, 0) for s in ("раз", "два", "три")}; m.known["потом", False] = ("потом", .1, 0); m.rings, m.recent, m.cuts = {}, {}, {}
m.hand, m.closed, m.p = 0, False, types.SimpleNamespace(poll=lambda: None)
for work in (m.work, m.play): threading.Thread(target=work, daemon=True).start()
w.did.clear(); [m.say(s) for s in ("раз", "два", "три")]
played = lambda: [(a["method"], a["target"]) for t, a in w.did if t == "call_method"]; plays = lambda: [p for what, p in played() if what == "Play"]
end = time.time() + 5
while not plays() and time.time() < end: time.sleep(.01)
m.hush(); m.finish(3); p = plays()[0]; assert m.busy == 0 and plays() == [p] and ("Stop", p) in played()[played().index(("Play", p)):], (m.busy, played())
m.say("потом"); m.finish(3); assert m.busy == 0 and len(plays()) == 2, played()
print("ALONE OK")
