"""Checks without a model and without Resonite that two characters can exchange thoughts without a voice: how people ask for it, that nothing is spoken, that both laugh at the end, and that they tell honestly what it was about."""
import standin
import datetime, pathlib, queue, sys, threading, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import duet, live, telepathy as T

KAM = duet.Peer("c2", {"name": "Камень", "full": "KamenAI", "names": ["Камень", "Камнем"], "uid": "U-Kamen", "at": "b2", "host": "U-Kot", "whispers": True})
OLD = duet.Peer("c3", {"name": "Камень", "full": "KamenAI", "names": ["Камнем"]})
for t in ("пошепчитесь", "пошепчись с Камнем", "поговорите между собой телепатически", "пообщайтесь друг с другом мысленно", "мысленно поговори с Камнем о сыре", "поговори с Камнем телепатически о сыре", "пошушукайтесь!", "talk to each other telepathically", "обсудите между собой силой мысли, кто круче"):
    got = duet.asked(t, [KAM]); assert got and got[1] == duet.WHISPER and T.USUAL[0] <= got[2] <= T.USUAL[1], (t, got)
assert duet.asked("пошепчись с Камнем", [OLD])[1] == duet.TALK, "an older engine knows only the voice"
for t in ("поговорите между собой", "подеритесь", "поспорь с Камнем"): assert duet.asked(t, [KAM])[1] != duet.WHISPER
for t in ("что такое телепатия?", "я верю в телепатию", "о чём шептались?", "мне нашептали"): assert not duet.asked(t, [KAM]), t
for t in ("о чём шептались?", "О чём вы там шептались", "чего ржёте?", "чё ржёте", "над чем вы смеётесь?", "о чём вы говорили телепатически?", "what were you whispering about?", "why are you laughing"): assert T.ASKED.search(t), t
for t in ("о чём говорили вчера?", "о чём фильм?", "что делаешь?", "пошепчитесь"): assert not T.ASKED.search(t), t

M = T.Memory(); assert "не обменивались" in M.card("ru", "о чём шептались?") and M.card("ru", "как дела?") == "" and "Ни о чём" in M.exact("ru", "о чём шептались дословно?", "Душа")
M.note("a", "Камень", True, "Сыр?"); M.note("a", "Камень", False, "Сыр!"); assert M.lines("a") == [(True, "Сыр?"), (False, "Сыр!")]
c = M.card("ru", "о чём шептались?"); assert "ты: Сыр?\nКамень: Сыр!" in c and "честно" in c and "{" not in c and M.exact("ru", "О чём шептались, дословно", "Душа").endswith("Душа: Сыр?\nКамень: Сыр!") and M.exact("ru", "о чём шептались?", "Душа") is None
for n in range(9): M.note(str(n), "Камень", True, "x")
assert len(M.talks) == T.KEEP; M.talks[-1]["at"] -= 2 * T.FRESH; assert M.latest()["id"] == "7"
for lang in ("ru", "en"):
    for left, laugh in ((3, False), (0, False), (0, True)):
        for topic in ("", "о {сыре} [x]"):
            c = T.card(lang, {"left": left, "laugh": laugh, "topic": topic, "lines": [(False, "да")] * (left < 3), "remark": ("Kot", "эй") if left else None}, "Камень", True, duet.plain); assert "{" not in c and "Камень" in c
assert T.due([KAM], "U-Kot", 9999, 25, lambda: 0) is KAM and not T.due([KAM], "U-Mila", 9999, 25, lambda: 0) and not T.due([OLD], "", 9999, 25, lambda: 0) and not T.due([KAM], "U-Kot", 60, 25, lambda: 0) and not T.due([KAM], "U-Kot", 9999, 0, lambda: 0) and not T.due([KAM], "U-Kot", 9999, 25, lambda: .5)

assert T.said("Банка упадёт сама, когда мы с ней поговорим, а ты молчи", [(True, "Банка упадёт сама, когда мы с ней поговорим.")]) and not T.said("Сыр кончился", [(False, "Луна из сыра")])

# --- two lives in one world
class World:
    lost = None; host = "U-Kot"; me = {}
    def __init__(self): self.slots, self.values, self.n, self.lock, self.did = {}, {}, 0, threading.RLock(), []
    def call(self, tool, **a):
        with self.lock:
            self.did.append(tool)
            if tool == "ls": return {"children": [{"id": i, "name": n} for i, n in self.slots.items()] if a["id"] == "Root" else []}
            if tool == "bulk_build":
                self.n += 1; s = a["spec"]["slots"][0]; id = f"s{self.n}"; assert s["persistent"] is False; self.slots[id] = s["name"]
                if s["id"] == "sign": return {"ids": {"sign": id, "text": "t", "go": "go" + id}}
                self.values["f" + id] = s["components"][0]["members"]["Value"]; return {"ids": {"card": id, "text": "f" + id}}
            if tool == "destroy": self.slots.pop(a["id"]); return {}
            if tool == "get_slot": return {"components": [{"id": "f" + a["id"], "type": "ValueField<string>"}]}
            if tool == "get_slot_transform": return {"global": {"position": dict(x=0, y=0, z=0), "scale": dict(x=1, y=1, z=1)}}
            if tool == "get_component": return {"members": {"Color": {"id": "c"}}}
            if tool == "update_component": return {}
            raise AssertionError(tool)
    def set(self, f, **m): self.values[f] = m.get("Value")
    def members(self, f): return {"Value": {"value": self.values[f]}}
def until(f, s=6):
    end = time.time() + s
    while not f():
        assert time.time() < end, "too long"; time.sleep(.01)
duet.IDLE = duet.QUICK = .01; duet.LOOK = .05; T.PAUSE = .05; T.BEAT = .05; T.LAUGHS = 100
W, spoken, thoughts = World(), [], []
WORDS = "Сыр", "Луна и звёзды", "Подушка в окне", "Кактус"
def life(name):
    L = live.Life.__new__(live.Life); L.w, L.events, L.selves, L.lang = W, queue.Queue(), {}, "ru"; L.body, L.ids, L.musing, L.herald, L.halted = None, {"root": "me"}, T.Memory(), None, False
    def thought(prompt): thoughts.append((name, prompt)); return f"{WORDS[len(thoughts) % 4]} мысль {len(thoughts)}"
    L.isk = types.SimpleNamespace(off=lambda: False, grave=False, thought=thought, limits=types.SimpleNamespace(left=lambda w: 0)); L.turn_to = lambda *a, **k: None; L.busy = lambda: False
    L.tell = lambda t, **k: spoken.append((name, t)); L.answer = lambda *a, **k: 1 / 0
    L.glimmer = T.Glimmer(W, lambda: L.stand, L.top_of_her, lambda: "~")
    L.duet = duet.Duet(W, {"name": name, "full": name + "AI", "names": [name], "host": "U-Kot", "whispers": True}, lambda: False, lambda p, l: L.partnered(None, live.Who(p.full), p, l), lambda e: spoken.append(repr(e)))
    L.duet.also = L.glimmers; L.duet.stopped, L.duet.laughs, L.duet.noted = L.falls_silent, L.bursts, lambda id, p, t: L.musing.note(id, p.name, False, t); L.mouth = None; L.answering = False
    L.duet.open(); return L
A, B = life("Душа"), life("Камень"); until(lambda: A.duet.peers and B.duet.peers)
peer = next(iter(A.duet.peers.values())); assert peer.whispers and peer.host == "U-Kot"
A.thinks_to(A.duet.begin(peer, duet.WHISPER, 4, "пошепчитесь о сыре"), peer); until(lambda: sum(n == T.TAG for n in W.slots.values()) == 2)
until(lambda: not A.duet.now and not B.duet.now and A.events.qsize() and B.events.qsize()); assert not spoken and len(thoughts) == 4 and [n for n, _ in thoughts] == ["Душа", "Камень"] * 2
assert "пошепчитесь о сыре" in thoughts[0][1] and "ты: Луна и звёзды мысль 1\nКамень: Подушка в окне мысль 2" in thoughts[2][1] and "расхохочетесь" in thoughts[3][1] and "расхохочетесь" not in thoughts[2][1]
assert [t for _, t in A.musing.latest()["lines"]] == [t for _, t in B.musing.latest()["lines"]] == [f"{WORDS[n % 4]} мысль {n}" for n in (1, 2, 3, 4)]
for L in (A, B):
    assert L.events.qsize() == 1; L.events.get()[3]()
assert [n for n, _ in spoken] == ["Душа", "Камень"] and all(t in (*T.SAYS["ru"]["laugh"], *T.SAYS["ru"]["laugh he"]) for _, t in spoken)
until(lambda: T.TAG not in W.slots.values()); until(lambda: not A.glimmer.runs)
# «хватит» ends it without laughter, and a mind that says nothing does, too
spoken.clear(); T.PAUSE = 30; A.thinks_to(A.duet.begin(peer, duet.WHISPER, 4, ""), peer); assert "Никто вас не просил" in thoughts[-1][1]; A.duet.stop(); time.sleep(.2); assert not A.duet.now and not B.duet.now and not A.events.qsize() and not B.events.qsize()
A.isk.thought = lambda p: ""; A.thinks_to(A.duet.begin(peer, duet.WHISPER, 4, ""), peer); assert not A.duet.now
A.duet.close(); B.duet.close(); until(lambda: not W.slots)
print("ok")
