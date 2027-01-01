"""Good night without an account of their own: the program stays, and Enter or a press on the body wakes them. No mind, no Resonite."""
import standin
import contextlib, io, json, os, pathlib, pty, subprocess, sys, tempfile, threading, time, types, unittest.mock
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
import bedside, caretaker, live

tmp = pathlib.Path(tempfile.mkdtemp()); bedside.FILE = tmp / ".bed"

# the body in the world: cleared away only if it is really that slot
did = []
def ask(tool, **a):
    did.append((tool, a.get("id"))); return {"name": "Pip Spirit"} if tool == "get_slot" else {}
bedside.clear(ask); assert not did
bedside.lies("Home", "ID1", "Pip Spirit", 2.1); bedside.clear(ask); assert ("destroy", "ID1") in did and not bedside.FILE.exists()
did.clear(); bedside.lies("Home", "ID1", "Somebody else", 2.1); bedside.clear(ask); assert not any(t == "destroy" for t, _ in did) and not bedside.FILE.exists()
assert bedside.Nest(ask).look() is False  # nobody lies there

# what the last moments leave: the body with its name; without a world nothing
def life(fails=False):
    L = live.Life.__new__(live.Life); L.did = []; L.ids = {"root": "R", "tag": "T"}; L.eyes = L.mouth = types.SimpleNamespace(close=lambda: L.did.append("closed"))
    def call(tool, id): return {"global": {"position": {"y": 1.5 if id == "T" else 0}}}
    L.w = types.SimpleNamespace(name="Home", call=call); L.stage = lambda on: (_ for _ in ()).throw(live.Gone("x")) if fails else L.did.append(on); L.vanish = lambda: L.did.append("vanished"); return L
with unittest.mock.patch.object(live.time, "sleep", lambda s: None), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
    L = life(); L.lie(); assert L.asleep and L.did == [False, "closed", "closed"] and json.loads(bedside.FILE.read_text())["high"] == 2.05
    L = life(True); L.lie(); assert L.did == ["vanished"]

# caretaker.py: the codes of live.py one after the other, and who wakes her
class Nest:
    def __init__(self, ask): self.root, self.n = "ID1" if bedside.FILE.exists() else None, 0
    def look(self): self.n += 1; return self.root and self.n > 2
    def stirs(self): pass
def run(codes, options=()):
    codes, seen = list(codes), []; c = caretaker.Caretaker(list(options)); c.wait = lambda: codes.pop(0)
    with contextlib.redirect_stdout(io.StringIO()) as out, unittest.mock.patch.object(caretaker.bedside, "Nest", Nest), unittest.mock.patch.object(caretaker, "ask", lambda *a, **k: None), \
         unittest.mock.patch.object(subprocess, "Popen", lambda a, env: seen.append((a[3:], env["SOULKIT_BED"]))): code = c.run()
    return code, seen, codes, out.getvalue()
code, seen, left, said = run([0, live.OVER], ["--console"]); assert (code, seen, left) == (0, [(["--console"], "1"), ([], "1")], []) and "держать 3 секунды" in said and "Enter" not in said, (code, seen)  # she fell asleep in the world and wakes there
assert run([0, 1, live.OVER])[1:3] == ([([], "1")] * 3, [])  # somebody else was awake: she sleeps on
bedside.FILE.unlink(); code, seen, left, _ = run([0, 0]); assert code == 0 and len(seen) == 1 and left == [0]  # nobody could wake her here: the end, as ever
assert run([1])[0] == 1

# the board with the power buttons while she sleeps: a double click shows it, only the host may hold a button, a short press does nothing
bedside.HOLD, bedside.STEP = .3, .03
class World:
    def __init__(self): self.pats, self.power, self.who, self.on, self.words, self.gone = 5, 0, "HOST", {}, [], False
    def __call__(self, tool, **a):
        if self.gone: return None
        if tool == "get_component": return {"members": {"Value": {"value": {"pats": self.pats, "power": self.power}.get(a["id"])}, "Reference": {"id": "field", "target": {"$ref": self.who}}}}
        if tool == "reflect_get": return {"value": {"$ref": "HOST"} if a["path"] == "World.LocalUser" else {"HOST": "U-1"}.get(self.who, "U-2")}
        if tool == "update_slot": self.on[a["id"]] = a["active"]
        if tool == "update_component" and a["id"] == "power": self.power = a["members"]["Value"]
        if tool == "run_batch": self.words += [o["args"]["members"].get("Content") for o in a["ops"]]
        return {}
ids = {k: k for k in ("metrics", "side", "power", "chooser", "pats", "k33_t", "k33_f_rt", "k34_t", "k34_f_rt")}
real_view, bedside.metrics.View.paint = bedside.metrics.View.paint, lambda self: None
def board(kind=bedside.Board, *more):
    W = World(); bedside.lies("Home", "ID1", "Pip Spirit", 2, ids, {33: ("engine", "Перезапустить"), 34: ("engine off", "Выключить")}); return W, kind(W, {}, *more)
for kind, more in ((bedside.Board, ()), (bedside.Guarded, ("U-1",))):
    W, B = board(kind, *more); assert B.look() is None and not W.on; W.power = 34; assert B.look() is None; W.power = 0  # hidden buttons do nothing
    W.pats += 1; assert B.stirred() and B.look() is None and not W.on; W.pats += 1; B.look(); assert W.on == {"side": True, "metrics": True}
    W.power, W.who = 34, "GUEST"; assert B.look() is None and not W.words
    W.who = "HOST"; threading.Timer(.1, lambda: setattr(W, "power", 0)).start()
    with unittest.mock.patch.object(bedside.time, "sleep", lambda s, real=time.sleep: real(min(s, .03))): assert B.look() is None and W.words[-2] == "Выключить"
    W.power = 33; assert B.look() == "engine" and W.power == 0
    W.pats += 2; B.look(); assert W.on == {"side": False, "metrics": False}
    W.gone = True; assert not any(B.look() for _ in range(12)) and not B.ids and B.look() is None
bedside.metrics.View.paint = real_view
class Wish(Nest):
    def look(self): return False
def asked(wish, keeper=None):
    bedside.lies("Home", "ID1", "Pip Spirit", 2.1); c = caretaker.Caretaker([]); c.wait = lambda: 0; c.keeper = keeper
    with contextlib.redirect_stdout(io.StringIO()), unittest.mock.patch.object(caretaker.bedside, "Nest", Wish), unittest.mock.patch.object(caretaker.bedside, "Board", lambda ask: types.SimpleNamespace(look=lambda: wish, close=lambda: None)), \
         unittest.mock.patch.object(caretaker, "ask", lambda *a, **k: None), unittest.mock.patch.object(subprocess, "Popen", lambda a, env: None): return c.run()
assert asked("engine off") == 0 and not bedside.FILE.exists() and asked("engine") == caretaker.ANEW
for wish, code in (("engine", caretaker.ANEW), ("engine new", caretaker.ANEW)): assert asked(None, types.SimpleNamespace(wants_reboot=None, wants_nap=None, wish=wish, dream=lambda over: False)) == code
bedside.FILE.unlink(missing_ok=True)

# in a real terminal: Enter wakes her, there where she was; what was typed before does not; Ctrl+C ends it
CODE = f"""import sys, signal, pathlib; sys.path.insert(0, {str(ROOT)!r})
import bedside, caretaker
bedside.FILE = pathlib.Path({str(tmp / 'none')!r}); caretaker.ask = lambda *a, **k: None
c = caretaker.Caretaker([]); signal.signal(signal.SIGINT, c.stop)
print('RESULT', c.slumber(), c.options, flush=True)"""
def terminal(key):
    pid, fd = pty.fork()
    if not pid: os.execv(sys.executable, [sys.executable, "-B", "-c", CODE])
    got, sent = b"", False
    while True:
        try: x = os.read(fd, 4096)
        except OSError: break
        if not x: break
        got += x
        if not sent and "Ctrl+C".encode() in got: sent = True; time.sleep(.3); os.write(fd, key)
    os.waitpid(pid, 0); os.close(fd); return got.decode()
assert "RESULT True ['--console']" in (r := terminal(b"\n")), r
assert "RESULT False []" in (r := terminal(b"\x03")), r
print("SLUMBER OK")
