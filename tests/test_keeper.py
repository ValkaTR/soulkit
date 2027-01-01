"""keeper.py: what it does when Resonite is gone, hangs, leaks, or the whole computer is ill. Nothing real is started or stopped: time and services are played."""
import standin
import json, pathlib, subprocess, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import caretaker, keeper, metrics


class Played(keeper.Keeper):
    def __init__(self, **how):
        self.t, self.up, self.answers, self.worlds, self.users, self.gb, self.mb = 1e6, False, True, ["Stone Home"], 1, 4, 9000
        self.did, self.heard, self.driver, self.open_steam, self.desktop, self.silent, self.others, self.born = [], [], True, False, True, False, [], 0
        super().__init__(tempfile.mkdtemp(), {"resonite": {"command": "x", **how}}, self.heard.append)
    clock = lambda self: self.t
    def ask(self, tool, **a):
        if not self.up or not self.answers: return None
        return {"worlds": [{"name": n, "isAuthority": True} for n in ("Userspace", "Local", *self.worlds)]} if tool == "session_info" else {"users": [{}] * self.users}
    active = lambda self: self.up
    screen = lambda self: self.desktop
    steam = lambda self: self.open_steam
    card = lambda self: self.driver
    deaf = lambda self: self.silent
    busy = lambda self: self.others
    free = lambda self: self.mb
    holds = lambda self: self.gb * 1024
    started = lambda self: self.born
    def prepare(self): self.did.append("prepare"); self.silent = False
    def start_it(self): self.did.append("start"); self.up, self.born = True, self.t
    def stop(self): self.did.append("stop"); self.up = False
    def go(self, minutes):
        for _ in range(int(minutes * 6)):
            self.t += 10; self.obey(); self.look()
            if self.wants_reboot: return self
        return self
    n = lambda self, what: self.did.count(what)


k = Played().go(60); assert k.did == ["prepare", "start"] and not k.wants_reboot  # after the computer has started
k.up = False; k.go(5); assert k.n("start") == 2  # it crashed
k.answers = False; k.go(2); assert k.n("stop") == 0; k.go(3); assert k.n("stop") == 1; k.answers = True; k.go(30); assert k.n("stop") == 1  # it hung
k = Played(); k.desktop = False; k.go(10); assert not k.did; k.desktop = True; k.go(1); assert k.n("start") == 1
k = Played(); k.open_steam = True; k.go(200); assert not k.did and len(k.heard) == 1; k.open_steam = False; k.go(1); assert k.up

# the leak: after a day, in a quiet moment; with a guest it waits, at most as long again, and then warns first
k = Played(); k.go(23.5 * 60); assert k.n("stop") == 0; k.go(60); assert k.n("stop") == 1 and k.up; k.go(20 * 60); assert k.n("stop") == 1
k = Played(); k.users = 2; k.go(47 * 60); assert k.n("stop") == 0 and not keeper.state(k.home).get("warned"); k.go(61); assert keeper.state(k.home)["warned"] and k.n("stop") == 0; k.go(3); assert k.n("stop") == 1; k.go(10); assert k.n("stop") == 1 and not keeper.state(k.home)["warned"]
k = Played(); k.users = 2; k.go(47 * 60); k.users = 1; k.go(5); assert k.n("stop") == 0; k.go(6); assert k.n("stop") == 1  # the guest left
k = Played(); k.go(5); k.gb = 15; k.go(100); assert k.n("stop") == 0; k.go(125); assert k.n("stop") == 1
k = Played(); k.go(30); k.mb = 900; k.go(.2); assert k.n("stop") == 1  # nobody there: at once
k = Played(); k.users = 2; k.go(30); k.mb = 900; k.go(1); assert k.n("stop") == 0; k.go(2); assert k.n("stop") == 1
k = Played(every_hours=0); k.go(200 * 60); assert k.n("stop") == 0

# his Home does not open: anew, but ever more rarely, and never the computer: the cloud may be down
k = Played(); k.worlds = []; k.go(24 * 60); assert 3 <= k.n("stop") <= 12 and not k.wants_reboot, k.n("stop")
k = Played(); k.go(5); k.silent = True; k.go(2); assert k.n("prepare") == 3 and k.n("stop") == 1 and k.up  # his sound device is gone

# the computer itself: only when nothing else helps, rarely, and not while a game server runs
k = Played(); k.answers = False; k.go(120); assert k.wants_reboot and k.n("start") == keeper.TOO_OFTEN, k.did
again = Played(); again.home, again.state = k.home, {"off": False, "warned": 0, **keeper.state(k.home)}; again.t = k.t + 300; again.answers = False; again.go(180); assert not again.wants_reboot and again.n("start") > 5; again.go(240); assert again.wants_reboot
k = Played(); k.go(5); k.driver = False; k.go(2); assert not k.wants_reboot; k.go(3); assert "драйвер" in k.wants_reboot
k = Played(); k.go(5); k.driver, k.others = False, ["satisfactory.service"]; k.go(300); assert not k.wants_reboot and "satisfactory" in k.heard[-1]

# a new version: loaded beside the old one, taken when he is alone, given back if it does not work
class Fresh(Played):
    def __init__(self, works=True, words="ready"):
        self.works, self.words, self.asked = works, words, []; super().__init__(update="u")
    thread = lambda self, work: work()
    def updater(self, what, limit=0):
        self.asked.append(what)
        if what == "switch": self.answers = self.works; self.words = "fresh"
        if what == "back": self.answers = True
        return self.words != "login needed", self.words if what == "fetch" else "v2"
k = Fresh(); k.users = 2; k.go(120); assert "switch" not in k.asked and k.state["new"] and k.n("stop") == 0; k.users = 1; k.go(15); assert k.asked.count("switch") == 1 and k.n("stop") == 1 and k.up and not k.state["trying"] and not k.state["new"], k.asked
k.go(300); assert k.asked.count("switch") == 1 and k.n("stop") == 1
k = Fresh(); k.users = 2; k.go(11.8 * 60); assert k.n("stop") == 0; k.go(30); assert k.asked.count("switch") == 1 and k.heard and any("через 2 мин" in x for x in k.heard)  # never alone: with a warning
k = Fresh(works=False); k.go(80); assert k.asked.count("switch") == 1 and k.asked.count("back") == 1 and k.up and k.answers and not k.wants_reboot and not k.state["trying"], (k.asked, k.did)
k = Fresh(words="login needed"); k.go(300); assert "switch" not in k.asked and sum("login" in x for x in k.heard) == 1 and k.n("stop") == 0

# orders
k = Played(); k.go(5); keeper.order(k.home, "off"); k.go(60); assert not k.up and k.n("start") == 1
assert Played.__init__ and keeper.state(k.home)["off"]; keeper.order(k.home, "on"); k.go(1); assert k.up
keeper.order(k.home, "restart"); k.go(1); assert k.up and k.n("stop") == 2; keeper.order(k.home, "reboot"); k.go(1); assert k.wants_reboot and not (k.home / "keeper_order").exists()
try: keeper.order(k.home, "format"); assert False
except ValueError: pass
for t, want in (("Камень, перезапусти Resonite", "restart"), ("перезагрузи резонит, пожалуйста", "restart"), ("перезапусти резонайт", "restart"), ("Перезагрузи компьютер", "reboot"), ("restart Resonite please", "restart"), ("reboot your PC", "reboot"), ("перезагрузи", None), ("у меня сломался компьютер", None), ("Resonite снова обновился", None)): assert keeper.asked(t) == want, t
for t in ("Респавнись", "Камень, респавнись!", "респаунись", "рес павнись", "Камень, респавн", "Flint, respawn please", "can you respawn?"): assert keeper.asked(t) == "respawn", t
for t in ("не респавнись", "что такое респавн?", "я респавнулся", "ты умеешь респавниться?", "don't respawn", "how do I respawn in this game"): assert keeper.asked(t) is None, t
assert keeper.YES.search("Да, давай") and keeper.YES.search("yes") and not keeper.YES.search("нет") and not keeper.YES.search("дай подумать")
assert "нет" in keeper.autostart({})

# the words of the host in the world: asked first, then done; a guest and a character without a Resonite of their own do not get that far
import live
L = object.__new__(live.Life); L.isk = types.SimpleNamespace(cfg={"resonite": {"command": "x"}}, stories=types.SimpleNamespace(inside=lambda *a: False), people=types.SimpleNamespace(key=lambda who: who.uid)); L.flesh = types.SimpleNamespace(home=k.home); L.mouth = None; said, L.tell = [], lambda t, polite=False: said.append(t)
host, guest = live.Who("H", "U-H", True), live.Who("G", "U-G")
assert L.wants(guest, "перезагрузи компьютер") and "только мой хост" in said.pop() and not L.asked_for[0] and not L.wants(host, "да")
assert L.wants(host, "перезагрузи компьютер") and "весь компьютер" in said[-1] and not (k.home / "keeper_order").exists()
assert not L.wants(guest, "да") and not L.wants(host, "нет, не надо") and not L.wants(host, "да") and not (k.home / "keeper_order").exists()
L.wants(host, "перезапусти Resonite"); assert L.wants(host, "Да") and (k.home / "keeper_order").read_text() == "restart"
L.isk.cfg = {}; assert L.wants(host, "перезагрузи компьютер") and "Этого я не могу" in said[-1] and not L.asked_for[0]
# «респавнись»: done at once, for the host alone. A user leaves it to the keeper; Soul comes to the host by herself, in front of them and looking at them
L.body = types.SimpleNamespace(user=True); said.clear(); assert not L.wants(guest, "респавнись") and not said and L.wants(host, "респавнись") and len(said) == 1 and (k.home / "keeper_order").read_text() == "respawn"
(k.home / "keeper_order").unlink(); moved = []
class There:
    def call(self, tool, **a):
        if tool == "users": return {"users": [{"isLocal": False}, {"isLocal": True, "rootSlot": {"$ref": "R"}}]}
        if tool == "ls": return {"children": [{"name": "Head", "id": "H"}]}
        if tool == "get_slot_transform": return {"global": {"position": {"x": 5, "y": 1.6 if a["id"] == "H" else 0, "z": 7}, "rotation": dict(x=0, y=0, z=0, w=1)}}
        if tool == "raycast": return {"hits": []}
        assert tool == "update_slot", tool; moved.append(a)
L.w, L.ids = There(), {"root": "her"}
for L.body in (types.SimpleNamespace(), None):
    assert L.wants(host, "Душа, респавнись!") and not (k.home / "keeper_order").exists(); m = moved.pop(); assert m["id"] == "her" and m["parentId"] == "Root" and m["position"] == {"x": 5, "y": 0 if L.body else 1.6, "z": 7 + live.AHEAD} and abs(m["rotation"]["y"]) == 1, m

# caretaker.py: good night first, then the computer; a program that hangs is ended
caretaker.BEAT = pathlib.Path(tempfile.mkdtemp()) / "beat"
c = caretaker.Caretaker([]); c.keeper = types.SimpleNamespace(wants_reboot="x", wants_nap=None); c.child = subprocess.Popen([sys.executable, "-c", "import signal,sys,time; signal.signal(15, lambda *_: sys.exit(5)); time.sleep(30)"])
import time; time.sleep(.3); assert c.wait() == 5
c.keeper.wants_reboot, caretaker.HANGS = None, 1; c.child = subprocess.Popen(["sleep", "30"]); assert c.wait() == -9

# «обнови»: asleep first, then Resonite changes to the new version, then awake again; if there is nothing new he does not even sleep
k = Fresh(); k.go(30); k.up, k.words, k.state["new"] = True, "ready", 0; keeper.order(k.home, "update"); k.t += 10; k.obey(); assert k.wants_nap and k.state["new"] and k.up and "switch" not in k.asked[-1:], k.asked
import threading
threading.Timer(.3, lambda: k.look()).start(); k.nap(); assert k.up and k.asked[-1] == "switch" and not k.wants_nap and k.did[-3:] == ["stop", "prepare", "start"], k.did
k = Fresh(words="fresh"); k.go(1); keeper.order(k.home, "update"); k.obey(); assert not k.wants_nap and k.state["told_what"] == "fresh" and k.state["told"]
runs = []; c = caretaker.Caretaker([]); c.setting = lambda *a: True
class Child:
    def poll(self): return 0
    def terminate(self): pass
def born(*a, **b): runs.append("wake"); c.keeper.wants_nap = "x" if len(runs) == 1 else None; return Child()
real, caretaker.subprocess.Popen = caretaker.subprocess.Popen, born
c.keeper = types.SimpleNamespace(wants_reboot=None, wants_nap=None, nap=lambda: (runs.append("nap"), setattr(c.keeper, "wants_nap", None)), dream=lambda over: False); assert c.run() == 0 and runs == ["wake", "nap", "wake"], runs
caretaker.subprocess.Popen = real
for t, want in (("Обнови Resonite", "update"), ("обнови резонит пожалуйста", "update"), ("update Resonite", "update"), ("Resonite обновил интерфейс", None), ("обнови список", None)): assert keeper.asked(t) == want, t
cpu, system = metrics.parts(); assert cpu and "Processor" not in cpu and "@" not in cpu and "ядро" in system

# good night: his keeper stays, and he sleeps until somebody wakes him; an end of the whole program ends that, too
import bedside
over = threading.Event(); clicks = []
class Bed:
    def __init__(self, ask, host): pass
    def look(self): return bool(clicks and clicks.pop())
    def touched(self): return False
    def away(self): clicks.clear()
bedside.Bed, real_bed = Bed, bedside.Bed
k = Played(); threading.Timer(.2, lambda: (keeper.order(k.home, "wake"), k.obey())).start(); assert k.dream(over) is True and not k.asleep and not keeper.state(k.home)["asleep"]
clicks.append(1); assert k.dream(over) is True
k.nap = lambda: (k.did.append("nap"), setattr(k, "wants_nap", None), k.woken.set()); k.wants_nap = "x"; assert k.dream(over) is True and k.did[-1] == "nap"
k.wants_reboot = "x"; assert k.dream(over) is False; k.wants_reboot = None
over.set(); assert k.dream(over) is False
bedside.Bed = real_bed
runs, dreams = [], [True, False]
caretaker.subprocess.Popen = lambda *a, **b: (runs.append("wake"), Child())[1]
c = caretaker.Caretaker([]); c.keeper = types.SimpleNamespace(wants_reboot=None, wants_nap=None, dream=lambda over: (runs.append("dream"), dreams.pop(0))[1])
assert c.run() == 0 and runs == ["wake", "dream", "wake", "dream"], runs
runs.clear(); c = caretaker.Caretaker([]); assert c.run() == 0 and runs == ["wake"]  # Soul: whoever sits at the computer starts her again
caretaker.subprocess.Popen = real

# bedside.py: the sign is made once, and anew when his body or the world is another; only the host wakes him
class World:
    def __init__(self): self.root, self.who, self.built, self.gone, self.sign, self.deaf, self.eyes = "R1", None, 0, 0, False, False, 0
    def __call__(self, tool, **a):
        assert tool == "session_info" or a["world"] == "Home"
        if self.deaf: return None
        if tool == "session_info": return {"focusedWorld": "Home"}
        if tool == "users": return {"users": [{"isLocal": True, "headPosition": {"x": 0, "y": 1.6, "z": 0}, "rootSlot": {"$ref": self.root}}]}
        if tool == "get_slot_transform": return {"global": {"position": {"x": 0, "y": 0, "z": 0}, "scale": {"y": 1}}}
        if tool == "bulk_build": self.built += 1; self.sign = True; self.shown = []; return {"ids": {"sign": "S", **{c["id"]: c["id"] for s in a["spec"]["slots"] for c in s["components"]}, "words": "words", "ring": "ring"}}
        if tool == "get_component": return {"members": {"Reference": {"id": "F"}, "Arc": {"id": "A"}}}
        if tool == "find_components": return {"matches": [{"id": "B1" if "Touch" in a["typePattern"] else "Eye"}]}
        if tool == "run_batch": self.shown.append({o["args"]["id"]: o["args"].get("members") or o["args"]["active"] for o in a["ops"]}); return {}
        if tool == "find_slots": return {"matches": [{"id": "C"}]}
        if tool == "get_slot": return {"components": []} if a["id"] == "C" or self.sign else None
        if tool == "flux_build": self.joins = {(c["node"], c["port"]) for c in a["connections"]}
        if tool == "flux_build": return {"ids": {n["id"]: n["id"] for n in a["nodes"]}, "connections": [{"connected": True} for _ in a["connections"]]}
        if tool == "attach_component": return {"$ref": "X"}
        if tool == "reflect_get": return self.who and {"value": self.who}
        if tool == "update_component" and "LeftEyeCloseOverride" in a["members"]: self.eyes = a["members"]["LeftEyeCloseOverride"]
        if tool == "destroy": self.gone += 1; self.sign = False
        return {}
bedside.AGAIN = 0; w = World(); b = bedside.Bed(w, "U-Host"); assert not b.look() and w.built == 1 and w.eyes == 1 and not b.look() and w.built == 1
assert ("ev0", "Pressed") in w.joins and ("ev0", "Released") in w.joins and ("no0", "Value") not in w.joins, "when they let go, nobody is noted"
bedside.HOLD, bedside.STEP = .3, .02; w.who = "U-Guest"; assert not b.touched() and not b.look() and not w.shown; w.who = "U-Host"; t = time.time(); assert b.touched() and b.look() and .3 <= time.time() - t < 2
arcs, lids_ = [x["go"]["TargetValue"] for x in w.shown], [x["Eye"]["LeftEyeCloseOverride"] for x in w.shown]; assert arcs == sorted(arcs) and arcs[-1] == 360 and lids_ == sorted(lids_, reverse=True) and lids_[-1] < .4, "the ring fills and his eyes open"
assert all(x["ring"] is True and x["words"] is False and x["count"]["Text"] == "1" for x in w.shown); w.shown.clear()
threading.Timer(.1, lambda: setattr(w, "who", None)).start(); assert not b.look() and w.shown[0]["ring"] and w.shown[-1] == {"go": {"TargetValue": 0}, "count": {"Text": ""}, "ring": False, "words": True, "Eye": {"LeftEyeCloseOverride": 1, "RightEyeCloseOverride": 1}}, "a click by mistake: he sleeps on"
w.root = "R2"; assert not b.look() and w.built == 2 and w.gone == 1; w.sign = False; b.look(); b.look(); assert w.built == 3
w.deaf = True; assert not b.look(); w.deaf = False; b.look(); assert b.sign; b.away(); assert not b.sign and not w.sign and w.eyes == 0

# lids.py: joined once, to the shape for closed eyes and to nothing else
import lids
def mouse(names, target=None, driven=()):
    put = []
    def call(tool, **a):
        if tool == "find_components": return {"matches": [{"id": a["typePattern"].strip("^$")}]}
        if tool == "get_component": return {"members": {"EyeLinearDriver": {"Eyes": {"id": "eyes", "count": 2}}, "eyes0": {"OpenCloseTarget": {"id": "lid", "target": target}}, "SkinnedMeshRenderer": {"BlendShapeWeights": {"id": "w", "count": len(names), "elements": [{"driven": n in driven} for n in names]}}}[a["id"]]}
        if tool == "call_method": return {"returned": {"$ref": a["target"] + str(a["args"][0])}}
        if tool == "run_batch": return {"results": [{"result": {"returned": names[o["args"]["args"][0]]}} for o in a["ops"]]}
        if tool == "reflect_set": put.append((a["target"], a["value"]["$ref"]))
    return lids.join(call, "R"), put
assert mouse(["AA", "Blink", "HappyBlink"]) == (True, [("lid", "w1")]) and mouse(["AA", "blink"], {"$ref": "x"}) == (True, []) and mouse(["AA"]) == mouse([]) == mouse(["blink"], driven=("blink",)) == (False, [])

# --- metrics.py
r = metrics.Reader(); r.read(); time.sleep(.2); rows = r.read(); names = [x[0] for x in rows]
assert {"Процессор", "Память", "Диск", "Сеть", "Включён"} <= set(names) and len(rows) <= metrics.ROWS and all(f is None or 0 <= f <= 1 for _, _, f, _ in rows), rows
import socket; assert not any(socket.gethostname() in v for _, v, _, _ in rows)
assert metrics.note("Какая у тебя температура?", {}).startswith("Компьютер") and not metrics.note("Привет, как дела?", {}) and not metrics.note("У меня плохая память", {})
sent = []; W = types.SimpleNamespace(call=lambda tool, **a: sent.append((tool, a)))
ids = {"metrics": "M", **{f"m{i}_{p}": f"{i}{p}" for i in range(metrics.ROWS) for p in ("n", "v", "f_rt", "fi", "ti")}}
v = metrics.View(W, ids, {}); assert v.toggle() and sent[-1] == ("update_slot", {"id": "M", "active": True}); first = len(sent[0][1]["ops"]); v.paint(); assert first == 5 * metrics.ROWS and len(sent[-1][1]["ops"]) < 12; assert not v.toggle() and not v.shown
print("ALL OK")

# the world closed where he was a guest, and Resonite shows «Local» while his Home is open: after half a minute he goes home by himself
k = Played(); k.go(5); front, went, plain = ["Local"], [], k.ask
def asks(tool, **a):
    if tool == "focus_world": went.append(a["world"]); front[0] = a["world"]; return {"focused": a["world"]}
    got = plain(tool, **a); return {**got, "focusedWorld": front[0]} if got and tool == "session_info" else got
k.ask = asks; k.go(1 / 3); assert not went; k.go(1); assert went == ["Stone Home"] and "домой" in k.heard[-1]; k.go(5); assert went == ["Stone Home"]
k.worlds, front[0] = [], "Local"; k.go(2); assert len(went) == 1 and k.n("stop") == 0  # his Home is not open yet: that is another matter
print("FOUND OK")
