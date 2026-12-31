"""The buttons that restart or shut something down: only for the host, only when held to the end; and what the programs around do then. Nothing real is restarted."""
import standin
import contextlib, io, pathlib, queue, subprocess, sys, tempfile, time, types, unittest.mock
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import bedside, board, caretaker, keeper, live, metrics
quiet = lambda: contextlib.redirect_stdout(io.StringIO())
assert not set(live.POWER) & {*board.BUTTONS, *live.PANEL, live.METRICS, live.MINI} and set(live.POWER.values()) - {"sleep", "engine", "engine off", "engine new", "engine branch", "engine auto"} <= set(keeper.ORDERS)

# --- the button
bedside.HOLD, bedside.STEP = .5, .05
HOST, GUEST = live.Who("ValkaTR", "U-1", True), live.Who("Mila", "U-2")
class W:
    lost = False
    def __init__(self): self.power, self.seen = 0, []
    def members(self, id): return {"Value": self.power}
    def set(self, id, **m): self.power = m["Value"]
    def call(self, tool, ops): self.seen.append((ops[0]["args"]["members"]["Content"], ops[1]["args"]["members"]["AnchorMax"]["x"]))
def life():
    L = live.Life.__new__(live.Life); L.w, L.events, L.asleep, L.mouth, L.flesh = W(), queue.Queue(), False, None, types.SimpleNamespace(home="home"); L.said = []
    L.isk = types.SimpleNamespace(cfg={}, people=types.SimpleNamespace(key=lambda who: "host" if who.host else who.uid)); L.flesh.home = pathlib.Path("/nowhere"); L.ids = {"power": "p", **{f"k{k}_{x}": f"{k}{x}" for k in live.POWER for x in ("t", "f_rt")}}; L.tell = lambda t, **k: L.said.append(t); return L
def hold(L, k, seconds, who=HOST):
    L.w.power = k; L.gauge(who, k); time.sleep(seconds); L.w.power = 0; time.sleep(.2)
L = life(); hold(L, live.REBOOT, .2); assert L.events.empty() and "Держи" in L.w.seen[0][0] and L.w.seen[-1][1] < .01, L.w.seen
L = life(); hold(L, live.REBOOT, 0); assert L.events.empty(), "a click is nothing"
L = life(); hold(L, live.REBOOT_OFF, .9, GUEST); assert not L.w.seen; L.events.get()[3](); assert "только мой хост" in L.said[0]
done = []
with unittest.mock.patch.object(keeper, "order", lambda home, what: done.append(what)):
    for k, what in live.POWER.items():
        if what in ("engine branch", "engine auto"): continue  # switches: see test_updates.py
        L = life(); hold(L, k, .75); parts = [p for _, p in L.w.seen]; assert parts == sorted(parts) and parts[-1] == 1 and L.w.power == 0, L.w.seen
        now, who, kind, job = L.events.get(); assert who.host and kind == "paper"
        if what == "engine new": L.renewal = lambda who: done.append(who.host)  # it looks first: see test_renew.py
        job()
        if what == "engine new": time.sleep(.1); assert done.pop() and not L.said and L.events.empty() and not L.ends; continue
        if what == "sleep": assert not L.said and L.events.get()[2] == "good night" and not L.ends; continue
        assert len(L.said) == 1
        if what.startswith("engine"): assert L.events.get()[2] == "good night" and L.ends == (live.ANEW if what == "engine" else live.OVER)
        else: assert done.pop() == what and L.events.empty() and not L.ends
    assert not done

# --- the program around it: anew from the beginning, or over; where a keeper looks after him he only sleeps, for nobody sits there to start him again
class Keeper: wants_reboot = wants_nap = None; dream = lambda self, over: slept.append(1) and None or over.set() or False
slept = []
def ended(code):
    c = caretaker.Caretaker([]); c.keeper = Keeper(); c.wait = lambda: code
    with quiet(), unittest.mock.patch.object(subprocess, "Popen", lambda *a, **k: None): return c.run()
assert (caretaker.ANEW, caretaker.OVER) == (live.ANEW, live.OVER) and ended(live.ANEW) == live.ANEW and not slept and ended(live.OVER) == 0 and slept

# --- the computer: off, or only started again
def night(what):
    k = keeper.Keeper(tempfile.mkdtemp(), {"resonite": {"command": "x"}}, lambda *a: None); k.stop = lambda: ran.append("closed"); ran = []; k.do(what); assert k.wants_reboot
    with unittest.mock.patch.object(keeper, "run", lambda *a, **b: ran.append(a) or types.SimpleNamespace(returncode=1, stderr="no")): k.reboot()
    assert not k.wants_reboot and not k.for_good; return ran
assert night("poweroff") == ["closed", ("systemctl", "poweroff")] and night("reboot") == ["closed", ("systemctl", "reboot")]

# --- the board: every button has a fill, nothing overlaps the numbers
where = {}
metrics.build(lambda *a, **k: None, lambda *a, **k: "bg", lambda *a: None, lambda *a, **k: None, lambda *a: None, lambda sid, name, parent, *at: where.update({sid: (parent, at)}), lambda *a, **k: None, True, [("А", [(30, "x"), (31, "y")]), ("Б", [(32, "x"), (33, "y"), (34, "z")])])
assert all(where[f"k{k}_f"][0] == f"k{k}" for k in range(30, 35)); top = max(where[f"k{k}"][1][3] for k in range(30, 35)); assert top < where["holds_a"][1][1] < where["holds_a"][1][3] < where[f"m{metrics.ROWS - 1}_t"][1][1] and min(where[f"k{k}"][1][1] for k in range(30, 35)) > 0
print("POWER OK")
