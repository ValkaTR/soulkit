"""Checks Claude's work without Claude and without Resonite: nothing happens before the yes, people and Soul stay untouched, everything can be taken back, and the money is counted."""
import standin
import json, pathlib, sys, tempfile, threading, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import board, hands, live, tongue

N = types.SimpleNamespace
class World:
    """Slots and components as the mod shows them."""
    def __init__(self):
        self.s, self.c, self.n, self.did = {}, {}, 0x100, []
        for i, name, up in (("ID2300", "Root", None), ("IDA1", "Island", "ID2300"), ("IDA2", "Lamp", "IDA1"), ("IDB1", "User Kot (IDF)", "IDA1"), ("IDB2", "Tail", "IDB1"), ("IDB3", "Soul Spirit", "ID2300")): self.slot(i, name, up)
        self.c["IDC1"] = {"slot": "IDA2", "type": "PBS_Metallic", "m": {"Smoothness": {"value": .5}, "Enabled": {"value": True}, "Mats": {"elements": [{"$ref": "IDX1"}]}, "Odd": {"weird": 1}}}
        self.c["IDC2"] = {"slot": "IDB2", "type": "MeshRenderer", "m": {}}
    def slot(self, i, name, up): self.s[i] = {"id": i, "name": name, "parent": up, "active": True, "tag": None, "position": {"x": 0, "y": 0, "z": 0}, "rotation": {"x": 0, "y": 0, "z": 0, "w": 1}, "scale": {"x": 1, "y": 1, "z": 1}}
    def id(self): self.n += 1; return f"ID{self.n:X}"
    def path(self, i): x = self.s[i]; return (self.path(x["parent"]) + "/" if x["parent"] else "") + x["name"]
    def tools(self): return [{"name": n, "description": "x", "inputSchema": {"type": "object", "properties": {"world": {}, "id": {}, "specPath": {}}}} for n in (*hands.LOOK, *hands.WORK, "eval", "import_file", "destroy_all")]
    def call(self, t, **a):
        self.did.append((t, a)); i = a.get("id"); i = "ID2300" if i == "Root" else i
        if i and i not in self.s and i not in self.c and not (t == "stat" and "F" in i[2:]) and not (t in ("update_component",) and i.startswith("IDU")): raise live.Gone(f"{t}: No element with RefID {i} in world")
        if t == "stat" and "F" in i[2:] and i.split("F")[0] in self.c: return {"id": i, "kind": "member", "owner": {"id": i.split("F")[0]}}
        if t == "stat": return {"id": i, "kind": "slot", "path": self.path(i)} if i in self.s else {"id": i, "kind": "component"}
        if t == "get_slot": return {**self.s[i], "components": [{"id": k, "type": c["type"]} for k, c in self.c.items() if c["slot"] == i], "children": [{"id": k, "name": v["name"]} for k, v in self.s.items() if v["parent"] == i]}
        if t == "ls": return {"children": [{"id": k, "name": v["name"]} for k, v in self.s.items() if v["parent"] == i]}
        if t == "get_component" and a.get("includeMemberIds"): return {"members": {k: {**v, "id": i + "F0"} for k, v in self.c[i]["m"].items()}}
        if t == "get_component": c = self.c[i]; return {"id": i, "type": c["type"], "enabled": c["m"].get("Enabled", {}).get("value", True), "slot": {"$ref": c["slot"]}, "members": c["m"]}
        if t == "add_slot": k = self.id(); self.slot(k, a.get("name", "Slot"), "ID2300" if a["parentId"] == "Root" else a["parentId"]); return {"$ref": k}
        if t == "attach_component": k = self.id(); self.c[k] = {"slot": a["slotId"], "type": a["type"], "m": {n: {"value": v} for n, v in a.get("members", {}).items()}}; return {"$ref": k}
        if t == "bulk_build":
            ids = {}
            for s in a["spec"]["slots"]:
                up = s.get("parent", ""); k = ids[s["id"]] = self.id(); self.slot(k, s.get("name", "?"), ids[up[1:]] if up.startswith("@") else up or a["parentId"])
                for c in s.get("components", ()): ids[c["id"]] = self.id(); self.c[ids[c["id"]]] = {"slot": k, "type": c["type"], "m": {n: {"value": v} for n, v in c.get("members", {}).items()}}
            return {"ids": ids}
        if t == "update_slot": self.s[i].update({k: v for k, v in a.items() if k != "id"}); return {}
        if t == "update_component" and i in self.c: self.c[i]["m"].update({k: {"value": v} for k, v in a["members"].items()}); return {}
        if t == "edit_list":
            if "values" in a: self.c[i]["m"][a["member"]] = {"elements": a["values"]}
            return {"results": [{"element": {"$string": f"Element: IDU{i[2:]}, Type: FrooxEngine.AI_GeneratedContent+UsageDetail, World"}}]}
        if t == "mv": self.s[i]["parent"] = a["parentId"]; return {}
        if t == "destroy":
            self.c.pop(i, None)
            if i in self.s:
                for k in [k for k, v in self.s.items() if v["parent"] == i]: self.call("destroy", id=k)
                self.s.pop(i); self.c = {k: v for k, v in self.c.items() if v["slot"] != i}
            return {}
        if t == "tree": return {"tree": "Island [IDA1]\n  Lamp [IDA2]\n  User Kot [IDB1]\n    Tail [IDB2]\n  Stone [IDA9]"}
        if t == "find_slots": return {"matches": [{"id": k, "path": self.path(k), "name": v["name"]} for k, v in self.s.items()]}
        if t == "find_components": return {"matches": [{"id": k} for k, c in self.c.items() if c["type"].endswith("Collider") and self.path(c["slot"]).startswith(self.path(a["rootId"]))]}
        if t == "get_slot_transform": x = self.s[i]; return {"global": {k: x[k] for k in ("position", "rotation", "scale")}}
        if t == "bounds": return {"bounds": {"center": self.s[i]["position"], "size": {"x": 1, "y": 2, "z": 3}, "min": self.s[i]["position"], "max": self.s[i]["position"]}, "children": [{"slot": {"$ref": k, "name": v["name"]}, "bounds": {"center": v["position"], "size": v["scale"]}} for k, v in self.s.items() if v["parent"] == i]}
        return {}
    look = lambda self: json.dumps([self.s, self.c], sort_keys=True)

HIDE = lambda: ["IDB1", "IDB3"]
w = World(); K = hands.Kit(w, HIDE, "Anthropic Claude AI (Opus 5.6 Medium)"); no = lambda r, *words: not r[1] and all(x in r[0] for x in words)

# --- before the yes he can only look; then only at what is his business
for t in hands.WORK: assert no(K.use(t, {"id": "IDA2"}, False), "not agreed"), t
assert not [x for x in w.did if x[0] in hands.WORK]
assert K.use("get_slot", {"id": "IDA2"}, False)[1] and no(K.use("get_slot", {"id": "IDB2"}, False), "belongs to a person") and no(K.use("get_component", {"id": "IDC2"}, True), "person") and no(K.use("get_slot", {"id": "IDB3"}, True), "Soul")
seen = K.use("tree", {"id": "IDA1"}, False)[0]; assert "Lamp" in seen and "Stone" in seen and "Kot" not in seen and "Tail" not in seen
seen = K.use("find_slots", {"namePattern": "."}, False)[0]; assert "Lamp" in seen and "Kot" not in seen and "Tail" not in seen and "Soul" not in seen
assert "Kot" not in K.map() and "Lamp [IDA2]" in K.map() and "Soul" not in K.map()
names = [t["name"] for t in K.schema()]; assert "eval" not in names and "import_file" not in names and "propose_plan" in names and not any("world" in t["input_schema"]["properties"] or "specPath" in t["input_schema"]["properties"] for t in K.schema()) and names == [t["name"] for t in K.schema()]

# --- building: all in his own slot with the tag
K.begin(); before = w.look(); K.start("a lamp"); root = K.root
tag = next(c for c in w.c.values() if c["type"] == hands.TAG); assert tag["slot"] == root and tag["m"]["Source"]["value"] == "Anthropic Claude AI (Opus 5.6 Medium)" and tag["m"]["TagScope"]["value"] == "ChildHierarchy"
r = json.loads(K.use("bulk_build", {"parentId": "Root", "spec": {"slots": [{"id": "a", "name": "Post", "components": [{"id": "t", "type": "TextRenderer"}, {"id": "m", "type": "MeshRenderer", "members": {"Mesh": "@q", "Materials": ["@t", "IDC1"], "Size": [1, 2]}}]}, {"id": "b", "parent": "@a"}]}}, True)[0])
assert w.s[r["ids"]["a"]]["parent"] == root and w.s[r["ids"]["b"]]["parent"] == r["ids"]["a"] and "text" in K.kinds and K.at == r["ids"]["a"]
assert w.c[r["ids"]["m"]]["m"] == {"Mesh": {"value": "@q"}, "Size": {"value": [1, 2]}, "Materials": {"elements": [{"$ref": r["ids"]["t"]}, {"$ref": "IDC1"}]}} and "memberErrors" not in r and r["listsFilled"] == 1  # lists are filled afterwards by the program
assert K.use("update_slot", {"id": r["ids"]["b"], "name": "Bulb"}, True)[1] and not any(x[0] == "update_slot" for x in K.back)  # his own things need no way back
# a field of his own thing may be driven, a field of ours not
r2 = json.loads(K.use("bulk_build", {"spec": {"slots": [{"id": "s", "components": [{"id": "g", "type": "Voronoi", "members": {"Offset": 0}}, {"id": "p", "type": "Panner1D", "members": {"_target": "@g.Offset"}}]}]}}, True)[0])
assert r2["fieldsLinked"] == 1 and w.c[r2["ids"]["p"]]["m"]["_target"]["value"] == {"$ref": r2["ids"]["g"] + "F0"} and "memberErrors" not in r2, r2
assert K.use("update_component", {"id": r2["ids"]["p"], "members": {"_target": {"$ref": r2["ids"]["g"] + "F0"}}}, True)[1] and no(K.use("update_component", {"id": r2["ids"]["p"], "members": {"_target": {"$ref": "IDC1F0"}}}, True), "made yourself") and no(K.use("update_component", {"id": r2["ids"]["p"], "members": {"_target": {"$ref": "IDC2F0"}}}, True), "person")
# elsewhere: noted before it is changed
assert K.use("update_slot", {"id": "IDA2", "name": "Red lamp", "active": False}, True)[1] and K.use("update_component", {"id": "IDC1", "members": {"Smoothness": 1}}, True)[1] and K.use("edit_list", {"id": "IDC1", "member": "Mats", "values": []}, True)[1]
assert no(K.use("update_component", {"id": "IDC1", "members": {"Odd": 1}}, True), "put back") and K.use("mv", {"id": "IDA2", "parentId": r["ids"]["a"]}, True)[1] and w.s["IDA2"]["parent"] == r["ids"]["a"]
assert K.use("add_slot", {"parentId": "IDA1", "name": "On the island"}, True)[1] and sum(c["type"] == hands.TAG for c in w.c.values()) == 2  # outside his slot it gets a tag of its own
assert K.use("destroy", {"id": "IDA2"}, True)[1] and w.s["IDA2"]["active"] is False and "IDA2" in w.s  # hidden, not gone, though it is under his slot now
for t, a in (("destroy", {"id": "ID2300"}), ("destroy", {"id": root}), ("update_slot", {"id": "IDB1", "active": False}), ("mv", {"id": "IDA2", "parentId": "IDB1"}), ("bulk_build", {"spec": {"slots": [{"id": "x", "parent": "IDB2"}]}}), ("flux_connect", {"nodeId": "IDC1", "port": "x"}), ("flux_build", {"parentSlotId": "IDA1"}),
             ("attach_component", {"slotId": root, "type": hands.TAG}), ("attach_component", {"slotId": root, "type": "StaticTexture2D", "members": {"URL": "file:///home/x"}}), ("bulk_build", {"spec": {"slots": [{"id": "x", "components": [{"id": "y", "type": "Z", "members": {"URL": "C:\\x"}}]}]}}), ("eval", {"code": "1"})):
    n = len([x for x in w.did if x[0] in hands.WORK]); assert not K.use(t, a, True)[1] and n == len([x for x in w.did if x[0] in hands.WORK]), t
assert no(K.use("destroy", {"id": r["ids"]["a"]}, True), "was here before") and no(K.use("update_slot", {"id": "IDA1", "active": False}, True), "inside") and no(K.use("mv", {"id": "IDA1", "parentId": root}, True), "inside") and no(K.use("destroy", {"id": "IDA1"}, True), "inside") and w.s["IDA1"]["active"]
assert K.use("mv", {"id": r["ids"]["b"], "parentId": "IDA1"}, True)[1] and w.s[r["ids"]["b"]]["parent"] == "IDA1"  # his own, moved out of his slot: goes back too
K.describe("A lamp."); assert ("reflect_set", {"target": K.tags[0], "path": "SceneUsage.HighestUsageLevel.Value", "value": "Generation"}) in w.did and ("reflect_set", {"target": K.tags[0], "path": "TextUsage.HighestUsageLevel.Value", "value": "Generation"}) in w.did
assert K.undo() == 0, "something stayed"
assert w.look() == before, (w.look(), before)
# what he deleted goes for good only with the next job
K.begin(); K.start("x"); K.use("destroy", {"id": "IDA2"}, True); K.end(); assert root not in w.s and K.root not in w.s and "IDA2" in w.s; K.begin(); assert "IDA2" not in w.s and "IDC1" not in w.c

# --- a whole job, with a pretend Claude
class Claude:
    def __init__(self, *turns): self.turns, self.heard = list(turns), []; self.hold = threading.Event(); self.hold.set(); self.beta = N(messages=self)
    def stream(self, **k): self.hold.wait(5); self.heard.append(json.loads(json.dumps(k["messages"], default=str))); self.asked = k; return self
    def __enter__(self): return self
    def __exit__(self, *a): pass
    def __iter__(self): return iter((1, 2))
    @property
    def current_message_snapshot(self): return self.get_final_message()
    def get_final_message(self):
        t = self.turns[0] if len(self.turns) == 1 else self.turns.pop(0)
        return N(model="claude-opus-5-6", stop_reason="tool_use", usage=N(input_tokens=1000, output_tokens=1000, cache_read_input_tokens=100000, cache_creation_input_tokens=3000, cache_creation=N(ephemeral_1h_input_tokens=1000)), content=[N(type="tool_use", id=f"t{i}", name=n, input=a) for i, (n, a) in enumerate(t)])
ONE = (1000 * 4 + 2000 * 5 + 1000 * 8 + 100000 * .2 + 1000 * 20) / 1e6
assert abs(hands.cost("claude-opus-5-6", Claude([]).get_final_message().usage) - ONE) < 1e-9
plan = lambda t, **k: ("propose_plan", {"understood": t, "steps": ["Post", "Light"], "calls": 6, "possible": True, **k})
def until(f, s=5):
    end = time.time() + s
    while not f():
        assert time.time() < end, "too slow"; time.sleep(.01)
def start(claude, conf={}, host=False, **k):
    d = pathlib.Path(tempfile.mkdtemp()); (d / "p").write_text(json.dumps({"spent_usd": 1, "balance_usd": 20})); w = World()
    H = hands.Hands(w, HIDE, lambda n, u: conf.get(n, u), lambda j: None, claude, hands.Purse(d / "p"), d / "jobs"); H.start(); j = hands.Job("Kot", None if host else "U-Kot", host, "lamp", "поставь лампу", "ru"); assert H.ask(j) == ""; return w, H, j, d
post = ("bulk_build", {"spec": {"slots": [{"id": "a", "name": "Post"}]}})
C = Claude([post, plan("A lamp here")], [plan("A red lamp here")], [("step", {"number": 1}), post], [("finish", {"said": "There is a lamp.", "done": True})])
w, H, j, d = start(C); until(lambda: j.state == "asking"); first = w.look()
assert "Post" not in first and H.job is j and 0 < j.guess < 3 and j.guess_time > 5 and board.status(j) and "ждёт" in board.status(j)
C.hold.clear(); assert H.decide("сделай красную") and not H.decide(True); C.hold.set(); until(lambda: j.state == "asking" and j.plan["understood"] == "A red lamp here"); assert "сделай красную" in json.dumps(C.heard[-1], ensure_ascii=False) and w.look() == first
assert H.decide(True); until(lambda: j.over); assert j.state == "done" and "Post" in w.look() and j.said == "There is a lamp." and [x for x, _ in H.news] == ["plan", "plan", "begin", "end"]
assert "is_error" in json.dumps(C.heard[1]) and "not agreed" in json.dumps(C.heard[1]) and C.heard[-1][:len(C.heard[0])] == C.heard[0]  # what he has read is never changed afterwards
m = H.money(); assert abs(j.usd - 4 * ONE) < 1e-6 and abs(m["spent_usd"] - 1 - 4 * ONE) < 1e-4 and abs(m["balance_usd"] - 20 + 4 * ONE) < 1e-4
x = json.loads((d / "jobs").read_text()); assert x["state"] == "done" and x["changes"] == ["сделай красную"] and x["usd"] and x["guess"]
assert H.undo() == 0 and "Post" not in w.look() and H.undo() is None and j.taken_back and "Вернули" in board.result(j).replace("вернули", "Вернули")
# the host resets the sum by hand, and it stays reset
(d / "p").write_text(json.dumps({**m, "spent_usd": 0})); H.purse.charge(.5); assert H.money()["spent_usd"] == .5 and H.money()["balance_usd"] < 20
(d / "p").write_text("{broken"); assert H.money() == {} and (d / "p").read_text() == "{broken"
# no; nobody there; cannot be done; stop while he builds
w, H, j, d = start(Claude([plan("x")])); until(lambda: j.state == "asking"); H.decide(False); until(lambda: j.over); assert j.state == "refused" and "Claude:" not in w.look()
hands.WAIT = .05; w, H, j, d = start(Claude([plan("x")])); until(lambda: j.over); assert j.state == "expired"; hands.WAIT = 900
w, H, j, d = start(Claude([plan("I cannot make rain", possible=False)])); until(lambda: j.over); assert j.state == "failed" and board.result(j) == "I cannot make rain"
w, H, j, d = start(Claude([plan("x")], [post])); until(lambda: j.state == "asking"); H.decide(True); until(lambda: "Post" in w.look()); assert H.stop(); until(lambda: j.over); assert j.state == "stopped" and H.undo() == 0 and "Post" not in w.look()
# limits
w, H, j, d = start(Claude([plan("x")]), {"claude_guest_jobs": 1}); other = lambda host: hands.Job("Kot", "U-Kot", host, "t", "w", "ru"); assert H.ask(other(False)) == "guest" and H.ask(other(True)) == "" and [H.ask(other(True)) for _ in range(6)][-1] == "line"; H.closed = True; H.stop()
w, H, j, d = start(Claude([plan("x")])); until(lambda: j.state == "asking"); H.purse.charge(3); assert H.ask(other(True)) == "day"; H.close(); assert j.over

# --- the words on the board, in both languages
b = tongue.family("en").board
for m, yes in ((board, ("План Клода", "Всего потрачено", "Осталось", "Оценка")), (b, ("Claude's plan", "Spent in all", "Left", "Estimate"))):
    j = hands.Job("<b>Kot</b>", "U", False, "lamp", "w", "ru"); j.state, j.plan, j.guess, j.guess_time, j.planned = "asking", {"understood": "A <i>lamp", "steps": ["Post", "Light"]}, .345, 75, .1; t = "\n".join(m.words(j, {"spent_usd": 1.5, "balance_usd": 18.5}, True)); assert all(x in t for x in (*yes, "$1.50", "$18.50", "$0.44", "1. Post", "‹i›lamp")), t
    j.state, j.step, j.began = "building", 2, time.time(); t = m.words(j, {})[1]; assert "+ Post" in t and "› Light" in t and m.spoken("step", j) and m.spoken("plan", j)
    for s in ("done", "failed", "stopped", "refused", "expired", "waiting", "looking"): j.state = s; assert all(m.words(j, {})) and m.spoken("end", j)
assert [board.cents(x) for x in (.001, .02, .05, .21, 1.5)] == ["1 цент", "2 цента", "5 центов", "21 цент", "1.5 доллара"] and b.cents(.21) == "21 cents"

# --- Soul's side: whose buttons count, what she passes on, what she says
class Work:
    def __init__(self): self.did, self.news, self.job, self.no = [], [], None, ""
    def ask(self, j): self.did.append(j); return self.no
    def decide(self, a): self.did.append(a); return True
    def stop(self): self.did.append("stop")
    def undo(self): self.did.append("undo")
import queue
L = object.__new__(live.Life); L.hands, L.board, L.events, L.lang, L.said = Work(), N(changing=False, gone=None), queue.Queue(), "ru", []
L.isk = N(talk=[], keep=lambda: None); L.tell = lambda text, **k: L.said.append(text)
host, guest = live.Who("ValkaTR", None, True), live.Who("Kot", "U-Kot", False)
for k in board.BUTTONS: assert L.work(1, guest, k, "make it blue") is False
assert L.hands.did == [] and L.events.qsize() == len(board.BUTTONS) and not L.board.changing
assert L.work(1, host, board.YES, "x") is False and L.work(1, host, board.NO, "") is False and L.hands.did == [True, False]
assert L.work(1, host, board.EDIT, "make it blue") is True and L.hands.did[-1] == "make it blue" and L.work(1, host, board.EDIT, "") is False and L.board.changing
L.work(1, host, board.STOP, ""); assert L.hands.did[-1] == "stop"
L.hands.did, L.wish = [], "поставь лампу, пожалуйста"
assert L.order("лампа", guest, True) == board.WHY["secret"] and L.hands.did == [] and L.order(" ", guest, False).startswith("Ошибка")
assert L.order("лампа", guest, False) == board.TAKEN and L.order("лампа ещё", guest, False) == board.TAKEN and len(L.hands.did) == 1  # once for one request
j = L.hands.did[0]; assert (j.who, j.uid, j.host, j.task, j.words, j.lang) == ("Kot", "U-Kot", False, "лампа", "поставь лампу, пожалуйста", "ru")
for why in ("line", "day", "guest"): L.ordered, L.hands.no = None, why; assert L.order("x", guest, False) == board.WHY[why]
j.state, j.plan = "asking", {"understood": "Лампа", "steps": ["a", "b"]}; L.hands.news = [("plan", j)]; L.report(); assert len(L.said) == 1
j.state, j.began, j.said = "done", 1, "Лампа стоит."; L.hands.news = [("plan", j), ("begin", j), ("end", j)]; L.report(); assert len(L.said) == 2 and "Лампа стоит." in L.said[1] and "Клод строил" in L.isk.talk[0]["message"]
# --- as live.py starts it: her own functions, not stand-ins
import character
L = object.__new__(live.Life); L.w, L.isk, L.lang, L.body, L.ids = World(), N(home=pathlib.Path(tempfile.mkdtemp())), "ru", True, {"side": "IDB3"}
L.flesh = N(latin="Soul", stem="Soul"); plain = L.w.call
L.w.call = lambda t, **a: {"users": [{"name": "ValkaTR", "id": "U-V", "isLocal": True, "rootSlot": {"$ref": "IDB1"}}, {"name": "Kot", "id": "U-Kot", "isLocal": False}]} if t == "users" else plain(t, **a)
keep = hands.Hands, board.Board, live.wire, character.settings
board.Board, live.wire = lambda *a: N(pressable=lambda: []), lambda *a: None
character.settings = lambda home: {"claude_builds": True}
d = pathlib.Path(tempfile.mkdtemp()); started = lambda *a, **k: keep[0](*a, client=Claude([plan("x")]), purse=hands.Purse(d / "p"), file=d / "jobs", **k); started.ready = lambda: True; hands.Hands = started
L.start_claude(); assert L.hands and set(L.untouchable()) == {"IDB1", "IDB3"} and L.user(host)["id"] == "U-V" and L.user(guest)["id"] == "U-Kot"
L.wish = "кубик"; assert L.order("кубик", host, False) == board.TAKEN; until(lambda: L.hands.job and (L.hands.job.over or L.hands.job.state == "asking")); assert L.hands.job.state == "asking", L.hands.job.error; L.hands.close()
hands.Hands, board.Board, live.wire, character.settings = keep

# --- new things go into the host's workspace, in the half where the one who asks is standing; names of others stay here
import resowiki
w = World()
for i, name, up in (("IDD1", "user_list", "IDA1"), ("IDD2", "/ValkaTR/workspace", "IDD1"), ("IDD3", "/Kot/workspace", "IDD1"), ("IDD4", "User ValkaTR", "IDD2"), ("IDD5", "Radio", "IDD2"), ("IDE1", "user_list", "ID2300"), ("IDE2", "/ValkaTR/workspace", "IDE1"), ("IDE3", "/Lis/workspace", "IDE1"), ("IDE4", "User Lis", "IDE3")): w.slot(i, name, up)
plain2 = w.call; people = [{"name": "ValkaTR", "id": "U-V", "isLocal": True, "rootSlot": {"$ref": "IDD4"}}, {"name": "Lis", "id": "U-L", "isLocal": False, "rootSlot": {"$ref": "IDE4"}}]
w.call = lambda t, **a: {"users": people} if t == "users" else plain2(t, **a)
L.w = w; J = lambda who, uid, host: hands.Job(who, uid, host, "t", "w", "ru")
assert L.workspace(J("ValkaTR", None, True)) == ("IDD2", "ValkaTR") and L.workspace(J("Lis", "U-L", False)) == ("IDE2", "ValkaTR") and L.workspace(J("gone", "U-X", False)) == ("IDD2", "ValkaTR")
K = hands.Kit(w, lambda: ["IDD4", "IDE4"], "s"); K.host = "ValkaTR"; m = K.map(); K.hidden_ = lambda: ["IDD4", "IDE4", "IDB1"]; assert "/a guest/workspace [IDD3]" in m and "/ValkaTR/workspace [IDD2]" in m and "Kot" not in m and "Lis" not in m
assert "Kot" not in K.use("get_slot", {"id": "IDD3"}, False)[0] and "Radio" in K.standing("IDD2") and "User" not in K.standing("IDD2")
w.s["IDA2"]["name"] = "Kot's lamp"; t = K.map(); assert "a guest's lamp" in t and "Kot" not in t; w.s["IDA2"]["name"] = "Lamp"
before = w.look(); K.begin(); K.start("cube", "IDD2"); assert w.s[K.root]["parent"] == "IDD2" and K.mine(K.line(K.root)); r = K.use("add_slot", {"name": "Cube"}, True); assert r[1]
assert no(K.use("mv", {"id": K.root, "parentId": "Root"}, True)) and K.use("mv", {"id": K.root, "parentId": "IDA1"}, True)[1] and w.s[K.root]["parent"] == "IDA1" and len(K.tags) == 1  # to stay for good: the whole slot, tag and all
assert K.undo() == 0 and w.look() == before
people[:] = [{"name": "ValkaTR", "id": "U-V", "isLocal": True, "rootSlot": {"$ref": "IDB1"}}]; assert L.workspace(J("ValkaTR", None, True)) is None
# the host's rules go along with every job, and the wiki may be read before the yes
hands.RULES = pathlib.Path(tempfile.mkdtemp()) / "r.md"; hands.RULES.write_text("Keep the hub light."); C = Claude([plan("x")]); w2, H, j, d = start(C); until(lambda: j.state == "asking"); assert "Keep the hub light." in json.dumps(C.asked["system"]) and "Today is" in str(C.heard[0]); H.close()
hands.RULES.unlink(); C = Claude([plan("x")]); w2, H, j, d = start(C); until(lambda: j.state == "asking"); assert len(C.asked["system"]) == 2; H.close()
resowiki.ask = lambda **a: {"parse": {"title": "Component:Spinner", "text": "<h2>Usage</h2><script>x</script><table><tr><td>Speed</td><td>turns &amp; more</td></tr></table>"}} if a.get("page") == "Component:Spinner" else {"query": {"search": [{"title": "Component:Spinner"}]}} if a["action"] == "query" else {}
t, good = K.use("resonite_wiki", {"page": "Spinner"}, False); assert good and "Speed | turns & more" in t and "script" not in t and ">x" not in t and "Perhaps: Component:Spinner" in K.use("resonite_wiki", {"page": "turning things"}, False)[0]
def broken(**a): raise OSError("timed out")
resowiki.ask = broken; assert not K.use("resonite_wiki", {"page": "Spinner"}, False)[1]

# --- «сохрани его»: out of the workspace into the world, by the program alone; only the host may
import datetime
w = World(); w.slot("IDA0", "BaseStuff 2026-12-17", "ID2300"); w.slot("IDA5", "Space", "IDA0"); w.slot("IDA6", "user_manager/v1.1", "IDA5"); w.slot("IDD1", "user_list", "IDA6"); w.slot("IDD2", "/ValkaTR/workspace", "IDD1"); w.slot("IDD3", "/Kot/workspace", "IDD1"); w.slot("IDD4", "User ValkaTR", "IDD2"); w.slot("IDD7", "Claude: not his", "IDD3")
plain3 = w.call; people[:] = [{"name": "ValkaTR", "id": "U-V", "isLocal": True, "rootSlot": {"$ref": "IDD4"}}]; w.call = lambda t, **a: {"users": people} if t == "users" else {"matches": [m for m in plain3(t, **a)["matches"] if (m["name"].startswith("Claude: ") if "namePattern" in a else w.s[m["id"]]["tag"] in (hands.MADE, hands.HANDY))]} if t == "find_slots" else plain3(t, **a)
d = pathlib.Path(tempfile.mkdtemp()); L.w = w; H = hands.Hands(w, lambda: ["IDD4"], lambda n, u: u, L.user, Claude([]), hands.Purse(d / "p"), d / "j", home=L.workspace); L.hands = H; K = H.kit; H.world = "map"
L.wish = "а кто сделал Резонайт?"; assert L.order("лампа", host, False, "last") == board.NOT_KEPT["unasked"]; L.wish = "сохрани её"
assert L.order("лампа", guest, False, "last") == board.NOT_KEPT["host"] and L.order("лампа", host, False, "last") == board.NOT_KEPT["none"] and K.host == "ValkaTR"
made = []
for n in ("lamp", "a/cube", "bench"): K.begin(); K.start(n, "IDD2"); K.use("add_slot", {"name": n}, True); made.append(K.root)
H.job = J("ValkaTR", None, True); H.job.began, H.job.state, H.job.temporary = 1, "building", True; assert L.order("x", host, False, "last") == board.NOT_KEPT["busy"]
H.job.state = "done"; assert "до утра" in board.result(H.job)
t = L.order("скамейка", host, False, "last"); assert "bench" in t and "cube" not in t and H.job.saved and H.world == "" and "до утра" not in board.result(H.job) and "Сохранено" in board.result(H.job)
home = w.s[made[2]]["parent"]; assert w.s[home]["name"] == hands.BOX and w.s[home]["parent"] == "IDA5" and w.s["IDA0"]["name"] == f"BaseStuff {datetime.date.today()}" and w.s[made[0]]["parent"] == "IDD2"
t = L.order("всё", host, True, "all"); assert "lamp" in t and "cube" in t and {w.s[m]["parent"] for m in made} == {home} and w.s["IDD7"]["parent"] == "IDD3" and L.order("всё", host, False, "all") == board.NOT_KEPT["none"]
assert K.undo() == 0 and made[2] not in w.s and made[0] in w.s  # the last one can still be taken back
H.keep = lambda which, home: "broken"; assert L.order("x", host, False, "all") == board.NOT_KEPT["broken"]
H.keep = lambda which, home: L.said.append(which) or ["x"]; L.events, L.said = queue.Queue(), [""]; L.work(1, guest, board.SAVE, ""); L.work(1, host, board.SAVE, ""); until(lambda: L.said[-1] == "last"); assert [x for x in L.said if x == "last"] == ["last"]
r = hands.turned_back({"x": 0, "y": .5 ** .5, "z": 0, "w": .5 ** .5}, {"x": 1, "y": 2, "z": 0}); assert all(abs(r[k] - v) < 1e-9 for k, v in {"x": 0, "y": 2, "z": 1}.items()), r
# what he made can be carried away: it has a handle and a tag of its own, and is found again wherever it was dropped
has = lambda i: sorted(c["type"].split(".")[-1] for c in w.c.values() if c["slot"] == i); grab = lambda i: [c["m"].get("Enabled", {}).get("value", True) for c in w.c.values() if c["slot"] == i and c["type"].endswith("Grabbable")]
del H.keep; w.slot("IDD8", "Fox", "IDD3"); before = w.look(); K.begin(); K.start("things", "IDD2"); a1, a2 = (json.loads(K.use("add_slot", {"name": n}, True)[0])["$ref"] for n in ("chair", "ball")); w.s[a2]["rotation"] = {"x": 0, "y": .7, "z": 0, "w": .7}; K.use("attach_component", {"slotId": a2, "type": "FrooxEngine.Grabbable"}, True)
H.home = "IDD2"; j = H.job = J("ValkaTR", None, True); j.began, j.state = time.time(), "building"; H.finish(j, "done"); assert has(a1) == ["AI_GeneratedContent", "BoxCollider", "Grabbable"] and has(a2) == ["AI_GeneratedContent", "Grabbable", "SphereCollider"] and grab(a1) == [True] and w.s[a1]["tag"] == hands.MADE and K.things == [a1, a2] and j.temporary
w.s[a1]["parent"] = "IDD4"; assert L.order("x", host, False, "last") == board.NOT_KEPT["held"] and w.s[a1]["parent"] == "IDD4"
w.s[a1]["parent"] = "IDD3"; t = L.order("x", host, False, "last"); assert "chair" in t and "things" in t and j.saved and w.s[a1]["parent"] == home and w.s[K.root]["parent"] == home and grab(a1) == [False] and grab(a2) == [True] and w.s[a2]["tag"] == hands.HANDY and [c["m"]["ReparentOnRelease"]["value"] for c in w.c.values() if c["slot"] == a2 and c["type"].endswith("Grabbable")] == [True], (t, w.s[a1])  # the ball was given its handle on purpose
assert K.undo() == 0 and a1 not in w.s and a2 not in w.s and w.look() == before.replace("IDXX", "")
K.begin(); K.start("one", "IDD2"); a1 = json.loads(K.use("add_slot", {"name": "lone"}, True)[0])["$ref"]; K.hand_over(); w.s[a1]["parent"] = "ID2300"; L.hands.job.state = "done"; t = L.order("x", host, False, "all"); assert "lone" in t and w.s[a1]["parent"] == home and K.root not in w.s  # dropped at the root of the world; the empty slot goes
assert "Soul and her boards take up" in (lambda k: (k.refresh(), k.keeper("Soul"))[1])(hands.Kit(World(), lambda: ["IDB3"], "s"))
L.wish = "сохрани"
for t in ("сохрани его", "сохрани всё", "пусть стоит", "эту хрень оставляем навсегда", "закрепи", "не убирай", "закинь в мир", "save it", "let it stay", "make it permanent"): assert board.KEEPING.search(t), t
assert b.KEEPING.search("make it permanent") and b.KEEPING.search("Save it") and not b.KEEPING.search("who made it?")
for t in ("Фрукс чего баги не чинит?", "привет", "какая красивая лампа", "who made Resonite?"): assert not board.KEEPING.search(t), t
# the price on the button
assert [board.buy(x) for x in (.05, .2, .45, 1, 3)] == [f"Купить ({'$' * n})" for n in (1, 2, 3, 4, 5)] and b.buy(.2) == "Buy ($$)"
class Shown:
    call = lambda s, t, **a: ops.extend(a["ops"])
ops, B = [], object.__new__(board.Board); B.w, B.hands, B.changing, B.shown, B.gone, B.ids = Shown(), N(job=J("Kot", "U", False), money=lambda: {}, line=[]), False, {}, None, {**{f"k{k}": f"b{k}" for k in board.BUTTONS}, **{f"k{k}_t": f"t{k}" for k in board.BUTTONS}, **{x: x for x in ("top", "head_t", "body_t", "foot_t")}}
seen = lambda: {o["args"]["id"]: o["args"].get("active", (o["args"].get("members") or {}).get("Content")) for o in ops}
B.hands.job.state, B.hands.job.plan, B.hands.job.guess = "asking", {"understood": "x", "steps": ["a"]}, .4; B.draw(); assert seen()["t20"] == "Купить ($$$)" and seen()["b20"] and not seen()["b26"] and "настоящие деньги" in seen()["foot_t"]
j = B.hands.job; j.state, j.began, j.temporary, j.ended = "done", 1, True, time.time(); B.draw(); assert seen()["b26"] and seen()["b24"] and not seen()["b20"]
j.saved = True; B.draw(); assert not seen()["b26"]
# --- a short name on the slot, and on the tag what the thing is
assert hands.tidy("Сделать вращающийся куб с визуальными эффектами, такими как шейдеры") == "Сделать вращающийся куб с визуальными" and hands.tidy("<b>a</b>/b") == "a b" and len(hands.tidy("x" * 99)) == 40
C = Claude([plan("I will put it before you", name="Куб с эффектами", about="Парящий вращающийся куб с эффектами.")], [post], [("finish", {"said": "ok", "done": True})]); w, H, j, d = start(C); until(lambda: j.state == "asking"); H.decide(True); until(lambda: j.over)
assert w.s[H.kit.root]["name"] == "Claude: Куб с эффектами"; t = [a["members"]["Description"] for n, a in w.did if n == "update_component" and "Description" in a["members"]]; assert t and all(x.startswith("Built in-world by Claude") and x.endswith("approval. Парящий вращающийся куб с эффектами.") for x in t), t
print("all right")
