"""Checks without Resonite that she keeps her world when somebody gives it another name, and only her own world."""
import standin
import contextlib, io, json, pathlib, sys, threading, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import live


class Mod:
    """The mod as far as it matters here: worlds are found by name, slots only in their world."""
    def __init__(self): self.worlds, self.done, self.typing, self.down = {"Userspace": {}, "Local": {"R1": "Root"}, "Coffee": {"R1": "Soul Spirit"}}, [], [], False
    def rename(self, old, new): self.worlds = {new if k == old else k: v for k, v in self.worlds.items()}
    def __call__(self, req, timeout=0):
        if self.down: raise OSError("refused")
        p = json.loads(req.data)["params"]; tool, a = p["name"], p["arguments"]; bad = None
        if tool == "session_info": out = {"focusedWorld": list(self.worlds)[-1], "worlds": [{"name": k, "isAuthority": False} for k in self.worlds]}
        elif a["world"] not in self.worlds: bad = f"No world named '{a['world']}'. Use \"focused\""
        elif tool == "get_slot":
            if a["id"] in self.worlds[a["world"]]: out = {"name": self.worlds[a["world"]][a["id"]]}
            else: bad = "No element with RefID"
        else: self.done.append((tool, a["world"], a.get("n"))); out = {"ok": True}
        if tool == "session_info" and self.typing: self.rename(*self.typing.pop(0))  # one more letter, just after the list was made
        text = json.dumps({"error": "ArgumentException", "message": bad} if bad else out, ensure_ascii=False)
        return io.BytesIO(json.dumps({"result": {"content": [{"type": "text", "text": text}], "isError": bool(bad)}}).encode())


def fresh():
    m = Mod(); urllib.request.urlopen = m; w = live.World(); w.home = "R1", "Soul Spirit"
    assert w.name == "Coffee"; return m, w
def gone(f):
    try: f()
    except live.Gone: return True
real, said = urllib.request.urlopen, io.StringIO()
with contextlib.redirect_stdout(said):
    # a new name: the call is made once, there, and not in the world with the same id of another slot
    m, w = fresh(); m.rename("Coffee", "Coffee [2026]"); assert w.call("poke", n=1) == {"ok": True}
    assert m.done == [("poke", "Coffee [2026]", 1)] and w.name == "Coffee [2026]"
    # somebody is still typing it
    m, w = fresh(); m.rename("Coffee", "C1"); m.typing = [(f"C{i}", f"C{i + 1}") for i in range(1, 6)]; w.call("poke", n=2)
    assert m.done == [("poke", "C6", 2)] and w.name == "C6"
    # many threads at once
    m, w = fresh(); m.rename("Coffee", "New"); t = [threading.Thread(target=w.call, args=("poke",), kwargs={"n": i}) for i in range(12)]
    [x.start() for x in t]; [x.join(10) for x in t]; assert sorted(n for *_, n in m.done) == list(range(12)) and {x for _, x, _ in m.done} == {"New"}
    # her world is closed, or she has no body yet: she ends as before, and does nothing in another world
    m, w = fresh(); del m.worlds["Coffee"]; assert gone(lambda: w.call("poke")) and not m.done and w.name == "Coffee"
    m, w = fresh(); w.home = None; m.rename("Coffee", "New"); assert gone(lambda: w.call("poke")) and not m.done
    # another error is no reason to search, and Resonite may be gone altogether
    m, w = fresh(); assert gone(lambda: w.call("get_slot", id="R9")) and w.name == "Coffee"
    m.down = True; assert gone(lambda: w.call("poke"))
    # everything of hers that asks for the world once in a while stops when it closes, and it is said a single time
    import eyes, queue, time, types
    quietly = lambda *a, **k: None
    m, w = fresh(); L = live.Life.__new__(live.Life); L.w, L.asleep, L.whispering, L.secret_for, L.answering, L.mouth, L.here, L.quiet_at, L.gazing, L.eyes, L.quiet, L.together = w, False, None, None, False, None, {}, 0, False, None, threading.RLock(), quietly
    L.pages = types.SimpleNamespace(guard=lambda alone: w.call("poke")); L.body = types.SimpleNamespace(show=lambda s: w.call("poke"), camera=quietly, loosen=quietly, talk=quietly); L.isk = types.SimpleNamespace(state=types.SimpleNamespace(load=dict)); L.selves = {"ru": L.isk}; L.lang = "ru"
    E = eyes.Eyes.__new__(eyes.Eyes); E.w, E.on, E.gone, E.turn, E.ids, E.hands = w, True, False, 1, {"cam": "C"}, {}; E.look = lambda: w.call("poke")
    X = live.Ears.__new__(live.Ears); threading.Thread.__init__(X, daemon=True); X.events, X.guard, X.w, X.look = queue.Queue(), quietly, w, lambda: w.call("poke")
    del m.worlds["Coffee"]; at = len(said.getvalue()); t = [threading.Thread(target=f, daemon=True) for f in (L.guard, L.pulse, lambda: E.watch(1))]; [x.start() for x in t]; X.start(); [x.join(3) for x in (*t, X)]
    assert not any(x.is_alive() for x in (*t, X)) and said.getvalue()[at:] == "мир «Coffee» закрылся\n", said.getvalue()[at:]
    assert isinstance(X.events.get_nowait(), live.Closed) and w.lost and gone(lambda: w.call("poke")) and not m.done
    # what was on its way when it closed only runs out of time: nothing is said of that either, and she does not wait for it
    m, w = fresh(); L.w = w; stuck, free = threading.Event(), threading.Event(); L.events, L.begun, L.hands = queue.Queue(), quietly, None; L.busy, L.ripe, L.idle = lambda: False, lambda: None, quietly; caught = []
    def late(req, timeout=0): stuck.set(); free.wait(5); raise TimeoutError("timed out")
    def ends(f, k):
        try: f()
        except live.Gone as e: caught.append((k, type(e)))
    urllib.request.urlopen = late; t = [threading.Thread(target=ends, args=x, daemon=True) for x in ((lambda: w.call("poke"), "call"), (L.go_on, "life"))]; [x.start() for x in t]; stuck.wait(3); assert not caught
    w.shut(); t[1].join(3); assert caught == [("life", live.Closed)], caught
    free.set(); t[0].join(3); assert caught[1:] == [("call", live.Closed)], caught
    m, w = fresh(); urllib.request.urlopen = late; ends(lambda: w.call("poke"), "open"); assert caught[-1] == ("open", live.Gone)  # an open world that is only slow is still told of
    live.trouble("камера:", live.Closed("x")); live.trouble("камера:", ValueError("y"), 5); assert said.getvalue().endswith("камера: Value\n")
urllib.request.urlopen = real
assert said.getvalue().count("мир переименовали") == 3, said.getvalue()
print("all right")
